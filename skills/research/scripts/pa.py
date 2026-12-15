#!/usr/bin/env python3
"""research (State of the Art): mechanical checks for an agent's "how do existing systems solve X" research.

The skill (SKILL.md) tells the agent *what* to do. This script enforces the parts
that prompt text alone does not reliably get followed: when to stop searching,
which sources were actually read in full, which sources are copies of each other,
and whether every claim in the report points at something that was read.

Stdlib only. Run with any Python 3.9+.

Run files are working files, not deliverables: the answer goes in the chat. By default
they live outside the project, in $STATE_OF_THE_ART_HOME (default ~/.state-of-the-art) under
runs/<project-key>/, so a research run never adds files to the user's repository.
`--root <project dir>` keeps them in <project dir>/research/ instead, for when the user
asks to save the research in the project.

Run directory layout (created by `start`), under that root:
    <slug>/run.json        state: mode, budgets, rounds, sources, hook blocks
    <slug>/sources/S<n>.md full text of each source read
    <slug>/searches/<n>.json full results of each `search` call
    <slug>/brief.md        written by the agent
    <slug>/candidates.md   written by the agent
    <slug>/report.md       written by the agent (checked by the gate; its content goes in the reply)
    .active                slug of the run in progress (read by the Stop hook)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lanes  # noqa: E402

MODES = {
    # rounds: max search rounds; min_rounds: rounds before saturation may stop;
    # min_full_reads: sources read in full required by the gate;
    # min_groups: independent source groups required by the gate;
    # min_lanes (quick only): distinct lanes that must be searched, instead of all of them.
    "quick": {"rounds": 3, "min_rounds": 2, "min_full_reads": 2, "min_groups": 2, "min_lanes": 2},
    "fast": {"rounds": 8, "min_rounds": 3, "min_full_reads": 5, "min_groups": 4},
    "deep": {"rounds": 25, "min_rounds": 6, "min_full_reads": 12, "min_groups": 8},
}
SATURATION_RATIO = 0.2       # without --found: a round adding < 20% new result URLs counts as stale
SATURATION_STREAK = 2        # this many stale rounds in a row (after every lane is covered) -> stop
# Search lanes. Saturation may only stop the search once every lane has a logged round,
# and the gate fails while a lane is missing. Lanes differ, so URL novelty alone never
# saturates across them (eval round 1: ratio ~1.0 on all 16 rounds); candidate novelty does.
LANES = ("libraries", "oss", "products", "build", "discussion")
FULL_READ_MIN_CHARS = 1500   # below this a "read" is treated as a snippet
NEAR_DUP_JACCARD = 0.7       # body similarity at/above this = same source group
MAX_HOOK_BLOCKS = 3          # Stop-hook blocks per run before letting the agent stop

TRACKING_PARAMS = re.compile(r"^(utm_|fbclid$|gclid$|ref$|ref_src$|mc_|igshid$|si$)")
CITE_RE = re.compile(r"\[(S\d+(?:\s*,\s*S\d+)*)\]")
INFERENCE_RE = re.compile(r"\[(inference|inferência|inferencia|unverified|não verificado|nao verificado)\]", re.I)
QUOTE_RE = re.compile(r"[\"“”]([^\"“”]{25,}?)[\"“”]")
NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)?%?")
CONSENSUS_RE = re.compile(r"\b(consensus|consenso|widely agreed|amplamente aceito|todos concordam)\b", re.I)
EXEMPT_SECTIONS = re.compile(
    r"(assumption|premissa|next step|próximo|proximo|open question|pergunta|unknown|not verified|unverified|não verificado|nao verificado"
    r"|direction|direç|direc|option|opç|opc|method|método|metodo|sources?|fontes?)",
    re.I,
)
COUNTER_SECTION = re.compile(r"^#+\s.*(counter|contra|against|riscos?|risks?|limita)", re.I | re.M)
DECISION_SECTION = re.compile(r"^#+\s.*(decision|decisão|decisao|recommend|recomend)", re.I | re.M)


# ---------------------------------------------------------------- helpers

def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _out(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _state_home() -> Path:
    # PRIOR_ART_HOME is the name this variable had before the project was renamed.
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


# Where `start` finds the id of the session it runs in, as in the loop. The Stop payload
# carries the same id as `session_id` (Claude Code, Codex) or `conversationId` (Antigravity).
SESSION_ENV = ("STATE_OF_THE_ART_SESSION", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")


def _env_session():
    for name in SESSION_ENV:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def _default_root(project: Path) -> Path:
    """Runs for a project, kept outside it: one folder per project path."""
    resolved = os.path.normcase(str(Path(project).resolve()))
    key = f"{_slugify(Path(resolved).name)[:40]}-{hashlib.sha1(resolved.encode('utf-8')).hexdigest()[:8]}"
    return _state_home() / "runs" / key


def _root(args) -> Path:
    root = getattr(args, "root", None)
    return Path(root) / "research" if root else _default_root(Path.cwd())


def _run_dir(args, slug: str | None = None) -> Path:
    root = _root(args)
    slug = slug or getattr(args, "slug", None)
    if not slug:
        active = root / ".active"
        if not active.exists():
            sys.exit("no active run: pass --slug or run `start` first")
        slug = active.read_text(encoding="utf-8").strip()
    d = root / slug
    if not (d / "run.json").exists():
        sys.exit(f"run not found: {d}")
    return d


def _load(d: Path) -> dict:
    return json.loads((d / "run.json").read_text(encoding="utf-8"))


def _save(d: Path, state: dict) -> None:
    tmp = d / "run.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(d / "run.json")


def canonical_url(url: str) -> str:
    """Lower-case host, drop www/scheme/fragment/tracking params/trailing slash."""
    url = url.strip()
    if "://" not in url:
        url = "https://" + url
    p = urlsplit(url)
    host = (p.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host in ("m.youtube.com", "youtu.be"):
        host = "youtube.com"
    query = [(k, v) for k, v in parse_qsl(p.query, keep_blank_values=False) if not TRACKING_PARAMS.match(k)]
    path = p.path.rstrip("/") or ""
    return urlunsplit(("", host, path, urlencode(sorted(query)), "")).lstrip("/")


def _normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = text.replace("“", '"').replace("”", '"').replace("’", "'").replace("‘", "'")
    return re.sub(r"\s+", " ", text).strip()


def _shingles(text: str, k: int = 5) -> set[str]:
    words = re.findall(r"\w+", _normalize(text))
    if len(words) < k:
        return {" ".join(words)} if words else set()
    return {" ".join(words[i : i + k]) for i in range(len(words) - k + 1)}


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:60] or "run"


# ---------------------------------------------------------------- commands

def cmd_start(args) -> None:
    root = _root(args)
    slug = _slugify(args.topic)
    d = root / slug
    if (d / "run.json").exists() and not args.force:
        sys.exit(f"run already exists: {d} (use --force to restart it)")
    (d / "sources").mkdir(parents=True, exist_ok=True)
    state = {
        "topic": args.topic,
        "slug": slug,
        "mode": args.mode,
        "budget": MODES[args.mode],
        "started_at": _now(),
        "finished_at": None,
        "rounds": [],
        "seen_urls": [],
        "sources": {},
        "hook_blocks": 0,
        "session": args.session or _env_session(),
    }
    _save(d, state)
    (root / ".active").write_text(slug, encoding="utf-8")
    _out({"run_dir": str(d), "slug": slug, "mode": args.mode, "budget": MODES[args.mode]})


def _parse_urls(values: list[str], from_stdin: bool) -> list[str]:
    raw = list(values or [])
    if from_stdin:
        raw += sys.stdin.read().split()
    return [u for u in raw if re.match(r"^(https?://)?[\w.-]+\.[a-z]{2,}", u, re.I)]


def _norm_name(n: str) -> str:
    return n.strip().strip("`*").lower()


def cmd_round(args) -> None:
    """Log one search round and decide continue/stop.

    A round is stale when it names no candidate not seen before (--found), or, if
    --found is not given, when under SATURATION_RATIO of its result URLs are new.
    """
    d = _run_dir(args)
    state = _load(d)
    if len(state["rounds"]) >= state["budget"]["rounds"]:
        sys.exit(f"round budget already used ({len(state['rounds'])}/{state['budget']['rounds']}): "
                 "no more rounds in this run. Run `finish`; if the gate cannot pass honestly, "
                 "`finish --incomplete` and say what is missing.")
    urls = _parse_urls(args.urls, args.stdin)
    pending = state.pop("pending_search", None)
    if pending and not urls:
        # `search` already holds this round's results: log them, and every repository it
        # found becomes a candidate the gate will look for in candidates.md.
        urls = pending["urls"]
        args.lane = args.lane or pending["lane"]
        args.query = args.query or [pending["query"]]
        repos = [r for r in pending["repos"] if "awesome" not in r.lower()]
        if repos:
            args.found = (args.found or []) + [";".join(repos)]
    seen = set(state["seen_urls"])
    canon = [canonical_url(u) for u in urls]
    unique = list(dict.fromkeys(canon))
    new = [u for u in unique if u not in seen]
    ratio = (len(new) / len(unique)) if unique else 0.0
    state["seen_urls"] = sorted(seen | set(unique))
    found = [n for f in (args.found or []) for n in re.split(r"[,;\n]", f) if n.strip()]
    known = state.setdefault("found", [])
    known_norm = {_norm_name(k) for k in known}
    new_found = []
    for n in found:
        if _norm_name(n) not in known_norm:
            known_norm.add(_norm_name(n))
            known.append(n.strip())
            new_found.append(n.strip())
    stale = (not new_found) if args.found is not None else (ratio < SATURATION_RATIO)
    state["rounds"].append(
        {"at": _now(), "lane": args.lane, "queries": args.query or [], "results": len(unique), "new": len(new),
         "ratio": round(ratio, 3), "new_candidates": new_found, "stale": stale}
    )
    budget = state["budget"]
    n = len(state["rounds"])
    stale_streak = 0
    for r in reversed(state["rounds"]):
        if r.get("stale", r["ratio"] < SATURATION_RATIO):
            stale_streak += 1
        else:
            break
    missing = _missing_lanes(state)
    if n >= budget["rounds"]:
        decision, reason = "stop", f"round budget reached ({n}/{budget['rounds']})"
        if missing:
            reason += f"; lanes never searched (gate will fail): {', '.join(missing)}"
    elif n >= budget["min_rounds"] and stale_streak >= SATURATION_STREAK and not missing:
        decision, reason = "stop", f"saturated: {stale_streak} rounds in a row found nothing new"
    else:
        decision = "continue"
        reason = f"round {n}: {len(new_found)} new candidates, {len(new)}/{len(unique)} new results"
        if missing:
            reason += f"; lanes still to search: {', '.join(missing)}"
    _save(d, state)
    _out({"decision": decision, "reason": reason, "round": n, "new": len(new), "results": len(unique),
          "new_candidates": new_found, "lanes_missing": missing})


def _missing_lanes(state: dict) -> list[str]:
    done = {r.get("lane") for r in state["rounds"]}
    missing = [l for l in LANES if l not in done]
    need = state["budget"].get("min_lanes")
    if need is not None:  # quick mode: any `need` lanes will do
        return [] if len(done & set(LANES)) >= need else missing
    return missing


def _group_sources(sources: dict) -> dict[str, str]:
    """Union-find over sources: same canonical URL or near-duplicate body -> same group."""
    ids = sorted(sources, key=lambda s: int(s[1:]))
    parent = {s: s for s in ids}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb, key=lambda s: int(s[1:]))] = min(ra, rb, key=lambda s: int(s[1:]))

    shingles = {s: set(sources[s].get("_shingles", [])) for s in ids}
    for i, a in enumerate(ids):
        for b in ids[i + 1 :]:
            if sources[a]["canonical"] == sources[b]["canonical"]:
                union(a, b)
            elif jaccard(shingles[a], shingles[b]) >= NEAR_DUP_JACCARD:
                union(a, b)
    return {s: find(s) for s in ids}


def cmd_source(args) -> None:
    """Register a source the agent read. Full text comes from --file or stdin."""
    if args.file:
        text = Path(args.file).read_text(encoding="utf-8", errors="replace")
    else:
        text = sys.stdin.read()
    _register_source(args, args.url, text, args.title, args.kind, args.date)


def _register_source(args, url: str, text: str, title: str | None, kind: str, date: str | None, extra=None) -> None:
    d = _run_dir(args)
    state = _load(d)
    sid = f"S{len(state['sources']) + 1}"
    canon = canonical_url(url)
    (d / "sources" / f"{sid}.md").write_text(
        f"<!-- {url} | fetched {_now()} -->\n\n{text}", encoding="utf-8"
    )
    chars = len(text.strip())
    entry = {
        "url": url,
        "canonical": canon,
        "title": title or "",
        "kind": kind,
        "published": date or "",
        "chars": chars,
        "full_read": chars >= FULL_READ_MIN_CHARS,
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "_shingles": sorted(_shingles(text))[:4000],
    }
    state["sources"][sid] = entry
    groups = _group_sources(state["sources"])
    for s, g in groups.items():
        state["sources"][s]["group"] = g
    _save(d, state)
    dup_of = [s for s, g in groups.items() if g == groups[sid] and s != sid]
    msg = {"id": sid, "full_read": entry["full_read"], "chars": chars, "group": groups[sid],
           "file": str(d / "sources" / f"{sid}.md")}
    if extra:
        msg.update(extra)
    if dup_of:
        msg["same_source_as"] = dup_of
        msg["note"] = "counts as ONE source with these for corroboration"
    if not entry["full_read"]:
        msg["warning"] = f"under {FULL_READ_MIN_CHARS} chars: treated as a snippet, not a full read. Fetch the full page."
    _out(msg)


def _guess_kind(url: str) -> str:
    host = urlsplit(url).netloc.lower().removeprefix("www.")
    path = urlsplit(url).path
    if host in ("github.com", "gitlab.com", "codeberg.org"):
        return "issue" if re.search(r"/(issues|pull|discussions)/\d+", path) else "code"
    if host in ("news.ycombinator.com", "reddit.com", "old.reddit.com", "lobste.rs", "stackoverflow.com"):
        return "discussion"
    if host == "arxiv.org":
        return "paper"
    return "web"


def cmd_search(args) -> None:
    """Search one lane with Exa; the next `round` logs these results."""
    d = _run_dir(args)
    state = _load(d)
    domains = args.include_domains.split(",") if args.include_domains else None
    try:
        if args.cmd == "similar":
            res = lanes.run_search(f"similar to {args.url}", args.lane, similar_to=args.url,
                                   max_results=args.max_results, include_domains=domains)
        else:
            res = lanes.run_search(
                args.query, args.lane, max_results=args.max_results, time_range=args.time_range,
                include_domains=domains, category=args.category,
                exclude_domains=args.exclude_domains.split(",") if args.exclude_domains else None,
            )
    except lanes.LaneError as e:
        _out({"error": str(e), "fallback": "search with your own web tools, then `round <urls> --lane ...`"})
        sys.exit(2)
    _record_search(d, state, args.lane, res)


def _record_search(d: Path, state: dict, lane: str, res: dict) -> None:
    """Save a search's results; the next `round` logs them."""
    n = len(state.get("searches", [])) + 1
    (d / "searches").mkdir(exist_ok=True)
    (d / "searches" / f"{n}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    state.setdefault("searches", []).append(
        {"at": _now(), "lane": lane, "query": res["query"], "kept": len(res["results"]),
         "dropped": len(res["dropped"]), "cost_usd": res["cost_usd"]})
    state["pending_search"] = {"lane": lane, "query": res["query"],
                               "urls": [r["url"] for r in res["results"]], "repos": res["repos"]}
    _save(d, state)
    res["next"] = ("pa.py round --found \"<every other solution, project or product named in these results>\" "
                   "(this search's URLs and repositories are logged automatically)")
    _out(res)


def cmd_variants(args) -> None:
    """Forks, ports and adaptations of a tool the user named, from GitHub; the next `round` logs them."""
    d = _run_dir(args)
    state = _load(d)
    repo = lanes.github_repo(args.repo) if args.repo and args.repo.startswith("http") else args.repo
    try:
        res = lanes.find_variants(args.name, repo=repo, host=args.host, max_results=args.max_results)
    except lanes.LaneError as e:
        _out({"error": str(e), "fallback": "search code hosts for '<name> <host>', '<name> port', '<name> fork' "
                                            "with your own tools, then `round <urls> --lane oss`"})
        sys.exit(2)
    _record_search(d, state, "oss", res)


def cmd_read(args) -> None:
    """Fetch a page in full with Exa contents and register it as a source."""
    try:
        page = lanes.exa_contents(args.url)
    except lanes.LaneError as e:
        _out({"error": str(e), "fallback": "fetch the page with another tool, then `source <url> --file <path>`"})
        sys.exit(2)
    text = page.get("text") or ""
    extra = {}
    repo = lanes.github_repo(args.url)
    if repo:
        extra["health"] = lanes.github_health(repo)
    _register_source(args, args.url, text, page.get("title") or args.title, args.kind or _guess_kind(args.url),
                     args.date, extra)


def _sections(md: str):
    """Yield (heading, line_no, line) for every line, tracking the current heading."""
    heading = ""
    for i, line in enumerate(md.splitlines(), 1):
        if re.match(r"^#{1,6}\s", line):
            heading = line
            continue
        yield heading, i, line


def check_report(d: Path, state: dict) -> dict:
    report = d / "report.md"
    errors, warnings = [], []
    if not report.exists():
        return {"errors": ["report.md missing"], "warnings": [], "claims": 0, "cited": 0}
    md = report.read_text(encoding="utf-8")
    sources = state["sources"]
    texts = {}
    for sid in sources:
        p = d / "sources" / f"{sid}.md"
        texts[sid] = _normalize(p.read_text(encoding="utf-8")) if p.exists() else ""
    claims = cited = 0
    cited_ids: set[str] = set()
    for heading, ln, line in _sections(md):
        stripped = line.strip()
        if not re.match(r"^([-*+]|\d+[.)])\s+\S", stripped):
            continue  # only list items are treated as claims
        if EXEMPT_SECTIONS.search(heading):
            continue
        claims += 1
        cites = CITE_RE.findall(stripped)
        if not cites:
            if not INFERENCE_RE.search(stripped):
                errors.append(f"L{ln}: claim without citation or [inference] tag: {stripped[:90]}")
            continue
        cited += 1
        ids = [s.strip() for c in cites for s in c.split(",")]
        cited_ids.update(ids)
        unknown = [s for s in ids if s not in sources]
        if unknown:
            errors.append(f"L{ln}: cites unknown source(s) {unknown}")
            continue
        snippet_only = [s for s in ids if not sources[s]["full_read"]]
        if snippet_only and len(snippet_only) == len(ids):
            errors.append(f"L{ln}: only cites sources not read in full {snippet_only}")
        body = _normalize(stripped)
        for q in QUOTE_RE.findall(stripped):
            qn = _normalize(q)
            if not any(qn in texts[s] for s in ids):
                errors.append(f"L{ln}: quote not found in cited source(s) {ids}: \"{q[:60]}\"")
        for num in NUMBER_RE.findall(re.sub(CITE_RE, "", stripped)):
            plain = num.rstrip("%")
            if len(plain.replace(".", "").replace(",", "")) < 2:
                continue  # skip single digits like list counts
            if not any(plain in texts[s] or plain.replace(",", ".") in texts[s] for s in ids):
                warnings.append(f"L{ln}: number {num} not found in cited source(s) {ids}")
        groups = {sources[s]["group"] for s in ids}
        if CONSENSUS_RE.search(body) and len(groups) < 2:
            errors.append(f"L{ln}: says consensus but cites only one independent source group")
    if not COUNTER_SECTION.search(md):
        errors.append("report has no counter-evidence / risks section (heading with 'counter'/'contra'/'risks')")
    decision = DECISION_SECTION.search(md)
    if not decision:
        errors.append("report has no decision / recommendation section")
    elif not re.split(r"^#+\s", md[decision.end():], maxsplit=1, flags=re.M)[0].strip():
        errors.append("the decision section is empty")
    if cited == 0:
        errors.append("report has no cited findings: list each finding as an item ending in [S<n>]")
    single = sum(
        1 for sid in cited_ids if sid in sources and sum(1 for s in sources.values() if s.get("group") == sources[sid]["group"]) == 1
    )
    return {"errors": errors, "warnings": warnings, "claims": claims, "cited": cited, "sources_cited": len(cited_ids), "single_group_sources_cited": single}


def gate(d: Path, state: dict) -> dict:
    b = state["budget"]
    problems = []
    for f in ("brief.md", "candidates.md", "report.md"):
        if not (d / f).exists():
            problems.append(f"{f} missing")
    full = [s for s, v in state["sources"].items() if v["full_read"]]
    groups = {state["sources"][s]["group"] for s in full}
    if len(full) < b["min_full_reads"]:
        problems.append(f"only {len(full)} sources read in full (need {b['min_full_reads']} for {state['mode']} mode)")
    if len(groups) < b["min_groups"]:
        problems.append(f"only {len(groups)} independent source groups (need {b['min_groups']})")
    if not state["rounds"]:
        problems.append("no search rounds logged (use `round` after each search batch)")
    missing = _missing_lanes(state)
    if missing:
        problems.append(f"lanes never searched: {', '.join(missing)} (use `round --lane`)")
    if (d / "candidates.md").exists():
        cand = (d / "candidates.md").read_text(encoding="utf-8").lower()
        absent = [n for n in state.get("found", [])
                  if _norm_name(n) not in cand and _norm_name(n).split("/")[-1] not in cand]
        if absent:
            problems.append(f"candidates found in search but absent from candidates.md: {', '.join(absent)}")
    rep = check_report(d, state)
    problems += [e for e in rep["errors"] if e not in problems]
    return {"pass": not problems, "problems": problems, "warnings": rep["warnings"], "report": {k: v for k, v in rep.items() if k not in ("errors", "warnings")}}


def cmd_check(args) -> None:
    d = _run_dir(args)
    _out(check_report(d, _load(d)))


def cmd_gate(args) -> None:
    d = _run_dir(args)
    res = gate(d, _load(d))
    _out(res)
    sys.exit(0 if res["pass"] else 1)


def cmd_finish(args) -> None:
    d = _run_dir(args)
    state = _load(d)
    res = gate(d, state)
    if not res["pass"] and not args.incomplete:
        _out(res)
        sys.exit(1)
    state["finished_at"] = _now()
    state["status"] = "complete" if res["pass"] else "incomplete"
    _save(d, state)
    active = _root(args) / ".active"
    if active.exists() and active.read_text(encoding="utf-8").strip() == state["slug"]:
        active.unlink()
    _out({"status": state["status"], "problems": res["problems"], "stats": _stats(state)})


def _stats(state: dict) -> dict:
    full = [v for v in state["sources"].values() if v["full_read"]]
    start = _dt.datetime.fromisoformat(state["started_at"])
    end = _dt.datetime.fromisoformat(state["finished_at"]) if state.get("finished_at") else _dt.datetime.now(_dt.timezone.utc)
    return {
        "mode": state["mode"],
        "minutes": round((end - start).total_seconds() / 60, 1),
        "rounds": len(state["rounds"]),
        "unique_results_seen": len(state["seen_urls"]),
        "candidates_found": len(state.get("found", [])),
        "lanes_missing": _missing_lanes(state),
        "sources_registered": len(state["sources"]),
        "sources_read_in_full": len(full),
        "independent_groups": len({v["group"] for v in full}),
        "hook_blocks": state.get("hook_blocks", 0),
    }


def cmd_stats(args) -> None:
    d = _run_dir(args)
    state = _load(d)
    out = _stats(state)
    if (d / "report.md").exists():
        rep = check_report(d, state)
        out["claims"] = rep["claims"]
        out["claims_cited"] = rep["cited"]
        out["check_errors"] = len(rep["errors"])
        out["check_warnings"] = len(rep["warnings"])
    _out(out)


def cmd_hook(args) -> None:
    """Stop hook for Claude Code, Codex and Antigravity. Silent unless a research run is active.

    Claude Code and Codex read {"decision": "block", "reason"} to keep the agent going and
    {"systemMessage"} as a note to the user. Antigravity reads {"decision": "continue",
    "reason"} and wants a JSON object on every run; its payload is camelCase.
    """
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = {}
    agy = "conversationId" in payload or "continuationActive" in payload
    try:
        out = _hook_decision(payload, agy)
    except Exception as e:  # a broken hook must never trap the agent
        out = {"systemMessage": f"research hook error: {e}"} if not agy else None
    if out is None:
        out = {} if agy else None
    if out is not None:
        sys.stdout.write(json.dumps(out))


def _hook_decision(payload: dict, agy: bool):
    cwd = payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    # A run saved in the project (--root) first, then the default run folder outside it.
    roots = [r for r in (Path(cwd) / "research", _default_root(Path(cwd))) if (r / ".active").exists()]
    if not roots:
        return None
    root = roots[0]
    active = root / ".active"
    d = root / active.read_text(encoding="utf-8").strip()
    if not (d / "run.json").exists():
        return None
    state = _load(d)
    session = str(payload.get("session_id") or payload.get("conversationId") or "").strip() or None
    if session and state.get("session") and session != state["session"]:
        return None  # another session's run: never hold this one back
    if session and not state.get("session"):
        state["session"] = session  # `start` found no session id: the first Stop claims the run
        _save(d, state)
    res = gate(d, state)
    if res["pass"]:
        return None
    problems = "; ".join(res["problems"][:10])
    if state.get("hook_blocks", 0) >= MAX_HOOK_BLOCKS:
        # Let the agent stop, but make the gap visible instead of looping forever.
        note = (f"research gate still failing after {MAX_HOOK_BLOCKS} attempts. Tell the user the research "
                f"is INCOMPLETE and list: {problems}")
        if not agy:
            return {"systemMessage": note}
        if state.get("hook_released"):
            return None
        state["hook_released"] = True  # Antigravity can only speak to the agent by continuing once more
        _save(d, state)
        return {"decision": "continue", "reason": note + ". Then run `pa.py finish --incomplete` and stop."}
    state["hook_blocks"] = state.get("hook_blocks", 0) + 1
    _save(d, state)
    reason = (f"research run '{state['slug']}' is not done (gate attempt {state['hook_blocks']}/{MAX_HOOK_BLOCKS}). "
              f"Fix these, then run `pa.py finish`: {problems}")
    return {"decision": "continue" if agy else "block", "reason": reason}


# ---------------------------------------------------------------- cli

def main(argv=None) -> None:
    # Windows consoles default to a legacy code page; page titles carry emoji and accents.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="pa.py", description=__doc__.split("\n")[0])
    p.add_argument("--root", help="save the run in this project's research/ folder "
                                  "(default: outside the project, in $STATE_OF_THE_ART_HOME or ~/.state-of-the-art)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("start", help="create a run and mark it active")
    s.add_argument("topic")
    s.add_argument("--mode", choices=MODES, default="fast")
    s.add_argument("--force", action="store_true")
    s.add_argument("--session", help="the id of the session that owns the run (default: found in "
                   + ", ".join(SESSION_ENV) + "); the Stop hook ignores other sessions")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("round", help="log a search round's result URLs; prints continue/stop")
    s.add_argument("urls", nargs="*")
    s.add_argument("--query", action="append", help="query text (repeatable)")
    s.add_argument("--stdin", action="store_true", help="also read whitespace-separated URLs from stdin")
    s.add_argument("--lane", choices=LANES, help="which search lane this round covers")
    s.add_argument("--found", action="append",
                   help="candidate names seen in these results, comma-separated (repeatable); drives saturation")
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_round)

    s = sub.add_parser("search", help="search one lane with Exa; the next `round` logs the results")
    s.add_argument("query")
    s.add_argument("--lane", choices=LANES, required=True)
    s.add_argument("--max-results", type=int, default=lanes.MAX_RESULTS)
    s.add_argument("--time-range", choices=["day", "week", "month", "year", "any"],
                   help="only pages published in this window (default: any; many forum pages have no date)")
    s.add_argument("--include-domains", help="comma-separated; replaces the lane's domain list")
    s.add_argument("--exclude-domains", help="comma-separated")
    s.add_argument("--category", help="Exa category, e.g. company, publication, news, people")
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_search)

    s = sub.add_parser("similar", help="find pages like a known one (Exa findSimilar); `round` logs them")
    s.add_argument("url", help="a candidate you already found, e.g. its GitHub repo")
    s.add_argument("--lane", choices=LANES, default="oss")
    s.add_argument("--max-results", type=int, default=lanes.MAX_RESULTS)
    s.add_argument("--include-domains", help="comma-separated; replaces the lane's domain list")
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_search)

    s = sub.add_parser("variants", help="forks, ports and adaptations of a named tool (GitHub); `round` logs them")
    s.add_argument("name", help="the tool's name as people write it, e.g. pstack")
    s.add_argument("--repo", help="its repository (owner/name or URL), to list forks changed after forking")
    s.add_argument("--host", help="the platform the user wants it on, e.g. 't3 code'; repos naming both come first")
    s.add_argument("--max-results", type=int, default=lanes.MAX_RESULTS)
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_variants)

    s = sub.add_parser("read", help="fetch a page in full (Exa contents) and register it as a source")
    s.add_argument("url")
    s.add_argument("--title")
    s.add_argument("--date", help="publication date if known")
    s.add_argument("--kind", choices=["web", "code", "docs", "paper", "issue", "discussion", "vendor"],
                   help="default: guessed from the URL")
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_read)

    s = sub.add_parser("source", help="register a source read in full (text via --file or stdin)")
    s.add_argument("url")
    s.add_argument("--file")
    s.add_argument("--title")
    s.add_argument("--date", help="publication date if known")
    s.add_argument("--kind", default="web", choices=["web", "code", "docs", "paper", "issue", "discussion", "vendor"])
    s.add_argument("--slug")
    s.set_defaults(fn=cmd_source)

    for name, fn, hlp in (("check", cmd_check, "check report.md citations"), ("gate", cmd_gate, "full done-check"), ("stats", cmd_stats, "run metrics for evals")):
        s = sub.add_parser(name, help=hlp)
        s.add_argument("--slug")
        s.set_defaults(fn=fn)

    s = sub.add_parser("finish", help="run the gate; on pass, close the run")
    s.add_argument("--slug")
    s.add_argument("--incomplete", action="store_true", help="close even if the gate fails (status=incomplete)")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("hook", help="Claude Code Stop hook entry point (reads hook JSON on stdin)")
    s.set_defaults(fn=cmd_hook)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
