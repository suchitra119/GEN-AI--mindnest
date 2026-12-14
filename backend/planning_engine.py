"""
Smart Study Planning & Calendar Engine for MindNest.

Handles:
1. Creating AI-powered day-by-day study plans for any topic and duration.
2. Tracking daily completion:
   - Completed on its scheduled day -> 'completed' (Green dot)
   - Missed past scheduled day -> 'missed' (Red dot) and auto-postponed forward
3. Allowing students to resize the number of days anytime.
"""

from datetime import date, timedelta
from pathlib import Path
from typing import Any, Optional

from backend import database
from backend.gemini_service import generate_study_plan_subtopics
from backend.models import (
    StudyPlanCreate,
    StudyPlanDayRecord,
    StudyPlanResponse,
)


def _to_plan_response(plan_dict: dict[str, Any]) -> StudyPlanResponse:
    """Convert a raw plan dictionary from SQLite into a StudyPlanResponse."""
    days: list[StudyPlanDayRecord] = plan_dict["days"]
    completed_count = sum(1 for d in days if d.status == "completed")
    missed_count = sum(1 for d in days if d.status == "missed")
    pending_count = sum(1 for d in days if d.status == "pending")

    return StudyPlanResponse(
        id=plan_dict["id"],
        user_id=plan_dict["user_id"],
        topic_name=plan_dict["topic_name"],
        subject=plan_dict["subject"],
        total_days=int(plan_dict["total_days"]),
        hours_per_day=float(plan_dict["hours_per_day"]),
        start_date=plan_dict["start_date"],
        created_at=plan_dict["created_at"],
        days=days,
        completed_count=completed_count,
        missed_count=missed_count,
        pending_count=pending_count,
    )


def create_plan(
    payload: StudyPlanCreate,
    db_path: Optional[Path] = None,
) -> StudyPlanResponse:
    """Generate daily subtopics with Gemini AI and save a new study plan."""
    start = payload.start_date or date.today()
    subtopics = generate_study_plan_subtopics(
        topic_name=payload.topic_name,
        subject=payload.subject,
        total_days=payload.total_days,
        hours_per_day=payload.hours_per_day,
    )

    day_items: list[dict[str, str]] = []
    for idx, item in enumerate(subtopics):
        sched_date = (start + timedelta(days=idx)).isoformat()
        day_items.append(
            {
                "scheduled_date": sched_date,
                "subtopic_title": item["subtopic_title"],
                "description": item.get("description", ""),
            }
        )

    plan_id = database.create_study_plan_with_days(
        user_id=payload.user_id,
        topic_name=payload.topic_name,
        subject=payload.subject,
        total_days=payload.total_days,
        hours_per_day=payload.hours_per_day,
        start_date_str=start.isoformat(),
        day_items=day_items,
        db_path=db_path,
    )

    plan_dict = database.get_study_plan_by_id(plan_id, db_path=db_path)
    return _to_plan_response(plan_dict)


def sync_plan_missed_days(
    plan_id: int,
    reference_date: Optional[date] = None,
    db_path: Optional[Path] = None,
) -> Optional[StudyPlanResponse]:
    """
    Check for any pending days whose scheduled_date is before today.
    If found:
    - Mark those past dates as 'missed' (Red dot on calendar)
    - Automatically postpone those missed subtopics + remaining pending subtopics
      to consecutive upcoming days starting from today.
    """
    today = reference_date or date.today()
    plan_dict = database.get_study_plan_by_id(plan_id, db_path=db_path)
    if not plan_dict:
        return None

    days: list[StudyPlanDayRecord] = plan_dict["days"]
    past_pending = [
        d for d in days
        if d.status == "pending" and date.fromisoformat(d.scheduled_date) < today
    ]

    if not past_pending:
        return _to_plan_response(plan_dict)

    future_pending = [
        d for d in days
        if d.status == "pending" and date.fromisoformat(d.scheduled_date) >= today
    ]

    # Combine missed subtopics first, followed by upcoming pending subtopics
    to_reschedule = past_pending + future_pending
    occupied_completed_dates = {
        d.scheduled_date for d in days if d.status == "completed"
    }
    max_existing_day_num = max((d.day_number for d in days if d.status != "pending"), default=0)

    with database.get_connection(db_path) as conn:
        # 1. Mark past uncompleted days as 'missed' so Red dots stay on calendar
        for d in past_pending:
            conn.execute(
                "UPDATE study_plan_days SET status = 'missed' WHERE id = ?;",
                (d.id,),
            )

        # 2. Remove old future pending entries before writing postponed schedule
        conn.execute(
            "DELETE FROM study_plan_days WHERE plan_id = ? AND status = 'pending';",
            (plan_id,),
        )

        # 3. Schedule all pending subtopics forward starting from today
        cursor_date = today
        next_day_num = max_existing_day_num + 1
        for item in to_reschedule:
            while cursor_date.isoformat() in occupied_completed_dates:
                cursor_date += timedelta(days=1)

            conn.execute(
                """
                INSERT INTO study_plan_days (
                    plan_id, day_number, scheduled_date, subtopic_title,
                    description, status, completed_date
                )
                VALUES (?, ?, ?, ?, ?, 'pending', NULL);
                """,
                (
                    plan_id,
                    next_day_num,
                    cursor_date.isoformat(),
                    item.subtopic_title,
                    item.description,
                ),
            )
            cursor_date += timedelta(days=1)
            next_day_num += 1

    updated_dict = database.get_study_plan_by_id(plan_id, db_path=db_path)
    return _to_plan_response(updated_dict)


def get_user_plans(
    user_id: int,
    reference_date: Optional[date] = None,
    db_path: Optional[Path] = None,
) -> list[StudyPlanResponse]:
    """Fetch all study plans for a user after syncing any missed days."""
    raw_plans = database.get_study_plans_for_user(user_id, db_path=db_path)
    synced: list[StudyPlanResponse] = []
    for p in raw_plans:
        plan_resp = sync_plan_missed_days(p["id"], reference_date=reference_date, db_path=db_path)
        if plan_resp:
            synced.append(plan_resp)
    return synced


def complete_plan_day(
    plan_id: int,
    day_id: int,
    reference_date: Optional[date] = None,
    db_path: Optional[Path] = None,
) -> StudyPlanResponse:
    """
    Mark a scheduled day as completed (Green dot) ONLY if today matches its scheduled_date.
    """
    today = reference_date or date.today()
    synced = sync_plan_missed_days(plan_id, reference_date=today, db_path=db_path)
    if not synced:
        raise LookupError(f"Study plan {plan_id} not found.")

    target = next((d for d in synced.days if d.id == day_id), None)
    if not target:
        raise LookupError(f"Day {day_id} not found in plan {plan_id}.")

    if target.status == "completed":
        return synced

    if target.scheduled_date != today.isoformat():
        raise ValueError(
            f"You can only complete this task on its scheduled date ({target.scheduled_date})."
        )

    database.update_plan_day(
        day_id=day_id,
        status="completed",
        completed_date=today.isoformat(),
        db_path=db_path,
    )
    updated_dict = database.get_study_plan_by_id(plan_id, db_path=db_path)
    return _to_plan_response(updated_dict)


def resize_plan_days(
    plan_id: int,
    new_total_days: int,
    reference_date: Optional[date] = None,
    db_path: Optional[Path] = None,
) -> StudyPlanResponse:
    """
    Change the number of days allocated to remaining pending topics anytime.
    Keeps completed (Green) and missed (Red) history intact and redistributes
    remaining topics across `new_total_days` starting from today.
    """
    today = reference_date or date.today()
    synced = sync_plan_missed_days(plan_id, reference_date=today, db_path=db_path)
    if not synced:
        raise LookupError(f"Study plan {plan_id} not found.")

    pending_days = [d for d in synced.days if d.status == "pending"]
    history_days = [d for d in synced.days if d.status != "pending"]
    occupied_completed = {d.scheduled_date for d in synced.days if d.status == "completed"}

    # Build new pending subtopics list matching new_total_days
    redistributed: list[dict[str, str]] = []
    if not pending_days:
        # Everything already completed; generate fresh revision days if user adds more days
        fresh = generate_study_plan_subtopics(
            topic_name=f"{synced.topic_name} (Revision)",
            subject=synced.subject,
            total_days=new_total_days,
            hours_per_day=synced.hours_per_day,
        )
        redistributed = fresh
    elif new_total_days == len(pending_days):
        redistributed = [
            {"subtopic_title": d.subtopic_title, "description": d.description}
            for d in pending_days
        ]
    elif new_total_days < len(pending_days):
        # Group remaining subtopics cleanly into fewer days
        chunk_size = len(pending_days) / new_total_days
        for i in range(new_total_days):
            start_idx = int(round(i * chunk_size))
            end_idx = int(round((i + 1) * chunk_size))
            group = pending_days[start_idx:max(start_idx + 1, end_idx)]
            titles = " + ".join(g.subtopic_title for g in group)
            descs = " ".join(g.description for g in group if g.description)
            redistributed.append(
                {
                    "subtopic_title": titles[:140],
                    "description": descs[:400],
                }
            )
    else:
        # Expand into more days by adding spaced revision & quiz practice days
        redistributed = [
            {"subtopic_title": d.subtopic_title, "description": d.description}
            for d in pending_days
        ]
        extra = new_total_days - len(pending_days)
        for j in range(1, extra + 1):
            redistributed.append(
                {
                    "subtopic_title": f"{synced.topic_name} — Practice & Spaced Review #{j}",
                    "description": "Review key notes and take a quick MindNest AI Quiz to lock in retention.",
                }
            )

    max_hist_day_num = max((d.day_number for d in history_days), default=0)

    with database.get_connection(db_path) as conn:
        conn.execute(
            "UPDATE study_plans SET total_days = ? WHERE id = ?;",
            (len(history_days) + new_total_days, plan_id),
        )
        conn.execute(
            "DELETE FROM study_plan_days WHERE plan_id = ? AND status = 'pending';",
            (plan_id,),
        )

        cursor_date = today
        for idx, item in enumerate(redistributed, start=1):
            while cursor_date.isoformat() in occupied_completed:
                cursor_date += timedelta(days=1)

            conn.execute(
                """
                INSERT INTO study_plan_days (
                    plan_id, day_number, scheduled_date, subtopic_title,
                    description, status, completed_date
                )
                VALUES (?, ?, ?, ?, ?, 'pending', NULL);
                """,
                (
                    plan_id,
                    max_hist_day_num + idx,
                    cursor_date.isoformat(),
                    item["subtopic_title"],
                    item.get("description", ""),
                ),
            )
            cursor_date += timedelta(days=1)

    updated_dict = database.get_study_plan_by_id(plan_id, db_path=db_path)
    return _to_plan_response(updated_dict)