"""
Study Planning & Smart Calendar Page for MindNest V2.

Features:
- Enter a topic + number of days and hours/day to generate a day-by-day plan
- Left side: sequential Day 1, Day 2, ... tasks with exact-day completion check
- Right side: interactive calendar with Green dots (completed on scheduled day)
  and Red dots (missed & auto-postponed to upcoming days)
- Change the number of days anytime to dynamically reschedule remaining topics
"""

import calendar
from datetime import date
import html

import streamlit as st

from frontend.api_client import (
    APIClientError,
    complete_plan_day,
    create_study_plan,
    delete_study_plan,
    get_study_plans,
    resize_plan_days,
)
from frontend.components.auth_ui import get_current_user, trigger_auth_modal
from frontend.styles import BRAND_COLORS, render_page_hero


def _render_calendar_html(days: list[dict]) -> str:
    """Build a crisp Pastel Pista & White HTML calendar with Green/Red/Pending dots."""
    day_status_by_date: dict[str, dict] = {}
    for d in days:
        day_status_by_date[d["scheduled_date"]] = d

    if days:
        months = sorted({(int(d["scheduled_date"][:4]), int(d["scheduled_date"][5:7])) for d in days})
    else:
        today = date.today()
        months = [(today.year, today.month)]

    today_str = date.today().isoformat()
    cal = calendar.Calendar(firstweekday=0)  # Monday start
    blocks: list[str] = []

    for year, month in months:
        month_name = f"{calendar.month_name[month]} {year}"
        weeks = cal.monthdayscalendar(year, month)

        rows_html = ""
        for week in weeks:
            cells_html = ""
            for day_num in week:
                if day_num == 0:
                    cells_html += "<td style='padding:6px; background:#FAFDF9;'></td>"
                    continue

                cell_date = f"{year:04d}-{month:02d}-{day_num:02d}"
                plan_day = day_status_by_date.get(cell_date)
                is_today = cell_date == today_str

                border_style = (
                    f"2px solid {BRAND_COLORS['forest_primary']}"
                    if is_today
                    else f"1px solid {BRAND_COLORS['pista_border']}"
                )
                bg_style = BRAND_COLORS["pista_soft"] if is_today else "#FFFFFF"

                dot_html = "<div style='height:14px;'></div>"
                title_attr = ""
                if plan_day:
                    status = plan_day["status"]
                    safe_sub = html.escape(plan_day["subtopic_title"])
                    title_attr = f"title='Day {plan_day['day_number']}: {safe_sub}'"
                    if status == "completed":
                        dot_html = "<div><span class='mn-dot mn-dot-green'></span></div>"
                    elif status == "missed":
                        dot_html = "<div><span class='mn-dot mn-dot-red'></span></div>"
                    else:
                        dot_html = "<div><span class='mn-dot mn-dot-pending'></span></div>"

                cells_html += (
                    f"<td {title_attr} style='padding:6px 4px; text-align:center; border:{border_style}; "
                    f"background:{bg_style}; border-radius:8px; width:14.28%; vertical-align:top;'>"
                    f"<div style='font-size:0.82rem; font-weight:700; color:{BRAND_COLORS['forest_dark']};'>{day_num}</div>"
                    f"{dot_html}"
                    f"</td>"
                )
            rows_html += f"<tr>{cells_html}</tr>"

        blocks.append(
            f"""
            <div class="mn-card" style="padding:1rem;">
                <div style="text-align:center; font-weight:800; font-size:1.05rem; color:{BRAND_COLORS['forest_dark']}; margin-bottom:0.6rem;">
                    📅 {month_name}
                </div>
                <table style="width:100%; border-collapse:separate; border-spacing:4px;">
                    <thead>
                        <tr style="font-size:0.76rem; color:{BRAND_COLORS['text_muted']}; text-align:center;">
                            <th>Mon</th><th>Tue</th><th>Wed</th><th>Thu</th><th>Fri</th><th>Sat</th><th>Sun</th>
                        </tr>
                    </thead>
                    <tbody>
                        {rows_html}
                    </tbody>
                </table>
                <div style="display:flex; justify-content:center; gap:1rem; flex-wrap:wrap; margin-top:0.75rem; font-size:0.78rem; color:{BRAND_COLORS['text_muted']};">
                    <span><span class="mn-dot mn-dot-green" style="vertical-align:middle; margin-right:4px;"></span> Completed on time</span>
                    <span><span class="mn-dot mn-dot-red" style="vertical-align:middle; margin-right:4px;"></span> Missed (postponed)</span>
                    <span><span class="mn-dot mn-dot-pending" style="vertical-align:middle; margin-right:4px;"></span> Scheduled</span>
                </div>
            </div>
            """
        )

    return "".join(blocks)


def render() -> None:
    """Render the Study Planning & Calendar page."""
    render_page_hero(
        "Study Planning & Calendar",
        "Split any topic into daily goals, earn green dots on schedule, and auto-reschedule missed days.",
    )

    user = get_current_user()
    if not user:
        st.markdown(
            f"""
            <div class="mn-card" style="background:{BRAND_COLORS['pista_soft']}; text-align:center; padding:1.6rem;">
                <h3 style="margin:0 0 0.4rem 0;">Sign in to create your Study Plans 📅</h3>
                <p style="margin:0; color:{BRAND_COLORS['text_muted']};">
                    Plan topics over any number of days, track daily green/red calendar dots, and adjust days anytime.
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

    prefill = st.session_state.pop("prefill_plan_topic", None)
    default_topic = prefill.get("topic_name", "") if prefill else ""
    default_subject = prefill.get("subject", "General") if prefill else ""

    # ------------------------------------------
    # 1. Create a New Study Plan Form
    # ------------------------------------------
    with st.expander("➕ Create a New Study Plan", expanded=bool(prefill)):
        with st.form("create_plan_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                topic_name = st.text_input(
                    "Topic Name *",
                    value=default_topic,
                    placeholder="e.g., Quadratic Equations, DBMS Normalization, Organic Chemistry",
                )
                total_days = st.number_input("How many days do you have? *", min_value=1, max_value=60, value=5, step=1)
            with c2:
                subject = st.text_input(
                    "Subject (Optional)",
                    value=default_subject,
                    placeholder="e.g., Mathematics, Computer Science",
                )
                hours_per_day = st.number_input("Hours per day *", min_value=0.5, max_value=12.0, value=1.5, step=0.5)

            if st.form_submit_button("✨ Build Day-by-Day Plan", type="primary", use_container_width=True):
                if not topic_name.strip():
                    st.warning("Please enter a **Topic Name**.")
                else:
                    with st.spinner(f"Creating your {total_days}-day plan for {topic_name.strip()}..."):
                        try:
                            create_study_plan(
                                {
                                    "user_id": user["id"],
                                    "topic_name": topic_name.strip(),
                                    "subject": subject.strip() or "General",
                                    "total_days": int(total_days),
                                    "hours_per_day": float(hours_per_day),
                                }
                            )
                            st.success(f"Created {total_days}-day study plan for **{topic_name.strip()}**!")
                            st.rerun()
                        except APIClientError as err:
                            st.error(str(err))

    st.divider()

    # ------------------------------------------
    # 2. Active Study Plans + Right-Side Calendar
    # ------------------------------------------
    try:
        plans = get_study_plans(user["id"])
    except APIClientError as err:
        st.error(str(err))
        return

    if not plans:
        st.info("You have no active study plans yet. Open **Create a New Study Plan** above to start!")
        return

    plan_labels = {
        f"{p['topic_name']} ({p['subject']}) — {p['completed_count']} Done • {p['pending_count']} Left": p
        for p in plans
    }
    selected_label = st.selectbox("Select Study Plan", list(plan_labels.keys()))
    plan = plan_labels[selected_label]
    pid = plan["id"]
    today_str = date.today().isoformat()

    # Plan header + change number of days anytime
    st.markdown(
        f"""
        <div class="mn-card" style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.5rem;">
            <div>
                <h3 style="margin:0;">{html.escape(plan['topic_name'])}</h3>
                <span style="color:{BRAND_COLORS['text_muted']}; font-size:0.88rem;">
                    {html.escape(plan['subject'])} • {plan['hours_per_day']} hr(s)/day •
                    🟢 {plan['completed_count']} Completed &nbsp;|&nbsp;
                    🔴 {plan['missed_count']} Missed &nbsp;|&nbsp;
                    ⏳ {plan['pending_count']} Remaining
                </span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    rc1, rc2, rc3 = st.columns([1.4, 1.2, 1])
    with rc1:
        new_days_val = st.number_input(
            "Change remaining days anytime",
            min_value=1,
            max_value=60,
            value=max(1, int(plan["pending_count"] or plan["total_days"])),
            step=1,
            key=f"resize_input_{pid}",
        )
    with rc2:
        st.write("")
        st.write("")
        if st.button("🔄 Update Number of Days", key=f"resize_btn_{pid}", use_container_width=True):
            try:
                resize_plan_days(pid, int(new_days_val))
                st.success(f"Rescheduled remaining topics across {int(new_days_val)} day(s)!")
                st.rerun()
            except APIClientError as err:
                st.error(str(err))
    with rc3:
        st.write("")
        st.write("")
        if st.button("🗑️ Delete Plan", key=f"del_plan_{pid}", use_container_width=True):
            try:
                delete_study_plan(pid)
                st.rerun()
            except APIClientError as err:
                st.error(str(err))

    st.write("")

    # Left: Day-by-Day Tasks | Right: Green/Red Dot Calendar
    col_days, col_cal = st.columns([1.35, 1.15])

    with col_days:
        st.subheader("Day-by-Day Schedule")
        for day in plan["days"]:
            status = day["status"]
            sched = day["scheduled_date"]
            safe_sub = html.escape(day["subtopic_title"])
            safe_desc = html.escape(day.get("description", ""))

            if status == "completed":
                dot_label = "🟢 Completed"
                border_col = BRAND_COLORS["success"]
            elif status == "missed":
                dot_label = "🔴 Missed (Postponed)"
                border_col = BRAND_COLORS["danger"]
            elif sched == today_str:
                dot_label = "⏰ Due Today"
                border_col = BRAND_COLORS["forest_primary"]
            else:
                dot_label = "⏳ Upcoming"
                border_col = BRAND_COLORS["pista_border"]

            st.markdown(
                f"""
                <div class="mn-card" style="border-left:5px solid {border_col}; padding:0.85rem 1rem; margin-bottom:0.45rem;">
                    <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:0.4rem;">
                        <span style="font-weight:800; color:{BRAND_COLORS['forest_dark']};">
                            Day {day['day_number']} — {safe_sub}
                        </span>
                        <span style="font-size:0.8rem; font-weight:700;">{dot_label}</span>
                    </div>
                    <div style="font-size:0.82rem; color:{BRAND_COLORS['text_muted']}; margin-top:0.25rem;">
                        📅 Date: <b>{sched}</b>
                    </div>
                    <div style="font-size:0.86rem; color:{BRAND_COLORS['text_dark']}; margin-top:0.25rem;">
                        {safe_desc}
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            if status == "pending":
                if sched == today_str:
                    if st.button(
                        "✅ Mark Today's Topic Completed (Green Dot)",
                        key=f"complete_day_{day['id']}",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            complete_plan_day(pid, day["id"])
                            st.success("Marked completed! Green dot added to your calendar.")
                            st.rerun()
                        except APIClientError as err:
                            st.error(str(err))
                else:
                    st.caption(f"🔒 Completion unlocks only on its scheduled date ({sched}).")

    with col_cal:
        st.subheader("Progress Calendar")
        st.markdown(_render_calendar_html(plan["days"]), unsafe_allow_html=True)