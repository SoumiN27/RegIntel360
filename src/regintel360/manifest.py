"""Check the controlled files against MANIFEST.sha256."""

import hashlib
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CONTROLLED_FOLDERS = ("data", "docs", "schema")
ARCHIVE = PROJECT_ROOT / "baselines/v1.0"  # the original baseline, never changed


def read_manifest(root: Path = PROJECT_ROOT) -> dict[str, str]:
    """Return {relative path: expected SHA-256}."""
    entries = {}
    for line in (root / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if line.strip():
            digest, name = line.split(maxsplit=1)
            entries[name.lstrip("*")] = digest
    return entries


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def baseline_version(root: Path = PROJECT_ROOT) -> str:
    return (root / "docs/baseline_version.txt").read_text(encoding="utf-8").strip()


def manifest_problems(root: Path = PROJECT_ROOT) -> list[str]:
    """List changed, missing and unlisted controlled files. Empty means intact."""
    expected = read_manifest(root)
    problems = []
    for name, digest in expected.items():
        path = root / name
        if not path.is_file():
            problems.append(f"missing: {name}")
        elif sha256(path) != digest:
            problems.append(f"changed: {name}")

    for folder in CONTROLLED_FOLDERS:
        for path in sorted((root / folder).rglob("*")):
            name = path.relative_to(root).as_posix()
            if path.is_file() and not path.name.startswith(".") and name not in expected:
                problems.append(f"not in manifest: {name}")
    return problems
