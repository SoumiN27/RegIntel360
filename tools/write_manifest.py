"""Issue MANIFEST.sha256 for a new baseline version.

    python tools/write_manifest.py

Run this only after an approved change, with a new docs/baseline_version.txt and
a CHANGELOG.md entry. The loader never runs it, so an accidental edit still stops the build.
"""

from regintel360.manifest import CONTROLLED_FOLDERS, PROJECT_ROOT, sha256

SINGLE_FILES = ["CHANGELOG.md", "CLAUDE.md", "IMPLEMENTATION_SPEC.md", "RegIntel360_Phase3_Workbook.xlsx",
                "baselines/v1.0/MANIFEST.sha256"]

names = SINGLE_FILES + [
    path.relative_to(PROJECT_ROOT).as_posix()
    for folder in CONTROLLED_FOLDERS for path in (PROJECT_ROOT / folder).rglob("*")
    if path.is_file() and not path.name.startswith(".")]
lines = [f"{sha256(PROJECT_ROOT / name)}  {name}\n" for name in sorted(names)]
(PROJECT_ROOT / "MANIFEST.sha256").write_text("".join(lines), encoding="utf-8")
print(f"MANIFEST.sha256 written for {len(lines)} files")
