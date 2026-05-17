"""
scheduler.py — Smart scheduling logic and AI recommendation engine.

The "AI Recommendation" ranks available employees by:
  1. Availability on that weekday
  2. Remaining hours this week (fairness)
  3. Skill level (senior > mid > junior)
  4. Number of shifts this week (lower = fairer)
"""

from datetime import datetime, timedelta
from database import (
    get_employees_for_store, get_availability,
    get_employee_weekly_hours, check_shift_conflict,
    get_leave_requests, get_conn
)

SKILL_RANK = {"senior": 3, "mid": 2, "junior": 1}
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _week_bounds(date_str: str):
    d = datetime.strptime(date_str, "%Y-%m-%d").date()
    start = d - timedelta(days=d.weekday())
    end   = start + timedelta(days=6)
    return start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d")


def _employee_on_leave(employee_id: int, shift_date: str) -> bool:
    """Check if employee has an approved leave covering shift_date."""
    leaves = get_leave_requests(status="approved")
    for lr in leaves:
        if lr["employee_id"] == employee_id:
            if lr["start_date"] <= shift_date <= lr["end_date"]:
                return True
    return False


def get_shift_count_this_week(employee_id: int, week_start: str, week_end: str) -> int:
    conn = get_conn()
    row = conn.execute("""
        SELECT COUNT(*) as cnt FROM shifts
        WHERE employee_id=? AND shift_date BETWEEN ? AND ?
        AND status!='cancelled'
    """, (employee_id, week_start, week_end)).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def recommend_employees(store_id: int, shift_date: str, shift_type: str, top_n: int = 5):
    """
    Return a ranked list of employee dicts for the given store/date/type.
    Each dict includes a 'score', 'issues', 'available' flag.
    """
    employees   = get_employees_for_store(store_id)
    day_of_week = datetime.strptime(shift_date, "%Y-%m-%d").strftime("%A")
    week_start, week_end = _week_bounds(shift_date)
    results = []

    for emp in employees:
        eid = emp["id"]
        avail_map    = get_availability(eid)
        is_available = bool(avail_map.get(day_of_week, 1))
        has_conflict = check_shift_conflict(eid, shift_date, shift_type)
        on_leave     = _employee_on_leave(eid, shift_date)
        weekly_hours = get_employee_weekly_hours(eid, week_start, week_end)
        shift_count  = get_shift_count_this_week(eid, week_start, week_end)
        max_hours    = emp.get("max_hours", 40)
        remaining    = max_hours - weekly_hours
        skill_score  = SKILL_RANK.get(emp.get("skill_level", "junior"), 1)

        issues = []
        if not is_available:
            issues.append("⚠️ Not available this day")
        if has_conflict:
            issues.append("❌ Already has a shift")
        if on_leave:
            issues.append("🏖️ On approved leave")
        if weekly_hours >= max_hours:
            issues.append(f"🔴 Overtime risk ({weekly_hours:.0f}/{max_hours}h)")

        # Score: higher is better
        # Penalise conflicts/leave heavily; reward availability + skill + remaining hours
        score = 0
        if not has_conflict and not on_leave:
            score += 50
        if is_available:
            score += 30
        score += skill_score * 5          # up to +15 for senior
        score += min(remaining, 20)       # remaining hours bonus (capped)
        score -= shift_count * 3          # fairness: fewer shifts = higher score

        results.append({
            **emp,
            "score":         score,
            "issues":        issues,
            "available":     is_available and not has_conflict and not on_leave,
            "weekly_hours":  weekly_hours,
            "remaining_hrs": remaining,
            "shift_count":   shift_count,
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]


def validate_shift_assignment(employee_id: int, store_id: int,
                               shift_date: str, shift_type: str):
    """
    Returns (ok: bool, warnings: list[str], errors: list[str]).
    ok=True means assignment can proceed (warnings are non-blocking).
    """
    warnings, errors = [], []
    day_of_week = datetime.strptime(shift_date, "%Y-%m-%d").strftime("%A")
    week_start, week_end = _week_bounds(shift_date)

    avail_map = get_availability(employee_id)
    if not avail_map.get(day_of_week, 1):
        warnings.append(f"Employee marked unavailable on {day_of_week}.")

    if check_shift_conflict(employee_id, shift_date, shift_type):
        errors.append("Employee already has a shift of this type on this date.")

    if _employee_on_leave(employee_id, shift_date):
        errors.append("Employee has an approved leave for this date.")

    from database import get_user_by_id
    emp = get_user_by_id(employee_id)
    if emp:
        weekly_hours = get_employee_weekly_hours(employee_id, week_start, week_end)
        if weekly_hours + 8 > emp["max_hours"]:
            warnings.append(
                f"Adding this shift would bring weekly hours to "
                f"{weekly_hours+8:.0f}/{emp['max_hours']}h — potential overtime."
            )

    ok = len(errors) == 0
    return ok, warnings, errors
