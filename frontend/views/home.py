"""
Home Page for MindNest.

Matches the calm #DCFED3 / #FFFFFF / #1C4028 mockup:
- Pill-shaped Search Bar with Class / Grade Filter right beside it
- Peaceful 'Welcome to MindNest' Hero section with pastel botanical SVG & pill CTA
- Built-in Subject-Wise Topics for any selected Class (plus AI for custom topics)
- Personalized Recommendations based on the user's profile
- Guest Sign-In popup when trying to learn or save without an account
"""

from datetime import date, datetime
import html
from typing import Optional

import streamlit as st

from frontend.api_client import (
    APIClientError,
    create_topic,
    get_catalog_grades,
    get_catalog_recommendations,
    get_topic_revision_summary,
    save_topic,
    search_catalog,
)
from frontend.components.auth_ui import (
    get_current_user,
    trigger_auth_modal,
    trigger_guest_prompt,
)
from frontend.styles import BRAND_COLORS


def _time_greeting() -> str:
    """Return morning/afternoon/evening greeting based on local hour."""
    hour = datetime.now().hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def _render_topic_card(item: dict, user: Optional[dict], key_prefix: str) -> None:
    """Render a clean white topic card with Learn and Save pill buttons."""
    safe_title = html.escape(item["topic_name"])
    safe_subj = html.escape(item["subject"])
    safe_grade = html.escape(item["grade_level"])
    safe_desc = html.escape(item.get("short_description", ""))
    concepts = item.get("key_concepts", [])
    concepts_html = " ".join(
        f'<span class="mn-badge mn-badge-pista" style="margin:0.15rem 0.25rem 0 0;">{html.escape(c)}</span>'
        for c in concepts[:4]
    )

    st.markdown(
        f"""<div class="mn-card" style="padding:1rem 1.2rem; margin-bottom:0.55rem;">
<div style="font-family:'Playfair Display',Georgia,serif; font-size:1.12rem; font-weight:700; color:{BRAND_COLORS['forest_dark']};">{safe_title}</div>
<div style="font-size:0.82rem; font-weight:600; color:{BRAND_COLORS['pista_accent']}; margin-top:0.15rem;">{safe_subj} • {safe_grade}</div>
<p style="font-size:0.88rem; color:{BRAND_COLORS['text_muted']}; margin:0.45rem 0 0.5rem 0;">{safe_desc}</p>
<div>{concepts_html}</div>
</div>""",
        unsafe_allow_html=True,
    )

    b1, b2 = st.columns([1.4, 1])
    with b1:
        if st.button("📖 Learn Topic", key=f"{key_prefix}_learn", type="primary", use_container_width=True):
            if not user:
                trigger_guest_prompt("learn this topic")
                st.rerun()
            else:
                st.session_state["home_active_topic"] = item
                st.session_state.pop("home_lesson_data", None)
                st.rerun()
    with b2:
        if st.button("🔖 Save", key=f"{key_prefix}_save", use_container_width=True):
            if not user:
                trigger_guest_prompt("save courses and topics for later")
                st.rerun()
            else:
                try:
                    save_topic(
                        user_id=user["id"],
                        subject=item["subject"],
                        topic_name=item["topic_name"],
                        grade_level=item["grade_level"],
                        summary=item.get("short_description", ""),
                    )
                    st.toast(f"Saved '{item['topic_name']}' to Saved!", icon="🔖")
                except APIClientError as err:
                    st.error(str(err))


def _render_active_lesson(user: dict) -> None:
    """Display interactive study notes when a signed-in user clicks Learn Topic."""
    active = st.session_state.get("home_active_topic")
    if not active:
        return

    if "home_lesson_data" not in st.session_state:
        with st.spinner(f"Preparing study notes for {active['topic_name']}..."):
            try:
                lesson = get_topic_revision_summary(
                    topic_name=active["topic_name"],
                    subject=active["subject"],
                    grade_level=active["grade_level"],
                )
                st.session_state["home_lesson_data"] = lesson
            except APIClientError as err:
                st.error(str(err))
                return

    lesson = st.session_state["home_lesson_data"]
    points_html = "".join(f"<li>{html.escape(pt)}</li>" for pt in lesson.get("key_points", []))

    st.markdown(
        f"""<div class="mn-card" style="border-left:5px solid {BRAND_COLORS['forest_dark']}; background:#FFFFFF;">
<span class="mn-badge mn-badge-pista">{html.escape(active['grade_level'])} • {html.escape(active['subject'])}</span>
<h3 style="margin:0.4rem 0 0.35rem 0;">📖 Learning: {html.escape(active['topic_name'])}</h3>
<p style="font-size:0.95rem; line-height:1.65; margin-top:0.35rem;">{html.escape(lesson.get('summary', ''))}</p>
<b style="color:{BRAND_COLORS['forest_dark']};">Key Concepts to Master:</b>
<ul style="margin-top:0.35rem; margin-bottom:0.2rem;">{points_html}</ul>
</div>""",
        unsafe_allow_html=True,
    )

    c1, c2, c3, c4 = st.columns([1.4, 1.3, 1.3, 0.9])
    with c1:
        if st.button("📚 Log in My Learning", key="home_log_btn", type="primary", use_container_width=True):
            st.session_state["home_show_log_form"] = not st.session_state.get("home_show_log_form", False)
    with c2:
        if st.button("✨ Take AI Quiz", key="home_quiz_btn", use_container_width=True):
            st.session_state["prefill_quiz_topic"] = {
                "topic_name": active["topic_name"],
                "subject": active["subject"],
                "grade_level": active["grade_level"],
            }
            st.session_state["current_page"] = "AI QUIZ"
            st.rerun()
    with c3:
        if st.button("📅 Plan This Topic", key="home_plan_btn", use_container_width=True):
            st.session_state["prefill_plan_topic"] = {
                "topic_name": active["topic_name"],
                "subject": active["subject"],
            }
            st.session_state["current_page"] = "PLANNING"
            st.rerun()
    with c4:
        if st.button("✕ Close", key="home_close_lesson", use_container_width=True):
            st.session_state.pop("home_active_topic", None)
            st.session_state.pop("home_lesson_data", None)
            st.session_state.pop("home_show_log_form", None)
            st.rerun()

    if st.session_state.get("home_show_log_form", False):
        with st.form("home_quick_log_form"):
            lc1, lc2, lc3 = st.columns(3)
            with lc1:
                study_dt = st.date_input("Study Date", value=date.today(), max_value=date.today())
            with lc2:
                score_val = st.slider("Initial Quiz / Self Score (%)", 0, 100, 75)
            with lc3:
                conf_val = st.select_slider("Confidence (1–5)", options=[1, 2, 3, 4, 5], value=3)
            status_val = st.radio("Progress Status", ["Learning", "Completed"], horizontal=True)
            notes_val = st.text_input("Quick Notes (Optional)", placeholder="Key formula or reminder...")

            if st.form_submit_button("Save to My Learning", type="primary", use_container_width=True):
                try:
                    create_topic(
                        {
                            "user_id": user["id"],
                            "subject": active["subject"],
                            "topic_name": active["topic_name"],
                            "study_date": study_dt.isoformat(),
                            "quiz_score": float(score_val),
                            "confidence_level": int(conf_val),
                            "notes": notes_val.strip(),
                            "status": status_val,
                        }
                    )
                    st.session_state["home_show_log_form"] = False
                    st.success(f"Added **{active['topic_name']}** to My Learning!")
                except APIClientError as err:
                    st.error(str(err))

    st.divider()


def _render_peaceful_hero(user: Optional[dict]) -> None:
    """Render the calm 'Welcome to MindNest' hero section matching the mockup."""
    greeting = _time_greeting()

    if user:
        first_name = html.escape((user.get("full_name") or user.get("email", "Student")).split()[0])
        edu = html.escape(user.get("education_level") or "Learner")
        course = html.escape(user.get("course") or "")
        sub_text = (
            f"{greeting}, {first_name}! A peaceful space for {edu}"
            + (f" ({course})" if course else "")
            + " — learn, remember, and master every topic."
        )
        heading_line = "Welcome back to<br/>MindNest ♡"
        cta_label = "Go to My Learning →"
    else:
        sub_text = "A peaceful space to learn deeply, test yourself with AI, and remember what matters."
        heading_line = "Welcome to<br/>MindNest ♡"
        cta_label = "Start Your Journey →"

    col_text, col_art = st.columns([1.25, 1])
    with col_text:
        st.markdown(
            f"""<div style="padding: 1.1rem 0.5rem 0.6rem 0.2rem;">
<div style="color:#4F8A5B; font-size:0.9rem; font-weight:700; letter-spacing:0.08em; margin-bottom:0.25rem;">╲  │  ╱</div>
<h1 style="font-family:'Playfair Display',Georgia,serif; font-size:2.65rem; line-height:1.12; color:#1C4028; margin:0 0 0.75rem 0;">{heading_line}</h1>
<p style="font-size:1.03rem; color:#4F6857; line-height:1.55; max-width:440px; margin:0 0 1.1rem 0;">{sub_text}</p>
</div>""",
            unsafe_allow_html=True,
        )
        if st.button(cta_label, key="hero_cta_btn", type="primary"):
            if user:
                st.session_state["current_page"] = "MY LEARNING"
                st.rerun()
            else:
                trigger_auth_modal("signup")
                st.rerun()

    with col_art:
        # Serene pastel-green organic backdrop + minimalist botanical study illustration
        st.markdown(
            """<div style="display:flex; justify-content:center; align-items:center; padding:0.25rem 0;">
<svg viewBox="0 0 360 250" width="100%" style="max-width:340px;" xmlns="http://www.w3.org/2000/svg">
  <path d="M55,215 C30,175 35,105 85,68 C135,30 225,22 282,62 C338,102 342,182 300,218 C255,245 88,245 55,215 Z" fill="#DCFED3" opacity="0.85"/>
  <circle cx="95" cy="70" r="6" fill="#FFFFFF" opacity="0.8"/>
  <circle cx="290" cy="95" r="4" fill="#FFFFFF" opacity="0.8"/>
  <circle cx="255" cy="52" r="5" fill="#9FD696" opacity="0.7"/>
  <!-- Botanical leaves left -->
  <path d="M78,220 Q72,165 95,120" stroke="#5A8F69" stroke-width="3" fill="none" stroke-linecap="round"/>
  <ellipse cx="75" cy="182" rx="16" ry="7" transform="rotate(-35 75 182)" fill="#7EB48B"/>
  <ellipse cx="96" cy="162" rx="16" ry="7" transform="rotate(28 96 162)" fill="#9AC9A4"/>
  <ellipse cx="82" cy="140" rx="14" ry="6" transform="rotate(-30 82 140)" fill="#7EB48B"/>
  <!-- Botanical leaves right -->
  <path d="M285,220 Q292,162 268,118" stroke="#5A8F69" stroke-width="3" fill="none" stroke-linecap="round"/>
  <ellipse cx="290" cy="180" rx="16" ry="7" transform="rotate(35 290 180)" fill="#7EB48B"/>
  <ellipse cx="268" cy="158" rx="16" ry="7" transform="rotate(-28 268 158)" fill="#9AC9A4"/>
  <ellipse cx="280" cy="136" rx="14" ry="6" transform="rotate(30 280 136)" fill="#7EB48B"/>
  <!-- Calm study character / open book centerpiece -->
  <ellipse cx="182" cy="216" rx="76" ry="12" fill="#B6E3AC"/>
  <path d="M126,184 Q154,174 182,188 Q210,174 238,184 L234,210 Q208,200 182,212 Q156,200 130,210 Z" fill="#FFFFFF" stroke="#1C4028" stroke-width="2.5" stroke-linejoin="round"/>
  <line x1="182" y1="188" x2="182" y2="212" stroke="#1C4028" stroke-width="2"/>
  <path d="M142,193 Q158,189 172,195" stroke="#5A8F69" stroke-width="2" fill="none" stroke-linecap="round"/>
  <path d="M192,195 Q206,189 222,193" stroke="#5A8F69" stroke-width="2" fill="none" stroke-linecap="round"/>
  <!-- Soft floating sparkle & sprout above book -->
  <path d="M182,165 L182,126" stroke="#1C4028" stroke-width="2.5" stroke-linecap="round"/>
  <path d="M182,145 Q155,138 152,118 Q175,120 182,145 Z" fill="#4F8A5B"/>
  <path d="M182,138 Q208,130 212,110 Q188,112 182,138 Z" fill="#1C4028"/>
  <path d="M182,82 L185,91 L194,94 L185,97 L182,106 L179,97 L170,94 L179,91 Z" fill="#1C4028" opacity="0.8"/>
</svg>
</div>""",
            unsafe_allow_html=True,
        )


def render() -> None:
    """Render the peaceful MindNest Home page."""
    user = get_current_user()

    try:
        grades = get_catalog_grades()
    except APIClientError as err:
        st.error(str(err))
        return

    # 1. Top Pill Search Bar + Class Filter right beside it (just like the mockup!)
    grade_options = ["All Classes"] + grades
    default_grade_idx = 0
    if user and user.get("education_level") in grade_options:
        default_grade_idx = grade_options.index(user["education_level"])

    col_search, col_class = st.columns([2.6, 1.2])
    with col_search:
        search_query = st.text_input(
            "Search",
            placeholder="🔍 Search any topic, subject, or course...",
            label_visibility="collapsed",
        )
    with col_class:
        selected_grade = st.selectbox(
            "Class / Level",
            grade_options,
            index=default_grade_idx,
            label_visibility="collapsed",
        )

    # 2. Show Peaceful Hero when user isn't actively mid-lesson or filtering
    if not st.session_state.get("home_active_topic") and not search_query.strip():
        _render_peaceful_hero(user)
        st.write("")

    # Active lesson reader (if user clicked Learn Topic)
    if user:
        _render_active_lesson(user)

    # 3. Subject-Wise Built-In Topics
    try:
        catalog_results = search_catalog(query=search_query, grade_level=selected_grade)
    except APIClientError as err:
        st.error(str(err))
        return

    if search_query.strip() or selected_grade != "All Classes":
        heading_label = (
            f"Subject-Wise Topics for {selected_grade}"
            if selected_grade != "All Classes" and not search_query.strip()
            else f"Search Results ({len(catalog_results)})"
        )
        st.subheader(heading_label)

        if catalog_results:
            by_subject: dict[str, list[dict]] = {}
            for item in catalog_results:
                by_subject.setdefault(item["subject"], []).append(item)

            for subj_idx, (subject_name, subj_items) in enumerate(by_subject.items()):
                st.markdown(
                    f"<h4 style='margin:0.85rem 0 0.45rem 0; color:{BRAND_COLORS['forest_dark']};'>📘 {html.escape(subject_name)}</h4>",
                    unsafe_allow_html=True,
                )
                cols = st.columns(2)
                for item_idx, item in enumerate(subj_items):
                    with cols[item_idx % 2]:
                        _render_topic_card(item, user, key_prefix=f"cat_{subj_idx}_{item_idx}")

        if search_query.strip():
            custom_grade = selected_grade if selected_grade != "All Classes" else (
                user.get("education_level") if user and user.get("education_level") else "Others"
            )
            custom_item = {
                "grade_level": custom_grade,
                "subject": "Custom Topic",
                "topic_name": search_query.strip().title(),
                "short_description": f"Generate AI-powered study notes, key concepts, and quizzes on '{search_query.strip()}' for {custom_grade}.",
                "key_concepts": ["AI Lesson Notes", "Practice Quiz", "Memory Tracking"],
            }
            st.markdown(
                f"<h4 style='margin:0.9rem 0 0.45rem 0; color:{BRAND_COLORS['forest_dark']};'>✨ Explore With MindNest AI</h4>",
                unsafe_allow_html=True,
            )
            _render_topic_card(custom_item, user, key_prefix="custom_search")

    # 4. Personalized Recommendations
    st.divider()
    if user and user.get("onboarding_completed"):
        rec_title = f"Recommended for You ({user.get('education_level', '')})"
        edu_arg = user.get("education_level", "")
        course_arg = user.get("course", "")
    else:
        rec_title = "Recommended Topics to Explore"
        edu_arg = selected_grade if selected_grade != "All Classes" else ""
        course_arg = ""

    st.subheader(rec_title)
    try:
        recs = get_catalog_recommendations(education_level=edu_arg, course=course_arg, limit=4)
    except APIClientError as err:
        st.error(str(err))
        return

    if recs:
        r_cols = st.columns(2)
        for idx, rec in enumerate(recs):
            with r_cols[idx % 2]:
                _render_topic_card(rec, user, key_prefix=f"rec_{idx}")