# Phase 4A findings

> History. These findings describe baseline v1.0. All of them were handled in v1.1.0: see [phase4a1_report.md](phase4a1_report.md).

Found while building the loader on 2026-12-29. No controlled file was changed. Each finding needs the owner's decision.
Risk scores are provisional project assumptions. All complaint, risk and CAPA records are simulated.

## Data findings

| ID | Finding | Evidence | Suggested decision |
|---|---|---|---|
| DF-01 | Rule R-09 is not applied to every risk that uses the questioned shield controls. SIM-RSK-002, SIM-RSK-005 and SIM-RSK-014 still take credit from SIM-CTL-001 or SIM-CTL-002 and have no interim revision. | `link_risk_control`, `risk_revision`. Without the credit, SIM-RSK-002 goes from an ACCEPTABLE target to REDUCE_FURTHER. The other two stay at REDUCE_FURTHER, with probability 2 instead of 1. | Add interim revisions, or record why these credits stand. |
| DF-02 | SIM-CMP-007 is linked to the CAPA, but its risk, SIM-RSK-002, is not. The problem statement does not mention this complaint either. Gate G-07 therefore does not ask for a review of SIM-RSK-002. | `link_capa_complaint`, `link_capa_risk`, `capa` | Link the risk, or explain why the complaint is included. |
| DF-03 | The CAPA status is EFFECTIVENESS_PENDING, but 6 of its 8 actions are still PLANNED. | `capa`, `capa_action` | ACTION_IN_PROGRESS would fit the records better. |
| DF-04 | When the CAPA opened on 2026-05-22, the stored EU and India 15-day dates of two complaints had passed with the decision still PENDING: SIM-CMP-003 (2026-05-14) and SIM-CMP-006 (2026-05-20). | `complaint` | Confirm this is part of the scenario and say so in the app. |
| DF-05 | Readiness item RC-03 (labels and instructions) is linked to claim US-20, which covers summaries, certifications and statements, not labels. | `claim_link`, `evidence_claim` | Check the intended item. |

## Documentation findings

| ID | Finding | Effect |
|---|---|---|
| DOC-01 | The data dictionary marks `complaint.reporting_rationale` as required. The schema needs it only after a decision, and 5 baseline complaints leave it blank. | The loader follows the schema. This is the only accepted dictionary difference. |
| DOC-02 | The specification calls `public_sim_link` the only table joining public and simulated records. `claim_link` also joins regulatory claims to simulated risks, design inputs and the CAPA. | The loader enforces the narrower rule that the data follows: recall and openFDA claims (PM-) may use `public_sim_link` only. |
| DOC-03 | There are two signal rules: SR-01 (3 complaints in 90 days, or an alleged injury) and step 15 of `openfda_method.csv` (share of reports above a preset threshold). No threshold is set. | Name them separately in the app. |
| DOC-04 | `signal_case.csv` is not in the load order, so its table is not in the database. | A test compares `public_recall` with it. |

## Database rule limits

The rules in `schema/` are controlled, so they were not changed. The first four have a test marked `xfail`.

| ID | Limit | Current protection |
|---|---|---|
| DB-01 | One `UPDATE` can close a CAPA and break a gate at the same time, for example by making the owner the approver. `trg_capa_close` reads the record as it was before the update. | `close_capa()` changes the status only. A direct SQL statement can still do this. Suggested fix: an additional AFTER UPDATE trigger. |
| DB-02 | An empty text passes the reporting rationale check, so gate G-08 can pass without a rationale. | The loader turns blanks into NULL. A form in the app would need its own check. |
| DB-03 | `readiness_item.simulated_status` has no CHECK and accepts COMPLETE. AC-27 is met by `readiness_overlay`, which does have one. | The manifest protects the CSV. |
| DB-04 | SQLite allows a NULL text primary key. | The loader rejects blank keys. |
| DB-05 | SQLite accepts text in number columns and impossible dates such as 2026-02-31. `claim_link.owner_id` cannot have a foreign key. | The loader checks all three. |

## Risks for Phase 4B

1. Twelve tables have no `data_class` column, but every exported row must carry a label. The label for each table needs the owner's decision: `class_pathway`, `claim_link`, `comparator`, `device_profile`, `eu_class_decision`, `issue`, `openfda_method`, `public_sim_link`, `qms_process`, `readiness_item`, `standard`, `verification_task`.
2. The package has openFDA totals but no raw JSON snapshot, query log or hash, which `openfda_method.csv` step 10 asks for. The public counts cannot be reproduced offline yet.
3. `confirmed_by_me` is "No" for all 70 claims, and all 10 reading tasks are open (issue I-17). Six of them are marked as blocking the next phase. Only the owner can do this.
4. The app should open the database read-only and demonstrate blocked closure on an in-memory copy.
