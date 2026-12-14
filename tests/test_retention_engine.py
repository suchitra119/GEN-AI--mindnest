"""
Unit tests for MindNest's Knowledge Retention Engine.

Verifies forgetting-curve calculations, risk classification,
spaced-repetition boosts, overview metrics, and revision schedule ordering.
"""

from datetime import date

from backend.models import TopicRecord
from backend.retention_engine import (
    analyze_topic_retention,
    build_retention_overview,
    build_revision_schedule,
)


def _make_topic(
    topic_id: int = 1,
    subject: str = "Computer Science",
    topic_name: str = "Binary Search",
    study_date: str = "2026-11-25",
    quiz_score: float = 80.0,
    confidence_level: int = 4,
    revision_count: int = 0,
    last_revised_date: str | None = None,
) -> TopicRecord:
    """Helper to create a sample TopicRecord for testing."""
    return TopicRecord(
        id=topic_id,
        subject=subject,
        topic_name=topic_name,
        study_date=study_date,
        quiz_score=quiz_score,
        confidence_level=confidence_level,
        notes="",
        revision_count=revision_count,
        last_revised_date=last_revised_date,
        created_at="2026-11-25 10:00:00",
        updated_at="2026-11-25 10:00:00",
    )


def test_fresh_high_score_topic_has_low_risk() -> None:
    ref = date(2026, 11, 30)
    topic = _make_topic(
        study_date="2026-11-30",
        quiz_score=95.0,
        confidence_level=5,
        revision_count=1,
    )
    result = analyze_topic_retention(topic, reference_date=ref)

    assert result.days_since_review == 0
    assert result.retention_score >= 90.0
    assert result.risk_level == "Low"
    assert result.status_label == "Strong"
    assert result.days_until_revision > 0


def test_old_low_score_topic_has_high_forgetting_risk() -> None:
    ref = date(2026, 11, 30)
    topic = _make_topic(
        study_date="2026-11-10",
        quiz_score=40.0,
        confidence_level=1,
        revision_count=0,
    )
    result = analyze_topic_retention(topic, reference_date=ref)

    assert result.days_since_review == 20
    assert result.retention_score < 45.0
    assert result.risk_level == "High"
    assert result.status_label == "Forgetting Risk"
    assert result.days_until_revision < 0  # Overdue for revision


def test_revisions_slow_down_forgetting_curve() -> None:
    ref = date(2026, 11, 30)
    not_revised = _make_topic(
        study_date="2026-11-20",
        quiz_score=75.0,
        confidence_level=3,
        revision_count=0,
    )
    revised_multiple_times = _make_topic(
        study_date="2026-11-20",
        quiz_score=75.0,
        confidence_level=3,
        revision_count=3,
    )

    r_unrevised = analyze_topic_retention(not_revised, reference_date=ref)
    r_revised = analyze_topic_retention(revised_multiple_times, reference_date=ref)

    assert r_revised.retention_score > r_unrevised.retention_score


def test_last_revised_date_resets_elapsed_days() -> None:
    ref = date(2026, 11, 30)
    topic = _make_topic(
        study_date="2026-11-01",
        quiz_score=85.0,
        confidence_level=4,
        revision_count=1,
        last_revised_date="2026-11-29",
    )
    result = analyze_topic_retention(topic, reference_date=ref)

    assert result.days_since_review == 1
    assert result.risk_level == "Low"


def test_build_retention_overview_empty() -> None:
    overview = build_retention_overview([])

    assert overview.total_topics == 0
    assert overview.average_retention == 0.0
    assert overview.topics == []


def test_build_retention_overview_and_schedule_prioritization() -> None:
    ref = date(2026, 11, 30)
    strong_topic = _make_topic(
        topic_id=1,
        topic_name="Loops",
        study_date="2026-11-29",
        quiz_score=92.0,
        confidence_level=5,
        revision_count=1,
    )
    weak_topic = _make_topic(
        topic_id=2,
        topic_name="Dynamic Programming",
        study_date="2026-11-12",
        quiz_score=45.0,
        confidence_level=2,
        revision_count=0,
    )

    overview = build_retention_overview([strong_topic, weak_topic], reference_date=ref)
    assert overview.total_topics == 2
    assert overview.high_risk_count == 1
    assert overview.low_risk_count == 1
    # Most urgent topic should appear first
    assert overview.topics[0].topic_name == "Dynamic Programming"

    schedule = build_revision_schedule(overview.topics)
    assert len(schedule) == 2
    assert schedule[0].topic_name == "Dynamic Programming"
    assert "Overdue" in schedule[0].urgency_label
