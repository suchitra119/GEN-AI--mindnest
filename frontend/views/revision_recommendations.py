"""
Revision Recommendations Page for MindNest.

Shows students exactly when to revise each topic using spaced repetition,
highlights overdue or urgent topics, and displays a personalized
AI-powered study plan and daily study tips.
"""

import html
import streamlit as st

from frontend.api_client import APIClientError, get_recommendations, mark_topic_revised
from frontend.styles import BRAND_COLORS, render_page_hero, risk_badge_html


def _urgency_badge_html(days_until: int, urgency_label: str) -> str:
    """Return a styled pill badge for revision urgency."""
    safe_label = html.escape(urgency_label)
    if days_until < 0:
        return f'<span class="mn-badge mn-badge-high">🔥 {safe_label}</span>'
    if days_until == 0:
        return f'<span class="mn-badge mn-badge-gold">⏰ {safe_label}</span>'
    if days_until <= 2:
        return f'<span class="mn-badge mn-badge-medium">📅 {safe_label}</span>'
    return f'<span class="mn-badge mn-badge-low">✅ {safe_label}</span>'


def render() -> None:
    """Render the Revision Recommendations page."""
    render_page_hero(
        "Revision Recommendations",
        "Know exactly when to revise each topic and get a personalized AI study plan.",
    )

    try:
        fast_data = get_recommendations(use_ai=False)
    except APIClientError as err:
        st.error(str(err))
        return

    schedule = fast_data.get("schedule", [])
    if not schedule:
        st.info(
            "You don't have any topics tracked yet! Add your studied topics in "
            "**My Learning** to receive personalized revision dates and AI study plans."
        )
        return

    # Load or refresh Gemini AI study plan
    if "ai_rec_plan" not in st.session_state:
        with st.spinner("MindNest AI is preparing your personalized revision plan..."):
            try:
                st.session_state["ai_rec_plan"] = get_recommendations(use_ai=True)
            except APIClientError:
                st.session_state["ai_rec_plan"] = fast_data

    col_title, col_refresh = st.columns([3.5, 1.3])
    with col_title:
        st.subheader("Your Personalized AI Study Plan")
    with col_refresh:
        if st.button("✨ Refresh AI Plan", use_container_width=True):
            with st.spinner("Updating AI study recommendations..."):
                try:
                    st.session_state["ai_rec_plan"] = get_recommendations(use_ai=True)
                    st.rerun()
                except APIClientError as err:
                    st.error(str(err))

    ai_plan = st.session_state.get("ai_rec_plan", fast_data)
    ai_badge = (
        '<span class="mn-badge mn-badge-gold">✨ Powered by Google Gemini AI</span>'
        if ai_plan.get("ai_powered")
        else '<span class="mn-badge mn-badge-medium">Smart Study Plan</span>'
    )

    focus_chips = " ".join(
        f'<span class="mn-badge mn-badge-medium" style="margin-right:0.35rem;">🎯 {html.escape(name)}</span>'
        for name in ai_plan.get("priority_focus_topics", [])
    )
    tips_html = "".join(
        f"<li>{html.escape(tip)}</li>" for tip in ai_plan.get("daily_study_tips", [])
    )

    st.markdown(
        f"""
        <div class="mn-card" style="border-left: 5px solid {BRAND_COLORS['violet']};">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.6rem; flex-wrap:wrap; gap:0.5rem;">
                <span style="font-size:1.05rem; font-weight:700; color:{BRAND_COLORS['indigo']};">
                    Today's Strategy
                </span>
                {ai_badge}
            </div>
            <p style="margin-bottom:0.7rem;">{html.escape(ai_plan.get('ai_study_plan_summary', ''))}</p>
            <div style="margin-bottom:0.75rem;">
                <b style="font-size:0.9rem; color:{BRAND_COLORS['indigo']};">Priority Focus Today:</b><br/>
                <div style="margin-top:0.3rem;">{focus_chips or "All topics up to date!"}</div>
            </div>
            <b style="font-size:0.9rem; color:{BRAND_COLORS['indigo']};">Personalized Study Tips:</b>
            <ul style="margin-top:0.3rem; margin-bottom:0;">{tips_html}</ul>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.divider()

    # ------------------------------------------
    # Spaced Repetition Schedule
    # ------------------------------------------
    st.subheader("When to Revise Each Topic")

    filter_choice = st.radio(
        "Filter Schedule",
        ["All Topics", "Due Today & Overdue", "Upcoming"],
        horizontal=True,
    )

    if filter_choice == "Due Today & Overdue":
        visible_items = [item for item in schedule if item["days_until_revision"] <= 0]
    elif filter_choice == "Upcoming":
        visible_items = [item for item in schedule if item["days_until_revision"] > 0]
    else:
        visible_items = schedule

    if not visible_items:
        st.success("Nothing overdue or due right now in this filter! Great job staying ahead.")
        return

    for item in visible_items:
        tid = item["topic_id"]
        urgency_html = _urgency_badge_html(item["days_until_revision"], item["urgency_label"])
        risk_html = risk_badge_html(item["risk_level"])

        col_card, col_btn = st.columns([4.2, 1.2])
        with col_card:
            st.markdown(
                f"""
                <div class="mn-card" style="padding:0.95rem 1.2rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                        <div>
                            <span style="font-size:1.08rem; font-weight:700; color:{BRAND_COLORS['indigo']};">
                                {html.escape(item['topic_name'])}
                            </span>
                            <span style="color:{BRAND_COLORS['violet']}; font-weight:600; font-size:0.9rem;">
                                &nbsp;• {html.escape(item['subject'])}
                            </span>
                        </div>
                        <div style="display:flex; gap:0.4rem; flex-wrap:wrap;">
                            {urgency_html}
                            {risk_html}
                        </div>
                    </div>
                    <div style="margin-top:0.5rem; font-size:0.88rem; color:{BRAND_COLORS['text_muted']};">
                        📅 Recommended Revision Date: <b>{html.escape(item['recommended_revision_date'])}</b> &nbsp;|&nbsp;
                        🧠 Current Retention: <b>{item['retention_score']}%</b>
                    </div>
                    <div style="margin-top:0.4rem; font-size:0.88rem; color:{BRAND_COLORS['text_dark']};">
                        💡 <b>How to revise:</b> {html.escape(item['suggested_method'])}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        with col_btn:
            st.write("")
            if st.button("✅ Mark Revised", key=f"rec_rev_{tid}", type="primary", use_container_width=True):
                try:
                    mark_topic_revised(tid)
                    st.session_state.pop("ai_rec_plan", None)
                    st.success(f"Revised '{item['topic_name']}'! Next review date updated.")
                    st.rerun()
                except APIClientError as err:
                    st.error(str(err))