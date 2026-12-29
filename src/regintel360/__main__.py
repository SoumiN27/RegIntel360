"""Build the baseline database and print a load report: python -m regintel360"""

import argparse
import sys
from pathlib import Path

from regintel360.capa import open_gates
from regintel360.database import LoadError, build_file, connect
from regintel360.manifest import PROJECT_ROOT, baseline_version, read_manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the RegIntel 360 SQLite database.")
    parser.add_argument("--db", type=Path, default=PROJECT_ROOT / "build/regintel360.db")
    target = parser.parse_args().db

    try:
        counts = build_file(target)
    except LoadError as error:
        print(f"BUILD STOPPED: {error}", file=sys.stderr)
        return 1

    conn = connect(target, read_only=True)

    def value(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

    print("RegIntel 360 - educational demonstrator for a fictional device. Not a validated system.\n")
    for table, rows in counts.items():
        print(f"  {table:<28}{rows:>5}")
    print(f"\nDatabase:                    {target}")
    print(f"Controlled baseline:         v{baseline_version()}")
    print(f"Controlled files checked:    {len(read_manifest())}, all match MANIFEST.sha256")
    print(f"Tables / records:            {len(counts)} / {sum(counts.values())}")
    print(f"Foreign key violations:      {len(conn.execute('PRAGMA foreign_key_check').fetchall())}")
    print(f"Risk scores recalculated:    {value('SELECT SUM(matches) FROM v_risk_check')} of {counts['risk_scenario']} match "
          "(provisional project assumptions)")
    print(f"Traceability gaps:           {value('SELECT COUNT(*) FROM v_trace_gap')}")
    print(f"SIM-CAPA-001 blocked gates:  {', '.join(open_gates(conn, 'SIM-CAPA-001'))} (intended)")
    confirmed = value("SELECT COUNT(*) FROM evidence_claim WHERE confirmed_by_me = 'Yes'")
    print(f"Claims confirmed by owner:   {confirmed} "
          f"of {counts['evidence_claim']}")
    conn.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
