import streamlit as st

from regintel360.lifecycle import risk_thread
from regintel360.ui import badges, open_database, page_header, query, section, show_thread, status_strip, text_table

page_header("Traceability", "Links from user need to design input, output, risk control, verification and validation. "
            "Every activity is planned only. None has been performed.", "SIMULATED", "PROJECT_ASSUMPTION")

conn = open_database()
section("Follow one risk through the file", "SIMULATED")
titles = dict(conn.execute("SELECT risk_id, title FROM risk_scenario ORDER BY risk_id").fetchall())
risk_id = st.selectbox("Risk", list(titles), format_func=lambda key: f"{key}: {titles[key]}")
show_thread(risk_thread(conn, risk_id))

st.subheader("Gap check")
st.markdown(badges("SIMULATED"))
test_mode = st.toggle("Gap-test mode", help="Builds a separate database in memory with five planted errors. "
                      "The baseline is not touched.")
conn = open_database(test_mode)
if test_mode:
    st.error("TEST MODE: everything below shows planted test records (SIM-TST-). They are not part of the baseline.",
             icon=":material/science:")

gaps = query(conn, """
    SELECT g.rule_id, r.rule, r.severity, g.record_table, g.record_id
    FROM v_trace_gap g JOIN gap_rule r USING (rule_id) ORDER BY g.rule_id""")
rules = query(conn, "SELECT * FROM gap_rule ORDER BY rule_id")
status_strip("gaps", ("Rules checked", len(rules)), ("Gaps found", len(gaps)), ("Expected", "5 planted" if test_mode else "0"))
if gaps.empty:
    st.success("No gaps. This shows that the links exist, not that any design is proven.", icon=":material/check:")
else:
    text_table(gaps, chips=("severity",), rule_id="Rule", rule="Problem", severity="Severity", record_table="Table", record_id="Record")
with st.expander("The 12 rules"):
    st.markdown(badges("PROJECT_ASSUMPTION"))
    text_table(rules, chips=("severity",), rule_id="Rule", rule="Problem it looks for", severity="Severity")

section("Trace matrix", "SIMULATED", "One row for each design input.")
matrix = query(conn, """
    SELECT d.di_id, d.requirement, d.std_id, d.criterion_status, d.data_class,
        (SELECT group_concat(un_id, ', ') FROM link_need_input WHERE di_id = d.di_id) AS needs,
        (SELECT group_concat(do_id, ', ') FROM link_input_output WHERE di_id = d.di_id) AS outputs,
        (SELECT group_concat(control_id, ', ') FROM link_control_input WHERE di_id = d.di_id) AS controls,
        (SELECT group_concat(DISTINCT risk_id) FROM link_control_input JOIN link_risk_control USING (control_id)
            WHERE di_id = d.di_id) AS risks,
        (SELECT group_concat(ver_id, ', ') FROM link_input_verification WHERE di_id = d.di_id) AS verification,
        (SELECT group_concat(DISTINCT val_id) FROM link_need_input JOIN link_need_validation USING (un_id)
            WHERE di_id = d.di_id) AS validation
    FROM design_input d ORDER BY d.di_id""")
search = st.text_input("Find a record", placeholder="For example SIM-RSK-001 or shield")
if search:
    matrix = matrix[matrix.apply(lambda row: search.lower() in " ".join(map(str, row)).lower(), axis=1)]
for column in ("risks", "validation"):
    matrix[column] = matrix[column].str.replace(",", ", ")
text_table(matrix, chips=("criterion_status",), di_id="Design input", requirement="Requirement", needs="User need", outputs="Design output",
           controls="Risk control", risks="Risk", verification="Verification", validation="Validation (through the need)",
           criterion_status="Acceptance limit")

section("Records behind the IDs", "SIMULATED")
kinds = {
    "User needs": ("user_need", {"un_id": "ID", "need": "Need"}),
    "Design inputs": ("design_input", {"di_id": "ID", "requirement": "Requirement", "std_id": "Standard",
                                       "criterion_source": "Where the limit will come from",
                                       "criterion_status": "Acceptance limit"}),
    "Design outputs": ("design_output", {"do_id": "ID", "title": "Title", "status": "Status"}),
    "Verification": ("verification_activity", {"ver_id": "ID", "title": "Activity", "method": "Method",
                                               "result_status": "Result"}),
    "Validation": ("validation_activity", {"val_id": "ID", "title": "Activity", "result_status": "Result",
                                           "data_class": "Data class"}),
}
for tab, (table, names) in zip(st.tabs(list(kinds)), kinds.values()):
    with tab:
        frame = query(conn, f"SELECT * FROM {table}")
        text_table(frame, chips=tuple(c for c in ("criterion_status", "status", "result_status") if c in frame), **names)
