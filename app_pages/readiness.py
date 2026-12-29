import streamlit as st

from regintel360.ui import badges, open_database, page_header, query, section, show_sources, status_strip, text_table

page_header("Readiness and QMS", "What a submission file would need, and how project records relate to quality processes. "
            "Nothing here is complete, and no submission exists.", "SIMULATED", "PROJECT_ASSUMPTION")
conn = open_database()

items = query(conn, "SELECT * FROM readiness_item JOIN readiness_overlay USING (item_id) ORDER BY item_id")
status = items["phase3_status"].value_counts()
status_strip("readiness", ("Checklist items", len(items)), *[(label, int(status[name])) for name, label in {
    "SIMULATED_DRAFT_EXISTS": "Simulated draft exists", "SIMULATED_INPUT_DEFINED": "Simulated input defined",
    "PROPOSED_NOT_PERFORMED": "Not performed", "NOT_STARTED": "Not started",
    "CANNOT_BE_SIMULATED_COMPLETE": "Cannot be simulated"}.items()])

section("Submission checklist", "SIMULATED", "The Phase 2 status is kept as it was. The Phase 3 status shows what the project has since added.")
market = st.segmented_control("Market", ["All markets", *items["jurisdiction"].unique()], default="All markets",
                              format_func=lambda name: "Shared items" if name == "All" else name, required=True)
shown = items if market == "All markets" else items[items["jurisdiction"] == market]
text_table(shown, chips=("simulated_status", "phase3_status"), item_id="Item", jurisdiction="Market", item="What is needed", basis="Basis",
           simulated_status="Phase 2 status", phase3_status="Phase 3 status", artefacts="Project records")
st.caption("There is no COMPLETE status. The database rejects it.")
with st.expander("Public claims behind the checklist"):
    show_sources(conn, ["readiness_item", "readiness_overlay"])

section("Quality processes", "PROJECT_ASSUMPTION",
        "Clause numbers are pointers for study. Entries marked Confirm or Not checked are still open. No ISO text is reproduced.")
text_table(query(conn, """
    SELECT p.*, (SELECT group_concat(table_name, ', ') FROM qms_link WHERE process_id = p.process_id) AS tables
    FROM qms_process p ORDER BY p.process_id"""),
    process_id="ID", process="Process", iso_13485_2016_clause="ISO 13485:2016 clause", us_qmsr_or_cfr="US",
    eu_mdr="EU", india_fifth_schedule="India, Fifth Schedule", clause_check="Clause check", tables="Project tables")

st.subheader("What this project does not have")
st.markdown(badges("PROJECT_ASSUMPTION"))
st.write("There are no logins, electronic signatures or audit trail, and no software validation. A real quality system needs them.")
