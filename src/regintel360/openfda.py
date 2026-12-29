"""Read a saved openFDA snapshot. Counts are reports received, never rates."""

import hashlib
import json
from pathlib import Path

from regintel360.manifest import PROJECT_ROOT

CONTROLLED_SNAPSHOT = PROJECT_ROOT / "data/snapshots/openfda_2026-12-29"
YEARS = range(2021, 2026)


def read_snapshot(folder: Path = CONTROLLED_SNAPSHOT) -> dict:
    """Return {"info": snapshot.json, file name: response}. Fail if a file no longer matches its hash."""
    info = json.loads((folder / "snapshot.json").read_text(encoding="utf-8"))
    snapshot = {"info": info}
    for response in info["responses"]:
        body = (folder / response["file"]).read_bytes()
        if hashlib.sha256(body).hexdigest() != response["sha256"]:
            raise ValueError(f"{response['file']} does not match the hash in snapshot.json")
        snapshot[response["file"]] = json.loads(body)
    return snapshot


def counts(response: dict) -> dict[str, int]:
    """Turn a count response into {term or date: number of reports}."""
    return {row.get("term", row.get("time")): row["count"] for row in response["results"]}


def reports_by_year(snapshot: dict) -> list[dict]:
    """Recalculate every column of openfda_by_year from the saved responses."""
    by_date = counts(snapshot["window_date_received.json"])
    rows = []
    for year in YEARS:
        types = counts(snapshot[f"{year}_event_type.json"])
        problems = counts(snapshot[f"{year}_product_problems.json"])
        total = sum(n for date, n in by_date.items() if date.startswith(str(year)))
        named = [types.get(name, 0) for name in ("Malfunction", "Injury", "Death")]
        rows.append({
            "year": year, "total_reports": total,
            "malfunction": named[0], "injury": named[1], "death": named[2], "other_or_blank": total - sum(named),
            "retraction_problem": problems.get("Retraction Problem", 0),
            "activation_problem": problems.get("Activation Problem", 0),
        })
    return rows
