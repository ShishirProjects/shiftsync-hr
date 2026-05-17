"""
app.py — ShiftSync HR · Main entry point.

Run with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import random

# ── Internal modules ──────────────────────────────────────────────────────────
from data_seed import run_seed
from auth import login, set_session, logout, current_user, is_logged_in, require_role
from database import (
    get_all_employees, get_all_stores, get_shifts, get_store_staffing_today,
    get_leave_requests, get_employee_leave_requests, update_leave_status,
    add_employee, update_employee, delete_employee,
    assign_employee_to_store, remove_employee_from_store,
    get_stores_for_employee, get_employees_for_store,
    get_availability, set_availability,
    create_shift, cancel_shift, check_shift_conflict,
    create_leave_request, create_swap_request, get_swap_requests,
    get_notifications, mark_notifications_read, add_notification,
    get_weekly_hours_per_employee, get_shifts_by_type_counts,
    get_daily_shift_counts, get_employee_weekly_hours, SHIFT_TIMES,
    get_user_by_id
)
from scheduler import recommend_employees, validate_shift_assignment
from auth import hash_password


# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="ShiftSync HR",
    page_icon="🔷",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Seed DB on first run ──────────────────────────────────────────────────────
if "seeded" not in st.session_state:
    run_seed()
    st.session_state["seeded"] = True


# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL CSS
# ─────────────────────────────────────────────────────────────────────────────
def inject_css():
    st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

/* ── Root tokens ── */
:root {
    --bg:       #0f1117;
    --surface:  #1a1d27;
    --surface2: #22263a;
    --border:   #2e3250;
    --accent:   #4f8ef7;
    --accent2:  #7c3aed;
    --success:  #10b981;
    --warning:  #f59e0b;
    --danger:   #ef4444;
    --text:     #e2e8f0;
    --muted:    #8892a4;
    --radius:   14px;
}

/* ── Global resets ── */
html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    background-color: var(--bg) !important;
    color: var(--text) !important;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: var(--surface) !important;
    border-right: 1px solid var(--border) !important;
}
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] span {
    color: var(--text) !important;
}

/* ── Radio nav buttons ── */
div[data-testid="stSidebar"] .stRadio > div {
    gap: 4px;
}
div[data-testid="stSidebar"] .stRadio > div label {
    display: block;
    padding: 10px 16px;
    border-radius: 10px;
    cursor: pointer;
    font-size: 14px;
    font-weight: 500;
    color: var(--muted) !important;
    transition: all .2s;
}
div[data-testid="stSidebar"] .stRadio > div label:hover {
    background: var(--surface2);
    color: var(--text) !important;
}
div[data-testid="stSidebar"] .stRadio > div [aria-checked="true"] + label {
    background: linear-gradient(135deg,#1a3460,#1e2d5a);
    color: var(--accent) !important;
    border-left: 3px solid var(--accent);
}

/* ── KPI cards ── */
.kpi-grid { display:flex; gap:16px; flex-wrap:wrap; margin-bottom:24px; }
.kpi-card {
    flex:1; min-width:160px;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 20px 22px;
    position: relative;
    overflow: hidden;
    transition: transform .2s, box-shadow .2s;
}
.kpi-card:hover { transform:translateY(-2px); box-shadow:0 8px 24px rgba(0,0,0,.3); }
.kpi-card::before {
    content:'';
    position:absolute; top:0; left:0; right:0; height:3px;
}
.kpi-card.blue::before  { background: var(--accent); }
.kpi-card.purple::before{ background: var(--accent2);}
.kpi-card.green::before { background: var(--success);}
.kpi-card.orange::before{ background: var(--warning);}
.kpi-card.red::before   { background: var(--danger); }
.kpi-label { font-size:12px; font-weight:600; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
.kpi-value { font-size:36px; font-weight:800; line-height:1.1; margin:6px 0 4px; }
.kpi-sub   { font-size:12px; color:var(--muted); }
.kpi-icon  { position:absolute; right:18px; top:18px; font-size:28px; opacity:.18; }

/* ── Section headers ── */
.section-title {
    font-size:22px; font-weight:700; color:var(--text);
    display:flex; align-items:center; gap:10px;
    margin-bottom:16px; padding-bottom:10px;
    border-bottom: 1px solid var(--border);
}

/* ── Alert pills ── */
.badge {
    display:inline-block; padding:3px 10px; border-radius:99px;
    font-size:11px; font-weight:700; letter-spacing:.04em;
}
.badge-blue    { background:#1e3a6e; color:var(--accent); }
.badge-green   { background:#0d3327; color:var(--success); }
.badge-orange  { background:#3d2a00; color:var(--warning); }
.badge-red     { background:#3b1515; color:var(--danger); }
.badge-purple  { background:#2d1b5e; color:#a78bfa; }

/* ── Notification cards ── */
.notif-card {
    background:var(--surface);
    border:1px solid var(--border);
    border-radius:10px;
    padding:12px 16px;
    margin-bottom:8px;
    display:flex; align-items:flex-start; gap:12px;
}
.notif-time { font-size:11px; color:var(--muted); white-space:nowrap; }

/* ── Shift pills ── */
.shift-morning   { background:#1a2e4a; color:#60a5fa; }
.shift-afternoon { background:#2a1f4a; color:#a78bfa; }
.shift-night     { background:#1a3330; color:#34d399; }
.shift-pill {
    display:inline-block; padding:2px 10px; border-radius:6px;
    font-size:12px; font-weight:600;
}

/* ── Tables ── */
.stDataFrame { border-radius:10px; overflow:hidden; }

/* ── Forms ── */
.stTextInput input, .stSelectbox select, .stNumberInput input {
    background: var(--surface2) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    color: var(--text) !important;
}

/* ── Buttons ── */
.stButton > button {
    background: linear-gradient(135deg, var(--accent), #3b6fd4) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-family: 'Plus Jakarta Sans', sans-serif !important;
    padding: 8px 20px !important;
    transition: opacity .2s !important;
}
.stButton > button:hover { opacity: .88 !important; }

/* ── Calendar grid ── */
.cal-grid {
    display:grid; grid-template-columns:repeat(7,1fr); gap:8px;
}
.cal-day {
    background:var(--surface); border:1px solid var(--border);
    border-radius:10px; padding:10px; min-height:100px;
}
.cal-day-header {
    font-size:11px; font-weight:700; color:var(--muted);
    text-transform:uppercase; letter-spacing:.06em; margin-bottom:6px;
}
.cal-shift {
    font-size:11px; padding:4px 8px; border-radius:6px;
    margin-bottom:4px; line-height:1.3;
}

/* ── Login card ── */
.login-wrapper {
    max-width:420px; margin:80px auto;
    background:var(--surface);
    border:1px solid var(--border);
    border-radius:20px; padding:40px;
}
.login-logo { font-size:48px; text-align:center; margin-bottom:8px; }
.login-title { text-align:center; font-size:26px; font-weight:800; }
.login-sub   { text-align:center; font-size:14px; color:var(--muted); margin-bottom:28px; }

/* ── Recommendation card ── */
.rec-card {
    background:var(--surface2);
    border:1px solid var(--border);
    border-radius:12px; padding:14px 18px;
    margin-bottom:10px;
    display:flex; justify-content:space-between; align-items:center;
}
.rec-score {
    font-size:22px; font-weight:800;
    color:var(--accent);
    font-family:'JetBrains Mono',monospace;
}

/* ── Store staffing bar ── */
.store-bar-wrap { margin-bottom:16px; }
.store-bar-label { font-size:13px; font-weight:600; margin-bottom:6px; display:flex; justify-content:space-between; }
.store-bar-bg { background:var(--surface2); border-radius:99px; height:10px; }
.store-bar-fill { height:10px; border-radius:99px; transition:width .5s; }

/* Hide Streamlit branding */
#MainMenu, footer, header { visibility:hidden; }
.block-container { padding-top: 24px !important; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
def kpi(label, value, sub="", color="blue", icon="📊"):
    return f"""
<div class="kpi-card {color}">
  <div class="kpi-icon">{icon}</div>
  <div class="kpi-label">{label}</div>
  <div class="kpi-value">{value}</div>
  <div class="kpi-sub">{sub}</div>
</div>"""


def badge(text, color="blue"):
    return f'<span class="badge badge-{color}">{text}</span>'


def shift_pill(stype):
    cls = {"Morning": "shift-morning", "Afternoon": "shift-afternoon", "Night": "shift-night"}
    return f'<span class="shift-pill {cls.get(stype,"")}">{stype}</span>'


def section(title, icon=""):
    st.markdown(f'<div class="section-title">{icon} {title}</div>', unsafe_allow_html=True)


def ago(dt_str):
    try:
        dt = datetime.fromisoformat(dt_str)
        diff = datetime.now() - dt
        if diff.seconds < 3600:
            return f"{diff.seconds//60}m ago"
        if diff.days == 0:
            return f"{diff.seconds//3600}h ago"
        return f"{diff.days}d ago"
    except Exception:
        return dt_str


# ─────────────────────────────────────────────────────────────────────────────
# LOGIN PAGE
# ─────────────────────────────────────────────────────────────────────────────
def page_login():
    st.markdown("""
<div class="login-wrapper">
  <div class="login-logo">🔷</div>
  <div class="login-title">ShiftSync HR</div>
  <div class="login-sub">Enterprise Workforce Management</div>
</div>
""", unsafe_allow_html=True)

    # Re-render inside real columns for form
    col = st.columns([1, 2, 1])[1]
    with col:
        st.markdown("### Sign in to your account")
        with st.form("login_form"):
            email    = st.text_input("Email address", placeholder="hr@company.com")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            submitted = st.form_submit_button("Sign In →", use_container_width=True)

        st.markdown("---")
        st.markdown("**Demo credentials**")
        st.code(
            "HR Admin  :  hr@company.com / admin123\n"
            "Manager   :  manager@company.com / manager123\n"
            "Employee  :  employee@company.com / employee123",
            language="text"
        )

        if submitted:
            user = login(email.strip(), password)
            if user:
                set_session(user)
                st.rerun()
            else:
                st.error("Invalid credentials. Please try again.")


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
def sidebar():
    user = current_user()
    role = user["role"]

    with st.sidebar:
        st.markdown("### 🔷 ShiftSync HR")
        st.markdown(f"**{user['name']}**  \n"
                    f"<span style='font-size:12px;color:#8892a4'>{role.title()}</span>",
                    unsafe_allow_html=True)
        st.divider()

        if role == "admin":
            pages = [
                "📊 Dashboard",
                "👥 Employees",
                "🏪 Stores",
                "📅 Shift Scheduler",
                "🗓️ Calendar",
                "🏖️ Leave Management",
                "📈 Analytics",
                "🔔 Notifications",
            ]
        elif role == "manager":
            pages = [
                "📊 Dashboard",
                "👥 Employees",
                "📅 Shift Scheduler",
                "🗓️ Calendar",
                "🏖️ Leave Management",
                "🔔 Notifications",
            ]
        else:  # employee
            pages = [
                "🏠 My Portal",
                "🗓️ My Schedule",
                "🏖️ Leave Request",
                "🔔 Notifications",
            ]

        page = st.radio("Navigation", pages, label_visibility="collapsed")

        st.divider()
        # Unread count
        notifs = get_notifications(user["id"], unread_only=True)
        if notifs:
            st.markdown(f'🔔 {badge(f"{len(notifs)} new", "orange")}',
                        unsafe_allow_html=True)

        if st.button("Sign Out", use_container_width=True):
            logout()
            st.rerun()

    return page.split(" ", 1)[-1].strip()   # strip emoji prefix


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: DASHBOARD
# ─────────────────────────────────────────────────────────────────────────────
def page_dashboard():
    section("Dashboard Overview", "📊")
    user = current_user()

    employees   = get_all_employees()
    stores      = get_all_stores()
    today_str   = datetime.now().strftime("%Y-%m-%d")
    shifts_today= get_shifts({"shift_date": today_str})
    all_leave   = get_leave_requests()
    on_leave    = [l for l in all_leave if l["status"] == "approved"
                   and l["start_date"] <= today_str <= l["end_date"]]

    # Overtime: employees with >40h this week
    week_data   = get_weekly_hours_per_employee()
    overtime    = [e for e in week_data if e["hours"] > e["max_hours"]]

    # Understaffed stores
    staffing    = get_store_staffing_today()
    understaffed= [s for s in staffing if s["scheduled"] < s["min_staff"]]

    # ── KPI Row ──────────────────────────────────────────────────────────────
    kpis_html = '<div class="kpi-grid">'
    kpis_html += kpi("Total Employees",   len(employees),       "Active workforce",        "blue",   "👥")
    kpis_html += kpi("Shifts Today",      len(shifts_today),    f"across {len(stores)} stores", "purple","📅")
    kpis_html += kpi("Understaffed",      len(understaffed),    "stores below minimum",    "red",    "⚠️")
    kpis_html += kpi("Overtime Alerts",   len(overtime),        "employees over hours",    "orange", "🔴")
    kpis_html += kpi("On Leave Today",    len(on_leave),        "approved absences",       "green",  "🏖️")
    kpis_html += '</div>'
    st.markdown(kpis_html, unsafe_allow_html=True)

    # ── Store staffing overview ───────────────────────────────────────────────
    c1, c2 = st.columns([1, 1])

    with c1:
        section("Store Staffing Today", "🏪")
        for s in staffing:
            ratio = min(s["scheduled"] / max(s["min_staff"], 1), 1.0)
            color = "#10b981" if ratio >= 1.0 else "#f59e0b" if ratio >= 0.6 else "#ef4444"
            pct   = int(ratio * 100)
            st.markdown(f"""
<div class="store-bar-wrap">
  <div class="store-bar-label">
    <span>{s['name']}</span>
    <span style="color:{color}">{s['scheduled']}/{s['min_staff']} staff</span>
  </div>
  <div class="store-bar-bg">
    <div class="store-bar-fill" style="width:{pct}%;background:{color}"></div>
  </div>
</div>
""", unsafe_allow_html=True)

    with c2:
        section("Recent Notifications", "🔔")
        notifs = get_notifications(user["id"])[:5]
        icon_map = {"warning": "⚠️", "error": "🔴", "success": "✅", "info": "ℹ️"}
        col_map  = {"warning": "#f59e0b", "error": "#ef4444", "success": "#10b981", "info": "#60a5fa"}
        for n in notifs:
            ic  = icon_map.get(n["type"], "ℹ️")
            col = col_map.get(n["type"], "#60a5fa")
            st.markdown(f"""
<div class="notif-card">
  <span style="font-size:20px">{ic}</span>
  <div style="flex:1">
    <div style="font-size:13px;font-weight:500">{n['message']}</div>
    <div class="notif-time">{ago(n['created_at'])}</div>
  </div>
</div>""", unsafe_allow_html=True)

    st.divider()

    # ── Mini charts ───────────────────────────────────────────────────────────
    c3, c4 = st.columns(2)

    with c3:
        section("Shift Distribution", "📊")
        stype_counts = get_shifts_by_type_counts()
        if stype_counts:
            fig = px.pie(
                values=list(stype_counts.values()),
                names=list(stype_counts.keys()),
                color_discrete_sequence=["#4f8ef7", "#7c3aed", "#10b981"],
                hole=0.55,
            )
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0", showlegend=True,
                legend=dict(bgcolor="rgba(0,0,0,0)"),
                margin=dict(l=0, r=0, t=10, b=10), height=260,
            )
            st.plotly_chart(fig, use_container_width=True)

    with c4:
        section("Daily Shifts (14 days)", "📈")
        daily = get_daily_shift_counts(14)
        if daily:
            df = pd.DataFrame(daily)
            fig = px.area(df, x="shift_date", y="cnt",
                          color_discrete_sequence=["#4f8ef7"],
                          labels={"shift_date": "", "cnt": "Shifts"})
            fig.update_traces(fill="tozeroy", line_width=2)
            fig.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                font_color="#e2e8f0",
                xaxis=dict(showgrid=False, color="#8892a4"),
                yaxis=dict(showgrid=True, gridcolor="#2e3250", color="#8892a4"),
                margin=dict(l=0, r=0, t=10, b=10), height=260,
            )
            st.plotly_chart(fig, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: EMPLOYEES
# ─────────────────────────────────────────────────────────────────────────────
def page_employees():
    section("Employee Management", "👥")
    user = current_user()

    tab1, tab2, tab3 = st.tabs(["📋 All Employees", "➕ Add Employee", "✏️ Edit / Delete"])

    # ── Tab 1: List ───────────────────────────────────────────────────────────
    with tab1:
        employees = get_all_employees()
        if not employees:
            st.info("No employees found.")
            return

        df = pd.DataFrame(employees)[["id","name","email","phone","role","skill_level","max_hours","store_names"]]
        df.columns = ["ID","Name","Email","Phone","Role","Skill","Max Hrs/Wk","Assigned Stores"]
        df.fillna("—", inplace=True)

        search = st.text_input("🔍 Search by name or email", key="emp_search")
        if search:
            mask = df["Name"].str.contains(search, case=False) | df["Email"].str.contains(search, case=False)
            df   = df[mask]

        col_filter = st.columns(3)
        with col_filter[0]:
            skill_filter = st.selectbox("Filter by skill", ["All", "junior", "mid", "senior"])
        with col_filter[1]:
            role_filter = st.selectbox("Filter by role", ["All", "employee", "manager", "admin"])

        if skill_filter != "All":
            df = df[df["Skill"] == skill_filter]
        if role_filter != "All":
            df = df[df["Role"] == role_filter]

        st.dataframe(df, use_container_width=True, height=450, hide_index=True)
        st.caption(f"Showing {len(df)} employees")

    # ── Tab 2: Add ────────────────────────────────────────────────────────────
    with tab2:
        with st.form("add_emp_form"):
            c1, c2 = st.columns(2)
            with c1:
                name     = st.text_input("Full Name *")
                email    = st.text_input("Email *")
                phone    = st.text_input("Phone")
            with c2:
                role     = st.selectbox("Role", ["employee", "manager"])
                skill    = st.selectbox("Skill Level", ["junior", "mid", "senior"])
                mhours   = st.number_input("Max Hours/Week", 20, 60, 40)

            pw = st.text_input("Password *", type="password", value="pass123")

            st.markdown("**Weekly Availability**")
            days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
            avail_cols = st.columns(7)
            avail = {}
            for i, d in enumerate(days):
                with avail_cols[i]:
                    avail[d] = st.checkbox(d[:3], value=True, key=f"avail_{d}")

            stores  = get_all_stores()
            s_names = [s["name"] for s in stores]
            sel_stores = st.multiselect("Assign to Stores", s_names)

            submitted = st.form_submit_button("➕ Add Employee", use_container_width=True)

        if submitted:
            if not name or not email or not pw:
                st.error("Name, email and password are required.")
            else:
                uid = add_employee(name, email, hash_password(pw), role, phone, skill, mhours)
                if uid:
                    for d, a in avail.items():
                        set_availability(uid, d, 1 if a else 0)
                    store_map = {s["name"]: s["id"] for s in stores}
                    for sname in sel_stores:
                        assign_employee_to_store(uid, store_map[sname])
                    st.success(f"✅ Employee **{name}** added successfully!")
                    add_notification(uid, "Welcome to ShiftSync HR! Your account is ready.", "success")
                else:
                    st.error("Email already exists.")

    # ── Tab 3: Edit / Delete ──────────────────────────────────────────────────
    with tab3:
        employees = get_all_employees()
        emp_options = {f"{e['name']} ({e['email']})": e for e in employees}
        chosen = st.selectbox("Select employee to manage", list(emp_options.keys()))

        if chosen:
            emp = emp_options[chosen]
            eid = emp["id"]

            with st.form("edit_emp_form"):
                c1, c2 = st.columns(2)
                with c1:
                    new_name  = st.text_input("Full Name", value=emp["name"])
                    new_phone = st.text_input("Phone", value=emp.get("phone",""))
                with c2:
                    new_role  = st.selectbox("Role", ["employee","manager","admin"],
                                             index=["employee","manager","admin"].index(emp["role"]))
                    new_skill = st.selectbox("Skill Level", ["junior","mid","senior"],
                                             index=["junior","mid","senior"].index(emp.get("skill_level","junior")))
                    new_mh    = st.number_input("Max Hours/Week", 20, 60, emp.get("max_hours",40))

                st.markdown("**Availability**")
                days  = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
                avmap = get_availability(eid)
                a_cols = st.columns(7)
                new_av = {}
                for i, d in enumerate(days):
                    with a_cols[i]:
                        new_av[d] = st.checkbox(d[:3], value=bool(avmap.get(d,1)), key=f"edit_av_{d}")

                stores    = get_all_stores()
                cur_stores= get_stores_for_employee(eid)
                cur_snames= [s["name"] for s in cur_stores]
                new_stores= st.multiselect("Stores", [s["name"] for s in stores], default=cur_snames)

                col_save, col_del = st.columns([3, 1])
                with col_save:
                    save = st.form_submit_button("💾 Save Changes", use_container_width=True)
                with col_del:
                    delete = st.form_submit_button("🗑️ Delete", use_container_width=True)

            if save:
                update_employee(eid, new_name, new_phone, new_role, new_skill, new_mh)
                for d, a in new_av.items():
                    set_availability(eid, d, 1 if a else 0)
                # Sync store assignments
                from database import get_conn
                conn = get_conn()
                conn.execute("DELETE FROM employee_stores WHERE employee_id=?", (eid,))
                conn.commit()
                conn.close()
                store_map = {s["name"]: s["id"] for s in stores}
                for sname in new_stores:
                    assign_employee_to_store(eid, store_map[sname])
                st.success("✅ Employee updated.")

            if delete:
                if eid == current_user()["id"]:
                    st.error("You cannot delete your own account.")
                else:
                    delete_employee(eid)
                    st.success(f"🗑️ {emp['name']} has been deleted.")
                    st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: STORES
# ─────────────────────────────────────────────────────────────────────────────
def page_stores():
    section("Multi-Store Management", "🏪")
    stores = get_all_stores()

    if not stores:
        st.info("No stores configured.")
        return

    tab1, tab2 = st.tabs(["🏪 Store Overview", "➕ Add Store"])

    with tab1:
        cols = st.columns(2)
        for i, store in enumerate(stores):
            emps     = get_employees_for_store(store["id"])
            staffing = get_store_staffing_today()
            today_s  = next((s for s in staffing if s["id"] == store["id"]), None)
            scheduled= today_s["scheduled"] if today_s else 0
            ratio    = min(scheduled / max(store["min_staff"], 1), 1.0)
            status_color = "#10b981" if ratio >= 1.0 else "#f59e0b" if ratio >= 0.6 else "#ef4444"

            with cols[i % 2]:
                st.markdown(f"""
<div class="kpi-card {'green' if ratio >= 1.0 else 'orange' if ratio >= 0.6 else 'red'}" style="margin-bottom:16px">
  <div style="display:flex;justify-content:space-between;align-items:flex-start">
    <div>
      <div class="kpi-label">{store['city']}</div>
      <div style="font-size:18px;font-weight:700;margin:4px 0">{store['name']}</div>
      <div style="font-size:13px;color:#8892a4">{store['address']}</div>
    </div>
    <div style="text-align:right">
      <div style="font-size:28px;font-weight:800;color:{status_color}">{scheduled}</div>
      <div style="font-size:11px;color:#8892a4">today / min {store['min_staff']}</div>
    </div>
  </div>
  <div style="margin-top:12px;font-size:13px;color:#8892a4">
    👥 {len(emps)} employees assigned
  </div>
</div>
""", unsafe_allow_html=True)

                with st.expander(f"👥 View {store['name']} Staff"):
                    if emps:
                        df = pd.DataFrame(emps)[["name","email","role","skill_level"]]
                        df.columns = ["Name","Email","Role","Skill"]
                        st.dataframe(df, use_container_width=True, hide_index=True)
                    else:
                        st.info("No employees assigned to this store.")

    with tab2:
        with st.form("add_store_form"):
            name     = st.text_input("Store Name *")
            address  = st.text_input("Address")
            city     = st.text_input("City")
            min_staff= st.number_input("Minimum Staff Required", 1, 20, 3)
            submitted= st.form_submit_button("➕ Add Store")
        if submitted and name:
            from database import add_store
            add_store(name, address, city, min_staff)
            st.success(f"✅ Store **{name}** added!")
            st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: SHIFT SCHEDULER
# ─────────────────────────────────────────────────────────────────────────────
def page_scheduler():
    section("Smart Shift Scheduler", "📅")

    tab1, tab2, tab3 = st.tabs(["➕ Assign Shift", "🤖 AI Recommendations", "📋 Manage Shifts"])

    # ── Tab 1: Assign ─────────────────────────────────────────────────────────
    with tab1:
        stores    = get_all_stores()
        employees = get_all_employees()

        if not stores or not employees:
            st.info("Add stores and employees first.")
            return

        c1, c2 = st.columns(2)
        with c1:
            store_choice = st.selectbox("Store", [s["name"] for s in stores])
            store_id = next(s["id"] for s in stores if s["name"] == store_choice)

        with c2:
            emp_choice = st.selectbox("Employee", [f"{e['name']} ({e['role']})" for e in employees])
            emp_idx    = [f"{e['name']} ({e['role']})" for e in employees].index(emp_choice)
            emp        = employees[emp_idx]

        c3, c4 = st.columns(2)
        with c3:
            shift_date  = st.date_input("Date", value=datetime.now().date() + timedelta(days=1))
        with c4:
            shift_type  = st.selectbox("Shift Type", ["Morning", "Afternoon", "Night"])

        sinfo = SHIFT_TIMES[shift_type]
        st.info(f"⏰ {shift_type} shift: **{sinfo[0]} – {sinfo[1]}**  ({sinfo[2]}h)")

        # Live validation
        date_str = shift_date.strftime("%Y-%m-%d")
        ok, warns, errs = validate_shift_assignment(emp["id"], store_id, date_str, shift_type)

        for w in warns:
            st.warning(f"⚠️ {w}")
        for e in errs:
            st.error(f"❌ {e}")

        if st.button("📅 Assign Shift", disabled=not ok):
            create_shift(emp["id"], store_id, date_str, shift_type)
            add_notification(emp["id"],
                f"New shift assigned: {shift_type} on {date_str} at {store_choice}", "info")
            st.success(f"✅ Shift assigned to **{emp['name']}**!")

    # ── Tab 2: AI Recommendations ─────────────────────────────────────────────
    with tab2:
        st.markdown("""
<div style="background:linear-gradient(135deg,#1a2e4a,#1a1d27);border:1px solid #2e3250;
border-radius:14px;padding:20px 24px;margin-bottom:20px">
  <div style="font-size:16px;font-weight:700;margin-bottom:4px">🤖 AI-Powered Recommendations</div>
  <div style="font-size:13px;color:#8892a4">
    ShiftSync AI ranks employees by availability, workload, skill match and scheduling fairness.
  </div>
</div>
""", unsafe_allow_html=True)

        stores = get_all_stores()
        c1, c2, c3 = st.columns(3)
        with c1:
            rec_store  = st.selectbox("Store", [s["name"] for s in stores], key="rec_store")
            rec_store_id = next(s["id"] for s in stores if s["name"] == rec_store)
        with c2:
            rec_date   = st.date_input("Date", value=datetime.now().date() + timedelta(days=1), key="rec_date")
        with c3:
            rec_type   = st.selectbox("Shift Type", ["Morning","Afternoon","Night"], key="rec_type")

        if st.button("🔍 Find Best Employees"):
            recs = recommend_employees(rec_store_id, rec_date.strftime("%Y-%m-%d"), rec_type, top_n=5)
            if not recs:
                st.warning("No employees assigned to this store.")
            else:
                st.markdown("### Top Recommendations")
                for rank, r in enumerate(recs, 1):
                    medal = ["🥇","🥈","🥉","4️⃣","5️⃣"][rank-1]
                    avail_badge = (
                        '<span style="color:#10b981;font-weight:700">✅ Available</span>'
                        if r["available"] else
                        '<span style="color:#ef4444;font-weight:700">⚠️ Issues</span>'
                    )
                    issues_html = " &nbsp;·&nbsp; ".join(r["issues"]) if r["issues"] else "—"
                    st.markdown(f"""
<div class="rec-card">
  <div style="display:flex;align-items:center;gap:14px;flex:1">
    <div style="font-size:26px">{medal}</div>
    <div>
      <div style="font-weight:700;font-size:15px">{r['name']}</div>
      <div style="font-size:12px;color:#8892a4">
        {r['skill_level'].title()} &nbsp;·&nbsp;
        {r['weekly_hours']:.0f}h this week &nbsp;·&nbsp;
        {r['shift_count']} shifts &nbsp;·&nbsp;
        {avail_badge}
      </div>
      <div style="font-size:11px;color:#f59e0b;margin-top:4px">{issues_html}</div>
    </div>
  </div>
  <div class="rec-score">{int(r['score'])}</div>
</div>
""", unsafe_allow_html=True)

                    if r["available"]:
                        if st.button(f"Assign {r['name']}", key=f"assign_{r['id']}"):
                            create_shift(r["id"], rec_store_id,
                                         rec_date.strftime("%Y-%m-%d"), rec_type)
                            st.success(f"✅ Shift assigned to {r['name']}")
                            st.rerun()

    # ── Tab 3: Manage shifts ──────────────────────────────────────────────────
    with tab3:
        stores = get_all_stores()
        c1, c2 = st.columns(2)
        with c1:
            f_store = st.selectbox("Filter by Store", ["All"] + [s["name"] for s in stores],
                                   key="ms_store")
        with c2:
            f_date = st.date_input("Filter by Date", value=datetime.now().date(), key="ms_date")

        filters = {"shift_date": f_date.strftime("%Y-%m-%d")}
        if f_store != "All":
            sid = next(s["id"] for s in stores if s["name"] == f_store)
            filters["store_id"] = sid

        shifts = get_shifts(filters)
        if not shifts:
            st.info("No shifts found for the selected filters.")
        else:
            for sh in shifts:
                col_a, col_b, col_c, col_d = st.columns([3, 2, 2, 1])
                with col_a:
                    st.markdown(f"**{sh['emp_name']}**  \n"
                                f"<span style='font-size:12px;color:#8892a4'>{sh['store_name']}</span>",
                                unsafe_allow_html=True)
                with col_b:
                    st.markdown(shift_pill(sh["shift_type"]), unsafe_allow_html=True)
                with col_c:
                    st.markdown(f"`{sh['start_time']} – {sh['end_time']}`")
                with col_d:
                    if st.button("Cancel", key=f"cancel_{sh['id']}"):
                        cancel_shift(sh["id"])
                        st.rerun()
                st.divider()


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: CALENDAR
# ─────────────────────────────────────────────────────────────────────────────
def page_calendar():
    section("Weekly Shift Calendar", "🗓️")

    stores    = get_all_stores()
    employees = get_all_employees()

    c1, c2, c3 = st.columns(3)
    with c1:
        # Week picker
        week_offset = st.number_input("Week offset (0 = this week)", -4, 4, 0)
    with c2:
        f_store = st.selectbox("Filter Store", ["All"] + [s["name"] for s in stores],
                               key="cal_store")
    with c3:
        f_emp = st.selectbox("Filter Employee", ["All"] + [e["name"] for e in employees],
                             key="cal_emp")

    today  = datetime.now().date()
    monday = today - timedelta(days=today.weekday()) + timedelta(weeks=week_offset)
    week_days = [monday + timedelta(days=i) for i in range(7)]

    # Pull all shifts for the week
    week_start = week_days[0].strftime("%Y-%m-%d")
    week_end   = week_days[-1].strftime("%Y-%m-%d")
    from database import get_conn
    conn   = get_conn()
    shifts = conn.execute("""
        SELECT sh.*, u.name as emp_name, s.name as store_name
        FROM shifts sh JOIN users u ON u.id=sh.employee_id
        JOIN stores s ON s.id=sh.store_id
        WHERE sh.shift_date BETWEEN ? AND ? AND sh.status!='cancelled'
        ORDER BY sh.shift_date, sh.start_time
    """, (week_start, week_end)).fetchall()
    conn.close()
    shifts = [dict(s) for s in shifts]

    # Apply filters
    if f_store != "All":
        shifts = [s for s in shifts if s["store_name"] == f_store]
    if f_emp != "All":
        shifts = [s for s in shifts if s["emp_name"] == f_emp]

    # Build shift map
    shift_map = {}
    for sh in shifts:
        shift_map.setdefault(sh["shift_date"], []).append(sh)

    DAY_LABELS = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    SHIFT_BG   = {"Morning":"#1a2e4a","Afternoon":"#2a1f4a","Night":"#1a3330"}
    SHIFT_FG   = {"Morning":"#60a5fa","Afternoon":"#a78bfa","Night":"#34d399"}

    # Header row
    header_cols = st.columns(7)
    for i, (d, wd) in enumerate(zip(week_days, DAY_LABELS)):
        is_today = d == today
        with header_cols[i]:
            style = "font-weight:700;color:#4f8ef7;" if is_today else "color:#8892a4;"
            st.markdown(f"<div style='{style}font-size:12px;text-align:center'>"
                        f"{wd}<br><span style='font-size:18px'>{d.day}</span></div>",
                        unsafe_allow_html=True)

    # Calendar body
    grid_cols = st.columns(7)
    for i, day in enumerate(week_days):
        ds    = day.strftime("%Y-%m-%d")
        day_shifts = shift_map.get(ds, [])
        with grid_cols[i]:
            is_today = day == today
            border   = "border:1px solid #4f8ef7;" if is_today else "border:1px solid #2e3250;"
            html     = f'<div style="background:#1a1d27;{border}border-radius:10px;padding:8px;min-height:140px">'
            if day_shifts:
                for sh in day_shifts[:6]:
                    bg = SHIFT_BG.get(sh["shift_type"], "#1a2e4a")
                    fg = SHIFT_FG.get(sh["shift_type"], "#60a5fa")
                    name_short = sh["emp_name"].split()[0]
                    html += (f'<div style="background:{bg};color:{fg};border-radius:6px;'
                             f'padding:3px 7px;font-size:10px;margin-bottom:4px;font-weight:600">'
                             f'{name_short} · {sh["shift_type"][:3]}</div>')
                if len(day_shifts) > 6:
                    html += f'<div style="font-size:10px;color:#8892a4">+{len(day_shifts)-6} more</div>'
            else:
                html += '<div style="font-size:11px;color:#2e3250;padding:8px 0">No shifts</div>'
            html += '</div>'
            st.markdown(html, unsafe_allow_html=True)

    st.caption(f"Week of {monday.strftime('%B %d, %Y')} · {len(shifts)} shifts displayed")


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: LEAVE MANAGEMENT
# ─────────────────────────────────────────────────────────────────────────────
def page_leave():
    section("Leave Management", "🏖️")
    user = current_user()
    role = user["role"]

    if role in ("admin", "manager"):
        tab1, tab2 = st.tabs(["📋 All Requests", "📊 Leave Stats"])

        with tab1:
            leaves = get_leave_requests()
            if not leaves:
                st.info("No leave requests.")
                return

            status_filter = st.selectbox("Filter by Status", ["All","pending","approved","rejected"])
            if status_filter != "All":
                leaves = [l for l in leaves if l["status"] == status_filter]

            for lr in leaves:
                status_color = {"pending":"orange","approved":"green","rejected":"red"}.get(lr["status"],"blue")
                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                with c1:
                    st.markdown(f"**{lr['emp_name']}**  \n"
                                f"<span style='font-size:12px;color:#8892a4'>{lr.get('reason','')}</span>",
                                unsafe_allow_html=True)
                with c2:
                    st.markdown(f"`{lr['start_date']}` → `{lr['end_date']}`")
                with c3:
                    st.markdown(badge(lr["status"].upper(), status_color), unsafe_allow_html=True)
                with c4:
                    if lr["status"] == "pending":
                        col_a, col_b = st.columns(2)
                        with col_a:
                            if st.button("✅", key=f"appr_{lr['id']}"):
                                update_leave_status(lr["id"], "approved", user["id"])
                                add_notification(lr["employee_id"],
                                    "Your leave request has been approved ✅", "success")
                                st.rerun()
                        with col_b:
                            if st.button("❌", key=f"rej_{lr['id']}"):
                                update_leave_status(lr["id"], "rejected", user["id"])
                                add_notification(lr["employee_id"],
                                    "Your leave request was not approved.", "warning")
                                st.rerun()
                st.divider()

        with tab2:
            leaves_all = get_leave_requests()
            df = pd.DataFrame(leaves_all)
            if df.empty:
                st.info("No data yet.")
            else:
                counts = df.groupby("status").size().reset_index(name="count")
                fig = px.bar(counts, x="status", y="count", color="status",
                             color_discrete_map={"pending":"#f59e0b","approved":"#10b981","rejected":"#ef4444"})
                fig.update_layout(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                  font_color="#e2e8f0", showlegend=False,
                                  xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="#2e3250"))
                st.plotly_chart(fig, use_container_width=True)

    else:
        # Employee view: request leave
        tab1, tab2 = st.tabs(["📝 Request Leave", "📋 My Requests"])

        with tab1:
            with st.form("leave_form"):
                start = st.date_input("Start Date")
                end   = st.date_input("End Date")
                reason= st.text_area("Reason for Leave")
                sub   = st.form_submit_button("Submit Request")
            if sub:
                if end < start:
                    st.error("End date must be after start date.")
                else:
                    create_leave_request(user["id"],
                                         start.strftime("%Y-%m-%d"),
                                         end.strftime("%Y-%m-%d"), reason)
                    st.success("✅ Leave request submitted!")

        with tab2:
            my_leaves = get_employee_leave_requests(user["id"])
            if not my_leaves:
                st.info("No leave requests submitted yet.")
            for lr in my_leaves:
                status_color = {"pending":"orange","approved":"green","rejected":"red"}.get(lr["status"],"blue")
                st.markdown(
                    f"`{lr['start_date']}` → `{lr['end_date']}`  "
                    f"{badge(lr['status'].upper(), status_color)}  "
                    f"_{lr.get('reason','')}_",
                    unsafe_allow_html=True
                )
                st.divider()


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: ANALYTICS
# ─────────────────────────────────────────────────────────────────────────────
def page_analytics():
    section("Analytics & Insights", "📈")

    tab1, tab2, tab3 = st.tabs(["👥 Employee Utilization", "🏪 Store Staffing", "📅 Shift Trends"])

    with tab1:
        week_data = get_weekly_hours_per_employee()
        if not week_data:
            st.info("No data available.")
            return
        df = pd.DataFrame(week_data)
        df["utilization"] = (df["hours"] / df["max_hours"] * 100).round(1)
        df["color"] = df["utilization"].apply(
            lambda x: "#ef4444" if x > 100 else "#f59e0b" if x > 85 else "#10b981"
        )
        df_top = df.nlargest(20, "hours")

        fig = go.Figure()
        fig.add_trace(go.Bar(
            y=df_top["name"], x=df_top["hours"],
            orientation="h",
            marker_color=df_top["color"].tolist(),
            text=df_top["utilization"].astype(str) + "%",
            textposition="outside",
        ))
        fig.add_vline(x=40, line_dash="dash", line_color="#8892a4",
                      annotation_text="40h limit", annotation_position="top right")
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0", height=500, margin=dict(l=0, r=60, t=20, b=20),
            xaxis=dict(title="Hours This Week", showgrid=True, gridcolor="#2e3250"),
            yaxis=dict(showgrid=False),
        )
        st.plotly_chart(fig, use_container_width=True)

        overtime_count = len(df[df["hours"] > df["max_hours"]])
        col1, col2, col3 = st.columns(3)
        col1.metric("Avg Utilization", f"{df['utilization'].mean():.1f}%")
        col2.metric("Overtime Employees", overtime_count)
        col3.metric("Total Hours Scheduled", f"{df['hours'].sum():.0f}h")

    with tab2:
        stores   = get_all_stores()
        staffing = get_store_staffing_today()
        df       = pd.DataFrame(staffing)
        if df.empty:
            st.info("No data.")
            return

        df["gap"]    = df["min_staff"] - df["scheduled"]
        df["status"] = df.apply(
            lambda r: "Overstaffed" if r["scheduled"] > r["min_staff"]
            else "Understaffed" if r["scheduled"] < r["min_staff"] else "OK",
            axis=1
        )

        fig = go.Figure()
        fig.add_trace(go.Bar(name="Scheduled", x=df["name"], y=df["scheduled"],
                             marker_color="#4f8ef7"))
        fig.add_trace(go.Bar(name="Minimum Required", x=df["name"], y=df["min_staff"],
                             marker_color="#2e3250"))
        fig.update_layout(
            barmode="group",
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0", height=350,
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="#2e3250"),
            legend=dict(bgcolor="rgba(0,0,0,0)"),
        )
        st.plotly_chart(fig, use_container_width=True)

        # Status table
        df_show = df[["name","scheduled","min_staff","status"]].copy()
        df_show.columns = ["Store","Scheduled","Min Required","Status"]
        st.dataframe(df_show, use_container_width=True, hide_index=True)

    with tab3:
        daily = get_daily_shift_counts(21)
        if not daily:
            st.info("No shift data.")
            return
        df = pd.DataFrame(daily)

        fig = px.bar(df, x="shift_date", y="cnt",
                     color_discrete_sequence=["#4f8ef7"],
                     labels={"shift_date": "Date", "cnt": "Total Shifts"})
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0", height=350,
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="#2e3250"),
        )
        st.plotly_chart(fig, use_container_width=True)

        stype = get_shifts_by_type_counts()
        if stype:
            fig2 = px.pie(values=list(stype.values()), names=list(stype.keys()),
                          color_discrete_sequence=["#4f8ef7","#7c3aed","#10b981"],
                          hole=0.6)
            fig2.update_layout(
                paper_bgcolor="rgba(0,0,0,0)", font_color="#e2e8f0",
                legend=dict(bgcolor="rgba(0,0,0,0)"), height=300,
            )
            st.plotly_chart(fig2, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: NOTIFICATIONS
# ─────────────────────────────────────────────────────────────────────────────
def page_notifications():
    section("Notification Center", "🔔")
    user = current_user()

    notifs = get_notifications(user["id"])
    unread = [n for n in notifs if not n["is_read"]]

    c1, c2 = st.columns([3, 1])
    with c1:
        st.markdown(f"**{len(notifs)}** total  ·  **{len(unread)}** unread")
    with c2:
        if unread and st.button("Mark all read"):
            mark_notifications_read(user["id"])
            st.rerun()

    st.divider()

    icon_map  = {"warning":"⚠️","error":"🔴","success":"✅","info":"ℹ️"}
    color_map = {"warning":"#f59e0b","error":"#ef4444","success":"#10b981","info":"#4f8ef7"}

    if not notifs:
        st.info("No notifications yet.")
        return

    for n in notifs:
        ic    = icon_map.get(n["type"],"ℹ️")
        col   = color_map.get(n["type"],"#4f8ef7")
        unread_dot = "🔵 " if not n["is_read"] else ""
        st.markdown(f"""
<div class="notif-card" style="border-left:3px solid {col}">
  <span style="font-size:20px">{ic}</span>
  <div style="flex:1">
    <div style="font-size:13px;font-weight:{'600' if not n['is_read'] else '400'}">
      {unread_dot}{n['message']}
    </div>
    <div class="notif-time">{ago(n['created_at'])}</div>
  </div>
</div>""", unsafe_allow_html=True)


# ─────────────────────────────────────────────────────────────────────────────
# PAGE: EMPLOYEE PORTAL
# ─────────────────────────────────────────────────────────────────────────────
def page_my_portal():
    section("My Employee Portal", "🏠")
    user = current_user()
    uid  = user["id"]

    today = datetime.now().date()
    week_start = (today - timedelta(days=today.weekday())).strftime("%Y-%m-%d")
    week_end   = (today - timedelta(days=today.weekday()) + timedelta(days=6)).strftime("%Y-%m-%d")

    my_shifts = get_shifts({"employee_id": uid})
    week_hours = get_employee_weekly_hours(uid, week_start, week_end)
    emp        = get_user_by_id(uid)
    max_hours  = emp.get("max_hours", 40) if emp else 40

    # KPI row
    upcoming = [s for s in my_shifts if s["shift_date"] >= today.strftime("%Y-%m-%d")]
    kpi_html = '<div class="kpi-grid">'
    kpi_html += kpi("This Week", f"{week_hours:.0f}h", f"of {max_hours}h max", "blue", "⏱️")
    kpi_html += kpi("Upcoming Shifts", len(upcoming), "scheduled", "purple", "📅")
    kpi_html += kpi("Utilization", f"{min(week_hours/max_hours*100,100):.0f}%", "this week", "green" if week_hours <= max_hours else "red", "📊")
    kpi_html += '</div>'
    st.markdown(kpi_html, unsafe_allow_html=True)

    c1, c2 = st.columns(2)

    with c1:
        section("Upcoming Shifts", "📅")
        next_shifts = sorted(upcoming, key=lambda x: x["shift_date"])[:10]
        if not next_shifts:
            st.info("No upcoming shifts scheduled.")
        for sh in next_shifts:
            st.markdown(f"""
<div class="notif-card">
  <div>
    <div style="font-weight:700">{sh['shift_date']}</div>
    <div style="font-size:12px;color:#8892a4">{sh['store_name']}</div>
  </div>
  <div style="margin-left:auto">{shift_pill(sh['shift_type'])}</div>
  <div style="font-size:12px;color:#8892a4;margin-left:12px">{sh['start_time']}–{sh['end_time']}</div>
</div>
""", unsafe_allow_html=True)

    with c2:
        section("Request Shift Swap", "🔄")
        if not my_shifts:
            st.info("No shifts available to swap.")
        else:
            shift_options = {
                f"{s['shift_date']} · {s['shift_type']} · {s['store_name']}": s["id"]
                for s in upcoming[:20]
            }
            if shift_options:
                with st.form("swap_form"):
                    chosen_shift = st.selectbox("Select shift to swap", list(shift_options.keys()))
                    reason       = st.text_area("Reason for swap request")
                    sub          = st.form_submit_button("Submit Swap Request")
                if sub:
                    create_swap_request(uid, shift_options[chosen_shift], reason)
                    st.success("✅ Swap request submitted for review!")
            else:
                st.info("No upcoming shifts to swap.")


def page_my_schedule():
    section("My Schedule", "🗓️")
    user = current_user()
    uid  = user["id"]

    my_shifts = get_shifts({"employee_id": uid})
    if not my_shifts:
        st.info("No shifts found.")
        return

    df = pd.DataFrame(my_shifts)[["shift_date","shift_type","store_name","start_time","end_time","hours","status"]]
    df.columns = ["Date","Shift","Store","Start","End","Hours","Status"]
    df = df.sort_values("Date", ascending=False)

    tab1, tab2 = st.tabs(["📋 List View", "📊 Hours Chart"])

    with tab1:
        search_date = st.date_input("Filter from date", value=datetime.now().date() - timedelta(days=7))
        df_filtered = df[df["Date"] >= search_date.strftime("%Y-%m-%d")]
        st.dataframe(df_filtered, use_container_width=True, hide_index=True)

    with tab2:
        df_chart = df.copy()
        df_chart["Date"] = pd.to_datetime(df_chart["Date"])
        df_grouped = df_chart.groupby("Date")["Hours"].sum().reset_index()
        fig = px.bar(df_grouped, x="Date", y="Hours",
                     color_discrete_sequence=["#4f8ef7"])
        fig.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font_color="#e2e8f0",
            xaxis=dict(showgrid=False), yaxis=dict(showgrid=True, gridcolor="#2e3250"),
        )
        st.plotly_chart(fig, use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# MAIN ROUTER
# ─────────────────────────────────────────────────────────────────────────────
def main():
    inject_css()

    if not is_logged_in():
        page_login()
        return

    page = sidebar()
    user = current_user()
    role = user["role"]

    # Route
    if page == "Dashboard":
        page_dashboard()
    elif page == "Employees" and role in ("admin", "manager"):
        page_employees()
    elif page == "Stores" and role == "admin":
        page_stores()
    elif page == "Shift Scheduler" and role in ("admin", "manager"):
        page_scheduler()
    elif page == "Calendar" and role in ("admin", "manager"):
        page_calendar()
    elif page == "Leave Management":
        page_leave()
    elif page == "Analytics" and role == "admin":
        page_analytics()
    elif page == "Notifications":
        page_notifications()
    elif page == "My Portal" and role == "employee":
        page_my_portal()
    elif page == "My Schedule" and role == "employee":
        page_my_schedule()
    elif page == "Leave Request" and role == "employee":
        page_leave()
    else:
        st.warning("Page not found or access denied.")


if __name__ == "__main__":
    main()
