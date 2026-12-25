# c64-boxart

Acquire box art for Commodore 64 games (the games run in VICE's `x64` emulator), record its
provenance and licence, and export it in the layouts RetroArch, LaunchBox/BigBox,
EmulationStation/RetroBat and a plain folder tree expect. Built as a reusable tool: every asset
carries source URL, retrieval date, licence class and sha256, and a licence the tool cannot
verify never reaches an export.

Grounded by two NotebookLM notebooks (Domain: official docs and terms; Catalog: per-game facts),
both downstream of this repository, which owns the truth.

See `CLAUDE.md` for the architecture and commands, `PROJECT-BRIEF.md` for scope and next steps.
