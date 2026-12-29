# Project guardrails

Read `IMPLEMENTATION_SPEC.md` first. It overrides general habits.

- RI360-PIVC is fictional. Do not claim approval, certification, compliance, validation or completed testing anywhere, including the README and UI text.
- Do not edit files in `data/` or weaken constraints in `schema/`. If data seems wrong, stop and ask.
- Do not invent regulatory text, standards clauses, test results or limits. Leave "to be defined" values as they are.
- Keep every claim's ID, link and verification status visible. Never upgrade a status.
- Do not reproduce ISO text.
- Do not infer anything about BD's internal root causes or CAPA.
- Start with the database loader and the 35 acceptance tests. Build pages only after they pass.
- Prefer short, readable Python that the owner can explain in an interview.
