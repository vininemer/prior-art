#!/usr/bin/env python3
"""loop (State of the Art): keep the agent from calling work done before it is verified.

The skill (SKILL.md) runs the cycle plan -> work -> review -> lesson -> repeat, or one
pass from request to pull request. This script holds the part prompt text alone does
not reliably get followed: "done" needs a review and a passing project check on the
SAME revision of the code. A Stop hook (`hook_decision`) holds the agent back up to
MAX_HOOK_BLOCKS times; then it lets the agent stop and has it declare the work
INCOMPLETE, naming what is missing. A pending lesson is recorded but never holds
anything back.

Stdlib only. Run with any Python 3.9+, from the project root.

State lives outside the project, in $STATE_OF_THE_ART_HOME (default ~/.state-of-the-art)
under loops/<project-key>/, with the same project key the research piece uses:
    <slug>/loop.json      state: goal, mode, check command, reviews, checks, hook blocks
    <slug>/checks/<n>.log tail of each check run's output
    .active               slug of the loop in progress (read by the Stop hook)

The project is the git top level of the folder a command runs in (or the folder itself
outside git), the same for every command and the hook, so a nested folder finds the loop.
A loop belongs to the session that started it; the hook ignores Stop events from others.

A revision is a fingerprint of the project's files as they are now: in a git
repository, the committed tree plus uncommitted and untracked (not ignored) changes;
elsewhere, every file's path, size and modification time. Notes under docs/learnings/
and roadmap items under backlog/tasks/ are left out, so writing a note or ticking a
verified criterion never makes a review, a check or a verification stale.

With a plan (`start --plan`), done also needs a verification: someone who did not write
the code checked each acceptance criterion on the current revision (`verify`).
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

MAX_HOOK_BLOCKS = 3                  # Stop-hook blocks per loop before it is declared incomplete
DEFAULT_MAX_CYCLES = 5               # cycles before `cycle` asks the agent to check in with the user
CHECK_TIMEOUT = 1800                 # seconds for `check --run`
LOG_TAIL = 4000                      # characters of check output kept in the log and the reply
# Lesson notes and roadmap items: left out of the revision fingerprint, so writing a note or
# ticking a verified criterion on the roadmap never makes a review, a check or a verification stale.
LESSON_PATHS = ("docs/learnings/", "backlog/tasks/")
SKIP_DIRS = {".git", ".hg", ".svn", "node_modules", "__pycache__", ".venv", "venv", ".tox",
             ".mypy_cache", ".pytest_cache", ".ruff_cache", "dist", "build", "target", ".next"}
MAX_WALK_FILES = 50000               # non-git fingerprint stops counting files here
NOISE_SUFFIXES = (".pyc", ".pyo", ".class", ".o")
STALE_HOURS = 12                     # the hook ignores a loop nobody touched for this long
# The review piece's verdict words. Only the first two let work count as reviewed.
REVIEW_VERDICTS = ("ready", "ready-with-fixes", "not-ready", "blocked")
VERIFY_RESULTS = ("pass", "fail", "manual")
COUNTING_VERDICTS = ("ready", "ready-with-fixes")
SCRIPT = "loop.py"
MAX_GOAL_SLUG = 24                   # characters of the goal kept in a loop's folder name
MAX_STATE_PATH = 240                 # longest state path allowed (Windows stops at 260)
# Where `start` finds the id of the session it runs in. The Stop payload carries the same
# id as `session_id` (Claude Code, Codex) or `conversationId` (Antigravity).
SESSION_ENV = ("STATE_OF_THE_ART_SESSION", "CLAUDE_CODE_SESSION_ID", "CODEX_THREAD_ID")


# ---------------------------------------------------------------- helpers

def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _out(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _slugify(text: str) -> str:
    # Same as research's pa.py, so both pieces give a project the same key.
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:60] or "run"


def _state_home() -> Path:
    # PRIOR_ART_HOME is the name this variable had before the project was renamed.
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


def project_key(project: Path) -> str:
    """The per-project folder name research's `_default_root` uses: one folder per project path."""
    resolved = os.path.normcase(str(Path(project).resolve()))
    return f"{_slugify(Path(resolved).name)[:40]}-{hashlib.sha1(resolved.encode('utf-8')).hexdigest()[:8]}"


def loops_root(project: Path) -> Path:
    return _state_home() / "loops" / project_key(project)


def project_root(path) -> Path:
    """The project a folder belongs to: its git top level when there is one, else the folder.
    Every command and the Stop hook resolve it this way, so a nested folder finds the loop."""
    p = Path(path).resolve()
    try:
        top = _git(p, "rev-parse", "--show-toplevel")
    except (OSError, subprocess.SubprocessError):
        return p
    out = top.stdout.decode("utf-8", "replace").strip()
    return Path(out).resolve() if top.returncode == 0 and out else p


def _project(args) -> Path:
    p = getattr(args, "project", None)
    return project_root(p if p else Path.cwd())


def _env_session() -> str | None:
    for name in SESSION_ENV:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return None


def _payload_session(payload: dict) -> str | None:
    value = payload.get("session_id") or payload.get("conversationId")
    return str(value).strip() or None if value else None


def _same_command(a: str | None, b: str | None) -> bool:
    return bool(a) and bool(b) and " ".join(a.split()) == " ".join(b.split())


def _loop_dir(project: Path) -> Path:
    root = loops_root(project)
    active = root / ".active"
    if not active.exists():
        sys.exit("no active loop in this project: run `loop.py start` first")
    d = root / active.read_text(encoding="utf-8").strip()
    if not (d / "loop.json").exists():
        sys.exit(f"loop not found: {d}")
    return d


def _load(d: Path) -> dict:
    return json.loads((d / "loop.json").read_text(encoding="utf-8"))


def _save(d: Path, state: dict) -> None:
    state["updated_at"] = _now()
    tmp = d / "loop.json.tmp"
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(d / "loop.json")


def _clear_active(d: Path, state: dict) -> None:
    active = d.parent / ".active"
    if active.exists() and active.read_text(encoding="utf-8").strip() == state["slug"]:
        active.unlink()


# ---------------------------------------------------------------- model families

# Model families by vendor. The same table is in skills/review/scripts/review.py and
# skills/orchestrate/scripts/roles.py; tests/test_loop.py checks that they agree.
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


def model_family(target: str) -> str:
    """Vendor of an `agent/model` (or bare model) name, or `unknown`, for the cross-family rule."""
    model = target.strip().split("/")[-1].split()[0].lower() if target.strip() else ""
    for family, pattern in FAMILIES:
        if re.search(pattern, model):
            return family
    return "unknown"


def _verdict(text: str) -> str:
    return re.sub(r"[\s_]+", "-", text.strip().lower())


def _split_targets(text: str | None) -> list[str]:
    return [t.strip() for t in (text or "").split(",") if t.strip()]


# ---------------------------------------------------------------- revision

def _git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, timeout=60)


def _excluded(path: str) -> bool:
    path = path.replace("\\", "/")
    return any(path.startswith(p) for p in LESSON_PATHS)


def _noise(path: str) -> bool:
    """Untracked output a check leaves behind (caches, build dirs), even with no .gitignore."""
    parts = path.replace("\\", "/").split("/")
    return any(part in SKIP_DIRS for part in parts[:-1]) or parts[-1].endswith(NOISE_SUFFIXES)


def revision(project: Path) -> dict:
    """Fingerprint of the project's files now. {"id", "head", "dirty", "vcs"}."""
    project = Path(project)
    try:
        top = _git(project, "rev-parse", "--show-toplevel")
    except (OSError, subprocess.SubprocessError):
        top = None
    if top is not None and top.returncode == 0:
        return _git_revision(Path(top.stdout.decode("utf-8", "replace").strip()))
    return _walk_revision(project)


def _git_revision(top: Path) -> dict:
    h = hashlib.sha256()
    excludes = [f":(exclude,top){p.rstrip('/')}" for p in LESSON_PATHS]
    head = _git(top, "rev-parse", "--verify", "--quiet", "HEAD")
    head_sha = head.stdout.decode().strip() if head.returncode == 0 else ""
    if head_sha:
        tree = _git(top, "ls-tree", "-r", "-z", "--full-tree", "HEAD")  # -z: paths with accents stay unquoted
        for line in tree.stdout.decode("utf-8", "replace").split("\0"):
            if not line:
                continue
            path = line.split("\t", 1)[-1]
            if not _excluded(path):
                h.update(line.encode("utf-8") + b"\n")
        diff = _git(top, "diff", "HEAD", "--binary", "--", ":/", *excludes).stdout
    else:  # a repository with no commit yet: staged and unstaged changes are everything
        diff = _git(top, "diff", "--cached", "--binary", "--", ":/", *excludes).stdout
        diff += _git(top, "diff", "--binary", "--", ":/", *excludes).stdout
    h.update(b"\0diff\0" + diff)
    others = _git(top, "ls-files", "-z", "--others", "--exclude-standard", "--full-name").stdout
    untracked = sorted(p for p in others.decode("utf-8", "replace").split("\0") if p and not _excluded(p) and not _noise(p))
    for rel in untracked:
        h.update(b"\0new\0" + rel.encode("utf-8") + b"\0")
        try:
            h.update(hashlib.sha256((top / rel).read_bytes()).digest())
        except OSError:
            h.update(b"unreadable")
    dirty = bool(diff) or bool(untracked)
    short = head_sha[:10] if head_sha else "no-commit"
    digest = h.hexdigest()[:16]
    # Uncommitted changes get their own label, so two dirty states read differently.
    return {"id": digest, "head": short + (f"+changes-{digest[:6]}" if dirty else ""), "dirty": dirty, "vcs": "git"}


def _walk_revision(project: Path) -> dict:
    h = hashlib.sha256()
    count = 0
    for dirpath, dirnames, filenames in os.walk(project):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = Path(dirpath) / name
            rel = full.relative_to(project).as_posix()
            if _excluded(rel) or rel.endswith(NOISE_SUFFIXES):
                continue
            try:
                st = full.stat()
            except OSError:
                continue
            h.update(f"{rel}\0{st.st_size}\0{st.st_mtime_ns}\n".encode("utf-8"))
            count += 1
            if count >= MAX_WALK_FILES:
                break
        if count >= MAX_WALK_FILES:
            break
    digest = h.hexdigest()[:16]
    return {"id": digest, "head": f"files-{digest[:6]}", "dirty": True, "vcs": "none"}


def _is_revision(given: str, rev: dict, project: Path) -> bool:
    """Whether `given` names the code as it is now: the revision id or label `status` prints,
    or a commit (7+ hex characters) that is HEAD while nothing is changed beyond it."""
    g = (given or "").strip().lower()
    if not g:
        return False
    if g in (rev["id"].lower(), rev["head"].lower()):
        return True
    if rev["vcs"] == "git" and not rev["dirty"] and re.fullmatch(r"[0-9a-f]{7,40}", g):
        head = _git(project, "rev-parse", "--verify", "--quiet", "HEAD")
        return head.returncode == 0 and head.stdout.decode().strip().lower().startswith(g)
    return False


def _require_revision(given: str | None, rev: dict, project: Path, what: str) -> None:
    if not given:
        sys.exit(f"--revision is required: name the revision the {what} is for (the `revision` "
                 f"`{SCRIPT} status` printed before it started, or the commit it ran on)")
    if not _is_revision(given, rev, project):
        sys.exit(f"the {what} is for revision {given}, but the code is now at {rev['head']}: it covers other "
                 f"code and does not count. Run the {what} again on the code as it is now, then record it "
                 "with that revision")


# ---------------------------------------------------------------- gate

def _last(items: list, rev_id: str, pred=lambda x: True):
    for item in reversed(items):
        if item["revision"] == rev_id and pred(item):
            return item
    return None


def _no_check(state: dict) -> bool:
    return bool(state.get("no_check")) and not state.get("check_command")


def latest_review(state: dict, rid: str):
    """The last review recorded on this revision, whatever it said: a later Not ready
    overrides an earlier Ready."""
    return _last(state["reviews"], rid)


def latest_check(state: dict, rid: str):
    """The last run of the loop's configured check on this revision, passed or not: a later
    failure (a CI run, say) overrides an earlier pass. Runs of another command never count."""
    cmd = state.get("check_command")
    return _last(state["checks"], rid, lambda c: _same_command(c.get("command"), cmd))


def gate(state: dict, rev: dict) -> dict:
    """What "done" still lacks on the current revision. Lessons are never part of it.

    `pass` lets the agent stop; `verified` also needs a check, so a loop started with
    --no-check can pass but is never verified: it ends as "unverified", not "complete".
    """
    missing = []
    rid = rev["id"]
    review = latest_review(state, rid)
    if review is None:
        if state["reviews"]:
            missing.append(f"review: the last review was on an older revision ({state['reviews'][-1]['head']}); "
                           f"the code changed since, so review it again on {rev['head']}")
        else:
            missing.append(f"review: no review recorded; run the review piece on revision {rev['head']} "
                           f"and record it with `{SCRIPT} review`")
    elif review["verdict"] == "blocked":
        missing.append(f"review on revision {rev['head']} was BLOCKED ({review.get('note') or 'no reviewer from another model family'}); "
                       "a review only counts when it ran with a reviewer from another model family")
    elif review["verdict"] not in COUNTING_VERDICTS:
        missing.append(f"review on revision {rev['head']} said Not ready ({review.get('note') or 'findings to fix'}); "
                       "fix the findings, then run the check and the review again")
    no_check = _no_check(state)
    if not no_check:
        check = latest_check(state, rid)
        cmd = state.get("check_command")
        if check is not None and not check["passed"]:
            where = f" ({check['evidence']})" if check.get("evidence") else ""
            missing.append(f"check: `{check['command']}` FAILED on revision {rev['head']} (exit {check.get('exit_code')}){where}; "
                           "fix the cause, never by skipping or weakening a test")
        elif check is None and any(_same_command(c.get("command"), cmd) for c in state["checks"]):
            older = [c for c in state["checks"] if _same_command(c.get("command"), cmd)][-1]
            missing.append(f"check: the last check ran on an older revision ({older['head']}); "
                           f"run `{SCRIPT} check --run` again on {rev['head']}")
        elif check is None:
            missing.append(f"check: `{cmd}` has not run on revision {rev['head']}; run `{SCRIPT} check --run`")
    criteria = state.get("criteria")
    if criteria:
        v = _last(state.get("verifications", []), rid)
        if v is None:
            older = state.get("verifications")
            missing.append(
                f"verification: the last one was on an older revision ({older[-1]['head']}); verify again on {rev['head']}"
                if older else
                f"verification: no one has checked the acceptance criteria on revision {rev['head']}; have a "
                f"verifier who did not write the code check each one and record it with `{SCRIPT} verify`")
        else:
            status = {k: v["results"].get(k, {}).get("status") for k in criteria}
            failed = [k for k, kind in criteria.items() if status[k] == "fail" or (kind == "auto" and status[k] != "pass")]
            if failed:
                missing.append(f"verification on revision {rev['head']}: {', '.join(failed)} did not pass; "
                               "fix the code, then run the check, the review and the verification again")
    out = {"pass": not missing, "verified": not missing and not no_check, "missing": missing,
           "revision": rev["head"]}
    if no_check:
        out["unverified"] = (f"this loop has no check ({state['no_check']}): it can end as unverified at best, "
                             "never as complete; say in the reply that the work was not checked")
    return out


def _lesson_summary(state: dict) -> dict:
    lesson = state.get("lesson") or {"status": "not recorded"}
    return lesson


# ---------------------------------------------------------------- commands

def cmd_start(args) -> None:
    project = _project(args)
    root = loops_root(project)
    active = root / ".active"
    if active.exists() and not args.force:
        cur = active.read_text(encoding="utf-8").strip()
        sys.exit(f"a loop is already active in this project: '{cur}'. Finish it "
                 f"(`loop.py finish` or `finish --incomplete`) or pass --force to replace it")
    if not args.check and not args.no_check:
        sys.exit("name the project's check: --check \"<command that runs its tests or build>\", "
                 "or --no-check \"<why this project has none>\"")
    # The goal stays whole in loop.json; the folder name keeps only a short piece of it, so a
    # long goal never makes a state path too long (Windows fails past 260 characters).
    slug = f"{_dt.datetime.now().strftime('%Y%m%d-%H%M%S')}-{_slugify(args.goal)[:MAX_GOAL_SLUG].strip('-') or 'run'}"
    d = root / slug
    longest = d / "checks" / "9999.log"
    if len(str(longest)) > MAX_STATE_PATH:
        sys.exit(f"the loop's state folder would be too long for this system ({len(str(longest))} characters, "
                 f"limit {MAX_STATE_PATH}): {d}. Set STATE_OF_THE_ART_HOME to a shorter folder and start again")
    try:
        (d / "checks").mkdir(parents=True, exist_ok=True)
    except OSError as e:
        sys.exit(f"cannot create the loop's state folder {d}: {e}")
    criteria = _plan_criteria(args.plan) if args.plan else None
    rev = revision(project)
    session = args.session or _env_session()
    state = {
        "goal": args.goal,
        "slug": slug,
        "mode": args.mode,
        "project": str(project),
        "session": session,
        "session_from": "start" if session else None,
        "check_command": args.check,
        "no_check": args.no_check,
        "max_cycles": args.max_cycles,
        "started_at": _now(),
        "start_revision": rev,
        "cycles": [{"n": 1, "note": "first cycle", "at": _now()}],
        "reviews": [],
        "checks": [],
        "waiting": None,
        "lesson": None,
        "hook_blocks": 0,
        "plan": str(Path(args.plan).resolve()) if args.plan else None,
        "criteria": criteria,
        "verifications": [],
        "status": "active",
        "finished_at": None,
    }
    _save(d, state)
    active.write_text(slug, encoding="utf-8")
    out = {"loop_dir": str(d), "slug": slug, "mode": args.mode, "revision": rev["head"],
           "revision_id": rev["id"], "check": args.check or f"none: {args.no_check}", "session": session}
    if not session:
        out["session_note"] = ("no session id found: the first Stop event after the code changes claims "
                               "this loop; pass --session <id> to name the owner")
    if args.no_check:
        out["unverified"] = "with no check, this loop can end as unverified at best, never as complete"
    _out(out)


def _plan_criteria(path: str) -> dict:
    """Acceptance criteria of an approved plan, each `auto` or `manual`, read with plan.py."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plan" / "scripts"))
    try:
        import plan  # noqa: E402
    finally:
        sys.path.pop(0)
    p = Path(path)
    if not p.is_file():
        sys.exit(f"no such plan file: {p}")
    res = plan.check_text(p.read_text(encoding="utf-8"))
    if res["status"] != "ok" or res["plan_status"] != "approved":
        sys.exit(f"the plan is not approved (plan_status: {res['plan_status']}; problems: "
                 f"{'; '.join(res['problems']) or 'none'}): send it back to `plan`")
    return res["criteria"]


def cmd_set_plan(args) -> None:
    """Attach the plan `plan` approved after the loop started: its criteria must then be verified."""
    d = _loop_dir(_project(args))
    state = _load(d)
    state["criteria"] = _plan_criteria(args.file)
    state["plan"] = str(Path(args.file).resolve())
    _save(d, state)
    _out({"plan": state["plan"], "criteria": state["criteria"],
          "note": "a verifier who did not write the code must check every criterion before the loop can finish"})


def _parse_result(text: str) -> tuple:
    m = re.match(r"^\s*(AC-\d+)\s*=\s*(\w+)\s*(?::\s*(.*))?$", text, re.DOTALL)
    if not m or m.group(2).lower() not in VERIFY_RESULTS:
        sys.exit(f"--result {text!r}: write AC-<n>=pass:<evidence>, AC-<n>=fail:<what failed> or AC-<n>=manual")
    status, evidence = m.group(2).lower(), (m.group(3) or "").strip()
    if status != "manual" and not evidence:
        sys.exit(f"--result {text!r}: a pass or a fail needs its evidence after the colon (a command and its output, "
                 "a screenshot, what was observed)")
    return m.group(1), {"status": status, "evidence": evidence}


def cmd_verify(args) -> None:
    """Record that someone who did not write the code checked each acceptance criterion."""
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    authors = _split_targets(args.author)
    for r in state["reviews"]:
        authors += [a for a in r.get("author", []) if a not in authors]
    if not authors:
        sys.exit("--author is required: name every model that wrote the change, as agent/model")
    norm = lambda t: " ".join(t.lower().split())  # noqa: E731
    if norm(args.verifier) in {norm(a) for a in authors}:
        sys.exit(f"the verifier ({args.verifier}) wrote the change: a verifier must not be an author. "
                 "Run one through the `reviewers` role")
    rev = revision(project)
    _require_revision(args.revision, rev, project, "verification")
    results = dict(_parse_result(r) for r in args.result or [])
    criteria = state.get("criteria") or {}
    missing = [k for k in criteria if k not in results]
    if missing:
        sys.exit(f"the verification leaves out {', '.join(missing)}: give a result for every acceptance criterion "
                 "(AC-<n>=manual for one only a person can check)")
    wrong = [k for k, kind in criteria.items() if kind == "manual" and results[k]["status"] == "pass"]
    if wrong:
        sys.exit(f"{', '.join(wrong)} have a manual check: record them as manual and list them for the person")
    entry = {"revision": rev["id"], "head": rev["head"], "verifier": args.verifier, "authors": authors,
             "results": results, "for": args.revision, "at": _now()}
    state.setdefault("verifications", []).append(entry)
    state["waiting"] = None
    _save(d, state)
    out = {"recorded": {k: v["status"] for k, v in results.items()}, "gate": gate(state, rev)}
    manual = [k for k, v in results.items() if v["status"] == "manual"]
    if manual:
        out["for_the_person"] = manual
    _out(out)


def cmd_cycle(args) -> None:
    d = _loop_dir(_project(args))
    state = _load(d)
    n = len(state["cycles"]) + 1
    state["cycles"].append({"n": n, "note": args.note, "at": _now()})
    state["waiting"] = None
    _save(d, state)
    out = {"cycle": n, "max_cycles": state["max_cycles"]}
    if n > state["max_cycles"]:
        out["warning"] = (f"this is cycle {n} of a budget of {state['max_cycles']}: stop and tell the user "
                          "what is done and what is left before going on")
    _out(out)


def cmd_review(args) -> None:
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    reviewers = _split_targets(args.reviewers)
    authors = _split_targets(args.author)
    if args.verdict != "blocked":
        if not reviewers or not authors:
            sys.exit("--author and --reviewers are required: name each as agent/model "
                     "(the author is the model that wrote the change)")
        author_families = {model_family(a) for a in authors}
        # An unknown family never counts as another family: it may be the author's own.
        if all(model_family(r) in author_families | {"unknown"} for r in reviewers):
            sys.exit(f"no reviewer from another model family than the author ({', '.join(sorted(author_families))}): "
                     "this review does not count. Run one through the `reviewers` role, or record "
                     "--verdict blocked and say so")
    rev = revision(project)
    _require_revision(args.revision, rev, project, "review")
    entry = {"revision": rev["id"], "head": rev["head"], "verdict": args.verdict,
             "author": authors, "reviewers": reviewers, "note": args.note, "for": args.revision, "at": _now()}
    state["reviews"].append(entry)
    state["waiting"] = None
    _save(d, state)
    _out({"recorded": entry, "gate": gate(state, rev)})


def cmd_check(args) -> None:
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    if args.run == (args.result is not None):
        sys.exit("use exactly one of --run (run the check now) or --result pass|fail --evidence <where it ran>")
    command = state.get("check_command")
    if not command:
        sys.exit(f"this loop has no check (started with --no-check). If the project now has one, record it "
                 f"with `{SCRIPT} set-check \"<command>\" --reason \"<why>\"` first")
    if args.command and not _same_command(args.command, command):
        # A passing subset (one test file, one package) never stands in for the whole check.
        sys.exit(f"--command must be the loop's check, `{command}`: another command does not count. If the "
                 f"user changed the project's check, record that first with `{SCRIPT} set-check \"<command>\" "
                 "--reason \"<the user's words>\"`")
    rev = revision(project)
    if not args.run:
        _require_revision(args.revision, rev, project, "check")
    n = len(state["checks"]) + 1
    entry = {"n": n, "revision": rev["id"], "head": rev["head"], "command": command, "at": _now()}
    if args.run:
        try:
            p = subprocess.run(command, shell=True, cwd=str(project), capture_output=True,
                               timeout=args.timeout)
            code = p.returncode
            output = (p.stdout + b"\n" + p.stderr).decode("utf-8", "replace")
        except subprocess.TimeoutExpired as e:
            code = None
            output = ((e.stdout or b"") + b"\n" + (e.stderr or b"")).decode("utf-8", "replace")
            output += f"\n[timed out after {args.timeout}s]"
        tail = output[-LOG_TAIL:]
        (d / "checks").mkdir(exist_ok=True)
        (d / "checks" / f"{n}.log").write_text(tail, encoding="utf-8")
        after = revision(project)
        entry.update({"source": "run", "exit_code": code, "passed": code == 0})
        if after["id"] != rev["id"]:
            # The check itself changed files (a formatter, a generated file): the pass is for
            # the code before, which is no longer the code now.
            entry["changed_files"] = True
    else:
        if not args.evidence:
            sys.exit("--evidence is required with --result: say where the check ran (a CI run URL, a log path)")
        entry.update({"source": "reported", "evidence": args.evidence, "for": args.revision, "exit_code": None,
                      "passed": args.result == "pass"})
        tail = None
    state["checks"].append(entry)
    state["waiting"] = None
    _save(d, state)
    out = {"recorded": entry, "gate": gate(state, revision(project))}
    if tail is not None and not entry["passed"]:
        out["output_tail"] = tail[-1500:]
    if entry.get("changed_files"):
        out["warning"] = "the check changed files; run it again so it passes on the code as it is now"
    _out(out)
    if not entry["passed"]:
        sys.exit(1)


def cmd_set_check(args) -> None:
    """Change the loop's check, as a recorded step. Earlier runs of the old check stop counting."""
    d = _loop_dir(_project(args))
    state = _load(d)
    if not args.command.strip() or not (args.reason or "").strip():
        sys.exit("name the new check and why it changed: set-check \"<command>\" --reason \"<the user's words>\"")
    change = {"from": state.get("check_command") or f"none: {state.get('no_check')}", "to": args.command,
              "reason": args.reason, "at": _now()}
    state.setdefault("check_changes", []).append(change)
    state["check_command"] = args.command
    state["no_check"] = None
    _save(d, state)
    _out({"check_changed": change, "note": "runs of the old check no longer count; run the new one"})


def cmd_wait(args) -> None:
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    rev = revision(project)
    state["waiting"] = {"revision": rev["id"], "question": args.question, "at": _now()}
    _save(d, state)
    _out({"waiting": state["waiting"],
          "note": "the Stop hook stays quiet while the code is unchanged; ask the user now and end the turn"})


def cmd_lesson(args) -> None:
    d = _loop_dir(_project(args))
    state = _load(d)
    if args.pending:
        lesson = {"status": "pending", "what": args.pending}
    elif args.captured:
        if args.form == "note":
            sys.exit("lesson notes in docs/learnings/ were replaced by Engram: save the lesson with mem_save "
                     "and record it with --captured engram:<id> --form memory")
        lesson = {"status": "captured", "where": args.captured, "form": args.form}
    else:
        lesson = {"status": "none", "why": args.none}
    lesson["at"] = _now()
    state["lesson"] = lesson
    _save(d, state)
    _out({"lesson": lesson, "note": "a lesson never holds back delivery"})


def _report(state: dict, rev: dict) -> dict:
    # The same entries the gate judged: the latest review and the latest check on this revision.
    g = gate(state, rev)
    review = latest_review(state, rev["id"])
    check = None if _no_check(state) else latest_check(state, rev["id"])
    if check:
        check = {k: check.get(k) for k in ("command", "source", "passed", "exit_code", "evidence", "head") if k in check}
    elif _no_check(state):
        check = "none: " + state["no_check"]
    return {
        "goal": state["goal"],
        "mode": state["mode"],
        "status": state["status"],
        "revision": rev["head"],
        "revision_id": rev["id"],
        "cycles": len(state["cycles"]),
        "review": review and {k: review.get(k) for k in ("verdict", "author", "reviewers", "note", "head")},
        "check": check,
        "verified": g["verified"],
        "missing": g["missing"],
        "lesson": _lesson_summary(state),
        "verification": _verification_summary(state, rev),
        "pr": state.get("pr"),
        "hook_blocks": state.get("hook_blocks", 0),
    }


def _verification_summary(state: dict, rev: dict):
    if not state.get("criteria"):
        return None
    v = _last(state.get("verifications", []), rev["id"])
    if v is None:
        return "missing"
    return {"verifier": v["verifier"], "results": {k: r["status"] for k, r in v["results"].items()},
            "manual_for_the_person": [k for k, r in v["results"].items() if r["status"] == "manual"]}


def _final_status(g: dict) -> str:
    if g["verified"]:
        return "complete"
    return "unverified" if g["pass"] else "incomplete"


def cmd_status(args) -> None:
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    rev = revision(project)
    out = _report(state, rev)
    out["done"] = out["verified"]
    if not out["missing"] and not out["verified"]:
        out["note"] = "nothing is missing, but this loop has no check: it ends as unverified, not complete"
    _out(out)


def cmd_finish(args) -> None:
    project = _project(args)
    d = _loop_dir(project)
    state = _load(d)
    rev = revision(project)
    g = gate(state, rev)
    if args.pr:
        state["pr"] = args.pr
    if not g["pass"] and not args.incomplete:
        _save(d, state)
        _out({"status": "not done", "missing": g["missing"],
              "next": "close each gap, or run `finish --incomplete` and tell the user what is missing"})
        sys.exit(1)
    state["status"] = _final_status(g)
    state["finished_at"] = _now()
    state["missing_at_finish"] = g["missing"]
    _save(d, state)
    _clear_active(d, state)
    out = _report(state, rev)
    if state["status"] == "unverified":
        out["unverified"] = g["unverified"]
    if (state.get("lesson") or {}).get("status") == "pending":
        out["lesson_note"] = "the lesson is still pending: say so in the reply; it does not hold back delivery"
    _out(out)


# ---------------------------------------------------------------- Stop hook

def _stale(state: dict) -> bool:
    try:
        last = _dt.datetime.fromisoformat(state.get("updated_at") or state["started_at"])
    except (KeyError, ValueError):
        return False
    return _dt.datetime.now(_dt.timezone.utc) - last > _dt.timedelta(hours=STALE_HOURS)


def hook_decision(payload: dict, agy: bool):
    """Stop-hook decision for the loop; same contract as research's `_hook_decision`.

    Returns None to stay silent (let the agent stop), {"decision": "block"|"continue",
    "reason"} to keep it going, or {"systemMessage"} (Claude Code, Codex) to let it stop
    with a note. Silent when no loop is active in the payload's project, and for Stop events
    from a session other than the one that started the loop.

    It holds the agent back at most MAX_HOOK_BLOCKS times. The last hold says to declare the
    work incomplete if it cannot be closed; the next stop closes the loop as incomplete.
    In Antigravity that is at most MAX_HOOK_BLOCKS continuations, never more.
    """
    if agy and (payload.get("terminationReason") == "USER_CANCELED" or payload.get("fullyIdle") is False):
        return None  # the user stopped the agent, or its background work still runs: never continue
    cwd = payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    project = project_root(cwd)
    root = loops_root(project)
    active = root / ".active"
    if not active.exists():
        return None
    d = root / active.read_text(encoding="utf-8").strip()
    if not (d / "loop.json").exists():
        return None
    state = _load(d)
    if _stale(state):
        return None  # abandoned long ago: never trap a later, unrelated session
    session = _payload_session(payload)
    if session and state.get("session") and session != state["session"]:
        return None  # another conversation in the same folder: not this loop's owner
    rev = revision(project)
    if rev["id"] == state["start_revision"]["id"] and not state["reviews"] and not state["checks"]:
        return None  # nothing built yet: nothing to hold back (asking questions, planning)
    if session and not state.get("session"):
        # `start` found no session id: the first Stop after the code changed claims the loop.
        state["session"] = session
        state["session_from"] = "first stop hook"
        _save(d, state)
    waiting = state.get("waiting")
    if waiting and waiting.get("revision") == rev["id"]:
        return None  # the agent asked the user something and the code has not changed since
    g = gate(state, rev)
    if g["pass"]:
        if state["mode"] == "pr":
            # One pass, passed: close it so it cannot hold back a later session.
            # A cycle loop stays open between cycles; `finish` closes it.
            state["status"] = _final_status(g)
            state["finished_at"] = _now()
            state["closed_by"] = "stop hook"
            _save(d, state)
            _clear_active(d, state)
        return None
    missing = "; ".join(g["missing"])
    if state.get("hook_blocks", 0) >= MAX_HOOK_BLOCKS:
        # Let the agent stop, but make the gap visible instead of looping forever.
        state["status"] = "incomplete"
        state["finished_at"] = _now()
        state["missing_at_finish"] = g["missing"]
        state["closed_by"] = "stop hook"
        _save(d, state)
        _clear_active(d, state)
        if agy:
            return None  # the last continuation already told the agent to declare it incomplete
        return {"systemMessage": f"loop '{state['goal']}' is still not verified after {MAX_HOOK_BLOCKS} attempts. "
                                 f"Tell the user the work is INCOMPLETE and list what is missing: {missing}"}
    state["hook_blocks"] = state.get("hook_blocks", 0) + 1
    _save(d, state)
    reason = (f"loop '{state['goal']}' is not done (attempt {state['hook_blocks']}/{MAX_HOOK_BLOCKS}): "
              f"done needs a review and a passing check on the same revision ({rev['head']}). Missing: {missing}. "
              f"Close these, then run `{SCRIPT} finish`. If you are stopping to ask the user something, "
              f"run `{SCRIPT} wait \"<question>\"` first.")
    if state["hook_blocks"] >= MAX_HOOK_BLOCKS:
        reason += (f" This is the last attempt: if you cannot close these now, run `{SCRIPT} finish --incomplete`, "
                   "tell the user the work is INCOMPLETE with what is missing, and stop.")
    return {"decision": "continue" if agy else "block", "reason": reason}


def cmd_hook(args) -> None:
    """Stop hook entry point for the loop alone (the plugin's single hook calls hook_decision)."""
    try:
        # UTF-8 whatever the console code page is: Windows reads pipes as cp1252 by default.
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, UnicodeDecodeError, AttributeError):
        payload = {}
    if not isinstance(payload, dict):
        payload = {}
    agy = "conversationId" in payload or "continuationActive" in payload
    try:
        out = hook_decision(payload, agy)
    except Exception as e:  # a broken hook must never trap the agent
        out = {"systemMessage": f"loop hook error: {e}"} if not agy else None
    if out is None:
        out = {} if agy else None
    if out is not None:
        sys.stdout.write(json.dumps(out))


# ---------------------------------------------------------------- cli

def main(argv=None) -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog=SCRIPT, description=__doc__.split("\n")[0])
    p.add_argument("--project", help="project directory (default: the current directory)")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("start", help="start a loop in this project and mark it active")
    s.add_argument("goal", help="the request, in a few words")
    s.add_argument("--mode", choices=("cycle", "pr"), default="cycle",
                   help="cycle: plan, work, review, lesson, repeat; pr: one pass ending in a pull request")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--check", help="the project's check: the command that runs its tests or build")
    g.add_argument("--no-check", metavar="REASON", help="the project has no tests or build; say why")
    s.add_argument("--max-cycles", type=int, default=DEFAULT_MAX_CYCLES)
    s.add_argument("--force", action="store_true", help="replace the active loop")
    s.add_argument("--session", help="the id of the session that owns the loop (default: found in "
                   + ", ".join(SESSION_ENV) + "); the Stop hook ignores other sessions")
    s.add_argument("--plan", help="the approved plan file: its acceptance criteria must then be verified")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("set-plan", help="attach the approved plan once `plan` approved it")
    s.add_argument("file", help="the plan file; plan.py check must print status ok and plan_status approved")
    s.set_defaults(fn=cmd_set_plan)

    s = sub.add_parser("verify", help="record that a verifier who did not write the code checked each criterion")
    s.add_argument("--verifier", required=True, help="agent/model of the verifier (from the `reviewers` role)")
    s.add_argument("--author", help="the model(s) that wrote the change, as agent/model, comma-separated")
    s.add_argument("--result", action="append", help="AC-<n>=pass:<evidence>, AC-<n>=fail:<what failed> "
                   "or AC-<n>=manual; one per criterion")
    s.add_argument("--revision", help="the revision the verifier checked (from `status`)")
    s.set_defaults(fn=cmd_verify)

    s = sub.add_parser("cycle", help="start the next cycle")
    s.add_argument("note", help="what this cycle sets out to do")
    s.set_defaults(fn=cmd_cycle)

    s = sub.add_parser("review", help="record that the review piece ran on the current revision")
    s.add_argument("--verdict", choices=REVIEW_VERDICTS, required=True, type=_verdict,
                   help="the review piece's verdict: Ready, Ready with fixes (findings left for the user, "
                        "recorded), Not ready or BLOCKED; only the first two count")
    s.add_argument("--author", help="the model(s) that wrote the change, as agent/model, comma-separated")
    s.add_argument("--reviewers", help="who reviewed, as agent/model, comma-separated")
    s.add_argument("--note", help="one line: findings applied, residuals, why blocked")
    s.add_argument("--revision", help="the revision the review read (from `status`), or its commit; "
                   "refused when the code changed since")
    s.set_defaults(fn=cmd_review)

    s = sub.add_parser("check", help="run the project's check now (--run) or record one run elsewhere")
    s.add_argument("--run", action="store_true")
    s.add_argument("--command", help="must be the loop's check; change the check with `set-check`")
    s.add_argument("--timeout", type=int, default=CHECK_TIMEOUT)
    s.add_argument("--result", choices=("pass", "fail"), help="a check that ran elsewhere (CI)")
    s.add_argument("--evidence", help="with --result: where it ran (CI run URL, log path)")
    s.add_argument("--revision", help="with --result: the revision or commit it ran on; refused when "
                   "the code changed since")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("set-check", help="change the loop's check, as a recorded step (the user changed it)")
    s.add_argument("command", help="the new check command")
    s.add_argument("--reason", required=True, help="why it changed, in the user's words")
    s.set_defaults(fn=cmd_set_check)

    s = sub.add_parser("wait", help="before ending a turn to ask the user something")
    s.add_argument("question")
    s.set_defaults(fn=cmd_wait)

    s = sub.add_parser("lesson", help="record the lesson's state; it never holds back delivery")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--pending", metavar="WHAT", help="a lesson worth keeping, not written yet")
    g.add_argument("--captured", metavar="WHERE", help="the file that now holds it")
    g.add_argument("--none", metavar="WHY", help="nothing qualified as a lesson")
    s.add_argument("--form", choices=("check", "standard", "memory", "report", "note"),
                   help="with --captured; `memory` is a lesson saved in Engram (engram:<id>)")
    s.set_defaults(fn=cmd_lesson)

    s = sub.add_parser("status", help="what done still lacks on the current revision")
    s.set_defaults(fn=cmd_status)

    s = sub.add_parser("finish", help="close the loop when review and check passed on the same revision")
    s.add_argument("--incomplete", action="store_true", help="close it anyway, as incomplete, listing what is missing")
    s.add_argument("--pr", help="the pull request URL, when one was opened")
    s.set_defaults(fn=cmd_finish)

    s = sub.add_parser("hook", help="Stop hook entry point for the loop alone (reads hook JSON on stdin)")
    s.set_defaults(fn=cmd_hook)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    main()
