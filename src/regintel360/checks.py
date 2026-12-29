"""Integrity checks run after every load. Each returns a list of problems; empty means none."""

import csv
import re
import sqlite3
from pathlib import Path

from regintel360.risk_rules import QUESTIONED_CONTROLS, risk_differences

# Tables labelled SIMULATED whose key belongs to a Phase 2 record, so has no SIM- prefix.
SIMULATED_WITH_PHASE2_KEY = {"readiness_overlay"}

COMMERCIAL_NAMES = re.compile(r"\bBD\b|Becton|Cathena|Multiguard", re.IGNORECASE)


def table_names(conn: sqlite3.Connection) -> list[str]:
    return [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]


def table_columns(conn: sqlite3.Connection, table: str) -> list[sqlite3.Row]:
    return conn.execute(f'PRAGMA table_info("{table}")').fetchall()


def dictionary_differences(conn: sqlite3.Connection, root: Path) -> set[str]:
    """Compare docs/data_dictionary.csv with the real schema: columns, types, keys, NOT NULL, CHECK."""
    documented, actual, differences = {}, {}, set()
    table_sql = dict(conn.execute("SELECT name, sql FROM sqlite_master WHERE type = 'table'").fetchall())
    with open(root / "docs/data_dictionary.csv", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            documented[row["table_name"], row["column_name"]] = {
                "type": row["type"],
                "primary key": row["key"] == "PK",
                "foreign key": row["foreign_key"],
                "required": row["required"] == "Yes",
            }
            if row["validation"] and f"CHECK({row['validation']})" not in table_sql.get(row["table_name"], ""):
                differences.add(f"{row['table_name']}.{row['column_name']}: validation")
    for table in table_names(conn):
        foreign = {f["from"]: f"{f['table']}.{f['to']}" for f in conn.execute(f'PRAGMA foreign_key_list("{table}")')}
        for c in table_columns(conn, table):
            actual[table, c["name"]] = {
                "type": c["type"],
                "primary key": bool(c["pk"]),
                "foreign key": foreign.get(c["name"], ""),
                "required": bool(c["notnull"] or c["pk"]),
            }

    differences |= {f"{table}.{column}: only in one place" for table, column in documented.keys() ^ actual.keys()}
    for table, column in documented.keys() & actual.keys():
        for field, value in documented[table, column].items():
            if actual[table, column][field] != value:
                differences.add(f"{table}.{column}: {field}")
    return differences


def orphan_claim_links(conn: sqlite3.Connection) -> list[str]:
    """Second check of the claim_link triggers: every link must point to a real record."""
    tables = table_names(conn)
    orphans = []
    for link in conn.execute("SELECT * FROM claim_link"):
        table, owner_id = link["owner_table"], link["owner_id"]
        found = None
        if table in tables:
            key = next(c["name"] for c in table_columns(conn, table) if c["pk"])
            found = conn.execute(f'SELECT 1 FROM "{table}" WHERE "{key}" = ?', (owner_id,)).fetchone()
        if found is None:
            orphans.append(f"claim_link points to missing record {table}/{owner_id}")
    return orphans


def tables_without_row_label(conn: sqlite3.Connection) -> set[str]:
    """Tables whose rows carry no label. In data_provenance, data_class is the term being defined."""
    return {t for t in table_names(conn)
            if t == "data_provenance" or "data_class" not in [c["name"] for c in table_columns(conn, t)]}


def provenance_problems(conn: sqlite3.Connection) -> list[str]:
    """Check labels, SIM- prefixes, evidence sources, and public/simulated separation."""
    problems = []
    unlabelled = tables_without_row_label(conn)
    table_labels = {row["table_name"] for row in conn.execute("SELECT table_name FROM table_label")}
    problems += [f"{table}: rows need a label in table_label" for table in sorted(unlabelled - table_labels)]
    problems += [f"table_label/{table}: not a table without labels" for table in sorted(table_labels - unlabelled)]

    for table in table_names(conn):
        if table in unlabelled:
            continue
        for row in conn.execute(f'SELECT * FROM "{table}"'):
            label, record_id = row["data_class"], str(row[0])
            text = " ".join(str(value) for value in tuple(row))
            if label not in ("PUBLIC_EVIDENCE", "SIMULATED", "PROJECT_ASSUMPTION"):
                problems.append(f"{table}/{record_id}: unknown label {label}")
            elif label == "PUBLIC_EVIDENCE" and "SIM-" in text:
                problems.append(f"{table}/{record_id}: public record mentions a simulated ID")
            elif label == "SIMULATED":
                if table not in SIMULATED_WITH_PHASE2_KEY and not record_id.startswith("SIM-"):
                    problems.append(f"{table}/{record_id}: simulated record without SIM- prefix")
                if COMMERCIAL_NAMES.search(text):
                    problems.append(f"{table}/{record_id}: simulated record names a commercial product or firm")

    for claim in conn.execute("SELECT * FROM evidence_claim"):
        sourced = (claim["official_source_url"] or "").startswith("https://")
        if not (sourced and claim["document_version"] and claim["date_checked"] and claim["exact_section_or_page"]):
            problems.append(f"evidence_claim/{claim['claim_id']}: source, version, date or section missing")

    # Post-market evidence may reach simulated records only through public_sim_link (INFORMED_BY).
    for link in conn.execute("SELECT * FROM claim_link WHERE claim_id LIKE 'PM-%'"):
        problems.append(f"claim_link/{link['owner_id']}: post-market claim {link['claim_id']} must use public_sim_link")
    return problems


def fixture_values_found(conn: sqlite3.Connection) -> list[str]:
    """Find TEST_FIXTURE values or SIM-TST- records, which are never allowed in the app database."""
    problems = []
    for table in table_names(conn):
        for row in conn.execute(f'SELECT * FROM "{table}"'):
            if any(str(v).startswith(("TEST_FIXTURE", "TEST FIXTURE", "SIM-TST-")) for v in tuple(row)):
                problems.append(f"{table}/{row[0]}: test-only value")
    return problems


def risks_missing_interim_revision(conn: sqlite3.Connection) -> list[str]:
    """R-09: find risks that still take credit from a control questioned by the field signal."""
    marks = ", ".join("?" * len(QUESTIONED_CONTROLS))
    rows = conn.execute(f"""
        SELECT DISTINCT risk_id FROM link_risk_control
        WHERE p1_credit > 0 AND control_id IN ({marks})
          AND risk_id NOT IN (SELECT risk_id FROM risk_revision
                              WHERE revision_type = 'INTERIM_AFTER_SIGNAL' AND status = 'CURRENT')
        ORDER BY risk_id""", QUESTIONED_CONTROLS)
    return [row["risk_id"] for row in rows]


def lifecycle_problems(conn: sqlite3.Connection) -> list[str]:
    """Check that the CAPA status and links agree with its records."""
    early = conn.execute("""
        SELECT DISTINCT capa_id FROM capa JOIN capa_action a USING (capa_id)
        WHERE capa.status IN ('EFFECTIVENESS_PENDING', 'CLOSED_SIMULATED') AND a.status <> 'COMPLETED_SIMULATED'""")
    unlinked = conn.execute("""
        SELECT l.capa_id, l.complaint_id FROM link_capa_complaint l JOIN complaint c USING (complaint_id)
        WHERE NOT EXISTS (SELECT 1 FROM link_capa_risk r WHERE r.capa_id = l.capa_id AND r.risk_id = c.risk_id)""")
    return ([f"{row['capa_id']}: status is ahead of its actions" for row in early]
            + [f"{row['capa_id']}: the risk of {row['complaint_id']} is not linked" for row in unlinked])


def integrity_problems(conn: sqlite3.Connection, root: Path, expected_counts: dict[str, int]) -> list[str]:
    """Run every check that must pass before a database may be used."""
    problems = [f"foreign key violation in {row[0]} row {row[1]}" for row in conn.execute("PRAGMA foreign_key_check")]

    if set(table_names(conn)) != set(expected_counts):
        problems.append("tables in the schema and docs/load_order.csv differ")
    for table, expected in expected_counts.items():
        stored = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        if stored != expected:
            problems.append(f"{table}: {expected} rows read but {stored} stored")

    problems += sorted(dictionary_differences(conn, root))
    problems += orphan_claim_links(conn)
    problems += provenance_problems(conn)
    problems += lifecycle_problems(conn)
    problems += [f"qms_link: no table named {row['table_name']}"
                 for row in conn.execute("SELECT DISTINCT table_name FROM qms_link")
                 if row["table_name"] not in table_names(conn)]
    problems += [f"{risk_id}: R-09 interim revision missing" for risk_id in risks_missing_interim_revision(conn)]

    # An inner join in v_risk_check would silently drop a risk, so compare the counts too.
    risks, checked, matched = conn.execute(
        "SELECT (SELECT COUNT(*) FROM risk_scenario), COUNT(*), SUM(matches) FROM v_risk_check").fetchone()
    if not risks == checked == matched:
        problems.append(f"v_risk_check: {matched} of {risks} risks match")
    problems += risk_differences(conn)
    return problems
