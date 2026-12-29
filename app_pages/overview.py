import streamlit as st

from regintel360.manifest import baseline_version, read_manifest
from regintel360.ui import (
    badges, lifecycle_strip, open_database, page_header, query, section, show_sources, status_strip, text_table)

page_header("RegIntel 360", "Regulatory and quality file for one fictional peripheral IV catheter, from public requirements "
            "to risk, design controls, complaints and CAPA.", "PUBLIC_EVIDENCE", "SIMULATED", "PROJECT_ASSUMPTION")
conn = open_database()


def count(sql: str) -> int:
    return conn.execute(sql).fetchone()[0]


claims = count("SELECT COUNT(*) FROM evidence_claim")
confirmed = count("SELECT COUNT(*) FROM evidence_claim WHERE confirmed_by_me = 'Yes'")
gates = count("SELECT COUNT(*) FROM v_capa_gate")
blocked = count("SELECT COUNT(*) FROM v_capa_gate WHERE blockers > 0")
status_strip("overview",
             ("Public claims", claims),
             ("Confirmed by owner", f"{confirmed} of {claims}"),
             ("High-priority risks", f"{count("SELECT COUNT(*) FROM risk_scenario WHERE priority = 'HIGH'")} of "
                                     f"{count('SELECT COUNT(*) FROM risk_scenario')}"),
             ("Traceability gaps", count("SELECT COUNT(*) FROM v_trace_gap")),
             ("CAPA gates blocked", f"{blocked} of {gates}"),
             ("Open issues", count("SELECT COUNT(*) FROM issue WHERE status = 'Open'")))

section("How one field signal moves through the file", "SIMULATED")
signal = conn.execute("SELECT * FROM v_signal WHERE max_in_90_days >= 3 OR alleged_injuries > 0").fetchone()
raised = count("SELECT COUNT(*) FROM risk_revision WHERE status = 'CURRENT'")
lifecycle_strip([
    ("postmarket?tab=complaints", "Post-market signal", f"{signal['total']} complaints",
     f"Same problem ({signal['problem_code'].replace('_', ' ').lower()}) within 90 days, {signal['alleged_injuries']} alleged injury"),
    ("risk", "Risk assessment", f"{raised} risks revised", "Credit for the questioned shield controls is suspended"),
    ("traceability", "Design controls", f"{count('SELECT COUNT(*) FROM design_input')} design inputs",
     "Each one linked to a need, an output and a test"),
    ("traceability", "Verification", f"{count("SELECT COUNT(*) FROM verification_activity WHERE result_status <> 'NOT_PERFORMED'")} of "
     f"{count('SELECT COUNT(*) FROM verification_activity')} performed", "Planned only. No physical device exists"),
    ("capa", "CAPA", f"{blocked} of {gates} blocked", "The database refuses closure without evidence"),
    ("risk", "Risk file update",
     f"{count("SELECT COUNT(*) FROM risk_revision WHERE status = 'APPROVED_SIMULATED'")} of {raised} approved",
     "Lower levels are proposed, not accepted"),
])
st.html('<p class="loop">&#8635; An accepted CAPA would restore the control credits in the risk file. New complaints start the '
        'cycle again. Select a step to open its page.</p>')

left, right = st.columns([3, 2], gap="large")
with left:
    st.subheader("What the labels mean")
    for data_class in ("PUBLIC_EVIDENCE", "SIMULATED", "PROJECT_ASSUMPTION"):
        row = query(conn, "SELECT meaning, examples FROM data_provenance WHERE data_class = ?", (data_class,)).iloc[0]
        st.markdown(f"{badges(data_class)}  \n{row['meaning']}. For example: {row['examples']}.")
with right:
    st.subheader("What this project does not show")
    st.markdown("- No device exists, and nothing was tested on one.\n"
                "- Risk scores are project-defined assumptions.\n"
                "- Acceptance limits are still to be defined.\n"
                f"- The owner has confirmed {confirmed} of {claims} public claims.")

section("Device profile", "PROJECT_ASSUMPTION")
text_table(query(conn, "SELECT * FROM device_profile"), field_id="ID", field="Field", frozen_value="Value",
           basis_or_rationale="Reason", linked_claims="Claims")
with st.expander("Public claims behind the profile"):
    show_sources(conn, ["device_profile"])
st.caption(f"All numbers are counted live from a database built from {len(read_manifest())} controlled files "
           f"(baseline v{baseline_version()}) after a hash check.")
