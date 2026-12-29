"""The loader stops on bad input and never changes the controlled files."""

import sqlite3

import pytest
from conftest import read_csv

from regintel360.database import LoadError, build_file, build_in_memory, connect, read_load_order
from regintel360.manifest import manifest_problems


def test_controlled_files_match_the_manifest_after_a_build(tmp_path):
    build_file(tmp_path / "app.db")
    assert manifest_problems() == []


def test_every_table_holds_every_csv_row(baseline):
    total = 0
    for step in read_load_order():
        rows = read_csv(step["source_csv"]) + (read_csv(step["addendum_csv"]) if step["addendum_csv"] else [])
        assert baseline.execute(f'SELECT COUNT(*) FROM "{step["table_name"]}"').fetchone()[0] == len(rows)
        total += len(rows)
    assert (len(read_load_order()), total) == (55, 868)


def test_blank_cells_become_null_but_the_word_none_stays_text(with_fixtures):
    row = with_fixtures.execute("SELECT * FROM complaint WHERE complaint_id = 'SIM-TST-CMP-905'").fetchone()
    assert row["risk_id"] is None and row["reporting_rationale"] is None
    assert row["correction_taken"] == "None"


def test_two_builds_are_identical():
    first, second = build_in_memory(), build_in_memory()
    assert list(first.iterdump()) == list(second.iterdump())


def test_changed_file_stops_the_build(project_copy):
    path = project_copy / "data/phase3/risk_scenario.csv"
    path.write_text(path.read_text(encoding="utf-8").replace("HIGH", "LOW", 1), encoding="utf-8")
    with pytest.raises(LoadError, match="changed: data/phase3/risk_scenario.csv"):
        build_in_memory(project_copy)


def test_missing_file_stops_the_build(project_copy):
    (project_copy / "data/phase3/capa.csv").unlink()
    with pytest.raises(LoadError, match="missing: data/phase3/capa.csv"):
        build_in_memory(project_copy)


def test_unlisted_file_stops_the_build(project_copy):
    (project_copy / "data/phase3/extra.csv").write_text("a,b\n", encoding="utf-8")
    with pytest.raises(LoadError, match="not in manifest: data/phase3/extra.csv"):
        build_in_memory(project_copy)


# These edits re-sign the copied manifest, so the later checks must catch them.
@pytest.mark.parametrize("path, old, new, message", [
    pytest.param("data/phase3/p2_level.csv", "p2_class,shift", "p2_class,shifts", "header", id="wrong header"),
    pytest.param("data/phase3/p2_level.csv", "MEDIUM,1,", "MEDIUM,one,", "whole number", id="text in a number column"),
    pytest.param("data/phase3/p2_level.csv", "MEDIUM,1,", ",1,", "required but blank", id="blank primary key"),
    pytest.param("data/phase3/p2_level.csv", "MEDIUM,1,", "MEDIUM,1,1,", "expected 4 cells", id="extra cell"),
    pytest.param("data/phase3/p2_level.csv", "MEDIUM,1,", "MEDIUM,3,", "CHECK", id="value outside the allowed range"),
    pytest.param("data/phase3/capa.csv", "2026-05-22", "2026-02-31", "capa.csv line 2", id="impossible date"),
    pytest.param("data/phase3/link_capa_risk.csv", "SIM-RSK-003", "SIM-RSK-999", "FOREIGN KEY", id="broken link"),
    pytest.param("data/phase3/claim_link.csv", "capa,SIM-CAPA-001,EU-22", "capa,SIM-CAPA-009,EU-22",
                 "claim_link points to a missing record", id="claim link to a missing record"),
    pytest.param("data/phase3/evidence_item.csv", "SIM-EVD-003,SIM-ACT-003,,Drawing revision,MISSING",
                 "SIM-EVD-003,SIM-ACT-003,,Drawing revision,TEST_FIXTURE", "test-only value", id="test value in app data"),
    pytest.param("data/phase3/link_risk_control.csv", "SIM-RSK-001,SIM-CTL-001,2", "SIM-RSK-001,SIM-CTL-001,0",
                 "15 of 16 risks match", id="changed control credit"),
])
def test_bad_data_stops_the_build(edit_copy, path, old, new, message):
    with pytest.raises(LoadError, match=message):
        build_in_memory(edit_copy(path, old, new))


def test_failed_build_keeps_the_existing_database(edit_copy, tmp_path):
    target = tmp_path / "app.db"
    build_file(target)
    before = target.read_bytes()
    with pytest.raises(LoadError):
        build_file(target, edit_copy("data/phase3/p2_level.csv", "MEDIUM,1,", "MEDIUM,3,"))
    assert target.read_bytes() == before
    assert [p.name for p in tmp_path.glob("app.db*")] == ["app.db"]


def test_file_database_enforces_foreign_keys_and_can_be_read_only(tmp_path):
    target = tmp_path / "app.db"
    build_file(target)
    with pytest.raises(sqlite3.IntegrityError, match="FOREIGN KEY"):
        connect(target).execute("INSERT INTO link_capa_risk VALUES ('SIM-CAPA-001', 'SIM-RSK-999', 'SIMULATED')")
    with pytest.raises(sqlite3.OperationalError, match="readonly"):
        connect(target, read_only=True).execute("DELETE FROM claim_link")
