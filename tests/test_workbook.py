"""The workbook is a reading copy. It must agree with the CSV files and the database."""

import openpyxl
import pytest
from conftest import read_csv

from regintel360.manifest import PROJECT_ROOT


@pytest.fixture(scope="module")
def workbook():
    return openpyxl.load_workbook(PROJECT_ROOT / "RegIntel360_Phase3_Workbook.xlsx", data_only=True)


def sheet_rows(sheet):
    """Rows below the headings in row 3, as text, up to the first empty row."""
    rows = []
    for row in sheet.iter_rows(min_row=4, values_only=True):
        if not any(value is not None for value in row):
            break
        rows.append(["" if value is None else str(value) for value in row])
    return rows


@pytest.mark.parametrize("sheet, csv_file", [
    ("Data_Dictionary", "docs/data_dictionary.csv"),
    ("Acceptance_Cases", "docs/acceptance_cases.csv"),
    ("Issues_Addendum", "data/phase3/issue_addendum.csv"),
    ("Table_Labels", "data/phase4/table_label.csv"),
    ("AI_Source_Checks", "data/phase4/ai_source_check.csv"),
])
def test_sheet_matches_its_csv(workbook, sheet, csv_file):
    assert sheet_rows(workbook[sheet]) == [list(row.values()) for row in read_csv(csv_file)]


def test_capa_sheets_match_the_database(workbook, baseline):
    gates = {row[0]: int(row[3]) for row in sheet_rows(workbook["CAPA_Gates"])}
    assert gates == dict(baseline.execute("SELECT gate_id, blockers FROM v_capa_gate").fetchall())
    case = {row[1]: row[2] for row in sheet_rows(workbook["CAPA_Case"])}
    capa = baseline.execute("SELECT * FROM capa").fetchone()
    assert (case["status"], case["problem_statement"]) == (capa["status"], capa["problem_statement"])
    revisions = {row[0] for row in baseline.execute("SELECT revision_id FROM risk_revision")}
    assert {name for name in case if name.startswith("SIM-RRV")} == revisions


def test_risk_register_sheet_matches_the_database(workbook, baseline):
    sheet = workbook["Risk_Register"]
    headings = [cell.value for cell in sheet[3]]
    priority = headings.index("priority") if "priority" in headings else 13
    shown = {row[0]: row[priority] for row in sheet_rows(sheet)}
    assert shown == dict(baseline.execute("SELECT risk_id, priority FROM risk_scenario").fetchall())


def test_readme_row_counts_are_right(workbook):
    for name, _, rows, _ in workbook["README"].iter_rows(min_row=14, max_row=35, values_only=True):
        if name != "Risk_Matrix":  # this sheet also holds the scales
            assert len(sheet_rows(workbook[name])) == int(rows), name
