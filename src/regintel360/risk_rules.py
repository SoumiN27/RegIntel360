"""Independent Python version of the project-defined risk rules (R-02 to R-09).

Every scale, score and threshold is a provisional project assumption. None comes
from ISO 14971, a regulation or test data. The same rules exist in SQL
(v_risk_check), so the stored values are checked by two separate calculations.
"""

import sqlite3

MAX_TOTAL_CREDIT = 3
QUESTIONED_CONTROLS = ("SIM-CTL-001", "SIM-CTL-002")  # R-09: shield controls questioned by the simulated signal


def probability_of_harm(p1: int, shift: int) -> int:
    """R-02: probability of harm from P1 and the P2 shift."""
    return max(1, p1 - shift)


def target_p1(p1_initial: int, credits: list[int]) -> int:
    """R-05: P1 after the assumed control credits, which are capped in total."""
    return max(1, p1_initial - min(MAX_TOTAL_CREDIT, sum(credits)))


def risk_priority(severity: int, level: str) -> str:
    """R-04: work priority from severity and risk level."""
    if level == "UNACCEPTABLE" or (severity >= 4 and level == "REDUCE_FURTHER"):
        return "HIGH"
    return "MEDIUM" if level == "REDUCE_FURTHER" else "LOW"


def benefit_risk_status(target_level: str) -> str:
    """R-06: a target that is not ACCEPTABLE needs a benefit-risk analysis."""
    return "NOT_REQUIRED_BY_PROJECT_RULE" if target_level == "ACCEPTABLE" else "REQUIRED_NOT_PERFORMED"


def fmea_priority(severity: int, occurrence: int, detection: int) -> str:
    """R-07: FMEA action priority. RPN is deliberately not used."""
    if severity >= 4 and (occurrence >= 3 or detection >= 4):
        return "HIGH"
    if severity >= 4 or (severity == 3 and occurrence >= 3):
        return "MEDIUM"
    return "LOW"


def risk_differences(conn: sqlite3.Connection) -> list[str]:
    """Recalculate the register, FMEA and revisions; list every stored value that differs."""
    matrix = {(r["severity"], r["probability"]): r["level"] for r in conn.execute("SELECT * FROM risk_matrix")}
    shifts = {r["p2_class"]: r["shift"] for r in conn.execute("SELECT * FROM p2_level")}
    scenarios = {r["risk_id"]: r for r in conn.execute("SELECT * FROM risk_scenario")}
    differences = []

    def compare(record_id: str, stored: sqlite3.Row, expected: dict) -> None:
        for field, value in expected.items():
            if stored[field] != value:
                differences.append(f"{record_id} {field}: stored {stored[field]}, calculated {value}")

    for risk_id, r in scenarios.items():
        credits = [row[0] for row in conn.execute("SELECT p1_credit FROM link_risk_control WHERE risk_id = ?", (risk_id,))]
        shift, severity = shifts[r["p2_class"]], r["severity"]
        initial = probability_of_harm(r["p1_initial"], shift)
        p1 = target_p1(r["p1_initial"], credits)
        target = probability_of_harm(p1, shift)
        compare(risk_id, r, {
            "probability_initial": initial,
            "level_initial": matrix[severity, initial],
            "priority": risk_priority(severity, matrix[severity, initial]),
            "p1_target": p1,
            "probability_target": target,
            "level_target": matrix[severity, target],
            "benefit_risk_status": benefit_risk_status(matrix[severity, target]),
        })

    for f in conn.execute("SELECT * FROM fmea_line"):
        s, o, d = f["severity"], f["occurrence"], f["detection"]
        compare(f["fmea_id"], f, {
            "severity": scenarios[f["risk_id"]]["severity"],  # R-08: controls do not lower severity
            "action_priority": fmea_priority(s, o, d),
            "rpn_reference": s * o * d,
        })

    for v in conn.execute("SELECT * FROM risk_revision"):
        r = scenarios[v["risk_id"]]
        probability = probability_of_harm(v["p1"], shifts[r["p2_class"]])
        expected = {"probability": probability, "level": matrix[r["severity"], probability]}
        if v["revision_type"] == "INTERIM_AFTER_SIGNAL":  # R-09: credit of a questioned control does not count
            kept = [row["p1_credit"] for row in conn.execute("SELECT * FROM link_risk_control WHERE risk_id = ?", (r["risk_id"],))
                    if row["control_id"] not in QUESTIONED_CONTROLS]
            expected["p1"] = target_p1(r["p1_initial"], kept)
        else:
            expected["p1"] = r["p1_target"]
        compare(v["revision_id"], v, expected)

    return differences
