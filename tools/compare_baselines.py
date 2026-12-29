"""List every difference between the archived v1.0 baseline and the current one.

    python tools/compare_baselines.py          print the differences
    python tools/compare_baselines.py --write  also save docs/baseline_changes.csv

CSV files are compared cell by cell, other files by hash. The reasons are in CHANGELOG.md.
"""

import csv
import sys
from pathlib import Path

from regintel360.manifest import ARCHIVE, PROJECT_ROOT, read_manifest, sha256

OUTPUT = PROJECT_ROOT / "docs/baseline_changes.csv"
FIELDS = ["file", "change", "record", "column", "v1_0", "current"]
KEY_COLUMNS = {"link_capa_risk.csv": 2, "claim_link.csv": 3, "data_dictionary.csv": 2}  # default is 1
SKIP = {"docs/baseline_changes.csv", "baselines/v1.0/MANIFEST.sha256"}


def read_rows(path: Path, key_columns: int) -> dict[str, dict[str, str]]:
    with open(path, encoding="utf-8", newline="") as f:
        return {" / ".join(list(row.values())[:key_columns]): row for row in csv.DictReader(f)}


def differences() -> list[dict[str, str]]:
    old_files = set(read_manifest(ARCHIVE))
    new_files = {p.relative_to(PROJECT_ROOT).as_posix() for folder in ("data", "docs", "schema")
                 for p in (PROJECT_ROOT / folder).rglob("*") if p.is_file() and not p.name.startswith(".")}
    new_files |= {name for name in old_files if "/" not in name and (PROJECT_ROOT / name).is_file()}
    rows = []

    def add(file, change, record="", column="", old="", new=""):
        rows.append(dict(zip(FIELDS, (file, change, record, column, old, new))))

    for name in sorted((old_files | new_files) - SKIP):
        if name not in old_files:
            add(name, "file added")
        elif name not in new_files:
            add(name, "file removed")
        elif sha256(ARCHIVE / name) != sha256(PROJECT_ROOT / name):
            if not name.endswith(".csv"):
                add(name, "file changed")
                continue
            keys = KEY_COLUMNS.get(Path(name).name, 1)
            old, new = read_rows(ARCHIVE / name, keys), read_rows(PROJECT_ROOT / name, keys)
            for record in old.keys() - new.keys():
                add(name, "row removed", record)
            for record in new.keys() - old.keys():
                add(name, "row added", record)
            for record in old.keys() & new.keys():
                for column in new[record]:
                    if old[record].get(column) != new[record][column]:
                        add(name, "cell changed", record, column, old[record].get(column, ""), new[record][column])
    return sorted(rows, key=lambda row: list(row.values()))


if __name__ == "__main__":
    found = differences()
    for row in found:
        print(" | ".join(value for value in row.values() if value))
    if "--write" in sys.argv:
        with open(OUTPUT, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=FIELDS, lineterminator="\r\n")
            writer.writeheader()
            writer.writerows(found)
