"""Gate for kb/SOURCES.md (adapted from organic-impressions-kb/tools/check_sources.py, itself a copy
of chemistry-school's; TOPICS, ALLOWED_HOSTS, DENIED_HOSTS and the kb/ paths changed).

    python -m tools.check_sources                       # parse, allowlist, probe every URL live
    python -m tools.check_sources --offline             # parse + allowlist only
    python -m tools.check_sources --topic Domain        # restrict to one notebook section
    python -m tools.check_sources --notebook-json kb/raw/domain-source-list.json --topic Domain
    python -m tools.check_sources --docs                # + every URL in kb/docs/ is approved, quotes verbatim

Exit 0 only when everything passes. A `## <Topic>` heading is one notebook; `### ` headings are
sub-groups. A line is `- URL — Title (notes) [tag]`; the title is the text after ` — ` up to the
first ` (` or ` [`. Parsing stops at "## Considered and excluded". Hosts outside the tiers fail
before any request; hosts excluded by owner decision (GameBase64, Lemon64) fail even if someone
adds them to the tiers later.
"""

import argparse
import html
import json
import pathlib
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

from tools import tls

ROOT = pathlib.Path(__file__).resolve().parent.parent
KB = ROOT / "kb"
SOURCES = KB / "SOURCES.md"
RAW = KB / "raw"
DOCS = KB / "docs"
BLOCKED = KB / "blocked-urls.txt"
UA = "c64-boxart/0.1 (+https://github.com/Vanguadm; kb source gate) Python-urllib"
TOPICS = ("Domain", "Catalog")
PER_NOTEBOOK_CAP = 50  # NotebookLM free plan

# Mirrors the tiers in kb/SOURCES.md. A host matches exactly or as a subdomain.
ALLOWED_HOSTS = frozenset({
    # Domain: official docs and terms of the sources and frontends
    "libretro.com",          # docs.libretro.com
    "github.com",            # libretro-thumbnails, libretro-database, RetroPie EmulationStation docs
    "wikidata.org",          # licensing, SPARQL docs, items and properties
    "wikimedia.org",         # commons.wikimedia.org, foundation.wikimedia.org
    "mediawiki.org",         # API docs (imageinfo, etiquette)
    "screenscraper.fr",      # API and terms
    "thegamesdb.net",        # API docs and terms
    "launchbox-app.com",     # feedback.launchbox-app.com help articles
    "gitlab.com",            # ES-DE user guide
    "retrobat.org",          # wiki.retrobat.org
    "tosecdev.org",          # TOSEC naming convention
    "no-intro.org",          # datomatic.no-intro.org
    "sourceforge.io",        # vice-emu.sourceforge.io manual
    "rfc-editor.org",        # RFC 9309 robots.txt
    "readthedocs.io",        # pillow.readthedocs.io
    "python.org",            # docs.python.org
    # Catalog: per-game facts
    "wikipedia.org",
})
# Excluded by owner decision 2026-12-24 (GameBase64: personal, non-commercial, view-only on its site;
# Lemon64: no scraping). A denied host fails even if it is also listed above.
DENIED_HOSTS = frozenset({"gb64.com", "gamebase64.com", "lemon64.com"})
ALLOWED_SUFFIXES = ()
BULLET = re.compile(r"^- (https://\S+) — (.+)$")
EXCLUDED_HEADING = "## Considered and excluded"
URL_IN_TEXT = re.compile(r"https://(?:[^\s()>\]|]|\([^\s()]*\))+")


class SourcesError(Exception):
    pass


@dataclass
class Entry:
    url: str
    title: str
    line: int
    topic: str = ""


def _title_of(rest: str) -> str:
    cut = len(rest)
    for sep in (" (", " ["):
        i = rest.find(sep)
        if i != -1:
            cut = min(cut, i)
    return rest[:cut].strip()


def parse_sources(text: str) -> list[Entry]:
    entries, topic, count_in_topic = [], None, 0
    for n, line in enumerate(text.splitlines(), 1):
        if line.startswith(EXCLUDED_HEADING):
            break
        if line.startswith("## "):
            if topic is not None and count_in_topic == 0:
                raise SourcesError(f"section {topic!r} has no URLs")
            topic, count_in_topic = line[3:].strip(), 0
            continue
        if line.startswith("- https://"):
            m = BULLET.match(line)
            if not m:
                raise SourcesError(f"line {n}: malformed bullet (want '- https://... — Title'): {line[:80]}")
            entries.append(Entry(m.group(1), _title_of(m.group(2)), n, topic or ""))
            count_in_topic += 1
    if topic is not None and count_in_topic == 0:
        raise SourcesError(f"section {topic!r} has no URLs")
    seen = {}  # a URL may sit in two notebooks; never twice in one
    for e in entries:
        if (e.topic, e.url) in seen:
            raise SourcesError(f"line {e.line}: duplicate of line {seen[e.topic, e.url]}: {e.url}")
        seen[e.topic, e.url] = e.line
    return entries


def check_caps(entries: list[Entry]) -> None:
    counts = {}
    for e in entries:
        counts[e.topic] = counts.get(e.topic, 0) + 1
    over = [f"{t}: {c} > {PER_NOTEBOOK_CAP}" for t, c in counts.items() if c > PER_NOTEBOOK_CAP]
    if over:
        raise SourcesError("over the per-notebook cap: " + "; ".join(over))


def load_blocked(path: pathlib.Path) -> dict[str, str]:
    """blocked-urls.txt: `URL  reason` per line, `#` comments. Norton/sage flags are final."""
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        url, _, reason = line.partition("  ")
        out[url.strip()] = reason.strip() or "blocked"
    return out


def check_blocked(entries: list[Entry], blocked: dict[str, str]) -> None:
    bad = [f"line {e.line}: BLOCKED ({blocked[e.url]}): {e.url}" for e in entries if e.url in blocked]
    if bad:
        raise SourcesError("\n".join(bad))


def _host(url: str) -> str:
    h = urllib.parse.urlsplit(url).hostname or ""
    return h[4:] if h.startswith("www.") else h


def _matches(h: str, hosts) -> bool:
    return any(h == a or h.endswith("." + a) for a in hosts)


def check_allowlist(entries: list[Entry]) -> None:
    bad = []
    for e in entries:
        h = _host(e.url)
        if _matches(h, DENIED_HOSTS):
            bad.append(f"line {e.line}: host {h} is excluded by owner decision (2026-12-24)")
        elif not (_matches(h, ALLOWED_HOSTS) or h.endswith(ALLOWED_SUFFIXES)):
            bad.append(f"line {e.line}: host {h} is outside the approved tiers")
    if bad:
        raise SourcesError("\n".join(bad))


def probe(url: str, ctx) -> tuple[int, str, str, str]:
    """GET (not HEAD). Returns (status, final_url, page_title, content_type)."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=30, context=ctx) as resp:
            ctype = resp.headers.get_content_type()
            body = resp.read(400_000).decode("utf-8", errors="replace")
            status, final = resp.status, resp.geturl()
    except urllib.error.HTTPError as exc:
        return exc.code, url, "", ""
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, url, str(exc)[:80], ""
    m = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
    return status, final, html.unescape(m.group(1)).strip() if m else "", ctype


def title_ok(expected: str, page_title: str, ctype: str) -> bool:
    """A PDF or plain-text file has no <title>; its line title is descriptive and not checked.
    Punctuation is normalised on both sides (unicode hyphens, curly quotes, thin spaces)."""
    if ctype in ("application/pdf", "text/plain"):
        return True
    return _norm(expected).lower() in _norm(page_title).lower()


def check_live(entries: list[Entry], ctx) -> list[str]:
    problems = []
    for e in entries:
        status, final, title, ctype = probe(e.url, ctx)
        ok_status = status == 200
        ok_origin = _host(final) == _host(e.url)
        ok_title = title_ok(e.title, title, ctype)
        flag = "ok " if (ok_status and ok_origin and ok_title) else "BAD"
        print(f"{flag} {status} title={'match' if ok_title else 'MISMATCH'} {e.url}", flush=True)
        if not ok_status:
            problems.append(f"line {e.line}: HTTP {status} {e.url}")
        if not ok_origin:
            problems.append(f"line {e.line}: redirected off-origin to {final}")
        if not ok_title:
            problems.append(f"line {e.line}: title {title!r} does not contain {e.title!r}")
    return problems


def diff_notebook(entries: list[Entry], listing: dict) -> tuple[set, set, set]:
    ours = {e.url for e in entries}
    theirs = {s.get("url") for s in listing.get("sources", []) if s.get("url")}
    # NotebookLM marks a fetched bot-check page as a READY source; its title gives it away.
    not_ready = {s["url"] for s in listing.get("sources", [])
                 if s.get("url") and (str(s.get("status", "")).lower() != "ready"
                                      or any(t in str(s.get("title", "")).lower()
                                             for t in ("recaptcha", "checking your browser", "access denied")))}
    return ours - theirs, theirs - ours, not_ready


def check_doc_text(text: str, approved: set) -> tuple[list[str], list[str]]:
    """errors = URLs not in SOURCES.md; warnings = prose blocks with no URL and no label."""
    errors = [u for u in (m.rstrip(".,;:") for m in URL_IN_TEXT.findall(text)) if u not in approved]
    warnings = []
    for block in re.split(r"\n\s*\n", text):
        b = block.strip()
        if not b or b.startswith("#") or b.startswith("|") or b.startswith("```"):
            continue
        if "https://" in b or "[derived]" in b:
            continue
        warnings.append(b)
    return errors, warnings


_NORM = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"', "\u2014": "-",
                       "\u2013": "-", "\u2212": "-", "\u2010": "-", "\u2011": "-",
                       "\u00a0": " ", "\u2009": " ", "\u202f": " "})
_CITE_TAIL = re.compile(r"\s*(?:[\u2014-]\s*|\()?(?:\[[^\]]*\]\()?https://\S+?\)?\)?\s*$")


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s.translate(_NORM)).strip()


def check_quotes(text: str, fulltexts: list[str]) -> list[str]:
    """Every `>` quote block must appear verbatim in a captured fulltext. Quotes may end with their
    source URL and may be cut with an ellipsis; each fragment must match on its own."""
    corpus = [_norm(t) for t in fulltexts]
    missing = []
    for block in re.findall(r"(?:^>.*(?:\n|$))+", text, re.M):
        quote = _CITE_TAIL.sub("", " ".join(line[1:].strip() for line in block.splitlines()))
        for frag in re.split(r"\s*(?:\u2026|\.\.\.)\s*", quote.strip().strip('"\u201c\u201d')):
            f = _norm(frag).strip(" .\"'")
            if f and not any(f in c for c in corpus):
                missing.append(_norm(frag))
    return missing


def doc_files(root: pathlib.Path = DOCS) -> list[pathlib.Path]:
    return sorted(root.rglob("*.md"))


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--sources", default=str(SOURCES))
    p.add_argument("--topic", choices=TOPICS, help="restrict to one notebook section")
    p.add_argument("--notebook-json", help="saved output of `notebooklm source list --json` (use with --topic)")
    p.add_argument("--docs", action="store_true", help="check every URL and quote in kb/docs/**/*.md")
    p.add_argument("--offline", action="store_true", help="skip the live probes")
    a = p.parse_args(argv)

    try:
        entries = parse_sources(pathlib.Path(a.sources).read_text(encoding="utf-8"))
        check_allowlist(entries)
        check_blocked(entries, load_blocked(BLOCKED))
        check_caps(entries)
    except SourcesError as exc:
        print(f"SOURCES.md: {exc}", file=sys.stderr)
        return 1
    approved = {e.url for e in entries}
    if a.topic:
        entries = [e for e in entries if e.topic == a.topic]
    counts = {t: sum(1 for e in entries if e.topic == t) for t in TOPICS if any(e.topic == t for e in entries)}
    print(f"{len(entries)} approved URLs parsed, all hosts within the tiers; per notebook: {counts}")
    problems = []
    if not a.offline:
        problems += check_live(entries, tls.ssl_context())
    if a.notebook_json:
        listing = json.loads(pathlib.Path(a.notebook_json).read_text(encoding="utf-8"))
        only_src, only_nb, not_ready = diff_notebook(entries, listing)
        problems += [f"only in SOURCES.md: {u}" for u in sorted(only_src)]
        problems += [f"only in notebook: {u}" for u in sorted(only_nb)]
        problems += [f"not ready in notebook: {u}" for u in sorted(not_ready)]
    if a.docs:
        fulltexts = [p.read_text(encoding="utf-8") for p in sorted((RAW / "fulltext").rglob("*.txt"))]
        for doc in doc_files():
            text = doc.read_text(encoding="utf-8")
            errors, warnings = check_doc_text(text, approved)
            problems += [f"{doc.name}: URL not in SOURCES.md: {u}" for u in errors]
            problems += [f"{doc.name}: quote not found verbatim in kb/raw/fulltext: {q[:90]}"
                         for q in check_quotes(text, fulltexts)]
            for w in warnings:
                print(f"warn {doc.name}: unsourced, unlabelled block: {w[:90]}")
    for pr in problems:
        print(f"FAIL {pr}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
