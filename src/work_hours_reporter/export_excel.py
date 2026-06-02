from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter


def _safe_filename_part(value: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._-]+", "_", value.strip())
    cleaned = cleaned.strip("._-")
    return cleaned or "employee"


def _parse_datetime(value: str) -> datetime:
    return datetime.fromisoformat(value)


def _summary_rows_by_employee(summary_rows) -> dict[str, dict]:
    return {dict(row)["employee_name"]: dict(row) for row in summary_rows}


def _style_employee_report(ws, *, event_count: int) -> None:
    navy = "1F3A5F"
    blue = "D9E8F6"
    light_blue = "F2F7FC"
    green = "DDEFE3"
    light_green = "F3FAF5"
    gray = "EEF2F5"
    white = "FFFFFF"
    text = "1F2933"
    muted = "52606D"
    border_color = "CBD5E1"

    thin = Side(style="thin", color=border_color)
    bottom = Side(style="medium", color=navy)
    table_border = Border(left=thin, right=thin, top=thin, bottom=thin)

    ws.sheet_view.showGridLines = False
    ws.freeze_panes = "A8"

    ws.row_dimensions[1].height = 30
    ws.row_dimensions[3].height = 24
    ws.row_dimensions[4].height = 28
    ws.row_dimensions[7].height = 24

    ws["A1"].fill = PatternFill("solid", fgColor=navy)
    ws["A1"].font = Font(bold=True, size=16, color=white)
    ws["A1"].alignment = Alignment(horizontal="left", vertical="center")

    for cell in ws[3]:
        cell.fill = PatternFill("solid", fgColor=blue)
        cell.font = Font(bold=True, size=10, color=muted)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = table_border

    for cell in ws[4]:
        cell.fill = PatternFill("solid", fgColor=light_blue)
        cell.font = Font(bold=True, size=13, color=text)
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = table_border

    ws["D3"].fill = PatternFill("solid", fgColor=green)
    ws["D4"].fill = PatternFill("solid", fgColor=light_green)

    ws["A6"].font = Font(bold=True, size=12, color=text)
    ws["A6"].alignment = Alignment(horizontal="left")

    for cell in ws[7]:
        cell.fill = PatternFill("solid", fgColor=gray)
        cell.font = Font(bold=True, color=text)
        cell.alignment = Alignment(horizontal="left", vertical="center")
        cell.border = Border(bottom=bottom)

    last_event_row = 7 + event_count
    if event_count:
        for row_index in range(8, last_event_row + 1):
            fill = PatternFill("solid", fgColor=white if row_index % 2 else "F8FAFC")
            for cell in ws[row_index]:
                cell.fill = fill
                cell.border = table_border
                cell.alignment = Alignment(horizontal="left", vertical="center")
            ws.row_dimensions[row_index].height = 22
        ws.auto_filter.ref = f"A7:C{last_event_row}"
    else:
        ws.auto_filter.ref = "A7:C7"

    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 14
    ws.column_dimensions["C"].width = 14
    ws.column_dimensions["D"].width = 16


def export_employee_event_reports(
    *,
    month: str,
    event_rows,
    summary_rows=(),
    employee_names=(),
    output_dir: str = "reports",
) -> list[Path]:
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    rows_by_employee: dict[str, list[dict[str, str]]] = defaultdict(list)
    summaries = _summary_rows_by_employee(summary_rows)
    for employee_name in employee_names:
        rows_by_employee[str(employee_name)]

    for row in event_rows:
        event = dict(row)
        start = _parse_datetime(event["start_time"])
        end = _parse_datetime(event["end_time"])
        rows_by_employee[event["employee_name"]].append(
            {
                "date": start.date().isoformat(),
                "start_time": start.strftime("%H:%M"),
                "end_time": end.strftime("%H:%M"),
            }
        )

    output_paths: list[Path] = []
    for employee_name, rows in sorted(rows_by_employee.items()):
        output_path = Path(output_dir) / f"{_safe_filename_part(employee_name)}_{month}.xlsx"
        summary = summaries.get(
            employee_name,
            {
                "weekday_hours": 0,
                "night_weekend_hours": 0,
                "total_hours": 0,
                "total_pay": 0,
            },
        )

        workbook = Workbook()
        ws = workbook.active
        ws.title = "Events"

        ws["A1"] = f"Salary summary {month}, {employee_name}"
        ws.merge_cells("A1:D1")

        summary_headers = ["Weekday hours", "Night/weekend hours", "Total hours", "Total pay"]
        summary_values = [
            summary["weekday_hours"],
            summary["night_weekend_hours"],
            summary["total_hours"],
            summary["total_pay"],
        ]
        ws.append([])
        ws.append(summary_headers)
        ws.append(summary_values)
        for cell in ws[4]:
            cell.number_format = '#,##0.00'
        ws["D4"].number_format = '#,##0.00 "DKK"'

        ws.append([])
        ws.append([f"Calendar events ({len(rows)})"])
        ws.append(["Date", "Start time", "End time"])
        for row in rows:
            ws.append([row["date"], row["start_time"], row["end_time"]])

        _style_employee_report(ws, event_count=len(rows))
        for column_cells in ws.columns:
            max_len = max(len(str(cell.value)) if cell.value is not None else 0 for cell in column_cells)
            col_letter = get_column_letter(column_cells[0].column)
            ws.column_dimensions[col_letter].width = min(max(ws.column_dimensions[col_letter].width, max_len + 2), 35)

        workbook.save(output_path)

        output_paths.append(output_path)

    return output_paths
