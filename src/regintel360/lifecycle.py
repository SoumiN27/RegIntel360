"""Follow one risk through the file: complaint, risk, control, design, verification, CAPA, risk update."""

import sqlite3
from typing import NamedTuple

from regintel360.capa import open_gates
from regintel360.risk_rules import QUESTIONED_CONTROLS


class Stage(NamedTuple):
    name: str
    question: str
    records: list[tuple[str, str, str]]  # (record ID, description, state)


def plain(code: str) -> str:
    """Turn a stored code into words: REDUCE_FURTHER becomes 'Reduce further'."""
    if not code.isupper():
        return code
    words = code.removesuffix("_SIMULATED").replace("_", " ").capitalize().replace("capa", "CAPA")
    return f"{words} (simulated)" if code.endswith("_SIMULATED") else words


def risk_thread(conn: sqlite3.Connection, risk_id: str) -> list[Stage]:
    """Return every stage for one risk. A stage without records stays in the list, so a gap is visible."""
    def rows(sql: str) -> list[sqlite3.Row]:
        return conn.execute(sql, (risk_id,)).fetchall()

    risk = rows("SELECT * FROM risk_scenario WHERE risk_id = ?")[0]
    revisions = {r["revision_type"]: r for r in rows("SELECT * FROM risk_revision WHERE risk_id = ?")}
    interim, planned = revisions.get("INTERIM_AFTER_SIGNAL"), revisions.get("POST_CAPA_TARGET")
    level = f"{plain(risk['level_initial'])} before controls"
    if interim:
        level = f"{plain(interim['level'])} (interim)"

    return [
        Stage("Post-market signal", "What was reported?", [
            (r["complaint_id"], r["description"], f"Decision: {plain(r['reporting_decision']).lower()}")
            for r in rows("SELECT * FROM complaint WHERE risk_id = ? ORDER BY complaint_id")]),
        Stage("Risk assessment", "What could go wrong?", [
            (risk_id, f"{risk['title']}. Harm: {risk['harm'].lower()}", level)]),
        Stage("Risk controls", "What should prevent it?", [
            (r["control_id"], r["description"],
             "Credit suspended" if r["control_id"] in QUESTIONED_CONTROLS else plain(r["status"]))
            for r in rows("""SELECT c.* FROM link_risk_control JOIN risk_control c USING (control_id)
                             WHERE risk_id = ? ORDER BY control_id""")]),
        Stage("Design inputs", "What must the design do?", [
            (r["di_id"], r["requirement"], "Limit to be defined" if r["criterion_status"] == "TO_BE_DEFINED" else "")
            for r in rows("""SELECT DISTINCT d.* FROM link_risk_control JOIN link_control_input USING (control_id)
                             JOIN design_input d USING (di_id) WHERE risk_id = ? ORDER BY di_id""")]),
        Stage("Verification", "How would it be shown?", [
            (r["ver_id"], r["title"], plain(r["result_status"]))
            for r in rows("""SELECT DISTINCT v.* FROM link_risk_control JOIN link_control_verification USING (control_id)
                             JOIN verification_activity v USING (ver_id) WHERE risk_id = ? ORDER BY ver_id""")]),
        Stage("CAPA", "What is being corrected?", [
            (r["capa_id"], r["title"], f"{len(open_gates(conn, r['capa_id']))} gates blocked")
            for r in rows("SELECT c.* FROM link_capa_risk JOIN capa c USING (capa_id) WHERE risk_id = ?")]),
        Stage("Risk file update", "What changes after the CAPA?", [
            (planned["revision_id"], f"Planned level: {plain(planned['level']).lower()}. {planned['reason']}",
             plain(planned["status"]))] if planned else []),
    ]
