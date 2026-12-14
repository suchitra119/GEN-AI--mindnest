"""
HTTP API Client for the MindNest V2 Streamlit Frontend.

Connects all Streamlit pages to the FastAPI V2 backend endpoints:
- User auth, onboarding profile & forgot-password verification
- Built-in curriculum catalog & quick revision summaries
- User-scoped My Learning topics & retention analysis
- Grade-aware AI Quiz generation & quiz history
- Saved bookmarks & smart calendar study planning
"""

import os
from pathlib import Path
from typing import Any, Optional

import requests
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(dotenv_path=BASE_DIR / ".env")

BACKEND_URL: str = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").strip().rstrip("/")


class APIClientError(Exception):
    """Friendly exception raised when a backend request fails."""


def _request(
    method: str,
    endpoint: str,
    params: Optional[dict[str, Any]] = None,
    json_data: Optional[dict[str, Any]] = None,
    timeout: int = 30,
) -> Any:
    """Send an HTTP request to FastAPI and return parsed JSON."""
    url = f"{BACKEND_URL}{endpoint}"
    try:
        response = requests.request(
            method=method,
            url=url,
            params=params,
            json=json_data,
            timeout=timeout,
        )
    except requests.exceptions.ConnectionError as exc:
        raise APIClientError(
            f"Cannot connect to MindNest Backend at {BACKEND_URL}. "
            "Please make sure FastAPI is running (uvicorn backend.main:app --reload)."
        ) from exc
    except requests.exceptions.Timeout as exc:
        raise APIClientError("The server took too long to respond. Please try again.") from exc
    except requests.exceptions.RequestException as exc:
        raise APIClientError(f"Network error while contacting backend: {exc}") from exc

    if response.status_code >= 400:
        detail = response.text
        try:
            err_json = response.json()
            if isinstance(err_json, dict) and "detail" in err_json:
                detail_val = err_json["detail"]
                if isinstance(detail_val, list) and detail_val:
                    detail = str(detail_val[0].get("msg", detail_val))
                else:
                    detail = str(detail_val)
        except ValueError:
            pass
        raise APIClientError(detail)

    return response.json()


# ==========================================
# Health
# ==========================================

def check_health() -> dict[str, Any]:
    """Verify FastAPI is online and check Gemini/SMTP configuration."""
    return _request("GET", "/health", timeout=5)


# ==========================================
# Auth, Profile & Forgot Password
# ==========================================

def signup_user(email: str, password: str, confirm_password: str) -> dict[str, Any]:
    """Create a new account with email and password."""
    return _request(
        "POST",
        "/auth/signup",
        json_data={
            "email": email,
            "password": password,
            "confirm_password": confirm_password,
        },
    )


def login_user(email: str, password: str) -> dict[str, Any]:
    """Sign in with email and password."""
    return _request(
        "POST",
        "/auth/login",
        json_data={"email": email, "password": password},
    )


def google_login(email: str, full_name: str = "") -> dict[str, Any]:
    """Sign in or register via the quick Google Sign-In option."""
    return _request(
        "POST",
        "/auth/google",
        json_data={"email": email, "full_name": full_name},
    )


def get_user(user_id: int) -> dict[str, Any]:
    """Fetch user profile by ID."""
    return _request("GET", f"/auth/user/{user_id}")


def update_user_profile(
    user_id: int,
    full_name: str,
    age: int,
    education_level: str,
    course: str = "",
) -> dict[str, Any]:
    """Save onboarding or updated student profile details."""
    return _request(
        "PUT",
        f"/auth/profile/{user_id}",
        json_data={
            "full_name": full_name,
            "age": age,
            "education_level": education_level,
            "course": course,
        },
    )


def forgot_password(email: str) -> dict[str, Any]:
    """Request a 6-digit password reset code."""
    return _request("POST", "/auth/forgot-password", json_data={"email": email})


def verify_reset_code(email: str, code: str) -> dict[str, Any]:
    """Verify a 6-digit password reset code."""
    return _request(
        "POST",
        "/auth/verify-code",
        json_data={"email": email, "code": code},
    )


def reset_password(
    email: str,
    code: str,
    new_password: str,
    confirm_password: str,
) -> dict[str, Any]:
    """Reset password after verifying the 6-digit code."""
    return _request(
        "POST",
        "/auth/reset-password",
        json_data={
            "email": email,
            "code": code,
            "new_password": new_password,
            "confirm_password": confirm_password,
        },
    )


# ==========================================
# Built-In Catalog & Quick Revision Summary
# ==========================================

def get_catalog_grades() -> list[str]:
    """Return supported class/grade levels."""
    return _request("GET", "/catalog/grades")


def search_catalog(
    query: str = "",
    grade_level: str = "All Classes",
    subject: str = "All Subjects",
) -> list[dict[str, Any]]:
    """Search built-in subject-wise curriculum topics."""
    return _request(
        "GET",
        "/catalog",
        params={"query": query, "grade_level": grade_level, "subject": subject},
    )


def get_catalog_recommendations(
    education_level: str = "",
    course: str = "",
    limit: int = 6,
) -> list[dict[str, Any]]:
    """Fetch personalized Home recommendations for the signed-in user."""
    return _request(
        "GET",
        "/catalog/recommendations",
        params={"education_level": education_level, "course": course, "limit": limit},
    )


def get_topic_revision_summary(
    topic_name: str,
    subject: str = "General",
    grade_level: str = "Others",
) -> dict[str, Any]:
    """Fetch a quick revision summary + key points for any topic."""
    return _request(
        "POST",
        "/topics/revision-summary",
        json_data={
            "topic_name": topic_name,
            "subject": subject,
            "grade_level": grade_level,
        },
        timeout=60,
    )


# ==========================================
# Topics Management (My Learning)
# ==========================================

def get_topics(
    subject: Optional[str] = None,
    user_id: Optional[int] = None,
) -> list[dict[str, Any]]:
    """Fetch studied topics with retention metrics."""
    params: dict[str, Any] = {}
    if subject:
        params["subject"] = subject
    if user_id is not None:
        params["user_id"] = user_id
    return _request("GET", "/topics", params=params or None)


def create_topic(payload: dict[str, Any]) -> dict[str, Any]:
    """Add a new studied topic."""
    return _request("POST", "/topics", json_data=payload)


def update_topic(topic_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    """Update an existing topic."""
    return _request("PUT", f"/topics/{topic_id}", json_data=payload)


def mark_topic_revised(
    topic_id: int,
    new_confidence_level: Optional[int] = None,
) -> dict[str, Any]:
    """Mark a topic as revised today."""
    body: dict[str, Any] = {}
    if new_confidence_level is not None:
        body["new_confidence_level"] = new_confidence_level
    return _request("POST", f"/topics/{topic_id}/revise", json_data=body)


def delete_topic(topic_id: int) -> dict[str, Any]:
    """Delete a topic by ID."""
    return _request("DELETE", f"/topics/{topic_id}")


# ==========================================
# Retention Overview & AI Analysis
# ==========================================

def get_retention_overview(user_id: Optional[int] = None) -> dict[str, Any]:
    """Fetch retention summary metrics and ranked topics."""
    params = {"user_id": user_id} if user_id is not None else None
    return _request("GET", "/retention/overview", params=params)


def analyze_topic_ai(topic_id: int) -> dict[str, Any]:
    """Request personalized Gemini AI retention coaching for one topic."""
    return _request("POST", f"/retention/analyze/{topic_id}", timeout=60)


# ==========================================
# AI Quiz & Quiz History
# ==========================================

def generate_quiz(payload: dict[str, Any]) -> dict[str, Any]:
    """Generate a grade-aware AI multiple-choice quiz."""
    return _request("POST", "/quiz/generate", json_data=payload, timeout=60)


def submit_quiz(payload: dict[str, Any]) -> dict[str, Any]:
    """Submit a finished quiz score to history and update linked topic."""
    return _request("POST", "/quiz/submit", json_data=payload)


def get_quiz_history(
    topic_id: Optional[int] = None,
    user_id: Optional[int] = None,
    limit: int = 50,
) -> list[dict[str, Any]]:
    """Fetch past quiz history."""
    params: dict[str, Any] = {"limit": limit}
    if topic_id is not None:
        params["topic_id"] = topic_id
    if user_id is not None:
        params["user_id"] = user_id
    return _request("GET", "/quiz/history", params=params)


# ==========================================
# Saved Topics (Saved Page)
# ==========================================

def save_topic(
    user_id: int,
    subject: str,
    topic_name: str,
    grade_level: str = "Others",
    summary: str = "",
) -> dict[str, Any]:
    """Save a topic or course for later learning."""
    return _request(
        "POST",
        "/saved",
        json_data={
            "user_id": user_id,
            "subject": subject,
            "topic_name": topic_name,
            "grade_level": grade_level,
            "summary": summary,
        },
    )


def get_saved_topics(user_id: int) -> list[dict[str, Any]]:
    """List all saved topics for a user."""
    return _request("GET", "/saved", params={"user_id": user_id})


def delete_saved_topic(saved_id: int) -> dict[str, Any]:
    """Remove a saved topic bookmark."""
    return _request("DELETE", f"/saved/{saved_id}")


# ==========================================
# Study Planning & Calendar (Planning Page)
# ==========================================

def create_study_plan(payload: dict[str, Any]) -> dict[str, Any]:
    """Create a multi-day study plan."""
    return _request("POST", "/plans", json_data=payload, timeout=60)


def get_study_plans(user_id: int) -> list[dict[str, Any]]:
    """Fetch all study plans for a user."""
    return _request("GET", "/plans", params={"user_id": user_id})


def complete_plan_day(plan_id: int, day_id: int) -> dict[str, Any]:
    """Mark a plan day completed on its scheduled date."""
    return _request("POST", f"/plans/{plan_id}/days/{day_id}/complete")


def resize_plan_days(plan_id: int, new_total_days: int) -> dict[str, Any]:
    """Update the total number of days for an existing plan."""
    return _request(
        "PUT",
        f"/plans/{plan_id}/days",
        json_data={"new_total_days": new_total_days},
    )


def delete_study_plan(plan_id: int) -> dict[str, Any]:
    """Delete a study plan."""
    return _request("DELETE", f"/plans/{plan_id}")


# ==========================================
# Revision Recommendations
# ==========================================

def get_recommendations(
    user_id: Optional[int] = None,
    use_ai: bool = True,
) -> dict[str, Any]:
    """Fetch prioritized revision schedule and AI study tips."""
    params: dict[str, Any] = {"use_ai": use_ai}
    if user_id is not None:
        params["user_id"] = user_id
    timeout = 60 if use_ai else 15
    return _request("GET", "/recommendations", params=params, timeout=timeout)