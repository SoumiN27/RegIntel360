"""AC-01 to AC-35 of docs/acceptance_cases.csv. Each test carries its case ID in an `ac` marker.

AC-36 to AC-48 were added with baseline v1.1 and are in test_corrected_defects.py.
"""

import sqlite3

import pytest
from conftest import read_csv

from regintel360.capa import close_capa, open_gates
from regintel360.manifest import PROJECT_ROOT, read_manifest, sha256

CAPA = "SIM-CAPA-001"


def gaps(conn):
    return [tuple(row) for row in conn.execute("SELECT rule_id, record_table, record_id FROM v_trace_gap")]


def capa_status(conn):
    return conn.execute("SELECT status FROM capa WHERE capa_id = ?", (CAPA,)).fetchone()[0]


def test_every_acceptance_case_has_a_test(collected_case_ids):
    documented = {row["case_id"] for row in read_csv("docs/acceptance_cases.csv")}
    assert len(documented) == 48
    assert collected_case_ids == documented


# --- Baseline load, traceability and risk ---

@pytest.mark.ac("AC-01")
def test_baseline_loads_with_foreign_keys_on(baseline):
    assert baseline.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert baseline.execute("PRAGMA foreign_key_check").fetchall() == []


@pytest.mark.ac("AC-02")
def test_baseline_has_no_traceability_gaps(baseline):
    assert gaps(baseline) == []


@pytest.mark.ac("AC-03")
def test_fixtures_give_exactly_the_expected_gaps(with_fixtures):
    expected = [(r["rule_id"], r["record_table"], r["record_id"]) for r in read_csv("data/fixtures/_expected_gaps.csv")]
    assert len(expected) == 5
    assert sorted(gaps(with_fixtures)) == sorted(expected)


@pytest.mark.ac("AC-04")
def test_every_high_risk_has_controls_and_each_control_has_verification(baseline):
    high = [r[0] for r in baseline.execute("SELECT risk_id FROM risk_scenario WHERE priority = 'HIGH'")]
    covered = 0
    for risk_id in high:
        verifications = [r[0] for r in baseline.execute(
            """SELECT COUNT(v.ver_id) FROM link_risk_control l
               LEFT JOIN link_control_verification v USING (control_id)
               WHERE l.risk_id = ? GROUP BY l.control_id""", (risk_id,))]
        covered += bool(verifications) and all(verifications)
    assert (covered, len(high)) == (12, 12)


@pytest.mark.ac("AC-05")
def test_risk_register_matches_sql_recalculation(baseline):
    assert baseline.execute("SELECT COUNT(*) FROM risk_scenario").fetchone()[0] == 16
    assert [r["matches"] for r in baseline.execute("SELECT matches FROM v_risk_check")] == [1] * 16


# --- CAPA closure ---

@pytest.mark.ac("AC-06")
def test_baseline_capa_cannot_be_closed(baseline):
    before = capa_status(baseline)
    with pytest.raises(sqlite3.IntegrityError, match="CAPA closure blocked"):
        close_capa(baseline, CAPA)
    assert capa_status(baseline) == before == "ACTION_IN_PROGRESS"


@pytest.mark.ac("AC-07")
def test_capa_cannot_be_inserted_as_closed(baseline):
    with pytest.raises(sqlite3.IntegrityError, match="cannot be created as closed"):
        baseline.execute("""INSERT INTO capa (capa_id, title, date_opened, owner_role, root_cause_status, status, data_class)
                            VALUES ('SIM-TST-CAPA', 'TEST', '2026-01-01', 'SIM-ROLE-QE', 'OPEN', 'CLOSED_SIMULATED', 'SIMULATED')""")


@pytest.mark.ac("AC-08")
def test_capa_closes_when_every_gate_is_satisfied(closable):
    assert open_gates(closable, CAPA) == []
    close_capa(closable, CAPA)
    assert capa_status(closable) == "CLOSED_SIMULATED"


BREAK_ONE_GATE = {
    "AC-09": ("G-01", "UPDATE capa SET problem_statement = NULL"),
    "AC-10": ("G-02", "UPDATE complaint SET investigation_status = 'IN_PROGRESS' WHERE complaint_id = 'SIM-CMP-004'"),
    "AC-11": ("G-03", "UPDATE capa SET root_cause_status = 'HYPOTHETICAL'"),
    "AC-12": ("G-04", "UPDATE evidence_item SET evidence_status = 'MISSING' WHERE evidence_id = 'SIM-EVD-008'"),
    "AC-13": ("G-05", "UPDATE verification_activity SET result_status = 'NOT_PERFORMED' WHERE ver_id = 'SIM-VER-004'"),
    "AC-14": ("G-06", "UPDATE effectiveness_check SET result_status = 'NOT_PERFORMED' WHERE eff_id = 'SIM-EFF-002'"),
    "AC-15": ("G-07", "UPDATE risk_revision SET status = 'PROPOSED' WHERE revision_id = 'SIM-RRV-003-3'"),
    "AC-16": ("G-08", "UPDATE complaint SET reporting_decision = 'PENDING' WHERE complaint_id = 'SIM-CMP-004'"),
    "AC-17": ("G-09", "UPDATE nonconformance SET status = 'OPEN' WHERE ncr_id = 'SIM-NCR-001'"),
    "AC-18": ("G-10", "UPDATE capa SET approver_role = owner_role"),
}


@pytest.mark.parametrize("gate, break_gate", [
    pytest.param(gate, sql, id=f"{case}-{gate}", marks=pytest.mark.ac(case))
    for case, (gate, sql) in BREAK_ONE_GATE.items()
])
def test_one_failed_gate_is_enough_to_block_closure(closable, gate, break_gate):
    closable.execute(break_gate)
    assert open_gates(closable, CAPA) == [gate]
    with pytest.raises(sqlite3.IntegrityError, match="CAPA closure blocked"):
        close_capa(closable, CAPA)
    assert capa_status(closable) != "CLOSED_SIMULATED"


# --- One mutation per traceability rule not covered by the fixtures ---

CREATE_ONE_GAP = {
    "AC-19": ("T-02", "design_input", "SIM-DI-012", "DELETE FROM link_input_output WHERE di_id = 'SIM-DI-012'"),
    "AC-20": ("T-06", "user_need", "SIM-UN-007", "DELETE FROM link_need_validation WHERE un_id = 'SIM-UN-007'"),
    "AC-21": ("T-08", "capa", CAPA, "DELETE FROM risk_revision WHERE capa_id = 'SIM-CAPA-001'"),
    "AC-22": ("T-09", "risk_control", "SIM-CTL-006", "DELETE FROM link_control_input WHERE control_id = 'SIM-CTL-006'"),
    "AC-23": ("T-10", "risk_scenario", "SIM-RSK-007", "DELETE FROM fmea_line WHERE risk_id = 'SIM-RSK-007'"),
    "AC-24": ("T-11", "risk_scenario", "SIM-RSK-001",
              "INSERT INTO claim_link VALUES ('risk_scenario', 'SIM-RSK-001', 'EU-17')"),  # EU-17 is SECONDARY_ONLY
    "AC-25": ("T-12", "qms_process", "Q-20", "DELETE FROM qms_link WHERE process_id = 'Q-20'"),
}


@pytest.mark.parametrize("rule, table, record_id, mutation", [
    pytest.param(*values, id=f"{case}-{values[0]}", marks=pytest.mark.ac(case))
    for case, values in CREATE_ONE_GAP.items()
])
def test_mutation_creates_exactly_one_gap(baseline, rule, table, record_id, mutation):
    baseline.execute(mutation)
    assert gaps(baseline) == [(rule, table, record_id)]


# --- Changes the database must reject. The message shows the right rule rejected it. ---

INSERT_COMPLAINT = """
    INSERT INTO complaint SELECT 'SIM-TST-CMP', device_name, date_received, udi_or_other_id, 'B4471902',
        complainant_name, complainant_address, complainant_phone, description, problem_code, injury_alleged,
        sample_status, risk_id, correction_taken, reply_to_complainant, investigation_status, reporting_decision,
        reporting_rationale, us_30_day_date, eu_15_day_date, india_15_day_date, data_class
    FROM complaint WHERE complaint_id = 'SIM-CMP-001'"""

REJECTED = {
    "AC-26": ("UPDATE verification_activity SET result_status = 'PASS' WHERE ver_id = 'SIM-VER-001'", "CHECK.*result_status"),
    "AC-27": ("UPDATE readiness_overlay SET phase3_status = 'COMPLETE' WHERE item_id = 'RC-01'", "CHECK.*phase3_status"),
    "AC-28": ("UPDATE complaint SET data_class = 'PUBLIC_EVIDENCE' WHERE complaint_id = 'SIM-CMP-001'", "CHECK.*data_class"),
    "AC-29": ("UPDATE public_sim_link SET relation = 'CAUSED_BY' WHERE link_id = 'LNK-001'", "CHECK.*relation"),
    "AC-30": ("INSERT INTO link_risk_control VALUES ('SIM-RSK-999', 'SIM-CTL-001', 0, 'SIMULATED')", "FOREIGN KEY"),
    "AC-31": (INSERT_COMPLAINT, "CHECK.*lot"),
    "AC-32": ("""UPDATE complaint SET reporting_decision = 'NOT_REPORTABLE_SIMULATED', reporting_rationale = NULL
                 WHERE complaint_id = 'SIM-CMP-003'""", "CHECK.*reporting_rationale"),
}


@pytest.mark.parametrize("statement, reason", [
    pytest.param(sql, reason, id=case, marks=pytest.mark.ac(case)) for case, (sql, reason) in REJECTED.items()
])
def test_database_rejects(baseline, statement, reason):
    with pytest.raises(sqlite3.IntegrityError, match=reason):
        baseline.execute(statement)


# --- Provenance and signal ---

@pytest.mark.ac("AC-33")
def test_phase2_files_match_the_manifest():
    phase2 = {name: digest for name, digest in read_manifest().items() if name.startswith("data/baseline/")}
    identical = [name for name, digest in phase2.items() if sha256(PROJECT_ROOT / name) == digest]
    assert (len(identical), len(phase2)) == (15, 15)


@pytest.mark.ac("AC-34")
def test_evidence_claims_are_unchanged_after_loading(baseline):
    phase2 = read_csv("data/baseline/evidence_register.csv")
    addendum = read_csv("data/phase3/evidence_claim_addendum.csv")
    statuses = [row["verification_status"] for row in phase2]
    assert {s: statuses.count(s) for s in set(statuses)} == {
        "VERIFIED_DIRECT": 35, "VERIFIED_EXTRACT": 19, "SECONDARY_ONLY": 3}
    assert (len(phase2), len(addendum)) == (57, 13)

    loaded = [{k: row[k] or "" for k in row.keys()} for row in baseline.execute("SELECT * FROM evidence_claim ORDER BY rowid")]
    assert loaded == phase2 + addendum  # every cell, not only the status


@pytest.mark.ac("AC-35")
def test_only_shield_not_engaged_triggers_the_signal_rule(baseline):
    triggered = baseline.execute(
        "SELECT problem_code FROM v_signal WHERE max_in_90_days >= 3 OR alleged_injuries > 0").fetchall()
    assert [row["problem_code"] for row in triggered] == ["SHIELD_NOT_ENGAGED"]
