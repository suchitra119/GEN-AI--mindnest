"""
Saved Topics Page for MindNest V2.

Displays all topics and courses the signed-in user saved to learn later,
with quick buttons to Start Learning, take an AI Quiz, create a Study Plan,
or remove from Saved.
"""

import html
import streamlit as st

from frontend.api_client import APIClientError, delete_saved_topic, get_saved_topics
from frontend.components.auth_ui import get_current_user, trigger_auth_modal
from frontend.styles import BRAND_COLORS, render_page_hero


def render() -> None:
    """Render the Saved Topics page."""
    render_page_hero(
        "Saved Topics & Courses",
        "Your personal bookmark list of topics to learn or practice later.",
    )

    user = get_current_user()
    if not user:
        st.markdown(
            f"""
            <div class="mn-card" style="background:{BRAND_COLORS['pista_soft']}; text-align:center; padding:1.6rem;">
                <h3 style="margin:0 0 0.4rem 0;">Sign in to view your Saved Topics 🔖</h3>
                <p style="margin:0; color:{BRAND_COLORS['text_muted']};">
                    Bookmark any topic from Home to build your personal study queue.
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
        saved_items = get_saved_topics(user["id"])
    except APIClientError as err:
        st.error(str(err))
        return

    if not saved_items:
        st.info("You haven't saved any topics yet! Browse topics on **Home** and click **🔖 Save**.")
        if st.button("🏠 Browse Topics on Home", type="primary"):
            st.session_state["current_page"] = "HOME"
            st.rerun()
        return

    st.caption(f"You have {len(saved_items)} saved topic(s)")

    for item in saved_items:
        sid = item["id"]
        safe_title = html.escape(item["topic_name"])
        safe_subj = html.escape(item["subject"])
        safe_grade = html.escape(item["grade_level"])
        safe_summary = html.escape(item.get("summary") or "Ready to learn when you are!")

        st.markdown(
            f"""
            <div class="mn-card">
                <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                    <div>
                        <span style="font-size:1.08rem; font-weight:800; color:{BRAND_COLORS['forest_dark']};">
                            {safe_title}
                        </span>
                        <span style="color:{BRAND_COLORS['forest_primary']}; font-weight:600; font-size:0.9rem;">
                            &nbsp;• {safe_subj}
                        </span>
                    </div>
                    <span class="mn-badge mn-badge-pista">{safe_grade}</span>
                </div>
                <p style="font-size:0.88rem; color:{BRAND_COLORS['text_muted']}; margin:0.45rem 0 0.25rem 0;">
                    {safe_summary}
                </p>
                <div style="font-size:0.78rem; color:{BRAND_COLORS['text_muted']};">
                    🔖 Saved on {html.escape(item['created_at'])}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        b1, b2, b3, b4 = st.columns([1.3, 1.1, 1.1, 0.9])
        with b1:
            if st.button("📖 Start Learning", key=f"saved_learn_{sid}", type="primary", use_container_width=True):
                st.session_state["home_active_topic"] = {
                    "topic_name": item["topic_name"],
                    "subject": item["subject"],
                    "grade_level": item["grade_level"],
                    "short_description": item.get("summary", ""),
                }
                st.session_state.pop("home_lesson_data", None)
                st.session_state["current_page"] = "HOME"
                st.rerun()
        with b2:
            if st.button("✨ AI Quiz", key=f"saved_quiz_{sid}", use_container_width=True):
                st.session_state["prefill_quiz_topic"] = {
                    "topic_name": item["topic_name"],
                    "subject": item["subject"],
                    "grade_level": item["grade_level"],
                }
                st.session_state["current_page"] = "AI QUIZ"
                st.rerun()
        with b3:
            if st.button("📅 Plan It", key=f"saved_plan_{sid}", use_container_width=True):
                st.session_state["prefill_plan_topic"] = {
                    "topic_name": item["topic_name"],
                    "subject": item["subject"],
                }
                st.session_state["current_page"] = "PLANNING"
                st.rerun()
        with b4:
            if st.button("🗑️ Remove", key=f"saved_del_{sid}", use_container_width=True):
                try:
                    delete_saved_topic(sid)
                    st.rerun()
                except APIClientError as err:
                    st.error(str(err))

        st.write("")