"""
SQLite database management for MindNest V2.

Manages tables and CRUD operations for:
- users & password_reset_codes
- topics & quiz_history (user-scoped with V1 migration support)
- saved_topics (bookmarks to learn later)
- study_plans & study_plan_days (calendar planning)
"""

import sqlite3
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any, Iterator, Optional

from backend.config import settings
from backend.models import (
    QuizHistoryRecord,
    QuizSubmitRequest,
    SavedTopicCreate,
    SavedTopicRecord,
    StudyPlanDayRecord,
    TopicCreate,
    TopicRecord,
    TopicUpdate,
    UserProfileUpdate,
    UserPublic,
)


def _now_timestamp() -> str:
    """Return current local timestamp as a clean sortable string."""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection, commit/rollback safely, and close cleanly."""
    resolved_path = db_path or settings.DATABASE_PATH
    resolved_path.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(resolved_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_column(conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
    """Safely add a missing column to an existing SQLite table."""
    cols = {row["name"] for row in conn.execute(f"PRAGMA table_info({table});").fetchall()}
    if column not in cols:
        conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition};")


def init_db(db_path: Optional[Path] = None) -> None:
    """Create all MindNest tables and apply safe column migrations if needed."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL DEFAULT '',
                auth_provider TEXT NOT NULL DEFAULT 'email',
                full_name TEXT NOT NULL DEFAULT '',
                age INTEGER,
                education_level TEXT NOT NULL DEFAULT '',
                course TEXT NOT NULL DEFAULT '',
                onboarding_completed INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS password_reset_codes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL,
                code TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                used INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                subject TEXT NOT NULL,
                topic_name TEXT NOT NULL,
                study_date TEXT NOT NULL,
                quiz_score REAL NOT NULL,
                confidence_level INTEGER NOT NULL,
                notes TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'Learning',
                revision_count INTEGER NOT NULL DEFAULT 0,
                last_revised_date TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )
        _ensure_column(conn, "topics", "user_id", "INTEGER")
        _ensure_column(conn, "topics", "status", "TEXT NOT NULL DEFAULT 'Learning'")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS quiz_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                topic_id INTEGER,
                topic_name TEXT NOT NULL,
                score REAL NOT NULL,
                total_questions INTEGER NOT NULL,
                correct_answers INTEGER NOT NULL,
                difficulty TEXT NOT NULL DEFAULT 'Medium',
                taken_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (topic_id) REFERENCES topics (id) ON DELETE SET NULL
            );
            """
        )
        _ensure_column(conn, "quiz_history", "user_id", "INTEGER")

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS saved_topics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                subject TEXT NOT NULL,
                topic_name TEXT NOT NULL,
                grade_level TEXT NOT NULL DEFAULT 'Others',
                summary TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS study_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                topic_name TEXT NOT NULL,
                subject TEXT NOT NULL DEFAULT 'General',
                total_days INTEGER NOT NULL,
                hours_per_day REAL NOT NULL DEFAULT 1.0,
                start_date TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE
            );
            """
        )

        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS study_plan_days (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                plan_id INTEGER NOT NULL,
                day_number INTEGER NOT NULL,
                scheduled_date TEXT NOT NULL,
                subtopic_title TEXT NOT NULL,
                description TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                completed_date TEXT,
                FOREIGN KEY (plan_id) REFERENCES study_plans (id) ON DELETE CASCADE
            );
            """
        )


# ==========================================
# Row Converters
# ==========================================

def _row_to_user_public(row: sqlite3.Row) -> UserPublic:
    return UserPublic(
        id=row["id"],
        email=row["email"],
        full_name=row["full_name"] or "",
        age=row["age"],
        education_level=row["education_level"] or "",
        course=row["course"] or "",
        auth_provider=row["auth_provider"] or "email",
        onboarding_completed=bool(row["onboarding_completed"]),
        created_at=row["created_at"],
    )


def _row_to_topic(row: sqlite3.Row) -> TopicRecord:
    return TopicRecord(
        id=row["id"],
        user_id=row["user_id"],
        subject=row["subject"],
        topic_name=row["topic_name"],
        study_date=row["study_date"],
        quiz_score=float(row["quiz_score"]),
        confidence_level=int(row["confidence_level"]),
        notes=row["notes"] or "",
        status=row["status"] or "Learning",
        revision_count=int(row["revision_count"]),
        last_revised_date=row["last_revised_date"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def _row_to_quiz_history(row: sqlite3.Row) -> QuizHistoryRecord:
    return QuizHistoryRecord(
        id=row["id"],
        user_id=row["user_id"],
        topic_id=row["topic_id"],
        topic_name=row["topic_name"],
        score=float(row["score"]),
        total_questions=int(row["total_questions"]),
        correct_answers=int(row["correct_answers"]),
        difficulty=row["difficulty"],
        taken_at=row["taken_at"],
    )


def _row_to_saved_topic(row: sqlite3.Row) -> SavedTopicRecord:
    return SavedTopicRecord(
        id=row["id"],
        user_id=row["user_id"],
        subject=row["subject"],
        topic_name=row["topic_name"],
        grade_level=row["grade_level"] or "Others",
        summary=row["summary"] or "",
        created_at=row["created_at"],
    )


def _row_to_plan_day(row: sqlite3.Row) -> StudyPlanDayRecord:
    return StudyPlanDayRecord(
        id=row["id"],
        plan_id=row["plan_id"],
        day_number=int(row["day_number"]),
        scheduled_date=row["scheduled_date"],
        subtopic_title=row["subtopic_title"],
        description=row["description"] or "",
        status=row["status"],
        completed_date=row["completed_date"],
    )


# ==========================================
# User & Password Reset Operations
# ==========================================

def create_user(
    email: str,
    password_hash: str = "",
    auth_provider: str = "email",
    full_name: str = "",
    db_path: Optional[Path] = None,
) -> UserPublic:
    """Create a new user account and return safe public fields."""
    now = _now_timestamp()
    clean_email = email.strip().lower()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO users (
                email, password_hash, auth_provider, full_name,
                age, education_level, course, onboarding_completed, created_at
            )
            VALUES (?, ?, ?, ?, NULL, '', '', 0, ?);
            """,
            (clean_email, password_hash, auth_provider, full_name.strip(), now),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?;", (cursor.lastrowid,)).fetchone()
        return _row_to_user_public(row)


def get_user_auth_row_by_email(email: str, db_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    """Return full user dictionary (including password_hash) for authentication checks."""
    clean_email = email.strip().lower()
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE email = ?;", (clean_email,)).fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Optional[Path] = None) -> Optional[UserPublic]:
    """Return public user profile by ID."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()
        return _row_to_user_public(row) if row else None


def update_user_profile(
    user_id: int,
    profile: UserProfileUpdate,
    db_path: Optional[Path] = None,
) -> Optional[UserPublic]:
    """Save onboarding or updated profile details and mark onboarding completed."""
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE users
            SET full_name = ?,
                age = ?,
                education_level = ?,
                course = ?,
                onboarding_completed = 1
            WHERE id = ?;
            """,
            (
                profile.full_name,
                int(profile.age),
                profile.education_level,
                profile.course,
                user_id,
            ),
        )
        row = conn.execute("SELECT * FROM users WHERE id = ?;", (user_id,)).fetchone()
        return _row_to_user_public(row) if row else None


def update_user_password(
    email: str,
    new_password_hash: str,
    db_path: Optional[Path] = None,
) -> bool:
    """Update a user's password hash by email."""
    clean_email = email.strip().lower()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            "UPDATE users SET password_hash = ? WHERE email = ?;",
            (new_password_hash, clean_email),
        )
        return cursor.rowcount > 0


def save_reset_code(
    email: str,
    code: str,
    expires_at: str,
    db_path: Optional[Path] = None,
) -> None:
    """Store a new 6-digit password reset code and invalidate older unused codes."""
    clean_email = email.strip().lower()
    now = _now_timestamp()
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE password_reset_codes SET used = 1 WHERE email = ? AND used = 0;",
            (clean_email,),
        )
        conn.execute(
            """
            INSERT INTO password_reset_codes (email, code, expires_at, used, created_at)
            VALUES (?, ?, ?, 0, ?);
            """,
            (clean_email, code.strip(), expires_at, now),
        )


def get_valid_reset_code_row(
    email: str,
    code: str,
    db_path: Optional[Path] = None,
) -> Optional[dict[str, Any]]:
    """Find the latest unused reset code matching email and code."""
    clean_email = email.strip().lower()
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT * FROM password_reset_codes
            WHERE email = ? AND code = ? AND used = 0
            ORDER BY id DESC
            LIMIT 1;
            """,
            (clean_email, code.strip()),
        ).fetchone()
        return dict(row) if row else None


def mark_reset_code_used(code_id: int, db_path: Optional[Path] = None) -> None:
    """Mark a password reset code as used so it cannot be reused."""
    with get_connection(db_path) as conn:
        conn.execute("UPDATE password_reset_codes SET used = 1 WHERE id = ?;", (code_id,))


# ==========================================
# Topic CRUD Operations (My Learning)
# ==========================================

def create_topic(topic: TopicCreate, db_path: Optional[Path] = None) -> TopicRecord:
    """Insert a newly studied topic into SQLite."""
    now = _now_timestamp()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO topics (
                user_id, subject, topic_name, study_date, quiz_score,
                confidence_level, notes, status, revision_count,
                last_revised_date, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0, NULL, ?, ?);
            """,
            (
                topic.user_id,
                topic.subject,
                topic.topic_name,
                topic.study_date.isoformat(),
                float(topic.quiz_score),
                int(topic.confidence_level),
                topic.notes,
                topic.status,
                now,
                now,
            ),
        )
        row = conn.execute("SELECT * FROM topics WHERE id = ?;", (cursor.lastrowid,)).fetchone()
        return _row_to_topic(row)


def get_all_topics(
    subject: Optional[str] = None,
    user_id: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> list[TopicRecord]:
    """Return studied topics, optionally filtered by user_id and/or subject."""
    query = "SELECT * FROM topics WHERE 1=1"
    params: list[Any] = []

    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)
    if subject and subject.strip():
        query += " AND LOWER(subject) = LOWER(?)"
        params.append(subject.strip())

    query += " ORDER BY study_date DESC, id DESC;"

    with get_connection(db_path) as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
        return [_row_to_topic(row) for row in rows]


def get_topic_by_id(topic_id: int, db_path: Optional[Path] = None) -> Optional[TopicRecord]:
    """Fetch a single topic by ID."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM topics WHERE id = ?;", (topic_id,)).fetchone()
        return _row_to_topic(row) if row else None


def update_topic(
    topic_id: int,
    updates: TopicUpdate,
    db_path: Optional[Path] = None,
) -> Optional[TopicRecord]:
    """Update fields of an existing topic."""
    existing = get_topic_by_id(topic_id, db_path=db_path)
    if not existing:
        return None

    new_subject = updates.subject if updates.subject is not None else existing.subject
    new_topic_name = updates.topic_name if updates.topic_name is not None else existing.topic_name
    new_study_date = (
        updates.study_date.isoformat() if updates.study_date is not None else existing.study_date
    )
    new_quiz_score = (
        float(updates.quiz_score) if updates.quiz_score is not None else existing.quiz_score
    )
    new_confidence = (
        int(updates.confidence_level)
        if updates.confidence_level is not None
        else existing.confidence_level
    )
    new_notes = updates.notes if updates.notes is not None else existing.notes
    new_status = updates.status if updates.status is not None else existing.status
    now = _now_timestamp()

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE topics
            SET subject = ?,
                topic_name = ?,
                study_date = ?,
                quiz_score = ?,
                confidence_level = ?,
                notes = ?,
                status = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (
                new_subject,
                new_topic_name,
                new_study_date,
                new_quiz_score,
                new_confidence,
                new_notes,
                new_status,
                now,
                topic_id,
            ),
        )
        row = conn.execute("SELECT * FROM topics WHERE id = ?;", (topic_id,)).fetchone()
        return _row_to_topic(row)


def mark_topic_revised(
    topic_id: int,
    revision_date: Optional[str] = None,
    new_confidence_level: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> Optional[TopicRecord]:
    """Record a topic revision and update last_revised_date."""
    existing = get_topic_by_id(topic_id, db_path=db_path)
    if not existing:
        return None

    effective_date = revision_date or date.today().isoformat()
    effective_confidence = (
        int(new_confidence_level)
        if new_confidence_level is not None
        else existing.confidence_level
    )
    now = _now_timestamp()

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE topics
            SET revision_count = revision_count + 1,
                last_revised_date = ?,
                confidence_level = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (effective_date, effective_confidence, now, topic_id),
        )
        row = conn.execute("SELECT * FROM topics WHERE id = ?;", (topic_id,)).fetchone()
        return _row_to_topic(row)


def update_topic_after_quiz(
    topic_id: int,
    new_score: float,
    new_confidence_level: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> Optional[TopicRecord]:
    """Update quiz score and mark today as revised after taking an AI quiz."""
    existing = get_topic_by_id(topic_id, db_path=db_path)
    if not existing:
        return None

    today_str = date.today().isoformat()
    effective_confidence = (
        int(new_confidence_level)
        if new_confidence_level is not None
        else existing.confidence_level
    )
    now = _now_timestamp()

    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE topics
            SET quiz_score = ?,
                confidence_level = ?,
                revision_count = revision_count + 1,
                last_revised_date = ?,
                updated_at = ?
            WHERE id = ?;
            """,
            (float(new_score), effective_confidence, today_str, now, topic_id),
        )
        row = conn.execute("SELECT * FROM topics WHERE id = ?;", (topic_id,)).fetchone()
        return _row_to_topic(row)


def delete_topic(topic_id: int, db_path: Optional[Path] = None) -> bool:
    """Delete a topic by ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM topics WHERE id = ?;", (topic_id,))
        return cursor.rowcount > 0


# ==========================================
# Quiz History Operations
# ==========================================

def save_quiz_attempt(
    attempt: QuizSubmitRequest,
    db_path: Optional[Path] = None,
) -> QuizHistoryRecord:
    """Save a completed quiz attempt."""
    score = round((attempt.correct_answers / attempt.total_questions) * 100.0, 1)
    taken_at = _now_timestamp()

    linked_topic_id = attempt.topic_id
    if linked_topic_id is not None and get_topic_by_id(linked_topic_id, db_path=db_path) is None:
        linked_topic_id = None

    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO quiz_history (
                user_id, topic_id, topic_name, score, total_questions,
                correct_answers, difficulty, taken_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                attempt.user_id,
                linked_topic_id,
                attempt.topic_name.strip(),
                score,
                int(attempt.total_questions),
                int(attempt.correct_answers),
                attempt.difficulty,
                taken_at,
            ),
        )
        row = conn.execute("SELECT * FROM quiz_history WHERE id = ?;", (cursor.lastrowid,)).fetchone()
        return _row_to_quiz_history(row)


def get_quiz_history(
    topic_id: Optional[int] = None,
    user_id: Optional[int] = None,
    limit: int = 50,
    db_path: Optional[Path] = None,
) -> list[QuizHistoryRecord]:
    """Return saved quiz attempts ordered newest first."""
    query = "SELECT * FROM quiz_history WHERE 1=1"
    params: list[Any] = []

    if topic_id is not None:
        query += " AND topic_id = ?"
        params.append(topic_id)
    if user_id is not None:
        query += " AND user_id = ?"
        params.append(user_id)

    query += " ORDER BY taken_at DESC, id DESC LIMIT ?;"
    params.append(limit)

    with get_connection(db_path) as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
        return [_row_to_quiz_history(row) for row in rows]


# ==========================================
# Saved Topics Operations (Saved Page)
# ==========================================

def save_topic_bookmark(
    item: SavedTopicCreate,
    db_path: Optional[Path] = None,
) -> SavedTopicRecord:
    """Save a topic for later learning (avoids duplicate saves for same user & topic)."""
    now = _now_timestamp()
    with get_connection(db_path) as conn:
        existing = conn.execute(
            """
            SELECT * FROM saved_topics
            WHERE user_id = ? AND LOWER(topic_name) = LOWER(?)
            LIMIT 1;
            """,
            (item.user_id, item.topic_name.strip()),
        ).fetchone()
        if existing:
            return _row_to_saved_topic(existing)

        cursor = conn.execute(
            """
            INSERT INTO saved_topics (user_id, subject, topic_name, grade_level, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                item.user_id,
                item.subject.strip(),
                item.topic_name.strip(),
                item.grade_level.strip(),
                item.summary.strip(),
                now,
            ),
        )
        row = conn.execute("SELECT * FROM saved_topics WHERE id = ?;", (cursor.lastrowid,)).fetchone()
        return _row_to_saved_topic(row)


def get_saved_topics(user_id: int, db_path: Optional[Path] = None) -> list[SavedTopicRecord]:
    """List all saved topics for a user."""
    with get_connection(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM saved_topics WHERE user_id = ? ORDER BY id DESC;",
            (user_id,),
        ).fetchall()
        return [_row_to_saved_topic(row) for row in rows]


def delete_saved_topic(saved_id: int, db_path: Optional[Path] = None) -> bool:
    """Remove a saved topic bookmark by ID."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM saved_topics WHERE id = ?;", (saved_id,))
        return cursor.rowcount > 0


# ==========================================
# Study Plans Operations (Planning Page)
# ==========================================

def create_study_plan_with_days(
    user_id: int,
    topic_name: str,
    subject: str,
    total_days: int,
    hours_per_day: float,
    start_date_str: str,
    day_items: list[dict[str, str]],
    db_path: Optional[Path] = None,
) -> int:
    """Create a study plan and all its scheduled day rows, returning the new plan ID."""
    now = _now_timestamp()
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO study_plans (user_id, topic_name, subject, total_days, hours_per_day, start_date, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (user_id, topic_name.strip(), subject.strip(), total_days, hours_per_day, start_date_str, now),
        )
        plan_id = cursor.lastrowid

        for idx, item in enumerate(day_items, start=1):
            conn.execute(
                """
                INSERT INTO study_plan_days (
                    plan_id, day_number, scheduled_date, subtopic_title, description, status, completed_date
                )
                VALUES (?, ?, ?, ?, ?, 'pending', NULL);
                """,
                (
                    plan_id,
                    idx,
                    item["scheduled_date"],
                    item["subtopic_title"],
                    item.get("description", ""),
                ),
            )
        return int(plan_id)


def get_study_plans_for_user(user_id: int, db_path: Optional[Path] = None) -> list[dict[str, Any]]:
    """Return raw plan dicts (with nested days) for a user."""
    with get_connection(db_path) as conn:
        plans = conn.execute(
            "SELECT * FROM study_plans WHERE user_id = ? ORDER BY id DESC;",
            (user_id,),
        ).fetchall()

        results: list[dict[str, Any]] = []
        for plan_row in plans:
            plan_dict = dict(plan_row)
            day_rows = conn.execute(
                "SELECT * FROM study_plan_days WHERE plan_id = ? ORDER BY day_number ASC, id ASC;",
                (plan_row["id"],),
            ).fetchall()
            plan_dict["days"] = [_row_to_plan_day(d) for d in day_rows]
            results.append(plan_dict)
        return results


def get_study_plan_by_id(plan_id: int, db_path: Optional[Path] = None) -> Optional[dict[str, Any]]:
    """Return a single raw plan dict (with nested days) by ID."""
    with get_connection(db_path) as conn:
        plan_row = conn.execute("SELECT * FROM study_plans WHERE id = ?;", (plan_id,)).fetchone()
        if not plan_row:
            return None
        plan_dict = dict(plan_row)
        day_rows = conn.execute(
            "SELECT * FROM study_plan_days WHERE plan_id = ? ORDER BY day_number ASC, id ASC;",
            (plan_id,),
        ).fetchall()
        plan_dict["days"] = [_row_to_plan_day(d) for d in day_rows]
        return plan_dict


def update_plan_day(
    day_id: int,
    scheduled_date: Optional[str] = None,
    day_number: Optional[int] = None,
    status: Optional[str] = None,
    completed_date: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> None:
    """Update fields on a single study plan day row."""
    with get_connection(db_path) as conn:
        row = conn.execute("SELECT * FROM study_plan_days WHERE id = ?;", (day_id,)).fetchone()
        if not row:
            return
        conn.execute(
            """
            UPDATE study_plan_days
            SET scheduled_date = ?,
                day_number = ?,
                status = ?,
                completed_date = ?
            WHERE id = ?;
            """,
            (
                scheduled_date if scheduled_date is not None else row["scheduled_date"],
                day_number if day_number is not None else row["day_number"],
                status if status is not None else row["status"],
                completed_date if completed_date is not None else row["completed_date"],
                day_id,
            ),
        )


def replace_pending_plan_days(
    plan_id: int,
    new_total_days: int,
    new_pending_days: list[dict[str, str]],
    db_path: Optional[Path] = None,
) -> None:
    """Update total_days and replace all non-completed days with rescheduled entries."""
    with get_connection(db_path) as conn:
        conn.execute(
            "UPDATE study_plans SET total_days = ? WHERE id = ?;",
            (new_total_days, plan_id),
        )
        conn.execute(
            "DELETE FROM study_plan_days WHERE plan_id = ? AND status != 'completed';",
            (plan_id,),
        )
        for item in new_pending_days:
            conn.execute(
                """
                INSERT INTO study_plan_days (
                    plan_id, day_number, scheduled_date, subtopic_title, description, status, completed_date
                )
                VALUES (?, ?, ?, ?, ?, 'pending', NULL);
                """,
                (
                    plan_id,
                    item["day_number"],
                    item["scheduled_date"],
                    item["subtopic_title"],
                    item.get("description", ""),
                ),
            )


def delete_study_plan(plan_id: int, db_path: Optional[Path] = None) -> bool:
    """Delete a study plan and its scheduled days."""
    with get_connection(db_path) as conn:
        cursor = conn.execute("DELETE FROM study_plans WHERE id = ?;", (plan_id,))
        return cursor.rowcount > 0