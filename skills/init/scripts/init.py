#!/usr/bin/env python3
"""init (State of the Art): is this repository ready for AI agents, and are its instruction files lean?

    init.py check [--run]      readiness checks, each pass or fail
    init.py lint [paths ...]   line budget and cited paths and commands of instruction files
    init.py hook               Stop hook: lint the instruction files changed in the working tree
    init.py register           record the project for T3's after-merge workflow

Readiness follows Factory's and MinimumCD's idea of binary checks: one agent file with a
build and a test command, tool files that point to it, a roadmap, and instruction files that
pass the lint. The lint follows vLLM's budget (split or prune, never compress) and AGENTS.md
Doctor's truth checks (cited paths and commands exist). Stdlib only, Python 3.9+.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AGENT_FILE = "AGENTS.md"
TOOL_FILES = ("CLAUDE.md", "GEMINI.md")
MAX_LINES = 200          # agent files, SKILL.md, rules
MAX_LINES_REFERENCE = 300  # files under a references/ folder
MAX_HOOK_BLOCKS = 3
RUN_TIMEOUT = 900  # seconds for a build or test command in `check --run`
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build", ".next", "target"}
ROADMAP_STATUSES = ("A fazer", "Em obra", "Entregue")

BUILD_LINE = re.compile(r"^\s*(?:[-*+]\s+)?\**(build|compilar|construir)\**\s*:\**\s*(.+)$", re.IGNORECASE)
TEST_LINE = re.compile(r"^\s*(?:[-*+]\s+)?\**(tests?|testes?)\**\s*:\**\s*(.+)$", re.IGNORECASE)
NO_COMMAND = re.compile(r"^(none|nenhum|nenhuma|n/a)\b", re.IGNORECASE)
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
SPAN = re.compile(r"`([^`\n]+)`")
PATH = re.compile(r"^(?:\.{1,2}/)?[\w.-]+(?:/[\w.-]+)*/[\w.-]+\.[A-Za-z0-9]{1,6}$")
# Only in command position: at the start of the code, or after ; & | ( (so "echo pnpm is" is not one).
RUN_CMD = re.compile(r"(?:^|[;&|(])\s*(npm\s+run|pnpm(?:\s+run)?|yarn(?:\s+run)?)\s+([\w:.][\w:.-]*)")
# pnpm and yarn run a script without `run`, but these words are their own commands, not scripts.
PM_BUILTINS = {
    "add", "approve-builds", "audit", "autoclean", "bin", "c", "cache", "catalog", "check", "config",
    "constraints", "create",
    "dedupe", "deploy", "dlx", "doctor", "env", "exec", "explain", "fetch", "generate-lock-entry", "global",
    "help", "i", "import", "info", "init", "install", "licenses", "link", "list", "login", "logout", "ls",
    "node", "npm", "outdated", "owner", "pack", "patch", "patch-commit", "pkg", "plugin", "policies", "prune",
    "publish", "rb", "rebuild", "remove", "rm", "root", "run", "search", "self-update", "server", "set",
    "setup", "stage", "store", "tag", "team", "un", "uninstall", "unlink", "unplug", "up", "update",
    "upgrade", "version", "versions", "why", "workspace", "workspaces",
}
SHELL_FENCES = {"", "sh", "bash", "zsh", "shell", "console", "powershell", "ps1", "pwsh", "cmd", "bat"}
MAKE_CMD = re.compile(r"(?:^|[\s;&|(])make\s+([\w.][\w.-]*)")  # an option such as -C is not a target


def _state_home() -> Path:
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


# ---------------------------------------------------------------- lint

def is_instruction_file(rel: str) -> bool:
    parts = Path(rel).parts
    name = parts[-1] if parts else ""
    if name in (AGENT_FILE, *TOOL_FILES, "SKILL.md"):
        return True
    return name.endswith(".md") and any(p in ("rules", "references") for p in parts[:-1])


def budget(rel: str) -> int:
    return MAX_LINES_REFERENCE if "references" in Path(rel).parts[:-1] else MAX_LINES


def instruction_files(root: Path) -> list[str]:
    """Instruction files of the repository: in git, the tracked and unignored ones; else a walk."""
    try:
        ls = subprocess.run(["git", "-c", "core.quotepath=false", "ls-files", "-z", "--cached", "--others",
                             "--exclude-standard"], cwd=str(root), capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        ls = None
    if ls is not None and ls.returncode == 0:
        names = ls.stdout.decode("utf-8", "replace").split("\0")
        return sorted({n for n in names if n and is_instruction_file(n) and (root / n).is_file()
                       and not set(Path(n).parts[:-1]) & SKIP_DIRS})
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for f in filenames:
            rel = os.path.relpath(os.path.join(dirpath, f), root).replace(os.sep, "/")
            if is_instruction_file(rel):
                out.append(rel)
    return sorted(out)


def _scripts(root: Path) -> set | None:
    pkg = root / "package.json"
    if not pkg.is_file():
        return None
    try:
        return set((json.loads(pkg.read_text(encoding="utf-8")).get("scripts") or {}).keys())
    except (ValueError, OSError):
        return None


def _make_targets(root: Path) -> set | None:
    mk = root / "Makefile"
    if not mk.is_file():
        return None
    text = mk.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"^([\w.-]+)\s*:(?!=)", text, re.MULTILINE))


def lint_file(root: Path, rel: str) -> list[str]:
    path = root / rel
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as e:
        return [f"{rel}: cannot read ({e})"]
    problems = []
    cap = budget(rel)
    if len(lines) > cap:
        problems.append(f"{rel}: {len(lines)} lines, over the budget of {cap}; split or prune it, do not compress the prose")
    # A command is run where the file lives: its package.json or Makefile is the nearest one above it.
    folders = [path.parent, *[d for d in path.parent.parents if root in (d, *d.parents)]]
    scripts = next((s for s in (_scripts(d) for d in folders) if s is not None), None)
    targets = next((t for t in (_make_targets(d) for d in folders) if t is not None), None)
    # Links are claims anywhere. Paths in backticks are claims only in the repository's own agent
    # files: a skill's text names files of the projects it will work on, not of this one.
    own_file = Path(rel).name in (AGENT_FILE, *TOOL_FILES)
    bases = [path.parent, *[d for d in path.parents if (d / "SKILL.md").is_file()][:1], root]
    fence = None  # (marker character, length) of the open code fence
    shell = False
    for n, line in enumerate(lines, 1):
        stripped = line.strip()
        m = re.match(r"^(`{3,}|~{3,})(.*)$", stripped)
        if m and fence is None and not (m.group(1)[0] == "`" and "`" in m.group(2)):  # ```x``` is inline code
            fence = (m.group(1)[0], len(m.group(1)))
            shell = m.group(2).strip().lower() in SHELL_FENCES
            continue
        if m and fence and m.group(1)[0] == fence[0] and len(m.group(1)) >= fence[1] and not m.group(2).strip():
            fence = None
            continue
        # Commands are claims only as code (a shell fence or a backtick span) in the repository's own
        # agent files: "make sure" in prose, a markdown or mermaid example, a shell comment and a
        # skill's example for other projects are not.
        if not own_file:
            snippets = []
        elif fence:
            snippets = [line] if shell and not stripped.startswith("#") else []
        else:
            snippets = SPAN.findall(line)
        for code in snippets:
            for found in RUN_CMD.finditer(code):
                tool, name = " ".join(found.group(1).split()), found.group(2)
                rest = code[found.end():].lstrip()
                # Without `run`, a script ends the command or takes options: "pnpm or yarn" is prose.
                if tool in ("pnpm", "yarn") and (name in PM_BUILTINS or rest[:1] not in ("", "-", ";", "&", "|", ")")):
                    continue
                if scripts is None:
                    problems.append(f"{rel}:{n}: `{tool} {name}` needs a package.json with that script, and there is none")
                elif name not in scripts:
                    problems.append(f"{rel}:{n}: `{tool} {name}` is not a script in package.json")
            for name in MAKE_CMD.findall(code):
                if targets is None:
                    problems.append(f"{rel}:{n}: `make {name}` needs a Makefile, and there is none")
                elif name not in targets:
                    problems.append(f"{rel}:{n}: `make {name}` is not a target in the Makefile")
        if fence:
            continue  # paths in examples are not claims about this repository
        cited = [m.group(1).split("#")[0] for m in LINK.finditer(SPAN.sub("", line))]
        cited = [c for c in cited if c and not re.match(r"^[a-z][a-z0-9+.-]*:", c, re.IGNORECASE)]
        if own_file:
            cited += [s for s in SPAN.findall(line) if PATH.match(s)]
        for c in cited:
            target = c.rstrip("/")
            if not any((b / target).exists() for b in bases):
                problems.append(f"{rel}:{n}: `{c}` does not exist")
    return problems


def lint(root: Path, paths: list[str] | None = None) -> list[str]:
    files = paths if paths else instruction_files(root)
    out: list[str] = []
    for rel in files:
        out += lint_file(root, rel)
    return out


# ---------------------------------------------------------------- readiness

def _command(text: str, pattern: re.Pattern) -> str | None:
    for line in text.splitlines():
        m = pattern.match(line)
        if not m:
            continue
        value = m.group(2).strip()
        if NO_COMMAND.match(value):
            return ""  # stated: this project has none, whatever the reason quotes
        span = SPAN.search(value)
        if span:
            return span.group(1).strip()
    return None


def _roadmap(root: Path) -> tuple[bool, str]:
    cfg = root / "backlog" / "config.yml"
    if not cfg.is_file():
        return False, "no roadmap: create it with the init skill (Backlog.md)"
    text = cfg.read_text(encoding="utf-8", errors="replace")
    missing = [s for s in ROADMAP_STATUSES if s not in text]
    if missing:
        return False, "roadmap columns missing: " + ", ".join(missing)
    if not re.search(r"^\s*check_?active_?branches\s*:\s*true\b", text, re.IGNORECASE | re.MULTILINE):
        return False, "the roadmap does not read other branches (set check_active_branches: true)"
    return True, "backlog/config.yml"


def readiness(root: Path, run: bool = False) -> dict:
    checks = []

    def add(cid: str, ok: bool, detail: str) -> None:
        checks.append({"id": cid, "pass": ok, "detail": detail})

    agents = root / AGENT_FILE
    text = agents.read_text(encoding="utf-8", errors="replace") if agents.is_file() else ""
    add("agent-file", agents.is_file(), AGENT_FILE if agents.is_file() else f"no {AGENT_FILE} at the repository root")
    build, test = _command(text, BUILD_LINE), _command(text, TEST_LINE)
    add("build-command", build is not None,
        f"`{build}`" if build else ("stated: none" if build == "" else f"no `Build:` line in {AGENT_FILE}"))
    add("test-command", bool(test), f"`{test}`" if test else f"no `Test:` line with a command in {AGENT_FILE}")
    claude = root / "CLAUDE.md"
    present = [f for f in TOOL_FILES if (root / f).is_file()]
    astray = [f for f in present if AGENT_FILE not in (root / f).read_text(encoding="utf-8", errors="replace")]
    if "CLAUDE.md" not in present:
        astray.insert(0, "CLAUDE.md (missing)")
    add("tool-files-point-to-agent-file", not astray,
        f"{' and '.join(present)} point to {AGENT_FILE}" if not astray else f"not pointing to {AGENT_FILE}: {', '.join(astray)}")
    ok, detail = _roadmap(root)
    add("roadmap", ok, detail)
    problems = lint(root)
    add("lint", not problems, "instruction files are lean and their paths and commands exist" if not problems
        else f"{len(problems)} problem(s): " + "; ".join(problems[:5]))
    if run:
        for cid, cmd in (("build-runs", build), ("tests-run", test)):
            if not cmd:
                continue
            try:
                p = subprocess.run(cmd, shell=True, cwd=str(root), capture_output=True, stdin=subprocess.DEVNULL,
                                   timeout=RUN_TIMEOUT)
            except subprocess.TimeoutExpired:
                add(cid, False, f"`{cmd}` did not finish in {RUN_TIMEOUT}s (a watch mode, or waiting for input?)")
                continue
            add(cid, p.returncode == 0, f"`{cmd}` exited {p.returncode}")
    failing = [c["id"] for c in checks if not c["pass"]]
    return {"status": "ready" if not failing else "not-ready", "failing": failing, "checks": checks,
            "lint_problems": problems}


# ---------------------------------------------------------------- hook

def _git(root: Path, *args: str):
    return subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=60)


def changed_instruction_files(cwd: Path) -> tuple[Path, list[str]] | None:
    """The repository's root and its instruction files changed in the working tree or the index;
    None outside git. Git prints paths from the root, whatever folder the agent stopped in."""
    try:
        top = _git(cwd, "rev-parse", "--show-toplevel")
    except (OSError, subprocess.SubprocessError):
        return None
    if top.returncode != 0:
        return None
    root = Path(top.stdout.strip())
    # quotepath off: a name with accents comes back as written, not as octal escapes.
    st = _git(root, "-c", "core.quotepath=false", "status", "--porcelain", "--untracked-files=all")
    out = []
    for line in st.stdout.splitlines():
        rel = line[3:].split(" -> ")[-1].strip().strip('"')
        if line[:2].strip() != "D" and is_instruction_file(rel) and (root / rel).is_file():
            out.append(rel)
    return root, out


def hook_decision(payload: dict, agy: bool):
    """Hold the agent back while instruction files it changed fail the lint, at most 3 times."""
    cwd = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    found = changed_instruction_files(cwd)
    if not found:
        return None
    root, changed = found
    problems = lint(root, changed) if changed else []
    session = str(payload.get("session_id") or payload.get("conversationId") or "no-session")
    key = "-".join(hashlib.sha1(x.encode("utf-8")).hexdigest()[:10]
                   for x in (os.path.normcase(str(root.resolve())), session))
    state_file = _state_home() / "lint" / f"{key}.json"
    if not problems:
        state_file.unlink(missing_ok=True)  # passing resets the count
        return None
    state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.is_file() else {"blocks": 0}
    listing = "; ".join(problems[:10])
    if state["blocks"] >= MAX_HOOK_BLOCKS:
        return None if agy else {"systemMessage": f"instruction files still fail the lint: {listing}"}
    state["blocks"] += 1
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps(state), encoding="utf-8")
    reason = (f"instruction files you changed fail the lint (attempt {state['blocks']}/{MAX_HOOK_BLOCKS}). "
              f"Split or prune them, and fix cited paths and commands: {listing}")
    if agy and state["blocks"] == MAX_HOOK_BLOCKS:
        # Antigravity drops notes; the last hold carries the warning, and the next stop goes through.
        reason += ". This is the last attempt: if you cannot fix them, tell the user they still fail the lint."
    return {"decision": "continue" if agy else "block", "reason": reason}


# ---------------------------------------------------------------- T3

STORE_PREFIX = "sota/projects/"  # read by workflows/sota-after-merge.ts


def t3_cli() -> str | None:
    found = shutil.which("t3")
    if found:
        return found
    for name in ("t3.cmd", "t3"):
        exe = Path.home() / ".t3" / "bin" / name
        if exe.is_file():
            return str(exe)
    return None


def register(root: Path) -> dict:
    """Record the repository's main folder in T3's workflow store, under the same key plans
    use, so the after-merge workflow watches its pull requests. Running it again changes nothing."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "plan" / "scripts"))
    try:
        import plan  # noqa: E402
    finally:
        sys.path.pop(0)
    key = STORE_PREFIX + plan.project_key(root)
    value = json.dumps({"path": plan._main_checkout(root).resolve().as_posix()})
    cli = t3_cli()
    if not cli:
        return {"status": "skipped", "reason": "T3 Code's command line (t3) was not found", "key": key}
    p = subprocess.run([cli, "workflow", "store", "set", key, value], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60)
    if p.returncode != 0:
        return {"status": "failed", "key": key, "error": (p.stderr or p.stdout).strip()[-400:],
                "hint": "workflows may be off: Settings > Labs > Workflows in T3 Code"}
    return {"status": "registered", "key": key, "value": json.loads(value)}


# ---------------------------------------------------------------- cli

def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(prog="init.py", description=__doc__.splitlines()[0])
    ap.add_argument("--project", default=".", help="repository folder (default: here)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("check", help="readiness checks, each pass or fail")
    s.add_argument("--run", action="store_true", help="also run the build and test commands")
    s = sub.add_parser("lint", help="lint instruction files (default: all of them)")
    s.add_argument("paths", nargs="*")
    sub.add_parser("hook", help="Stop hook entry point (reads hook JSON on stdin)")
    sub.add_parser("register", help="record the project for T3's after-merge workflow")
    args = ap.parse_args(argv)
    root = Path(args.project).resolve()
    if args.cmd == "check":
        res = readiness(root, args.run)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["status"] == "ready" else 1
    if args.cmd == "register":
        res = register(root)
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["status"] == "registered" else 1
    if args.cmd == "lint":
        problems = lint(root, [p.replace(os.sep, "/") for p in args.paths] or None)
        print(json.dumps({"status": "ok" if not problems else "problems", "problems": problems},
                         ensure_ascii=False, indent=2))
        return 0 if not problems else 1
    raw = sys.stdin.read()
    payload = json.loads(raw) if raw.strip() else {}
    agy = "conversationId" in payload or "continuationActive" in payload
    out = hook_decision(payload, agy)
    if out:
        print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
