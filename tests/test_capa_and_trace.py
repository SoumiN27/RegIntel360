"""CAPA closure and traceability checks beyond the acceptance cases."""

import sqlite3

import pytest
from conftest import read_csv
from test_acceptance import CREATE_ONE_GAP

from regintel360.capa import close_capa, open_gates

CAPA = "SIM-CAPA-001"


def test_shipped_capa_is_blocked_at_g02_to_g09(baseline):
    assert open_gates(baseline, CAPA) == [f"G-0{n}" for n in range(2, 10)]


def test_gate_view_covers_every_documented_gate(baseline):
    calculated = {r[0] for r in baseline.execute("SELECT gate_id FROM v_capa_gate")}
    assert calculated == {r[0] for r in baseline.execute("SELECT gate_id FROM capa_gate")}


def test_a_failed_result_does_not_pass_a_gate(closable):
    closable.execute("UPDATE verification_activity SET result_status = 'TEST_FIXTURE_FAIL' WHERE ver_id = 'SIM-VER-002'")
    closable.execute("UPDATE effectiveness_check SET result_status = 'TEST_FIXTURE_FAIL' WHERE eff_id = 'SIM-EFF-001'")
    assert open_gates(closable, CAPA) == ["G-05", "G-06"]


@pytest.mark.parametrize("delete, gates", [
    ("DELETE FROM link_capa_complaint", ["G-02"]),
    ("DELETE FROM evidence_item WHERE action_id = 'SIM-ACT-003'", ["G-04"]),
    ("DELETE FROM evidence_item WHERE eff_id = 'SIM-EFF-003'", ["G-06"]),
    ("DELETE FROM link_capa_risk", ["G-07"]),
])
def test_deleting_required_records_does_not_open_a_gate(closable, delete, gates):
    closable.execute(delete)
    assert open_gates(closable, CAPA) == gates


def test_direct_sql_closure_is_also_blocked(baseline):
    """The rule is in the database, so bypassing the Python function does not help."""
    with pytest.raises(sqlite3.IntegrityError, match="CAPA closure blocked"):
        baseline.execute("UPDATE capa SET status = 'CLOSED_SIMULATED'")


def test_closing_an_unknown_capa_is_an_error(baseline):
    with pytest.raises(ValueError, match="No such CAPA"):
        close_capa(baseline, "SIM-CAPA-999")


def test_all_twelve_gap_rules_are_exercised(baseline):
    planted = {r["rule_id"] for r in read_csv("data/fixtures/_expected_gaps.csv")}
    mutated = {values[0] for values in CREATE_ONE_GAP.values()}
    documented = {r[0] for r in baseline.execute("SELECT rule_id FROM gap_rule")}
    assert planted | mutated == documented and len(documented) == 12
