from __future__ import annotations

from pathlib import Path
from typing import List
from pydantic import BaseModel, Field
import json


class Employee(BaseModel):
    name: str
    calendar_id: str
    active: bool = True
    weekday_rate: float | None = None
    night_weekend_rate: float | None = None


class AppConfig(BaseModel):
    timezone: str = "Europe/Copenhagen"
    weekday_rate: float = 150
    night_weekend_rate: float = 170
    night_start: str = "18:00"
    night_end: str = "06:00"
    employees: List[Employee] = Field(default_factory=list)

    def active_employees(self) -> list[Employee]:
        return [e for e in self.employees if e.active]

    def employee_weekday_rate(self, employee: Employee) -> float:
        return employee.weekday_rate if employee.weekday_rate is not None else self.weekday_rate

    def employee_night_weekend_rate(self, employee: Employee) -> float:
        return employee.night_weekend_rate if employee.night_weekend_rate is not None else self.night_weekend_rate


def load_config(path: str | Path) -> AppConfig:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Config file not found: {path}. Copy employees.example.json to employees.json and edit calendar IDs."
        )
    with path.open("r", encoding="utf-8") as f:
        return AppConfig.model_validate(json.load(f))
