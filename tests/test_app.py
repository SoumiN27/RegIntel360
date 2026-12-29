"""The pages: each one runs, shows its labels and keeps the display rules in the specification."""

import io

import openpyxl
import pytest
from streamlit.testing.v1 import AppTest

from regintel360.checks import COMMERCIAL_NAMES, table_names
from regintel360.database import LoadError
from regintel360.export import RESULT_VIEWS, export_workbook
from regintel360.labels import DATA_CLASS_LABELS, DISCLAIMER
from regintel360.lifecycle import risk_thread
from regintel360.manifest import PROJECT_ROOT
from regintel360.ui import open_database

PAGES = sorted(path.stem for path in (PROJECT_ROOT / "app_pages").glob("*.py"))


def open_page(name):
    return AppTest.from_file(PROJECT_ROOT / f"app_pages/{name}.py", default_timeout=30).run()


def all_text(page):
    """Everything a reader can see: text, metrics and table cells."""
    parts = [e.value for kind in ("title", "subheader", "markdown", "caption", "warning", "success", "error", "info")
             for e in page.get(kind)]
    parts += [f"{m.label} {m.value}" for m in page.metric]
    parts += [t.value.to_csv() for t in [*page.table, *page.dataframe]]
    return "\n".join(map(str, parts))


def table_with(page, *columns):
    """The first table that has these column headings."""
    return next(t.value for t in page.table if set(columns) <= set(t.value.columns))


def metrics(page):
    return {m.label: m.value for m in page.metric}


def test_all_ten_pages_exist_and_the_app_starts():
    assert len(PAGES) == 10
    app = AppTest.from_file(PROJECT_ROOT / "app.py", default_timeout=30).run()
    assert not app.exception and app.title[0].value == "RegIntel 360"


@pytest.mark.parametrize("name", PAGES)
def test_page_runs_and_shows_disclaimer_and_label(name):
    page = open_page(name)
    assert not page.exception
    text = all_text(page)
    assert DISCLAIMER in text
    assert any(label in text for label in DATA_CLASS_LABELS.values())
    assert "TEST_FIXTURE" not in text and "SIM-TST-" not in text


@pytest.mark.parametrize("name", [page for page in PAGES if page != "evidence"])
def test_recalls_and_commercial_names_stay_on_the_evidence_page(name):
    text = all_text(open_page(name))
    assert not COMMERCIAL_NAMES.search(text)
    assert "Z-0025-2024" not in text and "Z-0530-2027" not in text


def test_app_database_is_read_only():
    with pytest.raises(Exception, match="readonly"):
        open_database().execute("UPDATE capa SET title = 'x'")


def test_secondary_claims_are_shown_as_not_confirmed():
    page = open_page("evidence")
    table = page.dataframe[0].value.set_index("Claim")
    assert set(table.index[table["Status"] == "Not confirmed"]) == {"US-19", "EU-17", "IN-15"}
    assert (table["Status"] == "Read from an extract").sum() == 19
    assert set(table["Confirmed"]) == {"No"}
    page.selectbox[0].select("US-19").run()
    assert "Not confirmed" in page.warning[0].value


def test_evidence_filters_work():
    page = open_page("evidence")
    page.multiselect[0].select("India").run()
    assert set(page.dataframe[0].value["Market"]) == {"India"}


def test_risk_page_shows_interim_levels_and_suspended_credit():
    page = open_page("risk")
    assert metrics(page)["Raised by the field signal"] == "5"
    register = table_with(page, "Risk", "After signal").set_index("Risk")
    assert len(register) == 16
    assert register.loc["SIM-RSK-002", ["Before controls", "After signal", "Target"]].tolist() == [
        ":yellow-badge[Reduce further]", ":yellow-badge[Reduce further]", ":green-badge[Acceptable]"]
    page.selectbox[0].select("SIM-RSK-002").run()
    assert "Suspended (R-09)" in all_text(page) and not page.exception


def test_every_risk_can_be_opened():
    page = open_page("risk")
    risk_ids = list(table_with(page, "Risk", "After signal")["Risk"])
    assert len(risk_ids) == 16
    for risk_id in risk_ids:
        page.selectbox[0].select(risk_id).run()
        assert not page.exception, risk_id


def test_gap_test_mode_shows_a_banner_and_exactly_five_gaps():
    page = open_page("traceability")
    assert metrics(page)["Gaps found"] == "0" and not page.error
    page.toggle[0].set_value(True).run()
    assert metrics(page)["Gaps found"] == "5"
    assert "TEST MODE" in page.error[0].value


def test_capa_cannot_be_closed_in_the_app_and_the_database_refuses():
    page = open_page("capa")
    assert page.button[0].disabled
    assert all(f"G-0{n}" in page.warning[0].value for n in range(2, 10))
    page.button[1].click().run()
    assert "Refused by the database" in page.success[0].value
    assert open_database().execute("SELECT status FROM capa").fetchone()[0] == "ACTION_IN_PROGRESS"


def test_fmea_keeps_priority_and_risk_level_apart():
    page = open_page("fmea")
    table = table_with(page, "Line", "Risk before controls").set_index("Line")
    assert len(table) == 14
    assert {"Action priority", "Risk before controls", "Risk target", "RPN (no threshold)"} <= set(table.columns)
    assert table.loc["SIM-FMEA-011", ["RPN (no threshold)", "Action priority"]].tolist() == ["20", ":red-badge[High]"]
    assert table.loc["SIM-FMEA-006", ["RPN (no threshold)", "Action priority"]].tolist() == ["30", ":yellow-badge[Medium]"]


def test_export_labels_every_row_of_every_table():
    conn = open_database()
    book = openpyxl.load_workbook(io.BytesIO(export_workbook(conn)))
    assert book.sheetnames == ["About", *table_names(conn), *RESULT_VIEWS]
    for sheet in book:
        rows = list(sheet.iter_rows(values_only=True))
        assert rows[0][0] == "label"
        assert {row[0] for row in rows[1:]} <= set(DATA_CLASS_LABELS.values()), sheet.title
        assert not [cell for row in sheet.iter_rows() for cell in row if cell.data_type == "f"]
        if sheet.title in table_names(conn):
            assert len(rows) - 1 == conn.execute(f'SELECT COUNT(*) FROM "{sheet.title}"').fetchone()[0]


def test_export_shows_status_in_words_and_can_be_limited():
    book = openpyxl.load_workbook(io.BytesIO(export_workbook(open_database(), ["evidence_claim"])))
    rows = list(book["evidence_claim"].iter_rows(values_only=True))
    status = {row[rows[0].index("claim_id")]: row[rows[0].index("status_shown")] for row in rows[1:]}
    assert status["EU-17"] == "Not confirmed" and status["US-01"] == "Read from an extract"
    assert book.sheetnames == ["About", "evidence_claim", *RESULT_VIEWS]


def test_lifecycle_thread_links_the_signal_to_the_capa():
    stages = {stage.name: stage.records for stage in risk_thread(open_database(), "SIM-RSK-001")}
    assert [r[0] for r in stages["Post-market signal"]] == ["SIM-CMP-001", "SIM-CMP-002", "SIM-CMP-004"]
    assert ("SIM-CTL-001", "Credit suspended") in [(r[0], r[2]) for r in stages["Risk controls"]]
    assert [r[0] for r in stages["CAPA"]] == ["SIM-CAPA-001"] and "8 gates blocked" in stages["CAPA"][0][2]
    assert all(r[2] == "Not performed" for r in stages["Verification"])


def test_lifecycle_thread_shows_a_stage_without_records():
    conn = open_database()
    without_capa = conn.execute("SELECT risk_id FROM risk_scenario EXCEPT SELECT risk_id FROM link_capa_risk LIMIT 1").fetchone()[0]
    stages = risk_thread(conn, without_capa)
    assert len(stages) == 7 and [s.records for s in stages if s.name == "CAPA"] == [[]]


def test_a_changed_controlled_file_stops_every_page_with_a_message(monkeypatch):
    def refuse():
        raise LoadError("data/baseline/x.csv: hash differs from the manifest")
    monkeypatch.setattr("regintel360.ui._build_once", refuse)
    for name in PAGES:
        page = open_page(name)
        assert not page.exception, name
        assert "hash differs" in page.error[0].value and not page.metric and not page.table, name


def test_filters_that_match_nothing_say_so():
    page = open_page("evidence")
    page.text_input[0].set_value("no such words [(").run()
    assert not page.exception and "No claims match." in [i.value for i in page.info]
    page = open_page("traceability")
    page.text_input[0].set_value("no such record %'").run()
    assert not page.exception and "No records match." in [i.value for i in page.info]


def test_a_failed_download_is_reported_and_leaves_nothing(monkeypatch):
    before = sorted((PROJECT_ROOT / "local_snapshots").glob("*"))
    monkeypatch.setenv("https_proxy", "http://127.0.0.1:9")  # nothing listens there, so the request fails at once
    page = open_page("postmarket")
    page.button[0].click().run(timeout=60)
    assert "The download failed" in page.error[0].value and not page.exception
    assert sorted((PROJECT_ROOT / "local_snapshots").glob("*")) == before
