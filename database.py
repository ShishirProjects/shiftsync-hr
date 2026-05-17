"""
database.py — SQLite setup and all CRUD helpers.
All tables are created here; other modules import these functions.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "database", "shifts.db")


def get_conn():
    """Return a connection with row_factory so rows behave like dicts."""
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


# ─── Schema ──────────────────────────────────────────────────────────────────

def init_db():
    """Create all tables if they don't exist."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = get_conn()
    c = conn.cursor()

    c.executescript("""
    CREATE TABLE IF NOT EXISTS users (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        name        TEXT NOT NULL,
        email       TEXT UNIQUE NOT NULL,
        password    TEXT NOT NULL,
        role        TEXT NOT NULL DEFAULT 'employee',
        phone       TEXT,
        skill_level TEXT DEFAULT 'junior',
        max_hours   INTEGER DEFAULT 40,
        created_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS stores (
        id        INTEGER PRIMARY KEY AUTOINCREMENT,
        name      TEXT NOT NULL,
        address   TEXT,
        city      TEXT,
        min_staff INTEGER DEFAULT 3
    );

    CREATE TABLE IF NOT EXISTS employee_stores (
        employee_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        store_id    INTEGER REFERENCES stores(id) ON DELETE CASCADE,
        PRIMARY KEY (employee_id, store_id)
    );

    CREATE TABLE IF NOT EXISTS availability (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        day_of_week TEXT NOT NULL,   -- 'Monday','Tuesday',...
        available   INTEGER DEFAULT 1
    );

    CREATE TABLE IF NOT EXISTS shifts (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        store_id    INTEGER REFERENCES stores(id) ON DELETE CASCADE,
        shift_date  TEXT NOT NULL,   -- YYYY-MM-DD
        shift_type  TEXT NOT NULL,   -- 'Morning','Afternoon','Night'
        start_time  TEXT NOT NULL,
        end_time    TEXT NOT NULL,
        hours       REAL NOT NULL,
        status      TEXT DEFAULT 'scheduled',   -- scheduled/completed/cancelled
        created_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS leave_requests (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        employee_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
        start_date  TEXT NOT NULL,
        end_date    TEXT NOT NULL,
        reason      TEXT,
        status      TEXT DEFAULT 'pending',   -- pending/approved/rejected
        reviewed_by INTEGER REFERENCES users(id),
        created_at  TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS shift_swaps (
        id              INTEGER PRIMARY KEY AUTOINCREMENT,
        requester_id    INTEGER REFERENCES users(id),
        target_id       INTEGER REFERENCES users(id),
        shift_id        INTEGER REFERENCES shifts(id),
        reason          TEXT,
        status          TEXT DEFAULT 'pending',
        created_at      TEXT DEFAULT (datetime('now'))
    );

    CREATE TABLE IF NOT EXISTS notifications (
        id          INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id     INTEGER REFERENCES users(id),
        message     TEXT NOT NULL,
        type        TEXT DEFAULT 'info',   -- info/warning/error/success
        is_read     INTEGER DEFAULT 0,
        created_at  TEXT DEFAULT (datetime('now'))
    );
    """)

    conn.commit()
    conn.close()


# ─── Users ───────────────────────────────────────────────────────────────────

def get_all_employees():
    conn = get_conn()
    rows = conn.execute("""
        SELECT u.*, GROUP_CONCAT(s.name, ', ') as store_names
        FROM users u
        LEFT JOIN employee_stores es ON es.employee_id = u.id
        LEFT JOIN stores s ON s.id = es.store_id
        WHERE u.role IN ('employee','manager')
        GROUP BY u.id
        ORDER BY u.name
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_user_by_email(email):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_user_by_id(uid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_employee(name, email, password, role, phone, skill_level, max_hours):
    conn = get_conn()
    try:
        conn.execute("""
            INSERT INTO users (name,email,password,role,phone,skill_level,max_hours)
            VALUES (?,?,?,?,?,?,?)
        """, (name, email, password, role, phone, skill_level, max_hours))
        conn.commit()
        uid = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        conn.close()
        return uid
    except sqlite3.IntegrityError:
        conn.close()
        return None


def update_employee(uid, name, phone, role, skill_level, max_hours):
    conn = get_conn()
    conn.execute("""
        UPDATE users SET name=?,phone=?,role=?,skill_level=?,max_hours=?
        WHERE id=?
    """, (name, phone, role, skill_level, max_hours, uid))
    conn.commit()
    conn.close()


def delete_employee(uid):
    conn = get_conn()
    conn.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()
    conn.close()


# ─── Stores ──────────────────────────────────────────────────────────────────

def get_all_stores():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM stores ORDER BY name").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_store_by_id(sid):
    conn = get_conn()
    row = conn.execute("SELECT * FROM stores WHERE id=?", (sid,)).fetchone()
    conn.close()
    return dict(row) if row else None


def add_store(name, address, city, min_staff):
    conn = get_conn()
    conn.execute("INSERT INTO stores (name,address,city,min_staff) VALUES (?,?,?,?)",
                 (name, address, city, min_staff))
    conn.commit()
    conn.close()


def assign_employee_to_store(employee_id, store_id):
    conn = get_conn()
    conn.execute("""
        INSERT OR IGNORE INTO employee_stores (employee_id, store_id)
        VALUES (?,?)
    """, (employee_id, store_id))
    conn.commit()
    conn.close()


def remove_employee_from_store(employee_id, store_id):
    conn = get_conn()
    conn.execute("DELETE FROM employee_stores WHERE employee_id=? AND store_id=?",
                 (employee_id, store_id))
    conn.commit()
    conn.close()


def get_stores_for_employee(employee_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.* FROM stores s
        JOIN employee_stores es ON es.store_id = s.id
        WHERE es.employee_id=?
    """, (employee_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employees_for_store(store_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT u.* FROM users u
        JOIN employee_stores es ON es.employee_id = u.id
        WHERE es.store_id=?
        ORDER BY u.name
    """, (store_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Availability ─────────────────────────────────────────────────────────────

def set_availability(employee_id, day, available):
    conn = get_conn()
    existing = conn.execute(
        "SELECT id FROM availability WHERE employee_id=? AND day_of_week=?",
        (employee_id, day)
    ).fetchone()
    if existing:
        conn.execute(
            "UPDATE availability SET available=? WHERE employee_id=? AND day_of_week=?",
            (available, employee_id, day)
        )
    else:
        conn.execute(
            "INSERT INTO availability (employee_id, day_of_week, available) VALUES (?,?,?)",
            (employee_id, day, available)
        )
    conn.commit()
    conn.close()


def get_availability(employee_id):
    conn = get_conn()
    rows = conn.execute(
        "SELECT * FROM availability WHERE employee_id=?", (employee_id,)
    ).fetchall()
    conn.close()
    return {r["day_of_week"]: r["available"] for r in rows}


# ─── Shifts ──────────────────────────────────────────────────────────────────

SHIFT_TIMES = {
    "Morning":   ("06:00", "14:00", 8),
    "Afternoon": ("14:00", "22:00", 8),
    "Night":     ("22:00", "06:00", 8),
}


def create_shift(employee_id, store_id, shift_date, shift_type):
    start, end, hours = SHIFT_TIMES[shift_type]
    conn = get_conn()
    conn.execute("""
        INSERT INTO shifts (employee_id,store_id,shift_date,shift_type,start_time,end_time,hours)
        VALUES (?,?,?,?,?,?,?)
    """, (employee_id, store_id, shift_date, shift_type, start, end, hours))
    conn.commit()
    conn.close()


def get_shifts(filters=None):
    """Return shifts with employee and store info. filters: dict of column=value."""
    conn = get_conn()
    q = """
        SELECT sh.*, u.name as emp_name, u.email as emp_email,
               s.name as store_name, u.skill_level
        FROM shifts sh
        JOIN users u ON u.id = sh.employee_id
        JOIN stores s ON s.id = sh.store_id
        WHERE sh.status != 'cancelled'
    """
    params = []
    if filters:
        for k, v in filters.items():
            q += f" AND sh.{k}=?"
            params.append(v)
    q += " ORDER BY sh.shift_date, sh.start_time"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employee_weekly_hours(employee_id, week_start, week_end):
    conn = get_conn()
    row = conn.execute("""
        SELECT COALESCE(SUM(hours),0) as total
        FROM shifts
        WHERE employee_id=? AND shift_date BETWEEN ? AND ?
        AND status != 'cancelled'
    """, (employee_id, week_start, week_end)).fetchone()
    conn.close()
    return row["total"] if row else 0


def check_shift_conflict(employee_id, shift_date, shift_type):
    """Returns True if employee already has a shift on same date+type."""
    conn = get_conn()
    row = conn.execute("""
        SELECT COUNT(*) as cnt FROM shifts
        WHERE employee_id=? AND shift_date=? AND shift_type=? AND status!='cancelled'
    """, (employee_id, shift_date, shift_type)).fetchone()
    conn.close()
    return row["cnt"] > 0


def cancel_shift(shift_id):
    conn = get_conn()
    conn.execute("UPDATE shifts SET status='cancelled' WHERE id=?", (shift_id,))
    conn.commit()
    conn.close()


def get_store_staffing_today():
    """How many employees are scheduled per store today."""
    today = datetime.now().strftime("%Y-%m-%d")
    conn = get_conn()
    rows = conn.execute("""
        SELECT s.id, s.name, s.min_staff,
               COUNT(sh.id) as scheduled
        FROM stores s
        LEFT JOIN shifts sh ON sh.store_id=s.id
            AND sh.shift_date=? AND sh.status!='cancelled'
        GROUP BY s.id
    """, (today,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Leave ───────────────────────────────────────────────────────────────────

def create_leave_request(employee_id, start_date, end_date, reason):
    conn = get_conn()
    conn.execute("""
        INSERT INTO leave_requests (employee_id, start_date, end_date, reason)
        VALUES (?,?,?,?)
    """, (employee_id, start_date, end_date, reason))
    conn.commit()
    conn.close()


def get_leave_requests(status=None):
    conn = get_conn()
    q = """
        SELECT lr.*, u.name as emp_name, u.email as emp_email
        FROM leave_requests lr
        JOIN users u ON u.id = lr.employee_id
    """
    params = []
    if status:
        q += " WHERE lr.status=?"
        params.append(status)
    q += " ORDER BY lr.created_at DESC"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_employee_leave_requests(employee_id):
    conn = get_conn()
    rows = conn.execute("""
        SELECT * FROM leave_requests WHERE employee_id=?
        ORDER BY created_at DESC
    """, (employee_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_leave_status(leave_id, status, reviewer_id):
    conn = get_conn()
    conn.execute("""
        UPDATE leave_requests SET status=?, reviewed_by=? WHERE id=?
    """, (status, reviewer_id, leave_id))
    conn.commit()
    conn.close()


# ─── Shift Swaps ─────────────────────────────────────────────────────────────

def create_swap_request(requester_id, shift_id, reason):
    conn = get_conn()
    conn.execute("""
        INSERT INTO shift_swaps (requester_id, shift_id, reason)
        VALUES (?,?,?)
    """, (requester_id, shift_id, reason))
    conn.commit()
    conn.close()


def get_swap_requests():
    conn = get_conn()
    rows = conn.execute("""
        SELECT sw.*, u.name as requester_name,
               sh.shift_date, sh.shift_type, s.name as store_name
        FROM shift_swaps sw
        JOIN users u ON u.id = sw.requester_id
        JOIN shifts sh ON sh.id = sw.shift_id
        JOIN stores s ON s.id = sh.store_id
        ORDER BY sw.created_at DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Notifications ───────────────────────────────────────────────────────────

def add_notification(user_id, message, ntype="info"):
    conn = get_conn()
    conn.execute("""
        INSERT INTO notifications (user_id, message, type)
        VALUES (?,?,?)
    """, (user_id, message, ntype))
    conn.commit()
    conn.close()


def get_notifications(user_id, unread_only=False):
    conn = get_conn()
    q = "SELECT * FROM notifications WHERE user_id=?"
    params = [user_id]
    if unread_only:
        q += " AND is_read=0"
    q += " ORDER BY created_at DESC LIMIT 50"
    rows = conn.execute(q, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def mark_notifications_read(user_id):
    conn = get_conn()
    conn.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (user_id,))
    conn.commit()
    conn.close()


# ─── Analytics helpers ────────────────────────────────────────────────────────

def get_weekly_hours_per_employee():
    from datetime import timedelta
    today = datetime.now().date()
    week_start = (today - timedelta(days=today.weekday())).strftime("%Y-%m-%d")
    week_end   = (today - timedelta(days=today.weekday()) + timedelta(days=6)).strftime("%Y-%m-%d")
    conn = get_conn()
    rows = conn.execute("""
        SELECT u.name, COALESCE(SUM(sh.hours),0) as hours, u.max_hours
        FROM users u
        LEFT JOIN shifts sh ON sh.employee_id=u.id
            AND sh.shift_date BETWEEN ? AND ?
            AND sh.status!='cancelled'
        WHERE u.role IN ('employee','manager')
        GROUP BY u.id
        ORDER BY hours DESC
    """, (week_start, week_end)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_shifts_by_type_counts():
    conn = get_conn()
    rows = conn.execute("""
        SELECT shift_type, COUNT(*) as cnt
        FROM shifts WHERE status!='cancelled'
        GROUP BY shift_type
    """).fetchall()
    conn.close()
    return {r["shift_type"]: r["cnt"] for r in rows}


def get_daily_shift_counts(days=14):
    conn = get_conn()
    rows = conn.execute(f"""
        SELECT shift_date, COUNT(*) as cnt
        FROM shifts WHERE status!='cancelled'
        AND shift_date >= date('now', '-{days} days')
        GROUP BY shift_date
        ORDER BY shift_date
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]
