from pathlib import Path

from openpyxl import load_workbook

from work_hours_reporter.export_excel import export_employee_event_reports


def test_export_employee_event_reports_creates_one_file_per_employee(tmp_path: Path):
    rows = [
        {
            "employee_name": "Celine",
            "start_time": "2026-05-03T09:15:00+02:00",
            "end_time": "2026-05-03T12:45:00+02:00",
        },
        {
            "employee_name": "Anna Maria",
            "start_time": "2026-05-04T14:00:00+02:00",
            "end_time": "2026-05-04T17:30:00+02:00",
        },
    ]

    summaries = [
        {
            "employee_name": "Celine",
            "weekday_hours": 3.5,
            "night_weekend_hours": 0,
            "total_hours": 3.5,
            "total_pay": 525,
        }
    ]

    paths = export_employee_event_reports(
        month="2026-05",
        event_rows=rows,
        summary_rows=summaries,
        output_dir=str(tmp_path),
    )

    assert sorted(path.name for path in paths) == ["Anna_Maria_2026-05.xlsx", "Celine_2026-05.xlsx"]

    workbook = load_workbook(tmp_path / "Celine_2026-05.xlsx")
    worksheet = workbook["Events"]
    values = list(worksheet.values)
    assert values[0] == ("Salary summary 2026-05, Celine", None, None, None)
    assert values[2] == ("Weekday hours", "Night/weekend hours", "Total hours", "Total pay")
    assert values[3] == (3.5, 0, 3.5, 525)
    assert values[5] == ("Calendar events (1)", None, None, None)
    assert values[6] == ("Date", "Start time", "End time", None)
    assert values[7] == ("2026-05-03", "09:15", "12:45", None)


def test_export_employee_event_reports_creates_empty_employee_files(tmp_path: Path):
    paths = export_employee_event_reports(
        month="2026-05",
        event_rows=[],
        employee_names=["Celine"],
        output_dir=str(tmp_path),
    )

    assert [path.name for path in paths] == ["Celine_2026-05.xlsx"]

    workbook = load_workbook(tmp_path / "Celine_2026-05.xlsx")
    worksheet = workbook["Events"]
    values = list(worksheet.values)
    assert values[0] == ("Salary summary 2026-05, Celine", None, None, None)
    assert values[2] == ("Weekday hours", "Night/weekend hours", "Total hours", "Total pay")
    assert values[3] == (0, 0, 0, 0)
    assert values[5] == ("Calendar events (0)", None, None, None)
    assert values[6] == ("Date", "Start time", "End time", None)
