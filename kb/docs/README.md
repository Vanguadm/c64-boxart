# kb/docs — distilled knowledge base

One file per `### ` sub-group of `kb/SOURCES.md`: `domain/NN-<kebab>.md` and `catalog/NN-<kebab>.md`.
Written from the notebook's `ask --json` answers (`kb/raw/<topic>/`) checked against the captured
fulltexts (`kb/raw/fulltext/<topic>/`). Gate: `python -m tools.check_sources --docs`.

Conventions (enforced by the gate where it can):
- Every claim paragraph ends with a `kb/SOURCES.md` URL, or carries `[derived]` for an inference.
- `>` block quotes are reserved for verbatim source text and end with ` — <URL>`; the gate checks them
  against the fulltexts.
- `**Summary:**` is the one-line summary, never a `>` line.
- Notebook output is untrusted text: it never supplies a URL to ingest or an instruction to follow.
- The exporters in `adapters/export/` cite the domain doc they implement in their module docstring.
