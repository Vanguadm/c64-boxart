# PROJECT-BRIEF: c64-boxart

- **Date:** 2026-12-24
- **Goal:** Acquire Commodore 64 (VICE x64) box art with provenance and licence, and export it to RetroArch, LaunchBox, EmulationStation and a plain tree, as a reusable tool grounded by a NotebookLM knowledge base.
- **Status:** active (core, sources, store, scan/identify/acquire built test-first; KB ingest and exporters pending)

## Stack / constraints

- Python 3.12 (`C:\Users\james\AI\Python312\python.exe`), stdlib core, `unittest`, `sqlite3`;
  Pillow only inside `adapters/image/` in a project `.venv`.
- Decoupled: `core/` (taxonomy, ontology, TOSEC + No-Intro naming, matcher, identify, licence/robots policy,
  ports) -> `adapters/` (sources, roms, catalog, store, export, image) -> `app.py` -> `cli.py`. Test-first
  throughout (179 tests on 2026-12-24); no network in tests, enforced by `tests/test_architecture.py`.
- Purpose is a reusable tool/product, so source licence, robots and rate limits are hard
  constraints. v1 sources: libretro-thumbnails and Wikidata/Wikimedia Commons built in (licence
  recorded per asset); ScreenScraper and TheGamesDB as bring-your-own-credentials adapters;
  GameBase64 and Lemon64 excluded. Licence rule: local use vs redistribution (owner, 2026-12-24).
- Two NotebookLM notebooks (free plan, 50 sources each): Domain (44 URLs) and Catalog (50 URLs),
  `kb/SOURCES.md` APPROVED 2026-12-24, every URL green on the live gate. Not yet ingested: the
  NotebookLM session is signed out and only the owner can run `python -m notebooklm login`.
- Grounding check at scaffold time: the `mempalace` MCP was not available in the session; the
  `projects\CLAUDE.md` registry was the fallback. No existing box-art, emulation or C64 project;
  no host or port claimed. No remote created (not asked; nothing deploys).
- Deploy target: none. Distribution: not yet decided (a private GitHub remote is required before any).

## Next steps

1. Owner: `python -m notebooklm login` (see CLAUDE.md), then `.superpowers/create.py`, `ingest.py Domain`, `ingest.py Catalog`,
   `tools.check_sources --notebook-json`, `fulltext.py`, `ask.py` -> write `kb/docs/` with a URL on every claim.
2. Exporters from `kb/docs/`: retroarch, launchbox, emulationstation (gamelist merge), plain_tree (+ NOTICE.md, `--pack`);
   golden-tree tests; wire `cli.py export`.
3. Owner: `.superpowers/record_fixtures.py` (real API shapes) and `tools.build_catalog` (Wikidata snapshot); opt-in live smoke
   `C64_BOXART_LIVE=1`.
4. ScreenScraper / TheGamesDB request code from their kb/docs pages; TOSEC DAT hash adapter (phase 2).
5. Codex adversarial review of `core/policy.py` + `adapters/sources/fetcher.py` (network egress); file in `four-brothers-out/`.
6. Commit (the agent session's commits were denied by the auto-mode classifier; see CLAUDE.md Environment).

## Open questions

- Private GitHub remote: not created; needed before any distribution.
- Catalog notebook scope: v1 = platform/media articles, the two game lists, the category index and 43 publisher pages.
- Whether a Catalog export (CSV of Game/Release) is a v1 deliverable or later.

## Echo

This brief is the handoff artifact for this project. Downstream consumers:
- `creating-skills` — input for authoring a project-specific skill, if warranted (default: not warranted; a skill is justified only by a runnable gate reused elsewhere).
- Any future session picking the project up cold.
