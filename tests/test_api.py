"""
Comprehensive Integration Tests for the MindNest V2 FastAPI Backend.

Covers:
- Health & root endpoints
- User sign-up, login, Google sign-in, onboarding profile & 3-step forgot password
- Built-in subject-wise catalog & quick revision summaries
- Topic CRUD, retention overview & AI analysis
- Saved topics (bookmarks)
- Smart study planning: Green/Red dots, missed-day auto-postponing & resizing days
- Grade-aware AI quiz generation, submission & quiz history
"""

from datetime import date, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend import auth_service, database, gemini_service
from backend.config import Settings
from backend.main import app


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Create a FastAPI TestClient wired to an isolated temporary test database."""
    temp_db = tmp_path / "test_mindnest_v2.db"
    test_settings = Settings(
        DATABASE_PATH=temp_db,
        GEMINI_API_KEY="",
        SMTP_EMAIL="",
        SMTP_PASSWORD="",
    )

    monkeypatch.setattr(database, "settings", test_settings)
    monkeypatch.setattr(gemini_service, "settings", test_settings)
    monkeypatch.setattr(auth_service, "settings", test_settings)

    with TestClient(app) as test_client:
        yield test_client


def test_root_and_health_endpoints(client: TestClient) -> None:
    root_res = client.get("/")
    assert root_res.status_code == 200
    assert root_res.json()["app"] == "MindNest"
    assert root_res.json()["version"] == "2.0.0"

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["status"] == "ok"


def test_signup_login_profile_and_forgot_password(client: TestClient) -> None:
    # 1. Password mismatch rejected
    bad_signup = client.post(
        "/auth/signup",
        json={
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "different123",
        },
    )
    assert bad_signup.status_code == 422

    # 2. Valid signup
    signup_res = client.post(
        "/auth/signup",
        json={
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert signup_res.status_code == 201
    user = signup_res.json()
    user_id = user["id"]
    assert user["onboarding_completed"] is False

    # 3. Duplicate email rejected
    dup_res = client.post(
        "/auth/signup",
        json={
            "email": "student@example.com",
            "password": "password123",
            "confirm_password": "password123",
        },
    )
    assert dup_res.status_code == 400

    # 4. Complete basic details onboarding
    profile_res = client.put(
        f"/auth/profile/{user_id}",
        json={
            "full_name": "Aarav Patel",
            "age": 15,
            "education_level": "Class 10",
            "course": "CBSE Science & Math",
        },
    )
    assert profile_res.status_code == 200
    profile_data = profile_res.json()
    assert profile_data["onboarding_completed"] is True
    assert profile_data["full_name"] == "Aarav Patel"

    # 5. Wrong password fails, right password succeeds
    bad_login = client.post(
        "/auth/login",
        json={"email": "student@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/auth/login",
        json={"email": "student@example.com", "password": "password123"},
    )
    assert good_login.status_code == 200
    assert good_login.json()["id"] == user_id

    # 6. Forgot Password -> Verify Code -> Reset Password
    forgot_res = client.post("/auth/forgot-password", json={"email": "student@example.com"})
    assert forgot_res.status_code == 200
    demo_code = forgot_res.json()["demo_code"]
    assert demo_code is not None and len(demo_code) == 6

    bad_verify = client.post(
        "/auth/verify-code",
        json={"email": "student@example.com", "code": "000000"},
    )
    assert bad_verify.status_code == 400

    good_verify = client.post(
        "/auth/verify-code",
        json={"email": "student@example.com", "code": demo_code},
    )
    assert good_verify.status_code == 200
    assert good_verify.json()["valid"] is True

    reset_res = client.post(
        "/auth/reset-password",
        json={
            "email": "student@example.com",
            "code": demo_code,
            "new_password": "newpassword456",
            "confirm_password": "newpassword456",
        },
    )
    assert reset_res.status_code == 200

    # Old password no longer works; new password works
    old_pw_res = client.post(
        "/auth/login",
        json={"email": "student@example.com", "password": "password123"},
    )
    assert old_pw_res.status_code == 401

    new_pw_res = client.post(
        "/auth/login",
        json={"email": "student@example.com", "password": "newpassword456"},
    )
    assert new_pw_res.status_code == 200


def test_google_login_flow(client: TestClient) -> None:
    res1 = client.post(
        "/auth/google",
        json={"email": "learner@gmail.com", "full_name": "Meera Nair"},
    )
    assert res1.status_code == 200
    assert res1.json()["auth_provider"] == "google"

    res2 = client.post(
        "/auth/google",
        json={"email": "learner@gmail.com", "full_name": "Meera Nair"},
    )
    assert res2.status_code == 200
    assert res2.json()["id"] == res1.json()["id"]


def test_catalog_search_recommendations_and_summary(client: TestClient) -> None:
    grades = client.get("/catalog/grades")
    assert grades.status_code == 200
    assert "Class 10" in grades.json()
    assert "Others" in grades.json()

    class10 = client.get("/catalog", params={"grade_level": "Class 10"})
    assert class10.status_code == 200
    assert len(class10.json()) >= 5

    recs = client.get(
        "/catalog/recommendations",
        params={"education_level": "Class 10", "course": "Mathematics", "limit": 4},
    )
    assert recs.status_code == 200
    assert len(recs.json()) == 4

    summary = client.post(
        "/topics/revision-summary",
        json={
            "topic_name": "Quadratic Equations",
            "subject": "Mathematics",
            "grade_level": "Class 10",
        },
    )
    assert summary.status_code == 200
    assert len(summary.json()["key_points"]) >= 1


def test_topic_crud_and_saved_topics_flow(client: TestClient) -> None:
    user = client.post(
        "/auth/signup",
        json={"email": "u1@example.com", "password": "secret123", "confirm_password": "secret123"},
    ).json()
    uid = user["id"]

    # Create topic
    create_res = client.post(
        "/topics",
        json={
            "user_id": uid,
            "subject": "Python",
            "topic_name": "Decorators",
            "study_date": date.today().isoformat(),
            "quiz_score": 72.0,
            "confidence_level": 3,
            "notes": "Review wrapper syntax",
            "status": "Learning",
        },
    )
    assert create_res.status_code == 201
    topic_id = create_res.json()["id"]

    # List user-scoped topics
    list_res = client.get("/topics", params={"user_id": uid})
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    # Update status to Completed
    upd_res = client.put(f"/topics/{topic_id}", json={"status": "Completed", "quiz_score": 90.0})
    assert upd_res.status_code == 200
    assert upd_res.json()["status"] == "Completed"

    # Save bookmark (Saved page) & prevent duplicates
    save1 = client.post(
        "/saved",
        json={
            "user_id": uid,
            "subject": "Science",
            "topic_name": "Ohm's Law",
            "grade_level": "Class 10",
            "summary": "V = IR relationship",
        },
    )
    assert save1.status_code == 201

    save2 = client.post(
        "/saved",
        json={
            "user_id": uid,
            "subject": "Science",
            "topic_name": "Ohm's Law",
            "grade_level": "Class 10",
        },
    )
    assert save2.status_code == 201
    assert save2.json()["id"] == save1.json()["id"]

    saved_list = client.get("/saved", params={"user_id": uid})
    assert saved_list.status_code == 200
    assert len(saved_list.json()) == 1

    del_saved = client.delete(f"/saved/{save1.json()['id']}")
    assert del_saved.status_code == 200

    del_topic = client.delete(f"/topics/{topic_id}")
    assert del_topic.status_code == 200


def test_study_planning_auto_postpone_green_red_dots_and_resize(client: TestClient) -> None:
    user = client.post(
        "/auth/signup",
        json={"email": "planner@example.com", "password": "secret123", "confirm_password": "secret123"},
    ).json()
    uid = user["id"]

    # Create a 3-day plan starting 2 days ago (so Day 1 and Day 2 are missed)
    start_two_days_ago = (date.today() - timedelta(days=2)).isoformat()
    plan_res = client.post(
        "/plans",
        json={
            "user_id": uid,
            "topic_name": "Trigonometry",
            "subject": "Mathematics",
            "total_days": 3,
            "hours_per_day": 1.5,
            "start_date": start_two_days_ago,
        },
    )
    assert plan_res.status_code == 201
    plan_id = plan_res.json()["id"]

    # Fetching plans syncs missed days -> 2 Red dots (missed) + 3 postponed pending days from today onward
    synced_plans = client.get("/plans", params={"user_id": uid}).json()
    assert len(synced_plans) == 1
    plan = synced_plans[0]
    assert plan["missed_count"] == 2
    assert plan["pending_count"] == 3

    today_str = date.today().isoformat()
    today_day = next(d for d in plan["days"] if d["status"] == "pending" and d["scheduled_date"] == today_str)
    future_day = next(d for d in plan["days"] if d["status"] == "pending" and d["scheduled_date"] > today_str)

    # Cannot complete a future day ahead of time
    early_res = client.post(f"/plans/{plan_id}/days/{future_day['id']}/complete")
    assert early_res.status_code == 400

    # Completing today's day marks it Green dot ('completed')
    comp_res = client.post(f"/plans/{plan_id}/days/{today_day['id']}/complete")
    assert comp_res.status_code == 200
    assert comp_res.json()["completed_count"] == 1
    assert comp_res.json()["pending_count"] == 2

    # Resize remaining days from 2 -> 4 anytime
    resize_res = client.put(f"/plans/{plan_id}/days", json={"new_total_days": 4})
    assert resize_res.status_code == 200
    resized = resize_res.json()
    assert resized["completed_count"] == 1
    assert resized["missed_count"] == 2
    assert resized["pending_count"] == 4


def test_quiz_generate_submit_and_history(client: TestClient) -> None:
    user = client.post(
        "/auth/signup",
        json={"email": "quizzer@example.com", "password": "secret123", "confirm_password": "secret123"},
    ).json()
    uid = user["id"]

    topic_res = client.post(
        "/topics",
        json={
            "user_id": uid,
            "subject": "History",
            "topic_name": "Nationalism in India",
            "study_date": date.today().isoformat(),
            "quiz_score": 60.0,
            "confidence_level": 3,
        },
    )
    topic_id = topic_res.json()["id"]

    gen_res = client.post(
        "/quiz/generate",
        json={
            "topic_id": topic_id,
            "topic_name": "Nationalism in India",
            "subject": "History",
            "grade_level": "Class 10",
            "difficulty": "Medium",
            "num_questions": 4,
        },
    )
    assert gen_res.status_code == 200
    assert len(gen_res.json()["questions"]) == 4

    submit_res = client.post(
        "/quiz/submit",
        json={
            "user_id": uid,
            "topic_id": topic_id,
            "topic_name": "Nationalism in India",
            "total_questions": 4,
            "correct_answers": 3,
            "difficulty": "Medium",
            "new_confidence_level": 4,
        },
    )
    assert submit_res.status_code == 201
    assert submit_res.json()["score"] == 75.0

    updated_topic = client.get(f"/topics/{topic_id}").json()
    assert updated_topic["quiz_score"] == 75.0
    assert updated_topic["revision_count"] == 1

    history_res = client.get("/quiz/history", params={"user_id": uid})
    assert history_res.status_code == 200
    assert len(history_res.json()) == 1
    