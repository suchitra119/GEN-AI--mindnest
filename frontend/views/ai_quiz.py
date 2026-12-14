"""
AI Quiz Page for MindNest V2.

Flow:
1. Enter topic + grade/level (including 'Others') OR click a covered topic below.
2. Pre-quiz check: 'Do you need a quick revision of this topic?' (Yes -> short summary; No -> continue).
3. Ask how many questions the student wants on the topic.
4. Interactive quiz with INSTANT Green ('Correct!') / Red ('Incorrect') feedback
   and solution/explanation immediately after clicking each option.
5. Final score + tiered recommendation ('Well done!', 'Good! Practice more.',
   or 'Well tried! Let's practice more about this topic.') + Quiz History.
"""

import html
import pandas as pd
import streamlit as st

from frontend.api_client import (
    APIClientError,
    generate_quiz,
    get_catalog_grades,
    get_quiz_history,
    get_topic_revision_summary,
    get_topics,
    submit_quiz,
)
from frontend.components.auth_ui import get_current_user
from frontend.styles import BRAND_COLORS, render_page_hero


def _reset_quiz_flow() -> None:
    """Clear active quiz state and return to topic selection."""
    for key in (
        "quiz_stage",
        "quiz_setup",
        "quiz_revision_data",
        "active_quiz",
        "quiz_answers",
        "quiz_saved_attempt",
    ):
        st.session_state.pop(key, None)


def _recommendation_for_score(score: float) -> tuple[str, str, str]:
    """Return (title, message, border_color) based on quiz score tier."""
    if score >= 75.0:
        return (
            "🎉 Well done!",
            "Great mastery on this topic! Keep revising occasionally to keep your memory strong.",
            BRAND_COLORS["success"],
        )
    if score >= 50.0:
        return (
            "👍 Good! Practice more.",
            "You have a solid start, and a little more practice on missed concepts will boost you to mastery.",
            BRAND_COLORS["warning"],
        )
    return (
        "💪 Well tried! Let's practice more about this topic.",
        "Review the explanations above, try a quick revision summary, and take another short quiz soon.",
        BRAND_COLORS["danger"],
    )


def render() -> None:
    """Render the MindNest V2 AI Quiz page."""
    render_page_hero(
        "AI Quiz Studio",
        "Search any topic with your grade, optionally revise first, and get instant answer explanations.",
    )

    user = get_current_user()
    user_id = user["id"] if user else None

    # Handle incoming prefill from Home or My Learning
    prefill = st.session_state.pop("prefill_quiz_topic", None)
    if prefill:
        st.session_state["quiz_setup"] = {
            "topic_id": prefill.get("topic_id"),
            "topic_name": prefill.get("topic_name", ""),
            "subject": prefill.get("subject", "General"),
            "grade_level": prefill.get("grade_level") or (user.get("education_level") if user else "Others"),
            "difficulty": "Medium",
        }
        st.session_state["quiz_stage"] = "ask_revision"
        st.session_state.pop("quiz_revision_data", None)
        st.session_state.pop("active_quiz", None)
        st.session_state.pop("quiz_answers", None)
        st.session_state.pop("quiz_saved_attempt", None)

    stage = st.session_state.get("quiz_stage", "setup")

    try:
        grades = get_catalog_grades()
    except APIClientError as err:
        st.error(str(err))
        return

    grade_options = grades if "Others" in grades else grades + ["Others"]
    user_topics: list[dict] = []
    if user_id is not None:
        try:
            user_topics = get_topics(user_id=user_id)
        except APIClientError:
            user_topics = []

    # ==========================================
    # STAGE 1: SEARCH TOPIC + GRADE + COVERED TOPICS
    # ==========================================
    if stage == "setup":
        st.subheader("Choose a Topic for Your Quiz")

        default_grade = user.get("education_level") if user and user.get("education_level") in grade_options else "Others"
        default_grade_idx = grade_options.index(default_grade)

        c1, c2, c3 = st.columns([2.2, 1.3, 1.0])
        with c1:
            topic_input = st.text_input(
                "Topic Name *",
                placeholder="Search or enter topic name (e.g., Quadratic Equations, Python Loops, Photosynthesis)...",
            )
        with c2:
            grade_input = st.selectbox("Your Grade / Level", grade_options, index=default_grade_idx)
        with c3:
            diff_input = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

        subject_input = st.text_input(
            "Subject (Optional)",
            placeholder="e.g., Mathematics, Science, Computer Science (leave blank for General)",
        )

        if st.button("Continue →", type="primary"):
            if not topic_input.strip():
                st.warning("Please enter a **Topic Name** clearly before continuing.")
            else:
                st.session_state["quiz_setup"] = {
                    "topic_id": None,
                    "topic_name": topic_input.strip(),
                    "subject": subject_input.strip() or "General",
                    "grade_level": grade_input,
                    "difficulty": diff_input,
                }
                st.session_state["quiz_stage"] = "ask_revision"
                st.rerun()

        # Covered topics right below search bar
        st.divider()
        st.subheader("Topics You Have Covered")
        if user_topics:
            st.caption("Click any covered topic below to start a quick revision and quiz:")
            cols = st.columns(3)
            for idx, topic in enumerate(user_topics):
                with cols[idx % 3]:
                    btn_label = f"📘 {topic['topic_name']} ({topic['quiz_score']}%)"
                    if st.button(btn_label, key=f"covered_topic_{topic['id']}", use_container_width=True):
                        st.session_state["quiz_setup"] = {
                            "topic_id": topic["id"],
                            "topic_name": topic["topic_name"],
                            "subject": topic["subject"],
                            "grade_level": user.get("education_level") or "Others",
                            "difficulty": "Medium",
                            "notes": topic.get("notes", ""),
                        }
                        st.session_state["quiz_stage"] = "ask_revision"
                        st.rerun()
        else:
            st.info(
                "Topics you add in **My Learning** will appear here so you can launch quizzes in 1 click!"
                if user
                else "Sign in and log topics in **My Learning** to see your covered topics here for 1-click quizzes."
            )

    # ==========================================
    # STAGE 2: ASK "NEED A REVISION OF THIS TOPIC?"
    # ==========================================
    elif stage == "ask_revision":
        setup = st.session_state["quiz_setup"]
        safe_topic = html.escape(setup["topic_name"])
        safe_grade = html.escape(setup["grade_level"])

        st.markdown(
            f"""
            <div class="mn-card" style="border-left:5px solid {BRAND_COLORS['forest_primary']};">
                <span class="mn-badge mn-badge-pista">{safe_grade} • {html.escape(setup['subject'])}</span>
                <h3 style="margin:0.5rem 0 0.3rem 0;">Do you need a quick revision of "{safe_topic}" before the quiz?</h3>
                <p style="margin:0; color:{BRAND_COLORS['text_muted']};">
                    Click <b>Yes</b> for a short summary of key concepts, or <b>No</b> to jump straight to question setup.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2, b3 = st.columns([1.4, 1.4, 1])
        with b1:
            if st.button("✅ Yes, Show Quick Revision", type="primary", use_container_width=True):
                with st.spinner(f"Preparing a quick revision summary for {setup['topic_name']}..."):
                    try:
                        summary_data = get_topic_revision_summary(
                            topic_name=setup["topic_name"],
                            subject=setup["subject"],
                            grade_level=setup["grade_level"],
                        )
                        st.session_state["quiz_revision_data"] = summary_data
                        st.session_state["quiz_stage"] = "show_revision"
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))
        with b2:
            if st.button("🚀 No, Proceed to Quiz", use_container_width=True):
                st.session_state["quiz_stage"] = "ask_count"
                st.rerun()
        with b3:
            if st.button("← Change Topic", use_container_width=True):
                _reset_quiz_flow()
                st.rerun()

    # ==========================================
    # STAGE 3: SHORT REVISION SUMMARY (IF USER CLICKED YES)
    # ==========================================
    elif stage == "show_revision":
        setup = st.session_state["quiz_setup"]
        rev = st.session_state["quiz_revision_data"]
        points_html = "".join(f"<li>{html.escape(pt)}</li>" for pt in rev.get("key_points", []))

        st.markdown(
            f"""
            <div class="mn-card" style="border-left:5px solid {BRAND_COLORS['pista_accent']};">
                <span class="mn-badge mn-badge-pista">Quick Revision • {html.escape(setup['grade_level'])}</span>
                <h3 style="margin:0.45rem 0 0.4rem 0;">📖 {html.escape(rev['topic_name'])}</h3>
                <p style="line-height:1.6;">{html.escape(rev['summary'])}</p>
                <b>Key Points to Remember:</b>
                <ul style="margin-top:0.3rem; margin-bottom:0;">{points_html}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns([1.8, 1])
        with c1:
            if st.button("Ready! Choose Number of Questions →", type="primary", use_container_width=True):
                st.session_state["quiz_stage"] = "ask_count"
                st.rerun()
        with c2:
            if st.button("← Back", use_container_width=True):
                st.session_state["quiz_stage"] = "ask_revision"
                st.rerun()

    # ==========================================
    # STAGE 4: ASK NUMBER OF QUESTIONS & GENERATE QUIZ
    # ==========================================
    elif stage == "ask_count":
        setup = st.session_state["quiz_setup"]
        st.markdown(
            f"""
            <div class="mn-card">
                <span class="mn-badge mn-badge-pista">{html.escape(setup['grade_level'])} • {html.escape(setup['subject'])}</span>
                <h3 style="margin:0.45rem 0 0.25rem 0;">How many questions would you like on "{html.escape(setup['topic_name'])}"?</h3>
            </div>
            """,
            unsafe_allow_html=True,
        )

        c1, c2 = st.columns(2)
        with c1:
            num_q = st.number_input("Number of Questions (1 to 15)", min_value=1, max_value=15, value=5, step=1)
        with c2:
            diff_choice = st.selectbox(
                "Difficulty",
                ["Easy", "Medium", "Hard"],
                index=["Easy", "Medium", "Hard"].index(setup.get("difficulty", "Medium")),
            )

        b1, b2 = st.columns([1.6, 1])
        with b1:
            if st.button("✨ Generate Quiz Now", type="primary", use_container_width=True):
                with st.spinner(f"Generating {num_q} {diff_choice} questions on {setup['topic_name']}..."):
                    try:
                        quiz_data = generate_quiz(
                            {
                                "topic_id": setup.get("topic_id"),
                                "topic_name": setup["topic_name"],
                                "subject": setup["subject"],
                                "grade_level": setup["grade_level"],
                                "difficulty": diff_choice,
                                "num_questions": int(num_q),
                                "notes": setup.get("notes", ""),
                            }
                        )
                        st.session_state["quiz_counter"] = st.session_state.get("quiz_counter", 0) + 1
                        st.session_state["active_quiz"] = quiz_data
                        st.session_state["quiz_answers"] = {}
                        st.session_state.pop("quiz_saved_attempt", None)
                        st.session_state["quiz_stage"] = "taking"
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))
        with b2:
            if st.button("← Change Topic", use_container_width=True):
                _reset_quiz_flow()
                st.rerun()

    # ==========================================
    # STAGE 5: INTERACTIVE QUIZ WITH INSTANT GREEN/RED FEEDBACK
    # ==========================================
    elif stage == "taking":
        quiz = st.session_state["active_quiz"]
        quiz_uid = st.session_state.get("quiz_counter", 1)
        answers: dict[int, int] = st.session_state.setdefault("quiz_answers", {})
        questions = quiz["questions"]

        c_head, c_reset = st.columns([3.5, 1.2])
        with c_head:
            st.markdown(
                f"### {html.escape(quiz['topic_name'])} "
                f"<span class='mn-badge mn-badge-pista'>{html.escape(quiz['grade_level'])} • {html.escape(quiz['difficulty'])}</span>",
                unsafe_allow_html=True,
            )
            st.caption(f"Answered {len(answers)} of {len(questions)} questions — click an option to see instant feedback!")
        with c_reset:
            if st.button("✕ Exit Quiz", use_container_width=True):
                _reset_quiz_flow()
                st.rerun()

        st.write("")

        for q in questions:
            q_num = q["question_number"]
            chosen_idx = answers.get(q_num)
            correct_idx = q["correct_index"]

            st.markdown(
                f"""
                <div class="mn-card" style="padding:0.95rem 1.2rem; margin-bottom:0.45rem;">
                    <div style="font-weight:700; font-size:1.02rem; color:{BRAND_COLORS['forest_dark']};">
                        Q{q_num}. {html.escape(q['question'])}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            option_labels = ["A", "B", "C", "D"]
            if chosen_idx is None:
                # Not answered yet: clickable option buttons
                for opt_i, opt_text in enumerate(q["options"]):
                    if st.button(
                        f"{option_labels[opt_i]}) {opt_text}",
                        key=f"q_{quiz_uid}_{q_num}_opt_{opt_i}",
                        use_container_width=True,
                    ):
                        answers[q_num] = opt_i
                        st.session_state["quiz_answers"] = answers
                        st.rerun()
            else:
                # Already answered: show locked options + immediate Green or Red feedback!
                for opt_i, opt_text in enumerate(q["options"]):
                    prefix = "👉 " if opt_i == chosen_idx else "   "
                    st.button(
                        f"{prefix}{option_labels[opt_i]}) {opt_text}",
                        key=f"q_{quiz_uid}_{q_num}_locked_{opt_i}",
                        disabled=True,
                        use_container_width=True,
                    )

                safe_exp = html.escape(q["explanation"])
                if chosen_idx == correct_idx:
                    st.markdown(
                        f"""
                        <div style="background:#ECFDF5; border:1.5px solid #16A34A; border-radius:12px; padding:0.85rem 1rem; margin:0.35rem 0 0.9rem 0;">
                            <div style="color:#15803D; font-weight:800; font-size:0.98rem;">✅ Correct!</div>
                            <div style="color:#14532D; font-size:0.9rem; margin-top:0.25rem;">
                                <b>Solution & Explanation:</b> {safe_exp}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    correct_text = html.escape(q["options"][correct_idx])
                    st.markdown(
                        f"""
                        <div style="background:#FEF2F2; border:1.5px solid #DC2626; border-radius:12px; padding:0.85rem 1rem; margin:0.35rem 0 0.9rem 0;">
                            <div style="color:#B91C1C; font-weight:800; font-size:0.98rem;">❌ Incorrect</div>
                            <div style="color:#7F1D1D; font-size:0.9rem; margin-top:0.25rem;">
                                <b>Correct Answer:</b> {option_labels[correct_idx]}) {correct_text}<br/>
                                <b>Explanation:</b> {safe_exp}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
            st.write("")

        # Once all questions are answered, automatically save & display final score + recommendation!
        if len(answers) == len(questions):
            correct_count = sum(1 for q in questions if answers.get(q["question_number"]) == q["correct_index"])
            total_q = len(questions)
            score_pct = round((correct_count / total_q) * 100.0, 1)

            if "quiz_saved_attempt" not in st.session_state:
                try:
                    saved = submit_quiz(
                        {
                            "user_id": user_id,
                            "topic_id": quiz.get("topic_id"),
                            "topic_name": quiz["topic_name"],
                            "total_questions": total_q,
                            "correct_answers": correct_count,
                            "difficulty": quiz["difficulty"],
                        }
                    )
                    st.session_state["quiz_saved_attempt"] = saved
                except APIClientError as err:
                    st.error(str(err))

            rec_title, rec_msg, rec_color = _recommendation_for_score(score_pct)
            if score_pct >= 75.0:
                st.balloons()

            st.markdown(
                f"""
                <div class="mn-card" style="border-top:6px solid {rec_color}; text-align:center; padding:1.4rem;">
                    <h2 style="margin:0; color:{BRAND_COLORS['forest_dark']};">
                        Your Score: {score_pct}% ({correct_count} / {total_q})
                    </h2>
                    <h3 style="margin:0.6rem 0 0.25rem 0; color:{rec_color};">{rec_title}</h3>
                    <p style="margin:0; color:{BRAND_COLORS['text_muted']}; font-size:0.95rem;">
                        {rec_msg}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if st.button("🔄 Start Another Quiz", type="primary", use_container_width=True):
                _reset_quiz_flow()
                st.rerun()

    # ==========================================
    # QUIZ SCORE HISTORY
    # ==========================================
    st.divider()
    st.subheader("Your Quiz History")
    try:
        history = get_quiz_history(user_id=user_id, limit=30)
    except APIClientError as err:
        st.error(str(err))
        return

    if not history:
        st.info("No completed quizzes yet. Try a quiz above!")
    else:
        df_hist = pd.DataFrame(history)[
            ["topic_name", "difficulty", "correct_answers", "total_questions", "score", "taken_at"]
        ].rename(
            columns={
                "topic_name": "Topic",
                "difficulty": "Difficulty",
                "correct_answers": "Correct",
                "total_questions": "Total",
                "score": "Score (%)",
                "taken_at": "Completed At",
            }
        )
        st.dataframe(df_hist, use_container_width=True, hide_index=True)