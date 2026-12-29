"""Regression tests for the defects corrected in baseline v1.1 (AC-36 to AC-48).

The five tests that were expected to fail in Phase 4A are kept here. They now
pass because the schema and data were corrected. See CHANGELOG.md.
"""

import sqlite3

import pytest
from conftest import read_csv

from regintel360.capa import close_capa, open_gates
from regintel360.checks import (
    dictionary_differences, lifecycle_problems, orphan_claim_links, provenance_problems, risks_missing_interim_revision,
    table_columns, table_names)
from regintel360.database import LoadError, build_in_memory
from regintel360.labels import DATA_CLASS_LABELS, row_label
from regintel360.manifest import ARCHIVE, PROJECT_ROOT, manifest_problems, read_manifest, sha256
from regintel360.openfda import counts, read_snapshot, reports_by_year

CAPA = "SIM-CAPA-001"


# --- DF-01: rule R-09 ---

@pytest.mark.ac("AC-36")
def test_every_risk_using_a_questioned_control_has_an_interim_revision(baseline):
    assert risks_missing_interim_revision(baseline) == []
    revised = [tuple(r) for r in baseline.execute(
        "SELECT risk_id, p1, probability, level FROM risk_revision WHERE status = 'CURRENT' ORDER BY risk_id")]
    assert revised == [
        ("SIM-RSK-001", 5, 3, "REDUCE_FURTHER"), ("SIM-RSK-002", 4, 2, "REDUCE_FURTHER"),
        ("SIM-RSK-003", 4, 2, "REDUCE_FURTHER"), ("SIM-RSK-005", 3, 2, "REDUCE_FURTHER"),
        ("SIM-RSK-014", 3, 2, "REDUCE_FURTHER")]


def test_a_missing_interim_revision_stops_the_build(edit_copy):
    root = edit_copy("data/phase3/risk_revision.csv", "SIM-RRV-002-2,SIM-RSK-002,2,INTERIM_AFTER_SIGNAL",
                     "SIM-RRV-002-2,SIM-RSK-002,2,POST_CAPA_TARGET")
    with pytest.raises(LoadError, match="SIM-RSK-002: R-09 interim revision missing"):
        build_in_memory(root)


def test_the_risk_register_scores_did_not_change():
    name = "data/phase3/risk_scenario.csv"
    assert sha256(PROJECT_ROOT / name) == sha256(ARCHIVE / name)


# --- DB-01: closure bypasses ---

@pytest.mark.parametrize("change", [
    "problem_statement = NULL", "problem_statement = char(9, 32, 10)", "trigger_rule = ''", "scope = ' '",
    "root_cause_status = 'HYPOTHETICAL'", "root_cause = NULL", "root_cause = ' '",
    "approver_role = NULL", "approver_role = owner_role", "owner_role = approver_role",
])
@pytest.mark.ac("AC-37")
def test_closure_cannot_break_a_gate_in_the_same_update(closable, change):
    with pytest.raises(sqlite3.IntegrityError, match="CAPA closure blocked"):
        closable.execute(f"UPDATE capa SET status = 'CLOSED_SIMULATED', {change}")
    assert closable.execute("SELECT status FROM capa").fetchone()[0] != "CLOSED_SIMULATED"


def test_a_gate_cannot_be_fixed_and_the_capa_closed_in_one_update(closable):
    """trg_capa_close needs every gate to pass before the closing update."""
    closable.execute("UPDATE capa SET root_cause_status = 'HYPOTHETICAL'")
    with pytest.raises(sqlite3.IntegrityError, match="see v_capa_gate"):
        closable.execute("UPDATE capa SET root_cause_status = 'CONFIRMED', status = 'CLOSED_SIMULATED'")


BREAK_A_CLOSED_CAPA = {
    "link pending complaint": "INSERT INTO link_capa_complaint VALUES ('SIM-CAPA-001', 'SIM-CMP-005', 'SIMULATED')",
    "unlink complaints": "DELETE FROM link_capa_complaint",
    "link open nonconformance": "INSERT INTO link_capa_ncr VALUES ('SIM-CAPA-001', 'SIM-NCR-003', 'SIMULATED')",
    "link unreviewed risk": "INSERT INTO link_capa_risk VALUES ('SIM-CAPA-001', 'SIM-RSK-004', 'SIMULATED')",
    "relink risk": "UPDATE link_capa_risk SET risk_id = 'SIM-RSK-004' WHERE risk_id = 'SIM-RSK-001'",
    "reopen action": "UPDATE capa_action SET status = 'PLANNED' WHERE action_id = 'SIM-ACT-003'",
    "undo effectiveness": "UPDATE effectiveness_check SET result_status = 'NOT_PERFORMED' WHERE eff_id = 'SIM-EFF-001'",
    "lose evidence": "UPDATE evidence_item SET evidence_status = 'MISSING' WHERE evidence_id = 'SIM-EVD-008'",
    "delete evidence": "DELETE FROM evidence_item",
    "reopen complaint": "UPDATE complaint SET reporting_decision = 'PENDING' WHERE complaint_id = 'SIM-CMP-001'",
    "reopen nonconformance": "UPDATE nonconformance SET status = 'OPEN' WHERE ncr_id = 'SIM-NCR-001'",
    "fail verification": "UPDATE verification_activity SET result_status = 'TEST_FIXTURE_FAIL' WHERE ver_id = 'SIM-VER-002'",
    "withdraw risk approval": "UPDATE risk_revision SET status = 'PROPOSED' WHERE revision_id = 'SIM-RRV-005-3'",
    "delete risk revision": "DELETE FROM risk_revision WHERE revision_id = 'SIM-RRV-014-3'",
}


@pytest.mark.parametrize("change", [pytest.param(sql, id=name) for name, sql in BREAK_A_CLOSED_CAPA.items()])
@pytest.mark.ac("AC-38")
def test_a_closed_capa_cannot_be_undermined(closable, change):
    closable.execute("UPDATE complaint SET investigation_status = 'IN_PROGRESS' WHERE complaint_id = 'SIM-CMP-005'")
    closable.execute("UPDATE nonconformance SET status = 'OPEN' WHERE ncr_id = 'SIM-NCR-003'")
    close_capa(closable, CAPA)
    with pytest.raises(sqlite3.IntegrityError, match="breaks a gate of a closed CAPA"):
        closable.execute(change)
    assert open_gates(closable, CAPA) == []


def test_every_table_a_gate_reads_is_guarded(baseline):
    """If a gate starts to read another table, that table needs triggers too."""
    sql = baseline.execute("SELECT sql FROM sqlite_master WHERE name = 'v_capa_gate'").fetchone()[0]
    words = set(sql.replace("(", " ").replace(")", " ").replace(",", " ").split())
    read_by_gates = words & set(table_names(baseline)) - {"capa", "capa_gate"}
    guarded = [r[0] for r in baseline.execute(
        "SELECT tbl_name FROM sqlite_master WHERE type = 'trigger' AND sql LIKE '%v_closed_capa_broken%'")]
    assert {t for t in guarded if guarded.count(t) == 3} == read_by_gates
    assert len(read_by_gates) == 10


@pytest.mark.parametrize("approver", ["", " ", "\t", "sim-role-qe", "SIM-ROLE-QE ", " SIM-ROLE-QE", "SIM-ROLE-", "QA", None])
@pytest.mark.ac("AC-39")
def test_invalid_approver_cannot_close_a_capa(closable, approver):
    with pytest.raises(sqlite3.IntegrityError):
        closable.execute("UPDATE capa SET status = 'CLOSED_SIMULATED', approver_role = ?", (approver,))
    assert closable.execute("SELECT status FROM capa").fetchone()[0] != "CLOSED_SIMULATED"


@pytest.mark.parametrize("statement", [
    "UPDATE OR IGNORE capa SET status = 'CLOSED_SIMULATED'",
    "UPDATE OR REPLACE capa SET status = 'CLOSED_SIMULATED'",
    "INSERT OR REPLACE INTO capa SELECT * FROM (SELECT * FROM capa) WHERE 0 UNION ALL {closed_copy}",
    "INSERT INTO capa {closed_copy} WHERE true ON CONFLICT(capa_id) DO UPDATE SET status = 'CLOSED_SIMULATED'",
])
def test_other_sql_forms_cannot_close_a_blocked_capa(baseline, statement):
    columns = ["'CLOSED_SIMULATED'" if c["name"] == "status" else c["name"] for c in table_columns(baseline, "capa")]
    with pytest.raises(sqlite3.IntegrityError):
        baseline.execute(statement.format(closed_copy=f"SELECT {', '.join(columns)} FROM capa"))
    assert baseline.execute("SELECT status FROM capa").fetchone()[0] == "ACTION_IN_PROGRESS"


# --- DF-02 and DF-03: CAPA links and status ---

@pytest.mark.ac("AC-40")
def test_every_capa_complaint_has_its_risk_linked(baseline):
    linked = baseline.execute("""SELECT COUNT(*) FROM link_capa_complaint JOIN complaint USING (complaint_id)
                                 JOIN link_capa_risk USING (capa_id, risk_id)""").fetchone()[0]
    assert linked == baseline.execute("SELECT COUNT(*) FROM link_capa_complaint").fetchone()[0] == 5
    assert lifecycle_problems(baseline) == []
    baseline.execute("DELETE FROM link_capa_risk WHERE risk_id = 'SIM-RSK-002'")
    assert lifecycle_problems(baseline) == ["SIM-CAPA-001: the risk of SIM-CMP-007 is not linked"]


@pytest.mark.ac("AC-41")
def test_effectiveness_stage_needs_completed_actions(baseline):
    with pytest.raises(sqlite3.IntegrityError, match="an action is not completed"):
        baseline.execute("UPDATE capa SET status = 'EFFECTIVENESS_PENDING'")
    baseline.execute("UPDATE capa_action SET status = 'COMPLETED_SIMULATED'")
    baseline.execute("UPDATE capa SET status = 'EFFECTIVENESS_PENDING'")


def test_a_status_ahead_of_its_actions_stops_the_build(edit_copy):
    root = edit_copy("data/phase3/capa.csv", "ACTION_IN_PROGRESS", "EFFECTIVENESS_PENDING")
    with pytest.raises(LoadError, match="status is ahead of its actions"):
        build_in_memory(root)


# --- DB-02 to DB-05: constraints ---

@pytest.mark.parametrize("rationale", ["", " ", "\t\n"])
@pytest.mark.ac("AC-42")
def test_empty_reporting_rationale_is_rejected(baseline, rationale):
    with pytest.raises(sqlite3.IntegrityError, match="reporting_rationale"):
        baseline.execute("""UPDATE complaint SET reporting_decision = 'NOT_REPORTABLE_SIMULATED', reporting_rationale = ?
                            WHERE complaint_id = 'SIM-CMP-003'""", (rationale,))


@pytest.mark.parametrize("status", ["COMPLETE", "", None])
@pytest.mark.ac("AC-43")
def test_phase2_readiness_status_cannot_be_complete(baseline, status):
    with pytest.raises(sqlite3.IntegrityError, match="simulated_status"):
        baseline.execute("UPDATE readiness_item SET simulated_status = ? WHERE item_id = 'RC-01'", (status,))


@pytest.mark.ac("AC-44")
def test_null_or_blank_record_id_is_rejected(baseline):
    checked = 0
    for table in table_names(baseline):
        for column in table_columns(baseline, table):
            if column["pk"] and column["type"] == "TEXT":
                for value in (None, "", "  "):
                    with pytest.raises(sqlite3.IntegrityError):
                        baseline.execute(f'UPDATE "{table}" SET "{column["name"]}" = ? '
                                         f'WHERE rowid = (SELECT MIN(rowid) FROM "{table}")', (value,))
                    checked += 1
    assert checked > 100


def test_orphan_claim_links_are_also_found_without_the_trigger(baseline):
    baseline.execute("DROP TRIGGER trg_claim_link_insert")
    baseline.execute("INSERT INTO claim_link VALUES ('capa', 'SIM-CAPA-999', 'US-15')")
    assert orphan_claim_links(baseline) != []


def test_a_qms_link_to_an_unknown_table_stops_the_build(edit_copy):
    first = read_csv("data/phase3/qms_link.csv")[0]
    root = edit_copy("data/phase3/qms_link.csv", ",".join(first.values()),
                     ",".join((first | {"table_name": "no_such_table"}).values()))
    with pytest.raises(LoadError, match="qms_link: no table named no_such_table"):
        build_in_memory(root)


def test_every_table_is_strict(baseline):
    """STRICT rejects text in number columns and NULL in primary keys."""
    strict = {row["name"]: row["strict"] for row in baseline.execute("PRAGMA table_list")}
    assert [t for t in table_names(baseline) if not strict[t]] == []


def test_null_primary_key_is_rejected(baseline):
    with pytest.raises(sqlite3.IntegrityError):
        baseline.execute("INSERT INTO user_need VALUES (NULL, 'x', 'DP-04', 'SIMULATED')")


@pytest.mark.parametrize("statement", [
    "UPDATE risk_scenario SET severity = 'four'",
    "UPDATE capa SET date_opened = '2026-02-31'",
    "UPDATE complaint SET eu_15_day_date = '2027-01-01'",
    "UPDATE capa_action SET due_date = 'soon'",
    "INSERT INTO claim_link VALUES ('capa', 'SIM-CAPA-999', 'US-15')",
    "UPDATE claim_link SET owner_id = 'SIM-RSK-999' WHERE owner_table = 'risk_scenario'",
    "UPDATE capa_investigation SET inv_id = 'INV-1' WHERE inv_id = 'SIM-INV-001'",
])
def test_database_rejects_values_that_only_the_loader_caught_before(baseline, statement):
    with pytest.raises(sqlite3.IntegrityError):
        baseline.execute(statement)


# --- Labels, documentation, snapshot, archive and source checks ---

@pytest.mark.ac("AC-45")
def test_every_row_of_every_table_has_a_label(baseline):
    tables = table_names(baseline)
    assert len(tables) == 55
    for table in tables:
        rows = baseline.execute(f'SELECT * FROM "{table}"').fetchall()
        assert rows and {row_label(baseline, table, row) for row in rows} <= set(DATA_CLASS_LABELS), table
    baseline.execute("DELETE FROM table_label WHERE table_name = 'issue'")
    assert "issue: rows need a label in table_label" in provenance_problems(baseline)


def test_dictionary_check_covers_the_validation_text(baseline, edit_copy):
    assert dictionary_differences(baseline, PROJECT_ROOT) == set()
    root = edit_copy("docs/data_dictionary.csv", "root_cause_status IN (", "root_cause_status NOT IN (")
    assert dictionary_differences(baseline, root) == {"capa.root_cause_status: validation"}


@pytest.mark.ac("AC-46")
def test_archived_baseline_is_unchanged():
    assert manifest_problems(ARCHIVE) == []
    assert len(read_manifest(ARCHIVE)) == 75


def test_original_acceptance_cases_are_unchanged():
    archived = (ARCHIVE / "docs/acceptance_cases.csv").read_bytes()
    assert (PROJECT_ROOT / "docs/acceptance_cases.csv").read_bytes().startswith(archived)


@pytest.mark.ac("AC-47")
def test_openfda_counts_can_be_recalculated_from_the_snapshot(baseline):
    snapshot = read_snapshot()
    for calculated in reports_by_year(snapshot):
        stored = baseline.execute("SELECT * FROM openfda_by_year WHERE year = ?", (calculated["year"],)).fetchone()
        assert calculated == {key: stored[key] for key in calculated}
    problems = counts(snapshot["window_product_problems.json"])
    for row in baseline.execute("SELECT * FROM openfda_problem"):
        assert problems[row["product_problem"]] == row["reports_2021_2025"]


@pytest.mark.ac("AC-48")
def test_ai_source_checks_change_no_claim(baseline):
    checked = {r[0] for r in baseline.execute("SELECT claim_id FROM ai_source_check")}
    claims = baseline.execute("SELECT claim_id, verification_status, confirmed_by_me FROM evidence_claim").fetchall()
    archived = {}
    for name in ("data/baseline/evidence_register.csv", "data/phase3/evidence_claim_addendum.csv"):
        archived |= {r["claim_id"]: r["verification_status"] for r in read_csv(f"baselines/v1.0/{name}")}
    assert {r["claim_id"]: r["verification_status"] for r in claims} == archived
    assert checked == set(archived) and len(checked) == 70
    assert {r["confirmed_by_me"] for r in claims} == {"No"}
