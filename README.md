# 🔷 ShiftSync HR — Employee Shift Management System

A professional, demo-ready HR workforce management prototype built entirely in Python.

---

## 🚀 Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the app
```bash
streamlit run app.py
```

The database is auto-created and seeded with 50 employees, 4 stores, and realistic shift data on first launch.

---

## 🔑 Demo Credentials

| Role          | Email                    | Password      |
|---------------|--------------------------|---------------|
| HR Admin      | hr@company.com           | admin123      |
| Store Manager | manager@company.com      | manager123    |
| Employee      | employee@company.com     | employee123   |

---

## 🏗️ Project Structure

```
shift_manager/
├── app.py          ← Main Streamlit UI & routing
├── database.py     ← SQLite schema + all CRUD helpers
├── auth.py         ← Login, password hashing, session
├── scheduler.py    ← AI recommendation engine + validation
├── data_seed.py    ← Demo data generator (50 employees)
├── requirements.txt
└── database/
    └── shifts.db   ← Auto-created SQLite database
```

---

## ✨ Features

### HR Admin
- **Dashboard** — KPI cards, store staffing, recent notifications, charts
- **Employee Management** — Add/edit/delete, set availability, assign stores
- **Multi-Store Management** — 4 stores (Trier + Luxembourg), live staffing levels
- **Smart Shift Scheduler** — Conflict detection, overtime warnings, AI recommendations
- **Weekly Calendar** — Color-coded shift view, filter by store/employee
- **Leave Management** — Approve/reject requests, stats
- **Analytics** — Utilization charts, store staffing, shift trend graphs
- **Notifications** — Real-time alerts for conflicts, leave, overtime

### Store Manager
- Dashboard, Employees, Shift Scheduler, Calendar, Leave Management, Notifications

### Employee
- My Portal — upcoming shifts, weekly hours, shift swap requests
- My Schedule — list + chart view
- Leave Request — submit & track
- Notifications

---

## 🤖 AI Recommendation Engine

When scheduling shifts, ShiftSync AI scores each available employee (0–100) based on:
1. **Availability** — Are they marked available that day? (+30)
2. **No conflicts** — No existing shift that day? (+50)
3. **Skill level** — Senior > Mid > Junior (+5-15)
4. **Fairness** — Fewer shifts this week = higher score
5. **Remaining hours** — More headroom before overtime = higher score

---

## 🏪 Demo Stores

- Trier Central Store (min 5 staff)
- Trier Bakery West (min 3 staff)
- Trier City Mall Branch (min 4 staff)
- Luxembourg Outlet (min 4 staff)

---

## 🛠️ Tech Stack

- **Streamlit** — Frontend UI
- **SQLite** — Database
- **Pandas** — Data handling
- **Plotly** — Charts & analytics
- **bcrypt** — Password security
- **Python 3.10+** — Backend logic
