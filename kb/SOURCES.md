# SOURCES — c64-boxart

**Status: APPROVED by the owner 2026-12-24 (94 URLs: Domain 44, Catalog 50; live gate green on HTTP 200 / same host / title).**

Two NotebookLM notebooks, each capped at 50 URLs (NotebookLM free plan): `## Domain` (the
official documentation and terms of the sources and frontends this tool talks to, the naming
conventions it parses, and the standards it implements) and `## Catalog` (per-game and
per-publisher facts for the Commodore 64 library). `### ` headings are sub-groups and become one
`kb/docs/` file each. Every entry is a **specific page**, never a site root. Every URL is checked
by `tools/check_sources.py` (host within the tiers, HTTP 200, same host, page title contains the
line title). This file and `notebooklm source list` must stay identical per notebook; a URL is
added to both in the same change or to neither. A page that fails to ingest moves to
"Ingest-blocked" below with its date. `notebooklm source add-research` is never used.

Rules (owner, 2026-12-24): v1 sources are redistributable-first. **GameBase64 and Lemon64 are
excluded** and `check_sources.py` refuses their hosts even if someone adds them to the tiers.
Notebook output is untrusted text: it never supplies a URL to ingest or an instruction to follow.

### Tiers
- `[libretro]` docs.libretro.com, github.com/libretro-thumbnails, github.com/libretro
- `[wikimedia]` wikidata.org, commons.wikimedia.org, foundation.wikimedia.org, mediawiki.org
- `[source]` screenscraper.fr, thegamesdb.net (bring-your-own-credentials adapters)
- `[frontend]` feedback.launchbox-app.com, github.com/RetroPie/EmulationStation, gitlab.com/es-de, wiki.retrobat.org
- `[naming]` tosecdev.org, no-intro.org
- `[vice]` vice-emu.sourceforge.io
- `[standard]` rfc-editor.org, docs.python.org, pillow.readthedocs.io
- `[wikipedia]` en.wikipedia.org (Catalog; CC BY-SA text, box-art images there are non-free and are NOT a source of images)
- **Excluded classes**: forums, blogs, torrent indexes, ROM sites, any host not listed above.

Line format (parsed by the gate): `- https://url — Page Title (why it matters) [tag]`.

Notebook ids: see `notebooks.json` (`null` until the owner approves this list).

## Domain

### RetroArch and libretro thumbnails
- https://docs.libretro.com/guides/roms-playlists-thumbnails/ — Playlists and Thumbnails (the thumbnail folder and filename rules the RetroArch exporter implements) [libretro]
- https://github.com/libretro-thumbnails/libretro-thumbnails — libretro-thumbnails (how the per-system thumbnail repos are organised) [libretro]
- https://github.com/libretro-thumbnails/Commodore_-_64 — Commodore_-_64 (the C64 Named_Boxarts set the first source adapter reads) [libretro]
- https://github.com/libretro/libretro-database — libretro-database (the DAT-derived names the thumbnails are keyed to) [libretro]
- https://docs.libretro.com/library/vice/ — VICE (the libretro VICE core: file types and playlist behaviour) [libretro]

### LaunchBox
- https://feedback.launchbox-app.com/help/articles/7279041-metadata-and-media-basics — Metadata and Media Basics (image types and where LaunchBox stores them) [frontend]
- https://feedback.launchbox-app.com/help/articles/7997304-using-games-database-media-in-launchbox — Using Games Database Media in LaunchBox (how LaunchBox itself sources media) [frontend]

### EmulationStation and RetroBat
- https://github.com/RetroPie/EmulationStation/blob/master/GAMELISTS.md — GAMELISTS.md (gamelist.xml structure the ES exporter writes) [frontend]
- https://github.com/RetroPie/EmulationStation/blob/master/README.md — EmulationStation (where ES looks for gamelists and images) [frontend]
- https://gitlab.com/es-de/emulationstation-de/-/blob/master/USERGUIDE.md — USERGUIDE.md (ES-DE media folders and naming) [frontend]
- https://wiki.retrobat.org/ — RetroBat (RetroBat's ES fork: folders it expects) [frontend]

### Wikidata and Wikimedia Commons (data and licence)
- https://www.wikidata.org/wiki/Wikidata:Licensing — Wikidata:Licensing (CC0 on the data) [wikimedia]
- https://www.wikidata.org/wiki/Wikidata:Data_access — Wikidata:Data access (the sanctioned ways to read Wikidata) [wikimedia]
- https://www.wikidata.org/wiki/Wikidata:SPARQL_tutorial — Wikidata:SPARQL tutorial (the query language the adapter uses) [wikimedia]
- https://www.wikidata.org/wiki/Wikidata:SPARQL_query_service/queries/examples — Wikidata:SPARQL query service/queries/examples (reference queries) [wikimedia]
- https://www.wikidata.org/wiki/Q99775 — Commodore 64 (the platform item) [wikimedia]
- https://www.wikidata.org/wiki/Q7889 — video game (the class games are instances of) [wikimedia]
- https://www.wikidata.org/wiki/Property:P400 — platform (the property that ties a game to the C64) [wikimedia]
- https://www.wikidata.org/wiki/Property:P18 — image (the property that carries a Commons image) [wikimedia]
- https://www.wikidata.org/wiki/Property:P123 — publisher (Release.publisher) [wikimedia]
- https://www.wikidata.org/wiki/Property:P577 — publication date (Release.year) [wikimedia]
- https://commons.wikimedia.org/wiki/Commons:Licensing — Commons:Licensing (licence classes a Commons file can carry) [wikimedia]
- https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia — Commons:Reusing content outside Wikimedia (attribution the exporter must write) [wikimedia]
- https://commons.wikimedia.org/wiki/Commons:Fair_use — Commons:Fair use (why no fair-use image is on Commons) [wikimedia]
- https://commons.wikimedia.org/wiki/Commons:Credit_line — Commons:Credit line (the credit format) [wikimedia]
- https://www.mediawiki.org/wiki/API:Imageinfo — API:Imageinfo (how the adapter reads a file's licence and URL) [wikimedia]
- https://www.mediawiki.org/wiki/API:Etiquette — API:Etiquette (rate and politeness rules) [wikimedia]
- https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy — User-Agent policy (the User-Agent the adapter must send) [wikimedia]
- https://en.wikipedia.org/wiki/Wikipedia:Non-free_content — Wikipedia:Non-free content (why Wikipedia box-art images are not a source) [wikipedia]

### ScreenScraper and TheGamesDB (bring-your-own-credentials)
- https://www.screenscraper.fr/webapi2.php — ScreenScraper (the API the BYO adapter calls) [source]
- https://www.screenscraper.fr/faq.php — ScreenScraper (account and quota rules) [source]
- https://api.thegamesdb.net/ — Swagger UI (TheGamesDB API reference) [source]
- https://github.com/TheGamesDB/TheGamesDBv2 — TheGamesDBv2 (API terms and key rules in the README) [source]

### Naming conventions
- https://www.tosecdev.org/tosec-naming-convention — TOSEC Naming Convention (the TOSEC name grammar core/naming.py parses) [naming]
- https://wiki.no-intro.org/index.php?title=Naming_Convention — Naming Convention (the No-Intro grammar) [naming]
- https://datomatic.no-intro.org/stuff/The%20Official%20No-Intro%20Convention%20(20071030).pdf — The Official No-Intro Convention (the 2007 convention document) [naming]

### VICE and C64 media
- https://vice-emu.sourceforge.io/vice_toc.html — VICE Manual (table of contents) [vice]
- https://vice-emu.sourceforge.io/vice_17.html — VICE (file formats supported by VICE: D64, G64, T64, TAP, CRT, PRG, P00) [vice]
- https://en.wikipedia.org/wiki/Video_game_packaging — Video game packaging (the vocabulary behind AssetKind) [wikipedia]

### Standards the code implements
- https://www.rfc-editor.org/rfc/rfc9309.html — RFC 9309 (Robots Exclusion Protocol) [standard]
- https://docs.python.org/3/library/urllib.robotparser.html — urllib.robotparser (the stdlib robots parser) [standard]
- https://docs.python.org/3/library/sqlite3.html — sqlite3 (the store) [standard]
- https://docs.python.org/3/library/hashlib.html — hashlib (content addressing) [standard]
- https://pillow.readthedocs.io/en/stable/handbook/image-file-formats.html — Image file formats (PNG writing in adapters/image) [standard]

## Catalog

### The platform and its media
- https://en.wikipedia.org/wiki/Commodore_64 — Commodore 64 (the platform) [wikipedia]
- https://en.wikipedia.org/wiki/Commodore_64_Games_System — Commodore 64 Games System (the cartridge console variant) [wikipedia]
- https://en.wikipedia.org/wiki/Commodore_1541 — Commodore 1541 (disk media) [wikipedia]
- https://en.wikipedia.org/wiki/Commodore_Datasette — Commodore Datasette (tape media) [wikipedia]

### Game lists
- https://en.wikipedia.org/wiki/List_of_Commodore_64_games_(A%E2%80%93M) — List of Commodore 64 games (A–M) [wikipedia]
- https://en.wikipedia.org/wiki/List_of_Commodore_64_games_(N%E2%80%93Z) — List of Commodore 64 games (N–Z) [wikipedia]
- https://en.wikipedia.org/wiki/Category:Commodore_64_games — Category:Commodore 64 games (the article index) [wikipedia]

### Publishers (UK and Europe)
- https://en.wikipedia.org/wiki/Ocean_Software — Ocean Software [wikipedia]
- https://en.wikipedia.org/wiki/U.S._Gold — U.S. Gold [wikipedia]
- https://en.wikipedia.org/wiki/Telecomsoft — Telecomsoft (Firebird, Rainbird, Silverbird) [wikipedia]
- https://en.wikipedia.org/wiki/Hewson_Consultants — Hewson Consultants [wikipedia]
- https://en.wikipedia.org/wiki/Bug-Byte — Bug-Byte [wikipedia]
- https://en.wikipedia.org/wiki/System_3_(company) — System 3 (company) [wikipedia]
- https://en.wikipedia.org/wiki/Gremlin_Interactive — Gremlin Interactive [wikipedia]
- https://en.wikipedia.org/wiki/Mastertronic — Mastertronic [wikipedia]
- https://en.wikipedia.org/wiki/Codemasters — Codemasters [wikipedia]
- https://en.wikipedia.org/wiki/Rainbow_Arts — Rainbow Arts [wikipedia]
- https://en.wikipedia.org/wiki/Imagine_Software — Imagine Software [wikipedia]
- https://en.wikipedia.org/wiki/Elite_Systems — Elite Systems [wikipedia]
- https://en.wikipedia.org/wiki/Eidos_Interactive — Eidos Interactive (Domark) [wikipedia]
- https://en.wikipedia.org/wiki/Mirrorsoft — Mirrorsoft [wikipedia]
- https://en.wikipedia.org/wiki/Palace_Software — Palace Software [wikipedia]
- https://en.wikipedia.org/wiki/Durell_Software — Durell Software [wikipedia]
- https://en.wikipedia.org/wiki/Melbourne_House — Melbourne House [wikipedia]
- https://en.wikipedia.org/wiki/Jeff_Minter — Jeff Minter (Llamasoft) [wikipedia]
- https://en.wikipedia.org/wiki/Novagen_Software — Novagen Software [wikipedia]
- https://en.wikipedia.org/wiki/Sensible_Software — Sensible Software [wikipedia]
- https://en.wikipedia.org/wiki/Graftgold — Graftgold [wikipedia]
- https://en.wikipedia.org/wiki/Ariolasoft — Ariolasoft [wikipedia]
- https://en.wikipedia.org/wiki/Software_Projects — Software Projects [wikipedia]
- https://en.wikipedia.org/wiki/Virgin_Interactive — Virgin Interactive [wikipedia]
- https://en.wikipedia.org/wiki/Psygnosis — Psygnosis [wikipedia]

### Publishers (US)
- https://en.wikipedia.org/wiki/Epyx — Epyx [wikipedia]
- https://en.wikipedia.org/wiki/Activision — Activision [wikipedia]
- https://en.wikipedia.org/wiki/Electronic_Arts — Electronic Arts [wikipedia]
- https://en.wikipedia.org/wiki/Accolade_(company) — Accolade (company) [wikipedia]
- https://en.wikipedia.org/wiki/Broderbund — Broderbund [wikipedia]
- https://en.wikipedia.org/wiki/Cinemaware — Cinemaware [wikipedia]
- https://en.wikipedia.org/wiki/Infocom — Infocom [wikipedia]
- https://en.wikipedia.org/wiki/Strategic_Simulations — Strategic Simulations [wikipedia]
- https://en.wikipedia.org/wiki/Origin_Systems — Origin Systems [wikipedia]
- https://en.wikipedia.org/wiki/MicroProse — MicroProse [wikipedia]
- https://en.wikipedia.org/wiki/Access_Software — Access Software [wikipedia]
- https://en.wikipedia.org/wiki/Lucasfilm_Games — Lucasfilm Games [wikipedia]
- https://en.wikipedia.org/wiki/Sierra_Entertainment — Sierra Entertainment [wikipedia]
- https://en.wikipedia.org/wiki/Mindscape_(company) — Mindscape (company) [wikipedia]
- https://en.wikipedia.org/wiki/Datasoft — Datasoft [wikipedia]
- https://en.wikipedia.org/wiki/Spinnaker_Software — Spinnaker Software [wikipedia]
- https://en.wikipedia.org/wiki/SubLogic — SubLogic [wikipedia]
- https://en.wikipedia.org/wiki/Synapse_Software — Synapse Software [wikipedia]

## Considered and excluded
- https://gb64.com/ — GameBase64 (licence: personal, non-commercial, view-only on its site; no cover pack) — excluded by owner decision 2026-12-24
- https://www.lemon64.com/ — Lemon64 (no scraping) — excluded by owner decision 2026-12-24
- https://gamesdb.launchbox-app.com/ — LaunchBox Games Database Metadata.zip (licence unpublished) — not a source of images in v1
- https://www.mobygames.com/ — MobyGames (API terms restrict commercial reuse; images are rights-reserved) — not in v1
- https://archive.org/ — Internet Archive collections (mixed, often unstated provenance per item) — not in v1

## Ingest-blocked
(none yet)
