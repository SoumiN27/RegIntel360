# Data sources and reuse

Checked on 2026-12-29. This is a summary for readers, not legal advice.

## What this repository contains

| Content | Origin | What is included |
|---|---|---|
| Complaints, risks, FMEA, design file, CAPA, readiness records | Invented for this project | Everything. No real complaint, patient or company record |
| 70 regulatory claims | Public sources in the US, EU and India | Short paraphrases (at most 219 characters) with section and link. No source document is copied |
| openFDA snapshot, `data/snapshots/` | US Food and Drug Administration | 16 API responses: report counts, one classification record and two recall records |
| ISO standards | Not used as text | Only standard numbers, titles and clause pointers |

## Reuse terms of the sources

| Source | Terms | How the project handles them |
|---|---|---|
| openFDA | [CC0 1.0, credit requested but not required](https://open.fda.gov/terms/). GMDN content is excluded | Data provided by the U.S. Food and Drug Administration (https://open.fda.gov). The snapshot has no GMDN content. FDA does not endorse this project |
| US regulations and FDA pages | [Works of the US Government have no US copyright (17 U.S.C. 105)](https://www.law.cornell.edu/uscode/text/17/105). Third-party material can be an exception. The eCFR site's own terms could not be opened | Paraphrased and linked |
| EUR-Lex | [EU-owned content under CC BY 4.0, with the source acknowledged](https://eur-lex.europa.eu/content/legal-notice/legal-notice.html). Read through a search summary, because the page did not load | Paraphrased and linked. Source: EUR-Lex, European Union |
| European Commission guidance (MDCG) | [Commission reuse policy, Decision 2011/833/EU](https://eur-lex.europa.eu/eli/dec/2011/833/oj) | Paraphrased and linked |
| CDSCO, India | [Copying needs CDSCO's permission, and the source must be acknowledged](https://cdsco.gov.in/opencms/opencms/en/Copyright-Policy/) | No file or passage is copied. The project states facts in its own words, with a link |
| Consultancy and news pages (3 claims) | Copyright of their owners | One-sentence paraphrase and link, marked "Not confirmed" |

## Personal data

- One contact field was removed from each of the two recall responses. The remaining recall text still contains the recalling company's public customer-support contacts, as published by FDA.
- Adverse event data are yearly counts. There are no patient or reporter details.

## Real companies

Two public recalls name a real manufacturer. They appear only on the Evidence page. The project infers nothing about that company's root causes, corrective actions or compliance. Product names belong to their owners.

## What the MIT licence covers

The [MIT licence](LICENSE) applies to the original project code by Soumi Nath: `app.py`, `app_pages/`, `assets/`, `src/`, `tests/`, `tools/`, `schema/` and the project configuration files.

It does not apply to:

| Material | Terms |
|---|---|
| openFDA responses in `data/snapshots/`, and counts taken from them | The openFDA terms above (CC0 1.0) |
| Regulations, guidance, class lists and official pages that the claims cite | The terms of each source above. The project holds only short paraphrases and links |
| ISO and other standards | Copyright of their publishers. Nothing is reproduced |
| Python packages in `requirements.txt` | Their own licences. They are installed separately and are not included here |
| Company and product names in public recall records | They belong to their owners |

The simulated records, project documents, screenshots, slides and reports are copyright (c) 2026 Soumi Nath. They may be read and shared as part of this repository. They are not under the MIT licence.
