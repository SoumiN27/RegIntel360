import pandas as pd
import streamlit as st

from regintel360.openfda import read_snapshot
from regintel360.ui import (
    badges, claims, claims_table, data_table, open_database, page_header, query, section, status_strip, text_table)

page_header("Evidence", "Every regulatory statement in this project, with its source, section, date and verification status.",
            "PUBLIC_EVIDENCE")
conn = open_database()

found = claims(conn)
status_strip("evidence", ("Claims", len(found)), ("Not confirmed", int((found["status"] == "Not confirmed").sum())),
             ("Supported in AI-assisted check", f"{int((found['ai_result'] == 'SUPPORTED').sum())} of {len(found)}"),
             ("Confirmed by the owner", f"{int((found['confirmed_by_me'] == 'Yes').sum())} of {len(found)}"))

claims_tab, recalls_tab, issues_tab, tasks_tab = st.tabs(["Claims", "Recalls", "Issues", "Owner's reading tasks"])

with claims_tab:
    st.markdown(badges("PUBLIC_EVIDENCE"))
    left, middle, right = st.columns(3)
    markets = left.multiselect("Market", sorted(found["jurisdiction"].unique()), placeholder="All markets")
    statuses = middle.multiselect("Status", sorted(found["status"].unique()), placeholder="All statuses")
    text = right.text_input("Search the text", placeholder="For example eSTAR")
    shown = found
    if markets:
        shown = shown[shown["jurisdiction"].isin(markets)]
    if statuses:
        shown = shown[shown["status"].isin(statuses)]
    if text:
        shown = shown[shown["regulatory_claim"].str.contains(text, case=False, regex=False)]
    st.write(f"{len(shown)} of {len(found)} claims")
    claims_table(shown)
    st.caption("Three separate checks. Confirmed means confirmed by the project owner. Status is the project record. "
               "The AI-assisted check is a second reading of the source by an AI tool. Only the owner's own reading counts as "
               "confirmation. None of them changes the others. Scroll the table sideways for the market and topic.")

    if not shown.empty:
        claim_id = st.selectbox("Read one claim", shown["claim_id"])
        claim = shown[shown["claim_id"] == claim_id].iloc[0]
        with st.container(border=True):
            st.markdown(f"**{claim_id}** ({claim['jurisdiction']}, {claim['topic']})")
            st.write(claim["regulatory_claim"])
            if claim["status"] == "Not confirmed":
                st.warning("Not confirmed. Only a secondary source is recorded, so no project record may rely on this claim.")
            st.markdown(f"- **Source:** [{claim['source_title']}]({claim['official_source_url']}), {claim['exact_section_or_page']}\n"
                        f"- **Version:** {claim['document_version']}\n- **Legal status:** {claim['legal_status']}\n"
                        f"- **Status:** {claim['status']} (`{claim['verification_status']}`), checked {claim['date_checked']}\n"
                        f"- **Confirmed by the owner:** {claim['confirmed_by_me']}\n"
                        f"- **AI-assisted check:** {claim['ai_check']}, {claim['ai_date']}, "
                        f"[{claim['passage']}](<{claim['source_read']}>). {claim['ai_note']}")
            if claim["notes"]:
                st.markdown(f"**Note:** {claim['notes']}")

with recalls_tab:
    st.markdown(badges("PUBLIC_EVIDENCE"))
    st.write("Two public recall records, as published by FDA. The cause shown is FDA's own category. This project infers "
             "nothing about the firm's root cause, its CAPA or whether that CAPA worked.")
    recalls = query(conn, "SELECT r.*, e.official_source_url FROM public_recall r JOIN evidence_claim e USING (claim_id)")
    for recall in recalls.to_dict("records"):
        with st.container(border=True):
            st.markdown(f"**[{recall['recall_number']}]({recall['official_source_url']})**, {recall['recall_class']} "
                        f"(event {recall['event_id']}, claim {recall['claim_id']})")
            left, right = st.columns(2)
            left.markdown(f"**Started by the firm:** {recall['firm_initiated']}  \n**Posted by FDA:** {recall['fda_posted']}  \n"
                          f"**FDA-determined cause:** {recall['fda_determined_cause']}")
            right.markdown(f"**Quantity:** {recall['quantity_units']:,} units  \n**510(k):** {recall['k_number']}  \n"
                           f"**Lot:** {recall['lot']}")
    files = pd.DataFrame(read_snapshot()["info"]["responses"])
    with st.expander("Saved copies from openFDA"):
        data_table(files[files["file"].str.startswith("recall_")], file="File", retrieved_at_utc="Retrieved (UTC)",
                   sha256="SHA-256", query_url="Query")
        st.caption("The contact field was removed from both saved copies.")
    section("How public records informed the scenario", "SIMULATED",
            "The recalls gave the theme of the exercise. The only relation allowed is INFORMED_BY.")
    text_table(query(conn, "SELECT * FROM public_sim_link"), link_id="Link", claim_id="Public claim", relation="Relation",
               statement="Reason")

with issues_tab:
    st.markdown(badges("PROJECT_ASSUMPTION"))
    issues = query(conn, "SELECT * FROM issue")
    status = st.segmented_control("Show", ["All", *sorted(issues["status"].unique())], default="All", required=True)
    text_table(issues if status == "All" else issues[issues["status"] == status],
               chips=("status",), issue_id="Issue", type="Type", issue="Description", effect="Effect", action="Action", status="Status")

with tasks_tab:
    st.markdown(badges("PROJECT_ASSUMPTION"))
    st.write("The project owner has to read these sources personally. An AI-assisted check does not complete a task.")
    text_table(query(conn, "SELECT * FROM verification_task ORDER BY \"order\""), chips=("done",), order="No.", read_this="Read",
               confirm_that="Confirm that", minutes="Minutes", done="Done")
