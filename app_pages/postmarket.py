import subprocess
import sys
from datetime import datetime, timezone

import altair as alt
import pandas as pd
import streamlit as st

from regintel360.manifest import PROJECT_ROOT
from regintel360.openfda import CONTROLLED_SNAPSHOT, counts, read_snapshot, reports_by_year
from regintel360.ui import BLUE, INK, TEAL, badges, data_table, open_database, page_header, query, status_strip, text_table

LOCAL_SNAPSHOTS = PROJECT_ROOT / "local_snapshots"

page_header("Post-market", "Public device reports and simulated complaints, kept apart. The public counts say nothing about "
            "RI360-PIVC, and the complaints say nothing about any real device.", "PUBLIC_EVIDENCE", "SIMULATED")
conn = open_database()
TABS = ["Public reports (openFDA)", "Simulated complaints"]
public, complaints_tab = st.tabs(TABS, default=TABS[1] if st.query_params.get("tab") == "complaints" else TABS[0])

with public:
    st.markdown(badges("PUBLIC_EVIDENCE"))
    folders = [CONTROLLED_SNAPSHOT] + sorted(path.parent for path in LOCAL_SNAPSHOTS.glob("*/snapshot.json"))
    folder = st.selectbox("Saved snapshot", folders, format_func=lambda path: path.name + (
        " (controlled baseline)" if path == CONTROLLED_SNAPSHOT else " (local, not controlled)"))
    snapshot = read_snapshot(folder)
    first = snapshot["info"]["responses"][0]
    st.write(f"Product code FOZ, reports received from 2021 to 2025. Retrieved {first['retrieved_at_utc'][:10]}. "
             f"openFDA last updated {first['source_last_updated']}. File hashes checked.")

    years = pd.DataFrame(reports_by_year(snapshot))
    problems = counts(snapshot["window_product_problems.json"])
    status_strip("openfda", ("Reports received, 2021 to 2025", f"{years['total_reports'].sum():,}"),
                 ("Reports received, all years", f"{sum(counts(snapshot['all_years_date_received.json']).values()):,}"),
                 ("Change in reports received, 2024 to 2025",
                  f"{years['total_reports'].iloc[-1] / years['total_reports'].iloc[-2] - 1:+.1%}"))

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("**Reports received each year**")
        base = alt.Chart(years).encode(
            x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("total_reports:Q", title="Reports received", axis=alt.Axis(tickCount=4)),
            tooltip=[alt.Tooltip("year:O", title="Year"), alt.Tooltip("total_reports:Q", title="Reports received", format=",")])
        st.altair_chart((base.mark_bar(size=34, color=TEAL, cornerRadiusEnd=4)
                         + base.mark_text(dy=-9, color=INK).encode(text=alt.Text("total_reports:Q", format=","))
                         ).properties(height=280))
    with right:
        st.markdown("**Share of each year's reports that name the problem**")
        share = years.melt("year", ["retraction_problem", "activation_problem"], "problem", "reports")
        share["share"] = share["reports"] / share["year"].map(years.set_index("year")["total_reports"])
        share["problem"] = share["problem"].map({"retraction_problem": "Retraction Problem",
                                                 "activation_problem": "Activation Problem"})
        base = alt.Chart(share).encode(
            x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
            y=alt.Y("share:Q", title="Share of reports received", axis=alt.Axis(format=".0%", tickCount=4)),
            color=alt.Color("problem:N", title=None, legend=alt.Legend(orient="top"),
                            scale=alt.Scale(domain=["Retraction Problem", "Activation Problem"], range=[TEAL, BLUE])),
            tooltip=[alt.Tooltip("year:O", title="Year"), alt.Tooltip("problem:N", title="Problem"),
                     alt.Tooltip("reports:Q", title="Reports received", format=","),
                     alt.Tooltip("share:Q", title="Share", format=".1%")])
        ends = base.transform_filter("datum.year == 2021 || datum.year == 2025")
        st.altair_chart((base.mark_line(strokeWidth=2) + base.mark_point(size=70, filled=True, opacity=1)
                         + ends.mark_text(dy=-12).encode(text=alt.Text("share:Q", format=".1%"), color=alt.value(INK))
                         ).properties(height=280))
    st.caption("A rising share can come from changes in reporting, coding or the products covered. It is not a failure rate. "
               "'Retraction Problem' may describe spring-retracting needles, a different mechanism from the RI360-PIVC shield.")

    st.markdown("**Most frequent product problems, 2021 to 2025**")
    names = query(conn, "SELECT product_problem FROM openfda_problem")["product_problem"]
    top = pd.DataFrame({"problem": names, "reports": [problems.get(name, 0) for name in names]})
    base = alt.Chart(top).encode(
        x=alt.X("reports:Q", title="Reports received that name the problem", axis=alt.Axis(tickCount=5)),
        y=alt.Y("problem:N", sort="-x", title=None, axis=alt.Axis(labelLimit=330)),
        tooltip=[alt.Tooltip("problem:N", title="Problem"), alt.Tooltip("reports:Q", title="Reports received", format=",")])
    st.altair_chart((base.mark_bar(size=16, color=TEAL, cornerRadiusEnd=4)
                     + base.mark_text(align="left", dx=5, color=INK).encode(text=alt.Text("reports:Q", format=","))
                     ).properties(height=360))
    st.caption("The 12 problem terms chosen in the baseline. One report can name several problems, so do not add these counts.")

    with st.expander("Figures and queries"):
        text_table(years, year="Year", total_reports="Reports received", malfunction="Malfunction", injury="Injury",
                   death="Death", other_or_blank="Other or blank", retraction_problem="Retraction Problem",
                   activation_problem="Activation Problem")
        files = pd.DataFrame(snapshot["info"]["responses"])
        data_table(files[~files["file"].str.startswith("recall_")], file="File", retrieved_at_utc="Retrieved (UTC)",
                   result_rows="Rows", sha256="SHA-256", query_url="Query")
        st.caption("The snapshot also holds two recall records. They are shown on the Evidence page only.")
    with st.expander("Limits of this data", expanded=True):
        limits = [*snapshot["info"]["limitations"],
                  "No signal threshold has been set for openFDA shares (method step 15), so no openFDA signal is declared."]
        st.markdown("\n".join(f"- {limit}" for limit in limits))

    if st.button("Download a new snapshot from openFDA", help="Needs internet. Saves a new local folder and never overwrites one."):
        target = LOCAL_SNAPSHOTS / f"openfda_{datetime.now(timezone.utc):%Y-%m-%dT%H%M%SZ}"
        with st.spinner("Downloading 16 responses"):
            run = subprocess.run([sys.executable, PROJECT_ROOT / "tools/fetch_openfda_snapshot.py", target],
                                 capture_output=True, text=True)
        if run.returncode == 0:
            st.success(f"Saved as {target.name}. Reload the page to select it. It is not part of the controlled baseline.")
        else:
            st.error("The download failed. The saved snapshots are unchanged.")

with complaints_tab:
    st.markdown(badges("SIMULATED"))
    st.markdown("**Signal rule SR-01:** three or more complaints with the same problem code in 90 days, or any alleged injury. "
                "This is a teaching rule, not a validated statistical method.")
    signal = query(conn, "SELECT * FROM v_signal ORDER BY max_in_90_days DESC, problem_code")
    signal["result"] = ["Signal" if n >= 3 or injuries else "No signal"
                        for n, injuries in zip(signal["max_in_90_days"], signal["alleged_injuries"])]
    text_table(signal, chips=("problem_code", "result"), problem_code="Problem code", total="Complaints", max_in_90_days="Most in 90 days",
               alleged_injuries="Alleged injuries", result="Result")

    st.markdown("**Complaint records**")
    records = query(conn, "SELECT * FROM complaint ORDER BY date_received")
    text_table(records, chips=("problem_code", "injury_alleged", "investigation_status", "reporting_decision"), complaint_id="Complaint",
               date_received="Received", description="Description", problem_code="Problem code", injury_alleged="Injury alleged",
               risk_id="Risk", investigation_status="Investigation", reporting_decision="Reporting decision")
    with st.expander("Reporting rationale and dates"):
        text_table(records, complaint_id="Complaint", lot="Lot", reporting_rationale="Rationale", us_30_day_date="US 30-day date",
                   eu_15_day_date="EU 15-day date", india_15_day_date="India 15-day date", data_class="Data class")
    late = query(conn, """
        SELECT c.complaint_id, c.date_received, c.eu_15_day_date, k.date_opened FROM complaint c CROSS JOIN capa k
        WHERE c.reporting_decision = 'PENDING' AND c.eu_15_day_date < k.date_opened ORDER BY c.complaint_id""")
    st.warning(f"**A deliberate weak point in the scenario (issue I-23).** {' and '.join(late['complaint_id'])} had passed their "
               f"15-day dates when the CAPA opened on {late['date_opened'].iloc[0]}, and the decision was still pending. "
               "The limits apply only if an event is reportable, so a passed date is not by itself a breach.")
