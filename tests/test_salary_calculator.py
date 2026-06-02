from datetime import datetime
from zoneinfo import ZoneInfo

from work_hours_reporter.config import AppConfig, Employee
from work_hours_reporter.models import CalendarEvent
from work_hours_reporter.salary_calculator import month_range, split_event_into_entries


def test_friday_shift_crosses_night_boundary():
    tz = ZoneInfo("Europe/Copenhagen")
    cfg = AppConfig(employees=[])
    emp = Employee(name="Anna", calendar_id="cal")
    start, end = month_range("2026-06", cfg.timezone)
    event = CalendarEvent(
        google_event_id="1",
        employee_name="Anna",
        calendar_id="cal",
        title="Work",
        start=datetime(2026, 6, 5, 16, 0, tzinfo=tz),
        end=datetime(2026, 6, 5, 22, 0, tzinfo=tz),
    )
    rows = split_event_into_entries(event, employee=emp, config=cfg, month_start=start, month_end=end)
    assert len(rows) == 1
    assert rows[0].weekday_hours == 2
    assert rows[0].night_weekend_hours == 4
    assert rows[0].total_pay == 980


def test_weekend_all_night_weekend_rate():
    tz = ZoneInfo("Europe/Copenhagen")
    cfg = AppConfig(employees=[])
    emp = Employee(name="Anna", calendar_id="cal")
    start, end = month_range("2026-06", cfg.timezone)
    event = CalendarEvent(
        google_event_id="2",
        employee_name="Anna",
        calendar_id="cal",
        title="Weekend",
        start=datetime(2026, 6, 6, 9, 0, tzinfo=tz),
        end=datetime(2026, 6, 6, 17, 0, tzinfo=tz),
    )
    rows = split_event_into_entries(event, employee=emp, config=cfg, month_start=start, month_end=end)
    assert rows[0].weekday_hours == 0
    assert rows[0].night_weekend_hours == 8
    assert rows[0].total_pay == 1360
