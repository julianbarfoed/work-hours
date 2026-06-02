from __future__ import annotations

from datetime import datetime, date, time, timedelta
from zoneinfo import ZoneInfo

from dateutil.relativedelta import relativedelta

from .config import AppConfig, Employee
from .models import CalendarEvent, WorkEntry


def month_range(month: str, timezone: str) -> tuple[datetime, datetime]:
    """Return [start, next_month_start) for YYYY-MM in the configured timezone."""
    year, mon = map(int, month.split("-"))
    tz = ZoneInfo(timezone)
    start = datetime(year, mon, 1, 0, 0, tzinfo=tz)
    end = start + relativedelta(months=1)
    return start, end


def _parse_hhmm(value: str) -> time:
    h, m = map(int, value.split(":"))
    return time(hour=h, minute=m)


def is_weekend(dt: datetime) -> bool:
    return dt.weekday() >= 5  # Saturday=5, Sunday=6


def is_night(dt: datetime, night_start: time, night_end: time) -> bool:
    current = dt.timetz().replace(tzinfo=None)
    if night_start < night_end:
        return night_start <= current < night_end
    # Typical case: 18:00 to 06:00 crosses midnight.
    return current >= night_start or current < night_end


def is_night_or_weekend(dt: datetime, night_start: time, night_end: time) -> bool:
    return is_weekend(dt) or is_night(dt, night_start, night_end)


def _next_boundary(dt: datetime, night_start: time, night_end: time) -> datetime:
    """Find the next time where the rate can change: midnight, night_start, or night_end."""
    candidates: list[datetime] = []
    for day_offset in (0, 1):
        d = dt.date() + timedelta(days=day_offset)
        candidates.append(datetime.combine(d, time(0, 0), tzinfo=dt.tzinfo))
        candidates.append(datetime.combine(d, night_start, tzinfo=dt.tzinfo))
        candidates.append(datetime.combine(d, night_end, tzinfo=dt.tzinfo))
    future = [c for c in candidates if c > dt]
    return min(future)


def split_event_into_entries(
    event: CalendarEvent,
    *,
    employee: Employee,
    config: AppConfig,
    month_start: datetime,
    month_end: datetime,
) -> list[WorkEntry]:
    """Split an event by date and rate category, clipped to the selected month."""
    start = max(event.start, month_start)
    end = min(event.end, month_end)
    if end <= start:
        return []

    night_start = _parse_hhmm(config.night_start)
    night_end = _parse_hhmm(config.night_end)
    weekday_rate = config.employee_weekday_rate(employee)
    night_weekend_rate = config.employee_night_weekend_rate(employee)

    rows_by_date: dict[date, dict[str, float | datetime]] = {}
    cursor = start
    while cursor < end:
        boundary = min(_next_boundary(cursor, night_start, night_end), end)
        hours = (boundary - cursor).total_seconds() / 3600
        work_date = cursor.date()
        bucket = rows_by_date.setdefault(
            work_date,
            {
                "weekday_hours": 0.0,
                "night_weekend_hours": 0.0,
                "start": cursor,
                "end": boundary,
            },
        )
        bucket["start"] = min(bucket["start"], cursor)  # type: ignore[arg-type]
        bucket["end"] = max(bucket["end"], boundary)  # type: ignore[arg-type]
        if is_night_or_weekend(cursor, night_start, night_end):
            bucket["night_weekend_hours"] = float(bucket["night_weekend_hours"]) + hours
        else:
            bucket["weekday_hours"] = float(bucket["weekday_hours"]) + hours
        cursor = boundary

    entries: list[WorkEntry] = []
    for work_date, values in sorted(rows_by_date.items()):
        entries.append(
            WorkEntry(
                employee_name=event.employee_name,
                calendar_id=event.calendar_id,
                google_event_id=event.google_event_id,
                event_title=event.title,
                work_date=work_date,
                start=values["start"],  # type: ignore[arg-type]
                end=values["end"],  # type: ignore[arg-type]
                weekday_hours=round(float(values["weekday_hours"]), 4),
                night_weekend_hours=round(float(values["night_weekend_hours"]), 4),
                weekday_rate=weekday_rate,
                night_weekend_rate=night_weekend_rate,
            )
        )
    return entries
