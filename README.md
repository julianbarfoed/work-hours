# Work Hours Reporter

Local Python tool that reads employee-specific Google Calendars, calculates hours, and exports monthly event reports to Excel.

It is designed for this rule set:

- Weekday rate: 150 DKK/hour
- Night/weekend rate: 170 DKK/hour
- Weekday daytime: Monday-Friday 06:00-18:00
- Night: Monday-Friday 18:00-06:00
- Weekend: Saturday-Sunday all day

## What it does

For a selected month, the tool:

1. Reads events from each employee's Google Calendar.
2. Ignores all-day and cancelled events.
3. Splits shifts automatically if they cross 18:00, 06:00, midnight, or weekend boundaries.
4. Saves the raw events and calculated work entries in SQLite.
5. Exports one Excel report per employee, with a salary summary title, employee totals, and one row for each calendar event:
   - `Weekday hours`
   - `Night/weekend hours`
   - `Total hours`
   - `Total pay`
   - `date`
   - `start_time`
   - `end_time`

## Project structure

```text
work-hours-local/
├── employees.example.json
├── employees.json              # you create this
├── credentials.json            # you download this from Google Cloud Console
├── token.json                  # created automatically after first login
├── data/work_hours.db          # local SQLite database
├── reports/                    # generated Excel reports
├── src/work_hours_reporter/
└── README.md
```

## Setup

### 1. Create a virtual environment

```bash
cd work-hours-local
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 2. Create Google OAuth credentials

In Google Cloud Console:

1. Create/select a project.
2. Enable **Google Calendar API**.
3. Go to **APIs & Services → Credentials**.
4. Create **OAuth client ID**.
5. Choose **Desktop app**.
6. Download the JSON file.
7. Rename it to `credentials.json` and place it in the project root.

The first time you run the tool, it opens a browser where you log into the Google account that has access to both employee calendars.

### 3. Find your calendar IDs

```bash
work-hours calendars
```

Copy the calendar IDs for the two employee calendars.

### 4. Create employee config

```bash
cp employees.example.json employees.json
```

Edit `employees.json`:

```json
{
  "timezone": "Europe/Copenhagen",
  "weekday_rate": 150,
  "night_weekend_rate": 170,
  "night_start": "18:00",
  "night_end": "06:00",
  "employees": [
    {
      "name": "Anna",
      "calendar_id": "anna_calendar_id@group.calendar.google.com",
      "active": true
    },
    {
      "name": "Peter",
      "calendar_id": "peter_calendar_id@group.calendar.google.com",
      "active": true
    }
  ]
}
```

## Generate a monthly report

```bash
work-hours report --month 2026-06
```

Output:

```text
reports/Anna_2026-06.xlsx
reports/Peter_2026-06.xlsx
```

## Export without syncing again

If you already synced and only want to regenerate the Excel file from local SQLite:

```bash
work-hours report --month 2026-06 --no-sync
```

## Notes

- The tool does not need a server.
- The tool does not need Supabase, Vercel, Cloud Run, or Docker.
- Employees only use Google Calendar.
- You run the report locally when needed.
- `credentials.json`, `token.json`, and `data/work_hours.db` should not be committed to Git.

## Current limitations

- All-day events are ignored.
- Breaks are not automatically subtracted.
- Public holidays are not treated specially.
- Month locking is not implemented yet.
- The calculation assumes the configured timezone, default `Europe/Copenhagen`.
