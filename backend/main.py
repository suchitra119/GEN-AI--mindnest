"""
FastAPI Backend Server for MindNest V2.

Exposes all REST API endpoints for:
- User authentication, onboarding profile & forgot-password verification
- Built-in curriculum catalog & personalized topic recommendations
- Studied topics (My Learning), retention analysis & AI coaching
- Pre-quiz revision summaries, grade-aware AI quizzes & quiz history
- Saved topics (bookmarks) & smart calendar study planning
"""

from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from backend import auth_service, catalog, database, planning_engine
from backend.config import settings
from backend.gemini_service import (
    analyze_topic_with_ai,
    generate_revision_recommendations,
    generate_topic_quiz,
    generate_topic_revision_summary,
)
from backend.models import (
    AIRetentionAnalysis,
    CatalogTopicItem,
    ForgotPasswordRequest,
    ForgotPasswordResponse,
    MarkRevisedRequest,
    QuizGenerateRequest,
    QuizHistoryRecord,
    QuizResponse,
    QuizSubmitRequest,
    ResetPasswordRequest,
    RetentionOverview,
    RevisionRecommendationsResponse,
    SavedTopicCreate,
    SavedTopicRecord,
    StudyPlanCreate,
    StudyPlanResponse,
    StudyPlanUpdateDays,
    TopicCreate,
    TopicRevisionSummaryRequest,
    TopicRevisionSummaryResponse,
    TopicUpdate,
    TopicWithRetention,
    UserGoogleLoginRequest,
    UserLoginRequest,
    UserProfileUpdate,
    UserPublic,
    UserSignupRequest,
    VerifyResetCodeRequest,
)
from backend.retention_engine import (
    analyze_topic_retention,
    build_retention_overview,
    build_revision_schedule,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and migrate SQLite tables on server startup."""
    database.init_db()
    yield


app = FastAPI(
    title="MindNest API",
    description="AI-Powered Knowledge Retention and Personalized Learning Predictor",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ==========================================
# Health & Root Endpoints
# ==========================================

@app.get("/")
def root() -> dict[str, str]:
    """Basic welcome endpoint."""
    return {
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "version": "2.0.0",
        "docs": "/docs",
    }


@app.get("/health")
def health_check() -> dict[str, object]:
    """Check backend status, Gemini AI readiness, and SMTP status."""
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "ai_configured": settings.is_gemini_configured(),
        "smtp_configured": settings.is_smtp_configured(),
        "model": settings.GEMINI_MODEL,
    }


# ==========================================
# Authentication, Profile & Forgot Password
# ==========================================

@app.post("/auth/signup", response_model=UserPublic, status_code=201)
def signup_endpoint(payload: UserSignupRequest) -> UserPublic:
    """Create a new user account with email and password."""
    existing = database.get_user_auth_row_by_email(payload.email)
    if existing:
        raise HTTPException(
            status_code=400,
            detail="An account with this email already exists. Please Sign In instead.",
        )

    pw_hash = auth_service.hash_password(payload.password)
    return database.create_user(
        email=payload.email,
        password_hash=pw_hash,
        auth_provider="email",
    )


@app.post("/auth/login", response_model=UserPublic)
def login_endpoint(payload: UserLoginRequest) -> UserPublic:
    """Authenticate an existing user with email and password."""
    user_row = database.get_user_auth_row_by_email(payload.email)
    if not user_row:
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    if not user_row["password_hash"]:
        raise HTTPException(
            status_code=401,
            detail="This account was created with Google Sign-In. Use 'Continue with Google' or 'Forgot Password' to set a password.",
        )

    if not auth_service.verify_password(payload.password, user_row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    user = database.get_user_by_id(user_row["id"])
    return user


@app.post("/auth/google", response_model=UserPublic)
def google_login_endpoint(payload: UserGoogleLoginRequest) -> UserPublic:
    """Sign in or register quickly via the Google Sign-In option."""
    existing = database.get_user_auth_row_by_email(payload.email)
    if existing:
        return database.get_user_by_id(existing["id"])

    return database.create_user(
        email=payload.email,
        password_hash="",
        auth_provider="google",
        full_name=payload.full_name,
    )


@app.get("/auth/user/{user_id}", response_model=UserPublic)
def get_user_endpoint(user_id: int) -> UserPublic:
    """Fetch user profile by ID."""
    user = database.get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return user


@app.put("/auth/profile/{user_id}", response_model=UserPublic)
def update_profile_endpoint(user_id: int, payload: UserProfileUpdate) -> UserPublic:
    """Save onboarding basic details or update student profile."""
    updated = database.update_user_profile(user_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="User not found.")
    return updated


@app.post("/auth/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password_endpoint(payload: ForgotPasswordRequest) -> ForgotPasswordResponse:
    """Generate and send a 6-digit password reset code to the user's email."""
    existing = database.get_user_auth_row_by_email(payload.email)
    if not existing:
        raise HTTPException(status_code=404, detail="No account found with that email address.")

    code = auth_service.generate_reset_code()
    expires_at = auth_service.get_reset_expiry(minutes=10)
    database.save_reset_code(payload.email, code, expires_at)

    sent_via_email, demo_code = auth_service.send_reset_code_email(payload.email, code)
    msg = (
        f"A 6-digit verification code has been sent to {payload.email}."
        if sent_via_email
        else "Verification code generated (local test mode — configure SMTP in .env for real email)."
    )
    return ForgotPasswordResponse(
        message=msg,
        sent_via_email=sent_via_email,
        demo_code=demo_code,
    )


@app.post("/auth/verify-code")
def verify_reset_code_endpoint(payload: VerifyResetCodeRequest) -> dict[str, object]:
    """Verify that the 6-digit reset code is valid and not expired."""
    row = database.get_valid_reset_code_row(payload.email, payload.code)
    if not row or auth_service.is_code_expired(row["expires_at"]):
        raise HTTPException(status_code=400, detail="Invalid or expired verification code.")
    return {"valid": True, "message": "Code verified! Enter your new password below."}


@app.post("/auth/reset-password")
def reset_password_endpoint(payload: ResetPasswordRequest) -> dict[str, str]:
    """Reset the user's password after validating the 6-digit verification code."""
    row = database.get_valid_reset_code_row(payload.email, payload.code)
    if not row or auth_service.is_code_expired(row["expires_at"]):
        raise HTTPException(status_code=400, detail="Invalid or expired verification code.")

    new_hash = auth_service.hash_password(payload.new_password)
    database.update_user_password(payload.email, new_hash)
    database.mark_reset_code_used(row["id"])
    return {"message": "Password reset successfully! You can now sign in with your new password."}


# ==========================================
# Built-In Topic Catalog & Quick Revision Summary
# ==========================================

@app.get("/catalog/grades", response_model=list[str])
def catalog_grades_endpoint() -> list[str]:
    """Return all supported class/grade levels."""
    return catalog.get_grade_levels()


@app.get("/catalog", response_model=list[CatalogTopicItem])
def catalog_search_endpoint(
    query: str = Query(default=""),
    grade_level: str = Query(default="All Classes"),
    subject: str = Query(default="All Subjects"),
) -> list[CatalogTopicItem]:
    """Search built-in subject-wise curriculum topics."""
    return catalog.search_catalog(query=query, grade_level=grade_level, subject=subject)


@app.get("/catalog/recommendations", response_model=list[CatalogTopicItem])
def catalog_recommendations_endpoint(
    education_level: str = Query(default=""),
    course: str = Query(default=""),
    limit: int = Query(default=6, ge=1, le=20),
) -> list[CatalogTopicItem]:
    """Return personalized Home recommendations based on the user's class and course."""
    return catalog.get_recommendations_for_user(
        education_level=education_level,
        course=course,
        limit=limit,
    )


@app.post("/topics/revision-summary", response_model=TopicRevisionSummaryResponse)
def topic_revision_summary_endpoint(
    payload: TopicRevisionSummaryRequest,
) -> TopicRevisionSummaryResponse:
    """Generate a quick revision summary (for pre-quiz revision or Home topic learning)."""
    return generate_topic_revision_summary(payload)


# ==========================================
# Topic Management Endpoints (My Learning)
# ==========================================

@app.post("/topics", response_model=TopicWithRetention, status_code=201)
def create_topic_endpoint(payload: TopicCreate) -> TopicWithRetention:
    """Add a new studied topic and return it with calculated retention."""
    record = database.create_topic(payload)
    return analyze_topic_retention(record)


@app.get("/topics", response_model=list[TopicWithRetention])
def list_topics_endpoint(
    subject: Optional[str] = Query(default=None),
    user_id: Optional[int] = Query(default=None),
) -> list[TopicWithRetention]:
    """List studied topics with live retention calculations."""
    records = database.get_all_topics(subject=subject, user_id=user_id)
    analyzed = [analyze_topic_retention(r) for r in records]
    analyzed.sort(key=lambda item: item.priority_score, reverse=True)
    return analyzed


@app.get("/topics/{topic_id}", response_model=TopicWithRetention)
def get_topic_endpoint(topic_id: int) -> TopicWithRetention:
    """Get a single topic and its retention stats by ID."""
    record = database.get_topic_by_id(topic_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Topic with ID {topic_id} not found.")
    return analyze_topic_retention(record)


@app.put("/topics/{topic_id}", response_model=TopicWithRetention)
def update_topic_endpoint(topic_id: int, payload: TopicUpdate) -> TopicWithRetention:
    """Update a topic's details, status, quiz score, confidence, or notes."""
    updated = database.update_topic(topic_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail=f"Topic with ID {topic_id} not found.")
    return analyze_topic_retention(updated)


@app.post("/topics/{topic_id}/revise", response_model=TopicWithRetention)
def mark_revised_endpoint(
    topic_id: int,
    payload: Optional[MarkRevisedRequest] = None,
) -> TopicWithRetention:
    """Mark a topic as revised today (or on a specified date)."""
    rev_date = payload.revision_date.isoformat() if payload and payload.revision_date else None
    new_conf = payload.new_confidence_level if payload else None

    updated = database.mark_topic_revised(
        topic_id=topic_id,
        revision_date=rev_date,
        new_confidence_level=new_conf,
    )
    if not updated:
        raise HTTPException(status_code=404, detail=f"Topic with ID {topic_id} not found.")
    return analyze_topic_retention(updated)


@app.delete("/topics/{topic_id}")
def delete_topic_endpoint(topic_id: int) -> dict[str, object]:
    """Delete a topic by ID."""
    deleted = database.delete_topic(topic_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Topic with ID {topic_id} not found.")
    return {"message": "Topic deleted successfully.", "deleted_id": topic_id}


# ==========================================
# Retention Overview & AI Analysis Endpoints
# ==========================================

@app.get("/retention/overview", response_model=RetentionOverview)
def retention_overview_endpoint(
    user_id: Optional[int] = Query(default=None),
) -> RetentionOverview:
    """Return summary retention metrics and topics ranked by forgetting risk."""
    records = database.get_all_topics(user_id=user_id)
    return build_retention_overview(records)


@app.post("/retention/analyze/{topic_id}", response_model=AIRetentionAnalysis)
def analyze_topic_ai_endpoint(topic_id: int) -> AIRetentionAnalysis:
    """Generate personalized Gemini AI retention analysis for a specific topic."""
    record = database.get_topic_by_id(topic_id)
    if not record:
        raise HTTPException(status_code=404, detail=f"Topic with ID {topic_id} not found.")
    topic_with_retention = analyze_topic_retention(record)
    return analyze_topic_with_ai(topic_with_retention)


# ==========================================
# AI Quiz & Quiz History Endpoints
# ==========================================

@app.post("/quiz/generate", response_model=QuizResponse)
def generate_quiz_endpoint(payload: QuizGenerateRequest) -> QuizResponse:
    """Generate a grade-aware AI multiple-choice quiz for any topic."""
    enriched_request = payload
    if payload.topic_id is not None:
        topic_record = database.get_topic_by_id(payload.topic_id)
        if topic_record:
            enriched_request = QuizGenerateRequest(
                topic_id=topic_record.id,
                topic_name=payload.topic_name or topic_record.topic_name,
                subject=payload.subject if payload.subject != "General" else topic_record.subject,
                grade_level=payload.grade_level,
                difficulty=payload.difficulty,
                num_questions=payload.num_questions,
                notes=payload.notes or topic_record.notes,
            )
    return generate_topic_quiz(enriched_request)


@app.post("/quiz/submit", response_model=QuizHistoryRecord, status_code=201)
def submit_quiz_endpoint(payload: QuizSubmitRequest) -> QuizHistoryRecord:
    """Save a completed quiz score and update the linked topic's score & revision."""
    history_record = database.save_quiz_attempt(payload)

    if payload.topic_id is not None:
        database.update_topic_after_quiz(
            topic_id=payload.topic_id,
            new_score=history_record.score,
            new_confidence_level=payload.new_confidence_level,
        )

    return history_record


@app.get("/quiz/history", response_model=list[QuizHistoryRecord])
def quiz_history_endpoint(
    topic_id: Optional[int] = Query(default=None),
    user_id: Optional[int] = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
) -> list[QuizHistoryRecord]:
    """Return past quiz scores ordered newest first."""
    return database.get_quiz_history(topic_id=topic_id, user_id=user_id, limit=limit)


# ==========================================
# Saved Topics Endpoints (Saved Page)
# ==========================================

@app.post("/saved", response_model=SavedTopicRecord, status_code=201)
def save_topic_endpoint(payload: SavedTopicCreate) -> SavedTopicRecord:
    """Bookmark a topic or course for later learning."""
    return database.save_topic_bookmark(payload)


@app.get("/saved", response_model=list[SavedTopicRecord])
def list_saved_topics_endpoint(user_id: int = Query(...)) -> list[SavedTopicRecord]:
    """List all saved topics for a user."""
    return database.get_saved_topics(user_id=user_id)


@app.delete("/saved/{saved_id}")
def delete_saved_topic_endpoint(saved_id: int) -> dict[str, object]:
    """Remove a saved topic bookmark."""
    deleted = database.delete_saved_topic(saved_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Saved item {saved_id} not found.")
    return {"message": "Removed from Saved.", "deleted_id": saved_id}


# ==========================================
# Study Planning & Calendar Endpoints (Planning Page)
# ==========================================

@app.post("/plans", response_model=StudyPlanResponse, status_code=201)
def create_plan_endpoint(payload: StudyPlanCreate) -> StudyPlanResponse:
    """Create a multi-day AI study plan for a topic."""
    return planning_engine.create_plan(payload)


@app.get("/plans", response_model=list[StudyPlanResponse])
def list_plans_endpoint(user_id: int = Query(...)) -> list[StudyPlanResponse]:
    """Fetch all study plans for a user (automatically syncing missed days)."""
    return planning_engine.get_user_plans(user_id=user_id)


@app.post("/plans/{plan_id}/days/{day_id}/complete", response_model=StudyPlanResponse)
def complete_plan_day_endpoint(plan_id: int, day_id: int) -> StudyPlanResponse:
    """Mark a day's topic as completed on its scheduled date (Green dot)."""
    try:
        return planning_engine.complete_plan_day(plan_id=plan_id, day_id=day_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/plans/{plan_id}/days", response_model=StudyPlanResponse)
def resize_plan_days_endpoint(
    plan_id: int,
    payload: StudyPlanUpdateDays,
) -> StudyPlanResponse:
    """Change the number of days allocated to an existing plan anytime."""
    try:
        return planning_engine.resize_plan_days(plan_id=plan_id, new_total_days=payload.new_total_days)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.delete("/plans/{plan_id}")
def delete_plan_endpoint(plan_id: int) -> dict[str, object]:
    """Delete a study plan by ID."""
    deleted = database.delete_study_plan(plan_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Study plan {plan_id} not found.")
    return {"message": "Study plan deleted.", "deleted_id": plan_id}


# ==========================================
# Revision Recommendations Endpoint
# ==========================================

@app.get("/recommendations", response_model=RevisionRecommendationsResponse)
def revision_recommendations_endpoint(
    user_id: Optional[int] = Query(default=None),
    use_ai: bool = Query(default=True),
) -> RevisionRecommendationsResponse:
    """Return prioritized revision schedule and personalized study recommendations."""
    records = database.get_all_topics(user_id=user_id)
    overview = build_retention_overview(records)
    schedule = build_revision_schedule(overview.topics)

    if not use_ai or not overview.topics:
        urgent_names = [item.topic_name for item in schedule[:3]]
        summary = (
            "Add your first studied topic in 'My Learning' to unlock personalized AI revision plans!"
            if not overview.topics
            else (
                f"You have {overview.total_topics} topic(s) tracked with "
                f"{overview.due_today_or_overdue_count} due or overdue for revision."
            )
        )
        return RevisionRecommendationsResponse(
            schedule=schedule,
            ai_study_plan_summary=summary,
            daily_study_tips=[
                "Review High-risk or Overdue topics first using active recall.",
                "Take a quick AI Quiz after revising to verify your memory.",
                "Mark topics as revised to schedule your next spaced repetition date.",
            ],
            priority_focus_topics=urgent_names,
            ai_powered=False,
        )

    return generate_revision_recommendations(overview.topics, schedule)


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host=settings.BACKEND_HOST,
        port=settings.BACKEND_PORT,
        reload=True,
    )