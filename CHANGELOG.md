# Baseline change log

RI360-PIVC is fictional. All complaints, risks and CAPA records are simulated, and all risk scores are project-defined assumptions. These changes correct project records and database rules. They are not evidence about any real device.

## v1.1.0 (2026-12-29)

Approved by the project owner as "Phase 4A.1". The original files are kept in `baselines/v1.0/`. Every changed row and cell is listed in `docs/baseline_changes.csv`.

### Simulated data

| Finding | Change | Reason |
|---|---|---|
| DF-01 | Nine rows added to `risk_revision.csv` for SIM-RSK-002, SIM-RSK-005 and SIM-RSK-014 | Rule R-09 applies to every risk that takes credit from a questioned control, not only the two risks first revised. Scores follow R-02, R-03 and R-05. |
| DF-02 | SIM-RSK-002, SIM-RSK-005 and SIM-RSK-014 linked to SIM-CAPA-001. One sentence added to the problem statement | SIM-CMP-007 was in the CAPA, but its risk (SIM-RSK-002) was not. The other two risks use the same questioned controls. Gate G-07 now asks for five risk reviews instead of two. |
| DF-03 | CAPA status changed from EFFECTIVENESS_PENDING to ACTION_IN_PROGRESS | Six of its eight actions are still planned. |
| DF-04 | No data changed. Issue I-23 added | Two complaints passed their stored 15-day dates while the decision was pending. This stays visible as a weak point in the scenario. The limits apply only to reportable events. |
| DF-05 | Claim US-20 moved from readiness item RC-03 to RC-04 | US-20 covers summaries, certifications and statements, which belong to the submission content, not to labels. |

The 16 rows of the risk register did not change.

### Schema and rules

Every change is stricter than v1.0. No check, trigger or gate was removed.

| Finding | Change |
|---|---|
| DB-01 | New triggers judge a CAPA after every update, and after every change to the ten tables its gates read. G-01, G-03 and G-08 reject blank text. G-03 also needs a recorded root cause. Role names have a fixed format, so the owner cannot approve under another spelling. |
| DB-02 | A decided complaint needs a rationale that is not blank. |
| DB-03 | `readiness_item.simulated_status` accepts only the three values in use. |
| DB-04 | Text record IDs cannot be NULL or blank. This includes `qms_link.table_name`, found by the new test. Six more simulated tables require the SIM- prefix. `comparator` has a primary key. |
| DB-05 | Tables are STRICT, so text cannot enter a number column. Simulated dates must be real dates, and reporting dates must equal the received date plus 30 or 15 days. Triggers check `claim_link.owner_id`. |
| DF-03 | A trigger blocks EFFECTIVENESS_PENDING while an action is not completed. |

### Labels and evidence

- `table_label` gives a data class to the 13 tables whose rows had none. Where a table mixes sources, it takes the weaker label.
- `ai_source_check` records an AI-assisted reading of the cited sources for the 70 claims. No claim's text, status or `confirmed_by_me` value changed.
- `data/snapshots/openfda_2026-12-29/` holds the openFDA responses with queries, times, hashes and limits. All Phase 2 counts can be recalculated from it. The only edit is one contact field removed from each of the two recall responses.
- Issues I-19 to I-25 added.

### Documents

- Data dictionary: regenerated from the schema. The v1.0 descriptions were kept.
- `acceptance_cases.csv`: AC-36 to AC-48 added. AC-01 to AC-35 are unchanged.
- `load_order.csv`: two tables added.
- Specification and workbook: updated to match.

### Still open

- The owner has confirmed none of the 70 claims, and all 10 reading tasks are open.
- US-19, EU-17 and IN-15 keep the status SECONDARY_ONLY (see I-24).
- Acceptance limits stay "to be defined". No verification, validation or effectiveness check was performed.

## v1.0 (2026-12-29)

Original Phase 3 package. SHA-256 of its `MANIFEST.sha256`:
`254a056538ad9c42fe5a912e954db0fbcc3516184ee2525dca6b98925e9b64d0`
