from __future__ import annotations

import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Iterable

from .models import CalendarEvent, WorkEntry


def connect(db_path: str = "data/work_hours.db") -> sqlite3.Connection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    init_db(conn)
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS sync_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL,
            synced_at TEXT NOT NULL,
            event_count INTEGER NOT NULL,
            work_entry_count INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS calendar_events (
            month TEXT NOT NULL,
            google_event_id TEXT NOT NULL,
            employee_name TEXT NOT NULL,
            calendar_id TEXT NOT NULL,
            title TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            status TEXT NOT NULL,
            updated_at_google TEXT,
            PRIMARY KEY (month, google_event_id, calendar_id)
        );

        CREATE TABLE IF NOT EXISTS work_entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            month TEXT NOT NULL,
            employee_name TEXT NOT NULL,
            calendar_id TEXT NOT NULL,
            google_event_id TEXT NOT NULL,
            event_title TEXT NOT NULL,
            work_date TEXT NOT NULL,
            start_time TEXT NOT NULL,
            end_time TEXT NOT NULL,
            weekday_hours REAL NOT NULL,
            night_weekend_hours REAL NOT NULL,
            weekday_rate REAL NOT NULL,
            night_weekend_rate REAL NOT NULL,
            weekday_pay REAL NOT NULL,
            night_weekend_pay REAL NOT NULL,
            total_hours REAL NOT NULL,
            total_pay REAL NOT NULL
        );
        """
    )
    conn.commit()


def replace_month(conn: sqlite3.Connection, month: str, events: Iterable[CalendarEvent], entries: Iterable[WorkEntry]) -> None:
    events = list(events)
    entries = list(entries)
    with conn:
        conn.execute("DELETE FROM calendar_events WHERE month = ?", (month,))
        conn.execute("DELETE FROM work_entries WHERE month = ?", (month,))

        conn.executemany(
            """
            INSERT INTO calendar_events (
                month, google_event_id, employee_name, calendar_id, title,
                start_time, end_time, status, updated_at_google
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    month,
                    e.google_event_id,
                    e.employee_name,
                    e.calendar_id,
                    e.title,
                    e.start.isoformat(),
                    e.end.isoformat(),
                    e.status,
                    e.updated_at_google.isoformat() if e.updated_at_google else None,
                )
                for e in events
            ],
        )

        conn.executemany(
            """
            INSERT INTO work_entries (
                month, employee_name, calendar_id, google_event_id, event_title,
                work_date, start_time, end_time,
                weekday_hours, night_weekend_hours,
                weekday_rate, night_weekend_rate,
                weekday_pay, night_weekend_pay, total_hours, total_pay
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            [
                (
                    month,
                    row.employee_name,
                    row.calendar_id,
                    row.google_event_id,
                    row.event_title,
                    row.work_date.isoformat(),
                    row.start.isoformat(),
                    row.end.isoformat(),
                    row.weekday_hours,
                    row.night_weekend_hours,
                    row.weekday_rate,
                    row.night_weekend_rate,
                    row.weekday_pay,
                    row.night_weekend_pay,
                    row.total_hours,
                    row.total_pay,
                )
                for row in entries
            ],
        )
        conn.execute(
            "INSERT INTO sync_runs (month, synced_at, event_count, work_entry_count) VALUES (?, ?, ?, ?)",
            (month, datetime.now().isoformat(timespec="seconds"), len(events), len(entries)),
        )


def fetch_work_entries(conn: sqlite3.Connection, month: str) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            """
            SELECT * FROM work_entries
            WHERE month = ?
            ORDER BY work_date, employee_name, start_time
            """,
            (month,),
        )
    )


def fetch_calendar_events(conn: sqlite3.Connection, month: str) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            """
            SELECT * FROM calendar_events
            WHERE month = ?
            ORDER BY employee_name, start_time
            """,
            (month,),
        )
    )


def fetch_summary(conn: sqlite3.Connection, month: str) -> list[sqlite3.Row]:
    return list(
        conn.execute(
            """
            SELECT
                employee_name,
                ROUND(SUM(weekday_hours), 2) AS weekday_hours,
                ROUND(SUM(night_weekend_hours), 2) AS night_weekend_hours,
                ROUND(SUM(total_hours), 2) AS total_hours,
                ROUND(SUM(weekday_pay), 2) AS weekday_pay,
                ROUND(SUM(night_weekend_pay), 2) AS night_weekend_pay,
                ROUND(SUM(total_pay), 2) AS total_pay
            FROM work_entries
            WHERE month = ?
            GROUP BY employee_name
            ORDER BY employee_name
            """,
            (month,),
        )
    )


def last_sync(conn: sqlite3.Connection, month: str) -> sqlite3.Row | None:
    row = conn.execute(
        "SELECT * FROM sync_runs WHERE month = ? ORDER BY id DESC LIMIT 1",
        (month,),
    ).fetchone()
    return row
