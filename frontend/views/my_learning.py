"""
My Learning Page for MindNest V2.

Displays all courses and topics the signed-in user has learnt or is still learning,
with Pastel Pista & White cards, status filters, quick AI Quiz launch,
revision tracking, editing, and deletion.
"""

from datetime import date
import html
import streamlit as st

from frontend.api_client import (
    APIClientError,
    create_topic,
    delete_topic,
    get_topics,
    mark_topic_revised,
    update_topic,
)
from frontend.components.auth_ui import get_current_user, trigger_auth_modal
from frontend.styles import (
    BRAND_COLORS,
    render_metric_card,
    render_page_hero,
    risk_badge_html,
)


def _confidence_stars(level: int) -> str:
    """Return visual stars for confidence 1 to 5."""
    return "★" * level + "☆" * (5 - level)


def render() -> None:
    """Render the My Learning page."""
    render_page_hero(
        "My Learning",
        "View and manage every topic you have learned or are currently learning.",
    )

    user = get_current_user()
    if not user:
        st.markdown(
            f"""
            <div class="mn-card" style="background:{BRAND_COLORS['pista_soft']}; text-align:center; padding:1.6rem;">
                <h3 style="margin:0 0 0.4rem 0;">Sign in to view your Learning Library 📚</h3>
                <p style="margin:0; color:{BRAND_COLORS['text_muted']};">
                    Track the topics you are learning, record quiz scores & confidence, and keep your progress saved.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1.5, 1.2, 1.5])
        with c2:
            if st.button("Sign In / Sign Up", type="primary", use_container_width=True):
                trigger_auth_modal("signin")
                st.rerun()
        return

    try:
        topics = get_topics(user_id=user["id"])
    except APIClientError as err:
        st.error(str(err))
        return

    learning_count = sum(1 for t in topics if t.get("status", "Learning") == "Learning")
    completed_count = sum(1 for t in topics if t.get("status") == "Completed")

    m1, m2, m3 = st.columns(3)
    with m1:
        render_metric_card("Total Topics", str(len(topics)), "In your study library", BRAND_COLORS["forest_primary"])
    with m2:
        render_metric_card("Currently Learning", str(learning_count), "Active topics in progress", BRAND_COLORS["pista_accent"])
    with m3:
        render_metric_card("Completed", str(completed_count), "Finished & revising", BRAND_COLORS["success"])

    # ------------------------------------------
    # 1. Add New Studied Topic
    # ------------------------------------------
    with st.expander("➕ Add a New Topic to My Learning", expanded=(len(topics) == 0)):
        with st.form("add_topic_form", clear_on_submit=True):
            col1, col2 = st.columns(2)
            with col1:
                subject = st.text_input("Subject / Course *", placeholder="e.g., Mathematics, Science, Python")
                study_date = st.date_input("Study Date *", value=date.today(), max_value=date.today())
                quiz_score = st.slider("Quiz Score (%)", min_value=0, max_value=100, value=75)

            with col2:
                topic_name = st.text_input("Topic Name *", placeholder="e.g., Quadratic Equations, Loops")
                confidence_level = st.select_slider("Confidence Level (1–5)", options=[1, 2, 3, 4, 5], value=3)
                status_choice = st.radio("Status", ["Learning", "Completed"], horizontal=True)

            notes = st.text_area("Study Notes (Optional)", placeholder="Key concepts, formulas, or reminders...", height=80)

            submitted = st.form_submit_button("Save Topic", type="primary", use_container_width=True)
            if submitted:
                if not subject.strip() or not topic_name.strip():
                    st.warning("Please enter both a **Subject** and a **Topic Name**.")
                else:
                    try:
                        created = create_topic(
                            {
                                "user_id": user["id"],
                                "subject": subject.strip(),
                                "topic_name": topic_name.strip(),
                                "study_date": study_date.isoformat(),
                                "quiz_score": float(quiz_score),
                                "confidence_level": int(confidence_level),
                                "notes": notes.strip(),
                                "status": status_choice,
                            }
                        )
                        st.success(f"Saved **{created['topic_name']}**! Next review: **{created['recommended_revision_date']}**")
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))

    st.divider()

    if not topics:
        st.info("No topics logged yet! Add one above or explore built-in topics on **Home**.")
        return

    # ------------------------------------------
    # 2. Filter & Search Library
    # ------------------------------------------
    subjects = sorted({t["subject"] for t in topics})
    f1, f2, f3, f4 = st.columns([1.1, 1.2, 1.5, 1.2])
    with f1:
        status_filter = st.selectbox("Status", ["All", "Learning", "Completed"])
    with f2:
        subject_filter = st.selectbox("Subject", ["All Subjects"] + subjects)
    with f3:
        search_q = st.text_input("Search", placeholder="Filter by topic or notes...")
    with f4:
        sort_by = st.selectbox(
            "Sort By",
            ["Most Urgent First", "Lowest Retention", "Newest Study Date", "Highest Quiz Score"],
        )

    filtered = topics
    if status_filter != "All":
        filtered = [t for t in filtered if t.get("status", "Learning") == status_filter]
    if subject_filter != "All Subjects":
        filtered = [t for t in filtered if t["subject"] == subject_filter]
    if search_q.strip():
        q = search_q.strip().lower()
        filtered = [
            t
            for t in filtered
            if q in t["topic_name"].lower() or q in t["subject"].lower() or q in t.get("notes", "").lower()
        ]

    if sort_by == "Most Urgent First":
        filtered.sort(key=lambda t: t["priority_score"], reverse=True)
    elif sort_by == "Lowest Retention":
        filtered.sort(key=lambda t: t["retention_score"])
    elif sort_by == "Newest Study Date":
        filtered.sort(key=lambda t: t["study_date"], reverse=True)
    elif sort_by == "Highest Quiz Score":
        filtered.sort(key=lambda t: t["quiz_score"], reverse=True)

    st.caption(f"Showing {len(filtered)} of {len(topics)} topic(s)")

    if not filtered:
        st.warning("No topics match your current filter.")
        return

    for topic in filtered:
        tid = topic["id"]
        risk_badge = risk_badge_html(topic["risk_level"], topic["status_label"])
        t_status = topic.get("status", "Learning")
        status_badge = (
            '<span class="mn-badge mn-badge-low">✅ Completed</span>'
            if t_status == "Completed"
            else '<span class="mn-badge mn-badge-pista">📘 Learning</span>'
        )
        stars = _confidence_stars(topic["confidence_level"])
        safe_notes = html.escape(topic.get("notes", ""))
        notes_html = (
            f"<div style='margin-top:0.45rem; font-size:0.86rem; color:{BRAND_COLORS['text_dark']};'>📝 {safe_notes}</div>"
            if safe_notes
            else ""
        )

        st.markdown(
            f"""
            <div class="mn-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <span style="font-size:1.08rem; font-weight:800; color:{BRAND_COLORS['forest_dark']};">
                            {html.escape(topic['topic_name'])}
                        </span>
                        <span style="color:{BRAND_COLORS['forest_primary']}; font-weight:600; font-size:0.9rem;">
                            &nbsp;• {html.escape(topic['subject'])}
                        </span>
                    </div>
                    <div style="display:flex; gap:0.4rem; flex-wrap:wrap;">
                        {status_badge}
                        {risk_badge}
                    </div>
                </div>
                <div style="margin-top:0.55rem; font-size:0.88rem; color:{BRAND_COLORS['text_muted']}; line-height:1.6;">
                    📅 Studied: <b>{topic['study_date']}</b> &nbsp;|&nbsp;
                    🎯 Quiz Score: <b>{topic['quiz_score']}%</b> &nbsp;|&nbsp;
                    ⭐ Confidence: <b style="color:#D97706;">{stars}</b> ({topic['confidence_level']}/5)
                    <br/>
                    🧠 Retention: <b>{topic['retention_score']}%</b> &nbsp;|&nbsp;
                    🔁 Revisions: <b>{topic['revision_count']}</b> &nbsp;|&nbsp;
                    ⏰ Next Review: <b>{topic['recommended_revision_date']}</b>
                </div>
                {notes_html}
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2, b3, b4 = st.columns([1.2, 1.1, 0.9, 0.9])
        with b1:
            if st.button("✅ Mark Revised", key=f"revise_{tid}", use_container_width=True):
                try:
                    mark_topic_revised(tid)
                    st.rerun()
                except APIClientError as err:
                    st.error(str(err))
        with b2:
            if st.button("✨ AI Quiz", key=f"ml_quiz_{tid}", use_container_width=True):
                st.session_state["prefill_quiz_topic"] = {
                    "topic_id": tid,
                    "topic_name": topic["topic_name"],
                    "subject": topic["subject"],
                    "grade_level": user.get("education_level") or "Others",
                }
                st.session_state["current_page"] = "AI QUIZ"
                st.rerun()
        with b3:
            edit_key = f"show_edit_{tid}"
            if st.button("✏️ Edit", key=f"toggle_edit_{tid}", use_container_width=True):
                st.session_state[edit_key] = not st.session_state.get(edit_key, False)
        with b4:
            confirm_key = f"confirm_del_{tid}"
            if not st.session_state.get(confirm_key, False):
                if st.button("🗑️ Delete", key=f"del_{tid}", use_container_width=True):
                    st.session_state[confirm_key] = True
                    st.rerun()
            else:
                if st.button("⚠️ Confirm", key=f"confirm_btn_{tid}", type="primary", use_container_width=True):
                    try:
                        delete_topic(tid)
                        st.session_state.pop(confirm_key, None)
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))

        if st.session_state.get(f"show_edit_{tid}", False):
            with st.form(f"edit_form_{tid}"):
                ec1, ec2 = st.columns(2)
                with ec1:
                    new_subj = st.text_input("Subject", value=topic["subject"], key=f"esub_{tid}")
                    new_date = st.date_input("Study Date", value=date.fromisoformat(topic["study_date"][:10]), key=f"edate_{tid}")
                    new_score = st.slider("Quiz Score (%)", 0, 100, int(round(topic["quiz_score"])), key=f"escore_{tid}")
                with ec2:
                    new_name = st.text_input("Topic Name", value=topic["topic_name"], key=f"ename_{tid}")
                    new_conf = st.select_slider("Confidence", options=[1, 2, 3, 4, 5], value=topic["confidence_level"], key=f"econf_{tid}")
                    new_status = st.radio(
                        "Status",
                        ["Learning", "Completed"],
                        index=0 if t_status == "Learning" else 1,
                        horizontal=True,
                        key=f"estat_{tid}",
                    )
                new_notes = st.text_area("Notes", value=topic.get("notes", ""), key=f"enotes_{tid}")

                sc1, sc2 = st.columns(2)
                with sc1:
                    save_clicked = st.form_submit_button("Save Changes", type="primary", use_container_width=True)
                with sc2:
                    cancel_clicked = st.form_submit_button("Cancel", use_container_width=True)

                if save_clicked:
                    try:
                        update_topic(
                            tid,
                            {
                                "subject": new_subj.strip(),
                                "topic_name": new_name.strip(),
                                "study_date": new_date.isoformat(),
                                "quiz_score": float(new_score),
                                "confidence_level": int(new_conf),
                                "notes": new_notes.strip(),
                                "status": new_status,
                            },
                        )
                        st.session_state[f"show_edit_{tid}"] = False
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))
                elif cancel_clicked:
                    st.session_state[f"show_edit_{tid}"] = False
                    st.rerun()

        st.write("")