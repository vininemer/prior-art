#!/usr/bin/env python3
"""State of the Art's single Stop hook, for Claude Code, Codex and Antigravity.

It asks each piece that can hold back "done" in turn: research first, then loop. The first
one with something to say wins. Silent when neither has an active run in the project.

Claude Code and Codex read {"decision": "block", "reason"} to keep the agent going and
{"systemMessage"} as a note to the user. Antigravity reads {"decision": "continue", "reason"}
and wants a JSON object on every run; its payload is camelCase.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for sub in ("research", "loop"):
    sys.path.insert(0, str(ROOT / "skills" / sub / "scripts"))


def deciders():
    import pa
    out = [("research", pa._hook_decision)]
    try:
        import loop
        out.append(("loop", loop.hook_decision))
    except ImportError:
        pass
    return out


def main() -> None:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except (json.JSONDecodeError, UnicodeDecodeError):
        payload = {}
    agy = "conversationId" in payload or "continuationActive" in payload
    out = None
    try:
        for _, decide in deciders():
            out = decide(payload, agy)
            if out:
                break
    except Exception as e:  # a broken hook must never trap the agent
        out = None if agy else {"systemMessage": f"State of the Art hook error: {e}"}
    if out is None and agy:
        out = {}
    if out is not None:
        sys.stdout.write(json.dumps(out))


if __name__ == "__main__":
    main()
