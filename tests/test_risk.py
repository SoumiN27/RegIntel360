"""Risk rules R-02 to R-09. All scores are provisional project assumptions."""

import pytest

from regintel360 import risk_rules
from regintel360.risk_rules import risk_differences


def test_python_recalculation_matches_register_fmea_and_revisions(baseline):
    assert risk_differences(baseline) == []


@pytest.mark.parametrize("change, record_id", [
    ("UPDATE risk_scenario SET priority = 'LOW' WHERE risk_id = 'SIM-RSK-001'", "SIM-RSK-001 priority"),
    ("UPDATE risk_scenario SET benefit_risk_status = 'NOT_REQUIRED_BY_PROJECT_RULE' WHERE risk_id = 'SIM-RSK-008'",
     "SIM-RSK-008 benefit_risk_status"),
    ("UPDATE fmea_line SET action_priority = 'LOW' WHERE fmea_id = 'SIM-FMEA-001'", "SIM-FMEA-001 action_priority"),
    ("UPDATE fmea_line SET severity = 1 WHERE fmea_id = 'SIM-FMEA-001'", "SIM-FMEA-001 severity"),
    ("UPDATE risk_revision SET level = 'ACCEPTABLE' WHERE revision_id = 'SIM-RRV-001-2'", "SIM-RRV-001-2 level"),
    ("UPDATE risk_revision SET p1 = 3 WHERE revision_id = 'SIM-RRV-002-2'", "SIM-RRV-002-2 p1"),
])
def test_recalculation_detects_changes_the_sql_view_does_not_cover(baseline, change, record_id):
    baseline.execute(change)
    assert baseline.execute("SELECT SUM(matches) FROM v_risk_check").fetchone()[0] == 16
    assert any(d.startswith(record_id) for d in risk_differences(baseline))


@pytest.mark.parametrize("p1, shift, expected", [(5, 0, 5), (5, 2, 3), (1, 2, 1)])
def test_r02_probability_of_harm(p1, shift, expected):
    assert risk_rules.probability_of_harm(p1, shift) == expected


@pytest.mark.parametrize("severity, level, expected", [
    (3, "UNACCEPTABLE", "HIGH"), (4, "REDUCE_FURTHER", "HIGH"), (3, "REDUCE_FURTHER", "MEDIUM"), (5, "ACCEPTABLE", "LOW")])
def test_r04_priority(severity, level, expected):
    assert risk_rules.risk_priority(severity, level) == expected


@pytest.mark.parametrize("p1, credits, expected", [(5, [2, 1, 0], 2), (5, [2, 2], 2), (3, [2, 2], 1), (4, [], 4)])
def test_r05_target_p1_caps_credit_at_three(p1, credits, expected):
    assert risk_rules.target_p1(p1, credits) == expected


def test_r05_information_for_safety_has_no_credit(baseline):
    credits = baseline.execute("""SELECT DISTINCT p1_credit FROM link_risk_control JOIN risk_control USING (control_id)
                                  WHERE control_type = 'INFORMATION_FOR_SAFETY'""").fetchall()
    assert [row[0] for row in credits] == [0]


def test_r06_no_residual_risk_is_claimed_as_demonstrated(baseline):
    statuses = baseline.execute("SELECT DISTINCT residual_status FROM risk_scenario").fetchall()
    assert [row[0] for row in statuses] == ["TARGET_NOT_DEMONSTRATED"]


@pytest.mark.parametrize("s, o, d, expected", [
    (4, 3, 1, "HIGH"), (4, 1, 4, "HIGH"), (4, 2, 3, "MEDIUM"), (3, 3, 1, "MEDIUM"), (3, 2, 5, "LOW"), (2, 5, 5, "LOW")])
def test_r07_fmea_priority(s, o, d, expected):
    assert risk_rules.fmea_priority(s, o, d) == expected


def test_rpn_does_not_set_the_order(baseline):
    rows = {r["fmea_id"]: (r["rpn_reference"], r["action_priority"]) for r in baseline.execute("SELECT * FROM fmea_line")}
    assert rows["SIM-FMEA-011"] == (20, "HIGH")
    assert rows["SIM-FMEA-006"] == (30, "MEDIUM")


def test_matrix_covers_25_cells_and_never_improves_as_risk_rises(baseline):
    order = ["ACCEPTABLE", "REDUCE_FURTHER", "UNACCEPTABLE"]
    matrix = {(r["severity"], r["probability"]): order.index(r["level"]) for r in baseline.execute("SELECT * FROM risk_matrix")}
    assert len(matrix) == 25
    for (s, p), level in matrix.items():
        assert level <= matrix.get((s + 1, p), 2) and level <= matrix.get((s, p + 1), 2)


@pytest.mark.parametrize("risk_id, p1_without_shield_credit", [("SIM-RSK-001", 5), ("SIM-RSK-003", 4)])
def test_r09_interim_revision_removes_the_questioned_credit(baseline, risk_id, p1_without_shield_credit):
    p1 = baseline.execute("""SELECT p1 FROM risk_revision WHERE risk_id = ? AND revision_type = 'INTERIM_AFTER_SIGNAL'
                             AND status = 'CURRENT'""", (risk_id,)).fetchone()[0]
    assert p1 == p1_without_shield_credit
