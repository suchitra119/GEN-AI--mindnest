"""
Pydantic data models (schemas) for MindNest V2.

Defines validation rules for:
- User accounts, login, onboarding profile & forgot-password codes
- Studied topics, retention metrics & AI analysis
- Topic-wise revision summaries, AI quizzes & quiz history
- Saved topics & day-by-day study plans with calendar tracking
- Built-in subject-wise topic catalog
"""

from datetime import date
from typing import Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


def _clean_email(value: str) -> str:
    cleaned = value.strip().lower()
    if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
        raise ValueError("Please enter a valid email address.")
    return cleaned


# ==========================================
# User Authentication & Profile Models
# ==========================================

class UserSignupRequest(BaseModel):
    """Payload for creating a new MindNest account with Email + Password."""

    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)

    @model_validator(mode="after")
    def passwords_match(self) -> "UserSignupRequest":
        if self.password != self.confirm_password:
            raise ValueError("Password and Confirm Password do not match.")
        return self


class UserLoginRequest(BaseModel):
    """Payload for signing in with Email + Password."""

    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)


class UserGoogleLoginRequest(BaseModel):
    """Payload for quick Google-option sign-in."""

    email: str = Field(..., min_length=5, max_length=150)
    full_name: str = Field(default="", max_length=100)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)


class UserProfileUpdate(BaseModel):
    """Basic student profile details collected after sign-up (or edited later)."""

    full_name: str = Field(..., min_length=1, max_length=100)
    age: int = Field(..., ge=5, le=100)
    education_level: str = Field(..., min_length=1, max_length=80)
    course: str = Field(default="", max_length=120)

    @field_validator("full_name", "education_level")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("course")
    @classmethod
    def strip_course(cls, value: str) -> str:
        return value.strip()


class UserPublic(BaseModel):
    """Safe user object returned to the frontend (never includes password hash)."""

    id: int
    email: str
    full_name: str
    age: Optional[int] = None
    education_level: str
    course: str
    auth_provider: str
    onboarding_completed: bool
    created_at: str


class ForgotPasswordRequest(BaseModel):
    """Request a 6-digit password reset code sent to email."""

    email: str = Field(..., min_length=5, max_length=150)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)


class ForgotPasswordResponse(BaseModel):
    """Result after requesting a password reset code."""

    message: str
    sent_via_email: bool
    demo_code: Optional[str] = None


class VerifyResetCodeRequest(BaseModel):
    """Verify the 6-digit code entered by the user."""

    email: str = Field(..., min_length=5, max_length=150)
    code: str = Field(..., min_length=6, max_length=6)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        return value.strip()


class ResetPasswordRequest(BaseModel):
    """Set a new password after verifying the 6-digit reset code."""

    email: str = Field(..., min_length=5, max_length=150)
    code: str = Field(..., min_length=6, max_length=6)
    new_password: str = Field(..., min_length=6, max_length=128)
    confirm_password: str = Field(..., min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def validate_email(cls, value: str) -> str:
        return _clean_email(value)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        return value.strip()

    @model_validator(mode="after")
    def new_passwords_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("New Password and Confirm Password do not match.")
        return self


# ==========================================
# Topic Models (My Learning)
# ==========================================

class TopicCreate(BaseModel):
    """Data required when a student adds a new studied topic."""

    user_id: Optional[int] = None
    subject: str = Field(..., min_length=1, max_length=100)
    topic_name: str = Field(..., min_length=1, max_length=150)
    study_date: date
    quiz_score: float = Field(..., ge=0.0, le=100.0)
    confidence_level: int = Field(..., ge=1, le=5)
    notes: str = Field(default="", max_length=2000)
    status: Literal["Learning", "Completed"] = "Learning"

    @field_validator("subject", "topic_name")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def strip_notes(cls, value: str) -> str:
        return value.strip()


class TopicUpdate(BaseModel):
    """Optional fields for updating an existing topic."""

    subject: Optional[str] = Field(default=None, min_length=1, max_length=100)
    topic_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    study_date: Optional[date] = None
    quiz_score: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    confidence_level: Optional[int] = Field(default=None, ge=1, le=5)
    notes: Optional[str] = Field(default=None, max_length=2000)
    status: Optional[Literal["Learning", "Completed"]] = None

    @field_validator("subject", "topic_name")
    @classmethod
    def strip_optional_non_empty(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned

    @field_validator("notes")
    @classmethod
    def strip_optional_notes(cls, value: Optional[str]) -> Optional[str]:
        return value.strip() if value is not None else None


class TopicRecord(BaseModel):
    """Topic row as stored in SQLite."""

    id: int
    user_id: Optional[int] = None
    subject: str
    topic_name: str
    study_date: str
    quiz_score: float
    confidence_level: int
    notes: str
    status: str = "Learning"
    revision_count: int
    last_revised_date: Optional[str] = None
    created_at: str
    updated_at: str


class TopicWithRetention(TopicRecord):
    """Topic combined with calculated memory retention and revision timing."""

    days_since_review: int
    retention_score: float
    risk_level: Literal["Low", "Medium", "High"]
    status_label: str
    recommended_revision_date: str
    days_until_revision: int
    priority_score: float


class MarkRevisedRequest(BaseModel):
    """Payload when a student marks a topic as revised."""

    new_confidence_level: Optional[int] = Field(default=None, ge=1, le=5)
    revision_date: Optional[date] = None


# ==========================================
# Retention Overview & AI Analysis Models
# ==========================================

class RetentionOverview(BaseModel):
    """Summary metrics and retention breakdown across studied topics."""

    total_topics: int
    average_retention: float
    average_quiz_score: float
    average_confidence: float
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    due_today_or_overdue_count: int
    topics: list[TopicWithRetention]


class AIRetentionAnalysis(BaseModel):
    """Personalized AI retention analysis for a specific topic."""

    topic_id: int
    topic_name: str
    retention_score: float
    risk_level: str
    recommended_revision_date: str
    summary: str
    why_this_score: str
    forgetting_risks: list[str]
    action_steps: list[str]
    ai_powered: bool


# ==========================================
# Pre-Quiz Revision Summary & AI Quiz Models
# ==========================================

class TopicRevisionSummaryRequest(BaseModel):
    """Request a quick revision summary before starting a quiz or learning a topic."""

    topic_name: str = Field(..., min_length=1, max_length=150)
    subject: str = Field(default="General", max_length=100)
    grade_level: str = Field(default="Others", max_length=80)


class TopicRevisionSummaryResponse(BaseModel):
    """Short revision summary + key points for a topic."""

    topic_name: str
    subject: str
    grade_level: str
    summary: str
    key_points: list[str]
    ai_powered: bool


class QuizGenerateRequest(BaseModel):
    """Request to generate an AI-powered topic-wise quiz."""

    topic_id: Optional[int] = None
    topic_name: str = Field(..., min_length=1, max_length=150)
    subject: str = Field(default="General", max_length=100)
    grade_level: str = Field(default="Others", max_length=80)
    difficulty: Literal["Easy", "Medium", "Hard"] = "Medium"
    num_questions: int = Field(default=5, ge=1, le=15)
    notes: str = Field(default="", max_length=2000)


class QuizQuestion(BaseModel):
    """Single multiple-choice quiz question."""

    question_number: int
    question: str
    options: list[str] = Field(..., min_length=4, max_length=4)
    correct_index: int = Field(..., ge=0, le=3)
    explanation: str


class QuizResponse(BaseModel):
    """Complete generated quiz returned to the frontend."""

    topic_id: Optional[int] = None
    topic_name: str
    subject: str
    grade_level: str = "Others"
    difficulty: str
    questions: list[QuizQuestion]
    ai_powered: bool


class QuizSubmitRequest(BaseModel):
    """Quiz result submitted by the student after completing a quiz."""

    user_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic_name: str = Field(..., min_length=1, max_length=150)
    total_questions: int = Field(..., ge=1, le=20)
    correct_answers: int = Field(..., ge=0, le=20)
    difficulty: str = "Medium"
    new_confidence_level: Optional[int] = Field(default=None, ge=1, le=5)

    @model_validator(mode="after")
    def check_correct_not_exceeding_total(self) -> "QuizSubmitRequest":
        if self.correct_answers > self.total_questions:
            raise ValueError("correct_answers cannot exceed total_questions.")
        return self


class QuizHistoryRecord(BaseModel):
    """Saved quiz attempt stored in SQLite."""

    id: int
    user_id: Optional[int] = None
    topic_id: Optional[int] = None
    topic_name: str
    score: float
    total_questions: int
    correct_answers: int
    difficulty: str
    taken_at: str


# ==========================================
# Saved Topics Models
# ==========================================

class SavedTopicCreate(BaseModel):
    """Save/bookmark a topic or course to learn later."""

    user_id: int
    subject: str = Field(..., min_length=1, max_length=100)
    topic_name: str = Field(..., min_length=1, max_length=150)
    grade_level: str = Field(default="Others", max_length=80)
    summary: str = Field(default="", max_length=1000)


class SavedTopicRecord(BaseModel):
    """Saved topic stored in SQLite."""

    id: int
    user_id: int
    subject: str
    topic_name: str
    grade_level: str
    summary: str
    created_at: str


# ==========================================
# Study Planning & Calendar Models
# ==========================================

class StudyPlanCreate(BaseModel):
    """Create a multi-day study/revision plan for a topic."""

    user_id: int
    topic_name: str = Field(..., min_length=1, max_length=150)
    subject: str = Field(default="General", max_length=100)
    total_days: int = Field(..., ge=1, le=60)
    hours_per_day: float = Field(default=1.0, ge=0.5, le=12.0)
    start_date: Optional[date] = None


class StudyPlanUpdateDays(BaseModel):
    """Change how many days are allocated to an existing plan."""

    new_total_days: int = Field(..., ge=1, le=60)


class StudyPlanDayRecord(BaseModel):
    """A single scheduled day inside a study plan."""

    id: int
    plan_id: int
    day_number: int
    scheduled_date: str
    subtopic_title: str
    description: str
    status: Literal["pending", "completed", "missed"]
    completed_date: Optional[str] = None


class StudyPlanResponse(BaseModel):
    """Full study plan with its scheduled days and status counts."""

    id: int
    user_id: int
    topic_name: str
    subject: str
    total_days: int
    hours_per_day: float
    start_date: str
    created_at: str
    days: list[StudyPlanDayRecord]
    completed_count: int
    missed_count: int
    pending_count: int


# ==========================================
# Built-In Topic Catalog Model
# ==========================================

class CatalogTopicItem(BaseModel):
    """Built-in curriculum topic displayed on Home."""

    grade_level: str
    subject: str
    topic_name: str
    short_description: str
    key_concepts: list[str]


# ==========================================
# Revision Recommendations Models
# ==========================================

class RevisionScheduleItem(BaseModel):
    """Scheduled revision recommendation for a single topic."""

    topic_id: int
    subject: str
    topic_name: str
    retention_score: float
    risk_level: str
    recommended_revision_date: str
    days_until_revision: int
    urgency_label: str
    suggested_method: str


class RevisionRecommendationsResponse(BaseModel):
    """Complete personalized revision plan combining math schedule and AI guidance."""

    schedule: list[RevisionScheduleItem]
    ai_study_plan_summary: str
    daily_study_tips: list[str]
    priority_focus_topics: list[str]
    ai_powered: bool