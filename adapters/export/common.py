"""Shared export machinery: plan (policy-gated) -> describe (dry run) or apply (write + NOTICE.md).

A layout function maps (asset, game) -> relative path. Every asset passes core.policy.may_export for
the target and mode; refusals are kept in the plan and written into NOTICE.md so nothing is silent.
apply() never overwrites a file whose bytes differ unless overwrite=True; identical bytes are skipped.
"""

from __future__ import annotations

import pathlib
import re
from dataclasses import dataclass, field
from typing import Callable, Iterable

from core import policy
from core.ontology import Asset, Game
from core.policy import LOCAL, PACK  # re-exported for callers
from core.taxonomy import LICENCES, ExportTarget

__all__ = ["LOCAL", "PACK", "ExportError", "Item", "Refusal", "Plan", "plan", "describe", "apply", "safe_filename", "write_notice"]

_RESERVED = {"CON", "PRN", "AUX", "NUL", *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
_BAD = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class ExportError(RuntimeError):
    pass


def safe_filename(name: str) -> str:
    s = _BAD.sub("_", name).rstrip(" .")
    if not s.strip():
        return "_"
    if s.upper() in _RESERVED:
        s += "_"
    return s


@dataclass(frozen=True)
class Item:
    asset: Asset
    game: Game
    relpath: pathlib.Path
    attribution_required: bool


@dataclass(frozen=True)
class Refusal:
    asset: Asset
    game: Game
    reason: str


@dataclass
class Plan:
    target: ExportTarget
    mode: str
    items: list[Item] = field(default_factory=list)
    refused: list[Refusal] = field(default_factory=list)


Layout = Callable[[Asset, Game], "pathlib.Path | list[pathlib.Path]"]  # one path, or one per ROM


def plan(store, target: ExportTarget, mode: str, layout: Layout, assets: Iterable[Asset] | None = None) -> Plan:
    games = {g.id: g for g in store.games()}
    out = Plan(target, mode)
    for a in (assets if assets is not None else store.assets()):
        g = games[a.game_id]
        d = policy.may_export(a, target, mode)
        if not d.allowed:
            out.refused.append(Refusal(a, g, d.reason))
            continue
        paths = layout(a, g)
        for rel in (paths if isinstance(paths, list) else [paths]):
            out.items.append(Item(a, g, pathlib.Path(rel), d.attribution))
    return out


def describe(p: Plan, dest: pathlib.Path) -> list[str]:
    lines = [f"{p.target.value} ({p.mode}) -> {dest}"]
    lines += [f"WRITE   {it.relpath}  [{it.asset.licence.value}] {it.game.title}" for it in p.items]
    lines += [f"REFUSED {r.game.title}: {r.reason}" for r in p.refused]
    lines.append(f"{len(p.items)} file(s) + NOTICE.md; {len(p.refused)} refused")
    return lines


def write_notice(p: Plan, dest: pathlib.Path, notice_dir: str = "") -> pathlib.Path:
    mode_text = ("for LOCAL USE in your own frontend: these files are not cleared for redistribution"
                 if p.mode == LOCAL else "a shareable PACK: every file below carries a redistributable licence")
    lines = [f"# NOTICE — c64-boxart export ({p.target.value}, {p.mode})", "",
             f"This folder was produced {mode_text}. Each line names the file, its licence class, its source URL and the",
             "attribution the source asks for. Keep this file with the images.", "", "## Files", ""]
    for it in sorted(p.items, key=lambda i: str(i.relpath)):
        a = it.asset
        terms = LICENCES[a.licence]
        lines.append(f"- `{it.relpath.as_posix()}` — {it.game.title} — licence `{a.licence.value}`"
                     f"{' (attribution required)' if terms.attribution_required else ''} — source {a.source_name} — {a.url}"
                     f"{' — ' + a.attribution if a.attribution else ''} — retrieved {a.retrieved_at} — sha256 {a.sha256[:16]}")
    if p.refused:
        lines += ["", "## Not exported", ""]
        lines += [f"- {r.game.title} — {r.reason} — {r.asset.url}" for r in p.refused]
    dest = pathlib.Path(dest) / notice_dir if notice_dir else pathlib.Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / "NOTICE.md"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def apply(p: Plan, dest: pathlib.Path, store, overwrite: bool = False, notice_dir: str = "") -> list[pathlib.Path]:
    dest = pathlib.Path(dest)
    written = []
    for it in p.items:
        target = dest / it.relpath
        content = store.get(it.asset.sha256)
        if target.exists():
            if target.read_bytes() == content:
                written.append(target)
                continue
            if not overwrite:
                raise ExportError(f"{target} exists with different bytes; pass overwrite=True to replace it")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
        written.append(target)
    written.append(write_notice(p, dest, notice_dir))
    return written
