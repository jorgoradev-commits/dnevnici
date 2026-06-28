"""Temperature auto-generation service."""

import random
from datetime import datetime, timedelta
from app import database as db
from app.config import MORNING_TIME, EVENING_TIME


def get_auto_fill_range():
    """Determine what date range to auto-fill.

    Returns:
        (from_date, to_date) as 'YYYY-MM-DD' strings, or None if nothing to fill.
        Fills from the day after the latest record up to yesterday.
        Also checks for equipment with zero records and extends range back to cover them.
    """
    latest_date = db.get_latest_record_date()
    equipment = db.get_equipment(only_active=True)

    if latest_date is None:
        # No records at all — fill last 30 days
        from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
    else:
        # Start the day after the latest record
        from_dt = datetime.strptime(latest_date, "%Y-%m-%d") + timedelta(days=1)
        from_date = from_dt.strftime("%Y-%m-%d")

    # Check if any active equipment has zero records — extend range to cover it
    earliest = db.get_earliest_record_date()
    for eq in equipment:
        count = db.get_equipment_record_count(eq["id"])
        if count == 0:
            # This equipment has no records — start from 30 days ago or earliest record
            if earliest:
                candidate = (datetime.strptime(earliest, "%Y-%m-%d")).strftime("%Y-%m-%d")
            else:
                candidate = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            if candidate < from_date:
                from_date = candidate

    # End at yesterday
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

    if from_date > yesterday:
        return None  # Nothing to fill

    return (from_date, yesterday)


def run_auto_fill():
    """Auto-fill temperature records from last record date to yesterday."""
    range_dates = get_auto_fill_range()
    if range_dates is None:
        return 0, "Няма какво да се попълва — данните са актуални до днес."

    from_date, to_date = range_dates
    equipment = db.get_equipment(only_active=True)

    if not equipment:
        return 0, "Няма активни хладилни съоръжения. Добавете в Настройки."

    count = db.auto_fill_temperatures(
        from_date=from_date,
        to_date=to_date,
        equipment_list=equipment,
        morning_time=MORNING_TIME,
        evening_time=EVENING_TIME,
    )

    msg = f"Автоматично попълнени {count} записа от {from_date} до {to_date}."
    return count, msg


def get_auto_fill_preview():
    """Preview what the auto-fill would do without writing."""
    range_dates = get_auto_fill_range()
    if range_dates is None:
        return "Всичко е актуално. Няма нужда от попълване."

    from_date, to_date = range_dates
    equipment = db.get_equipment(only_active=True)
    days = (datetime.strptime(to_date, "%Y-%m-%d") - datetime.strptime(from_date, "%Y-%m-%d")).days + 1
    records = days * len(equipment) * 2  # 2 readings per day

    return (
        f"Ще бъдат попълнени {records} записа "
        f"({days} дни × {len(equipment)} съоръжения × 2 измервания на ден)\n"
        f"Период: {from_date} до {to_date}"
    )
