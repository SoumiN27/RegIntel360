# RegIntel 360

**A working regulatory and quality file for one fictional peripheral IV catheter.**

An independent, LLM-assisted biomedical engineering portfolio project by **Soumi Nath**, M.Tech Biomedical Science and Engineering, IIT Guwahati.

It connects public US, EU and Indian requirements to risk management, design controls, complaints and CAPA, and it refuses conclusions that the evidence does not support.

> **Educational demonstrator.** The device RI360-PIVC does not exist. This is not a validated quality system. No approval, certification, compliance or completed device testing is claimed. Complaints, risks and CAPA records are simulated, and all risk scores are project-defined assumptions.

![Overview page](portfolio/screenshots/01_overview.png)

## The problem

One complaint can affect a risk estimate, a risk control, a design input, a reporting decision and a CAPA. If these records sit in separate files, a broken link or an unsupported closure is easy to miss.

## Objectives

1. Collect the main requirements for one device in three markets, with a source and a status for each statement.
2. Build a risk file and FMEA whose levels follow written rules.
3. Trace each user need to design inputs, outputs, controls, verification and validation.
4. Feed post-market signals back into the risk file and into a CAPA.
5. Keep public evidence, simulated records and assumptions visibly apart.
6. Show by testing that the software rules work.

## What it does

| Page | What you see |
|---|---|
| Overview | The lifecycle from complaint to risk update, with the current status of each step |
| Evidence | 70 public claims with section, link, date and three separate checks. 25 recorded issues, 14 of them open |
| Classification | US Class II, EU Class IIa, India Class B, with the reasoning and the remaining doubts |
| Risk | 16 simulated risks before controls, as planned, and after a field signal |
| FMEA | 14 failure modes. Action priority is kept apart from risk level |
| Traceability | One risk followed through the whole file, 12 gap rules, and a test mode with 5 planted errors |
| Post-market | 23,200 public openFDA reports from 2021 to 2025 with their limits, and 8 simulated complaints |
| CAPA | 10 closure gates. 8 are blocked, and the database refuses closure |
| Readiness and QMS | 20 submission items and 24 quality processes, with what is missing |
| Export | One Excel file in which every row carries its data label |

| | |
|---|---|
| ![Risk matrix](portfolio/screenshots/05_risk_matrix.png) | ![Traceability](portfolio/screenshots/09_traceability_thread.png) |
| ![Closure refused](portfolio/screenshots/14_capa_closure_refused.png) | ![Evidence](portfolio/screenshots/02_evidence_claims.png) |

All 16 screenshots: [portfolio/screenshots](portfolio/screenshots).

## Install and open

You need Python 3.11 or later. Run each command from the project folder (macOS or Linux).

```bash
python3 -m venv .venv
```

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
```

```bash
.venv/bin/python -m pip install --no-deps -e .
```

```bash
.venv/bin/python -m streamlit run app.py
```

Then open http://localhost:8501. Press Ctrl+C in the terminal to stop. After installation the app needs no internet connection.

On Windows, use `.venv\Scripts\python` instead of `.venv/bin/python`. Windows has not been tested.

## Architecture

![System architecture](portfolio/diagrams/architecture.png)

1. `manifest.py` compares every controlled file with `MANIFEST.sha256`. One changed, missing or unlisted file stops the build, and the app shows no data.
2. `database.py` loads the CSV files into SQLite in one transaction, with foreign keys on.
3. `checks.py` checks links, labels, evidence sources, row counts and the data dictionary.
4. `risk_rules.py` recalculates the risk scores in Python. A database view does the same in SQL, and the two must agree.
5. `capa.py` asks for a CAPA closure. The database triggers make the decision.

| Folder | Content |
|---|---|
| `data/`, `docs/`, `schema/` | Controlled files, baseline v1.1.0. The code never edits them |
| `baselines/v1.0/` | The original baseline, unchanged |
| `src/regintel360/` | Loader, checks, risk rules, CAPA closure, snapshot reader, export |
| `app.py`, `app_pages/`, `assets/` | The Streamlit app, one file for each page |
| `tests/`, `tools/` | Tests, openFDA snapshot, manifest, baseline comparison, mutation check |
| `reports/` | Final quality report and the findings of earlier phases |
| `portfolio/` | Report, summary, slides, diagrams and screenshots |

## Method

![Regulatory and quality lifecycle](portfolio/diagrams/lifecycle.png)

- **Evidence.** Each claim shows how its source was read, the result of an AI-assisted check, and the owner's own confirmation. These never overwrite each other.
- **Risk.** Levels come from a matrix, not from severity times probability. Information for safety earns no credit, controls never lower severity, and a questioned control loses its credit.
- **CAPA.** Closure needs investigations, a confirmed cause, completed actions, test results, effectiveness evidence, reporting decisions, an updated risk file and an independent approver.
- **Labels.** Every table and every exported row is marked as public source, simulated, or project assumption.

## Test results

These are software tests. They say nothing about the safety or performance of a physical device.

| Check | Result |
|---|---|
| Automated tests, covering all 48 acceptance cases | 221 of 221 passed |
| Deliberate faults that the tests must notice | 26 of 26 noticed |
| Controlled files that match their recorded hash | 98 of 98 |
| Browser checks in Chrome with the network blocked | 47 of 47 passed |
| Workbook formulas recalculated by a second engine | 174 of 174 agree |

Details and limits: [reports/final_qa_report.md](reports/final_qa_report.md).

```bash
.venv/bin/python -m pytest
```

```bash
.venv/bin/python -m pytest -m ac -v
```

```bash
.venv/bin/python tools/mutation_check.py
```

```bash
shasum -a 256 -c MANIFEST.sha256
```

## Limitations

- **The owner has confirmed 0 of 70 claims by personal reading.** An AI-assisted check supports 69 and supports EU-17 only partly. US-19, EU-17 and IN-15 rest on secondary sources.
- ISO standards were not read or reproduced. Clause numbers are study pointers.
- No device, test, clinical evaluation or submission exists. Every acceptance limit is still "to be defined".
- openFDA counts are reports received. They are not failure rates, and they show no cause.
- Nothing is inferred about any real manufacturer's root cause or corrective action.
- There are no logins, electronic signatures or audit trail. Someone who can edit the database file can get around its rules.
- Code, documents and source checks were produced with AI assistance under the owner's direction. The owner is Soumi Nath.

## Documents

- [Technical report (PDF)](portfolio/RegIntel360_Technical_Report.pdf)
- [Executive summary (PDF)](portfolio/RegIntel360_Executive_Summary.pdf)
- [Presentation (PowerPoint)](portfolio/RegIntel360_Presentation.pptx)
- [Data sources, reuse terms and licence scope](DATA_SOURCES.md)
- [Change log](CHANGELOG.md) and [specification](IMPLEMENTATION_SPEC.md)

## Changing the baseline

1. Edit the controlled file and add an entry to `CHANGELOG.md`.
2. Set the new version in `docs/baseline_version.txt`.
3. Run `tools/compare_baselines.py --write`, then `tools/write_manifest.py`.
4. Run all tests.

## Licence and attribution

Original project code: [MIT licence](LICENSE), copyright (c) 2026 Soumi Nath.

The MIT licence does not cover openFDA data, regulatory sources, standards or other third-party material. Their own terms apply. It also does not cover the simulated records and portfolio documents. See [DATA_SOURCES.md](DATA_SOURCES.md).

Adverse event and recall data provided by the U.S. Food and Drug Administration (https://open.fda.gov). FDA, the other authorities named here and IIT Guwahati have not reviewed or endorsed this project.
