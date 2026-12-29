import altair as alt
import streamlit as st

from regintel360.lifecycle import plain
from regintel360.ui import INK, badges, open_database, page_header, query, section, status_strip, text_table

PRIORITY_COLOURS = {"HIGH": "#c2503d", "MEDIUM": "#d99a2b", "LOW": "#94a3b8"}

page_header("FMEA", "Simulated failure modes. Action priority says what to work on first. Risk level says whether the risk is "
            "acceptable. They answer different questions, so they stay in separate columns.",
            "SIMULATED", "PROJECT_ASSUMPTION")
conn = open_database()

lines = query(conn, """
    SELECT f.*, r.level_initial, r.level_target FROM fmea_line f JOIN risk_scenario r USING (risk_id) ORDER BY f.fmea_id""")
status_strip("fmea", ("Failure modes", len(lines)), *[
    (f"{plain(level)} action priority", int((lines["action_priority"] == level).sum())) for level in PRIORITY_COLOURS])

section("Failure modes", "SIMULATED")
chosen = st.multiselect("Filter by action priority", list(PRIORITY_COLOURS), placeholder="All priorities", format_func=plain)
text_table(lines[lines["action_priority"].isin(chosen)] if chosen else lines,
           chips=("action_priority", "level_initial", "level_target"),
           fmea_id="Line", item="Item", failure_mode="Failure mode", cause="Cause", severity="S", occurrence="O", detection="D",
           action_priority="Action priority", level_initial="Risk before controls", level_target="Risk target", risk_id="Risk",
           rpn_reference="RPN (no threshold)")

section("Why RPN does not set the order", "PROJECT_ASSUMPTION")
left, right = st.columns([3, 2], gap="large")
with left:
    lines["name"] = lines["fmea_id"] + "  " + lines["failure_mode"]
    lines["Priority"] = lines["action_priority"].map(plain)
    bars = alt.Chart(lines).encode(
        y=alt.Y("name:N", sort=list(lines.sort_values("rpn_reference", ascending=False)["name"]), title=None,
                axis=alt.Axis(labelLimit=320)),
        x=alt.X("rpn_reference:Q", title="RPN, for comparison only (no threshold)", axis=alt.Axis(tickCount=5),
                scale=alt.Scale(domainMax=58)),
        tooltip=[alt.Tooltip("fmea_id:N", title="Line"), alt.Tooltip("severity:Q", title="Severity"),
                 alt.Tooltip("occurrence:Q", title="Occurrence"), alt.Tooltip("detection:Q", title="Detection"),
                 alt.Tooltip("rpn_reference:Q", title="RPN"), "Priority"])
    st.altair_chart((
        bars.mark_bar(size=15, cornerRadiusEnd=4).encode(color=alt.Color(
            "action_priority:N", scale=alt.Scale(domain=list(PRIORITY_COLOURS), range=list(PRIORITY_COLOURS.values())), legend=None))
        + bars.mark_text(align="left", dx=5, color=INK).encode(text="Priority:N")).properties(height=360))
with right:
    st.write("If RPN set the order, all the high-priority lines would be at the top. They are not.")
    pair = lines[lines["fmea_id"].isin(["SIM-FMEA-011", "SIM-FMEA-006"])].sort_values("rpn_reference")
    text_table(pair, chips=("action_priority",), fmea_id="Line", severity="S", occurrence="O", detection="D",
               rpn_reference="RPN", action_priority="Priority")
    st.write("Both failure modes have severity 5. SIM-FMEA-011 has the lower RPN but the higher action priority, because its "
             "detection score of 4 means the fault is likely to be missed. Multiplying the three scores hides that.")

with st.expander("Priority rule (R-07, project-defined)"):
    st.markdown(badges("PROJECT_ASSUMPTION"))
    st.markdown("- **HIGH:** severity is 4 or more, and occurrence is 3 or more or detection is 4 or more.\n"
                "- **MEDIUM:** any other line with severity 4 or more, or severity 3 with occurrence 3 or more.\n"
                "- **LOW:** everything else.")
