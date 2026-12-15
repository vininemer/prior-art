"""Deterministic checks a learned skill must pass before it can be proposed (learn, State of the Art).

Adapted from the base project's `lib/validate.py` and `lib/format_spec.md` (MIT; source and commit in
../UPSTREAM.md, license in ../LICENSES/autoharness.txt). Kept: frontmatter with name/description,
description carries a trigger cue and fits a budget, body stays at rule altitude (line cap), no
placeholders, safety scan, secret scan, subfile path whitelist, every carried subfile is pointed at
from the body, carried .py files parse, no absolute paths (learned skills load in every project).
Changed: a smaller frontmatter reader (flat fields plus `>`/`|` scalars), our own limits, and a check
that a learned skill's name never collides with a skill someone else owns (done by learn.py).
"""
from __future__ import annotations

import ast
import re

import redact
import skills_guard

DESC_MAX_CHARS = 300          # learned skills sit beside hand-written ones; keep the trigger short
BODY_MAX_LINES = 40           # rule altitude: detail goes to references/
MAX_FILES = 8
MAX_FILE_BYTES = 64_000
SUBFILE_DIRS = ("references", "scripts", "templates", "assets")
EVIDENCE_PREFIX = "references/evidence-"

_FRONTMATTER = re.compile(r"\A---\r?\n(.*?)\r?\n---(?:\r?\n|\Z)", re.S)
_PLACEHOLDER = re.compile(r"\b(TODO|FIXME|XXX):|<(?:TODO|FIXME|XXX|TBD|PLACEHOLDER|REPLACE[_ ]?ME|INSERT[_ ]?HERE|FILL[_ ]?IN)>")
_ABS_PATH = re.compile(r"(?:/home/|/Users/|/root/)[^\s`)\]]+|\b[A-Za-z]:[\\/][^\s`)\]]+")
_SEGMENT = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
NAME_RE = re.compile(r"^[a-z0-9][a-z0-9-]{1,63}$")
_CUE = re.compile(r"(?i)\bwhen\b|\bquando\b|\buse (?:it |this )?(?:for|to|after|before)\b|\"[^\"]+\"|'[^']+'|`[^`]+`")


def frontmatter(body: str):
    m = _FRONTMATTER.match(body or "")
    if not m:
        return None
    fm, lines, i = {}, m.group(1).splitlines(), 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip() or line.lstrip().startswith("#") or line[0] in " \t" or ":" not in line:
            continue
        key, value = line.split(":", 1)
        v = value.strip()
        if v in (">", "|", ">-", "|-", ">+", "|+"):
            block = []
            while i < len(lines) and (not lines[i].strip() or lines[i][0] in " \t"):
                block.append(lines[i].strip())
                i += 1
            v = (" " if v.startswith(">") else "\n").join(b for b in block if b)
        elif len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            v = v[1:-1]
        fm[key.strip()] = v
    return fm


def body_lines(body: str) -> int:
    m = _FRONTMATTER.match(body or "")
    rest = body[m.end():] if m else (body or "")
    return sum(1 for ln in rest.splitlines() if ln.strip())


def check_subfile(rel) -> list:
    if not isinstance(rel, str) or "\\" in rel or rel.startswith("/"):
        return [f"{rel!r}: subfile paths are relative, with forward slashes"]
    parts = rel.split("/")
    if len(parts) < 2 or parts[0] not in SUBFILE_DIRS:
        return [f"{rel}: subfiles live under one of {', '.join(SUBFILE_DIRS)}/"]
    if any(not _SEGMENT.match(p) for p in parts):
        return [f"{rel}: every path segment is letters, digits, '.', '_' or '-' (no '..', no dotfiles)"]
    if rel.startswith(EVIDENCE_PREFIX):
        return [f"{rel}: evidence files are written by learn.py, never by a proposal"]
    return []


def check_skill(name: str, body: str, files: dict | None = None, *, full_body: bool = True) -> list:
    """Problems with a learned skill (SKILL.md text plus carried subfiles). Empty list = clean.

    full_body=False is a patch to a live skill: the line cap and description budget are not applied,
    so an over-long legacy skill can still be fixed (same exemption as the base).
    """
    problems = []
    files = files or {}
    if not isinstance(name, str) or not NAME_RE.match(name):
        problems.append(f"name {name!r}: lowercase letters, digits and hyphens, 2-64 chars")
    fm = frontmatter(body)
    if fm is None:
        return problems + ["SKILL.md needs a frontmatter block with name and description"]
    if fm.get("name") != name:
        problems.append(f"frontmatter name {fm.get('name')!r} must equal the skill name {name!r}")
    desc = fm.get("description", "")
    if not desc:
        problems.append("missing description")
    elif full_body:
        if len(desc) > DESC_MAX_CHARS:
            problems.append(f"description is {len(desc)} chars (max {DESC_MAX_CHARS}): one sentence, trigger first")
        if not _CUE.search(desc):
            problems.append("description has no trigger: say when to use it ('Use when ...') or quote what the user types")
    if full_body and body_lines(body) > BODY_MAX_LINES:
        problems.append(f"body is {body_lines(body)} non-blank lines (max {BODY_MAX_LINES}): state the rule, "
                        "move detail to references/")
    if body_lines(body) == 0:
        problems.append("skill body is empty")
    if _PLACEHOLDER.search(body):
        problems.append("contains TODO or a placeholder")
    if len(files) > MAX_FILES:
        problems.append(f"more than {MAX_FILES} subfiles")
    texts = [("SKILL.md", body)]
    for rel, content in files.items():
        problems += check_subfile(rel)
        if not isinstance(content, str):
            problems.append(f"{rel}: content must be text")
            continue
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            problems.append(f"{rel}: over {MAX_FILE_BYTES} bytes")
        if not re.search(r"(?<![A-Za-z0-9_./-])(?:\./)?" + re.escape(rel) + r"(?![A-Za-z0-9_/-])", body):
            problems.append(f"{rel} is carried but SKILL.md never points to it")
        if rel.endswith(".py"):
            try:
                ast.parse(content)
            except SyntaxError as e:
                problems.append(f"{rel} has a syntax error: {e}")
        texts.append((rel, content))
    for label, text in texts:
        guard = skills_guard.scan(text)
        if guard:
            problems.append(f"{label}: unsafe pattern {sorted(guard)}")
        hits = redact.secret_hits(text)
        if hits:
            problems.append(f"{label}: looks like a secret ({', '.join(hits)})")
        if _ABS_PATH.search(text):
            problems.append(f"{label}: absolute path {_ABS_PATH.search(text).group(0)!r}; learned skills load "
                            "in every project and must not name one machine's folders")
    return problems
