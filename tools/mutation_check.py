"""Damage a copy of the project in one place at a time and check that the tests notice.

    python tools/mutation_check.py

Each copy gets a fresh manifest, so the tests must catch the damage itself, not
the changed hash. An undamaged copy is tested too: if that fails, the result
means nothing and the tool stops. The archive in baselines/v1.0 and the real files are not touched.
"""

import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from regintel360.manifest import PROJECT_ROOT, read_manifest, sha256

SCHEMA, RULES, CHECKS = "schema/schema.sql", "schema/rules.sql", "src/regintel360/checks.py"
ROLE = "CHECK(approver_role GLOB 'SIM-ROLE-[A-Z]*' AND approver_role NOT GLOB '*[^A-Z-]*')"

CONTROL = ("undamaged copy", "MANIFEST.sha256", "", "")

# (what is damaged, file, original text, replacement)
MUTATIONS = [
    ("closure trigger off", RULES, "WHERE EXISTS(SELECT 1 FROM v_capa_gate WHERE capa_id=OLD.capa_id AND blockers>0)", "WHERE 0"),
    ("closed-on-insert trigger off", RULES, "SELECT RAISE(ABORT,'A CAPA cannot be created as closed')", "SELECT 1"),
    ("G-05 ignores results", RULES, "v.result_status<>'TEST_FIXTURE_PASS'", "0"),
    ("gap rule T-10 off", RULES, "WHERE use_condition='FAULT' AND", "WHERE 0 AND"),
    ("CAUSED_BY allowed", SCHEMA, "CHECK(relation='INFORMED_BY')", "CHECK(relation IN ('INFORMED_BY','CAUSED_BY'))"),
    ("lot number check removed", SCHEMA, "CHECK(lot LIKE 'SIM-LOT-%')", ""),
    ("evidence status upgraded", "data/baseline/evidence_register.csv", "SECONDARY_ONLY", "VERIFIED_DIRECT"),
    ("matrix cell softened", "data/phase3/risk_matrix.csv", "3,3,REDUCE_FURTHER", "3,3,ACCEPTABLE"),
    ("foreign keys off", "src/regintel360/database.py", 'conn.execute("PRAGMA foreign_keys = ON")', 'conn.execute("PRAGMA foreign_keys = OFF")'),
    ("credit cap changed", "src/regintel360/risk_rules.py", "MAX_TOTAL_CREDIT = 3", "MAX_TOTAL_CREDIT = 9"),
    # Corrections made in baseline v1.1
    ("closure result not judged", RULES, "AFTER UPDATE ON capa WHEN NEW.status='CLOSED_SIMULATED'", "AFTER UPDATE ON capa WHEN 0"),
    ("closed CAPA: complaint unguarded", RULES, "AFTER UPDATE ON complaint WHEN EXISTS", "AFTER UPDATE ON complaint WHEN 0 AND EXISTS"),
    ("closed CAPA: evidence delete unguarded", RULES, "AFTER DELETE ON evidence_item WHEN EXISTS", "AFTER DELETE ON evidence_item WHEN 0 AND EXISTS"),
    ("early effectiveness stage allowed", RULES, "AFTER UPDATE ON capa WHEN NEW.status='EFFECTIVENESS_PENDING'", "AFTER UPDATE ON capa WHEN 0"),
    ("claim link trigger off", RULES, "BEFORE INSERT ON claim_link WHEN NOT EXISTS", "BEFORE INSERT ON claim_link WHEN 0 AND NOT EXISTS"),
    ("approver format check removed", SCHEMA, ROLE, ""),
    ("blank rationale allowed", SCHEMA, "TRIM(COALESCE(reporting_rationale,''),char(9,10,13,32))<>''", "reporting_rationale IS NOT NULL"),
    ("COMPLETE allowed in Phase 2 status", SCHEMA, "simulated_status IN ('NOT STARTED',", "simulated_status IN ('COMPLETE','NOT STARTED',"),
    ("a table is not STRICT", SCHEMA, ") STRICT;", ");"),
    ("blank record ID allowed", SCHEMA, "CHECK(TRIM(claim_id)<>'')", ""),
    ("R-09 check off", CHECKS, "interim revision missing\" for risk_id in risks_missing_interim_revision(conn)]", "interim revision missing\" for risk_id in []]"),
    ("lifecycle check off", CHECKS, "problems += lifecycle_problems(conn)", "problems += []"),
    ("wrong interim probability", "data/phase3/risk_revision.csv", "INTERIM_AFTER_SIGNAL,SIM-CAPA-001,4,2,", "INTERIM_AFTER_SIGNAL,SIM-CAPA-001,4,1,"),
    ("table label removed", "data/phase4/table_label.csv", "issue,PROJECT_ASSUMPTION", "issues,PROJECT_ASSUMPTION"),
    ("owner confirmation faked", "data/baseline/evidence_register.csv", ",No\r\n", ",Yes\r\n"),
    ("snapshot count changed", "data/snapshots/openfda_2026-12-29/2025_event_type.json", '"count": 4907', '"count": 4908'),
]


def run_one(mutation: tuple[str, str, str, str]) -> tuple[str, bool, str]:
    """Return (name, caught, last line of the test output)."""
    name, file, old, new = mutation
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "project"
        shutil.copytree(PROJECT_ROOT, copy, ignore=shutil.ignore_patterns(
            ".venv", "build", "local_snapshots", "__pycache__", "*.egg-info", ".pytest_cache"))
        text = (copy / file).read_bytes().decode()
        (copy / file).write_bytes(text.replace(old, new, 1).encode())
        lines = [f"{sha256(copy / listed)}  {listed}\n" for listed in read_manifest(copy)]
        (copy / "MANIFEST.sha256").write_text("".join(lines), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "-o", "pythonpath=src",
             "--ignore=tests/test_app.py"], cwd=copy, capture_output=True, text=True)
        failed = [line for line in result.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
        # Exit code 1 means tests failed. Any other code is a broken run, not a caught mutation.
        return name, result.returncode == 1, failed[0][:110] if failed else result.stdout.strip()[-110:]


if __name__ == "__main__":
    for name, file, old, _ in MUTATIONS:
        if old not in (PROJECT_ROOT / file).read_bytes().decode():
            sys.exit(f"{name}: text to change not found in {file}")
    with ThreadPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as pool:
        (_, control_failed, detail), *results = pool.map(run_one, [CONTROL, *MUTATIONS])
    if control_failed or "passed" not in detail:
        sys.exit(f"The undamaged copy does not pass, so no result counts: {detail}")
    for name, caught, detail in results:
        print(f"{'caught' if caught else 'MISSED':<8}{name:<42}{detail}")
    missed = [name for name, caught, _ in results if not caught]
    print(f"\n{len(results) - len(missed)} of {len(results)} mutations caught")
    sys.exit(bool(missed))
