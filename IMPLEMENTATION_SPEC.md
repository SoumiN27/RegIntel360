# RegIntel 360: implementation specification (Phase 4 input)

Baseline v1.1.0. Changes since v1.0 are explained in `CHANGELOG.md`.

Educational demonstrator for one fictional device, RI360-PIVC. It is not a validated quality system. It claims no approval, certification, compliance or completed testing.

## 1. Build rules

1. `data/` is the controlled baseline. The app never writes to it. Check `MANIFEST.sha256` before the first load. The original baseline stays unchanged in `baselines/v1.0/`. Any later change needs a new version, a new manifest and a change log entry.
2. Create the database from `schema/schema.sql`, then `schema/rules.sql`. Load files in the order given in `docs/load_order.csv`, then each addendum. Load blank cells as NULL.
3. Run `PRAGMA foreign_keys = ON` on every connection.
4. Never relax a CHECK constraint to make data fit. There is deliberately no PASS result, no COMPLETE readiness status and no CAUSED_BY relation.
5. Do not add regulatory statements in code. Every one comes from `evidence_claim`, shown with its section, link, date and verification status.
6. Never write that a record is compliant, approved, certified or validated.

Stack: Python 3.11+, Streamlit, SQLite 3.37+ (standard library), pandas, openpyxl, pytest.

## 2. Data classes

| Class | Colour | Label shown |
|---|---|---|
| PUBLIC_EVIDENCE | Blue | Public source, link and date checked |
| SIMULATED | Amber | SIMULATED - not real data |
| PROJECT_ASSUMPTION | Grey | Project assumption |

- Show the label on every page and in every exported row. A row uses its own `data_class`. Tables without that column take their label from `table_label`.
- Recalls and openFDA claims (`PM-`) reach simulated records only through `public_sim_link`. Its only relation is INFORMED_BY.
- `claim_link` shows the regulatory basis of a record. It must not hold a `PM-` claim.
- `ai_source_check` records AI-assisted reading of the cited sources. It is not the owner's verification. It never changes `verification_status` or `confirmed_by_me`, and the app must show the three separately.
- Show recalls only on the evidence page. Never show a commercial name beside RI360-PIVC scores, complaints or CAPA records.
- Do not suggest anything about a real firm's root cause, CAPA or its effectiveness.

## 3. Relationships

```mermaid
erDiagram
  user_need }o--o{ design_input : link_need_input
  user_need }o--o{ validation_activity : link_need_validation
  design_input }o--o{ design_output : link_input_output
  design_input }o--o{ verification_activity : link_input_verification
  risk_scenario }o--o{ risk_control : link_risk_control
  risk_control }o--o{ design_input : link_control_input
  risk_control }o--o{ verification_activity : link_control_verification
  risk_scenario ||--o{ fmea_line : has
  risk_scenario ||--o{ complaint : linked
  risk_scenario ||--o{ risk_revision : history
  capa }o--o{ complaint : link_capa_complaint
  capa }o--o{ nonconformance : link_capa_ncr
  capa }o--o{ risk_scenario : link_capa_risk
  capa ||--o{ capa_action : has
  capa ||--o{ effectiveness_check : has
  capa_action ||--o{ evidence_item : needs
  effectiveness_check ||--o{ evidence_item : needs
  evidence_claim ||--o{ claim_link : supports
  evidence_claim ||--o{ public_sim_link : informs
```

All columns, keys and checks are in `docs/data_dictionary.csv`.

## 4. Calculation rules (all project-defined)

| Rule | Definition |
|---|---|
| R-02 | Probability of harm = max(1, P1 - shift). Shift is HIGH 0, MEDIUM 1, LOW 2 |
| R-03 | Level = `risk_matrix` lookup. Never multiply severity by probability |
| R-04 | HIGH if UNACCEPTABLE, or if S >= 4 and REDUCE_FURTHER. MEDIUM for other REDUCE_FURTHER. LOW for ACCEPTABLE |
| R-05 | Target P1 = max(1, P1 - min(3, sum of credits)). Information for safety has credit 0 |
| R-06 | A target is not a residual risk until verified. If it is not ACCEPTABLE, benefit-risk is REQUIRED_NOT_PERFORMED |
| R-07 | FMEA priority: HIGH if S >= 4 and (O >= 3 or D >= 4). MEDIUM if S >= 4, or if S = 3 and O >= 3. Otherwise LOW |
| R-08 | Controls do not lower severity |
| R-09 | A field signal suspends the credit of the control it questions, for every risk that takes credit from that control. Each one gets an interim revision |
| SR-01 | Signal: 3 or more complaints with one problem code in 90 days, or any alleged injury |

SR-01 applies to simulated complaints. Step 15 of `openfda_method.csv` is a different rule, for shares of openFDA reports. It has no threshold, so it is not applied.

`v_risk_check` recalculates the register independently. Every row must have `matches = 1`.

`rpn_reference` is for comparison only. Show it with the note "no threshold". SIM-FMEA-011 (RPN 20, HIGH) and SIM-FMEA-006 (RPN 30, MEDIUM) show why RPN does not set the order.

## 5. CAPA closure

- `v_capa_gate` returns one row per gate. A gate passes when `blockers = 0`.
- Triggers reject closure while any gate is blocked, and reject creating a CAPA as closed. The UI disables the button and lists the open gates; the database remains the final control.
- In the shipped data, G-02 to G-09 are blocked. This is intended, because the evidence does not exist.
- TEST_FIXTURE values are allowed only in pytest databases, never in the app.
- The gates are checked before and after every update of the CAPA, and after every change to a table that a gate reads. One statement cannot close a CAPA and break a gate, and a closed CAPA cannot lose a gate later.
- A CAPA can move to EFFECTIVENESS_PENDING only when all its actions are completed. Every complaint linked to a CAPA has its risk linked too.
- The owner and approver must be different roles, written as `SIM-ROLE-` and capital letters.
- Limit: there are no logins, signatures or audit trail. Someone who can edit the database file can remove a trigger, unlink a record before closure or reopen a CAPA. Make closed records read-only in the UI.

## 6. Traceability

- `v_trace_gap` applies rules T-01 to T-12. The baseline returns 0 rows.
- Gap-test mode builds a separate in-memory database, adds `data/fixtures/`, and shows a "TEST MODE" banner. It must return exactly the 5 rows in `_expected_gaps.csv`.

## 7. Pages

| Page | Must show |
|---|---|
| 1. Overview | Device profile, disclaimer, live counts |
| 2. Evidence | Claims filtered by market and status, AI-assisted check and personal confirmation in separate columns, both recalls, issues |
| 3. Classification | Three markets, EU decision steps, residual uncertainty |
| 4. Risk | Register, matrix, initial, interim and target levels, controls |
| 5. FMEA | Action priority and risk level in separate columns, with an explanation |
| 6. Traceability | Matrix, gap list, gap-test mode |
| 7. Post-market | openFDA counts labelled "reports received", complaint signal |
| 8. CAPA | Case, hypotheses, evidence, gate results, blocked closure |
| 9. Readiness and QMS | Phase 2 and Phase 3 status side by side; clauses marked "Confirm" stay marked |
| 10. Export | Excel export with labels on every row |

Build order: loader and tests, then pages 4, 6 and 8, then 2, 3 and 5, then 7, 9, 1 and 10.

## 8. openFDA

Follow `openfda_method.csv`. The app reads the controlled snapshot in `data/snapshots/` by default. A live refresh writes a new folder in `local_snapshots/`, outside the controlled files, and never overwrites an old one. Show counts and shares of reports only. Do not show rates, brand rankings or causes.

## 9. Acceptance

Turn the 48 rows of `docs/acceptance_cases.csv` into pytest tests. AC-01 to AC-35 are the original cases, unchanged. AC-36 to AC-48 cover the defects corrected in v1.1. All must pass before any page is built, and again before release. Display rules: SECONDARY_ONLY claims appear only as "Not confirmed", and VERIFIED_EXTRACT claims carry "Read from an extract".

## 10. Out of scope

Logins, electronic signatures, AI features, predictive scoring, and depth on the insulin pen and glucose system.
