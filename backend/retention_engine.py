"""
Knowledge Retention Engine for MindNest.

Uses an Ebbinghaus-inspired forgetting curve and spaced repetition rules
to calculate current memory retention, forgetting risk, priority order,
and optimal next revision dates for each studied topic.
"""

import math
from datetime import date, timedelta
from typing import Optional

from backend.models import (
    RetentionOverview,
    RevisionScheduleItem,
    TopicRecord,
    TopicWithRetention,
)


def _parse_iso_date(date_str: str) -> date:
    """Safely parse a YYYY-MM-DD string into a date object."""
    return date.fromisoformat(date_str[:10])


def _get_effective_review_date(topic: TopicRecord) -> date:
    """Return the most recent date the student studied or revised the topic."""
    studied = _parse_iso_date(topic.study_date)
    if topic.last_revised_date:
        revised = _parse_iso_date(topic.last_revised_date)
        return max(studied, revised)
    return studied


def _compute_memory_parameters(topic: TopicRecord) -> tuple[float, float]:
    """
    Compute (initial_mastery, memory_strength_days) for a topic.

    - initial_mastery (0.40 to 1.00): how strongly the topic was encoded
      based on quiz score and student confidence.
    - memory_strength_days: how slowly the memory decays over time,
      boosted by quiz performance, confidence, and repeated revisions.
    """
    score_ratio = max(0.0, min(1.0, topic.quiz_score / 100.0))
    confidence_ratio = max(0.0, min(1.0, (topic.confidence_level - 1) / 4.0))

    initial_mastery = 0.40 + (0.45 * score_ratio) + (0.15 * confidence_ratio)

    score_factor = 0.50 + (1.50 * score_ratio)
    confidence_factor = 0.60 + (1.00 * confidence_ratio)
    revision_boost = 1.00 + (min(topic.revision_count, 6) * 0.65)

    memory_strength_days = 6.0 * score_factor * confidence_factor * revision_boost
    return initial_mastery, memory_strength_days


def analyze_topic_retention(
    topic: TopicRecord,
    reference_date: Optional[date] = None,
) -> TopicWithRetention:
    """Calculate current retention score, forgetting risk, and next revision date."""
    today = reference_date or date.today()
    last_review = _get_effective_review_date(topic)
    days_since_review = max(0, (today - last_review).days)

    initial_mastery, memory_strength = _compute_memory_parameters(topic)

    # Ebbinghaus exponential memory decay: R(t) = R0 * e^(-t / S)
    raw_retention = initial_mastery * math.exp(-days_since_review / memory_strength) * 100.0
    retention_score = round(max(5.0, min(100.0, raw_retention)), 1)

    if retention_score >= 70.0:
        risk_level = "Low"
        status_label = "Strong"
    elif retention_score >= 45.0:
        risk_level = "Medium"
        status_label = "Review Soon"
    else:
        risk_level = "High"
        status_label = "Forgetting Risk"

    # Recommend reviewing before retention drops below 65%
    target_threshold = 0.65
    if initial_mastery <= target_threshold:
        optimal_interval_days = 1
    else:
        raw_interval = memory_strength * math.log(initial_mastery / target_threshold)
        optimal_interval_days = max(1, min(60, round(raw_interval)))

    recommended_date = last_review + timedelta(days=optimal_interval_days)
    days_until_revision = (recommended_date - today).days

    # Higher priority score = needs attention sooner
    overdue_penalty = max(0, -days_until_revision) * 4.0
    priority_score = round((100.0 - retention_score) + overdue_penalty, 1)

    return TopicWithRetention(
        **topic.model_dump(),
        days_since_review=days_since_review,
        retention_score=retention_score,
        risk_level=risk_level,
        status_label=status_label,
        recommended_revision_date=recommended_date.isoformat(),
        days_until_revision=days_until_revision,
        priority_score=priority_score,
    )


def build_retention_overview(
    topics: list[TopicRecord],
    reference_date: Optional[date] = None,
) -> RetentionOverview:
    """Analyze all topics and compute dashboard-ready summary statistics."""
    analyzed = [analyze_topic_retention(t, reference_date=reference_date) for t in topics]
    analyzed.sort(key=lambda item: item.priority_score, reverse=True)

    total = len(analyzed)
    if total == 0:
        return RetentionOverview(
            total_topics=0,
            average_retention=0.0,
            average_quiz_score=0.0,
            average_confidence=0.0,
            high_risk_count=0,
            medium_risk_count=0,
            low_risk_count=0,
            due_today_or_overdue_count=0,
            topics=[],
        )

    avg_retention = round(sum(t.retention_score for t in analyzed) / total, 1)
    avg_quiz = round(sum(t.quiz_score for t in analyzed) / total, 1)
    avg_conf = round(sum(t.confidence_level for t in analyzed) / total, 2)

    high_count = sum(1 for t in analyzed if t.risk_level == "High")
    med_count = sum(1 for t in analyzed if t.risk_level == "Medium")
    low_count = sum(1 for t in analyzed if t.risk_level == "Low")
    due_count = sum(1 for t in analyzed if t.days_until_revision <= 0)

    return RetentionOverview(
        total_topics=total,
        average_retention=avg_retention,
        average_quiz_score=avg_quiz,
        average_confidence=avg_conf,
        high_risk_count=high_count,
        medium_risk_count=med_count,
        low_risk_count=low_count,
        due_today_or_overdue_count=due_count,
        topics=analyzed,
    )


def _suggest_study_method(topic: TopicWithRetention) -> str:
    """Recommend a practical revision technique based on score, confidence, and risk."""
    if topic.quiz_score < 60:
        return "Re-read core concepts and take an Easy AI Quiz to rebuild fundamentals."
    if topic.confidence_level <= 2:
        return "Write 3 key takeaways from memory (active recall) and test yourself."
    if topic.risk_level == "High":
        return "Urgent 15-minute active recall + Medium/Hard AI Quiz today."
    if topic.risk_level == "Medium":
        return "Quick 10-minute flash review of notes + 5-question practice quiz."
    return "Light spaced check-in: summarize key ideas without looking at notes."


def build_revision_schedule(
    topics_with_retention: list[TopicWithRetention],
) -> list[RevisionScheduleItem]:
    """Create a prioritized revision schedule sorted from most urgent to least urgent."""
    sorted_topics = sorted(
        topics_with_retention,
        key=lambda t: (t.days_until_revision, -t.priority_score),
    )

    schedule: list[RevisionScheduleItem] = []
    for t in sorted_topics:
        if t.days_until_revision < 0:
            urgency_label = f"Overdue by {abs(t.days_until_revision)} day(s)"
        elif t.days_until_revision == 0:
            urgency_label = "Due Today"
        elif t.days_until_revision <= 2:
            urgency_label = f"Due in {t.days_until_revision} day(s)"
        else:
            urgency_label = f"Scheduled in {t.days_until_revision} days"

        schedule.append(
            RevisionScheduleItem(
                topic_id=t.id,
                subject=t.subject,
                topic_name=t.topic_name,
                retention_score=t.retention_score,
                risk_level=t.risk_level,
                recommended_revision_date=t.recommended_revision_date,
                days_until_revision=t.days_until_revision,
                urgency_label=urgency_label,
                suggested_method=_suggest_study_method(t),
            )
        )

    return schedule