"""Build the SQLite database from the controlled CSV files.

Steps: check the manifest, create the schema and rules, load the files in the
order given by docs/load_order.csv, then run the integrity checks. Any problem
stops the build. The controlled files are only ever read.
"""

import csv
import os
import re
import sqlite3
from datetime import date
from pathlib import Path

from regintel360 import checks
from regintel360.manifest import PROJECT_ROOT, manifest_problems


MINIMUM_SQLITE = (3, 37, 0)  # STRICT tables


class LoadError(Exception):
    """The database could not be built from the controlled files."""


def connect(path: str | Path = ":memory:", read_only: bool = False) -> sqlite3.Connection:
    """Open a connection with foreign keys enforced (SQLite leaves them off by default)."""
    if sqlite3.sqlite_version_info < MINIMUM_SQLITE:
        raise LoadError(f"SQLite 3.37 or later is needed, found {sqlite3.sqlite_version}")
    if read_only:
        conn = sqlite3.connect(f"{Path(path).resolve().as_uri()}?mode=ro", uri=True)
    else:
        conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise LoadError("This SQLite build does not enforce foreign keys")
    return conn


def read_load_order(root: Path = PROJECT_ROOT) -> list[dict[str, str]]:
    with open(root / "docs/load_order.csv", encoding="utf-8", newline="") as f:
        return sorted(csv.DictReader(f), key=lambda row: int(row["seq"]))


def convert(text: str, column: sqlite3.Row) -> str | int | None:
    """Convert one CSV cell. Blank becomes NULL.

    The schema also rejects most bad values. Checking here gives a clearer message
    and covers dates in columns that have no CHECK.
    """
    name = column["name"]
    if text == "":
        if column["notnull"] or column["pk"]:
            raise ValueError(f"{name} is required but blank")
        return None
    if column["type"] == "INTEGER":
        if not re.fullmatch(r"-?\d+", text):
            raise ValueError(f"{name} must be a whole number, got {text!r}")
        return int(text)
    if name.startswith("date_") or name.endswith("_date"):
        date.fromisoformat(text)  # raises ValueError for an impossible date
    return text


def load_csv(conn: sqlite3.Connection, table: str, path: Path) -> int:
    """Load one CSV into one table and return the number of rows inserted."""
    columns = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
    names = [c["name"] for c in columns]
    insert = f'INSERT INTO "{table}" VALUES ({", ".join("?" * len(names))})'

    count = 0
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header != names:
            raise LoadError(f"{path.name}: header {header} does not match table {table} {names}")
        for row in reader:
            try:
                if len(row) != len(names):
                    raise ValueError(f"expected {len(names)} cells, got {len(row)}")
                conn.execute(insert, [convert(cell, col) for cell, col in zip(row, columns)])
            except (ValueError, sqlite3.IntegrityError) as error:
                raise LoadError(f"{path.name} line {reader.line_num}: {error}") from error
            count += 1
    return count


def _load_all(conn: sqlite3.Connection, root: Path, include_fixtures: bool) -> dict[str, int]:
    """Create the schema, load everything and check it. Returns rows per table."""
    problems = manifest_problems(root)
    if problems:
        raise LoadError("Controlled files do not match MANIFEST.sha256: " + "; ".join(problems))

    for script in ("schema.sql", "rules.sql"):
        conn.executescript((root / "schema" / script).read_text(encoding="utf-8"))

    counts = {}
    load_order = read_load_order(root)
    with conn:  # one transaction: all rows or none
        for step in load_order:
            table = step["table_name"]
            counts[table] = load_csv(conn, table, root / step["source_csv"])
            if step["addendum_csv"]:
                counts[table] += load_csv(conn, table, root / step["addendum_csv"])
        if include_fixtures:
            for step in load_order:
                table = step["table_name"]
                fixture = root / "data/fixtures" / f"{table}.csv"
                if fixture.is_file():
                    counts[table] += load_csv(conn, table, fixture)

    problems = checks.integrity_problems(conn, root, counts)
    if not include_fixtures:
        problems += checks.fixture_values_found(conn)
    if problems:
        raise LoadError("Integrity checks failed: " + "; ".join(problems))
    return counts


def build_in_memory(root: Path = PROJECT_ROOT, include_fixtures: bool = False) -> sqlite3.Connection:
    """Build a temporary database. Only this route can include the gap-test fixtures."""
    conn = connect()
    try:
        _load_all(conn, root, include_fixtures)
    except Exception:
        conn.close()
        raise
    return conn


def build_file(target: Path, root: Path = PROJECT_ROOT) -> dict[str, int]:
    """Build the baseline database file. A failed build leaves any existing file untouched."""
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.unlink(missing_ok=True)
    conn = connect(temporary)
    try:
        counts = _load_all(conn, root, include_fixtures=False)
    except Exception:
        conn.close()
        temporary.unlink(missing_ok=True)
        raise
    conn.close()
    os.replace(temporary, target)
    return counts
