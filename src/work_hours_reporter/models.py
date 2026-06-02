from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, date


@dataclass(frozen=True)
class CalendarEvent:
    google_event_id: str
    employee_name: str
    calendar_id: str
    title: str
    start: datetime
    end: datetime
    status: str = "confirmed"
    updated_at_google: datetime | None = None


@dataclass(frozen=True)
class WorkEntry:
    employee_name: str
    calendar_id: str
    google_event_id: str
    event_title: str
    work_date: date
    start: datetime
    end: datetime
    weekday_hours: float
    night_weekend_hours: float
    weekday_rate: float
    night_weekend_rate: float

    @property
    def total_hours(self) -> float:
        return round(self.weekday_hours + self.night_weekend_hours, 4)

    @property
    def weekday_pay(self) -> float:
        return round(self.weekday_hours * self.weekday_rate, 2)

    @property
    def night_weekend_pay(self) -> float:
        return round(self.night_weekend_hours * self.night_weekend_rate, 2)

    @property
    def total_pay(self) -> float:
        return round(self.weekday_pay + self.night_weekend_pay, 2)
