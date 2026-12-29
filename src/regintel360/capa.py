"""CAPA closure. The database triggers make the final decision."""

import sqlite3


def open_gates(conn: sqlite3.Connection, capa_id: str) -> list[str]:
    """Return the gates that still block closure, for example ['G-02', 'G-03']."""
    rows = conn.execute("SELECT gate_id FROM v_capa_gate WHERE capa_id = ? AND blockers > 0 ORDER BY gate_id", (capa_id,))
    return [row["gate_id"] for row in rows]


def close_capa(conn: sqlite3.Connection, capa_id: str) -> None:
    """Close a CAPA. Raises sqlite3.IntegrityError while any gate is blocked.

    trg_capa_close judges the record before the update and trg_closed_capa_update
    judges the result, so direct SQL is held to the same gates as this function.
    """
    with conn:
        cursor = conn.execute("UPDATE capa SET status = 'CLOSED_SIMULATED' WHERE capa_id = ?", (capa_id,))
        if cursor.rowcount != 1:
            raise ValueError(f"No such CAPA: {capa_id}")
