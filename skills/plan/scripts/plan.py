#!/usr/bin/env python3
"""plan (State of the Art): where to save a plan, and a check of a written plan's shape.

The skill (SKILL.md) tells the agent how to brainstorm and plan. This script checks the
parts of the plan format that can be checked mechanically, so they do not depend on the
agent remembering them:

- the plan opens with a plain block (no code, no file names) before the first section;
- it has a `mermaid` map, before the technical details;
- "Technical details" (in the user's language) is the last section;
- every acceptance criterion (AC-n) names its check;
- IDs are unique, no placeholders are left, and `status: approved` is not set while a
  blocking question is open;
- the contract (the Story section plus the acceptance criteria, each without its check)
  fits on one screen, and `status: approved` needs the contract the user confirmed, unchanged.

The user confirms the contract; a reviewer from another model family approves the plan.
`confirm` records the user's yes with a fingerprint of the contract, so a later change to the
story or a criterion shows up as `changed`. `verdict` records the reviewer's verdict: an
approval sets `status: approved`, and the third rejection in a row asks for the user.

Plans are kept outside the project by default, like research runs: in
$STATE_OF_THE_ART_HOME (default ~/.state-of-the-art) under plans/<project-key>/, keyed by the
repository's main folder, so a worktree finds the same plans. `--root <project dir>` puts them in
<project dir>/docs/plans/ instead, for when the user wants the plan in the project.

Stdlib only. Run with any Python 3.9+.

    plan.py path "<topic>" [--root DIR] [--date YYYY-MM-DD]
    plan.py check <plan file>
    plan.py confirm <plan file> [--task <roadmap item id>]
    plan.py verdict <plan file> --approved|--rejected --reviewer <agent/model> --author <agent/model>
"""
from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path

STATUSES = ("draft", "needs-input", "approved")

# Last-section headings the checker recognizes; other languages use TECH_MARKER.
TECH_HEADINGS = (
    "technical details",
    "detalhes tecnicos",
    "detalles tecnicos",
    "details techniques",
)
TECH_MARKER = "<!-- technical-details -->"

# The Story heading the checker recognizes; other languages use STORY_MARKER.
STORY_HEADINGS = ("story", "user story", "historia", "historia do usuario", "histoire")
STORY_MARKER = "<!-- story -->"
# One screen: the story's lines plus one line per criterion.
CONTRACT_MAX_LINES = 30
# Rejections in a row after which the reviewer and the author are stuck and the user decides.
MAX_REJECTIONS = 3

CHECK_LABEL = re.compile(
    r"\b(check|verifica[cç][aã]o|verificaci[oó]n|comprobaci[oó]n|v[eé]rification|pr[uü]fung)"
    r"(\s*\(manual\))?\s*:\s*\S",
    re.IGNORECASE,
)
MANUAL_LABEL = re.compile(r"\(manual\)\s*:", re.IGNORECASE)
BLOCKING = re.compile(r"\((blocking|bloqueante|bloqueadora|bloquant|bloquante)\)", re.IGNORECASE)
ASSUMED = re.compile(r"\((assumed|assumida|assumido|suposi[cç][aã]o|supuesto|supuesta|suppos[ée]e?)\b", re.IGNORECASE)
CODE_FILE = re.compile(
    r"\b[\w-]+\.(py|js|mjs|cjs|ts|tsx|jsx|rb|go|rs|java|kt|cs|php|sql|json|ya?ml|toml|ini|cfg|md|sh|ps1|html|css|scss|vue|svelte)\b",
    re.IGNORECASE,
)
PATH_LIKE = re.compile(r"(?<![\w/])[\w.-]+/[\w./-]*[\w-]\.[A-Za-z]{1,5}\b")
# Placeholders only in their placeholder forms, so ordinary words pass: "TODO pedido" is
# Portuguese ("every order") and "< 10 ou > 100" is a comparison, not a template slot.
PLACEHOLDER_WORD = re.compile(
    r"\bTBD\b|\bFIXME\b"
    r"|\bTODO\s*[:(]|\[\s*TODO\s*\]|^\s*(?:[-*+]\s+)?TODO\s*$"
    r"|(?<![\w./-])XXX(?![\w/-]|\.\w)"
)
# A template slot: <words with a space>, starting with a letter and ending on a non-space,
# or an ellipsis in brackets: <...>, [...].
PLACEHOLDER_ANGLE = re.compile(
    r"<(?!/?[a-zA-Z][a-zA-Z0-9]*\s*/?>)[^\W\d_][^<>\n]*\s[^<>\n]*\S>"
    r"|[<\[]\s*(?:\.\.\.|\u2026)\s*[>\]]"
)
ITEM_ID = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(?:\*\*)?(AC-\d+|D-\d+|Q-\d+|R\d+|U\d+)\b")


# ---------------------------------------------------------------- paths

def _state_home() -> Path:
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


def _slugify(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:60] or "plan"


# A plan's file name stays short, and the whole path stays under Windows' 260-character
# limit (MAX_PATH) with room for a collision suffix.
TOPIC_SLUG_MAX = 40
TOPIC_SLUG_MIN = 8
PATH_MAX = 240


def _topic_slug(text: str, limit: int = TOPIC_SLUG_MAX) -> str:
    """The topic as a file-name slug of at most `limit` characters, cut at a word boundary."""
    slug = _slugify(text)
    if len(slug) > limit:
        cut = slug[:limit]
        slug = (cut.rsplit("-", 1)[0] if "-" in cut[TOPIC_SLUG_MIN:] else cut).strip("-")
    return slug or "plan"


def _main_checkout(project: Path) -> Path:
    """The repository's main folder, also from inside one of its worktrees, so a plan written
    in one is found from the other. Without git, the folder itself."""
    try:
        out = subprocess.run(["git", "rev-parse", "--path-format=absolute", "--git-common-dir"],
                             cwd=str(project), capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return Path(project)
    common = out.stdout.strip()
    if out.returncode != 0 or not common:
        return Path(project)
    common_dir = Path(common)
    return common_dir.parent if common_dir.name == ".git" else Path(project)


def project_key(project: Path) -> str:
    """Folder name plus a hash of the path, for the repository's main folder (see _main_checkout)."""
    resolved = os.path.normcase(str(_main_checkout(Path(project)).resolve()))
    return f"{_slugify(Path(resolved).name)[:40]}-{hashlib.sha1(resolved.encode('utf-8')).hexdigest()[:8]}"


def plan_dir(project: Path, root: str | None = None) -> Path:
    if root:
        return Path(root) / "docs" / "plans"
    return _state_home() / "plans" / project_key(project)


def new_plan_path(topic: str, project: Path, root: str | None = None, date: str | None = None) -> Path:
    """A free path for a new plan: <dir>/<date>-<slug>.md, with -2, -3... on collision."""
    date = date or _dt.date.today().isoformat()
    d = plan_dir(project, root)
    full = os.path.abspath(d)
    room = PATH_MAX - len(full) - len(f"/{date}--99.md")
    if room < TOPIC_SLUG_MIN:
        raise OSError(f"the plans folder path is too long for a plan file ({len(full)} characters): {full}")
    d.mkdir(parents=True, exist_ok=True)
    base = f"{date}-{_topic_slug(topic, min(TOPIC_SLUG_MAX, room))}"
    n = 1
    while True:
        name = f"{base}.md" if n == 1 else f"{base}-{n}.md"
        p = d / name
        try:
            with open(p, "x", encoding="utf-8"):
                pass
            return p
        except FileExistsError:
            n += 1


# ---------------------------------------------------------------- check

def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text).strip().lower()


def _frontmatter(lines: list[str]) -> tuple[dict, int]:
    """Parse a simple `key: value` frontmatter. Returns (fields, index of first body line)."""
    if not lines or lines[0].strip() != "---":
        return {}, 0
    fields: dict = {}
    for i in range(1, len(lines)):
        line = lines[i]
        if line.strip() == "---":
            return fields, i + 1
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if m:
            fields[m.group(1).lower()] = m.group(2).strip().strip("'\"")
    return {}, 0  # no closing line: not frontmatter


def _strip_inline_code(line: str) -> str:
    return re.sub(r"`[^`]*`", "", line)


def _criterion_text(text: str) -> str:
    """What a criterion asks, without its check: the check is how it is proved, the author's call."""
    m = CHECK_LABEL.search(text)
    what = text[:m.start()] if m else text
    what = re.sub(r"^\s*(?:[-*+]|\d+[.)])\s+", "", what.strip())
    return re.sub(r"\s+", " ", what).strip()


def _contract_hash(story_lines: list[str], criteria: dict) -> str:
    def num(k: str) -> int:
        return int(k.split("-")[1])
    parts = [re.sub(r"\s+", " ", ln) for ln in story_lines]
    parts += [f"{k}: {criteria[k]}" for k in sorted(criteria, key=num)]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def _body_hash(lines: list[str]) -> str:
    """Fingerprint of the plan below its frontmatter: what the reviewer approved."""
    _, start = _frontmatter(lines)
    body = "\n".join(ln.rstrip() for ln in lines[start:]).strip()
    return hashlib.sha256(body.encode("utf-8")).hexdigest()[:16]


def set_fields(text: str, updates: dict) -> str:
    """Set frontmatter keys, keeping every other line as it is. Adds a frontmatter if there is none."""
    lines = text.split("\n")
    fields, start = _frontmatter(lines)
    if not start:
        head = ["---", *[f"{k}: {v}" for k, v in updates.items()], "---"]
        return "\n".join(head + lines)
    end = start - 1  # the closing ---
    done = set()
    for i in range(1, end):
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:", lines[i])
        if m and m.group(1).lower() in updates:
            key = m.group(1).lower()
            lines[i] = f"{key}: {updates[key]}"
            done.add(key)
    extra = [f"{k}: {v}" for k, v in updates.items() if k not in done]
    return "\n".join(lines[:end] + extra + lines[end:])


def _family(target: str) -> str:
    """Model vendor of an `agent/model` target, with the table `orchestrate` keeps."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "orchestrate" / "scripts"))
    try:
        import roles  # noqa: E402
    finally:
        sys.path.pop(0)
    return roles.family(target.strip().split("/")[-1].split()[0] if target.strip() else "")


def check_text(text: str) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    lines = text.splitlines()
    fields, start = _frontmatter(lines)
    body = lines[start:]

    status = fields.get("status")
    if fields and status not in STATUSES:
        problems.append(f"frontmatter status must be one of {', '.join(STATUSES)} (found: {status or 'none'})")

    # Walk the body once, tracking code fences.
    in_fence = False
    fence_lang = ""
    h1 = None
    h2: list[tuple[int, str, bool]] = []  # (line index, heading text, marked as technical details)
    mermaid_at: list[int] = []
    prose_lines: list[tuple[int, str]] = []  # lines outside code fences
    story_marked: list[bool] = []  # per h2: marked as the Story section
    for i, line in enumerate(body):
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            if not in_fence:
                in_fence = True
                fence_lang = stripped.lstrip("`~").strip().lower()
                if fence_lang.startswith("mermaid"):
                    mermaid_at.append(i)
            else:
                in_fence = False
                fence_lang = ""
            continue
        if in_fence:
            continue
        prose_lines.append((i, line))
        if re.match(r"^#\s+\S", line) and h1 is None:
            h1 = i
        elif re.match(r"^##\s+\S", line):
            prev = next((body[j].strip() for j in range(i - 1, -1, -1) if body[j].strip()), "")
            h2.append((i, line[2:].strip().strip("#").strip(), prev == TECH_MARKER))
            story_marked.append(prev == STORY_MARKER)
    if in_fence:
        problems.append("a code fence is opened and never closed")

    if h1 is None:
        problems.append("no title: the plan starts with a `# <title>` heading")

    # Opening block: between the title and the first section.
    first_h2 = h2[0][0] if h2 else len(body)
    open_from = (h1 + 1) if h1 is not None else 0
    opening = [body[i] for i in range(open_from, first_h2)]
    opening_text = [ln for ln in opening if ln.strip() and not ln.strip().startswith("<!--")]
    if not opening_text:
        problems.append("no plain opening block: write 3 to 5 lines in everyday words right after the title, before the first section")
    else:
        joined = " ".join(ln.strip() for ln in opening_text)
        if any(ln.strip().startswith(("```", "~~~")) for ln in opening):
            problems.append("the opening block holds a code block; move it to Technical details")
        if "`" in joined:
            problems.append("the opening block uses code formatting; say it in everyday words and move code terms to Technical details")
        hits = sorted(set(m.group(0) for m in CODE_FILE.finditer(joined)) | set(m.group(0) for m in PATH_LIKE.finditer(joined)))
        if hits:
            problems.append("the opening block names files or paths (" + ", ".join(hits[:5]) + "); move them to Technical details")
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", joined) if s.strip()]
        if len(opening_text) > 8 or len(sentences) > 7:
            warnings.append("the opening block is long; keep it to 3 to 5 lines")

    # Technical details: present, last.
    tech = [k for k, (_, title, marked) in enumerate(h2) if marked or _fold(title) in TECH_HEADINGS]
    if not tech:
        problems.append(
            "no Technical details section: end the plan with a section named 'Technical details' in the user's "
            "language ('Detalhes técnicos', 'Detalles técnicos', 'Détails techniques'), or put "
            f"'{TECH_MARKER}' before its heading"
        )
        tech_line = len(body)
    else:
        if tech[-1] != len(h2) - 1:
            after = ", ".join(t for _, t, _ in h2[tech[-1] + 1:])
            problems.append(f"Technical details must be the last section; found after it: {after}")
        tech_line = h2[tech[0]][0]

    # Map.
    if not mermaid_at:
        problems.append("no map: add a short ```mermaid diagram (today, what comes in, where we end up)")
    elif min(mermaid_at) > tech_line:
        problems.append("the mermaid map is inside Technical details; put it near the top, after the opening block")

    # IDs, criteria and questions (in the plain part, before Technical details).
    defs: dict[str, list[str]] = {}
    criteria: dict[str, str] = {}
    current = None
    current_indent = 0
    after_blank = False
    for i, line in prose_lines:
        if i >= tech_line:
            break
        indent = len(line.expandtabs(4)) - len(line.expandtabs(4).lstrip())
        m = ITEM_ID.match(line)
        if m:
            current = m.group(1)
            current_indent = indent
            after_blank = False
            defs.setdefault(current, []).append(line)
            if current.startswith("AC-"):
                criteria[current] = criteria.get(current, "") + " " + line
            continue
        if not line.strip():
            after_blank = True
            continue
        is_item = re.match(r"^\s*(?:[-*+]|\d+[.)])\s+", line)
        nested = indent > current_indent  # an indented line or sub-item under the item above
        lazy = not is_item and not after_blank  # a wrapped line of the item above
        after_blank = False
        if current and not re.match(r"^#{1,6}\s", line) and (nested or lazy):
            defs[current][-1] += " " + line.strip()
            if current.startswith("AC-"):
                criteria[current] += " " + line
            continue
        current = None
    dups = sorted(k for k, v in defs.items() if len(v) > 1)
    if dups:
        problems.append("duplicate IDs: " + ", ".join(dups))

    if not criteria:
        problems.append("no acceptance criteria: list them as '- **AC-1** <outcome>. Check: <how it is checked>.'")
    no_check = [k for k, v in criteria.items() if not CHECK_LABEL.search(v)]
    if no_check:
        problems.append(
            "acceptance criteria without a check: " + ", ".join(no_check)
            + " (end each with 'Check: <test, command or scenario>' or 'Check (manual): <who checks what, when>'; "
            "'Verificação:' in Portuguese)"
        )

    questions = {k: " ".join(v) for k, v in defs.items() if k.startswith("Q-")}
    blocking = sorted(k for k, v in questions.items() if BLOCKING.search(v))
    if blocking and status == "approved":
        problems.append("status is approved but blocking questions are open: " + ", ".join(blocking))
    elif blocking and status == "draft":
        warnings.append("blocking questions are open (" + ", ".join(blocking) + "); status should be needs-input")

    # Placeholders anywhere outside code.
    leftovers = []
    for _, line in prose_lines:
        bare = _strip_inline_code(line)
        if PLACEHOLDER_WORD.search(bare) or PLACEHOLDER_ANGLE.search(bare):
            leftovers.append(line.strip()[:80])
    if leftovers:
        problems.append("placeholders left: " + " | ".join(leftovers[:5]))

    # The contract: the story and what each criterion asks, without its check (the how).
    story_idx = [k for k, (_, title, _) in enumerate(h2) if story_marked[k] or _fold(title) in STORY_HEADINGS]
    story_lines: list[str] = []
    if story_idx:
        k = story_idx[0]
        end = h2[k + 1][0] if k + 1 < len(h2) else len(body)
        story_lines = [ln.strip() for i, ln in prose_lines if h2[k][0] < i < end and ln.strip()]
    wanted = {k: _criterion_text(v) for k, v in criteria.items()}
    contract_lines = len(story_lines) + len(wanted)
    if contract_lines > CONTRACT_MAX_LINES:
        problems.append(
            f"the contract does not fit on one screen: {contract_lines} lines (the story's lines plus one per "
            f"criterion), at most {CONTRACT_MAX_LINES}; cut it or split the work into more than one story"
        )
    fingerprint = _contract_hash(story_lines, wanted)
    if fields.get("contract") == "confirmed":
        contract_status = "confirmed" if fields.get("contract_hash") == fingerprint else "changed"
    else:
        contract_status = "draft"
    if contract_status == "changed":
        problems.append(
            "the story or a criterion changed after the user confirmed them: show the user the change, "
            "ask again, then run `plan.py confirm`"
        )
    elif status == "approved" and contract_status != "confirmed":
        problems.append("status is approved but the user has not confirmed the story and the criteria "
                        "(run `plan.py confirm` after their yes)")
    if status == "approved":
        if not fields.get("approved_by"):
            problems.append("status is approved but no reviewer is recorded: only `plan.py verdict --approved` "
                            "from a reviewer of another family approves a plan")
        elif fields.get("approved_hash") and fields["approved_hash"] != _body_hash(lines):
            problems.append("the plan changed after the reviewer approved it: send it to the reviewer again "
                            "and record the new verdict with `plan.py verdict`")

    decisions = {k: " ".join(v) for k, v in defs.items() if k.startswith("D-")}
    counts = {
        "criteria": len(criteria),
        "manual_checks": sum(1 for v in criteria.values() if MANUAL_LABEL.search(v)),
        "decisions": len(decisions),
        "assumed": sum(1 for v in decisions.values() if ASSUMED.search(v)),
        "open_questions": len(questions),
        "blocking_questions": len(blocking),
        "steps": sum(1 for k in defs if re.fullmatch(r"U\d+", k)),
        "contract_lines": contract_lines,
        "rejections": int(fields.get("rejections") or 0),
    }
    return {
        "status": "ok" if not problems else "problems",
        "plan_status": status,
        "contract_status": contract_status,
        "contract_hash": fingerprint,
        "criteria": {k: ("manual" if MANUAL_LABEL.search(v) else "auto")
                     for k, v in sorted(criteria.items(), key=lambda kv: int(kv[0].split("-")[1]))},
        "problems": problems,
        "warnings": warnings,
        "counts": counts,
    }


# ---------------------------------------------------------------- CLI

def cmd_path(args) -> int:
    try:
        p = new_plan_path(args.topic, Path.cwd(), args.root, args.date)
    except OSError as e:
        print(json.dumps({"status": "problems", "problems": [
            f"could not create the plan file: {e}. Use a shorter topic, or set STATE_OF_THE_ART_HOME "
            "(or --root) to a shorter folder."]}, ensure_ascii=False))
        return 1
    print(json.dumps({"path": str(p)}, ensure_ascii=False))
    return 0


def cmd_check(args) -> int:
    p = Path(args.file)
    if not p.is_file():
        print(json.dumps({"status": "problems", "problems": [f"no such file: {p}"]}, ensure_ascii=False))
        return 1
    res = check_text(p.read_text(encoding="utf-8"))
    res["file"] = str(p)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["status"] == "ok" else 1


def _read_plan(path: str):
    p = Path(path)
    if not p.is_file():
        print(json.dumps({"status": "problems", "problems": [f"no such file: {p}"]}, ensure_ascii=False))
        return None, None
    return p, p.read_text(encoding="utf-8")


def cmd_confirm(args) -> int:
    """Record the user's yes to the story and criteria as they are now."""
    p, text = _read_plan(args.file)
    if p is None:
        return 1
    res = check_text(text)
    fields, _ = _frontmatter(text.split("\n"))
    updates = {"contract": "confirmed", "contract_hash": res["contract_hash"]}
    if not fields.get("status"):
        updates["status"] = "draft"
    if args.task:
        updates["task"] = args.task
    if fields.get("contract_hash") and fields.get("contract_hash") != res["contract_hash"]:
        updates["rejections"] = 0  # a new contract starts a new count of rejections
        if fields.get("status") == "approved":
            updates["status"] = "draft"  # the contract changed, so the plan built on it is reviewed again
        if fields.get("approved_by") or fields.get("approved_hash"):
            updates.update(approved_by="", approved_hash="")
    p.write_text(set_fields(text, updates), encoding="utf-8")
    print(json.dumps({"status": "ok", "contract_status": "confirmed", "contract_hash": res["contract_hash"],
                      "plan_status": updates.get("status", fields.get("status")), "file": str(p)},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_verdict(args) -> int:
    """Record the verdict of a reviewer from another model family on this version of the plan."""
    p, text = _read_plan(args.file)
    if p is None:
        return 1

    def refuse(msg: str) -> int:
        print(json.dumps({"status": "refused", "problems": [msg], "file": str(p)}, ensure_ascii=False, indent=2))
        return 1

    reviewer, author = _family(args.reviewer), _family(args.author)
    if "unknown" in (reviewer, author):
        return refuse(f"cannot tell the model family of {args.reviewer!r} or {args.author!r}; name them as <agent>/<model>")
    if reviewer == author:
        return refuse(f"the reviewer ({args.reviewer}) is from the author's family ({author}); "
                      "the plan needs a reviewer from another family")
    res = check_text(text)
    if res["contract_status"] != "confirmed":
        return refuse(f"the user has not confirmed this story and these criteria (contract: {res['contract_status']}); "
                      "confirm them with the user first")
    fields, _ = _frontmatter(text.split("\n"))
    if args.approved:
        # Judge it as the approved plan it would become: open blocking questions count then.
        updates = {"status": "approved", "approved_by": args.reviewer, "rejections": 0,
                   "approved_hash": _body_hash(text.splitlines())}
        shape = check_text(set_fields(text, updates))["problems"]
        if shape:
            return refuse("fix the plan before approving it: " + "; ".join(shape))
        out = {"status": "ok", "plan_status": "approved", "rejections": 0}
    else:
        n = int(fields.get("rejections") or 0) + 1
        updates = {"status": "draft", "rejections": n, "approved_by": "", "approved_hash": ""}
        out = {"status": "ok", "plan_status": "draft", "rejections": n, "ask_user": n >= MAX_REJECTIONS}
        if n >= MAX_REJECTIONS:
            out["next"] = (f"{n} rejections in a row: stop, show the user what the reviewer and the author "
                           "disagree on, and let them decide")
        else:
            out["next"] = "fix what the reviewer found and send the plan again; do not call the user"
    p.write_text(set_fields(text, updates), encoding="utf-8")
    out["file"] = str(p)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="plan.py", description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("path", help="print a free path for a new plan (created empty)")
    s.add_argument("topic")
    s.add_argument("--root", help="project dir: save in <root>/docs/plans/ instead of outside the project")
    s.add_argument("--date", help="date prefix, YYYY-MM-DD (default: today)")
    s.set_defaults(fn=cmd_path)

    s = sub.add_parser("check", help="check a written plan's shape")
    s.add_argument("file")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("confirm", help="record that the user confirmed the story and the criteria as they are now")
    s.add_argument("file")
    s.add_argument("--task", help="the roadmap item that holds this story (for example task-12)")
    s.set_defaults(fn=cmd_confirm)

    s = sub.add_parser("verdict", help="record a reviewer's verdict on the plan (another model family)")
    s.add_argument("file")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--approved", action="store_true")
    g.add_argument("--rejected", action="store_true")
    s.add_argument("--reviewer", required=True, help="<agent>/<model> of the reviewer")
    s.add_argument("--author", required=True, help="<agent>/<model> that wrote the plan")
    s.set_defaults(fn=cmd_verdict)

    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
