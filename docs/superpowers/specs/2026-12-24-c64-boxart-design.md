# c64-boxart — design

Date: 2026-12-24. Status: draft for builder check, then owner approval.

## 1. Intent and why

A reusable tool that acquires box art for Commodore 64 games (run in VICE's `x64`), keeps the
provenance and licence of every image, and exports it in the layouts the common emulation
frontends expect. The owner wants it built the workspace way: `sudo` standard, test-first, an
explicit taxonomy and ontology, decoupled layers, and a NotebookLM knowledge base that grounds
the code instead of memory. The product framing is the owner's: other people will run this, so
source terms, robots rules and rate limits are hard constraints, not etiquette.

## 2. Goals, non-goals, anti-goals

Goals
- Given a folder of C64 game files, produce correctly named box art for RetroArch, LaunchBox /
  BigBox, EmulationStation / RetroBat, and a plain folder tree.
- Every asset carries: source URL, retrieval date, licence class, sha256, dimensions, and the
  Release it depicts.
- A closed taxonomy and a small ontology that a second platform could reuse without schema change.
- Two NotebookLM notebooks (Domain, Catalog) built from an owner-approved `kb/SOURCES.md`, with
  distilled `kb/docs/` where every claim carries its URL.

Non-goals (v1)
- Other platforms. The schema is platform-generic; only Commodore 64 is populated.
- Manuals, maps, music, videos, 3D box renders.
- A GUI. The CLI is the product surface.
- Hosting or redistributing a pre-built art pack.

Anti-goals (a failure even if the code works)
- An image exported with a licence the tool cannot name.
- Scraping a host whose terms forbid it (GameBase64, Lemon64 are excluded by decision).
- A best-effort title match silently exported as if certain.
- A test that touches the network.

## 3. Constraints

- Windows 11 workstation; Python 3.12 at `C:\Users\james\AI\Python312\python.exe`; stdlib only
  outside `adapters/image/`; Norton intercepts TLS (`tools/tls.py` pattern); never open `.env*`.
- NotebookLM free plan: 50 sources per notebook; owner logs the session in; `ask` prompts < 7 KB.
- libretro-thumbnails' C64 Named_Boxarts set held 2,886 covers on 2026-12-24 (an earlier ~213 estimate came from a
  third-party checker keyed to the No-Intro DAT) and is keyed to No-Intro names
  (cartridges, tapes, Preservation Project disks); TOSEC names dominate real C64 collections.
- ScreenScraper and TheGamesDB require per-user credentials and enforce rate limits.
- Workspace conventions: default dry-run, literal `live` to write; no `Co-Authored-By` trailer;
  no remote unless asked; private remote before any distribution.

## 4. Approaches considered

A. **One scraper script per site, images dropped into frontend folders directly.** Fastest to a
   first picture; no provenance, no licence, every frontend rule re-implemented per site. Rejected:
   fails the product framing and every anti-goal.

B. **Ports and adapters around a provenance store (chosen).** `core/` holds the pure vocabulary and
   rules; source adapters produce candidates; a content-addressed store keeps bytes + manifest;
   export adapters render the store into each frontend's layout; `policy.py` gates both fetch and
   export. Costs a little ceremony up front; every later source or frontend is one file.

C. **Wrap an existing scraper (Skyscraper, libretrofuzz) and post-process.** Reuses mature
   matching; but the licence of fetched assets is opaque, the tools own the folder layout, and the
   owner's taxonomy/ontology/TDD requirements cannot be met from outside. Rejected for v1; the
   Domain notebook may still cite their docs.

## 5. Decisions (as decided)

| Topic | Decision | Who |
|---|---|---|
| Platform | Commodore 64 (VICE x64) first; schema platform-generic | owner |
| Purpose | Reusable tool/product | owner |
| Export targets | RetroArch, LaunchBox/BigBox, EmulationStation/RetroBat, plain tree | owner |
| KB | Two notebooks: Domain + Catalog | owner |
| v1 sources | libretro-thumbnails + Wikidata/Wikimedia Commons built in; ScreenScraper + TheGamesDB BYO credentials; no GameBase64, no Lemon64 | owner |
| Name / home | `projects\c64-boxart\`, own repo, no remote | owner (name), sudo (home) |
| Language / deps | Python 3.12 stdlib; Pillow only in `adapters/image/` | Claude |
| Tests | stdlib `unittest`, recorded fixtures, `C64_BOXART_LIVE=1` for opt-in smoke | Claude |
| Store | sqlite3 + content-addressed files + `MANIFEST.jsonl` | Claude |
| Write safety | dry-run default, `live` to write outside the store | workspace convention |

## 6. Taxonomy (closed vocabularies, `core/taxonomy.py`)

- `Platform`: `c64` (extensible).
- `RomFormat`: `d64 g64 d71 d81 t64 tap crt prg p00 zip`.
- `AssetKind`: `box-front box-back box-spine box-full cart-label tape-inlay disk-label
  screenshot-title screenshot-gameplay logo marquee fanart`.
- `Region`: `europe usa world japan unknown` plus ISO-style sub-regions as needed.
- `Language`: ISO 639-1 codes.
- `LicenceClass`: `public-domain cc0 cc-by cc-by-sa cc-by-nc cc-by-nc-sa fair-use-grey
  personal-noncommercial all-rights-reserved unknown`; each carries `redistributable: bool`
  and `attribution_required: bool`.
- `SourceTrust`: `official community byo`.
- `NamingScheme`: `tosec no-intro unknown`.
Every enum has a validator; an unknown value is an error, never coerced.

## 7. Ontology (`core/ontology.py`)

Entities: `Game` (canonical title, platform) → has `Release` (region, year, publisher, media,
naming-scheme name) → has `RomFile` (path, sha1, format). `Release` is depicted by `Asset`
(kind, bytes sha256, width, height, mime, licence, attribution text) which comes from `Source`
(name, host allowlist, trust, licence default, robots policy, rate limit, needs credentials).
`Frontend` expects `Layout` (path template, filename rule, allowed formats). Serialised as
JSON-LD-flavoured JSON with `@type`; cardinalities enforced in validators.

## 8. Rules (`core/naming.py`, `core/match.py`, `core/policy.py`)

- TOSEC: `Title (Year)(Publisher)(Region)(Lang)[flags]` and No-Intro: `Title (Region) (Rev N)`
  parse into the same `ParsedName`; anything else is `UnknownScheme`.
- Matching normalises case, articles, Roman numerals, `&`/`and`, diacritics and punctuation,
  scores candidates deterministically, and returns `NO_MATCH` below threshold.
- `may_fetch(source)`: host in allowlist, robots allow, credentials present if required,
  rate-limit window free. `may_export(asset, target)`: licence class redistributable, or
  `fair-use-grey` only to `plain_tree` with a NOTICE; `unknown` and `personal-noncommercial`
  refused everywhere. Refusals are returned as structured reasons and printed.

## 9. Knowledge base

`kb/SOURCES.md` has `## Domain` (official docs and terms of libretro, Wikidata/Commons,
ScreenScraper, TheGamesDB, LaunchBox help, EmulationStation, TOSEC, No-Intro, VICE) and
`## Catalog` (Wikipedia C64 lists and publisher pages, Wikidata exports). The owner approves
before ingest. `tools/check_sources.py` enforces `SOURCES.md == notebook source list` and the
host allowlist. `kb/docs/` is written from `ask --json` answers and `source fulltext` captures;
every claim carries a SOURCES.md URL or `[derived]`. Notebook text is untrusted input.

## 10. Verification

Unit tests green with no network; `check_sources` and `check_corpus` exit 0; offline end-to-end
on fixture ROM names into golden export trees; opt-in live smoke for 3 + 3 titles; an import
graph test proving `core/` and `adapters/export/` never import PIL.

## 11. Left to the builder

Exact threshold values in `match.py` (set from fixture pairs); sqlite schema details;
`MANIFEST.jsonl` field order; the LaunchBox `Front` vs `Box - Front` default (configurable
either way); fixture recording method (one-time capture script in `.superpowers/`).

## 12. Builder check (2026-12-24) — questions and how they were settled

A fresh reviewer read sections 1–11 and asked seven questions. Six are builder calls, recorded
here; one (Q1) is the owner's and is asked before any export policy is coded.

- **Q1 — owner's.** As drafted, `may_export` sends `fair-use-grey` only to the plain tree and
  refuses `unknown` and `personal-noncommercial` everywhere. libretro-thumbnails has no licence
  file (its README says the art "originates from the work of each respective game's developers
  and publishers"), so its ~213 covers are `fair-use-grey`; ScreenScraper and TheGamesDB images are
  community scans for personal use. Under the draft rule the RetroArch, LaunchBox and
  EmulationStation exports would receive nothing from any v1 source. Options put to the owner:
  (a) distinguish *local use* from *redistribution*: `fair-use-grey` and `personal-noncommercial`
  may export into the user's own frontends with a NOTICE file naming each asset's source and
  licence, only `redistributable` licences may enter a shareable pack (`plain-tree --pack`), and
  `unknown` is refused everywhere; or (b) keep the strict rule and accept empty frontend exports
  until a user brings credentials. Recommendation: (a); it is what the frontends' own downloaders
  do, and the per-asset licence record keeps it honest.
- **Q2 — builder call.** Wikidata is a *metadata* source (CC0 Game/Release facts via SPARQL:
  title, publisher, year, platform, region) and gets its own port, `CatalogPort` (Source →
  Release). Wikimedia Commons is the *image* source for the rare freely licensed covers reached
  through P18 + `imageinfo`. English Wikipedia's non-free `File:` pages are **out**: they are
  non-free by policy and reuse outside the article is not permitted.
- **Q3 — builder call.** `identify` matches against a vendored CC0 catalog snapshot
  (`data/catalog-c64.json`, built by `tools/build_catalog.py` from Wikidata and refreshed on
  demand) plus the libretro-thumbnails filename list as a second candidate set. Both ship in the
  repo as fixtures-sized data, so `identify --offline` works. The Catalog notebook stays downstream.
- **Q4 — builder call.** Hash identification is designed in, not shipped: `RomFile` carries
  `sha1` + `size`, `identify` runs "hash lookup → exact; else name parse → score", and the hash
  lookup port has no adapter in v1 (a TOSEC DAT adapter is the first phase-2 item). Name parsing
  is the v1 path.
- **Q5 — builder call.** Exporters write images and, where the frontend needs it, metadata:
  RetroArch keys on the playlist *label* (reads `--playlist file.lpl` when given, else assumes
  label == ROM file stem, which is RetroArch's "use filenames for thumbnail matching" mode);
  LaunchBox keys on the game *Title* (reads `--platform-xml Platforms/<Platform>.xml` when given
  to map ROM path → Title, else uses the canonical title) and writes images only; the
  EmulationStation default layout is RetroPie/Batocera/RetroBat (`images/<rom>-image.png` +
  a merged `<image>` per `<path>` in `gamelist.xml`, preserving every other tag), with ES-DE's
  `downloaded_media/c64/covers/<rom>.png` as `--layout es-de`. `Layout` gains a `metadata_file`
  field. The merge is the largest `live`-write risk and gets golden-file tests.
- **Q6 — builder call.** The Domain notebook grounds the *exporters*, so their constants are
  written after `kb/docs/` exists; `core/` (taxonomy, ontology, naming, match, policy) does not
  depend on frontend docs and is built while `SOURCES.md` awaits approval. Nothing is ingested
  before approval.
- **Q7 — builder call.** `UnknownScheme` and below-threshold matches are refused and written to
  `pending-matches.json` with the top candidates; `acquire --accept pending-matches.json` honours
  edits the user made there. An asset that depicts a different Release of the same Game is a
  match: `Asset.depicts_release_id` records which release the cover shows, export prefers a
  same-region asset and falls back with a NOTICE line.

**Q1 resolved by the owner (2026-12-24): option (a), local use vs redistribution.** `may_export`
distinguishes a *local* export (the user's own RetroArch, LaunchBox, EmulationStation, or plain
tree) from a *pack* export (`plain-tree --pack`, meant to be shared). `unknown` is refused for
both. Non-redistributable classes are allowed locally and every local export writes
`NOTICE.md` listing each asset's source URL, licence class and attribution. Only
`redistributable` classes enter a pack. `kb/SOURCES.md` was approved the same day (94 URLs).
