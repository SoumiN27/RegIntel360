"""Small helpers shared by the Streamlit pages. Pages read the database and never write to it."""

import re
import sqlite3
from html import escape

import pandas as pd
import streamlit as st

from regintel360.database import LoadError, build_file, build_in_memory, connect
from regintel360.labels import AI_CHECK_LABELS, DATA_CLASS_LABELS, DISCLAIMER, VERIFICATION_LABELS
from regintel360.lifecycle import Stage, plain
from regintel360.manifest import PROJECT_ROOT

APP_DATABASE = PROJECT_ROOT / "build/app.db"
STYLE = PROJECT_ROOT / "assets/style.css"
TEAL, BLUE, SLATE, INK = "#0f9a94", "#2b5c9e", "#94a3b8", "#1e2b3a"  # chart colours, checked for colour blindness
# Record IDs and dates. They are marked as code, so that the browser does not break them at a hyphen.
NO_BREAK = re.compile(r"(?<![\w`-])((?:SIM-[A-Z]{2,4}|US|EU|IN|PM)-\d{2,3}(?:-\d)?|\d{4}-\d\d-\d\d)(?![\w-])")
BADGE_COLOURS = {"PUBLIC_EVIDENCE": "blue", "SIMULATED": "orange", "PROJECT_ASSUMPTION": "gray"}
CHIP_COLOURS = {
    "green": {"ACCEPTABLE", "Pass", "COMPLETED_SIMULATED", "PRESENT_SIMULATED", "Read at the source", "CLOSED", "Closed", "Yes"},
    "yellow": {"REDUCE_FURTHER", "MEDIUM", "PENDING", "OPEN", "Open", "IN_PROGRESS", "HYPOTHETICAL", "Signal",
               "Suspended (R-09)", "REQUIRED_NOT_PERFORMED"},
    "red": {"UNACCEPTABLE", "HIGH", "CRITICAL", "Blocked", "MISSING", "Not confirmed"},
}


@st.cache_resource(show_spinner="Checking the controlled files and building the database")
def _build_once() -> None:
    """Build once per app start. This checks the manifest and runs every integrity check."""
    build_file(APP_DATABASE)


def open_database(test_mode: bool = False) -> sqlite3.Connection:
    """Open the baseline read-only. Test mode builds a separate copy in memory with the planted gaps.

    If a controlled file was changed or is missing, show why and stop the page.
    """
    try:
        if test_mode:
            return build_in_memory(include_fixtures=True)
        _build_once()
        return connect(APP_DATABASE, read_only=True)
    except (LoadError, OSError, sqlite3.Error) as error:
        st.error(f"The controlled files did not pass their checks, so no data is shown.\n\n{error}", icon=":material/block:")
        st.write("Restore the file from version control, or follow 'Changing the baseline' in README.md. Then restart the app.")
        st.stop()


def query(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> pd.DataFrame:
    """Run a SELECT and show NULL as an empty cell."""
    cursor = conn.execute(sql, params)
    frame = pd.DataFrame([tuple(row) for row in cursor], columns=[column[0] for column in cursor.description])
    for name in frame.columns[frame.isna().any()]:
        frame[name] = ["" if pd.isna(value) else str(value).removesuffix(".0") for value in frame[name]]
    return frame


# --- Labels and page frame ---

def badges(*data_classes: str) -> str:
    """Return the coloured data labels as Markdown."""
    return " ".join(f":{BADGE_COLOURS[name]}-badge[{DATA_CLASS_LABELS[name]}]" for name in data_classes)


def chip(code: str) -> str:
    """Show a stored status as a coloured word. The word carries the meaning, not the colour."""
    if not code:
        return ""
    colour = next((colour for colour, codes in CHIP_COLOURS.items() if code in codes), "gray")
    return f":{colour}-badge[{plain(code)}]"


def page_header(title: str, purpose: str, *data_classes: str) -> None:
    st.html(f"<style>{STYLE.read_text(encoding='utf-8')}</style>")
    st.title(title)
    st.markdown(f"{purpose}\n\n{badges(*data_classes)}")
    with st.container(key="disclaimer"):
        st.caption(DISCLAIMER)


def section(title: str, data_class: str, note: str = "") -> None:
    """Start a section and say what kind of data it holds."""
    st.subheader(title)
    st.markdown(badges(data_class))
    if note:
        st.write(note)


def status_strip(name: str, *facts: tuple[str, object]) -> None:
    """Show the most important numbers of a page in one row."""
    with st.container(border=True, key=f"strip-{name}"):
        for column, (label, value) in zip(st.columns(len(facts)), facts):
            column.metric(label, value)


# --- Tables ---

def text_table(frame: pd.DataFrame, chips: tuple[str, ...] = (), **names: str) -> None:
    """Show a table with wrapped text. Names maps a column to its heading; chips lists the status columns."""
    if frame.empty:
        st.info("No records match.")
        return
    shown = frame.copy()
    for column in chips:
        shown[column] = shown[column].map(chip)
    shown = shown[list(names)].astype(str)
    for column in shown.columns[1:]:
        shown[column] = [NO_BREAK.sub(r"`\1`", text) for text in shown[column]]
    st.table(shown.rename(columns=names), border="horizontal", hide_index=True)


def data_table(frame: pd.DataFrame, **names: str) -> None:
    """Show a long table that can be sorted, searched and scrolled."""
    if frame.empty:
        st.info("No records match.")
        return
    st.dataframe(frame[list(names)].rename(columns=names), hide_index=True)


def claims_table(frame: pd.DataFrame) -> None:
    """Show claims so that the ID, status, confirmation and link are visible without scrolling."""
    if frame.empty:
        st.info("No claims match.")
        return
    names = {"claim_id": "Claim", "regulatory_claim": "What it says", "exact_section_or_page": "Section", "status": "Status",
             "confirmed_by_me": "Confirmed", "official_source_url": "Link", "ai_check": "AI-assisted check",
             "date_checked": "Date checked", "jurisdiction": "Market", "topic": "Topic"}
    widths = {"Claim": 60, "What it says": 335, "Section": 150, "Status": 138, "Confirmed": 82, "Link": 92,
              "AI-assisted check": 145}
    config = {name: st.column_config.Column(width=width) for name, width in widths.items()}
    config["Link"] = st.column_config.LinkColumn(display_text="Open source", width=widths["Link"])
    st.dataframe(frame[list(names)].rename(columns=names), hide_index=True, row_height=66, column_config=config)


def claims(conn: sqlite3.Connection, where: str = "1", params: tuple = ()) -> pd.DataFrame:
    """Return claims with their status in plain words. The three checks stay in separate columns."""
    frame = query(conn, f"""
        SELECT e.*, a.result AS ai_result, a.date_checked AS ai_date, a.source_read, a.passage, a.note AS ai_note
        FROM evidence_claim e LEFT JOIN ai_source_check a USING (claim_id) WHERE {where} ORDER BY e.rowid""", params)
    frame["status"] = frame["verification_status"].map(VERIFICATION_LABELS)
    frame["ai_check"] = frame["ai_result"].map(AI_CHECK_LABELS)
    return frame


def show_sources(conn: sqlite3.Connection, owner_tables: list[str], owner_id: str | None = None) -> None:
    """List the public claims behind a page or one record, with section, link, date and status."""
    marks = ", ".join("?" * len(owner_tables))
    where = f"claim_id IN (SELECT claim_id FROM claim_link WHERE owner_table IN ({marks})"
    params = tuple(owner_tables)
    if owner_id:
        where, params = where + " AND owner_id = ?", params + (owner_id,)
    found = claims(conn, where + ")", params)
    st.markdown(badges("PUBLIC_EVIDENCE"))
    if found.empty:
        st.write("No public claim is linked.")
    else:
        claims_table(found)


# --- Lifecycle ---

def lifecycle_strip(steps: list[tuple[str, str, str, str]]) -> None:
    """Show the lifecycle as linked steps. Each step is (page, name, number, detail)."""
    cells = "".join(
        f'<a href="{escape(page)}" target="_self"><span class="step">{i}. {escape(name)}</span>'
        f'<span class="number">{escape(number)}</span><span class="detail">{escape(detail)}</span></a>'
        for i, (page, name, number, detail) in enumerate(steps, start=1))
    st.html(f'<div class="flow">{cells}</div>')


def show_thread(stages: list[Stage]) -> None:
    """Show one risk from complaint to risk file update, with the record IDs at every stage."""
    parts = []
    for i, stage in enumerate(stages, start=1):
        records = "".join(
            f'<div class="record"><span class="id">{escape(record_id)}</span><span>{escape(text)}</span>'
            f'<span class="state">{escape(state)}</span></div>' for record_id, text, state in stage.records)
        parts.append(f'<div class="stage"><div class="dot">{i}</div><div><div class="name">{stage.name}</div>'
                     f'<div class="why">{stage.question}</div></div>'
                     f'<div class="records">{records or "<div class=why>No linked record</div>"}</div></div>')
    st.html(f'<div class="thread">{"".join(parts)}</div>')
