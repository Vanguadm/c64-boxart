# PROJECT-BRIEF: c64-boxart

- **Date:** 2026-12-24
- **Goal:** Acquire Commodore 64 (VICE x64) box art with provenance and licence, and export it to RetroArch, LaunchBox, EmulationStation and a plain tree, as a reusable tool grounded by a NotebookLM knowledge base.
- **Status:** new

## Stack / constraints

- Python 3.12 (`C:\Users\james\AI\Python312\python.exe`), stdlib core, `unittest`, `sqlite3`;
  Pillow only inside `adapters/image/` in a project `.venv`.
- Decoupled: `core/` (taxonomy, ontology, TOSEC + No-Intro naming, matcher, licence/robots policy,
  ports) -> `adapters/` (sources, store, export, image) -> `cli.py`. Test-first throughout; no
  network in tests.
- Purpose is a reusable tool/product, so source licence, robots and rate limits are hard
  constraints. v1 sources: libretro-thumbnails and Wikidata/Wikimedia Commons built in (licence
  recorded per asset); ScreenScraper and TheGamesDB as bring-your-own-credentials adapters;
  GameBase64 and Lemon64 excluded.
- Two NotebookLM notebooks (free plan, 50 sources each): Domain (official docs and terms of the
  sources and frontends, TOSEC/No-Intro conventions, VICE file formats) and Catalog (per-game
  facts). Owner approves `kb/SOURCES.md` before ingest.
- Grounding check at scaffold time: the `mempalace` MCP was not available in the session; the
  `projects\CLAUDE.md` registry was the fallback. No existing box-art, emulation or C64 project;
  no host or port claimed. No remote created (not asked; nothing deploys).
- Deploy target: none. Distribution: not yet decided (a private GitHub remote is required before any).

## Next steps

1. Design spec `docs/superpowers/specs/2026-12-24-c64-boxart-design.md`, builder-checked, owner-approved; then the TDD plan.
2. Draft `kb/SOURCES.md` (Domain + Catalog); owner approval; copy `check_sources.py` + `tls.py` from organic-impressions-kb; ingest; pull fulltexts; write `kb/docs/`.
3. `core/`: taxonomy -> ontology -> naming -> match -> policy, each RED first.
4. `adapters/`: sources (libretro-thumbnails, Wikidata/Commons, BYO-creds stubs), store, exporters, image port.
5. `cli.py`, offline end-to-end on fixtures, opt-in live smoke, Codex review of the network path, registry update.

## Open questions

- Private GitHub remote: not created; needed before any distribution.
- Catalog notebook scope: the full C64 library exceeds 50 pages; v1 takes the owner's chosen sub-lists at SOURCES.md approval.
- Whether a Catalog export (CSV of Game/Release) is a v1 deliverable or later.

## Echo

This brief is the handoff artifact for this project. Downstream consumers:
- `creating-skills` — input for authoring a project-specific skill, if warranted (default: not warranted; a skill is justified only by a runnable gate reused elsewhere).
- Any future session picking the project up cold.
