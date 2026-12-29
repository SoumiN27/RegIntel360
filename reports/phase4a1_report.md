# Phase 4A.1 report: baseline v1.1.0

Date: 2026-12-29. RI360-PIVC is fictional. Complaints, risks and CAPA records are simulated, and all risk scores are project-defined assumptions. "Passed" below means that a software test passed. No device test was performed.

## Decision

Phase 4B can go ahead. The two critical defects, DF-01 and DB-01, are corrected and covered by tests.

## Findings

| ID | Result |
|---|---|
| DF-01 | Corrected. Rule R-09 now covers all five risks that use the questioned shield controls |
| DF-02, DF-03 | Corrected. All five complaints in the CAPA have their risk linked, and the status fits the actions |
| DF-04 | Kept as a visible weak point in the scenario (issue I-23) |
| DF-05 | Corrected. Claim US-20 moved from RC-03 to RC-04 |
| DB-01 | Corrected. No SQL form that was tried can close a blocked CAPA or break a closed one |
| DB-02 to DB-05 | Corrected in the schema |
| DOC-01 to DOC-04 | Corrected in the dictionary, specification and app. `signal_case.csv` stays a cross-check file that is not loaded, and a test compares it with `public_recall` |
| Labels | Corrected. All 55 tables have a data class for their rows |
| openFDA snapshot | Added. It reproduces every Phase 2 count |

Two more problems were found and corrected during the work. `qms_link.table_name` accepted blank text, and the P1 score of an interim risk revision was never recalculated.

## Risk changes

The 16 register rows did not change. These interim levels are new:

| Risk | Level relied on in v1.0 (target) | Current level in v1.1 (interim) | Probability of harm |
|---|---|---|---|
| SIM-RSK-002 | ACCEPTABLE | REDUCE_FURTHER | 1 to 2 |
| SIM-RSK-005 | REDUCE_FURTHER | REDUCE_FURTHER | 1 to 2 |
| SIM-RSK-014 | REDUCE_FURTHER | REDUCE_FURTHER | 1 to 2 |

SIM-RSK-001 and SIM-RSK-003 already had interim revisions. Gate G-07 now asks for five risk reviews instead of two. The CAPA is still blocked at G-02 to G-09.

## Baseline

| Check | v1.0 | v1.1.0 |
|---|---|---|
| Files in the manifest | 75, all match | 98, all match |
| Tables and records | 53 and 766 | 55 and 868 |
| Foreign key violations | 0 | 0 |
| Risk rows that match the recalculation | 16 of 16 | 16 of 16 |
| Traceability gaps, baseline and test mode | 0 and 5 | 0 and 5 |

The v1.0 files are in `baselines/v1.0/` and still match their own manifest. The 15 Phase 2 files are identical in both versions.

## Tests

| Run | Result |
|---|---|
| Original acceptance cases AC-01 to AC-35 | 35 of 35 passed |
| New acceptance cases AC-36 to AC-48 | 13 of 13 passed |
| Full suite, including 30 app tests | 216 passed, none skipped or expected to fail |
| Full suite in a clean copy with a new environment | 216 passed |
| Mutation check | 26 of 26 caught, and the undamaged copy passed |

- The five tests that were expected to fail in Phase 4A were kept and now pass.
- The text of the 35 original cases did not change. The test for AC-06 also checks that the CAPA status stays the same after a refused closure. That expected value is now ACTION_IN_PROGRESS, because DF-03 corrected the status.
- The first mutation run missed two of 25. One showed that the original closure trigger had no test of its own, so one was added. The other changed nothing, because STRICT tables already reject NULL keys, and it was replaced.

## Source checks

An AI tool read the cited sources on 2026-12-29. It found support for 69 of 70 claims and partial support for EU-17. This is not the owner's verification. No claim's status changed, and all 70 still show "No" for owner confirmation. Limits of each check are in `data/phase4/ai_source_check.csv`.

Three claims stay "Not confirmed" until the owner decides:

- **US-19:** FDA's list of withdrawn guidance shows the design control guidance as withdrawn on 2026-02-02.
- **IN-15:** the Gazette notices G.S.R. 743(E) and 744(E) are final rules dated 2026-08-14.
- **EU-17:** the EU proposal is still in progress. Parliament took a first-reading decision on 2026-12-16. The Council's page could not be opened.

One small point: IN-12 cites PDF page 75, but Rule 89 begins on page 74.

## Remaining limits

- All 10 reading tasks are open. Tasks 1 to 6 are marked as blocking the next phase. The app was built because the owner asked for it, and it shows these tasks as open.
- Acceptance limits are "to be defined". Nothing was verified, validated or checked for effectiveness.
- There are no logins, signatures or audit trail. Someone who can edit the database file can remove a trigger, unlink a record before closure or reopen a CAPA.
- The openFDA problem lists hold the 100 most frequent terms.
- The workbook was edited by script and not opened in Excel. Its formulas are unchanged, and its stored results were copied from v1.0.

## Files

- **Changed controlled files:** 6 data files, 3 files in `docs/`, 2 schema files, the specification and the workbook. Every row and cell is in `docs/baseline_changes.csv`, and the reasons are in `CHANGELOG.md`.
- **Unchanged:** `CLAUDE.md`, all Phase 2 data and the risk register.
