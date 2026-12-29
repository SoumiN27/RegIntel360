"""The labels every page and exported row must show."""

import sqlite3

DATA_CLASS_LABELS = {
    "PUBLIC_EVIDENCE": "Public source, link and date checked",
    "SIMULATED": "SIMULATED - not real data",
    "PROJECT_ASSUMPTION": "Project assumption",
}

VERIFICATION_LABELS = {
    "VERIFIED_DIRECT": "Read at the source",
    "VERIFIED_EXTRACT": "Read from an extract",
    "SECONDARY_ONLY": "Not confirmed",
    "UNVERIFIED": "Not confirmed",
}

AI_CHECK_LABELS = {
    "SUPPORTED": "Source supports it",
    "PARTLY_SUPPORTED": "Source supports part",
    "NOT_CHECKED": "Not checked",
}

DISCLAIMER = ("RI360-PIVC is a fictional device. This is an educational demonstrator, not a validated quality system. "
              "No approval, certification, compliance or completed testing is claimed.")


def table_label(conn: sqlite3.Connection, table: str) -> str | None:
    """Return the data class given to a whole table, or None if each row has its own."""
    found = conn.execute("SELECT applied_label FROM table_label WHERE table_name = ?", (table,)).fetchone()
    return found["applied_label"] if found else None


def row_label(conn: sqlite3.Connection, table: str, row: sqlite3.Row) -> str:
    """Return the data class of one row: its own label, or the one given to its table."""
    return table_label(conn, table) or row["data_class"]
