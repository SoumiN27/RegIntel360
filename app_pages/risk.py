import altair as alt
import pandas as pd
import streamlit as st

from regintel360.lifecycle import plain
from regintel360.risk_rules import QUESTIONED_CONTROLS
from regintel360.ui import INK, badges, open_database, page_header, query, section, show_sources, status_strip, text_table

STAGES = {
    "Before controls": "Initial scores, before any control is credited.",
    "Target": "Planned level if every proposed control works. No control has been tested, so this is not a residual risk.",
    "After the field signal": "Risks that rely on the questioned shield controls lose that credit (rule R-09). "
                              "The others stay at their target.",
}
LEVELS = {"ACCEPTABLE": "#cfe8d6", "REDUCE_FURTHER": "#f8e0a0", "UNACCEPTABLE": "#efb8b0"}

page_header("Risk", "Simulated risk register for RI360-PIVC. The scores and the matrix are project-defined and have no "
            "clinical or test data behind them.", "SIMULATED", "PROJECT_ASSUMPTION")
conn = open_database()

risks = query(conn, """
    SELECT s.*, r.probability AS probability_interim, r.level AS level_interim, c.matches
    FROM risk_scenario s JOIN v_risk_check c USING (risk_id)
    LEFT JOIN risk_revision r ON r.risk_id = s.risk_id AND r.status = 'CURRENT' ORDER BY s.risk_id""")
revised = risks["level_interim"] != ""
position = {
    "Before controls": risks["probability_initial"],
    "Target": risks["probability_target"],
    "After the field signal": risks["probability_interim"].where(revised, risks["probability_target"]).astype(int),
}
level = {
    "Before controls": risks["level_initial"],
    "Target": risks["level_target"],
    "After the field signal": risks["level_interim"].where(revised, risks["level_target"]),
}

status_strip("risk", ("Risk scenarios", len(risks)), ("High priority", int((risks["priority"] == "HIGH").sum())),
             ("Raised by the field signal", int(revised.sum())),
             ("Benefit-risk analysis needed", int((risks["benefit_risk_status"] == "REQUIRED_NOT_PERFORMED").sum())),
             ("Recalculation matches", f"{int(risks['matches'].sum())} of {len(risks)}"))

st.subheader("Risk matrix")
st.markdown(badges("SIMULATED", "PROJECT_ASSUMPTION"))
stage = st.segmented_control("Show risks", list(STAGES), default="Before controls", required=True)
st.write(STAGES[stage])

matrix = query(conn, """
    SELECT m.severity, m.probability, m.level, s.name AS severity_name, p.name AS probability_name
    FROM risk_matrix m JOIN severity_level s USING (severity) JOIN probability_level p USING (probability)""")
matrix["risks"] = [", ".join(risks.loc[(risks["severity"] == s) & (position[stage] == p), "risk_id"])
                   for s, p in zip(matrix["severity"], matrix["probability"])]
matrix["count"] = [str(len(ids.split(", "))) if ids else "" for ids in matrix["risks"]]
matrix["Severity"] = matrix["severity"].astype(str) + " " + matrix["severity_name"]
matrix["Probability of harm"] = matrix["probability"].astype(str) + " " + matrix["probability_name"]
matrix["Level"] = matrix["level"].map(plain)
cells = alt.Chart(matrix).encode(
    x=alt.X("Severity:N", axis=alt.Axis(labelAngle=0, orient="top", title="Severity", labelLimit=140)),
    y=alt.Y("Probability of harm:N", sort="descending", title="Probability of harm"),
    tooltip=["Severity", "Probability of harm", "Level", alt.Tooltip("risks", title="Risks")])
fill = alt.Color("level:N", scale=alt.Scale(domain=list(LEVELS), range=list(LEVELS.values())), legend=None)

left, right = st.columns([5, 3], gap="large")
with left:
    st.altair_chart((
        cells.mark_rect(stroke="white", strokeWidth=3, cornerRadius=4).encode(color=fill)
        + cells.mark_text(dy=-8, fontSize=18, fontWeight="bold", color=INK).encode(text="count")
        + cells.mark_text(dy=13, fontSize=11, color="#3d4b59").encode(text="Level")
    ).properties(height=340))
with right:
    st.markdown("**Risks at each level**")
    totals = pd.DataFrame([{"stage": name, "level": code, "Level": plain(code), "order": i, "risks": int((level[name] == code).sum())}
                           for name in STAGES for i, code in enumerate(LEVELS)])
    totals = totals[totals["risks"] > 0]
    bars = alt.Chart(totals).encode(
        y=alt.Y("stage:N", sort=list(STAGES), title=None, axis=alt.Axis(labelLimit=140)),
        x=alt.X("risks:Q", title="Number of risks", stack="zero", axis=alt.Axis(tickCount=4),
                scale=alt.Scale(domain=[0, len(risks)], nice=False)),
        order="order:Q", tooltip=[alt.Tooltip("stage:N", title="Stage"), "Level", alt.Tooltip("risks:Q", title="Risks")])
    st.altair_chart((
        bars.mark_bar(size=34, stroke="white", strokeWidth=2).encode(color=alt.Color(
            "level:N", title=None, scale=alt.Scale(domain=list(LEVELS), range=list(LEVELS.values())),
            legend=alt.Legend(orient="bottom", columns=2, labelExpr="replace(lower(datum.label), '_', ' ')")))
        + alt.Chart(totals).transform_stack(stack="risks", groupby=["stage"], sort=[alt.SortField("order")], as_=["start", "end"])
        .transform_calculate(middle="(datum.start + datum.end) / 2").mark_text(color=INK, fontWeight="bold").encode(
            y=alt.Y("stage:N", sort=list(STAGES)), x="middle:Q", text="risks:Q")
    ).properties(height=250))
    st.caption("After the signal, planned progress is partly lost until the CAPA evidence is accepted.")
st.caption("Each cell shows how many risks fall in it. Point to a cell to see their IDs. The level comes from the matrix, "
           "never from severity multiplied by probability.")

section("Risk register", "SIMULATED",
        "P is the probability of harm. An empty 'After signal' cell means the signal does not touch that risk. No target has been demonstrated, so none of them is a residual risk.")
only = st.multiselect("Filter by priority", ["HIGH", "MEDIUM", "LOW"], placeholder="All priorities", format_func=plain)
register = risks[risks["priority"].isin(only)] if only else risks
text_table(register, chips=("priority", "level_initial", "level_interim", "level_target", "benefit_risk_status"),
           risk_id="Risk", title="Scenario", severity="Severity", priority="Priority", probability_initial="P before",
           level_initial="Before controls", probability_interim="P now", level_interim="After signal",
           probability_target="P target", level_target="Target")

section("One risk in detail", "SIMULATED")
titles = dict(zip(risks["risk_id"], risks["title"]))
risk_id = st.selectbox("Risk", list(titles), format_func=lambda key: f"{key}: {titles[key]}")
risk = risks[risks["risk_id"] == risk_id].iloc[0]
left, right = st.columns(2, gap="large")
left.markdown(f"**Hazard:** {risk['hazard']}  \n**Sequence of events:** {risk['sequence_of_events']}  \n"
              f"**Hazardous situation:** {risk['hazardous_situation']}")
right.markdown(f"**Possible harm:** {risk['harm']}  \n**Affected person:** {risk['affected_person']}  \n"
               f"**Severity:** {risk['severity']} (controls never lower it)  \n**Use condition:** {plain(risk['use_condition'])}  \n"
               f"**Benefit-risk analysis:** {plain(risk['benefit_risk_status'])}")

st.markdown("**Proposed controls**")
controls = query(conn, """
    SELECT control_id, description, control_type, p1_credit, status FROM link_risk_control JOIN risk_control USING (control_id)
    WHERE risk_id = ? ORDER BY control_id""", (risk_id,))
controls["credit"] = ["Suspended (R-09)" if control in QUESTIONED_CONTROLS else "Counted in the target" if credit else "None"
                      for control, credit in zip(controls["control_id"], controls["p1_credit"])]
text_table(controls, chips=("control_type", "credit", "status"), control_id="Control", description="Description",
           control_type="Type", p1_credit="Assumed credit", credit="Credit now", status="Status")

st.markdown("**Revision history**")
history = query(conn, "SELECT * FROM risk_revision WHERE risk_id = ? ORDER BY seq", (risk_id,))
if history.empty:
    st.write("No revision. The field signal does not question a control of this risk.")
else:
    text_table(history, chips=("revision_type", "level", "status"), revision_id="Revision", revision_type="Type", p1="P1",
               probability="P", level="Level", reason="Reason", status="Status")

st.markdown("**Regulatory basis**")
show_sources(conn, ["risk_scenario"], risk_id)

with st.expander("Scales and calculation rules (all project-defined)"):
    text_table(query(conn, "SELECT severity, name, criterion FROM severity_level"),
               severity="Severity", name="Name", criterion="Criterion")
    text_table(query(conn, "SELECT probability, name, criterion FROM probability_level"),
               probability="Probability", name="Name", criterion="Criterion")
    text_table(query(conn, "SELECT p2_class, shift, meaning FROM p2_level"),
               p2_class="P2 class", shift="Shift", meaning="Meaning")
    st.markdown("- P1 is the probability of the hazardous situation. Probability of harm = P1 minus the P2 shift, at least 1.\n"
                "- Target P1 = P1 minus the control credits, at most 3 in total. Information for safety earns no credit.\n"
                "- Priority is HIGH if the level is UNACCEPTABLE, or if severity is 4 or more and the level is REDUCE_FURTHER.\n"
                "- A field signal suspends the credit of the control it questions, for every risk that uses that control.")
