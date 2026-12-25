# PROJECT-BRIEF: c64-boxart

- **Date:** 2026-12-24
- **Goal:** Acquire Commodore 64 (VICE x64) box art with provenance and licence, and export it to RetroArch, LaunchBox, EmulationStation and a plain tree, as a reusable tool grounded by a NotebookLM knowledge base.
- **Status:** active (core, sources, store, scan/identify/acquire, both notebooks ingested, kb/docs 01-08, four exporters; 222 tests)

## Stack / constraints

- Python 3.12 (`C:\Users\james\AI\Python312\python.exe`), stdlib core, `unittest`, `sqlite3`;
  Pillow only inside `adapters/image/` in a project `.venv`.
- Decoupled: `core/` (taxonomy, ontology, TOSEC + No-Intro naming, matcher, identify, licence/robots policy,
  ports) -> `adapters/` (sources, roms, catalog, store, export, image) -> `app.py` -> `cli.py`. Test-first
  throughout (222 tests on 2026-12-24); no network in tests, enforced by `tests/test_architecture.py`.
- Purpose is a reusable tool/product, so source licence, robots and rate limits are hard
  constraints. v1 sources: libretro-thumbnails and Wikidata/Wikimedia Commons built in (licence
  recorded per asset); ScreenScraper and TheGamesDB as bring-your-own-credentials adapters;
  GameBase64 and Lemon64 excluded. Licence rule: local use vs redistribution (owner, 2026-12-24).
- Two NotebookLM notebooks (free plan, 50 sources each): Domain (44 URLs) and Catalog (50 URLs),
  `kb/SOURCES.md` APPROVED 2026-12-24, every URL green on the live gate. Not yet ingested: the
  NotebookLM session is signed out and only the owner can run `python -m notebooklm login`.
- Grounding check at scaffold time: the `mempalace` MCP was not available in the session; the
  `projects\CLAUDE.md` registry was the fallback. No existing box-art, emulation or C64 project;
  no host or port claimed. Private remote `Vanguadm/c64-boxart` created and pushed 2026-12-24 at the owner's request.
- Deploy target: none. Distribution: not yet decided; the private remote is in place, so a release would be a visibility change plus a licence file.

## Done 2026-12-24

Both notebooks created and ingested (Domain `7b2fd1c3…`, Catalog `7c7e1e31…`, ids in `kb/notebooks.json`), 94 fulltexts
captured, 8 Domain asks distilled into `kb/docs/domain/01..08`; exporters for RetroArch, LaunchBox, EmulationStation
(legacy gamelist merge) and ES-DE written from docs 01-03; fetcher User-Agent and robots rules from docs 04 and 08;
TOSEC/No-Intro grammar extended from doc 06; `data/catalog-c64.json` built from Wikidata (3,966 games).

## Next steps

1. Live smoke PASSED 2026-12-24 on two demo ROMs (acquire live from libretro-thumbnails, all five export layouts, pack
   refused both fair-use-grey covers). Still to run on a full real ROM folder: `cli.py identify` -> `acquire live` -> exports `live`
   into scratch folders; read NOTICE.md; `tools.check_corpus`.
2. Catalog docs DONE 2026-12-24 (`kb/docs/catalog/01..04`; publisher groups asked in batches of five sources because a
   whole-group answer overflowed the RPC). Follow-ups: a dedicated ask for Melbourne House (no passages returned), and
   replace the Accolade entry (a disambiguation page) in the next owner-approved SOURCES.md revision.
3. ScreenScraper request code from doc 05 (jeuRecherche / jeuInfos / mediaJeu, quota fields honoured, systemesListe for
   the C64 id); TheGamesDB stays a stub until an image licence is published.
4. TOSEC DAT hash adapter for `HashLookupPort` (phase 2); `RomFormat` growth from doc 07 (m3u, d80, x64, nib, tcrt).
5. Codex adversarial review of `core/policy.py` + `adapters/sources/fetcher.py` (network egress); file in `four-brothers-out/`.
6. Decide distribution (licence file for the code, public or not); the private remote exists.

## Open questions

- Catalog notebook scope: v1 = platform/media articles, the two game lists, the category index and 43 publisher pages.
- Whether a Catalog export (CSV of Game/Release) is a v1 deliverable or later.

## Echo

This brief is the handoff artifact for this project. Downstream consumers:
- `creating-skills` — input for authoring a project-specific skill, if warranted (default: not warranted; a skill is justified only by a runnable gate reused elsewhere).
- Any future session picking the project up cold.
