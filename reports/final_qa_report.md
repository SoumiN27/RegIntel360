# Final quality assurance report

App version 1.0.0, data baseline 1.1.0, 2026-12-29. RI360-PIVC is fictional.

**Result: the software is ready to show as an educational demonstrator.** All software checks below passed on a clean installation. This is software testing by an AI assistant for the project owner. It is not device testing, software validation or an independent audit.

## Results

| Check | Result | How |
|---|---|---|
| Automated tests | 221 of 221 passed | `pytest` on a clean copy |
| Acceptance cases | All 48 passed (82 of the 221 tests) | `pytest -m ac` |
| Seeded faults | 26 of 26 caught | `tools/mutation_check.py` |
| Controlled files | 98 of 98 hashes match | `shasum`, without project code |
| Original baseline v1.0 | 75 of 75 hashes match | `shasum` in `baselines/v1.0` |
| Risk scores | 16 of 16 agree between SQL and Python | Load report |
| Clean installation | Works from the README steps, about 20 seconds, no package conflicts | Python 3.13.11 on macOS |
| Browser interactions | 47 of 47 passed, with the outbound network blocked | Headless Chrome |
| Page layout, 10 pages | No error, no sideways page scroll, no request to outside servers | Chrome at 1440 px. Earlier also at 1280, 1100 and 390 px |
| Workbook formulas | 174 of 174 agree with the stored values, no error values | Recalculated with HyperFormula |
| Workbook data | 4,807 cells agree with the CSV files | Cell comparison |

## What was tried in the browser

- **Navigation:** all ten pages and the lifecycle links.
- **Filters and searches:** normal values, and values without a match. The page then says that nothing matches.
- **CAPA:** the close button is disabled. A forced closing attempt on a temporary copy is refused by the database.
- **Traceability:** 0 gaps in the project file, and all 5 planted gaps in test mode.
- **Damaged data:** after a change to one data file, the app names the file and shows no data.
- **Offline:** the app works. A new openFDA download fails with a clear message and leaves nothing behind.
- **Labels:** public, simulated and assumed data are marked on every page and in every exported row.

## Defects found and corrected in this phase

| Defect | Correction |
|---|---|
| A changed controlled file led to a technical error page | Clear message on every page, with a test |
| A failed openFDA download left an empty folder | The folder is created only after a complete download, with a test |
| Wide tables hid the status columns | Wrapped tables, so that the status is visible without sideways scrolling at 1280 px or wider |
| IDs and dates broke across lines, and some labels and charts were cut off | Layout corrected |
| The slide file listed parts that did not exist | File saved again. It passes the format check |

Three existing tests were adapted to the new tables. They check the same facts, and their counts are stricter. Five tests were added. No test was removed, and no controlled file was changed in this phase.

## Known limits

- **Evidence.** The owner has confirmed 0 of 70 claims. The AI-assisted check supports 69 and supports EU-17 only partly. US-19, EU-17 and IN-15 are "Not confirmed".
- **Device.** Every verification, validation and effectiveness activity is planned only. Every acceptance limit is "to be defined".
- **Open issues.** 14 of 25 issues are open, and the app lists them.
- **Not checked.** The slides and the workbook have not been viewed in PowerPoint and Excel. Both apps were tried on copies, but they did not finish opening the files, and the security settings were left alone. The slides passed a format check and were viewed through macOS Quick Look and a web viewer. The workbook was recalculated, compared with the CSV files and viewed through Quick Look. Windows, Linux, Safari and Firefox were not tested.
- **Narrow screens.** Below about 1100 px, some wide tables scroll inside their frame.
- **Not in the repository.** The browser, workbook and layout checks used temporary scripts. The other checks can be repeated with the commands in the README.
- **Software.** There is no login, signature or audit trail, and the software is not validated.

## Release preparation

After the owner approved v1.0.0, the MIT licence, the licence scope and the author's name were added. The app code, the controlled data and all verification statuses stayed the same. The automated tests, seeded faults, hash checks and browser checks were repeated on the release ZIP.
