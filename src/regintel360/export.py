"""Write the database to Excel, with a data label on every row."""

import io
import sqlite3
from datetime import datetime, timezone

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

from regintel360.checks import table_names
from regintel360.labels import DATA_CLASS_LABELS, DISCLAIMER, VERIFICATION_LABELS, row_label
from regintel360.manifest import baseline_version

FILLS = {"PUBLIC_EVIDENCE": "DCE9F7", "SIMULATED": "FBE8B9", "PROJECT_ASSUMPTION": "E7EAEE"}
RESULT_VIEWS = ["v_capa_gate", "v_risk_check", "v_signal"]  # calculated from simulated records


def _add_sheet(workbook: Workbook, name: str, columns: list[str], rows: list[tuple[str, list]]) -> None:
    """Add one sheet. Each row is (data class, values), and the label goes in the first column."""
    sheet = workbook.create_sheet(name[:31])
    sheet.append(["label", *columns])
    for data_class, values in rows:
        sheet.append([DATA_CLASS_LABELS[data_class], *values])
        sheet.cell(sheet.max_row, 1).fill = PatternFill("solid", fgColor=FILLS[data_class])
    for row in sheet.iter_rows():
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical="top")
            if cell.data_type == "f":
                cell.data_type = "s"  # text that starts with "=" must not run as a formula
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for index, column in enumerate(sheet.iter_cols(max_row=1), start=1):
        longest = max(len(str(value or "")) for (value,) in sheet.iter_rows(min_col=index, max_col=index, values_only=True))
        sheet.column_dimensions[column[0].column_letter].width = min(max(longest + 2, 10), 60)
    sheet.freeze_panes = "B2"
    sheet.auto_filter.ref = sheet.dimensions


def export_workbook(conn: sqlite3.Connection, tables: list[str] | None = None) -> bytes:
    """Return an .xlsx file with an About sheet, the chosen tables and the calculated results."""
    workbook = Workbook()
    workbook.remove(workbook.active)
    created = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _add_sheet(workbook, "About", ["topic", "text"], [("PROJECT_ASSUMPTION", row) for row in (
        ["Read first", DISCLAIMER],
        ["Simulated records", "Complaints, risks and CAPA records are invented. All risk scores are project-defined assumptions."],
        ["Evidence status", "status_shown gives the project status in words. confirmed_by_me is the owner's own check. "
                            "ai_source_check is an AI-assisted reading and confirms nothing."],
        ["Baseline", f"v{baseline_version()}, exported {created} (UTC)"])])

    for table in tables or table_names(conn):
        rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
        columns = list(rows[0].keys())
        values = [list(row) for row in rows]
        if "verification_status" in columns:
            columns.append("status_shown")
            for row, cells in zip(rows, values):
                cells.append(VERIFICATION_LABELS[row["verification_status"]])
        _add_sheet(workbook, table, columns, [(row_label(conn, table, row), cells) for row, cells in zip(rows, values)])

    for view in RESULT_VIEWS:
        rows = conn.execute(f"SELECT * FROM {view}").fetchall()
        _add_sheet(workbook, view, list(rows[0].keys()), [("SIMULATED", list(row)) for row in rows])

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()
