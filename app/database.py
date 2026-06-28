"""Database initialization and CRUD operations.

SQLite database stored in the data/ folder for portability.
All data travels with the app folder on USB.
"""

import sqlite3
import os
from datetime import datetime
from app.config import DB_PATH


def get_connection():
    """Get a database connection with row factory enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS equipment (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            equipment_type TEXT NOT NULL DEFAULT 'fridge'
                CHECK(equipment_type IN ('fridge','freezer','other')),
            min_temp REAL NOT NULL DEFAULT 2.0,
            max_temp REAL NOT NULL DEFAULT 5.0,
            sort_order INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            position TEXT DEFAULT '',
            work_type TEXT NOT NULL DEFAULT 'full'
                CHECK(work_type IN ('full','half')),
            sort_order INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS cleaning_zones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            frequency TEXT NOT NULL DEFAULT 'daily'
                CHECK(frequency IN ('daily','weekly')),
            cleaning_time TEXT DEFAULT '10:00',
            detergent TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0,
            is_active INTEGER DEFAULT 1,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );

        CREATE TABLE IF NOT EXISTS temperature_records (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            equipment_id INTEGER NOT NULL,
            record_date TEXT NOT NULL,
            record_time TEXT NOT NULL,
            temperature REAL NOT NULL,
            is_auto_generated INTEGER DEFAULT 0,
            created_at TEXT DEFAULT (datetime('now','localtime')),
            FOREIGN KEY (equipment_id) REFERENCES equipment(id) ON DELETE CASCADE
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_temp_unique 
            ON temperature_records(equipment_id, record_date, record_time);

        CREATE TABLE IF NOT EXISTS app_settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS work_schedule (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            employee_id INTEGER NOT NULL,
            year INTEGER NOT NULL,
            month INTEGER NOT NULL,
            day INTEGER NOT NULL,
            shift_type TEXT NOT NULL DEFAULT '',
            FOREIGN KEY (employee_id) REFERENCES employees(id) ON DELETE CASCADE
        );

        CREATE UNIQUE INDEX IF NOT EXISTS idx_schedule_unique 
            ON work_schedule(employee_id, year, month, day);
    """)

    # Insert default equipment if table is empty
    count = cursor.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
    if count == 0:
        cursor.executemany(
            "INSERT INTO equipment (name, equipment_type, min_temp, max_temp, sort_order) VALUES (?, ?, ?, ?, ?)",
            [
                ("Хладилник 1", "fridge", 2.0, 5.0, 1),
                ("Хладилник 2", "fridge", 2.0, 5.0, 2),
                ("Фризер 1", "freezer", -18.0, -15.0, 3),
                ("Топла витрина", "other", 60.0, 70.0, 4),
            ]
        )

    # Migration: add default_shift column if missing
    cols = cursor.execute("PRAGMA table_info(employees)").fetchall()
    col_names = [c[1] for c in cols]
    if 'default_shift' not in col_names:
        cursor.execute("ALTER TABLE employees ADD COLUMN default_shift TEXT NOT NULL DEFAULT '1'")

    conn.commit()
    conn.close()


# ─── EQUIPMENT ────────────────────────────────────────────────

def get_equipment(only_active=True):
    """Get all equipment, optionally only active ones."""
    conn = get_connection()
    if only_active:
        rows = conn.execute(
            "SELECT * FROM equipment WHERE is_active=1 ORDER BY sort_order, id"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM equipment ORDER BY sort_order, id"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_equipment(name, eq_type, min_temp, max_temp):
    conn = get_connection()
    conn.execute(
        "INSERT INTO equipment (name, equipment_type, min_temp, max_temp) VALUES (?, ?, ?, ?)",
        (name, eq_type, min_temp, max_temp),
    )
    conn.commit()
    conn.close()


def update_equipment(eq_id, name, eq_type, min_temp, max_temp):
    conn = get_connection()
    conn.execute(
        "UPDATE equipment SET name=?, equipment_type=?, min_temp=?, max_temp=? WHERE id=?",
        (name, eq_type, min_temp, max_temp, eq_id),
    )
    conn.commit()
    conn.close()


def delete_equipment(eq_id):
    conn = get_connection()
    conn.execute("DELETE FROM equipment WHERE id=?", (eq_id,))
    conn.commit()
    conn.close()


def toggle_equipment_active(eq_id, is_active):
    conn = get_connection()
    conn.execute("UPDATE equipment SET is_active=? WHERE id=?", (int(is_active), eq_id))
    conn.commit()
    conn.close()


# ─── EMPLOYEES ────────────────────────────────────────────────

def get_employees(only_active=True):
    conn = get_connection()
    if only_active:
        rows = conn.execute(
            "SELECT * FROM employees WHERE is_active=1 ORDER BY sort_order, id"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM employees ORDER BY sort_order, id"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_employee(first_name, last_name, position, work_type, default_shift="1"):
    conn = get_connection()
    conn.execute(
        "INSERT INTO employees (first_name, last_name, position, work_type, default_shift) VALUES (?, ?, ?, ?, ?)",
        (first_name, last_name, position, work_type, default_shift),
    )
    conn.commit()
    conn.close()


def update_employee(emp_id, first_name, last_name, position, work_type, default_shift="1"):
    conn = get_connection()
    conn.execute(
        "UPDATE employees SET first_name=?, last_name=?, position=?, work_type=?, default_shift=? WHERE id=?",
        (first_name, last_name, position, work_type, default_shift, emp_id),
    )
    conn.commit()
    conn.close()


def delete_employee(emp_id):
    conn = get_connection()
    conn.execute("DELETE FROM employees WHERE id=?", (emp_id,))
    conn.commit()
    conn.close()


def toggle_employee_active(emp_id, is_active):
    conn = get_connection()
    conn.execute(
        "UPDATE employees SET is_active=? WHERE id=?", (int(is_active), emp_id)
    )
    conn.commit()
    conn.close()


# ─── CLEANING ZONES ───────────────────────────────────────────

def get_cleaning_zones(only_active=True):
    conn = get_connection()
    if only_active:
        rows = conn.execute(
            "SELECT * FROM cleaning_zones WHERE is_active=1 ORDER BY sort_order, id"
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM cleaning_zones ORDER BY sort_order, id"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_cleaning_zone(name, frequency, cleaning_time, detergent):
    conn = get_connection()
    conn.execute(
        "INSERT INTO cleaning_zones (name, frequency, cleaning_time, detergent) VALUES (?, ?, ?, ?)",
        (name, frequency, cleaning_time, detergent),
    )
    conn.commit()
    conn.close()


def update_cleaning_zone(zone_id, name, frequency, cleaning_time, detergent):
    conn = get_connection()
    conn.execute(
        "UPDATE cleaning_zones SET name=?, frequency=?, cleaning_time=?, detergent=? WHERE id=?",
        (name, frequency, cleaning_time, detergent, zone_id),
    )
    conn.commit()
    conn.close()


def delete_cleaning_zone(zone_id):
    conn = get_connection()
    conn.execute("DELETE FROM cleaning_zones WHERE id=?", (zone_id,))
    conn.commit()
    conn.close()


# ─── TEMPERATURE RECORDS ──────────────────────────────────────

def get_temperature_records(record_date):
    """Get all temperature records for a specific date.
    Returns dict keyed by (equipment_id, record_time).
    """
    conn = get_connection()
    rows = conn.execute(
        """SELECT * FROM temperature_records 
           WHERE record_date=? 
           ORDER BY equipment_id, record_time""",
        (record_date,),
    ).fetchall()
    conn.close()
    result = {}
    for r in rows:
        result[(r["equipment_id"], r["record_time"])] = {
            "id": r["id"],
            "temperature": r["temperature"],
            "is_auto_generated": r["is_auto_generated"],
        }
    return result


def save_temperature_record(equipment_id, record_date, record_time, temperature, auto_gen=False):
    """Insert or replace a temperature record."""
    conn = get_connection()
    conn.execute(
        """INSERT OR REPLACE INTO temperature_records 
           (equipment_id, record_date, record_time, temperature, is_auto_generated)
           VALUES (?, ?, ?, ?, ?)""",
        (equipment_id, record_date, record_time, temperature, int(auto_gen)),
    )
    conn.commit()
    conn.close()


def get_latest_record_date():
    """Get the latest date that has any temperature records."""
    conn = get_connection()
    row = conn.execute(
        "SELECT MAX(record_date) as max_date FROM temperature_records"
    ).fetchone()
    conn.close()
    return row["max_date"] if row and row["max_date"] else None


def get_earliest_record_date():
    """Get the earliest date that has any temperature records."""
    conn = get_connection()
    row = conn.execute(
        "SELECT MIN(record_date) as min_date FROM temperature_records"
    ).fetchone()
    conn.close()
    return row["min_date"] if row and row["min_date"] else None


def get_equipment_record_count(equipment_id):
    """Get the number of temperature records for a specific equipment."""
    conn = get_connection()
    row = conn.execute(
        "SELECT COUNT(*) as cnt FROM temperature_records WHERE equipment_id=?",
        (equipment_id,),
    ).fetchone()
    conn.close()
    return row["cnt"] if row else 0


def auto_fill_temperatures(from_date, to_date, equipment_list, morning_time, evening_time):
    """Auto-generate temperature records for date range.
    
    Args:
        from_date: Starting date (inclusive) as 'YYYY-MM-DD'
        to_date: End date (inclusive) as 'YYYY-MM-DD'
        equipment_list: List of equipment dicts with id, min_temp, max_temp
        morning_time: Morning recording time string 'HH:MM'
        evening_time: Evening recording time string 'HH:MM'
    
    Returns:
        Number of records created
    """
    import random
    from datetime import datetime, timedelta

    start = datetime.strptime(from_date, "%Y-%m-%d")
    end = datetime.strptime(to_date, "%Y-%m-%d")

    count = 0
    conn = get_connection()
    current = start
    while current <= end:
        date_str = current.strftime("%Y-%m-%d")
        for eq in equipment_list:
            for rec_time in [morning_time, evening_time]:
                # Generate random temp within normal range
                temp = round(
                    random.uniform(eq["min_temp"], eq["max_temp"]), 1
                )
                cursor = conn.execute(
                    """INSERT OR IGNORE INTO temperature_records 
                       (equipment_id, record_date, record_time, temperature, is_auto_generated)
                       VALUES (?, ?, ?, ?, 1)""",
                    (eq["id"], date_str, rec_time, temp),
                )
                if cursor.rowcount > 0:
                    count += 1
        current += timedelta(days=1)
    conn.commit()
    conn.close()
    return count


# ─── APP SETTINGS ─────────────────────────────────────────────

def get_setting(key, default=None):
    conn = get_connection()
    row = conn.execute(
        "SELECT value FROM app_settings WHERE key=?", (key,)
    ).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO app_settings (key, value) VALUES (?, ?)",
        (key, value),
    )
    conn.commit()
    conn.close()


# ─── WORK SCHEDULE ─────────────────────────────────────────────

def get_schedule_employees():
    """Get active employees with their shift info."""
    conn = get_connection()
    rows = conn.execute(
        """SELECT id, first_name, last_name, work_type, default_shift
           FROM employees WHERE is_active=1
           ORDER BY sort_order, id"""
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def generate_month_schedule(year, month):
    """Auto-generate work schedule for a given month.
    
    Shift 1: Mon-Fri work, Sat-Sun off.
    Shift 2: Tue-Sat work, Sun-Mon off.
    Half-day: same days as shift 1 but 4h.
    """
    import calendar
    from datetime import datetime

    conn = get_connection()
    # Delete existing schedule for this month
    conn.execute("DELETE FROM work_schedule WHERE year=? AND month=?", (year, month))

    employees = get_schedule_employees()
    _, days_in_month = calendar.monthrange(year, month)
    first_weekday = calendar.monthrange(year, month)[0]  # 0=Monday

    records = []
    for emp in employees:
        shift = emp.get('default_shift', '1')
        for day in range(1, days_in_month + 1):
            date_obj = datetime(year, month, day)
            weekday = date_obj.weekday()  # 0=Monday, 6=Sunday

            # ponytail: all shifts Mon-Fri, Sat-Sun off
            if weekday in (0, 1, 2, 3, 4):  # Mon-Fri
                shift_type = shift  # '1', '2', or 'Р'
            else:
                shift_type = 'П'

            records.append((emp['id'], year, month, day, shift_type))

    conn.executemany(
        """INSERT INTO work_schedule (employee_id, year, month, day, shift_type)
           VALUES (?, ?, ?, ?, ?)""",
        records,
    )
    conn.commit()
    conn.close()
    return len(records)


def get_month_schedule(year, month):
    """Get work schedule for all employees in a given month.
    Returns list of dicts with employee + day info.
    """
    conn = get_connection()
    rows = conn.execute(
        """SELECT ws.*, e.first_name, e.last_name, e.work_type, e.default_shift
           FROM work_schedule ws
           JOIN employees e ON ws.employee_id = e.id
           WHERE ws.year=? AND ws.month=? AND e.is_active=1
           ORDER BY e.sort_order, e.id, ws.day""",
        (year, month),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_or_generate_schedule(year, month):
    """Get existing schedule or generate if missing."""
    rows = get_month_schedule(year, month)
    if rows:
        return rows
    generate_month_schedule(year, month)
    return get_month_schedule(year, month)


def update_schedule_cell(employee_id, year, month, day, shift_type):
    """Toggle a single schedule cell."""
    conn = get_connection()
    existing = conn.execute(
        """SELECT id FROM work_schedule
           WHERE employee_id=? AND year=? AND month=? AND day=?""",
        (employee_id, year, month, day),
    ).fetchone()

    if existing:
        conn.execute(
            "UPDATE work_schedule SET shift_type=? WHERE id=?",
            (shift_type, existing["id"]),
        )
    else:
        conn.execute(
            """INSERT INTO work_schedule (employee_id, year, month, day, shift_type)
               VALUES (?, ?, ?, ?, ?)""",
            (employee_id, year, month, day, shift_type),
        )
    conn.commit()
    conn.close()


def set_employee_shift(emp_id, shift):
    """Set the default shift for an employee (1 or 2)."""
    conn = get_connection()
    conn.execute(
        "UPDATE employees SET default_shift=? WHERE id=?",
        (str(shift), emp_id),
    )
    conn.commit()
    conn.close()


def get_employee_shift(emp_id):
    """Get the default shift for an employee."""
    conn = get_connection()
    row = conn.execute(
        "SELECT default_shift FROM employees WHERE id=?", (emp_id,)
    ).fetchone()
    conn.close()
    return row["default_shift"] if row else "1"
