#!/usr/bin/env python3
"""State of the Art's single Stop hook, for Claude Code, Codex and Antigravity.

It asks every piece that can hold back "done" (research, loop, then init's lint of the
instruction files changed in the working tree) on every run and combines what they say, so
one piece can never hide another. Silent when none has anything open in the project. learn
is asked too, but only counts the turn.

Claude Code and Codex read {"decision": "block", "reason"} to keep the agent going and
{"systemMessage"} as a note to the user. Antigravity reads {"decision": "continue", "reason"}
and wants a JSON object on every run; its payload is camelCase.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ("research", "loop", "init", "learn"):
    sys.path.insert(0, str(ROOT / "skills" / sub / "scripts"))


def deciders():
    """(name, decide) for each piece that can hold back "done", research first."""
    out = []
    # learn never holds back a stop: it only counts the turn and may mark an episode to review.
    for name, module, attr in (("research", "pa", "_hook_decision"), ("loop", "loop", "hook_decision"),
                               ("init", "init", "hook_decision"), ("learn", "learn", "hook_decision")):
        try:
            out.append((name, getattr(__import__(module), attr)))
        except Exception as e:  # a piece that cannot load must not silence the others
            out.append((name, e))
    return out


def decide_all(payload: dict, agy: bool):
    """Ask every piece, every time, so one piece's run can never hide another's. Every hold
    ("block", or "continue" in Antigravity) goes into one combined reason; notes from pieces
    that let the agent stop ride along. Each piece runs in its own try, so a broken piece
    neither hides the others nor traps the agent."""
    errors, holds, notes = [], [], []
    for name, decide in deciders():
        if isinstance(decide, Exception):
            errors.append(f"{name}: {decide}")
            continue
        try:
            out = decide(payload, agy)
        except Exception as e:
            errors.append(f"{name}: {e}")
            continue
        if not out:
            continue
        if out.get("decision") in ("block", "continue"):
            holds.append(out)
        elif out.get("systemMessage"):
            notes.append(out["systemMessage"])
    if errors:
        notes.append("State of the Art hook error: " + "; ".join(errors))
    if holds:
        reason = "\n\n".join([h.get("reason", "") for h in holds] + notes)
        return {"decision": holds[0]["decision"], "reason": reason}
    if notes and not agy:
        return {"systemMessage": "\n\n".join(notes)}
    return {} if agy else None


def read_payload() -> dict:
    """The hook's JSON from stdin, decoded as UTF-8 whatever the console code page is
    (on Windows, Python reads pipes as cp1252 by default and would mangle accented paths)."""
    try:
        raw = sys.stdin.buffer.read().decode("utf-8-sig")
        payload = json.loads(raw) if raw.strip() else {}
    except (ValueError, UnicodeDecodeError, AttributeError):
        payload = {}
    return payload if isinstance(payload, dict) else {}


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    payload = read_payload()
    agy = "conversationId" in payload or "continuationActive" in payload
    if agy and (payload.get("terminationReason") == "USER_CANCELED" or payload.get("fullyIdle") is False):
        # The user stopped the agent, or its background work is still running: never ask
        # Antigravity to continue then, and spend no piece's attempts.
        sys.stdout.write("{}")
        return
    try:
        out = decide_all(payload, agy)
    except Exception as e:  # never trap the agent
        out = {} if agy else {"systemMessage": f"State of the Art hook error: {e}"}
    if out is not None:
        sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
