"""Shared pytest fixtures. Every test gets its own temporary database."""

import csv
import shutil

import pytest

from regintel360.database import build_in_memory
from regintel360.manifest import PROJECT_ROOT, read_manifest, sha256

CASE_IDS = pytest.StashKey[set]()


def read_csv(relative_path):
    with open(PROJECT_ROOT / relative_path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture
def baseline():
    """The controlled data only, as the app will see it."""
    conn = build_in_memory()
    yield conn
    conn.close()


@pytest.fixture
def with_fixtures():
    """The controlled data plus the planted gap-test records."""
    conn = build_in_memory(include_fixtures=True)
    yield conn
    conn.close()


@pytest.fixture
def closable(baseline):
    """SIM-CAPA-001 with every gate satisfied by TEST_FIXTURE values. Test databases only."""
    baseline.executescript("""
        UPDATE complaint SET investigation_status = 'COMPLETED_SIMULATED';
        UPDATE complaint SET reporting_decision = 'NOT_REPORTABLE_SIMULATED', reporting_rationale = 'TEST_FIXTURE'
            WHERE reporting_decision = 'PENDING';
        UPDATE capa SET root_cause_status = 'CONFIRMED';
        UPDATE capa_action SET status = 'COMPLETED_SIMULATED';
        UPDATE evidence_item SET evidence_status = 'TEST_FIXTURE' WHERE evidence_status = 'MISSING';
        UPDATE verification_activity SET result_status = 'TEST_FIXTURE_PASS'
            WHERE ver_id IN (SELECT ver_id FROM capa_action);
        UPDATE effectiveness_check SET result_status = 'TEST_FIXTURE_PASS';
        UPDATE risk_revision SET status = 'APPROVED_SIMULATED' WHERE revision_type = 'POST_CAPA_TARGET';
        UPDATE nonconformance SET status = 'CLOSED';
    """)
    return baseline


@pytest.fixture
def project_copy(tmp_path):
    """A disposable copy of the controlled files, so tests can damage it safely."""
    root = tmp_path / "project"
    for name in [*read_manifest(), "MANIFEST.sha256"]:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PROJECT_ROOT / name, root / name)
    return root


@pytest.fixture
def edit_copy(project_copy):
    """Change text in a copied file and re-sign the copy's manifest, to test the checks behind it."""
    def edit(relative_path, old, new):
        path = project_copy / relative_path
        text = path.read_text(encoding="utf-8")
        assert text.count(old) == 1, f"{old!r} must occur exactly once"
        path.write_text(text.replace(old, new), encoding="utf-8")
        lines = [f"{sha256(project_copy / name)}  {name}" for name in read_manifest(project_copy)]
        (project_copy / "MANIFEST.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
        return project_copy
    return edit


@pytest.hookimpl(tryfirst=True)
def pytest_collection_modifyitems(config, items):
    """Record which acceptance cases have a test, before any -k filter removes some."""
    config.stash[CASE_IDS] = {m.args[0] for item in items for m in item.iter_markers("ac")}


@pytest.fixture
def collected_case_ids(request):
    return request.config.stash[CASE_IDS]
