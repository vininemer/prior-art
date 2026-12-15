#!/usr/bin/env python3
"""orchestrate (State of the Art): read, check and write roles.md, the sheet that says
which model does each job.

    roles.py path                         where the user's roles.md lives, and whether it exists
    roles.py show [--roles FILE]          every role with its targets and where the line came from
    roles.py target ROLE [--roles FILE] [--catalog C.json ...]
                                          the delegate_task targets for ROLE, as JSON; exit 1 when
                                          a target cannot run on this T3 (never picks another one)
    roles.py check [FILE] [--catalog C.json ...]
                                          every problem in FILE (default: the user's roles.md)
    roles.py write CANDIDATE [--force]    check CANDIDATE and copy it to the user's roles.md

roles.md has one line per role, `<role>: <providerInstance>/<model> [option=value ...]`,
several targets separated by commas. Lines starting with `#` and blank lines are ignored.
A catalog is the JSON that T3's `orchestrator_capabilities` returns, saved to a file; pass
`--catalog` once per saved call (for example a plain call plus a `search` for a model the
short list omits) and their model lists are merged.

Adapted from an MIT-licensed sheet checker; UPSTREAM.md names the source.
Stdlib only. Run with any Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

ROLES = ("feature", "refactoring", "bug-fix", "perf-issue", "judgment and prose", "workers", "reviewers")
# Roles whose line may name several targets: one worker or one reviewer seat per target.
LIST_ROLES = ("workers", "reviewers")
# Roles whose author a reviewer must not share a family with.
AUTHOR_ROLES = ("feature", "refactoring", "bug-fix", "perf-issue")

SAMPLE = Path(__file__).resolve().parent.parent / "roles.md"
LINE = re.compile(r"^([a-z][a-z -]*[a-z]): (\S(?:.*\S)?)$")
TARGET = re.compile(r"^([A-Za-z0-9_-]+)/(\S+)$")
OPTION = re.compile(r"^([A-Za-z0-9_]+)=([A-Za-z0-9._-]+)$")
# Options that are ours, not the provider's: read here, never checked against T3 or sent to it.
META_OPTIONS = ("family",)


def user_path() -> Path:
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "state-of-the-art" / "roles.md"


def read_text(path: Path) -> str:
    """Decode the file once: UTF-16 (PowerShell 5.1 writes it), a UTF-8 BOM, CRLF endings."""
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw.decode("utf-16")
    else:
        text = raw.decode("utf-8-sig")
    return text.replace("\r\n", "\n").replace("\r", "\n")


def parse_entry(text: str) -> dict:
    """`provider/model opt=value ...` -> a delegate_task target. Raises ValueError."""
    words = text.split()
    if not words:
        raise ValueError("empty target")
    m = TARGET.match(words[0])
    if not m:
        raise ValueError(f'"{text.strip()}" does not start with <providerInstance>/<model>')
    options: dict = {}
    for pair in words[1:]:
        o = OPTION.match(pair)
        if not o:
            raise ValueError(f'"{text.strip()}": "{pair}" is not <option>=<value>')
        if o.group(1) in options:
            raise ValueError(f'"{text.strip()}" sets "{o.group(1)}" twice')
        options[o.group(1)] = o.group(2)
    return {"providerInstanceId": m.group(1), "model": m.group(2), "options": options}


# Model families by vendor, because models from one vendor share blind spots. The same table
# is in skills/review/scripts/review.py, and tests/test_orchestrate.py checks that they agree.
FAMILIES = (
    ("anthropic", r"claude|opus|sonnet|haiku|fable"),
    ("openai", r"gpt|chatgpt|codex|(^|[/_-])o\d"),
    ("google", r"gemini|gemma"),
    ("xai", r"grok"),
    ("meta", r"llama"),
    ("mistral", r"mistral|mixtral|codestral|devstral|magistral"),
    ("deepseek", r"deepseek"),
    ("alibaba", r"qwen"),
    ("moonshot", r"kimi|moonshot"),
    ("zhipu", r"glm|zhipu"),
    ("minimax", r"minimax"),
)


def family(model: str, options: dict | None = None) -> str:
    """The model's vendor (anthropic, openai, google, ...), or `unknown`. A `family=<vendor>`
    option on the roles.md line wins over the guess from the name."""
    if options and options.get("family"):
        return options["family"].strip().lower()
    m = (model or "").lower()
    for name, pattern in FAMILIES:
        if re.search(pattern, m):
            return name
    return "unknown"


def parse_sheet(text: str) -> tuple[dict, list]:
    """-> ({role: [target, ...]}, [problem, ...]). Grammar and role names only."""
    roles: dict = {}
    problems: list = []
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        m = LINE.match(line)
        if not m:
            problems.append(f'line {n}: not a "<role>: <targets>" line (lowercase role, one space after the colon, no indent)')
            continue
        role, value = m.group(1), m.group(2)
        if role not in ROLES:
            problems.append(f'line {n}: "{role}" is not a role (roles: {", ".join(ROLES)})')
            continue
        if role in roles:
            problems.append(f'line {n}: "{role}" appears twice')
            continue
        targets = []
        for part in value.split(","):
            try:
                targets.append(parse_entry(part))
            except ValueError as e:
                problems.append(f"line {n}: {role}: {e}")
        if len(targets) > 1 and role not in LIST_ROLES:
            problems.append(f"line {n}: {role} takes one target, not a list (only {' and '.join(LIST_ROLES)} take several)")
        keys = [(t["providerInstanceId"], t["model"]) for t in targets]
        if len(set(keys)) < len(keys) and role == "reviewers":
            problems.append(f"line {n}: reviewers lists the same model twice")
        roles[role] = targets
    return roles, problems


def load_catalog(paths: list) -> dict | None:
    """Merge saved orchestrator_capabilities results into {providerInstanceId: provider}."""
    if not paths:
        return None
    merged: dict = {}
    for p in paths:
        data = json.loads(read_text(Path(p)))
        for prov in data.get("providers", []):
            pid = prov.get("providerInstanceId")
            if pid not in merged:
                merged[pid] = dict(prov, models=list(prov.get("models") or []))
                continue
            have = {m.get("id") for m in merged[pid]["models"]}
            merged[pid]["models"] += [m for m in prov.get("models") or [] if m.get("id") not in have]
    return merged


def _allowed(option: dict) -> list:
    vals = option.get("values")
    if isinstance(vals, list):
        return [str(v).lower() if isinstance(v, bool) else str(v) for v in vals]
    if option.get("type") == "boolean":
        return ["true", "false"]
    return [o.get("id") for o in option.get("options") or []]


def check_target(t: dict, catalog: dict | None) -> list:
    """Why this target cannot run on this T3, or [] when it can (or no catalog was given)."""
    if catalog is None:
        return []
    at = f'{t["providerInstanceId"]}/{t["model"]}'
    prov = catalog.get(t["providerInstanceId"])
    if prov is None:
        return [f'{at}: no provider instance "{t["providerInstanceId"]}" in this T3 (instances: {", ".join(sorted(catalog))})']
    if not prov.get("canRunChildTask") or prov.get("canRunCrossProviderChildTask") is False:
        why = " ".join(prov.get("constraints") or [])
        return [f'{at}: "{t["providerInstanceId"]}" cannot run child tasks' + (f" ({why})" if why else "")]
    listed = next((m for m in prov.get("models") or [] if m.get("id") == t["model"]), None)
    if listed is None:
        return [f'{at}: "{t["providerInstanceId"]}" does not list model "{t["model"]}" '
                f'(if the list was short, save orchestrator_capabilities with search: "{t["model"]}" and pass it too)']
    known = listed.get("options") or []
    out = []
    for oid, value in t["options"].items():
        if oid in META_OPTIONS:
            continue
        opt = next((o for o in known if o.get("id") == oid), None)
        if opt is None:
            out.append(f'{at}: no option "{oid}" (has {", ".join(o.get("id") for o in known) or "none"})')
        elif value not in _allowed(opt):
            out.append(f"{at}: {oid}={value} is not one of {', '.join(_allowed(opt))}")
    return out


def check(text: str, catalog: dict | None, defaults: bool = True) -> list:
    """Every problem in the sheet as it will run: its own lines, plus (with `defaults`) the
    sample's line for each role it leaves out, since those come from the sample and must run
    here too."""
    roles, problems = parse_sheet(text)
    sample = parse_sheet(read_text(SAMPLE))[0] if defaults else {}
    for role in ROLES:
        if role in roles:
            label = role
        elif role in sample:
            roles[role], label = sample[role], f"{role} (no line here, so the sample's)"
        else:
            continue
        for t in roles[role]:
            problems += [f"{label}: {p}" for p in check_target(t, catalog)]
    reviewers = roles.get("reviewers")
    if reviewers:
        rev = {family(t["model"], t["options"]) for t in reviewers} - {"unknown"}
        for role in AUTHOR_ROLES:
            for t in roles.get(role, []):
                author = family(t["model"], t["options"])
                if not rev - {author}:
                    problems.append(f"reviewers: no model from another family than {role} ({author}), so review would report BLOCKED")
    return problems


def effective(roles_file: Path | None) -> tuple[dict, dict, list]:
    """-> (targets per role, source per role, problems), the user's file over the sample's lines."""
    sample, _ = parse_sheet(read_text(SAMPLE))
    path = roles_file or user_path()
    if roles_file is not None and not path.exists():
        return {}, {}, [f"{path}: no such file"]
    user, problems = ({}, []) if not path.exists() else parse_sheet(read_text(path))
    targets, source = {}, {}
    for role in ROLES:
        if role in user:
            targets[role], source[role] = user[role], str(path)
        elif role in sample:
            targets[role], source[role] = sample[role], f"sample ({SAMPLE})"
    return targets, source, problems


def _as_delegate_target(t: dict) -> dict:
    opts = {k: (v == "true" if v in ("true", "false") else v) for k, v in t["options"].items()
            if k not in META_OPTIONS}
    return {"providerInstanceId": t["providerInstanceId"], "model": t["model"], "options": opts}


def _fmt(t: dict) -> str:
    return " ".join([f'{t["providerInstanceId"]}/{t["model"]}'] + [f"{k}={v}" for k, v in t["options"].items()])


def main(argv: list | None = None) -> int:
    ap = argparse.ArgumentParser(prog="roles.py", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("path")
    p = sub.add_parser("show")
    p.add_argument("--roles", type=Path)
    p = sub.add_parser("target")
    p.add_argument("role")
    p.add_argument("--roles", type=Path)
    p.add_argument("--catalog", action="append", default=[])
    p = sub.add_parser("check")
    p.add_argument("file", nargs="?", type=Path)
    p.add_argument("--catalog", action="append", default=[])
    p = sub.add_parser("write")
    p.add_argument("candidate", type=Path)
    p.add_argument("--force", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "path":
        path = user_path()
        print(json.dumps({"path": str(path), "exists": path.exists(), "sample": str(SAMPLE)}))
        return 0

    if a.cmd == "show":
        targets, source, problems = effective(a.roles)
        for role in ROLES:
            if role in targets:
                print(f"{role}: {', '.join(_fmt(t) for t in targets[role])}    # from {source[role]}")
            else:
                print(f"{role}: (no line in the user's file or the sample)")
        for pr in problems:
            print(f"problem: {pr}")
        return 1 if problems else 0

    if a.cmd == "target":
        if a.role not in ROLES:
            print(json.dumps({"role": a.role, "problems": [f'"{a.role}" is not a role (roles: {", ".join(ROLES)})']}))
            return 1
        targets, source, problems = effective(a.roles)
        catalog = load_catalog(a.catalog)
        found = targets.get(a.role, [])
        problems = list(problems)
        if not found:
            problems.append(f"{a.role}: no line in the user's roles.md or the sample")
        for t in found:
            problems += check_target(t, catalog)
        print(json.dumps({
            "role": a.role,
            "source": source.get(a.role),
            "checked_against_t3": catalog is not None,
            "targets": [_as_delegate_target(t) for t in found],
            "families": [family(t["model"], t["options"]) for t in found],
            "problems": problems,
        }, indent=2))
        return 1 if problems else 0

    if a.cmd == "check":
        path = a.file or user_path()
        if not path.exists():
            print(f"{path}: no such file")
            return 1
        problems = check(read_text(path), load_catalog(a.catalog))
        for pr in problems:
            print(pr)
        if not problems:
            print("ok: every line parses" + (" and every target runs on this T3" if a.catalog else " (targets not checked: no --catalog)"))
        return 1 if problems else 0

    if a.cmd == "write":
        text = read_text(a.candidate)
        problems = check(text, None)
        if problems:
            for pr in problems:
                print(pr)
            return 1
        dest = user_path()
        if dest.exists() and read_text(dest) != text and not a.force:
            print(f"{dest} exists and differs; show the user the difference, then rerun with --force")
            return 3
        dest = dest.resolve() if dest.is_symlink() else dest
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {dest}")
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
