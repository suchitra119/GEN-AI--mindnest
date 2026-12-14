"""
Dashboard Page for MindNest.

Displays key learning metrics, topic retention health charts,
quiz progress over time, and urgent topics needing revision today.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from frontend.api_client import (
    APIClientError,
    get_quiz_history,
    get_retention_overview,
    mark_topic_revised,
)
from frontend.styles import (
    BRAND_COLORS,
    render_metric_card,
    render_page_hero,
    retention_color,
    risk_badge_html,
)


def render() -> None:
    """Render the MindNest Dashboard page."""
    render_page_hero(
        "MindNest Dashboard",
        "Learn it. Remember it. Master it. — Track your memory health and quiz progress at a glance.",
    )

    try:
        overview = get_retention_overview()
        quiz_history = get_quiz_history(limit=30)
    except APIClientError as err:
        st.error(str(err))
        return

    topics = overview.get("topics", [])
    total_topics = overview.get("total_topics", 0)

    # Empty state for brand-new students
    if total_topics == 0:
        st.markdown(
            f"""
            <div class="mn-card">
                <h3 style="margin-top:0;">Welcome to MindNest! 🧠✨</h3>
                <p style="color:{BRAND_COLORS['text_muted']};">
                    Your personal AI study companion is ready. Follow these 3 easy steps to start:
                </p>
                <ol style="line-height:1.8;">
                    <li>Open <b>My Learning</b> in the sidebar and add a topic you studied recently.</li>
                    <li>Visit <b>Retention Analysis</b> to see your forgetting curve and AI coaching.</li>
                    <li>Test yourself in <b>AI Quiz</b> and follow your <b>Revision Recommendations</b>.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if quiz_history:
            st.subheader("Recent Quiz Attempts")
            st.dataframe(pd.DataFrame(quiz_history), use_container_width=True, hide_index=True)
        return

    # ------------------------------------------
    # 1. KPI Summary Cards
    # ------------------------------------------
    avg_retention = overview.get("average_retention", 0.0)
    avg_quiz = overview.get("average_quiz_score", 0.0)
    high_risk = overview.get("high_risk_count", 0)
    med_risk = overview.get("medium_risk_count", 0)
    low_risk = overview.get("low_risk_count", 0)
    due_count = overview.get("due_today_or_overdue_count", 0)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_metric_card(
            "Topics Tracked",
            str(total_topics),
            f"{due_count} due or overdue today",
            accent_color=BRAND_COLORS["indigo"],
        )
    with c2:
        render_metric_card(
            "Average Retention",
            f"{avg_retention}%",
            "Estimated memory strength",
            accent_color=retention_color(avg_retention),
        )
    with c3:
        render_metric_card(
            "Average Quiz Score",
            f"{avg_quiz}%",
            f"{len(quiz_history)} quiz attempt(s) logged",
            accent_color=BRAND_COLORS["violet"],
        )
    with c4:
        render_metric_card(
            "At-Risk Topics",
            str(high_risk),
            f"{med_risk} review soon • {low_risk} strong",
            accent_color=BRAND_COLORS["danger"] if high_risk > 0 else BRAND_COLORS["success"],
        )

    st.write("")

    # ------------------------------------------
    # 2. Interactive Visual Charts
    # ------------------------------------------
    col_left, col_right = st.columns(2)

    with col_left:
        st.subheader("Memory Retention by Topic")
        df_topics = pd.DataFrame(topics)
        df_chart = df_topics.sort_values("retention_score", ascending=True).head(10)
        bar_colors = [retention_color(score) for score in df_chart["retention_score"]]

        fig_bar = go.Figure(
            go.Bar(
                x=df_chart["retention_score"],
                y=df_chart["topic_name"],
                orientation="h",
                marker_color=bar_colors,
                text=[f"{s}%" for s in df_chart["retention_score"]],
                textposition="outside",
                hovertemplate="<b>%{y}</b><br>Retention: %{x}%<extra></extra>",
            )
        )
        fig_bar.add_vline(
            x=65,
            line_dash="dash",
            line_color=BRAND_COLORS["indigo"],
            annotation_text="Target 65%",
            annotation_position="top right",
        )
        fig_bar.update_layout(
            xaxis=dict(range=[0, 112], title="Retention Score (%)"),
            yaxis=dict(title=""),
            height=340,
            margin=dict(l=10, r=20, t=25, b=35),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(255,255,255,0.7)",
            font=dict(color=BRAND_COLORS["text_dark"]),
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with col_right:
        if quiz_history:
            st.subheader("Quiz Score Progress")
            df_quiz = pd.DataFrame(quiz_history).iloc[::-1].reset_index(drop=True)
            df_quiz["Attempt"] = [f"#{i + 1}" for i in range(len(df_quiz))]

            fig_line = px.line(
                df_quiz,
                x="Attempt",
                y="score",
                markers=True,
                hover_data=["topic_name", "difficulty", "taken_at"],
            )
            fig_line.update_traces(
                line=dict(color=BRAND_COLORS["violet"], width=3),
                marker=dict(size=9, color=BRAND_COLORS["gold"], line=dict(width=2, color=BRAND_COLORS["indigo"])),
            )
            fig_line.update_layout(
                yaxis=dict(range=[0, 105], title="Quiz Score (%)"),
                xaxis=dict(title="Recent Quiz Attempts"),
                height=340,
                margin=dict(l=10, r=20, t=25, b=35),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(255,255,255,0.7)",
                font=dict(color=BRAND_COLORS["text_dark"]),
            )
            st.plotly_chart(fig_line, use_container_width=True)
        else:
            st.subheader("Retention Risk Breakdown")
            risk_df = pd.DataFrame(
                {
                    "Risk Level": ["Strong (Low)", "Review Soon (Medium)", "Forgetting Risk (High)"],
                    "Count": [low_risk, med_risk, high_risk],
                }
            )
            fig_pie = px.pie(
                risk_df,
                names="Risk Level",
                values="Count",
                hole=0.52,
                color="Risk Level",
                color_discrete_map={
                    "Strong (Low)": BRAND_COLORS["success"],
                    "Review Soon (Medium)": BRAND_COLORS["warning"],
                    "Forgetting Risk (High)": BRAND_COLORS["danger"],
                },
            )
            fig_pie.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=25, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(color=BRAND_COLORS["text_dark"]),
            )
            st.plotly_chart(fig_pie, use_container_width=True)

    # ------------------------------------------
    # 3. Urgent Topics Requiring Revision
    # ------------------------------------------
    st.subheader("Topics That Need Your Attention Soon")
    urgent_topics = [
        t for t in topics if t["risk_level"] in ("High", "Medium") or t["days_until_revision"] <= 1
    ][:5]

    if not urgent_topics:
        st.success("All your topics are currently in strong shape! Keep taking quick quizzes to stay sharp.")
    else:
        for topic in urgent_topics:
            with st.container():
                col_info, col_action = st.columns([4, 1.3])
                with col_info:
                    badge = risk_badge_html(topic["risk_level"], topic["status_label"])
                    due_text = (
                        f"Overdue by {abs(topic['days_until_revision'])} day(s)"
                        if topic["days_until_revision"] < 0
                        else ("Due today" if topic["days_until_revision"] == 0 else f"Revise by {topic['recommended_revision_date']}")
                    )
                    st.markdown(
                        f"""
                        <div class="mn-card" style="padding:0.9rem 1.15rem;">
                            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
                                <div>
                                    <span style="font-size:1.05rem; font-weight:700; color:{BRAND_COLORS['indigo']};">
                                        {topic['topic_name']}
                                    </span>
                                    <span style="color:{BRAND_COLORS['text_muted']}; font-size:0.9rem;">
                                        • {topic['subject']}
                                    </span>
                                </div>
                                {badge}
                            </div>
                            <div style="margin-top:0.45rem; font-size:0.88rem; color:{BRAND_COLORS['text_muted']};">
                                Retention: <b>{topic['retention_score']}%</b> &nbsp;|&nbsp;
                                Quiz Score: <b>{topic['quiz_score']}%</b> &nbsp;|&nbsp;
                                Confidence: <b>{topic['confidence_level']}/5</b> &nbsp;|&nbsp;
                                Next Review: <b>{due_text}</b>
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                with col_action:
                    st.write("")
                    if st.button(
                        "Mark Revised",
                        key=f"dash_revise_{topic['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            mark_topic_revised(topic["id"])
                            st.success(f"Revised '{topic['topic_name']}'!")
                            st.rerun()
                        except APIClientError as err:
                            st.error(str(err))

    # ------------------------------------------
    # 4. Recent Quiz Log Table
    # ------------------------------------------
    if quiz_history:
        st.subheader("Recent Quiz Activity")
        df_recent = pd.DataFrame(quiz_history[:5])[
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
        st.dataframe(df_recent, use_container_width=True, hide_index=True)