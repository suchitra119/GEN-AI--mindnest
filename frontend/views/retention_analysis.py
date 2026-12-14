"""
Retention Analysis & Revision Insights Page for MindNest V2.

Restyled in Pastel Pista & White and scoped to the signed-in user:
- Tab 1: Forgetting Risk overview, 14-day projection curve & Gemini AI topic coaching
- Tab 2: Prioritized Spaced-Repetition Revision Schedule & AI study recommendations
"""

import html
import math
from datetime import date, timedelta

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import (
    APIClientError,
    analyze_topic_ai,
    get_recommendations,
    get_retention_overview,
    mark_topic_revised,
)
from frontend.components.auth_ui import get_current_user, trigger_auth_modal
from frontend.styles import (
    BRAND_COLORS,
    render_metric_card,
    render_page_hero,
    retention_color,
    risk_badge_html,
)


def _project_forgetting_curves(topic: dict, days: int = 14) -> tuple[list[str], list[float], list[float]]:
    """Build a 14-day projection comparing current decay vs. revising today."""
    score_ratio = max(0.0, min(1.0, float(topic["quiz_score"]) / 100.0))
    conf_ratio = max(0.0, min(1.0, (int(topic["confidence_level"]) - 1) / 4.0))
    initial_mastery = 0.40 + (0.45 * score_ratio) + (0.15 * conf_ratio)

    score_factor = 0.50 + (1.50 * score_ratio)
    conf_factor = 0.60 + (1.00 * conf_ratio)

    rev_count = int(topic.get("revision_count", 0))
    days_elapsed_now = int(topic.get("days_since_review", 0))

    strength_now = 6.0 * score_factor * conf_factor * (1.0 + min(rev_count, 6) * 0.65)
    strength_after_rev = 6.0 * score_factor * conf_factor * (1.0 + min(rev_count + 1, 6) * 0.65)

    today = date.today()
    date_labels: list[str] = []
    no_rev_curve: list[float] = []
    with_rev_curve: list[float] = []

    for d in range(days + 1):
        date_labels.append((today + timedelta(days=d)).strftime("%b %d"))
        r_without = initial_mastery * math.exp(-(days_elapsed_now + d) / strength_now) * 100.0
        r_with = initial_mastery * math.exp(-d / strength_after_rev) * 100.0
        no_rev_curve.append(round(max(5.0, min(100.0, r_without)), 1))
        with_rev_curve.append(round(max(5.0, min(100.0, r_with)), 1))

    return date_labels, no_rev_curve, with_rev_curve


def render() -> None:
    """Render the Retention Analysis & Revision Insights page."""
    render_page_hero(
        "Retention Analysis",
        "Predict which topics you may forget soon, view your forgetting curve, and get AI revision advice.",
    )

    user = get_current_user()
    if not user:
        st.markdown(
            f"""
            <div class="mn-card" style="background:{BRAND_COLORS['pista_soft']}; text-align:center; padding:1.6rem;">
                <h3 style="margin:0 0 0.4rem 0;">Sign in to view your Retention Analysis 🧠</h3>
                <p style="margin:0; color:{BRAND_COLORS['text_muted']};">
                    Analyze your forgetting curve, detect at-risk topics early, and get Gemini AI revision schedules.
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

    user_id = user["id"]

    try:
        overview = get_retention_overview(user_id=user_id)
    except APIClientError as err:
        st.error(str(err))
        return

    topics = overview.get("topics", [])
    if not topics:
        st.info("No studied topics tracked yet! Log a topic in **My Learning** or from **Home** to see your retention analysis.")
        return

    # ------------------------------------------
    # Summary KPI Row
    # ------------------------------------------
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card(
            "Average Retention",
            f"{overview.get('average_retention', 0.0)}%",
            "Overall memory health",
            retention_color(overview.get("average_retention", 0.0)),
        )
    with c2:
        render_metric_card(
            "High Risk (<45%)",
            str(overview.get("high_risk_count", 0)),
            "Revise immediately",
            BRAND_COLORS["danger"],
        )
    with c3:
        render_metric_card(
            "Review Soon (45–69%)",
            str(overview.get("medium_risk_count", 0)),
            "Starting to fade",
            BRAND_COLORS["warning"],
        )
    with c4:
        render_metric_card(
            "Strong (70%+)",
            str(overview.get("low_risk_count", 0)),
            "Well retained",
            BRAND_COLORS["success"],
        )

    tab_curve, tab_schedule = st.tabs(["🧠 Forgetting Curve & AI Diagnosis", "📅 Revision Schedule & AI Tips"])

    # ==========================================
    # TAB 1: FORGETTING CURVE & AI DIAGNOSIS
    # ==========================================
    with tab_curve:
        st.subheader("All Topics Ranked by Forgetting Risk")
        df_table = pd.DataFrame(topics)[
            [
                "subject",
                "topic_name",
                "days_since_review",
                "quiz_score",
                "confidence_level",
                "retention_score",
                "risk_level",
                "recommended_revision_date",
            ]
        ].rename(
            columns={
                "subject": "Subject",
                "topic_name": "Topic",
                "days_since_review": "Days Elapsed",
                "quiz_score": "Quiz Score (%)",
                "confidence_level": "Confidence (1-5)",
                "retention_score": "Retention (%)",
                "risk_level": "Risk",
                "recommended_revision_date": "Next Review Date",
            }
        )
        st.dataframe(df_table, use_container_width=True, hide_index=True)

        st.divider()
        st.subheader("14-Day Forgetting Curve & AI Coach")

        topic_options = {
            f"{t['topic_name']} ({t['subject']}) — {t['retention_score']}% [{t['risk_level']} Risk]": t
            for t in topics
        }
        selected_label = st.selectbox("Select a topic to analyze", list(topic_options.keys()))
        selected_topic = topic_options[selected_label]
        tid = selected_topic["id"]

        dates, without_rev, with_rev = _project_forgetting_curves(selected_topic, days=14)
        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=without_rev,
                mode="lines+markers",
                name="Without Revision",
                line=dict(color=BRAND_COLORS["danger"], width=3, dash="dash"),
            )
        )
        fig.add_trace(
            go.Scatter(
                x=dates,
                y=with_rev,
                mode="lines+markers",
                name="If Revised Today",
                line=dict(color=BRAND_COLORS["forest_primary"], width=3),
            )
        )
        fig.add_hline(
            y=65,
            line_dash="dot",
            line_color=BRAND_COLORS["forest_dark"],
            annotation_text="Healthy Target (65%)",
            annotation_position="bottom right",
        )
        fig.update_layout(
            title=f"Projected Retention: {selected_topic['topic_name']} (Next 14 Days)",
            xaxis_title="Date",
            yaxis_title="Predicted Retention (%)",
            yaxis=dict(range=[0, 105]),
            height=350,
            margin=dict(l=15, r=20, t=45, b=35),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="#FFFFFF",
            font=dict(color=BRAND_COLORS["text_dark"]),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig, use_container_width=True)

        if st.button("✨ Analyze Retention with Gemini AI", type="primary"):
            with st.spinner("MindNest AI is analyzing your retention curve..."):
                try:
                    analysis = analyze_topic_ai(tid)
                    st.session_state[f"ai_analysis_{tid}"] = analysis
                except APIClientError as err:
                    st.error(str(err))

        cached_analysis = st.session_state.get(f"ai_analysis_{tid}")
        if cached_analysis:
            badge = (
                '<span class="mn-badge mn-badge-pista">✨ Powered by Google Gemini AI</span>'
                if cached_analysis.get("ai_powered")
                else '<span class="mn-badge mn-badge-medium">Smart Offline Analysis</span>'
            )
            risks_html = "".join(
                f"<li>{html.escape(item)}</li>" for item in cached_analysis.get("forgetting_risks", [])
            )
            steps_html = "".join(
                f"<li>{html.escape(step)}</li>" for step in cached_analysis.get("action_steps", [])
            )

            st.markdown(
                f"""
                <div class="mn-card" style="border-left:5px solid {BRAND_COLORS['forest_primary']};">
                    <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:0.65rem;">
                        <h3 style="margin:0;">AI Retention Diagnosis</h3>
                        {badge}
                    </div>
                    <p><b>Overview:</b> {html.escape(cached_analysis['summary'])}</p>
                    <p><b>Why {cached_analysis['retention_score']}%?</b> {html.escape(cached_analysis['why_this_score'])}</p>
                    <p style="margin-bottom:0.2rem;"><b>What You May Forget Soon:</b></p>
                    <ul style="margin-top:0;">{risks_html}</ul>
                    <p style="margin-bottom:0.2rem;"><b>Recommended Action Steps:</b></p>
                    <ol style="margin-top:0;">{steps_html}</ol>
                    <p style="margin-bottom:0; color:{BRAND_COLORS['forest_primary']};">
                        <b>Suggested Revision Date:</b> {html.escape(cached_analysis['recommended_revision_date'])}
                    </p>
                </div>
                """,
                unsafe_allow_html=True,
            )

    # ==========================================
    # TAB 2: REVISION SCHEDULE & AI TIPS
    # ==========================================
    with tab_schedule:
        try:
            fast_recs = get_recommendations(user_id=user_id, use_ai=False)
        except APIClientError as err:
            st.error(str(err))
            return

        if st.button("✨ Generate Personalized AI Revision Tips"):
            with st.spinner("Generating AI revision recommendations..."):
                try:
                    st.session_state["ret_ai_recs"] = get_recommendations(user_id=user_id, use_ai=True)
                except APIClientError as err:
                    st.error(str(err))

        rec_data = st.session_state.get("ret_ai_recs", fast_recs)
        tips_html = "".join(f"<li>{html.escape(t)}</li>" for t in rec_data.get("daily_study_tips", []))
        st.markdown(
            f"""
            <div class="mn-card" style="border-left:5px solid {BRAND_COLORS['pista_accent']};">
                <h3 style="margin:0 0 0.4rem 0;">Personalized Revision Strategy</h3>
                <p style="margin-bottom:0.6rem;">{html.escape(rec_data.get('ai_study_plan_summary', ''))}</p>
                <ul style="margin:0;">{tips_html}</ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.subheader("When to Revise Each Topic")
        for item in fast_recs.get("schedule", []):
            item_id = item["topic_id"]
            c_left, c_right = st.columns([4.2, 1.2])
            with c_left:
                r_badge = risk_badge_html(item["risk_level"])
                st.markdown(
                    f"""
                    <div class="mn-card" style="padding:0.9rem 1.15rem;">
                        <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap;">
                            <div>
                                <b style="color:{BRAND_COLORS['forest_dark']}; font-size:1.03rem;">{html.escape(item['topic_name'])}</b>
                                <span style="color:{BRAND_COLORS['forest_primary']}; font-size:0.88rem;"> • {html.escape(item['subject'])}</span>
                            </div>
                            {r_badge}
                        </div>
                        <div style="margin-top:0.4rem; font-size:0.86rem; color:{BRAND_COLORS['text_muted']};">
                            ⏰ <b>{html.escape(item['urgency_label'])}</b> ({html.escape(item['recommended_revision_date'])}) &nbsp;|&nbsp;
                            Retention: <b>{item['retention_score']}%</b>
                        </div>
                        <div style="margin-top:0.35rem; font-size:0.86rem;">
                            💡 {html.escape(item['suggested_method'])}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with c_right:
                st.write("")
                if st.button("✅ Revised", key=f"ret_rev_{item_id}", type="primary", use_container_width=True):
                    try:
                        mark_topic_revised(item_id)
                        st.session_state.pop("ret_ai_recs", None)
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))