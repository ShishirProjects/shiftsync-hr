"""
data_seed.py — Populates the DB with realistic demo data.
Run once; subsequent runs are safe (INSERT OR IGNORE).
"""

import random
from datetime import datetime, timedelta
from database import (
    get_conn, init_db, get_all_employees, get_all_stores,
    add_employee, add_store, assign_employee_to_store,
    set_availability, create_shift, create_leave_request,
    add_notification
)
from auth import hash_password

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]

FIRST_NAMES = [
    "Emma","Liam","Sophia","Noah","Olivia","Elias","Mia","Leon","Hannah","Felix",
    "Laura","Maximilian","Julia","Paul","Anna","Lukas","Lea","Jonas","Sara","Tim",
    "Maria","Moritz","Lena","David","Clara","Niklas","Lisa","Jan","Nina","Simon",
    "Amelie","Tobias","Katharina","Florian","Christina","Marco","Sandra","Daniel",
    "Jessica","Stefan","Vanessa","Michael","Sabrina","Thomas","Melanie","Andreas",
    "Nadine","Kevin","Jennifer","Patrick"
]

LAST_NAMES = [
    "Müller","Schmidt","Schneider","Fischer","Weber","Meyer","Wagner","Becker",
    "Schulz","Hoffmann","Koch","Richter","Klein","Wolf","Schröder","Neumann",
    "Schwarz","Zimmermann","Braun","Krüger","Hofmann","Hartmann","Lange","Schmitt",
    "Werner","Schmitz","Krause","Meier","Lehmann","Schmid","Schulze","Maier",
    "Köhler","Herrmann","Walter","Mayer","Huber","Kaiser","Fuchs","Peters",
    "Lang","Scholz","Möller","Weiß","Jung","Hahn","Schubert","Vogel","Friedrich","Keller"
]

SKILL_LEVELS  = ["junior", "junior", "mid", "mid", "mid", "senior"]
SHIFT_TYPES   = ["Morning", "Afternoon", "Night"]


def seed_stores(conn):
    stores = [
        ("Trier Central Store",    "Hauptmarkt 1",       "Trier",      5),
        ("Trier Bakery West",      "Römerstraße 22",     "Trier",      3),
        ("Trier City Mall Branch", "Galeria Kaufhof, EG","Trier",      4),
        ("Luxembourg Outlet",      "Route d'Arlon 12",   "Luxembourg", 4),
    ]
    for name, addr, city, ms in stores:
        conn.execute(
            "INSERT OR IGNORE INTO stores (name,address,city,min_staff) VALUES (?,?,?,?)",
            (name, addr, city, ms)
        )
    conn.commit()


def seed_demo_users(conn):
    """Insert the three fixed demo accounts."""
    demos = [
        ("HR Admin",       "hr@company.com",       hash_password("admin123"),   "admin",    "+49 651 100000", "senior", 40),
        ("Store Manager",  "manager@company.com",   hash_password("manager123"),"manager",  "+49 651 200000", "senior", 40),
        ("Alex Employee",  "employee@company.com",  hash_password("employee123"),"employee", "+49 651 300000", "mid",    40),
    ]
    for name, email, pw, role, phone, skill, mh in demos:
        conn.execute("""
            INSERT OR IGNORE INTO users (name,email,password,role,phone,skill_level,max_hours)
            VALUES (?,?,?,?,?,?,?)
        """, (name, email, pw, role, phone, skill, mh))
    conn.commit()


def seed_employees():
    """Add 50 random employees if the DB has fewer than 10 employees."""
    existing = get_all_employees()
    if len(existing) >= 10:
        return

    used_emails = set()
    count = 0
    while count < 47:   # 3 demo accounts already exist
        fname = random.choice(FIRST_NAMES)
        lname = random.choice(LAST_NAMES)
        email = f"{fname.lower()}.{lname.lower()}{random.randint(1,99)}@company.com"
        if email in used_emails:
            continue
        used_emails.add(email)

        skill  = random.choice(SKILL_LEVELS)
        mhours = random.choice([32, 35, 40, 40, 40])
        phone  = f"+49 651 {random.randint(100000,999999)}"

        uid = add_employee(fname + " " + lname, email,
                           hash_password("pass123"),
                           "employee", phone, skill, mhours)
        if uid:
            count += 1


def seed_availability_and_stores():
    """Assign employees to stores and set weekly availability."""
    employees = get_all_employees()
    stores    = get_all_stores()

    for emp in employees:
        eid = emp["id"]

        # Assign 1-2 random stores per employee
        assigned = random.sample(stores, k=random.randint(1, 2))
        for st in assigned:
            assign_employee_to_store(eid, st["id"])

        # Random availability (most employees available 5/7 days)
        avail_days = random.sample(DAYS, k=random.randint(4, 7))
        for day in DAYS:
            set_availability(eid, day, 1 if day in avail_days else 0)


def seed_shifts():
    """Create ~2 weeks of past shifts and 1 week of future shifts."""
    conn  = get_conn()
    count = conn.execute("SELECT COUNT(*) as c FROM shifts").fetchone()["c"]
    conn.close()
    if count > 50:
        return

    employees = get_all_employees()
    stores    = get_all_stores()
    today     = datetime.now().date()

    for delta in range(-14, 8):
        shift_date = (today + timedelta(days=delta)).strftime("%Y-%m-%d")

        # Assign 3-8 shifts per day across stores
        daily_count = random.randint(10, 20)
        used = set()

        for _ in range(daily_count):
            emp   = random.choice(employees)
            store = random.choice(stores)
            stype = random.choice(SHIFT_TYPES)

            key = (emp["id"], shift_date, stype)
            if key in used:
                continue
            used.add(key)

            create_shift(emp["id"], store["id"], shift_date, stype)


def seed_leave_requests():
    """Create a mix of pending/approved/rejected leave requests."""
    conn  = get_conn()
    count = conn.execute("SELECT COUNT(*) as c FROM leave_requests").fetchone()["c"]
    conn.close()
    if count > 5:
        return

    employees = get_all_employees()
    today     = datetime.now().date()
    reasons   = [
        "Family vacation", "Medical appointment", "Personal reasons",
        "Wedding", "Home repairs", "Child's school event", "Sick leave"
    ]
    statuses  = ["pending", "pending", "approved", "approved", "rejected"]

    hr_id = 1  # first user (HR Admin)

    for _ in range(20):
        emp        = random.choice(employees)
        start_off  = random.randint(-5, 20)
        start_date = (today + timedelta(days=start_off)).strftime("%Y-%m-%d")
        end_date   = (today + timedelta(days=start_off + random.randint(1,5))).strftime("%Y-%m-%d")
        reason     = random.choice(reasons)

        create_leave_request(emp["id"], start_date, end_date, reason)

    # Update some leave statuses directly
    conn = get_conn()
    rows = conn.execute("SELECT id FROM leave_requests").fetchall()
    for row in rows:
        status = random.choice(statuses)
        if status != "pending":
            conn.execute(
                "UPDATE leave_requests SET status=?, reviewed_by=? WHERE id=?",
                (status, hr_id, row["id"])
            )
    conn.commit()
    conn.close()


def seed_notifications():
    """Add realistic notifications for all users."""
    conn  = get_conn()
    count = conn.execute("SELECT COUNT(*) as c FROM notifications").fetchone()["c"]
    conn.close()
    if count > 10:
        return

    users = get_conn().execute("SELECT id, role FROM users").fetchall()
    msgs_hr = [
        ("⚠️ Trier Central Store is understaffed today", "warning"),
        ("🔴 Emma Müller approaching overtime (38h this week)", "warning"),
        ("✅ Leave request from Liam Schmidt approved", "success"),
        ("📋 3 new shift swap requests pending review", "info"),
        ("🔴 Night shift gap on Saturday — Luxembourg Outlet", "error"),
    ]
    msgs_emp = [
        ("✅ Your leave request has been approved", "success"),
        ("📅 New shift assigned: Morning, Trier Central Store", "info"),
        ("⚠️ Shift swap request pending manager review", "warning"),
    ]

    for user in users:
        uid  = user["id"]
        role = user["role"]
        pool = msgs_hr if role in ("admin", "manager") else msgs_emp
        for msg, ntype in random.sample(pool, k=min(len(pool), 3)):
            add_notification(uid, msg, ntype)


def run_seed():
    """Full seed pipeline — safe to call multiple times."""
    init_db()
    conn = get_conn()
    seed_stores(conn)
    seed_demo_users(conn)
    conn.close()
    seed_employees()
    seed_availability_and_stores()
    seed_shifts()
    seed_leave_requests()
    seed_notifications()
    print("✅ Database seeded successfully.")


if __name__ == "__main__":
    run_seed()
