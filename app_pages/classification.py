import streamlit as st

from regintel360.ui import badges, open_database, page_header, query, section, show_sources, text_table

page_header("Classification", "How the fictional device would be classified in three markets, and what remains uncertain. "
            "These are project conclusions, not decisions by any authority.", "PROJECT_ASSUMPTION", "PUBLIC_EVIDENCE")
conn = open_database()

pathway = query(conn, "SELECT * FROM class_pathway")
outcome = pathway[pathway["row_id"] == "CP-01"].iloc[0]
basis = pathway[pathway["row_id"] == "CP-02"].iloc[0]
with st.container(border=True, key="strip-classification"):
    for column, market, key in zip(st.columns(3), ("United States", "European Union", "India"), ("us_fda", "eu_mdr", "india_cdsco")):
        column.metric(market, outcome[key])
        column.caption(basis[key])

section("EU decision steps", "PROJECT_ASSUMPTION")
steps = query(conn, "SELECT * FROM eu_class_decision ORDER BY step")
text_table(steps[steps["step"] <= 7], step="Step", question="Question", finding_for_ri360_pivc="Finding for RI360-PIVC",
           result="Result", source="Source", linked_claims="Claims")

st.subheader("What remains uncertain")
st.markdown(badges("PROJECT_ASSUMPTION"))
for step in steps[steps["step"] >= 8].to_dict("records"):
    st.warning(f"**{step['question']}** {step['finding_for_ri360_pivc']}. ({step['source']}; {step['linked_claims']})")

section("Three markets side by side", "PROJECT_ASSUMPTION")
text_table(pathway, chips=("status",), aspect="Aspect", us_fda="US (FDA)", eu_mdr="EU (MDR)", india_cdsco="India (CDSCO)",
           requirement_type="Type", linked_claims="Claims", status="Status")
st.caption("Verified means that the source was read during the project. It does not mean confirmed by the project owner.")

st.subheader("Public claims behind this page")
show_sources(conn, ["class_pathway", "eu_class_decision", "device_profile"])

with st.expander("Standards considered"):
    st.markdown(badges("PROJECT_ASSUMPTION"))
    st.write("Titles and project notes only. No standard text is reproduced.")
    text_table(query(conn, "SELECT * FROM standard"), std_id="ID", standard="Standard", subject_in_own_words="Subject",
               us_status="US status", eu_status="EU status", applicability_to_ri360_pivc="Applies?", open_check="Open check")
with st.expander("Comparison devices (deferred, only partly checked)"):
    st.markdown(badges("PROJECT_ASSUMPTION"))
    text_table(query(conn, "SELECT * FROM comparator"), device="Device", jurisdiction="Market",
               provisional_class="Provisional class", basis="Basis", status="Status", open_point="Open point")
