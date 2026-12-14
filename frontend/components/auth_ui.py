"""
Authentication, Top Header Bar (with Notification Bell & Profile Circle),
Onboarding & Forgot Password UI for MindNest.

Uses smooth in-dialog state transitions (no premature st.rerun() on tab switch
or validation errors) so Log In, Sign Up (Step 1 + Step 2 Basic Details),
and 3-step Forgot Password work reliably without closing the popup.
"""

from datetime import date
import html
from typing import Optional

import streamlit as st

from frontend.api_client import (
    APIClientError,
    forgot_password,
    get_retention_overview,
    get_study_plans,
    login_user,
    reset_password,
    signup_user,
    update_user_profile,
    verify_reset_code,
)
from frontend.styles import BRAND_COLORS

EDUCATION_OPTIONS = [
    "Class 6",
    "Class 7",
    "Class 8",
    "Class 9",
    "Class 10",
    "Class 11",
    "Class 12",
    "College / Undergraduate",
    "Competitive Exams",
    "Others",
]


def get_current_user() -> Optional[dict]:
    """Return the currently signed-in user dictionary, or None for guests."""
    return st.session_state.get("current_user")


def get_initials(user: dict) -> str:
    """Build 1-2 uppercase initials for the top-right circular avatar."""
    name = (user.get("full_name") or "").strip()
    if name:
        parts = [p for p in name.split() if p]
        if len(parts) >= 2:
            return (parts[0][0] + parts[1][0]).upper()
        return parts[0][:2].upper()
    email = (user.get("email") or "U").strip()
    return email[:2].upper()


def trigger_auth_modal(view: str = "login") -> None:
    """Open the Log In / Sign Up dialog on the requested tab."""
    tab_map = {
        "signin": "Log In",
        "login": "Log In",
        "signup": "Sign Up",
        "forgot": "Forgot Password",
    }
    st.session_state["auth_tab_choice"] = tab_map.get(view, "Log In")
    st.session_state["signup_step"] = 1
    st.session_state["forgot_step"] = 1
    st.session_state.pop("pending_signup_user", None)
    st.session_state.pop("reset_demo_code", None)
    st.session_state.pop("verified_reset_code", None)
    st.session_state["open_auth_modal"] = True


def trigger_guest_prompt(action_label: str = "learn and save topics") -> None:
    """Show the friendly sign-in popup when a guest clicks a protected action."""
    st.session_state["guest_action_label"] = action_label
    st.session_state["open_guest_prompt"] = True


@st.dialog("Welcome to MindNest", width="small")
def _auth_dialog() -> None:
    """Unified popup modal for Log In, Sign Up (with Basic Details), and Forgot Password."""
    mode = st.radio(
        "Account Action",
        ["Log In", "Sign Up", "Forgot Password"],
        horizontal=True,
        key="auth_tab_choice",
        label_visibility="collapsed",
    )
    st.markdown("<hr style='margin:0.35rem 0 0.85rem 0; border-top:1px solid #E3EFE0;'/>", unsafe_allow_html=True)

    # ------------------------------------------
    # 1. LOG IN TAB
    # ------------------------------------------
    if mode == "Log In":
        st.subheader("Log In to Your Account")
        email = st.text_input("Email Address", placeholder="you@example.com", key="login_email")
        password = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pw")

        if st.button("Log In", type="primary", use_container_width=True, key="btn_do_login"):
            if not email.strip() or not password:
                st.error("Please enter both your email and password.")
            else:
                try:
                    user = login_user(email, password)
                    st.session_state["current_user"] = user
                    st.session_state["open_auth_modal"] = False
                    st.rerun()
                except APIClientError as err:
                    st.error(str(err))

        st.caption("Forgot your password? Select **Forgot Password** at the top of this box.")

    # ------------------------------------------
    # 2. SIGN UP TAB (STEP 1: EMAIL + PASSWORD -> STEP 2: BASIC DETAILS)
    # ------------------------------------------
    elif mode == "Sign Up":
        signup_step = st.session_state.get("signup_step", 1)

        if signup_step == 1:
            st.subheader("Create Your MindNest Account")
            email = st.text_input("Email Address *", placeholder="you@example.com", key="signup_email")
            pw1 = st.text_input("Create Password * (min 6 characters)", type="password", key="signup_pw1")
            pw2 = st.text_input("Confirm Password *", type="password", key="signup_pw2")

            if st.button("Continue to Basic Details →", type="primary", use_container_width=True, key="btn_signup_step1"):
                if not email.strip() or not pw1 or not pw2:
                    st.error("Please fill in your email, password, and confirm password.")
                elif len(pw1) < 6:
                    st.error("Password must be at least 6 characters long.")
                elif pw1 != pw2:
                    st.error("Password and Confirm Password do not match.")
                else:
                    try:
                        new_user = signup_user(email, pw1, pw2)
                        st.session_state["pending_signup_user"] = new_user
                        st.session_state["signup_step"] = 2
                    except APIClientError as err:
                        st.error(str(err))

        # Render Step 2 immediately inside the same popup once Step 1 succeeds
        if st.session_state.get("signup_step") == 2 and st.session_state.get("pending_signup_user"):
            pending_user = st.session_state["pending_signup_user"]
            st.subheader("Tell Us About Yourself")
            st.caption(f"Account created for **{pending_user['email']}**! Add your details below:")

            full_name = st.text_input("Your Name / Username *", placeholder="e.g., Ananya Sharma", key="su_name")
            age = st.number_input("Age *", min_value=5, max_value=100, value=16, step=1, key="su_age")
            education_level = st.selectbox(
                "What are you currently studying? *",
                EDUCATION_OPTIONS,
                index=4,
                key="su_edu",
            )

            if education_level == "Others":
                course = st.text_input(
                    "What would you like to learn? (Optional)",
                    placeholder="e.g., Personal Finance, Coding, Self-Improvement",
                    key="su_course",
                )
            else:
                course = st.text_input(
                    "Which Course / Stream? (Optional)",
                    placeholder="e.g., Science, Computer Science, CBSE, B.Tech CSE",
                    key="su_course",
                )

            if st.button("Save & Start Learning →", type="primary", use_container_width=True, key="btn_signup_step2"):
                if not full_name.strip():
                    st.error("Please enter your name or username.")
                else:
                    try:
                        updated = update_user_profile(
                            user_id=pending_user["id"],
                            full_name=full_name.strip(),
                            age=int(age),
                            education_level=education_level,
                            course=course.strip(),
                        )
                        st.session_state["current_user"] = updated
                        st.session_state.pop("pending_signup_user", None)
                        st.session_state["signup_step"] = 1
                        st.session_state["open_auth_modal"] = False
                        st.rerun()
                    except APIClientError as err:
                        st.error(str(err))

    # ------------------------------------------
    # 3. FORGOT PASSWORD TAB (3 STEPS SMOOTHLY IN POPUP)
    # ------------------------------------------
    elif mode == "Forgot Password":
        forgot_step = st.session_state.get("forgot_step", 1)

        if forgot_step == 1:
            st.subheader("Forgot Password")
            st.caption("Enter your registered email and we will send a 6-digit verification code.")
            f_email = st.text_input("Registered Email *", placeholder="you@example.com", key="forgot_email_in")

            if st.button("Send Verification Code", type="primary", use_container_width=True, key="btn_send_code"):
                if not f_email.strip():
                    st.error("Please enter your registered email address.")
                else:
                    try:
                        res = forgot_password(f_email)
                        st.session_state["reset_email"] = f_email.strip().lower()
                        st.session_state["reset_demo_code"] = res.get("demo_code")
                        st.session_state["forgot_msg"] = res["message"]
                        st.session_state["forgot_step"] = 2
                    except APIClientError as err:
                        st.error(str(err))

        if st.session_state.get("forgot_step") == 2:
            reset_email = st.session_state.get("reset_email", "")
            st.subheader("Enter Verification Code")
            if st.session_state.get("forgot_msg"):
                st.success(st.session_state["forgot_msg"])

            demo_code = st.session_state.get("reset_demo_code")
            if demo_code:
                st.info(f"Local Verification Code (Demo Mode): **{demo_code}**")

            code_in = st.text_input("6-Digit Verification Code *", max_chars=6, placeholder="123456", key="verify_code_in")
            c1, c2 = st.columns(2)
            with c1:
                if st.button("Verify Code →", type="primary", use_container_width=True, key="btn_verify_code"):
                    try:
                        verify_reset_code(reset_email, code_in)
                        st.session_state["verified_reset_code"] = code_in.strip()
                        st.session_state["forgot_step"] = 3
                    except APIClientError as err:
                        st.error(str(err))
            with c2:
                if st.button("← Change Email", use_container_width=True, key="btn_reset_back1"):
                    st.session_state["forgot_step"] = 1

        if st.session_state.get("forgot_step") == 3:
            reset_email = st.session_state.get("reset_email", "")
            verified_code = st.session_state.get("verified_reset_code", "")
            st.subheader("Reset Password")
            st.caption(f"Set a new password for **{reset_email}**")

            new_pw = st.text_input("New Password * (min 6 characters)", type="password", key="reset_new_pw")
            conf_pw = st.text_input("Confirm New Password *", type="password", key="reset_conf_pw")

            if st.button("Save New Password", type="primary", use_container_width=True, key="btn_save_new_pw"):
                if not new_pw or new_pw != conf_pw:
                    st.error("New Password and Confirm Password must match.")
                else:
                    try:
                        res = reset_password(reset_email, verified_code, new_pw, conf_pw)
                        st.success(res["message"] + " Switch to the **Log In** tab above to sign in!")
                        st.session_state["forgot_step"] = 1
                        st.session_state.pop("reset_demo_code", None)
                        st.session_state.pop("verified_reset_code", None)
                    except APIClientError as err:
                        st.error(str(err))


@st.dialog("Complete Your Profile", width="small")
def _onboarding_dialog(user: dict) -> None:
    """Fallback onboarding modal if an existing user signed in without finishing details."""
    st.caption("Please add your basic details so MindNest can personalize your Home recommendations.")

    full_name = st.text_input(
        "Your Name / Username *",
        value=user.get("full_name", ""),
        placeholder="e.g., Ananya Sharma",
        key="ob_name",
    )
    age = st.number_input("Age *", min_value=5, max_value=100, value=int(user.get("age") or 16), step=1, key="ob_age")
    edu_default = user.get("education_level") or "Class 10"
    edu_idx = EDUCATION_OPTIONS.index(edu_default) if edu_default in EDUCATION_OPTIONS else 4
    education_level = st.selectbox("What are you currently studying? *", EDUCATION_OPTIONS, index=edu_idx, key="ob_edu")

    if education_level == "Others":
        course = st.text_input(
            "What would you like to learn? (Optional)",
            value=user.get("course", ""),
            placeholder="e.g., Personal Finance, Coding, Self-Improvement",
            key="ob_course",
        )
    else:
        course = st.text_input(
            "Course / Stream / Board (Optional)",
            value=user.get("course", ""),
            placeholder="e.g., Science, Computer Science, CBSE, B.Tech CSE",
            key="ob_course",
        )

    if st.button("Save & Continue →", type="primary", use_container_width=True, key="ob_save_btn"):
        if not full_name.strip():
            st.error("Please enter your name or username.")
        else:
            try:
                updated = update_user_profile(
                    user_id=user["id"],
                    full_name=full_name.strip(),
                    age=int(age),
                    education_level=education_level,
                    course=course.strip(),
                )
                st.session_state["current_user"] = updated
                st.rerun()
            except APIClientError as err:
                st.error(str(err))


@st.dialog("My MindNest Profile", width="small")
def _profile_dialog(user: dict) -> None:
    """View or edit signed-in student profile and Log Out."""
    initials = html.escape(get_initials(user))
    safe_name = html.escape(user.get("full_name") or user.get("email", "Student").split("@")[0])
    safe_email = html.escape(user.get("email") or "")

    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:0.9rem; margin-bottom:1rem;">
            <div class="mn-avatar-circle" style="width:52px; height:52px; font-size:1.15rem;">{initials}</div>
            <div>
                <div style="font-size:1.12rem; font-weight:800; color:{BRAND_COLORS['forest_dark']};">{safe_name}</div>
                <div style="font-size:0.86rem; color:{BRAND_COLORS['text_muted']};">{safe_email}</div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("edit_profile_form"):
        new_name = st.text_input("Name / Username", value=user.get("full_name", ""))
        new_age = st.number_input("Age", min_value=5, max_value=100, value=int(user.get("age") or 16))
        edu_cur = user.get("education_level") or "Class 10"
        edu_idx = EDUCATION_OPTIONS.index(edu_cur) if edu_cur in EDUCATION_OPTIONS else 0
        new_edu = st.selectbox("Studying / Class", EDUCATION_OPTIONS, index=edu_idx)
        new_course = st.text_input("Course / Interest", value=user.get("course", ""))

        save_btn = st.form_submit_button("Update Profile", type="primary", use_container_width=True)
        if save_btn:
            try:
                updated = update_user_profile(
                    user_id=user["id"],
                    full_name=new_name.strip(),
                    age=int(new_age),
                    education_level=new_edu,
                    course=new_course.strip(),
                )
                st.session_state["current_user"] = updated
                st.success("Profile updated!")
                st.rerun()
            except APIClientError as err:
                st.error(str(err))

    st.divider()
    if st.button("Log Out", use_container_width=True, key="btn_logout"):
        st.session_state.pop("current_user", None)
        st.session_state.pop("ai_rec_plan", None)
        st.session_state.pop("active_quiz", None)
        st.session_state.pop("quiz_result", None)
        st.rerun()


@st.dialog("Log In Required", width="small")
def _guest_prompt_dialog() -> None:
    """Popup shown when a guest tries to learn or save a topic without logging in."""
    action = st.session_state.get("guest_action_label", "start learning and save topics")
    st.markdown(
        f"""
        <div class="mn-card" style="background:{BRAND_COLORS['pista_soft']}; margin-bottom:0.8rem;">
            <h3 style="margin:0 0 0.35rem 0;">Log in to continue</h3>
            <p style="margin:0; color:{BRAND_COLORS['text_dark']};">
                Create a free MindNest account or log in to <b>{html.escape(action)}</b>,
                track your retention, and save your learning progress.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("Log In", type="primary", use_container_width=True, key="guest_login_btn"):
            trigger_auth_modal("login")
            st.rerun()
    with c2:
        if st.button("Sign Up Free", use_container_width=True, key="guest_signup_btn"):
            trigger_auth_modal("signup")
            st.rerun()


def _render_bell_notifications(user: Optional[dict]) -> None:
    """Render the top-right notification bell popover with due revisions & today's plan."""
    if not user:
        with st.popover("🔔"):
            st.markdown("**Study Reminders**")
            st.caption("Log in to receive daily revision alerts and study plan reminders!")
        return

    due_count = 0
    today_tasks: list[str] = []
    today_str = date.today().isoformat()

    try:
        overview = get_retention_overview(user_id=user["id"])
        due_count = overview.get("due_today_or_overdue_count", 0)
    except APIClientError:
        pass

    try:
        plans = get_study_plans(user["id"])
        for plan in plans:
            for d in plan.get("days", []):
                if d.get("status") == "pending" and d.get("scheduled_date") == today_str:
                    today_tasks.append(f"{plan['topic_name']}: {d['subtopic_title']}")
    except APIClientError:
        pass

    total_alerts = due_count + len(today_tasks)
    bell_label = f"🔔 {total_alerts}" if total_alerts > 0 else "🔔"

    with st.popover(bell_label):
        st.markdown("**Today's Reminders**")
        if due_count > 0:
            st.warning(f"🧠 {due_count} topic(s) due or overdue for revision.")
            if st.button("View Retention Analysis", key="bell_ret_btn", use_container_width=True):
                st.session_state["current_page"] = "RETENTION ANALYSIS"
                st.rerun()
        if today_tasks:
            st.info("📅 **Planned for today:**\n" + "\n".join(f"• {t}" for t in today_tasks))
            if st.button("Open Study Planning", key="bell_plan_btn", use_container_width=True):
                st.session_state["current_page"] = "PLANNING"
                st.rerun()
        if total_alerts == 0:
            st.success("All caught up! No overdue revisions right now.")


def render_top_bar(page_title: str) -> Optional[dict]:
    """
    Render the clean top header bar with page label on left,
    notification bell + circular profile avatar (or Log In / Sign Up pill) on right.
    """
    user = get_current_user()

    col_left, col_bell, col_profile = st.columns([4.2, 0.75, 1.55])
    with col_left:
        st.markdown(
            f"<div style='font-size:0.98rem; font-weight:600; color:{BRAND_COLORS['text_muted']}; "
            f"padding-top:0.45rem;'>{html.escape(page_title)}</div>",
            unsafe_allow_html=True,
        )

    with col_bell:
        _render_bell_notifications(user)

    with col_profile:
        if user:
            initials = get_initials(user)
            raw_name = (user.get("full_name") or "").strip()
            short_label = raw_name.split()[0] if raw_name else user.get("email", "Student").split("@")[0]
            c_av, c_btn = st.columns([1, 2.1])
            with c_av:
                st.markdown(
                    f"<div style='text-align:right;'><span class='mn-avatar-circle'>{html.escape(initials)}</span></div>",
                    unsafe_allow_html=True,
                )
            with c_btn:
                if st.button(short_label, key="top_profile_btn", use_container_width=True):
                    st.session_state["open_profile_modal"] = True
                    st.rerun()
        else:
            if st.button("Log In / Sign Up", key="top_signin_btn", type="primary", use_container_width=True):
                trigger_auth_modal("login")
                st.rerun()

    st.markdown(
        "<hr style='margin:0.45rem 0 1.05rem 0; border:none; border-top:1px solid #EAF3E7;'/>",
        unsafe_allow_html=True,
    )

    if user and not user.get("onboarding_completed", False):
        _onboarding_dialog(user)
    elif user and st.session_state.pop("open_profile_modal", False):
        _profile_dialog(user)
    elif not user and st.session_state.pop("open_auth_modal", False):
        _auth_dialog()
    elif not user and st.session_state.pop("open_guest_prompt", False):
        _guest_prompt_dialog()

    return user