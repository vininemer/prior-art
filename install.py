#!/usr/bin/env python3
"""Install State of the Art into Claude Code, Codex and Antigravity.

    python install.py            install, or update after a `git pull`
    python install.py --dry-run  show what it would do and change nothing
    python install.py --undo     remove everything this installer added

What it does in each agent that is installed on this computer:

- The plugin, from this folder, through the agent's own command line. An agent whose
  command is not on the PATH is skipped.
- The always-on rules in rules/. Antigravity loads them from the plugin itself. Claude Code
  gets copies in ~/.claude/rules/state-of-the-art/. Codex gets one marked block in
  ~/.codex/AGENTS.md.
- The sample roles.md (which model does which job) in ~/.config/state-of-the-art/, only when
  there is none yet. Yours is never overwritten.

It changes nothing outside its own folder and its own marked block, so it keeps no backup:
--undo removes exactly those, uninstalls the plugin, and removes roles.md only if you never
edited it.

Stdlib only. Run with any Python 3.9+.
"""
from __future__ import annotations

import argparse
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


def apply_roles(dest: Path, sample: Path, undo: bool = False, dry: bool = False) -> list[str]:
    """Copy the sample roles.md when the user has none. Never overwrite theirs; undo removes
    it only while it is still the unedited sample."""
    log: list[str] = []
    if not sample.exists():
        return log
    if undo:
        if dest.exists() and dest.read_text(encoding="utf-8") == sample.read_text(encoding="utf-8"):
            _delete(dest, dry, log)
    elif not dest.exists():
        _write(dest, sample.read_text(encoding="utf-8"), dry, log)
    return log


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


def run(cmd: list[str]) -> bool:
    exe = shutil.which(cmd[0]) or cmd[0]
    p = subprocess.run([exe, *cmd[1:]], capture_output=True, text=True, encoding="utf-8", errors="replace")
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

    print("rules:")
    log = apply_rules(Path.home(), rule_files, undo=args.undo, dry=args.dry_run)
    for line in log or ["already up to date"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")
    if not args.undo:
        print("  Antigravity loads rules/ from the plugin.")

    print("roles:")
    dest = roles_path(Path.home())
    log = apply_roles(dest, ROOT / "skills" / "orchestrate" / "roles.md", undo=args.undo, dry=args.dry_run)
    for line in log or [f"kept {dest}" if dest.exists() else "no sample to copy"]:
        print(f"  {'would ' if args.dry_run and log else ''}{line}")

    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
