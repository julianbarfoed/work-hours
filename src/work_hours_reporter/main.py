from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from .config import load_config
from .db import connect, replace_month, fetch_summary, fetch_calendar_events, last_sync
from .export_excel import export_employee_event_reports
from .google_calendar import fetch_events_for_calendar, list_calendars
from .salary_calculator import month_range, split_event_into_entries

app = typer.Typer(help="Local Google Calendar work-hours sync and salary report generator.")
console = Console()


@app.command()
def calendars(
    credentials: str = typer.Option("credentials.json", help="Path to Google OAuth credentials JSON."),
    token: str = typer.Option("token.json", help="Path to local OAuth token JSON."),
):
    """List calendars visible to the admin Google account, so you can copy calendar IDs."""
    rows = list_calendars(credentials, token)
    table = Table(title="Visible Google Calendars")
    table.add_column("Name")
    table.add_column("Calendar ID")
    table.add_column("Access")
    for cal in rows:
        table.add_row(cal.get("summary", ""), cal.get("id", ""), cal.get("accessRole", ""))
    console.print(table)


@app.command()
def report(
    month: str = typer.Option(..., help="Month to sync and report, format YYYY-MM."),
    config: str = typer.Option("employees.json", help="Path to employee config JSON."),
    db: str = typer.Option("data/work_hours.db", help="Path to SQLite database."),
    credentials: str = typer.Option("credentials.json", help="Path to Google OAuth credentials JSON."),
    token: str = typer.Option("token.json", help="Path to local OAuth token JSON."),
    no_sync: bool = typer.Option(False, help="Skip Google Calendar sync and only export from local database."),
):
    """Sync Google Calendar events for a month and create one Excel report per employee."""
    cfg = load_config(config)
    month_start, month_end = month_range(month, cfg.timezone)
    conn = connect(db)

    if not no_sync:
        all_events = []
        all_entries = []
        for employee in cfg.active_employees():
            console.print(f"Fetching [bold]{employee.name}[/bold] from calendar {employee.calendar_id}")
            events = fetch_events_for_calendar(
                calendar_id=employee.calendar_id,
                employee_name=employee.name,
                time_min=month_start,
                time_max=month_end,
                timezone=cfg.timezone,
                credentials_path=credentials,
                token_path=token,
            )
            all_events.extend(events)
            for event in events:
                all_entries.extend(
                    split_event_into_entries(
                        event,
                        employee=employee,
                        config=cfg,
                        month_start=month_start,
                        month_end=month_end,
                    )
                )
        replace_month(conn, month, all_events, all_entries)
        console.print(f"Synced {len(all_events)} calendar events and calculated {len(all_entries)} work entries.")

    summary = fetch_summary(conn, month)
    events = fetch_calendar_events(conn, month)
    output_paths = export_employee_event_reports(
        month=month,
        event_rows=events,
        summary_rows=summary,
        employee_names=[employee.name for employee in cfg.active_employees()],
    )

    sync = last_sync(conn, month)
    if sync:
        console.print(f"Last sync: {sync['synced_at']} | events: {sync['event_count']} | rows: {sync['work_entry_count']}")

    table = Table(title=f"Salary summary {month}")
    table.add_column("Employee")
    table.add_column("Weekday hours", justify="right")
    table.add_column("Night/weekend hours", justify="right")
    table.add_column("Total hours", justify="right")
    table.add_column("Total pay", justify="right")
    for row in summary:
        table.add_row(
            row["employee_name"],
            f"{row['weekday_hours']:.2f}",
            f"{row['night_weekend_hours']:.2f}",
            f"{row['total_hours']:.2f}",
            f"{row['total_pay']:.2f} DKK",
        )
    console.print(table)
    if output_paths:
        console.print("Excel reports created:")
        for output_path in output_paths:
            console.print(f"  [bold]{output_path}[/bold]")
    else:
        console.print("[yellow]No calendar events found; no Excel reports were created.[/yellow]")


if __name__ == "__main__":
    app()
