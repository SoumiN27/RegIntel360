"""Labels, evidence sources, and the separation of public and simulated records."""

import pytest
from conftest import read_csv

from regintel360.checks import (
    dictionary_differences, fixture_values_found, orphan_claim_links, provenance_problems, tables_without_row_label)
from regintel360.manifest import PROJECT_ROOT


def test_schema_matches_the_data_dictionary(baseline):
    assert dictionary_differences(baseline, PROJECT_ROOT) == set()


def test_baseline_has_no_provenance_problems(baseline):
    assert provenance_problems(baseline) == []
    assert orphan_claim_links(baseline) == []


def test_table_labels_cover_exactly_the_tables_without_row_labels(baseline):
    assert tables_without_row_label(baseline) == {r[0] for r in baseline.execute("SELECT table_name FROM table_label")}
    assert len(tables_without_row_label(baseline)) == 13


@pytest.mark.parametrize("change, message", [
    ("UPDATE evidence_claim SET official_source_url = NULL WHERE claim_id = 'US-01'", "US-01: source"),
    ("UPDATE evidence_claim SET notes = 'see SIM-RSK-001' WHERE claim_id = 'US-01'", "public record mentions a simulated ID"),
    ("UPDATE capa SET title = 'Copied from BD Cathena'", "names a commercial product"),
    ("CREATE TABLE new_table (id TEXT, data_class TEXT); INSERT INTO new_table VALUES ('INV-1', 'SIMULATED')", "without SIM- prefix"),
    ("CREATE TABLE new_table (id TEXT, data_class TEXT); INSERT INTO new_table VALUES ('X-1', 'SIMULATED?')", "unknown label"),
    ("INSERT INTO claim_link VALUES ('risk_scenario', 'SIM-RSK-001', 'PM-03')", "must use public_sim_link"),
    ("CREATE TABLE unlabelled (id TEXT)", "rows need a label"),
])
def test_provenance_check_detects(baseline, change, message):
    baseline.executescript(change)
    assert any(message in problem for problem in provenance_problems(baseline))


def test_fixture_values_are_found_only_in_test_databases(baseline, with_fixtures):
    assert fixture_values_found(baseline) == []
    assert len(fixture_values_found(with_fixtures)) == 10  # one row in each fixture file


def test_nothing_is_recorded_as_performed_or_completed(baseline):
    for table in ("verification_activity", "validation_activity", "effectiveness_check"):
        assert {r[0] for r in baseline.execute(f"SELECT result_status FROM {table}")} == {"NOT_PERFORMED"}
    assert {r[0] for r in baseline.execute("SELECT criterion_status FROM design_input")} == {"TO_BE_DEFINED"}


def test_claims_that_are_only_secondary_support_no_record(baseline):
    linked = baseline.execute("""SELECT claim_id FROM claim_link JOIN evidence_claim USING (claim_id)
                                 WHERE verification_status IN ('SECONDARY_ONLY', 'UNVERIFIED')""").fetchall()
    assert linked == []


def test_public_recalls_match_the_phase2_source_file(baseline):
    source = {row["field"]: row for row in read_csv("data/baseline/signal_case.csv")}
    recalls = baseline.execute("SELECT * FROM public_recall ORDER BY recall_number").fetchall()
    for recall, column in zip(recalls, ("recall_a", "recall_b"), strict=True):
        for field, name in {"Recall number": "recall_number", "Event ID": "event_id", "Lot": "lot", "510(k)": "k_number",
                            "Firm initiated": "firm_initiated", "FDA posted": "fda_posted",
                            "Recall class": "recall_class", "FDA-determined cause": "fda_determined_cause"}.items():
            assert recall[name] == source[field][column]
        assert f"{recall['quantity_units']:,} units" == source["Quantity"][column]
