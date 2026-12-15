#!/usr/bin/env python3
"""Install State of the Art into Claude Code, Codex and Antigravity.

    python install.py            install, or update after a `git pull`
    python install.py --dry-run  show what it would do and change nothing
    python install.py --undo     remove everything this installer added

What it does in each agent that is installed on this computer:

- The plugin, from this folder, through the agent's own command line. An agent whose
  command is not on the PATH is skipped. T3 runs Antigravity with its own settings folder,
  which does not share plugins, so the plugin is also copied into that folder.
- The always-on rules in rules/. Antigravity loads them from the plugin itself. Claude Code
  gets copies in ~/.claude/rules/state-of-the-art/. Codex gets one marked block in
  ~/.codex/AGENTS.md.
- The T3 setup: the sample roles.md (which model does which job) in
  ~/.config/state-of-the-art/, only when there is none yet. Yours is never overwritten. When
  T3 Code is installed, each role points at your own T3 instance ids (for example
  claudeAgent_2 when the first Claude instance is off).
- The skills the learn piece has learned, copied again into each agent's skills folder.
- Two tools, when missing: Backlog.md (the roadmap, through npm) and Engram (the memory, through
  Go), then Engram's own setup for each agent that is installed. Memory stays on this computer:
  no Engram cloud command runs.
- The T3 workflow that runs after a merge (workflows/), copied into ~/.t3/workflows/ (or
  T3CODE_WORKFLOWS) when T3 Code is installed. T3 runs it only with Labs > Workflows on.

It changes nothing outside its own folder and its own marked block, so it keeps no backup:
--undo removes exactly those, uninstalls the plugin, removes roles.md only if you never
edited it, removes the learned-skill copies (what learn keeps stays) and the workflow copy.
It leaves Backlog.md and Engram installed: remove them with `npm rm -g backlog.md`, then Engram's
entries in each agent (Claude: `claude mcp remove engram --scope user`; Codex: the
[mcp_servers.engram] block in config.toml; Antigravity: `engram` in ~/.gemini/config/mcp_config.json
and Engram's block in ~/.gemini/GEMINI.md), and last the engram binary in Go's bin folder.

Stdlib only. Run with any Python 3.9+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "state-of-the-art"
PLUGIN = f"{NAME}@{NAME}"
BEGIN, END = f"<!-- {NAME} -->", f"<!-- /{NAME} -->"
BLOCK = re.compile(r"\n?" + re.escape(BEGIN) + r".*?" + re.escape(END) + r"\n?", re.S)
FRONTMATTER = re.compile(r"\A---\n.*?\n---\n+", re.S)


# ---------------------------------------------------------------- rules

def codex_block(rule_files: list[Path]) -> str:
    body = "\n\n".join(FRONTMATTER.sub("", p.read_text(encoding="utf-8")).strip() for p in rule_files)
    return f"{BEGIN}\n{body}\n{END}\n"


def with_block(text: str, block: str | None) -> str:
    """`text` with our block put in place, appended at the end, or removed (block=None)."""
    if BLOCK.search(text):
        # Keep the blank line before the block when replacing it; drop it when removing it.
        def swap(m):
            if block is None:
                return "\n" if m.group(0).startswith("\n") and m.end() < len(text) else ""
            return ("\n" if m.group(0).startswith("\n") else "") + block
        return BLOCK.sub(swap, text, count=1)
    if block is None:
        return text
    if not text.strip():
        return block
    return text + ("" if text.endswith("\n") else "\n") + "\n" + block


def _write(path: Path, text: str, dry: bool, log: list[str]) -> None:
    old = path.read_text(encoding="utf-8") if path.exists() else None
    if old == text:
        return
    log.append(f"{'create' if old is None else 'update'} {path}")
    if not dry:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")


def _delete(path: Path, dry: bool, log: list[str]) -> None:
    if not path.exists():
        return
    log.append(f"delete {path}")
    if dry:
        return
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def apply_rules(home: Path, rule_files: list[Path], undo: bool = False, dry: bool = False) -> list[str]:
    """Write (or remove) the rules for Claude Code and Codex. Returns what changed."""
    log: list[str] = []

    if (home / ".claude").is_dir():
        dest = home / ".claude" / "rules" / NAME
        if undo:
            _delete(dest, dry, log)
        else:
            for p in rule_files:
                _write(dest / p.name, p.read_text(encoding="utf-8"), dry, log)
            wanted = {p.name for p in rule_files}
            for stale in sorted(dest.glob("*.md")) if dest.is_dir() else []:
                if stale.name not in wanted:
                    _delete(stale, dry, log)

    if (home / ".codex").is_dir():
        agents = home / ".codex" / "AGENTS.md"
        old = agents.read_text(encoding="utf-8") if agents.exists() else ""
        new = with_block(old, None if undo else codex_block(rule_files))
        if undo and agents.exists() and not new.strip():
            _delete(agents, dry, log)
        elif new != old:
            _write(agents, new, dry, log)

    return log


# ---------------------------------------------------------------- roles

def roles_path(home: Path) -> Path:
    base = os.environ.get("XDG_CONFIG_HOME")
    return (Path(base) if base else home / ".config") / NAME / "roles.md"


def t3_instances(home: Path) -> dict[str, list[str]]:
    """The T3 provider instances that are on, grouped by agent (T3's `driver`). Empty without T3."""
    try:
        data = json.loads((home / ".t3" / "userdata" / "settings.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    found: dict[str, list[str]] = {}
    for iid, inst in (data.get("providerInstances") or {}).items():
        if isinstance(inst, dict) and inst.get("enabled", True):
            found.setdefault(str(inst.get("driver") or iid), []).append(iid)
    return found


TARGET_START = re.compile(r"(?<=: |, )([A-Za-z0-9_-]+)/")


def fit_roles(text: str, instances: dict[str, list[str]]) -> str:
    """Point the sample at the user's own T3 instance ids. The sample uses T3's usual ids
    (claudeAgent, codex, antigravity). When one of them is off or missing but another instance
    of the same agent is on, that one is used. Models and options stay as written; orchestrate
    stops if one of them cannot run."""
    on = {iid for ids in instances.values() for iid in ids}

    def swap(m: re.Match) -> str:
        iid = m.group(1)
        if iid in on or not instances.get(iid):
            return m.group(0)
        return instances[iid][0] + "/"

    return "\n".join(line if line.lstrip().startswith("#") else TARGET_START.sub(swap, line)
                     for line in text.split("\n"))


def apply_roles(dest: Path, sample: Path, undo: bool = False, dry: bool = False,
                instances: dict[str, list[str]] | None = None) -> list[str]:
    """Copy the sample roles.md, fitted to the user's T3 instances, when the user has none.
    Never overwrite theirs; undo removes it only while it is still the unedited copy."""
    log: list[str] = []
    if not sample.exists():
        return log
    raw = sample.read_text(encoding="utf-8")
    fitted = fit_roles(raw, instances or {})
    if undo:
        if dest.exists() and dest.read_text(encoding="utf-8") in (raw, fitted):
            _delete(dest, dry, log)
    elif not dest.exists():
        _write(dest, fitted, dry, log)
    return log


# ---------------------------------------------------------------- learned skills

def _learn():
    sys.path.insert(0, str(ROOT / "skills" / "learn" / "scripts"))
    import learn  # noqa: E402  (the learn piece's own script)
    return learn


def apply_learned(undo: bool = False, dry: bool = False, dests: list[Path] | None = None) -> list[str]:
    """Copy the skills learn has learned into each agent's skills folder again (an update of the
    plugin does not touch them), or on undo take back only the files learn copied, file by file:
    anything a person added or changed stays. What learn keeps in ~/.state-of-the-art/learned/
    is never removed."""
    learn = _learn()
    report = learn.unpublish(dests, dry_run=dry) if undo else learn.publish(dests, dry_run=dry)
    return ([f"copied {c}" for c in report.get("copied", [])]
            + [f"removed {r}" for r in report.get("removed", [])]
            + [f"kept {h} (changed by hand)" for h in report.get("changed_by_hand", [])])


# ---------------------------------------------------------------- plugin

def plugin_commands(undo: bool) -> list[list[str]]:
    """Each agent's own commands. Running the install ones again updates the plugin."""
    src = str(ROOT)
    cmds = []
    if shutil.which("claude"):
        cmds += ([["claude", "plugin", "uninstall", PLUGIN], ["claude", "plugin", "marketplace", "remove", NAME]]
                 if undo else
                 [["claude", "plugin", "marketplace", "add", src], ["claude", "plugin", "install", PLUGIN]])
    if shutil.which("codex"):
        cmds += ([["codex", "plugin", "remove", PLUGIN], ["codex", "plugin", "marketplace", "remove", NAME]]
                 if undo else
                 [["codex", "plugin", "marketplace", "add", src], ["codex", "plugin", "add", PLUGIN]])
    if shutil.which("agy"):
        cmds += [["agy", "plugin", "uninstall", NAME]] if undo else [["agy", "plugin", "install", src]]
    return cmds


SKIP = ("__pycache__", ".git")


def _files(d: Path) -> list[str]:
    return sorted(p.relative_to(d).as_posix() for p in d.rglob("*")
                  if p.is_file() and not set(p.relative_to(d).parts) & set(SKIP))


def t3_antigravity_folders(home: Path) -> list[Path]:
    """The folders T3 runs Antigravity with (`agy acp --gemini-dir <folder>`), one per T3 profile.
    T3 shares the skills folders and a few files from ~/.gemini with them, but not the plugins."""
    base = home / ".t3" / "userdata" / "providers" / "antigravity"
    return sorted(p for p in base.glob("*/config") if p.is_dir())


def apply_t3_antigravity(home: Path, undo: bool = False, dry: bool = False) -> list[str]:
    """Copy the plugin Antigravity installed (~/.gemini/config/plugins/state-of-the-art) into each
    folder T3 runs Antigravity with, so it loads there too; undo removes those copies."""
    import filecmp
    log: list[str] = []
    src = home / ".gemini" / "config" / "plugins" / NAME
    for cfg in t3_antigravity_folders(home):
        dest = cfg / "plugins" / NAME
        if undo:
            _delete(dest, dry, log)
            continue
        if not src.is_dir():
            continue
        names = _files(src)
        if dest.is_dir() and names == _files(dest) and all(
                filecmp.cmp(src / n, dest / n, shallow=False) for n in names):
            continue
        log.append(f"{'update' if dest.exists() else 'copy'} {dest}")
        if not dry:
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*SKIP))
    return log


# ---------------------------------------------------------------- tools

ENGRAM = "github.com/Gentleman-Programming/engram/v3/cmd/engram@latest"
ENGRAM_SETUPS = (("claude", "claude-code"), ("codex", "codex"), ("agy", "antigravity-cli"))


def engram_bin() -> Path:
    """Where `go install` puts Engram, which is often not on the PATH."""
    gobin = os.environ.get("GOBIN") or str(Path(os.environ.get("GOPATH") or Path.home() / "go") / "bin")
    return Path(gobin) / ("engram.exe" if os.name == "nt" else "engram")


def engram_path() -> str | None:
    found = shutil.which("engram")
    if found:
        return found
    return str(engram_bin()) if engram_bin().is_file() else None


def tool_commands() -> tuple[list[list[str]], list[str]]:
    """Commands that install the missing tools and set Engram up for each agent, and notes for
    what cannot be done here. Engram's setup fails when its agent is missing, so only installed
    agents get one."""
    cmds: list[list[str]] = []
    notes: list[str] = []
    if not shutil.which("backlog"):
        if shutil.which("npm"):
            cmds.append(["npm", "i", "-g", "backlog.md"])
        else:
            notes.append("Backlog.md needs Node (npm); without it, init leaves the roadmap check failing")
    engram = engram_path()
    if not engram:
        if shutil.which("go"):
            cmds.append(["go", "install", ENGRAM])
            engram = str(engram_bin())
        else:
            notes.append("Engram needs Go; without it, lessons have no memory to go to")
    if engram:
        cmds += [[engram, "setup", target] for agent, target in ENGRAM_SETUPS if shutil.which(agent)]
    return cmds, notes


def workflows_dir(home: Path) -> Path | None:
    env = os.environ.get("T3CODE_WORKFLOWS")
    if env:
        return Path(env)
    return home / ".t3" / "workflows" if (home / ".t3").is_dir() else None


def apply_workflows(home: Path, undo: bool = False, dry: bool = False) -> list[str]:
    """Copy workflows/*.ts into T3's workflows folder; undo removes those copies."""
    log: list[str] = []
    dest = workflows_dir(home)
    if dest is None:
        return log
    for src in sorted((ROOT / "workflows").glob("*.ts")):
        target = dest / src.name
        if undo:
            _delete(target, dry, log)
        else:
            _write(target, src.read_text(encoding="utf-8"), dry, log)
    return log


def run(cmd: list[str]) -> bool:
    exe = shutil.which(cmd[0]) or cmd[0]
    try:
        # No input: a setup that asks a question (Engram's allowlist) gets "no" instead of hanging unseen.
        p = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           stdin=subprocess.DEVNULL, timeout=900)
    except (OSError, subprocess.TimeoutExpired) as e:  # e.g. engram missing after a failed `go install`
        print(f"  ERR {' '.join(cmd)}  {e}")
        return False
    last = (p.stdout.strip() or p.stderr.strip()).splitlines()[-1:] or [""]
    print(f"  {'ok ' if p.returncode == 0 else 'ERR'} {' '.join(cmd)}  {last[0][:160]}")
    return p.returncode == 0


# ---------------------------------------------------------------- cli

def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="show what would change, change nothing")
    ap.add_argument("--undo", action="store_true", help="remove the plugin, the rule copies and the marked block")
    args = ap.parse_args(argv)

    rule_files = sorted((ROOT / "rules").glob("*.md"))
    ok = True

    print("plugin:")
    cmds = plugin_commands(args.undo)
    if not cmds:
        print("  none of claude, codex or agy is on the PATH")
    for cmd in cmds:
        if args.dry_run:
            print(f"  would run: {' '.join(cmd)}")
        elif not run(cmd) and not args.undo:  # undo goes on past what was never installed
            ok = False

    folders = t3_antigravity_folders(Path.home())
    if folders:
        print("Antigravity inside T3:")
        log = apply_t3_antigravity(Path.home(), undo=args.undo, dry=args.dry_run)
        for line in log or ["already up to date"]:
            print(f"  {'would ' if args.dry_run and log else ''}{line}")
        if not args.undo and not (Path.home() / ".gemini" / "config" / "plugins" / NAME).is_dir():
            print("  Antigravity's own copy of the plugin is not there yet; run this again after it installs.")

    print("rules:")
    log = apply_rules(Path.home(), rule_files, undo=args.undo, dry=args.dry_run)
    for line in log or ["already up to date"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")
    if not args.undo:
        print("  Antigravity loads rules/ from the plugin.")

    print("roles:")
    dest = roles_path(Path.home())
    instances = t3_instances(Path.home())
    log = apply_roles(dest, ROOT / "skills" / "orchestrate" / "roles.md", undo=args.undo, dry=args.dry_run,
                      instances=instances)
    for line in log or [f"kept {dest}" if dest.exists() else "no sample to copy"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")
    if not args.undo:
        print(f"  T3 instances that are on: {', '.join(sorted(i for ids in instances.values() for i in ids)) or 'none found'}")
        print("  To check each model against what your T3 can run, ask orchestrate to set up roles.md.")

    if not args.undo:
        print("tools:")
        cmds, notes = tool_commands()
        for cmd in cmds:
            if args.dry_run:
                print(f"  would run: {' '.join(cmd)}")
            elif not run(cmd):
                ok = False
        for line in notes or ([] if cmds else ["Backlog.md and Engram are installed"]):
            print(f"  {line}")

    print("T3 workflows:")
    log = apply_workflows(Path.home(), undo=args.undo, dry=args.dry_run)
    for line in log or ["T3 Code is not installed" if workflows_dir(Path.home()) is None else "already up to date"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")
    if not args.undo and workflows_dir(Path.home()) is not None:
        print("  T3 runs them only with Settings > Labs > Workflows on.")

    print("learned skills:")
    log = apply_learned(undo=args.undo, dry=args.dry_run)
    for line in log or ["nothing to copy" if not args.undo else "none to remove"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")
    if args.undo:
        print("  What learn keeps in ~/.state-of-the-art/learned/ stays.")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
