from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Iterable
from zoneinfo import ZoneInfo

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from .models import CalendarEvent

SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]


def get_calendar_service(credentials_path: str = "credentials.json", token_path: str = "token.json"):
    credentials_file = Path(credentials_path)
    token_file = Path(token_path)

    creds = None
    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            if not credentials_file.exists():
                raise FileNotFoundError(
                    "Missing credentials.json. Create an OAuth Desktop Client in Google Cloud Console "
                    "and download it as credentials.json in this project folder."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(credentials_file), SCOPES)
            creds = flow.run_local_server(port=0)
        token_file.write_text(creds.to_json(), encoding="utf-8")

    return build("calendar", "v3", credentials=creds)


def list_calendars(credentials_path: str = "credentials.json", token_path: str = "token.json") -> list[dict]:
    service = get_calendar_service(credentials_path, token_path)
    calendars: list[dict] = []
    page_token = None
    while True:
        result = service.calendarList().list(pageToken=page_token).execute()
        calendars.extend(result.get("items", []))
        page_token = result.get("nextPageToken")
        if not page_token:
            break
    return calendars


def _parse_event_dt(value: dict, tz: ZoneInfo) -> datetime | None:
    # Timed events use dateTime; all-day events use date and are ignored by this MVP.
    if "dateTime" not in value:
        return None
    dt = datetime.fromisoformat(value["dateTime"].replace("Z", "+00:00"))
    return dt.astimezone(tz)


def fetch_events_for_calendar(
    *,
    calendar_id: str,
    employee_name: str,
    time_min: datetime,
    time_max: datetime,
    timezone: str,
    credentials_path: str = "credentials.json",
    token_path: str = "token.json",
) -> list[CalendarEvent]:
    service = get_calendar_service(credentials_path, token_path)
    tz = ZoneInfo(timezone)

    events: list[CalendarEvent] = []
    page_token = None
    while True:
        result = (
            service.events()
            .list(
                calendarId=calendar_id,
                timeMin=time_min.astimezone(tz).isoformat(),
                timeMax=time_max.astimezone(tz).isoformat(),
                singleEvents=True,
                orderBy="startTime",
                pageToken=page_token,
            )
            .execute()
        )
        for raw in result.get("items", []):
            if raw.get("status") == "cancelled":
                continue
            start = _parse_event_dt(raw.get("start", {}), tz)
            end = _parse_event_dt(raw.get("end", {}), tz)
            if start is None or end is None:
                # Ignore all-day events for hour reporting.
                continue
            if end <= start:
                continue
            updated = None
            if raw.get("updated"):
                updated = datetime.fromisoformat(raw["updated"].replace("Z", "+00:00")).astimezone(tz)
            events.append(
                CalendarEvent(
                    google_event_id=raw["id"],
                    employee_name=employee_name,
                    calendar_id=calendar_id,
                    title=raw.get("summary", "Untitled event"),
                    start=start,
                    end=end,
                    status=raw.get("status", "confirmed"),
                    updated_at_google=updated,
                )
            )
        page_token = result.get("nextPageToken")
        if not page_token:
            break

    return events
