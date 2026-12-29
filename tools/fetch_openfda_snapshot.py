"""Save an openFDA snapshot: the original response bytes plus a record of how each was obtained.

    python tools/fetch_openfda_snapshot.py <new folder>

Every run needs a new folder, so an old snapshot is never overwritten. Only count
queries are used for device reports. They return no report narratives and no
contact fields (openfda_method.csv, step 12). Recall records can name a contact
person, so that one field is blanked, and snapshot.json records the change and
the hash of the original response. Results can differ between runs, because FDA
updates old records.
"""

import hashlib
import json
import re
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

API = "https://api.fda.gov/device"
FOZ = "device.device_report_product_code:FOZ"
YEARS = range(2021, 2026)
CONTACT_FIELD = re.compile(rb'("additional_info_contact": )"(?:[^"\\]|\\.)*"')
LIMITATIONS = [
    "Counts are reports received, not patients, devices or failure rates. There is no usage denominator.",
    "Reports are unverified, may be incomplete or duplicated, and do not establish that a device caused an event.",
    "One report can carry several product problems, so problem counts must not be added together.",
    "Product code FOZ also covers catheters that are not peripheral IV catheters.",
    "Problem lists hold the 100 most frequent terms, the most openFDA returns without an API key.",
    "FDA can add or change old records, so a later run can return different counts.",
]


def queries() -> dict[str, str]:
    """Return {file name: URL} for every request in a snapshot."""
    def event(start: str, end: str, field: str) -> str:
        return f"{API}/event.json?search={FOZ}+AND+date_received:%5B{start}+TO+{end}%5D&count={field}"

    urls = {
        "all_years_date_received.json": f"{API}/event.json?search={FOZ}&count=date_received",
        "window_date_received.json": event("20210101", "20251231", "date_received"),
        "window_event_type.json": event("20210101", "20251231", "event_type.exact"),
        "window_product_problems.json": event("20210101", "20251231", "product_problems.exact"),
    }
    for year in YEARS:
        urls[f"{year}_event_type.json"] = event(f"{year}0101", f"{year}1231", "event_type.exact")
        urls[f"{year}_product_problems.json"] = event(f"{year}0101", f"{year}1231", "product_problems.exact")
    for number in ("Z-0025-2024", "Z-0530-2027"):
        urls[f"recall_{number}.json"] = f"{API}/recall.json?search=product_res_number:%22{number}%22"
    return urls


def fetch(name: str, url: str) -> tuple[bytes, dict]:
    """Download one response. Return its content and a description."""
    request = urllib.request.Request(url, headers={"User-Agent": "openfda-snapshot/1.0"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        body = reply.read()
    content = json.loads(body)
    saved, blanked = CONTACT_FIELD.subn(rb'\1"[removed: contact details]"', body)
    if name.startswith("recall_") and blanked == 0:
        raise ValueError(f"{name}: contact field not found, so it cannot be blanked")
    return saved, {  # original bytes, apart from a blanked contact field
        "file": name,
        "query_url": url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_last_updated": content["meta"]["last_updated"],
        "result_rows": len(content["results"]),
        "sha256": hashlib.sha256(saved).hexdigest(),
        "sha256_as_received": hashlib.sha256(body).hexdigest(),
        "contact_fields_blanked": blanked,
    }


def main(folder: Path) -> None:
    if folder.exists():
        raise FileExistsError(f"{folder} exists. A snapshot is never overwritten.")
    with ThreadPoolExecutor(max_workers=4) as pool:  # 16 requests, well inside the published rate limit
        downloads = list(pool.map(lambda item: fetch(*item), queries().items()))
    folder.mkdir(parents=True)  # only now, so a failed download leaves nothing behind
    responses = []
    for body, description in downloads:
        (folder / description["file"]).write_bytes(body)
        responses.append(description)
    record = {"data_class": "PUBLIC_EVIDENCE", "source": "openFDA device API (MAUDE reports and device recalls)",
              "limitations": LIMITATIONS, "responses": responses}
    (folder / "snapshot.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(responses)} responses to {folder}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
