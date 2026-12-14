"""
Google Gemini AI Service for MindNest V2.

Connects to the Gemini API using google-genai to provide:
1. Personalized knowledge retention analysis for any topic.
2. Grade-aware AI-generated multiple-choice quizzes.
3. Quick topic revision summaries (for pre-quiz revision & Home learning).
4. Day-by-day study plan subtopic breakdowns (for Planning).
5. Personalized revision recommendations and study tips.

Includes clean offline fallbacks if the API key is missing or rate-limited.
"""

import json
import logging
import re
from typing import Any, Optional

from google import genai
from google.genai import types

from backend.catalog import find_catalog_item
from backend.config import settings
from backend.models import (
    AIRetentionAnalysis,
    QuizGenerateRequest,
    QuizQuestion,
    QuizResponse,
    RevisionRecommendationsResponse,
    RevisionScheduleItem,
    TopicRevisionSummaryRequest,
    TopicRevisionSummaryResponse,
    TopicWithRetention,
)

logger = logging.getLogger(__name__)


def _get_client() -> Optional[genai.Client]:
    """Create a Gemini API client if a valid API key is configured."""
    if not settings.is_gemini_configured():
        return None
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def _extract_json(raw_text: str) -> dict[str, Any]:
    """Parse JSON cleanly even if wrapped in markdown code fences."""
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    return json.loads(cleaned)


def _call_gemini_json(prompt: str, temperature: float = 0.4) -> Optional[dict[str, Any]]:
    """Send a prompt to Gemini requesting structured JSON output."""
    client = _get_client()
    if client is None:
        logger.warning("Gemini API key not configured; using smart fallback.")
        return None

    try:
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=temperature,
            ),
        )
        if not response.text:
            logger.warning("Gemini returned an empty response; using smart fallback.")
            return None
        return _extract_json(response.text)
    except Exception as exc:
        logger.warning("Gemini API call failed (%s); using smart fallback.", type(exc).__name__)
        return None


# ==========================================
# 1. Personalized Retention Analysis
# ==========================================

def analyze_topic_with_ai(topic: TopicWithRetention) -> AIRetentionAnalysis:
    """Generate an AI-powered retention explanation and study steps for one topic."""
    prompt = f"""
You are MindNest, a supportive AI study coach helping a student understand their memory retention.

Student Topic Data:
- Subject: {topic.subject}
- Topic Name: {topic.topic_name}
- Last Studied Date: {topic.study_date}
- Last Revised Date: {topic.last_revised_date or "Not revised yet"}
- Times Revised: {topic.revision_count}
- Days Since Last Review: {topic.days_since_review}
- Latest Quiz Score: {topic.quiz_score}%
- Confidence Level (1-5): {topic.confidence_level}/5
- Calculated Retention Score: {topic.retention_score}%
- Forgetting Risk Level: {topic.risk_level} ({topic.status_label})
- Recommended Next Revision Date: {topic.recommended_revision_date}
- Student Notes: {topic.notes or "None provided"}

Return ONLY a JSON object with these exact keys:
{{
  "summary": "2 clear, encouraging sentences summarizing their retention status for this topic.",
  "why_this_score": "1-2 simple sentences explaining why the retention score is {topic.retention_score}% based on days elapsed, quiz score, confidence, and revisions.",
  "forgetting_risks": [
    "Specific concept or detail in '{topic.topic_name}' students often forget first",
    "Another common mistake or memory gap for '{topic.topic_name}'",
    "One warning sign based on their current score/confidence"
  ],
  "action_steps": [
    "Concrete 10-15 minute revision activity tailored to '{topic.topic_name}'",
    "Active recall or practice method to boost retention",
    "Next milestone before {topic.recommended_revision_date}"
  ]
}}
"""
    data = _call_gemini_json(prompt, temperature=0.4)

    if data and isinstance(data, dict):
        summary = str(data.get("summary", "")).strip()
        why = str(data.get("why_this_score", "")).strip()
        risks = [str(r).strip() for r in data.get("forgetting_risks", []) if str(r).strip()]
        steps = [str(s).strip() for s in data.get("action_steps", []) if str(s).strip()]

        if summary and why and risks and steps:
            return AIRetentionAnalysis(
                topic_id=topic.id,
                topic_name=topic.topic_name,
                retention_score=topic.retention_score,
                risk_level=topic.risk_level,
                recommended_revision_date=topic.recommended_revision_date,
                summary=summary,
                why_this_score=why,
                forgetting_risks=risks[:4],
                action_steps=steps[:4],
                ai_powered=True,
            )

    return AIRetentionAnalysis(
        topic_id=topic.id,
        topic_name=topic.topic_name,
        retention_score=topic.retention_score,
        risk_level=topic.risk_level,
        recommended_revision_date=topic.recommended_revision_date,
        summary=(
            f"Your current retention for '{topic.topic_name}' ({topic.subject}) is "
            f"{topic.retention_score}%, placing it in the {topic.risk_level} forgetting risk zone. "
            f"Scheduled revision by {topic.recommended_revision_date} will lock this knowledge in."
        ),
        why_this_score=(
            f"It has been {topic.days_since_review} day(s) since your last review, with a "
            f"quiz score of {topic.quiz_score}%, confidence {topic.confidence_level}/5, "
            f"and {topic.revision_count} revision(s) completed."
        ),
        forgetting_risks=[
            f"Key definitions and core rules of {topic.topic_name} tend to fade without recall practice.",
            "Lower confidence or longer gaps between reviews accelerate forgetting.",
        ],
        action_steps=[
            f"Spend 10 minutes writing down everything you remember about {topic.topic_name} without notes.",
            "Take an AI Quiz in MindNest to check weak areas immediately.",
            f"Mark this topic as revised on or before {topic.recommended_revision_date}.",
        ],
        ai_powered=False,
    )


# ==========================================
# 2. Quick Revision Summary (Pre-Quiz & Home Learn)
# ==========================================

def generate_topic_revision_summary(
    request: TopicRevisionSummaryRequest,
) -> TopicRevisionSummaryResponse:
    """Generate a short, clear revision summary + key points for any topic and grade."""
    prompt = f"""
You are MindNest, an encouraging tutor giving a quick, crystal-clear revision summary.

Topic: {request.topic_name}
Subject: {request.subject}
Student Level / Grade: {request.grade_level}

Return ONLY a JSON object with these exact keys:
{{
  "summary": "A clear 3-4 sentence explanation of '{request.topic_name}' tailored to {request.grade_level}. Keep it easy to revise quickly.",
  "key_points": [
    "Key point or formula 1",
    "Key point or rule 2",
    "Key point or example 3",
    "Common exam tip or mistake to avoid"
  ]
}}
"""
    data = _call_gemini_json(prompt, temperature=0.35)

    if data and isinstance(data, dict):
        summary = str(data.get("summary", "")).strip()
        points = [str(p).strip() for p in data.get("key_points", []) if str(p).strip()]
        if summary and points:
            return TopicRevisionSummaryResponse(
                topic_name=request.topic_name,
                subject=request.subject,
                grade_level=request.grade_level,
                summary=summary,
                key_points=points[:5],
                ai_powered=True,
            )

    catalog_hit = find_catalog_item(request.topic_name, grade_level=request.grade_level)
    if catalog_hit:
        return TopicRevisionSummaryResponse(
            topic_name=request.topic_name,
            subject=catalog_hit.subject,
            grade_level=catalog_hit.grade_level,
            summary=catalog_hit.short_description,
            key_points=catalog_hit.key_concepts,
            ai_powered=False,
        )

    return TopicRevisionSummaryResponse(
        topic_name=request.topic_name,
        subject=request.subject,
        grade_level=request.grade_level,
        summary=(
            f"Quick revision for '{request.topic_name}' ({request.grade_level}): "
            f"focus on the core definition, key rules or formulas, and one worked example before testing yourself."
        ),
        key_points=[
            f"Understand the main purpose and definition of {request.topic_name}.",
            "Recall the primary steps, rules, or formulas in your own words.",
            "Review common edge cases or mistakes before taking the quiz.",
        ],
        ai_powered=False,
    )


# ==========================================
# 3. Grade-Aware AI Topic Quiz Generator
# ==========================================

def generate_topic_quiz(request: QuizGenerateRequest) -> QuizResponse:
    """Generate a grade-aware topic-wise multiple-choice quiz using Gemini AI."""
    prompt = f"""
You are an expert teacher creating a student-friendly multiple-choice quiz.

Topic Details:
- Subject: {request.subject}
- Topic Name: {request.topic_name}
- Student Grade / Level: {request.grade_level}
- Difficulty: {request.difficulty}
- Number of Questions: {request.num_questions}
- Student Notes to Emphasize (if any): {request.notes or "General core concepts"}

Rules:
1. Create exactly {request.num_questions} clear, accurate multiple-choice questions on '{request.topic_name}' appropriate for {request.grade_level}.
2. Each question must have exactly 4 answer options.
3. "correct_index" must be an integer 0, 1, 2, or 3 pointing to the single best answer.
4. Provide a clear, student-friendly 1-2 sentence "explanation" showing the solution and why the correct answer is right.

Return ONLY a JSON object with this exact structure:
{{
  "questions": [
    {{
      "question_number": 1,
      "question": "Clear question text?",
      "options": ["Option 1", "Option 2", "Option 3", "Option 4"],
      "correct_index": 0,
      "explanation": "Step-by-step solution or brief explanation of why Option 1 is correct."
    }}
  ]
}}
"""
    data = _call_gemini_json(prompt, temperature=0.5)

    parsed_questions: list[QuizQuestion] = []
    if data and isinstance(data.get("questions"), list):
        for idx, item in enumerate(data["questions"][: request.num_questions], start=1):
            if not isinstance(item, dict):
                continue
            q_text = str(item.get("question", "")).strip()
            raw_options = item.get("options", [])
            options = [str(opt).strip() for opt in raw_options if str(opt).strip()][:4]
            explanation = str(item.get("explanation", "Review core concepts for this topic.")).strip()

            try:
                correct_idx = int(item.get("correct_index", 0))
            except (TypeError, ValueError):
                correct_idx = 0

            if q_text and len(options) == 4 and 0 <= correct_idx <= 3:
                parsed_questions.append(
                    QuizQuestion(
                        question_number=idx,
                        question=q_text,
                        options=options,
                        correct_index=correct_idx,
                        explanation=explanation,
                    )
                )

    if parsed_questions:
        return QuizResponse(
            topic_id=request.topic_id,
            topic_name=request.topic_name,
            subject=request.subject,
            grade_level=request.grade_level,
            difficulty=request.difficulty,
            questions=parsed_questions,
            ai_powered=True,
        )

    fallback_bank = [
        QuizQuestion(
            question_number=1,
            question=f"Which active study technique best strengthens long-term retention for {request.topic_name}?",
            options=[
                "Active recall by testing yourself without notes",
                "Passively re-reading the same page once",
                "Highlighting every sentence in the textbook",
                "Waiting a full month before reviewing",
            ],
            correct_index=0,
            explanation="Active recall forces your brain to retrieve information, significantly slowing the forgetting curve.",
        ),
        QuizQuestion(
            question_number=2,
            question=f"When reviewing {request.topic_name} ({request.subject}), what should you focus on first?",
            options=[
                "Only the parts you already know well",
                "Core concepts where your quiz score or confidence is lowest",
                "Skipping practice problems completely",
                "Memorizing page numbers",
            ],
            correct_index=1,
            explanation="Targeting weak areas first gives the fastest boost to both understanding and retention.",
        ),
        QuizQuestion(
            question_number=3,
            question=f"If you can explain {request.topic_name} in simple words to a friend, what does that indicate?",
            options=[
                "You have not studied enough yet",
                "You need to avoid quizzes",
                "Strong conceptual mastery (Feynman Technique)",
                "Your retention score is zero",
            ],
            correct_index=2,
            explanation="Explaining a topic simply confirms true comprehension rather than surface memorization.",
        ),
    ]

    fallback_questions: list[QuizQuestion] = []
    for idx in range(request.num_questions):
        template = fallback_bank[idx % len(fallback_bank)]
        fallback_questions.append(
            QuizQuestion(
                question_number=idx + 1,
                question=template.question,
                options=template.options,
                correct_index=template.correct_index,
                explanation=template.explanation,
            )
        )

    return QuizResponse(
        topic_id=request.topic_id,
        topic_name=request.topic_name,
        subject=request.subject,
        grade_level=request.grade_level,
        difficulty=request.difficulty,
        questions=fallback_questions,
        ai_powered=False,
    )


# ==========================================
# 4. AI Day-by-Day Study Plan Breakdown (Planning)
# ==========================================

def generate_study_plan_subtopics(
    topic_name: str,
    subject: str,
    total_days: int,
    hours_per_day: float,
) -> list[dict[str, str]]:
    """Break a topic into `total_days` progressive daily subtopics using Gemini AI."""
    prompt = f"""
You are MindNest, an expert study planner.

Break down the topic '{topic_name}' (Subject: {subject}) into a clear {total_days}-day study & revision plan.
The student has {hours_per_day} hour(s) per day.

Rules:
1. Return exactly {total_days} sequential day entries.
2. Day 1 should cover fundamentals; middle days should build deeper concepts & practice; the final day should be full revision + practice quiz.
3. Keep each title concise (4-8 words) and each description 1 helpful sentence.

Return ONLY a JSON object:
{{
  "days": [
    {{
      "subtopic_title": "Day topic title",
      "description": "What to study or practice in {hours_per_day} hour(s)."
    }}
  ]
}}
"""
    data = _call_gemini_json(prompt, temperature=0.4)

    parsed_days: list[dict[str, str]] = []
    if data and isinstance(data.get("days"), list):
        for item in data["days"][:total_days]:
            if isinstance(item, dict):
                title = str(item.get("subtopic_title", "")).strip()
                desc = str(item.get("description", "")).strip()
                if title:
                    parsed_days.append({"subtopic_title": title, "description": desc})

    if len(parsed_days) == total_days:
        return parsed_days

    # Fallback / pad if needed
    result: list[dict[str, str]] = []
    for day_idx in range(1, total_days + 1):
        if day_idx - 1 < len(parsed_days):
            result.append(parsed_days[day_idx - 1])
        elif total_days == 1:
            result.append(
                {
                    "subtopic_title": f"Complete Study & Quick Quiz: {topic_name}",
                    "description": f"Cover key concepts of {topic_name} and finish with a short self-quiz ({hours_per_day}h).",
                }
            )
        elif day_idx == 1:
            result.append(
                {
                    "subtopic_title": f"Foundations & Core Concepts of {topic_name}",
                    "description": f"Read overview notes and master key definitions ({hours_per_day}h).",
                }
            )
        elif day_idx == total_days:
            result.append(
                {
                    "subtopic_title": f"Full Revision & AI Practice Quiz: {topic_name}",
                    "description": f"Revise weak spots and test yourself with a MindNest AI Quiz ({hours_per_day}h).",
                }
            )
        else:
            result.append(
                {
                    "subtopic_title": f"{topic_name} — Practice & Deep Dive (Part {day_idx})",
                    "description": f"Solve examples and practice active recall without notes ({hours_per_day}h).",
                }
            )

    return result


# ==========================================
# 5. Personalized Revision Recommendations
# ==========================================

def generate_revision_recommendations(
    topics: list[TopicWithRetention],
    schedule: list[RevisionScheduleItem],
) -> RevisionRecommendationsResponse:
    """Generate an AI-personalized study plan and revision tips across all topics."""
    if not topics:
        return RevisionRecommendationsResponse(
            schedule=[],
            ai_study_plan_summary="Add your first studied topic in 'My Learning' to unlock personalized AI revision plans!",
            daily_study_tips=[
                "Log every topic right after studying along with an initial quiz score.",
                "Rate your confidence honestly (1–5) so MindNest predicts forgetting accurately.",
                "Use short 15-minute daily active-recall reviews instead of last-minute cramming.",
            ],
            priority_focus_topics=[],
            ai_powered=False,
        )

    top_topics_summary = "\n".join(
        f"- {t.topic_name} ({t.subject}): retention {t.retention_score}%, "
        f"quiz {t.quiz_score}%, confidence {t.confidence_level}/5, "
        f"risk {t.risk_level}, due {t.recommended_revision_date}"
        for t in topics[:8]
    )

    prompt = f"""
You are MindNest, a friendly academic coach building a personalized revision plan.

Student's Current Topics (ordered by urgency):
{top_topics_summary}

Return ONLY a JSON object with these exact keys:
{{
  "ai_study_plan_summary": "2-3 clear, motivating sentences summarizing what the student should prioritize today and why.",
  "daily_study_tips": [
    "Personalized tip 1 referencing their actual topics or scores",
    "Personalized tip 2 for improving memory retention",
    "Personalized tip 3 for managing confidence and spaced repetition"
  ],
  "priority_focus_topics": [
    "Most urgent topic name",
    "Second urgent topic name"
  ]
}}
"""
    data = _call_gemini_json(prompt, temperature=0.4)

    if data and isinstance(data, dict):
        summary = str(data.get("ai_study_plan_summary", "")).strip()
        tips = [str(tip).strip() for tip in data.get("daily_study_tips", []) if str(tip).strip()]
        focus = [str(f).strip() for f in data.get("priority_focus_topics", []) if str(f).strip()]

        if summary and tips:
            return RevisionRecommendationsResponse(
                schedule=schedule,
                ai_study_plan_summary=summary,
                daily_study_tips=tips[:4],
                priority_focus_topics=focus[:3] or [item.topic_name for item in schedule[:2]],
                ai_powered=True,
            )

    urgent_names = [item.topic_name for item in schedule[:3]]
    due_count = sum(1 for item in schedule if item.days_until_revision <= 0)

    return RevisionRecommendationsResponse(
        schedule=schedule,
        ai_study_plan_summary=(
            f"You currently have {len(schedule)} tracked topic(s), with {due_count} due or overdue "
            f"for revision. Start with {urgent_names[0]} first to prevent memory decay."
        ),
        daily_study_tips=[
            "Tackle High-risk or Overdue topics in short 15-minute active recall blocks.",
            "Take an AI Quiz immediately after reviewing notes to verify your understanding.",
            "Click 'Mark Revised' after each review so MindNest extends your next spacing interval.",
        ],
        priority_focus_topics=urgent_names,
        ai_powered=False,
    )