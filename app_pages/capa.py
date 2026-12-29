import sqlite3

import streamlit as st

from regintel360.capa import close_capa, open_gates
from regintel360.database import build_in_memory
from regintel360.lifecycle import plain
from regintel360.ui import badges, open_database, page_header, query, show_sources, status_strip, text_table

CAPA_ID = "SIM-CAPA-001"

page_header("CAPA", "One simulated corrective and preventive action case, from signal to closure decision. It says nothing "
            "about any real manufacturer.", "SIMULATED")
conn = open_database()

capa = query(conn, "SELECT * FROM capa WHERE capa_id = ?", (CAPA_ID,)).iloc[0]
blocked = open_gates(conn, CAPA_ID)
gates = query(conn, """SELECT gate_id, rule, tables_checked, blockers FROM v_capa_gate JOIN capa_gate USING (gate_id)
                       WHERE capa_id = ? ORDER BY gate_id""", (CAPA_ID,))
closed = capa["status"] == "CLOSED_SIMULATED"

st.subheader(f"{CAPA_ID}: {capa['title']}")
done = conn.execute("SELECT SUM(status = 'COMPLETED_SIMULATED'), COUNT(*) FROM capa_action WHERE capa_id = ?", (CAPA_ID,)).fetchone()
status_strip("capa", ("Status", plain(capa["status"])), ("Root cause", plain(capa["root_cause_status"])),
             ("Actions completed", f"{done[0]} of {done[1]}"), ("Gates blocked", f"{len(blocked)} of {len(gates)}"),
             ("Opened", capa["date_opened"]))
st.markdown("**Closure gates:** " + " ".join(
    f":{'red' if gate in blocked else 'green'}-badge[{gate} {'blocked' if gate in blocked else 'pass'}]" for gate in gates["gate_id"]))

case, investigation, actions, closure = st.tabs(["Case", "Investigation", "Actions and evidence", "Closure"])

with case:
    st.markdown(badges("SIMULATED"))
    st.markdown(f"**Problem:** {capa['problem_statement']}.  \n**Trigger:** {capa['trigger_rule']}.  \n**Scope:** {capa['scope']}.")
    st.markdown(f"**Root cause ({capa['root_cause_status'].lower()}, not confirmed):** {capa['root_cause']}.  \n"
                f"**Possible systemic cause:** {capa['systemic_cause']}.")
    st.markdown(f"**Owner:** {capa['owner_role']}  \n**Approver:** {capa['approver_role']} (must differ from the owner)")
    st.markdown("**Linked complaints**")
    text_table(query(conn, """SELECT c.* FROM link_capa_complaint JOIN complaint c USING (complaint_id)
                              WHERE capa_id = ? ORDER BY complaint_id""", (CAPA_ID,)),
               chips=("investigation_status", "reporting_decision"),
               complaint_id="Complaint", date_received="Received", description="Description", risk_id="Risk",
               investigation_status="Investigation", reporting_decision="Reporting decision")
    st.markdown("**Linked nonconformances**")
    text_table(query(conn, """SELECT n.* FROM link_capa_ncr JOIN nonconformance n USING (ncr_id)
                              WHERE capa_id = ? ORDER BY ncr_id""", (CAPA_ID,)),
               chips=("disposition", "status"), ncr_id="Nonconformance", description="Description", disposition="Disposition", status="Status")
    st.markdown("**Linked risks:** these must be reviewed before closure")
    text_table(query(conn, """
        SELECT l.risk_id, s.title, now.level AS interim, after.level AS planned, after.status
        FROM link_capa_risk l JOIN risk_scenario s USING (risk_id)
        LEFT JOIN risk_revision now ON now.risk_id = l.risk_id AND now.status = 'CURRENT'
        LEFT JOIN risk_revision after ON after.risk_id = l.risk_id AND after.revision_type = 'POST_CAPA_TARGET'
        WHERE l.capa_id = ? ORDER BY l.risk_id""", (CAPA_ID,)),
        chips=("interim", "planned", "status"), risk_id="Risk", title="Scenario", interim="Level now (interim)", planned="Level after CAPA (planned)",
        status="Approval of the planned level")
    st.markdown("**Regulatory basis**")
    show_sources(conn, ["capa"], CAPA_ID)

with investigation:
    st.markdown(badges("SIMULATED"))
    st.write("No hypothesis is confirmed. No physical device exists, so no test or examination was performed.")
    st.markdown("**Hypotheses**")
    text_table(query(conn, "SELECT * FROM capa_hypothesis WHERE capa_id = ?", (CAPA_ID,)),
               chips=("category", "standing"), hyp_id="ID", hypothesis="Hypothesis", category="Category", standing="Standing", basis="Basis",
               needed_to_resolve="Needed to resolve it")
    st.markdown("**Investigation steps**")
    text_table(query(conn, "SELECT * FROM capa_investigation WHERE capa_id = ?", (CAPA_ID,)),
               chips=("finding_type",), inv_id="ID", step="Step", method="Method", finding_type="Type of finding", finding="Finding")

with actions:
    st.markdown(badges("SIMULATED"))
    st.markdown("**Actions**")
    text_table(query(conn, "SELECT * FROM capa_action WHERE capa_id = ?", (CAPA_ID,)),
               chips=("action_type", "status"), action_id="ID", action_type="Type", description="Action", status="Status", due_date="Due",
               required_evidence="Evidence needed")
    st.markdown("**Effectiveness checks**")
    text_table(query(conn, "SELECT * FROM effectiveness_check WHERE capa_id = ?", (CAPA_ID,)),
               chips=("result_status",), eff_id="ID", objective="Objective", criterion="Criterion", minimum_basis="Minimum basis", timing="Timing",
               result_status="Result")
    st.markdown("**Evidence**")
    text_table(query(conn, "SELECT * FROM evidence_item"), chips=("evidence_status",), evidence_id="ID", action_id="Action", eff_id="Effectiveness check",
               title="Evidence", evidence_status="Status")

with closure:
    st.markdown(badges("SIMULATED", "PROJECT_ASSUMPTION"))
    if closed:
        st.info("This record is closed and read-only.")
    elif blocked:
        st.warning(f"Closure is blocked by {', '.join(blocked)}. This is intended: the evidence they need does not exist.",
                   icon=":material/lock:")
    st.button("Close this CAPA", disabled=True, help="Blocked by the gates below. The app also opens the baseline read-only.")
    gates["result"] = ["Blocked" if number else "Pass" for number in gates["blockers"]]
    text_table(gates, chips=("result",), gate_id="Gate", rule="Condition", tables_checked="Tables checked", blockers="Records blocking",
               result="Result")

    st.markdown("**See the database refuse**")
    st.write("The button above is only a convenience. The database makes the decision. This sends the closing update to a "
             "temporary copy in memory.")
    if st.button("Try to close a temporary copy"):
        copy = build_in_memory()
        try:
            close_capa(copy, CAPA_ID)
            st.error("The copy was closed. This is a defect.")
        except sqlite3.IntegrityError as error:
            st.success(f"Refused by the database: {error}", icon=":material/shield_lock:")
        finally:
            copy.close()
