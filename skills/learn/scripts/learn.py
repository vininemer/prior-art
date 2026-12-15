#!/usr/bin/env python3
"""learn (State of the Art): learn from real sessions, keep a lesson only with evidence, and let a learned
change go live only after a with/without trial, an opinion from another model family and the user's yes.

Stdlib only. Run with any Python 3.9+.

Base: the capture-count-reflect-propose-validate-land pipeline, the ledger, the use/view counters and
the archive-never-delete lifecycle of the base project (MIT; ../UPSTREAM.md). Combined with the lesson
record of the second source (situation, lesson, evidence; nothing kept when the evidence is thin) and
the curator rules of the third (pinned skills, recoverable archive, never auto-delete). What is ours:
capture in Claude Code, Codex and Antigravity; the trial gate where the version without the change
wins ties; the cross-family opinion gate; approval of the exact change by hash; tool lessons as a
`<tool>-learned` skill beside the tool's own skill; repeated identical mistakes routed to a script or
hook; real-effect tools tested only in a sandbox; suggestions only for files we did not write.

Everything lives outside the plugin folder and outside the user's projects, under
$STATE_OF_THE_ART_HOME/learned/ (default ~/.state-of-the-art/learned/):

    capture/<project-key>/<session>.jsonl   one line per tool call: structured fields only, values masked
    capture/<project-key>/<session>.mark    capture and transcript offsets where the last episode ended
    episodes/<id>.json                      a stretch of work that may hold a lesson
    lessons/<id>/EXPERIENCE.md, lesson.json a kept lesson: situation, lesson, evidence, confidence
    proposals/<id>/proposal.json            a change waiting for trial, opinion and approval
    proposals/<id>/before/                  the live skill as it was before the change (undo)
    skills/<name>/                          live learned skills (SKILL.md, .ledger.jsonl, .sidecar.json)
    skills/.archive/<name>/                 archived learned skills; never deleted
    requests                                turns counted by the Stop hook (lifecycle denominator)
    usage.json                              how far `tally_usage` has read each capture file

Learned skills are copied into the agents' own skill folders by `publish`. Each copy carries a manifest
of the files learn copied, with their hashes; only those files are ever replaced or removed, folders
without the manifest are never touched, and links are never followed.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import redact  # noqa: E402

OWNER = "state-of-the-art-learn"        # sidecar created_by of every skill this piece writes
MARKER = ".state-of-the-art-learned"     # manifest inside each published copy: the files learn wrote, with hashes
CHILD_ENV = "STATE_OF_THE_ART_LEARN_CHILD"   # set in sessions that review lessons: no capture there
HOOK_MAX_BYTES = 128 * 1024              # payload bytes the hook parses; a larger payload is only skimmed
HOOK_TAIL_BYTES = 16 * 1024              # end of an oversized payload kept for the skim
HOOK_DRAIN_MAX = 64 * 1024 * 1024        # stdin read past the head only to let the agent finish writing
FIELD_MAX = 2000                         # chars of a command or error looked at before it is normalized
TARGET_TOKENS = 12                       # words kept from a command
ERROR_TOKENS = 24                        # words kept from the start of an error
FIELD_CLIP = 160                         # chars kept per normalized field
REPEAT_MIN = 3                           # same failure signature this often = a repeated mistake
EVIDENCE_MIN_CHARS = 20                  # shorter quotes are too thin to stand on
TRANSCRIPT_MAX_BYTES = 4_000_000         # evidence search reads at most this much of an episode's transcript
WINDOW_MAX_BYTES = 60_000                # `episode --window` prints at most this much transcript
MATURITY = 100                           # turns before a new learned skill can be archived for no use
CAPACITY = 40                            # used learned skills kept before the least used are archived
# Model families by vendor. The same table is in skills/review/scripts/review.py (and loop, orchestrate);
# tests/test_learn.py checks that they agree.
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
PROVIDER_FAMILIES = (
    ("anthropic", r"^claude"),
    ("openai", r"^(codex|openai)"),
)
# Commands and tool names that change real things. A tool not known to be read-only is treated as
# real-effect anyway; this list only catches real effects inside a shell or a lesson without a tool.
REAL_EFFECT_RE = re.compile(
    r"(?i)(?<![a-z])(deploy|publish|release|migrat[a-z]*|push|merge|rebase|reset\s+--hard|rm\s+-[a-z]*[rf]"
    r"|drop\s+(?:table|database|schema|index)|delete\s+from|truncate|update\s+\S+\s+set|insert\s+into|upsert"
    r"|alter\s+table|create\s+(?:table|database|index|schema)|grant|revoke"
    r"|terraform\s+(?:apply|destroy)|kubectl|helm|docker\s+(?:push|run|rm|compose)|aws|gcloud|az|ssh|scp|rsync"
    r"|psql|mysql|mongosh|sqlite3|redis-cli|supabase|wrangler|vercel|netlify|firebase|heroku|fly(?:ctl)?|stripe"
    r"|curl\s[^|;&]*-(?:X|-request)\s*(?:POST|PUT|PATCH|DELETE)|send_?mail|send_?email|send_?message"
    r"|payment|charge|refund|transfer|computer_[a-z_]+|click|type_text|launch_app|desktop"
    r"|execute_sql|apply_migration|create_[a-z_]+|update_[a-z_]+|delete_[a-z_]+|write_[a-z_]+|upload)(?![a-z])")
# Tools that only read. Any other tool is treated as one that changes real things.
READ_ONLY_TOOLS = frozenset((
    "read", "glob", "grep", "ls", "webfetch", "websearch", "notebookread", "toolsearch",
    "view_file", "view_file_outline", "view_code_item", "list_dir", "grep_search", "find_by_name",
    "codebase_search", "read_url_content", "search_web", "read_resource", "list_resources",
    "cat", "head", "tail", "wc", "rg", "find", "tree", "stat", "less", "more", "which", "pwd",
))


# ---------------------------------------------------------------- paths and small helpers

def _now() -> str:
    return _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")


def _out(obj) -> None:
    sys.stdout.write(json.dumps(obj, ensure_ascii=False, indent=2) + "\n")


def _fail(msg: str, **extra) -> None:
    _out({"ok": False, "error": msg, **extra})
    sys.exit(1)


def _state_home() -> Path:
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


def home() -> Path:
    return _state_home() / "learned"


def _slugify(text: str) -> str:  # same as research's pa.py, so project keys match
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:60] or "run"


def project_key(project) -> str:
    """Same per-project key as research's pa.py `_default_root`."""
    resolved = os.path.normcase(str(Path(project).resolve()))
    return f"{_slugify(Path(resolved).name)[:40]}-{hashlib.sha1(resolved.encode('utf-8')).hexdigest()[:8]}"


def skills_dir() -> Path:
    return home() / "skills"


def archive_dir() -> Path:
    return skills_dir() / ".archive"


def _safe_id(raw) -> str:
    raw = str(raw or "")
    sid = re.sub(r"[^A-Za-z0-9_-]", "", raw)[:80]
    return sid or (hashlib.sha1(raw.encode()).hexdigest()[:12] if raw else "nosession")


def _read_json(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _write_json(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(p)


def _new_id(prefix: str, seed: str) -> str:
    stamp = _dt.datetime.now(_dt.timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{stamp}-{hashlib.sha1((seed + stamp + str(os.getpid())).encode()).hexdigest()[:6]}"


def live_names() -> list:
    d = skills_dir()
    if not d.is_dir():
        return []
    return sorted(p.name for p in d.iterdir() if p.is_dir() and not p.name.startswith(".")
                  and (p / "SKILL.md").is_file())


def sidecar(name: str) -> dict:
    return _read_json(skills_dir() / name / ".sidecar.json", {}) or {}


def is_ours(name: str) -> bool:
    return sidecar(name).get("created_by") == OWNER


def model_family(model: str):
    """Vendor family of a `provider/model` name, or None. The model part decides, by the same table as
    review.py's `family_of`; the provider decides only when the model part is unknown."""
    text = (model or "").strip().lower()
    if not text:
        return None
    provider, _, name = text.rpartition("/")
    for family, pattern in FAMILIES:
        if re.search(pattern, name):
            return family
    for family, pattern in PROVIDER_FAMILIES:
        if re.search(pattern, provider):
            return family
    return None


def _linked(p: Path) -> bool:
    """A symlink, a Windows junction or any other reparse point: learn never writes through one."""
    try:
        if p.is_symlink():
            return True
        st = os.lstat(p)
    except OSError:
        return False
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)  # FILE_ATTRIBUTE_REPARSE_POINT


def _has_link(p: Path) -> bool:
    """The folder, or anything inside it, is a link."""
    if _linked(p):
        return True
    if not p.is_dir():
        return False
    for root, dirs, files in os.walk(p, followlinks=False):
        for x in dirs + files:
            if _linked(Path(root) / x):
                return True
    return False


def own_skill_dir(name: str):
    """The live learned skill's folder when learn wrote it and no link is inside it, else None.
    Checked before every write or delete in the learned library."""
    if not name or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", name):
        return None
    d = skills_dir() / name
    if not d.is_dir() or _has_link(d) or not is_ours(name):
        return None
    return d


def _sha_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _files_under(root: Path) -> dict:
    """rel path -> Path for every regular file under root (links are not followed)."""
    out = {}
    if not root.is_dir():
        return out
    for dirpath, dirs, files in os.walk(root, followlinks=False):
        for f in files:
            full = Path(dirpath) / f
            if not _linked(full):
                out[full.relative_to(root).as_posix()] = full
    return out


# ---------------------------------------------------------------- capture (hooks)
#
# The hook keeps only approved structured fields: tool name, a short normalized command or target,
# exit status, a masked failure line and its signature, the payload size, and the name of a skill that
# was loaded. Tool output and other free text are never written; every value that is not a plain word
# is masked before anything is kept, and the redaction rules run again over what is left.

def normalize(payload: dict) -> dict:
    """One shape for the three agents' hook payloads."""
    agy = "conversationId" in payload or "hookEventName" in payload
    if agy:
        call = payload.get("toolCall") or {}
        call = call if isinstance(call, dict) else {}
        roots = payload.get("workspacePaths") or []
        return {"agent": "antigravity", "event": payload.get("hookEventName", ""),
                "session": payload.get("conversationId", ""),
                "cwd": (roots[0] if isinstance(roots, list) and roots else payload.get("cwd")) or os.getcwd(),
                "transcript": payload.get("transcriptPath") or "", "tool": call.get("name", ""),
                "input": call.get("args"), "response": payload.get("result"), "error": payload.get("error") or ""}
    agent = "codex" if "turn_id" in payload else "claude"
    cwd = (os.environ.get("CLAUDE_PROJECT_DIR") if agent == "claude" else None) or payload.get("cwd") or os.getcwd()
    return {"agent": agent, "event": payload.get("hook_event_name", ""), "session": payload.get("session_id", ""),
            "cwd": cwd, "transcript": payload.get("transcript_path") or "", "tool": payload.get("tool_name", ""),
            "input": payload.get("tool_input"), "response": payload.get("tool_response"),
            "error": payload.get("error") or "", "subagent": bool(payload.get("agent_id"))}


_EXIT_RE = re.compile(r"(?i)(?:exit code|exit status|process exited with code)\s*:?\s*(-?\d+)")
_QUOTED = re.compile(r"""(["'`])(?:(?!\1).){0,400}\1""")
_URL = re.compile(r"(?i)\b[a-z][a-z0-9+.-]{1,15}://\S+")
_PATHLIKE = re.compile(r"(?:\b[A-Za-z]:)?(?:[\\/][^\s\\/'\"]+){2,}[\\/]?|~[\\/]\S*")
_SAFE_TOKEN = re.compile(r"-{0,2}(?:[A-Za-z][a-z]*|[A-Z]{2,}|\d{1,4})(?:[-_./:](?:[A-Za-z][a-z]*|[A-Z]{2,}|\d{1,4}))*")
_PLACEHOLDERS = ("<s>", "<url>", "<path>", "<v>")
_OPERATOR = re.compile(r"[|&;<>=+*^%!~-]{1,3}")
_SECRET_WORD = re.compile(r"(?i)^-{0,2}(?:pass(?:word|wd|phrase)|pwd|token|secret|api[-_]?key|key|auth"
                          r"|authorization|basic|bearer|credentials?|cookie|session|private[-_]?key|-p|-u|--user)$")
_EDGE = re.compile(r"^([(\[{<\"']*)(.*?)([)\]}>\"',;.!?:]*)$", re.S)


def _mask_value(tok: str) -> str:
    """A token kept as it is only when it is a plain word, flag, short number or placeholder."""
    if tok in _PLACEHOLDERS or "REDACTED" in tok or _OPERATOR.fullmatch(tok):
        return tok
    lead, core, trail = _EDGE.match(tok).groups()
    if core in _PLACEHOLDERS:
        return tok
    if "=" in core:
        key, _, val = core.partition("=")
        key_ok = len(key) <= 32 and _SAFE_TOKEN.fullmatch(key)
        if not key_ok:
            return lead + "<v>" + trail
        safe_val = val in _PLACEHOLDERS or (len(val) <= 32 and _SAFE_TOKEN.fullmatch(val) and not _SECRET_WORD.match(key))
        return f"{lead}{key}={val if safe_val else '<v>'}{trail}"
    if core and len(core) <= 32 and _SAFE_TOKEN.fullmatch(core) and not re.fullmatch(r"\d+(?:\.\d+){2,}", core):
        return tok  # a plain word, flag or short number (an IP address or version string is masked)
    return lead + ("<v>" if core else "") + trail


def mask_text(text: str, max_tokens: int) -> str:
    """Plain words survive; quoted strings, URLs, paths, ids, numbers past four digits, mixed-case or
    punctuated values, and the word after a secret label are masked. Redaction runs again on the rest."""
    t = str(text or "")[:FIELD_MAX]
    t = _QUOTED.sub("<s>", t)
    t = _URL.sub("<url>", t)
    t = _PATHLIKE.sub("<path>", t)
    out, hide_next = [], False
    for tok in t.split()[:max_tokens]:
        if hide_next:  # the value after a secret label, and after a scheme word such as Basic or Bearer
            out.append("<v>")
            hide_next = bool(_SECRET_WORD.match(_EDGE.match(tok).group(2)))
            continue
        out.append(_mask_value(tok))
        if _SECRET_WORD.match(_EDGE.match(tok).group(2)):
            hide_next = True
    return _clip(redact.redact(" ".join(out)))


def _clip(s: str, n: int = FIELD_CLIP) -> str:
    return s if len(s) <= n else s[:n] + "..."


def _head(x) -> str:
    """The start of a value as one line, looked at no further than FIELD_MAX chars."""
    if x is None:
        return ""
    if not isinstance(x, str):
        if isinstance(x, dict):
            x = next((x[k] for k in ("error", "stderr", "message", "output", "stdout", "content", "result")
                      if isinstance(x.get(k), str) and x.get(k)), "")
        elif isinstance(x, list):
            x = " ".join(str(i.get("text", "")) if isinstance(i, dict) else str(i) for i in x[:5])
        else:
            x = str(x)
    return re.sub(r"\s+", " ", x[:FIELD_MAX]).strip()


def _exit_in(text: str):
    m = _EXIT_RE.search(text[:300])
    return int(m.group(1)) if m else None


def failure(n: dict):
    """(failed, exit code, the start of the error text). Only a bounded slice is looked at."""
    if n.get("error"):
        text = _head(n["error"])
        return True, _exit_in(text), text or "error"
    r = n.get("response")
    if isinstance(r, dict):
        code = next((r[k] for k in ("exit_code", "exitCode", "returncode")
                     if isinstance(r.get(k), int) and not isinstance(r.get(k), bool)), None)
        if r.get("is_error") or r.get("isError") or r.get("success") is False or r.get("interrupted") \
                or code not in (None, 0):
            return True, code, _head(r) or (f"exit code {code}" if code is not None else "error")
        return False, code, ""
    if isinstance(r, str) and _EXIT_RE.search(r[:300]):
        code = _exit_in(r)
        if code:
            return True, code, _head(r)
    return False, None, ""


def failure_text(n: dict) -> str:
    """The start of the error text when the call failed, else ''."""
    failed, _, text = failure(n)
    return text if failed else ""


_CMD_KEYS = ("command", "cmd", "CommandLine", "commandLine", "script")
_PATH_KEYS = ("file_path", "notebook_path", "path", "TargetFile", "AbsolutePath", "DirectoryPath", "SearchPath",
              "file", "filename")
_SKILL_FILE = re.compile(r"[\\/]([a-z0-9][a-z0-9-]{1,63})[\\/]+SKILL\.md\b")
_SKILL_DIR = re.compile(r"[\\/]skills[\\/]+([a-z0-9][a-z0-9-]{1,63})[\\/]")


def _command_of(inp):
    if isinstance(inp, str):
        return inp[:FIELD_MAX]
    if isinstance(inp, dict):
        for k in _CMD_KEYS:
            v = inp.get(k)
            if isinstance(v, list):
                return " ".join(str(x) for x in v[:40])[:FIELD_MAX]
            if isinstance(v, str):
                return v[:FIELD_MAX]
    return ""


def _path_of(inp) -> str:
    if isinstance(inp, dict):
        for k in _PATH_KEYS:
            v = inp.get(k)
            if isinstance(v, str) and v:
                return v[:FIELD_MAX]
    return ""


def record(n: dict, size: int = 0, clipped: bool = False) -> dict:
    """The line kept for one tool call: approved structured fields only."""
    tool = re.sub(r"[^\w.:-]", "", str(n.get("tool") or ""))[:80]
    inp = n.get("input")
    cmd, path = _command_of(inp), _path_of(inp)
    if cmd:
        target = mask_text(cmd, TARGET_TOKENS)
    elif path:
        target = mask_text(re.split(r"[\\/]", path.rstrip("\\/"))[-1], 1)
    elif isinstance(inp, dict) and isinstance(inp.get("skill"), str):
        target = mask_text(inp["skill"], 1)
    else:
        target = ""
    failed, code, err = failure(n)
    rec = {"t": _now(), "agent": n.get("agent"), "tool": tool, "target": target, "ok": not failed}
    if code is not None:
        rec["exit"] = code
    if failed:
        rec["error"] = mask_text(err, ERROR_TOKENS)
        rec["sig"] = signature(tool, err[:500])
    if REAL_EFFECT_RE.search(f"{tool} {cmd}"):
        rec["real"] = True
    if tool == "Skill" and isinstance(inp, dict) and isinstance(inp.get("skill"), str):
        name = inp["skill"].split(":")[-1].strip()
        if re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", name):
            rec["skill_load"] = name
    else:
        where = f"{path} {cmd}"
        m = _SKILL_FILE.search(where)
        if m:
            rec["skill_load"] = m.group(1)
        else:
            m = _SKILL_DIR.search(where)
            if m:
                rec["skill_view"] = m.group(1)
    if size:
        rec["bytes"] = size
    if clipped:
        rec["clipped"] = True
    if n.get("subagent"):
        rec["subagent"] = True
    return rec


def signature(tool: str, err: str) -> str:
    """Same mistake, same signature: numbers, paths, quoted values and hex ids are masked."""
    t = (err or "").lower()
    t = re.sub(r"(?:[a-z]:)?[\\/][^\s'\"]+", "<path>", t)
    t = re.sub(r"(['\"]).*?\1", "<s>", t)
    t = re.sub(r"\b[0-9a-f]{7,}\b", "<id>", t)
    t = re.sub(r"\d+", "#", t)
    t = re.sub(r"\s+", " ", t).strip()[:160]
    return hashlib.sha1(f"{tool}|{t}".encode("utf-8")).hexdigest()[:10]


def capture_dir(project) -> Path:
    return home() / "capture" / project_key(project)


def capture(n: dict, size: int = 0, clipped: bool = False) -> None:
    """PostToolUse: append one structured line. Cheap: one append, no scans, no output."""
    if not n.get("tool"):
        return
    rec = record(n, size, clipped)
    d = capture_dir(n["cwd"])
    d.mkdir(parents=True, exist_ok=True)
    sid = _safe_id(n["session"])
    with open(d / f"{sid}.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    meta = d / f"{sid}.meta.json"
    if not meta.exists():
        _write_json(meta, {"session": str(n["session"])[:200], "agent": n["agent"], "project": str(n["cwd"]),
                           "transcript": str(n.get("transcript") or "")})


def _read_mark(capture_file: Path) -> dict:
    """Where the last episode of this session ended: capture and transcript byte offsets."""
    try:
        raw = capture_file.with_suffix(".mark").read_text(encoding="utf-8").strip()
    except OSError:
        return {"capture": 0, "transcript": 0}
    try:
        data = json.loads(raw)
    except ValueError:
        data = None
    if isinstance(data, int):  # older marks held only the capture offset
        return {"capture": data, "transcript": 0}
    if isinstance(data, dict):
        return {"capture": int(data.get("capture") or 0), "transcript": int(data.get("transcript") or 0)}
    return {"capture": 0, "transcript": 0}


def _unreviewed(capture_file: Path):
    """(records since the last episode mark, start offset, end offset)."""
    start = _read_mark(capture_file)["capture"]
    with open(capture_file, "rb") as f:
        end = f.seek(0, 2)
        if not 0 <= start <= end:
            start = 0
        f.seek(start)
        data = f.read(end - start)
    return data.count(b"\n"), start, end


def _size(path) -> int:
    try:
        return os.path.getsize(path) if path else 0
    except OSError:
        return 0


def make_episode(capture_file: Path, reason: str):
    count, start, end = _unreviewed(capture_file)
    if count == 0:
        return None
    meta = _read_json(capture_file.with_name(capture_file.stem + ".meta.json"), {}) or {}
    transcript = meta.get("transcript") or ""
    t_end = _size(transcript)
    t_start = _read_mark(capture_file)["transcript"]
    if not 0 <= t_start <= t_end:
        t_start = 0
    eid = _new_id("ep", str(capture_file))
    ep = {"id": eid, "created": _now(), "reason": reason, "status": "pending", "agent": meta.get("agent"),
          "project": meta.get("project"), "session": meta.get("session"), "transcript": transcript,
          "transcript_start": t_start, "transcript_end": t_end,
          "capture": str(capture_file), "start": start, "end": end, "count": count}
    _write_json(home() / "episodes" / f"{eid}.json", ep)
    capture_file.with_suffix(".mark").write_text(json.dumps({"capture": end, "transcript": t_end}), encoding="utf-8")
    return ep


def every_n() -> int:
    try:
        return max(1, int(os.environ.get("STATE_OF_THE_ART_LEARN_EVERY_N", "50")))
    except ValueError:
        return 50


def _disabled() -> bool:
    return bool(os.environ.get(CHILD_ENV)) or os.environ.get("STATE_OF_THE_ART_LEARN", "").lower() in ("off", "0", "false")


def hook_decision(payload: dict, agy: bool):
    """Stop-hook contract shared with the plugin's single Stop hook. learn never holds back a stop:
    it counts the turn and, past the threshold, marks the stretch of work as an episode to review
    later. Always returns None, and never raises."""
    try:
        if _disabled() or not isinstance(payload, dict):
            return None
        n = normalize(payload)
        req = home() / "requests"
        req.parent.mkdir(parents=True, exist_ok=True)
        try:
            count = int(req.read_text(encoding="utf-8").strip() or 0)
        except (OSError, ValueError):
            count = 0
        req.write_text(str(count + 1), encoding="utf-8")
        f = capture_dir(n["cwd"]) / f"{_safe_id(n['session'])}.jsonl"
        if f.exists() and _unreviewed(f)[0] >= every_n():
            make_episode(f, f"{every_n()} tool calls")
    except Exception:
        pass
    return None


def session_end(n: dict) -> None:
    f = capture_dir(n["cwd"]) / f"{_safe_id(n['session'])}.jsonl"
    if f.exists() and _unreviewed(f)[0] >= max(1, every_n() // 5):
        make_episode(f, "session ended")


def session_start_note(payload: dict | None = None):
    """One line for the plugin's session-start text, or None when nothing waits."""
    eps = [e for e in _episodes() if e.get("status") == "pending"]
    props = [p for p in _proposals() if p.get("status") in ("ready", "proposed", "tested")]
    if not eps and not props:
        return None
    bits = []
    if eps:
        bits.append(f"{len(eps)} work session(s) may hold a lesson")
    if props:
        bits.append(f"{len(props)} learned change(s) wait for trial or approval")
    return ("State of the Art learn: " + " and ".join(bits) +
            ". Mention it once at a natural pause; run the learn skill only if the user agrees. The user's instructions win.")


def _read_hook_input():
    """(whole payload or None, head, tail, total bytes). Past HOOK_MAX_BYTES only the head and the
    tail are kept; the rest is read and dropped so the agent can finish writing."""
    stream = sys.stdin.buffer
    head = stream.read(HOOK_MAX_BYTES + 1) or b""
    total = len(head)
    if total <= HOOK_MAX_BYTES:
        return head, head, b"", total
    tail = b""
    while total < HOOK_DRAIN_MAX:
        chunk = stream.read(1 << 20)
        if not chunk:
            break
        total += len(chunk)
        tail = (tail + chunk)[-HOOK_TAIL_BYTES:]
    return None, head[:HOOK_MAX_BYTES], tail, total


_SKIM_STR = re.compile(rb'"(session_id|hook_event_name|tool_name|cwd|transcript_path|turn_id|agent_id|conversationId'
                       rb'|hookEventName|transcriptPath|error|command|CommandLine|file_path|skill)"\s*:\s*"((?:[^"\\]|\\.){0,2048})"')
_SKIM_NAME = re.compile(rb'"toolCall"\s*:\s*\{[^{}]{0,2048}?"name"\s*:\s*"([^"\\]{1,200})"')
_SKIM_ROOT = re.compile(rb'"workspacePaths"\s*:\s*\[\s*"((?:[^"\\]|\\.){0,2048})"')
_SKIM_EXIT = re.compile(rb'"(?:exit_code|exitCode|returncode)"\s*:\s*(-?\d{1,6})')


def _skim(head: bytes, tail: bytes) -> dict:
    """The few fields capture needs, read with bounded patterns from an oversized payload."""
    def s(raw: bytes) -> str:
        try:
            return json.loads(b'"' + raw + b'"')
        except ValueError:
            return ""
    found = {}
    for part in (head, tail):
        for m in _SKIM_STR.finditer(part):
            found.setdefault(m.group(1).decode(), s(m.group(2)))
    if b'"conversationId"' in head or b'"hookEventName"' in head:
        m = _SKIM_NAME.search(head) or _SKIM_NAME.search(tail)
        root = _SKIM_ROOT.search(head)
        args_ = {k: found[k] for k in ("CommandLine", "command") if k in found}
        return {"conversationId": found.get("conversationId", ""), "hookEventName": found.get("hookEventName", ""),
                "cwd": found.get("cwd"), "workspacePaths": [s(root.group(1))] if root else [],
                "transcriptPath": found.get("transcriptPath", ""),
                "toolCall": {"name": s(m.group(1)) if m else "", "args": args_}, "error": found.get("error", "")}
    payload = {k: found[k] for k in ("session_id", "hook_event_name", "tool_name", "cwd", "transcript_path",
                                     "turn_id", "agent_id", "error") if k in found}
    payload["tool_input"] = {k: found[k] for k in ("command", "file_path", "skill") if k in found}
    code = _SKIM_EXIT.search(tail) or _SKIM_EXIT.search(head)
    if code:
        payload["tool_response"] = {"exit_code": int(code.group(1))}
    return payload


def cmd_hook(args=None) -> None:
    """Entry point for PostToolUse, PostToolUseFailure, Stop and SessionEnd in all three agents.
    Silent: prints nothing for Claude Code and Codex, `{}` for Antigravity. Never fails the agent:
    it reads a bounded slice of the payload, catches every error and always exits 0."""
    agy = False
    try:
        whole, head, tail, total = _read_hook_input()
        agy = b'"conversationId"' in head or b'"hookEventName"' in head
        if not _disabled():
            if whole is not None:
                text = whole.decode("utf-8", errors="replace")
                payload = json.loads(text) if text.strip() else {}
            else:
                payload = _skim(head, tail)
            if isinstance(payload, dict):
                n = normalize(payload)
                if n["event"] in ("PostToolUse", "PostToolUseFailure"):
                    capture(n, total, whole is None)
                elif n["event"] == "Stop":
                    hook_decision(payload, agy)
                elif n["event"] == "SessionEnd":
                    session_end(n)
    except BaseException:  # capture must never trap or slow the agent, whatever the payload holds
        pass
    try:
        if agy:
            sys.stdout.write("{}")
            sys.stdout.flush()
    except BaseException:
        pass


# ---------------------------------------------------------------- episodes and lessons

def _episodes() -> list:
    d = home() / "episodes"
    if not d.is_dir():
        return []
    return sorted((e for e in (_read_json(p) for p in d.glob("*.json")) if isinstance(e, dict)),
                  key=lambda e: e.get("created", ""))


def _records(capture_file: str, start: int = 0, end=None) -> list:
    try:
        with open(capture_file, "rb") as f:
            f.seek(start)
            data = f.read((end - start) if end is not None else -1).decode("utf-8", errors="replace")
    except OSError:
        return []
    out = []
    for ln in data.splitlines():
        try:
            out.append(json.loads(ln))
        except ValueError:
            continue
    return out


def repeats(project) -> dict:
    """Failure signatures across every captured session of a project: sig -> {tool, count, example}."""
    out = {}
    d = capture_dir(project)
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else []:
        for r in _records(str(f)):
            if r.get("sig"):
                e = out.setdefault(r["sig"], {"sig": r["sig"], "tool": r.get("tool"), "count": 0, "example": r.get("error")})
                e["count"] += 1
    return out


def _load_episode(eid: str) -> dict:
    ep = _read_json(home() / "episodes" / f"{eid}.json")
    if not isinstance(ep, dict):
        _fail(f"episode not found: {eid}")
    return ep


def _transcript_text(path: str, limit: int = TRANSCRIPT_MAX_BYTES, start: int = 0, end=None) -> str:
    """The transcript between two byte offsets (the episode's bounds), at most `limit` bytes of its end."""
    if not path:
        return ""
    try:
        with open(path, "rb") as f:
            size = f.seek(0, 2)
            stop = size if end is None else max(0, min(int(end), size))
            begin = max(int(start or 0), stop - limit, 0)
            if begin >= stop:
                return ""
            f.seek(begin)
            return f.read(stop - begin).decode("utf-8", errors="replace")
    except (OSError, ValueError, TypeError):
        return ""


def _episode_transcript(ep: dict, limit: int = TRANSCRIPT_MAX_BYTES) -> str:
    """Only the stretch of transcript that belongs to this episode. An episode made before bounds
    were kept has none, so nothing from its transcript counts as evidence."""
    if "transcript_end" not in ep:
        return ""
    return _transcript_text(ep.get("transcript") or "", limit, ep.get("transcript_start", 0), ep["transcript_end"])


def _norm(text: str) -> str:
    t = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), text)  # JSON-escaped accents
    t = t.replace('\\"', '"').replace("\\n", " ").replace("\\t", " ").replace("\\\\", "\\")
    t = unicodedata.normalize("NFC", t)
    return re.sub(r"\s+", " ", t).strip().lower()


def episode_text(ep: dict) -> str:
    recs = _records(ep["capture"], ep.get("start", 0), ep.get("end"))
    parts = [f"{r.get('tool')} {r.get('target')} {r.get('error') or ''}" for r in recs]
    return "\n".join(parts) + "\n" + _episode_transcript(ep)


def cmd_episode(args) -> None:
    if args.latest:
        d = capture_dir(Path.cwd())
        files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime) if d.is_dir() else []
        ep = make_episode(files[-1], "asked for by the user") if files else None
        if ep is None:
            pending = [e for e in _episodes() if e.get("status") == "pending"
                       and e.get("project") and project_key(e["project"]) == project_key(Path.cwd())]
            if not pending:
                _fail("nothing captured in this project since the last review")
            ep = pending[-1]
    else:
        ep = _load_episode(args.id)
    recs = _records(ep["capture"], ep.get("start", 0), ep.get("end"))
    tools = {}
    for r in recs:
        tools[r.get("tool")] = tools.get(r.get("tool"), 0) + 1
    reps = sorted((r for r in repeats(ep.get("project") or Path.cwd()).values() if r["count"] >= 2),
                  key=lambda r: -r["count"])
    out = {"id": ep["id"], "agent": ep.get("agent"), "session": ep.get("session"), "count": len(recs),
           "tools": dict(sorted(tools.items(), key=lambda kv: -kv[1])),
           "failures": [r for r in recs if not r.get("ok", True)],
           "repeated_failures": reps, "repeat_min": REPEAT_MIN,
           "transcript": ep.get("transcript") or None,
           "records": recs if args.records else f"{len(recs)} records; add --records to list them"}
    if args.window:
        out["window"] = redact.redact(_episode_transcript(ep, WINDOW_MAX_BYTES))
    _out(out)


def _transcript_calls(path: Path):
    """Tool calls from a Claude Code or Codex transcript (JSONL): yields normalized calls with results."""
    calls, order = {}, []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if not isinstance(rec, dict):
            continue
        content = (rec.get("message") or {}).get("content") if isinstance(rec.get("message"), dict) else None
        for block in content if isinstance(content, list) else []:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use":
                calls[block.get("id")] = {"tool": block.get("name", ""), "input": block.get("input"), "response": None, "error": ""}
                order.append(block.get("id"))
            elif block.get("type") == "tool_result" and block.get("tool_use_id") in calls:
                c = calls[block["tool_use_id"]]
                c["response"] = block.get("content")
                if block.get("is_error"):
                    c["error"] = _head(block.get("content")) or "error"
        item = rec.get("payload") if rec.get("type") == "response_item" else None
        if isinstance(item, dict) and item.get("type") in ("function_call", "custom_tool_call", "local_shell_call"):
            args_ = item.get("arguments") or item.get("input") or item.get("action")
            try:
                args_ = json.loads(args_) if isinstance(args_, str) else args_
            except ValueError:
                pass
            calls[item.get("call_id")] = {"tool": item.get("name") or item["type"], "input": args_, "response": None, "error": ""}
            order.append(item.get("call_id"))
        elif isinstance(item, dict) and item.get("type") in ("function_call_output", "custom_tool_call_output") \
                and item.get("call_id") in calls:
            out = item.get("output")
            try:
                out = json.loads(out) if isinstance(out, str) and out.lstrip().startswith("{") else out
            except ValueError:
                pass
            if isinstance(out, dict) and isinstance(out.get("metadata"), dict):
                out = {**out["metadata"], "output": out.get("output")}
            calls[item["call_id"]]["response"] = out
    for cid in order:
        yield calls[cid]


def cmd_import(args) -> None:
    """Turn an existing transcript into an episode: for sessions that ran without the hooks."""
    path = Path(args.transcript).resolve()
    if not path.is_file():
        _fail(f"no such file: {path}")
    agent = args.agent or "claude"
    sid = "import-" + hashlib.sha1(str(path).encode("utf-8")).hexdigest()[:10]
    d = capture_dir(Path.cwd())
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{sid}.jsonl"
    lines = []
    for c in _transcript_calls(path):
        n = {"agent": agent, "error": "", **c}
        size = len(json.dumps(c, ensure_ascii=False, default=str)[:HOOK_MAX_BYTES * 8].encode("utf-8"))
        lines.append(json.dumps(record(n, size), ensure_ascii=False))
    if not lines:
        _fail("no tool calls found; the file is not a Claude Code or Codex transcript")
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    f.with_suffix(".mark").unlink(missing_ok=True)
    _write_json(d / f"{sid}.meta.json", {"session": sid, "agent": agent, "project": str(Path.cwd()), "transcript": str(path)})
    ep = make_episode(f, f"imported from {path.name}")
    _out({"ok": True, "episode": ep["id"], "tool_calls": ep["count"]})


def cmd_close(args) -> None:
    ep = _load_episode(args.id)
    ep["status"] = "reviewed"
    ep["closed_reason"] = args.reason or "no lesson"
    _write_json(home() / "episodes" / f"{ep['id']}.json", ep)
    _out({"ok": True, "id": ep["id"], "status": "reviewed"})


def _read_only_tool(tool: str) -> bool:
    name = (tool or "").strip().lower()
    return name in READ_ONLY_TOOLS or name.split("__")[-1] in READ_ONLY_TOOLS


def lesson_effects(ep: dict, tool, asked):
    """("real" or "none", note). A tool changes real things unless it is known to only read, and a
    real-effect call in the episode makes it real whatever was asked. Fails closed."""
    recs = _records(ep["capture"], ep.get("start", 0), ep.get("end"))
    if tool:
        needle = tool.lower()  # an MCP tool by name, or a CLI tool run through a shell tool
        mine = [r for r in recs if needle in str(r.get("tool", "")).lower() or needle in str(r.get("target", "")).lower()]
        seen_real = any(r.get("real") for r in mine) or REAL_EFFECT_RE.search(tool)
        if _read_only_tool(tool) and not seen_real and asked != "real":
            return "none", None
        if asked == "none":
            why = "it changed real things in this session" if seen_real else "learn does not know it to be read-only"
            return "real", f"{tool} is treated as real-effect: {why}"
        return "real", None
    if asked == "real" or any(r.get("real") for r in recs):
        note = "the episode ran commands that change real things; the lesson is treated as real-effect" \
            if asked != "real" else None
        return "real", note
    return "none", None


def cmd_lesson(args) -> None:
    """Keep one lesson. The EXPERIENCE.md layout and the rule that thin evidence keeps nothing are
    adapted, with changes, from the second source's `core/library.py` and lesson prompt (Copyright 2026 Google LLC,
    Apache-2.0; ../LICENSES/harness2.txt, ../UPSTREAM.md): `cue` became `situation`, evidence must be a quote
    found in the episode, and low confidence keeps nothing."""
    ep = _load_episode(args.episode)
    problems = []
    if not (args.situation or "").strip() or not (args.lesson or "").strip():
        problems.append("a lesson needs both a situation and the lesson itself")
    if args.confidence == "low":
        problems.append("confidence is low: thin evidence, nothing is kept")
    haystack = _norm(episode_text(ep))
    for ev in args.evidence or []:
        if len(ev.strip()) < EVIDENCE_MIN_CHARS:
            problems.append(f"evidence {ev!r} is too short to stand on (min {EVIDENCE_MIN_CHARS} chars)")
        elif _norm(ev) not in haystack and _norm(redact.redact(ev)) not in haystack:
            problems.append(f"evidence not found word for word in this episode: {ev[:80]!r}")
    if not args.evidence:
        problems.append("no evidence: quote the session word for word with --evidence")
    kind = "lesson"
    if args.repeat:
        seen = repeats(ep.get("project") or Path.cwd()).get(args.repeat, {}).get("count", 0)
        if seen < REPEAT_MIN:
            problems.append(f"failure {args.repeat} was seen {seen} time(s); a repeated mistake needs {REPEAT_MIN}")
        kind = "repeat"
    effects, note = lesson_effects(ep, args.tool, args.effects)
    if problems:
        _fail("lesson not kept", problems=problems)
    lid = _new_id("lesson", args.situation)
    lesson = {"id": lid, "created": _now(), "episode": ep["id"], "kind": kind, "situation": args.situation.strip(),
              "lesson": args.lesson.strip(), "evidence": [redact.redact(e.strip()) for e in args.evidence],
              "confidence": args.confidence, "tool": args.tool, "effects": effects or "none",
              "repeat": args.repeat, "agent": ep.get("agent")}
    d = home() / "lessons" / lid
    _write_json(d / "lesson.json", lesson)
    lines = [f"# {lesson['situation']}", "", f"- episode: `{ep['id']}` ({ep.get('agent')})"]
    if args.tool:
        lines.append(f"- tool: `{args.tool}` (effects: {lesson['effects']})")
    if args.repeat:
        lines.append(f"- repeated failure: `{args.repeat}`")
    lines += ["", "## Transferable lesson", f"- **situation**: {lesson['situation']}", f"- **lesson**: {lesson['lesson']}"]
    lines += [f"- **evidence**: {e}" for e in lesson["evidence"]]
    lines += [f"- **confidence**: {args.confidence}", ""]
    (d / "EXPERIENCE.md").write_text("\n".join(lines), encoding="utf-8")
    ep.setdefault("lessons", []).append(lid)
    ep["status"] = "reviewed"
    _write_json(home() / "episodes" / f"{ep['id']}.json", ep)
    _out({"ok": True, "lesson": lid, "kind": kind, "effects": lesson["effects"], "note": note})


# ---------------------------------------------------------------- proposals

def _proposals() -> list:
    d = home() / "proposals"
    if not d.is_dir():
        return []
    return sorted((p for p in (_read_json(f) for f in d.glob("*/proposal.json")) if isinstance(p, dict)),
                  key=lambda p: p.get("created", ""))


def _load_proposal(pid: str) -> dict:
    p = _read_json(home() / "proposals" / pid / "proposal.json")
    if not isinstance(p, dict):
        _fail(f"proposal not found: {pid}")
    return p


def _save_proposal(p: dict) -> None:
    _write_json(home() / "proposals" / p["id"] / "proposal.json", p)


def publish_dests(args_dest=None) -> list:
    if args_dest:
        return [Path(d) for d in args_dest]
    env = os.environ.get("STATE_OF_THE_ART_LEARN_PUBLISH")
    if env:
        return [Path(d) for d in env.split(os.pathsep) if d.strip()]
    # Claude Code, Codex, Antigravity: each agent's own user-level skills folder
    return [Path.home() / ".claude" / "skills", Path.home() / ".agents" / "skills",
            Path.home() / ".gemini" / "config" / "skills"]


def project_skill_dirs(project=None) -> list:
    """The project's own skill folders: read-only for learn, like every skill someone else wrote."""
    root = Path(project) if project else Path.cwd()
    return [root / ".agents" / "skills", root / ".claude" / "skills"]


def foreign_skill(name: str, dests=None):
    """A skill with this name that someone else owns (no publish marker), or None."""
    for d in publish_dests(dests) + project_skill_dirs():
        p = d / name
        if (p / "SKILL.md").exists() and not (p / MARKER).exists():
            return str(p)
    return None


HASH_KEYS = ("id", "action", "name", "form", "lesson", "effects", "old_body", "new_body", "files", "target",
             "suggestion", "absorbed_into")


def change_hash(p: dict) -> str:
    """The hash of the exact change: recomputed at every gate, so an edited proposal fails them all."""
    blob = json.dumps({k: p.get(k) for k in HASH_KEYS}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:16]


def live_digest(name):
    """Hash of the live learned skill as it is now (SKILL.md and carried files; counters left out), or
    None when there is none. The trial records it, and approval lands only on the same version."""
    if not name:
        return None
    d = skills_dir() / str(name)
    if not d.exists():
        return None
    h = hashlib.sha256()
    for rel, f in sorted(_files_under(d).items()):
        if rel in (".sidecar.json", ".ledger.jsonl"):
            continue
        h.update(rel.encode("utf-8") + b"\0" + _sha_file(f).encode() + b"\0")
    return h.hexdigest()[:16]


def _read_text_any(path_or_dash: str):
    """(text, note). UTF-8 first; a file saved in the system code page (often cp1252 on Windows) is
    read in that code page, with a note saying so."""
    import locale
    try:
        data = sys.stdin.buffer.read() if path_or_dash == "-" else Path(path_or_dash).read_bytes()
    except OSError as e:
        _fail(f"cannot read the proposal: {e}")
    try:
        return data.decode("utf-8-sig"), None
    except UnicodeDecodeError:
        pass
    tried = ["utf8"]
    for enc in (locale.getpreferredencoding(False), "cp1252"):
        key = (enc or "").lower().replace("-", "").replace("_", "")
        if not enc or key in tried:
            continue
        tried.append(key)
        try:
            return data.decode(enc), (f"the proposal file is not UTF-8; it was read as {enc}. "
                                      "Save proposal files as UTF-8.")
        except (UnicodeDecodeError, LookupError):
            continue
    _fail("the proposal file is not UTF-8 and not in the system code page: save it as UTF-8")


def cmd_propose(args) -> None:
    import validate
    raw, enc_note = _read_text_any(args.spec)
    try:
        spec = json.loads(raw)
    except ValueError as e:
        _fail(f"proposal is not JSON: {e}")
    if not isinstance(spec, dict):
        _fail("proposal must be one JSON object")
    action = spec.get("action")
    name = spec.get("name")
    problems = []
    if action not in ("create", "update", "patch", "archive", "suggest"):
        _fail("action must be create, update, patch, archive or suggest")
    model_fam = model_family(spec.get("author_model", ""))
    given_fam = (spec.get("author_family") or "").strip().lower() or None
    if not spec.get("author_model"):
        problems.append("author_model must name the model that wrote this change (e.g. claudeAgent/claude-opus-5-5)")
    elif model_fam and given_fam and given_fam != model_fam:
        problems.append(f"author_family {given_fam!r} does not match author_model ({model_fam})")
    elif not (model_fam or given_fam):
        problems.append("cannot tell the family of author_model: add author_family")
    lesson = None
    if spec.get("lesson"):
        lesson = _read_json(home() / "lessons" / _safe_id(spec["lesson"]) / "lesson.json")
        if not isinstance(lesson, dict):
            problems.append(f"lesson not found: {spec['lesson']}")
            lesson = None
    if action in ("create", "update", "patch") and not lesson:
        problems.append("a change to a learned skill rests on a kept lesson: pass its id in `lesson`")
    reason = (spec.get("reason") or (lesson or {}).get("lesson") or "").strip()
    evidence = spec.get("evidence") or (lesson or {}).get("evidence")
    if not reason or not evidence:
        problems.append("reason and evidence are required")
    form = spec.get("form", "skill")
    if form not in ("skill", "script", "hook"):
        problems.append("form must be skill, script or hook")
    files = spec.get("files") or {}
    old_body = None
    new_body = None
    if action == "suggest":
        if not spec.get("target") or not (spec.get("suggestion") or "").strip():
            problems.append("a suggestion names its target (file or skill) and carries the proposed text or diff")
    elif action == "archive":
        if not own_skill_dir(name or ""):
            problems.append(f"{name!r} is not a live learned skill; only skills learn wrote can be archived")
        if spec.get("absorbed_into") and not own_skill_dir(spec["absorbed_into"]):
            problems.append(f"absorbed_into {spec['absorbed_into']!r} is not a live learned skill")
        if sidecar(name or "").get("pinned"):
            problems.append(f"{name} is pinned")
    else:
        if not isinstance(name, str) or not validate.NAME_RE.match(name):
            _fail("name must be lowercase letters, digits and hyphens", problems=problems)
        live = skills_dir() / name / "SKILL.md"
        if action == "create":
            if (skills_dir() / name).exists():
                problems.append(f"{name} already exists: use update or patch")
            other = foreign_skill(name)
            if other:
                problems.append(f"a skill named {name} already exists and is not ours ({other}); "
                                "learn never rewrites it: choose another name or send a suggestion")
            new_body = spec.get("body") or ""
        else:
            if not own_skill_dir(name):
                problems.append(f"{name!r} is not a live learned skill; files learn did not write only get suggestions")
            else:
                old_body = live.read_text(encoding="utf-8")
                if action == "update":
                    new_body = spec.get("body") or ""
                else:
                    o, nw = spec.get("old_string"), spec.get("new_string")
                    if not isinstance(o, str) or not isinstance(nw, str) or old_body.count(o) != 1:
                        problems.append("patch needs old_string that appears exactly once in the live SKILL.md, and new_string")
                    else:
                        new_body = old_body.replace(o, nw)
        if lesson and lesson.get("tool") and name != f"{_slugify(lesson['tool'])}-learned":
            problems.append(f"a lesson about the tool {lesson['tool']!r} lives in the skill "
                            f"'{_slugify(lesson['tool'])}-learned', beside the tool's own skill, which is never rewritten")
        if lesson and lesson.get("kind") == "repeat" and form == "skill":
            problems.append("this mistake repeats the same way: make it a script (form=script, carried under scripts/) "
                            "or a hook (form=hook, sent as a suggestion), not more text")
        if form == "script" and not any(k.startswith("scripts/") for k in files):
            problems.append("form=script carries the script under scripts/ and points to it from SKILL.md")
        if form == "hook":
            problems.append("a hook changes the plugin's or the user's hook files, which learn does not own: "
                            "send it as action=suggest with the hook entry and its script")
        if new_body is not None:
            problems += validate.check_skill(name, new_body, files, full_body=action != "patch")
    if lesson and lesson.get("kind") == "repeat" and action == "suggest" and form == "skill":
        problems.append("this mistake repeats the same way: suggest a script or hook (form=script or form=hook)")
    if problems:
        _fail("proposal rejected", problems=problems, note=enc_note)
    pid = _new_id("change", f"{action}{name}{spec.get('target')}")
    p = {"id": pid, "created": _now(), "status": "proposed", "action": action, "name": name, "form": form,
         "lesson": (lesson or {}).get("id"), "tool": (lesson or {}).get("tool"),
         "effects": (lesson or {}).get("effects", "none"), "kind": (lesson or {}).get("kind", "lesson"),
         "reason": reason, "evidence": [redact.redact(e) for e in (evidence if isinstance(evidence, list) else [evidence])],
         "author_model": spec.get("author_model"), "author_family": model_fam or given_fam,
         "old_body": old_body, "new_body": new_body, "files": files or None, "target": spec.get("target"),
         "suggestion": spec.get("suggestion"), "absorbed_into": spec.get("absorbed_into")}
    p["hash"] = change_hash(p)
    _save_proposal(p)
    out = {"ok": True, "proposal": pid, "hash": p["hash"], "next": _next_step(p)}
    if enc_note:
        out["note"] = enc_note
    _out(out)


def _next_step(p: dict) -> str:
    if p["action"] == "suggest":
        return "show it to the user (`show`); they apply it by hand or send it to the tool's maintainer"
    if p["action"] == "archive":
        return "show it to the user and `approve` with the hash if they agree (archive is recoverable with `restore`)"
    if not p.get("trial"):
        if p.get("effects") == "real" and not p.get("safety"):
            return ("safety first: this change is about something that changes real things. Name and check a "
                    "disposable sandbox before any run (`safety --sandbox ... --checked ...`), or when none is "
                    "possible, `safety --evidence-only ...` and the user decides on the session evidence")
        if (p.get("safety") or {}).get("evidence_only"):
            return "`trial` (no benchmark: the change is recorded as NOT TESTED)"
        return "trial: run the cases with and without the change, then `trial --benchmark benchmark.json`"
    if not p.get("opinion"):
        return "opinion: ask a reviewer from another model family through orchestrate, then `opinion`"
    return "show the exact change to the user (`show`) and `approve --hash` only after they say yes"


def cmd_show(args) -> None:
    import difflib
    p = _load_proposal(args.id)
    if args.json:
        _out(p)
        return
    w = sys.stdout.write
    w(f"Change {p['id']}  ({p['action']} {p.get('name') or p.get('target')}, form: {p['form']})\n")
    edited = change_hash(p) != p.get("hash")
    w(f"Hash: {p['hash']}   Status: {p['status']}" + ("   EDITED AFTER IT WAS PROPOSED: do not approve" if edited else "") + "\n")
    w(f"Why: {p['reason']}\n")
    for e in p.get("evidence") or []:
        w(f"Evidence: {e}\n")
    if p.get("tool"):
        w(f"Tool: {p['tool']} (effects: {p.get('effects')})\n")
    sf = p.get("safety")
    if sf:
        w("Safety: " + (f"sandbox {sf['sandbox']} (checked: {sf['checked']})" if sf.get("sandbox")
                        else f"no sandbox possible ({sf['evidence_only']})") + "\n")
    t = p.get("trial")
    if t:
        w(f"Trial: {t['verdict']}" + (f" (with {t['with_mean']:.2f} vs without {t['without_mean']:.2f})" if "with_mean" in t else "")
          + (f"; sandbox: {t['sandbox']}" if t.get("sandbox") else "") + "\n")
        if t.get("evidence_only"):
            w(f"NOT TESTED: this tool changes real things and no sandbox was possible ({t['evidence_only']}). "
              "Decide on the session evidence above.\n")
    o = p.get("opinion")
    if o:
        w(f"Opinion: {o['verdict']} by {o['model']} ({o['family']}): {o['notes']}\n")
    w("\n")
    if p["action"] == "suggest":
        w(f"Suggestion for {p['target']} (learn does not change this file):\n\n{p['suggestion']}\n")
        return
    if p["action"] == "archive":
        w(f"Archive {p['name']}" + (f", absorbed into {p['absorbed_into']}" if p.get("absorbed_into") else "") +
          " (moved to the archive, never deleted; `restore` brings it back)\n")
        return
    diff = difflib.unified_diff((p.get("old_body") or "").splitlines(True), (p.get("new_body") or "").splitlines(True),
                                f"{p['name']}/SKILL.md (live)", f"{p['name']}/SKILL.md (proposed)")
    w("".join(diff) + "\n")
    for rel, content in (p.get("files") or {}).items():
        w(f"\n--- {p['name']}/{rel} (proposed, full text) ---\n{content}\n")


def _means(bench: dict, config: str):
    summary = (bench.get("run_summary") or {}).get(config) or {}
    pr = summary.get("pass_rate")
    if isinstance(pr, dict) and isinstance(pr.get("mean"), (int, float)):
        return float(pr["mean"]), None
    rates = [r["result"]["pass_rate"] for r in bench.get("runs") or []
             if r.get("configuration") == config and isinstance((r.get("result") or {}).get("pass_rate"), (int, float))]
    return (sum(rates) / len(rates), len(rates)) if rates else (None, 0)


def _unchanged(p: dict) -> str:
    """The proposal's hash, recomputed; fails when the stored change was edited after `propose`."""
    h = change_hash(p)
    if h != p.get("hash"):
        _fail("this proposal was changed after it was proposed (its hash no longer matches): propose it again")
    return h


_REAL_PLACE = re.compile(r"(?i)(?<![a-z])(prod|production|live|main|master|primary)(?![a-z])")


def cmd_safety(args) -> None:
    """The safety decision for a change about something with real effects, made before any run: a
    disposable sandbox, named and checked, or no run at all (evidence only)."""
    p = _load_proposal(args.id)
    h = _unchanged(p)
    if p["action"] in ("suggest", "archive"):
        _fail(f"{p['action']} proposals are not trialled")
    if p.get("trial"):
        _fail("the trial already ran: the safety decision comes before it. Propose the change again.")
    if bool(args.sandbox) == bool(args.evidence_only):
        _fail("pass exactly one: --sandbox '<where>' with --checked '<how>', or --evidence-only '<why>'")
    if args.evidence_only:
        if p.get("effects") != "real":
            _fail("--evidence-only is only for tools that change real things")
        p["safety"] = {"t": _now(), "epoch": time.time(), "hash": h, "evidence_only": args.evidence_only.strip()}
    else:
        where = args.sandbox.strip()
        if _REAL_PLACE.search(where):
            _fail(f"{where!r} names a real place, not a sandbox: use a disposable machine, container, branch or "
                  "staging copy")
        here = os.path.normcase(str(Path.cwd().resolve()))
        if here in os.path.normcase(where):
            _fail("the sandbox cannot be the user's project folder")
        if len((args.checked or "").strip()) < 15:
            _fail("say how you checked that the sandbox is disposable and cut off from the real system (--checked)")
        p["safety"] = {"t": _now(), "epoch": time.time(), "hash": h, "sandbox": where, "checked": args.checked.strip()}
    _save_proposal(p)
    _out({"ok": True, "proposal": p["id"], "safety": p["safety"], "next": _next_step(p)})


def cmd_trial(args) -> None:
    p = _load_proposal(args.id)
    h = _unchanged(p)
    if p["action"] in ("suggest", "archive"):
        _fail(f"{p['action']} proposals are not trialled; show them to the user")
    if p.get("trial"):
        _fail("this change already has a trial result; a new run is a new proposal")
    safety = p.get("safety") or {}
    if safety and safety.get("hash") != h:
        _fail("the safety decision was made for another version of this change")
    if p.get("effects") == "real" and not safety:
        _fail("this change is about something that changes real things: decide safety first, before any run: "
              "`safety <id> --sandbox '<where>' --checked '<how>'`, or `safety <id> --evidence-only '<why>'`")
    trial = {"t": _now(), "proposal": p["id"], "hash": h, "live": live_digest(p.get("name"))}
    if safety.get("evidence_only"):
        if args.benchmark:
            _fail("the safety decision was evidence only: nothing may run, so there is no benchmark to record")
        trial.update(verdict="untested-real-effects", evidence_only=safety["evidence_only"])
        p["status"] = "tested"
    else:
        if not args.benchmark:
            _fail("pass --benchmark <benchmark.json> from the with/without run")
        bpath = Path(args.benchmark)
        bench = _read_json(bpath)
        if not isinstance(bench, dict):
            _fail(f"cannot read {args.benchmark}")
        meta = bench.get("metadata") or {}
        named = meta.get("skill_name")
        if named != p.get("name"):
            _fail(f"the benchmark is for {named!r}, this change is for {p.get('name')!r}: run the cases for this "
                  "change (benchmark.json metadata.skill_name names the skill)")
        for key, want in (("proposal", p["id"]), ("hash", h)):
            if meta.get(key) is not None and meta.get(key) != want:
                _fail(f"the benchmark's metadata.{key} is {meta.get(key)!r}, not this change's {want!r}")
        if safety.get("sandbox") and bpath.stat().st_mtime < float(safety.get("epoch", 0)) - 1:
            _fail("the benchmark was written before the sandbox was named: run the cases again in the sandbox")
        configs = {r.get("configuration") for r in bench.get("runs") or []} | set((bench.get("run_summary") or {}).keys())
        without = args.without or ("old_skill" if "old_skill" in configs else "without_skill")
        if p["action"] in ("update", "patch") and without != "old_skill":
            _fail("a change to a live learned skill is tried against the live version: the baseline is old_skill")
        w_mean, _ = _means(bench, args.with_config)
        b_mean, _ = _means(bench, without)
        if w_mean is None or b_mean is None:
            _fail(f"benchmark needs runs for both '{args.with_config}' and '{without}'", configurations=sorted(c for c in configs if c))
        wins = w_mean > b_mean  # a tie keeps the version without the change
        trial.update(benchmark=str(bpath.resolve()), benchmark_sha256=_sha_file(bpath), with_config=args.with_config,
                     without_config=without, with_mean=w_mean, without_mean=b_mean, sandbox=safety.get("sandbox"),
                     verdict="change-wins" if wins else ("tie-keeps-without" if w_mean == b_mean else "without-wins"))
        p["status"] = "tested" if wins else "kept-without"
    if (p.get("opinion") or {}).get("verdict") == "object" and p["status"] != "kept-without":
        p["status"] = "objected"
    p["trial"] = trial
    _save_proposal(p)
    _out({"ok": p["status"] != "kept-without", "proposal": p["id"], "trial": trial, "status": p["status"],
          "next": _next_step(p) if p["status"] == "tested" else "the change did not beat the version without it; nothing goes live"})


def reviewer_family(model: str, family=None):
    """(family, problem). The model name decides; --family only names a model the table does not know."""
    by_model = model_family(model)
    given = (family or "").strip().lower() or None
    if by_model and given and given != by_model:
        return None, f"--family {given} conflicts with the model {model!r}, which is {by_model}"
    fam = by_model or given
    if not fam:
        return None, f"cannot tell the family of {model!r}: pass --family"
    return fam, None


def cmd_opinion(args) -> None:
    p = _load_proposal(args.id)
    h = _unchanged(p)
    fam, problem = reviewer_family(args.model, args.family)
    if problem:
        _fail(problem)
    author = model_family(p.get("author_model") or "") or p.get("author_family")
    if fam == author:
        _fail(f"{args.model} is from the same family as the author ({fam}); the opinion must come from another family "
              "(the reviewers role in roles.md, through orchestrate)")
    p["opinion"] = {"t": _now(), "model": args.model, "family": fam, "verdict": args.verdict, "notes": args.notes or "",
                    "hash": h}
    if args.verdict == "object":
        p["status"] = "objected"
    elif p["status"] in ("proposed", "tested"):
        p["status"] = "ready" if (p.get("trial") or p["action"] in ("suggest", "archive")) else p["status"]
    _save_proposal(p)
    _out({"ok": True, "proposal": p["id"], "status": p["status"], "next": _next_step(p)})


# ---------------------------------------------------------------- landing

def _ledger(name_dir: Path, entry: dict) -> None:
    with open(name_dir / ".ledger.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _evidence_file(target: Path, p: dict) -> str:
    text = "\n\n".join(p.get("evidence") or [])
    rel = f"references/evidence-{hashlib.sha256(text.encode('utf-8')).hexdigest()[:8]}.md"
    f = target / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"# Evidence for {p['id']}\n\n{redact.redact(text)}\n", encoding="utf-8")
    return rel


def _rm_own(path: Path) -> None:
    """Remove a folder learn made inside its own home; never through a link."""
    import shutil
    if _linked(path):
        _fail(f"{path} is a link; learn does not write or delete through links")
    if path.exists():
        if _has_link(path):
            _fail(f"{path} holds a link; learn does not write or delete through links")
        shutil.rmtree(path)


def _land(p: dict) -> dict:
    import shutil
    name = p["name"]
    live = skills_dir() / name
    entry = {"t": _now(), "action": p["action"], "proposal": p["id"], "lesson": p.get("lesson"), "reason": p["reason"],
             "trial": (p.get("trial") or {}).get("verdict"), "opinion": p.get("opinion"), "approved_hash": p["hash"]}
    if p["action"] == "archive":
        if not own_skill_dir(name):
            _fail(f"{name} is not a live learned skill that learn wrote; nothing is archived")
        dest = archive_dir() / name
        if dest.exists():
            dest = archive_dir() / f"{name}-{_dt.datetime.now().strftime('%Y%m%d%H%M%S')}"
        entry["evidence"] = _evidence_file(live, p)
        entry["absorbed_into"] = p.get("absorbed_into")
        _ledger(live, entry)
        dest.parent.mkdir(parents=True, exist_ok=True)
        os.replace(live, dest)
        return {"archived": name, "to": str(dest)}
    if p["action"] == "create":
        if live.exists() or _linked(live):
            _fail(f"{name} appeared since the change was proposed; nothing is written")
    elif not own_skill_dir(name):
        _fail(f"{name} is not a live learned skill that learn wrote; nothing is written")
    stage = skills_dir() / f".{name}.staging"
    _rm_own(stage)
    if live.exists():
        before = home() / "proposals" / p["id"] / "before"
        _rm_own(before)
        shutil.copytree(live, before)
        shutil.copytree(live, stage)
    else:
        stage.mkdir(parents=True)
    for rel, content in (p.get("files") or {}).items():
        f = stage / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(content, encoding="utf-8")
    entry["evidence"] = _evidence_file(stage, p)
    (stage / "SKILL.md").write_text(p["new_body"], encoding="utf-8")
    sc = _read_json(stage / ".sidecar.json", {}) or {}
    if p["action"] == "create":
        try:
            anchor = int((home() / "requests").read_text(encoding="utf-8").strip() or 0)
        except (OSError, ValueError):
            anchor = 0
        sc = {"created_by": OWNER, "use": 0, "view": 0, "patch": 0, "anchor": anchor, "pinned": False,
              "tool": p.get("tool"), "created": _now()}
    else:
        sc["patch"] = sc.get("patch", 0) + 1
    _write_json(stage / ".sidecar.json", sc)
    _ledger(stage, entry)
    old = skills_dir() / f".{name}.old"
    _rm_own(old)
    if live.exists():
        os.replace(live, old)
    os.replace(stage, live)
    _rm_own(old)  # the previous version is kept in proposals/<id>/before/
    return {"landed": name}


def cmd_approve(args) -> None:
    p = _load_proposal(args.id)
    h = change_hash(p)
    if h != p.get("hash"):
        _fail("this proposal was changed after it was proposed: its contents no longer match its hash. "
              "Propose it again and ask the user about the new version.")
    if args.hash != h:
        _fail("the hash does not match this change: show the change again and ask the user about this exact version")
    if p["status"] in ("applied", "kept-without", "objected", "suggested"):
        _fail(f"this change is {p['status']}; it cannot be approved")
    if p["action"] in ("create", "update", "patch"):
        t = p.get("trial") or {}
        if t.get("verdict") not in ("change-wins", "untested-real-effects"):
            _fail("no winning trial: run the cases with and without the change first (`trial`)")
        if t.get("proposal") != p["id"] or t.get("hash") != h:
            _fail("the trial result belongs to another change or another version of this one: run the trial again")
        if p.get("effects") == "real":
            sf = p.get("safety") or {}
            if sf.get("hash") != h or not (sf.get("sandbox") or sf.get("evidence_only")):
                _fail("a change about something with real effects needs the safety decision made before its trial")
            if t.get("verdict") == "change-wins" and t.get("sandbox") != sf.get("sandbox"):
                _fail("the trial did not run in the sandbox named before it")
        o = p.get("opinion") or {}
        if o.get("verdict") != "agree":
            _fail("no agreeing opinion from another model family (`opinion`)")
        if o.get("hash") != h:
            _fail("the opinion was given on another version of this change: ask for it again")
        fam, problem = reviewer_family(o.get("model", ""), None if model_family(o.get("model", "")) else o.get("family"))
        author = model_family(p.get("author_model") or "") or p.get("author_family")
        if problem or not fam or fam != o.get("family") or fam == author:
            _fail("the recorded opinion is not from a model of another family than the author's: ask again")
        if live_digest(p.get("name")) != t.get("live"):
            _fail("the live skill changed after the trial ran: propose the change again on the current version")
        if p["action"] in ("update", "patch"):
            live_md = skills_dir() / p["name"] / "SKILL.md"
            if not live_md.is_file() or live_md.read_text(encoding="utf-8") != p.get("old_body"):
                _fail("the live SKILL.md is not the version this change was written against: propose it again")
    p["approved"] = {"t": _now(), "by": "user", "hash": h, "note": args.note}
    result = {}
    if p["action"] == "suggest":
        sug = home() / "proposals" / p["id"] / "suggestion.md"
        sug.write_text(f"# Suggestion for {p['target']}\n\n{p['reason']}\n\n{p['suggestion']}\n", encoding="utf-8")
        result = {"suggestion": str(sug), "note": "learn changes nothing here; apply it by hand or send it to the maintainer"}
        p["status"] = "suggested"
    else:
        result = _land(p)
        p["status"] = "applied"
    _save_proposal(p)
    if p["action"] != "suggest" and not args.no_publish:
        result["published"] = publish(None, dry_run=False)
    _out({"ok": True, "proposal": p["id"], **result})


# ---------------------------------------------------------------- publish, lifecycle, index

def _manifest(target: Path):
    """The files learn copied into a published folder, {rel: sha256}; None when the folder has no marker."""
    m = target / MARKER
    if not m.is_file() or _linked(m):
        return None
    data = _read_json(m, {})
    files = data.get("files") if isinstance(data, dict) else None
    return {k: v for k, v in files.items() if isinstance(k, str) and isinstance(v, str)} if isinstance(files, dict) else {}


def _split_published(target: Path, manifest: dict):
    """(ours, by_hand): files learn copied and nobody changed since, and every other file."""
    ours, by_hand = {}, []
    for rel, f in _files_under(target).items():
        if rel == MARKER:
            continue
        if rel in manifest and _sha_file(f) == manifest[rel]:
            ours[rel] = f
        else:
            by_hand.append(rel)
    return ours, sorted(by_hand)


def _prune_empty(root: Path) -> None:
    for dirpath, dirs, files in sorted(os.walk(root, followlinks=False), key=lambda x: -len(x[0])):
        if Path(dirpath) != root and not os.listdir(dirpath):
            os.rmdir(dirpath)


def _publish_one(src: Path, target: Path, report: dict, dry_run: bool) -> None:
    import shutil
    if _linked(target) or (target.exists() and _has_link(target)):
        report["skipped"].append(f"{target}: a link; learn does not write through links")
        return
    manifest = _manifest(target) if target.exists() else {}
    if manifest is None:
        report["skipped"].append(f"{target}: not ours")
        return
    ours, by_hand = _split_published(target, manifest) if target.exists() else ({}, [])
    source = {rel: f for rel, f in _files_under(src).items() if not any(part.startswith(".") for part in rel.split("/"))}
    if by_hand:
        report["changed_by_hand"].append(f"{target}: " + ", ".join(by_hand) + " (left as they are)")
    report["copied"].append(str(target))
    if dry_run:
        return
    target.mkdir(parents=True, exist_ok=True)
    written = {}
    for rel, f in source.items():
        if rel in by_hand:
            continue  # a person added or changed this file: their version stays
        dest = target / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(f, dest)
        written[rel] = _sha_file(dest)
    for rel, f in ours.items():
        if rel not in source:
            f.unlink()
    _prune_empty(target)
    (target / MARKER).write_text(json.dumps({"source": str(src), "files": written}, indent=1), encoding="utf-8")


def _unpublish_one(target: Path, report: dict, dry_run: bool) -> None:
    """Remove only the files learn copied and nobody changed; keep the rest and report it."""
    if _linked(target) or _has_link(target):
        report["skipped"].append(f"{target}: a link; learn does not delete through links")
        return
    manifest = _manifest(target)
    if manifest is None:
        return
    ours, by_hand = _split_published(target, manifest)
    if by_hand:
        report["changed_by_hand"].append(f"{target}: " + ", ".join(by_hand) + " (left as they are)")
    report["removed"].append(str(target))
    if dry_run:
        return
    for f in ours.values():
        f.unlink()
    (target / MARKER).unlink()
    _prune_empty(target)
    if not any(target.iterdir()):
        target.rmdir()


def publish(dests=None, dry_run=False) -> dict:
    """Copy each live learned skill into the agents' skill folders. A published folder carries a manifest
    of the files learn copied, with their hashes: only those files are ever replaced or removed. A file a
    person added or changed stays, and the folder is reported as changed by hand. A same-name folder
    without the manifest belongs to someone else and is skipped; links are never followed."""
    names = [n for n in live_names() if own_skill_dir(n)]
    report = {"copied": [], "removed": [], "skipped": [], "changed_by_hand": []}
    for d in publish_dests(dests):
        if not d.exists() and not d.parent.exists():
            report["skipped"].append(f"{d}: agent not installed")
            continue
        if _linked(d):
            report["skipped"].append(f"{d}: a link; learn does not write through links")
            continue
        for name in names:
            _publish_one(skills_dir() / name, d / name, report, dry_run)
        if d.is_dir():
            for sub in sorted(d.iterdir()):
                if sub.name not in names and sub.is_dir() and (sub / MARKER).is_file():
                    _unpublish_one(sub, report, dry_run)
    return report


def unpublish(dests=None, dry_run=False) -> dict:
    """Take back every copy learn published, file by file (for the installer's undo)."""
    report = {"copied": [], "removed": [], "skipped": [], "changed_by_hand": []}
    for d in publish_dests(dests):
        if d.is_dir() and not _linked(d):
            for sub in sorted(d.iterdir()):
                if sub.is_dir() and (sub / MARKER).is_file():
                    _unpublish_one(sub, report, dry_run)
    return report


def cmd_publish(args) -> None:
    _out({"ok": True, "dry_run": args.dry_run, **publish(args.dest, args.dry_run)})


def tally_usage() -> dict:
    """Count loads and views of learned skills from the lines captured since the last count. Runs when
    the user runs the skill (status, index, lifecycle), never in the hook."""
    state_file = home() / "usage.json"
    state = _read_json(state_file, {}) or {}
    offsets = state.get("offsets") if isinstance(state.get("offsets"), dict) else {}
    counts = {}
    root = home() / "capture"
    for f in sorted(root.glob("*/*.jsonl")) if root.is_dir() else []:
        key = str(f)
        start = offsets.get(key, 0)
        try:
            with open(f, "rb") as fh:
                end = fh.seek(0, 2)
                if not isinstance(start, int) or not 0 <= start <= end:
                    start = 0
                fh.seek(start)
                data = fh.read(end - start)
        except OSError:
            continue
        done = data.rfind(b"\n") + 1  # a line still being written is counted next time
        offsets[key] = start + done
        for ln in data[:done].splitlines():
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(r, dict):
                continue
            for field, kind in (("skill_load", "use"), ("skill_view", "view")):
                if isinstance(r.get(field), str):
                    counts.setdefault(r[field], {"use": 0, "view": 0})[kind] += 1
    for name, c in counts.items():
        d = own_skill_dir(name)
        if not d:
            continue  # only skills learn wrote are counted; any other sidecar is left alone
        sc = _read_json(d / ".sidecar.json", None)
        if isinstance(sc, dict):
            sc["use"] = int(sc.get("use", 0)) + c["use"]
            sc["view"] = int(sc.get("view", 0)) + c["view"]
            _write_json(d / ".sidecar.json", sc)
    _write_json(state_file, {"offsets": offsets})
    return counts


def lifecycle_candidates(request_count: int, *, maturity=MATURITY, capacity=CAPACITY) -> list:
    """Learned skills to propose for the archive: never used nor viewed after a full probation, then the
    least used once more than `capacity` are in use. Pinned skills are skipped."""
    survivors, archive = [], set()
    for name in live_names():
        sc = sidecar(name)
        if sc.get("created_by") != OWNER or sc.get("pinned"):
            continue
        denom = max(0, request_count - int(sc.get("anchor", 0)))
        if denom < maturity:
            continue  # probation: live, not counted, not archived
        use = int(sc.get("use", 0))
        if use == 0:
            if int(sc.get("view", 0)) == 0:
                archive.add(name)
            continue
        survivors.append((use / denom if denom else 0.0, hashlib.sha256(name.encode()).hexdigest(), name))
    if len(survivors) > capacity:
        survivors.sort()
        archive.update(n for _, _, n in survivors[: len(survivors) - capacity])
    return sorted(archive)


def cmd_lifecycle(args) -> None:
    try:
        req = int((home() / "requests").read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        req = 0
    tally_usage()
    _out({"requests": req, "archive_candidates": lifecycle_candidates(req),
          "next": "propose action=archive for each candidate the user agrees to drop"})


def cmd_restore(args) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,63}", args.name or ""):
        _fail(f"not a learned skill name: {args.name}")
    src = archive_dir() / args.name
    if not src.is_dir():
        _fail(f"not in the archive: {args.name}")
    if _has_link(src) or (_read_json(src / ".sidecar.json", {}) or {}).get("created_by") != OWNER:
        _fail(f"{args.name} in the archive was not written by learn, or holds a link; nothing is restored")
    if (skills_dir() / args.name).exists() or _linked(skills_dir() / args.name):
        _fail(f"a live skill named {args.name} exists")
    os.replace(src, skills_dir() / args.name)
    _ledger(skills_dir() / args.name, {"t": _now(), "action": "restore", "reason": "restored by the user"})
    _out({"ok": True, "restored": args.name, "published": publish(None)})


def cmd_pin(args) -> None:
    d = own_skill_dir(args.name)
    if not d:
        _fail(f"not a learned skill: {args.name}")
    p = d / ".sidecar.json"
    sc = _read_json(p, {})
    sc["pinned"] = not args.unpin
    _write_json(p, sc)
    _out({"ok": True, "name": args.name, "pinned": sc["pinned"]})


def _describe(skill_md: Path):
    import validate
    try:
        fm = validate.frontmatter(skill_md.read_text(encoding="utf-8", errors="replace")) or {}
    except OSError:
        fm = {}
    return fm.get("description", "")[:160]


def cmd_index(args) -> None:
    """Learned skills (writable through proposals) and other skills (read-only: suggestions only): the
    agents' own skill folders and the project's `.agents/skills/` and `.claude/skills/`."""
    tally_usage()
    learned = [{"name": n, "description": _describe(skills_dir() / n / "SKILL.md"), "tool": sidecar(n).get("tool"),
                "use": sidecar(n).get("use", 0), "pinned": sidecar(n).get("pinned", False)} for n in live_names()]
    others, seen = [], set()
    places = [(d, "user") for d in publish_dests(args.dest)] + [(d, "project") for d in project_skill_dirs()]
    places += [(Path(x), "also") for x in args.also or []]
    for d, scope in places:
        if d.is_dir():
            for sub in sorted(d.iterdir()):
                key = os.path.normcase(str(sub.resolve()))
                if key in seen or not (sub / "SKILL.md").is_file() or (sub / MARKER).exists():
                    continue
                seen.add(key)
                others.append({"name": sub.name, "path": str(sub), "scope": scope,
                               "description": _describe(sub / "SKILL.md")})
    archived = sorted(p.name for p in archive_dir().iterdir()) if archive_dir().is_dir() else []
    _out({"learned": learned, "read_only": others, "archived": archived})


def cmd_status(args) -> None:
    tally_usage()
    here = capture_dir(Path.cwd())
    unflushed = []
    for f in sorted(here.glob("*.jsonl")) if here.is_dir() else []:
        c = _unreviewed(f)[0]
        if c:
            unflushed.append({"session": f.stem, "tool_calls_since_review": c})
    try:
        req = int((home() / "requests").read_text(encoding="utf-8").strip() or 0)
    except (OSError, ValueError):
        req = 0
    _out({"home": str(home()),
          "pending_episodes": [{k: e.get(k) for k in ("id", "agent", "count", "reason", "created")}
                               for e in _episodes() if e.get("status") == "pending"],
          "this_project_unreviewed": unflushed,
          "proposals": [{k: p.get(k) for k in ("id", "action", "name", "target", "status")}
                        for p in _proposals() if p.get("status") not in ("applied", "suggested", "kept-without")],
          "learned_skills": live_names(),
          "archive_candidates": lifecycle_candidates(req)})


def cmd_session_note(args) -> None:
    note = session_start_note()
    if note:
        sys.stdout.write(note + "\n")


# ---------------------------------------------------------------- cli

def main(argv=None) -> None:
    import argparse
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(prog="learn.py", description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("hook", help="hook entry point (PostToolUse, PostToolUseFailure, Stop, SessionEnd); silent")
    s.set_defaults(fn=cmd_hook)
    s = sub.add_parser("status", help="what waits: episodes, proposals, archive candidates")
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("session-note", help="one line for session start, or nothing")
    s.set_defaults(fn=cmd_session_note)

    s = sub.add_parser("episode", help="show an episode: tools used, failures, repeated failures")
    s.add_argument("id", nargs="?")
    s.add_argument("--latest", action="store_true", help="this project's newest session, up to now")
    s.add_argument("--records", action="store_true", help="list every captured tool call")
    s.add_argument("--window", action="store_true", help="add the redacted tail of the transcript")
    s.set_defaults(fn=cmd_episode)
    s = sub.add_parser("import", help="make an episode from a Claude Code or Codex transcript (sessions without hooks)")
    s.add_argument("transcript")
    s.add_argument("--agent", choices=["claude", "codex", "antigravity"])
    s.set_defaults(fn=cmd_import)
    s = sub.add_parser("close", help="mark an episode reviewed without a lesson")
    s.add_argument("id")
    s.add_argument("--reason")
    s.set_defaults(fn=cmd_close)

    s = sub.add_parser("lesson", help="keep a lesson (situation, lesson, evidence); thin evidence keeps nothing")
    s.add_argument("episode")
    s.add_argument("--situation", required=True, help="the shape of situation it applies to")
    s.add_argument("--lesson", required=True, help="what to do, stated so it can be checked")
    s.add_argument("--evidence", action="append", help="a word-for-word quote from the episode (repeatable)")
    s.add_argument("--confidence", choices=["high", "medium", "low"], required=True)
    s.add_argument("--tool", help="the tool the lesson is about (MCP server or CLI)")
    s.add_argument("--effects", choices=["none", "real"], help="real = the tool changes real things (deploy, database, desktop)")
    s.add_argument("--repeat", help="the failure signature this lesson fixes (from `episode`)")
    s.set_defaults(fn=cmd_lesson)

    s = sub.add_parser("propose", help="stage a change from a JSON spec (file or - for stdin)")
    s.add_argument("spec")
    s.set_defaults(fn=cmd_propose)
    s = sub.add_parser("show", help="print the exact change, its hash and its gates")
    s.add_argument("id")
    s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_show)
    s = sub.add_parser("safety", help="before any run of a real-effect change: name and check a sandbox, or evidence only")
    s.add_argument("id")
    s.add_argument("--sandbox", help="the disposable place the cases will run in")
    s.add_argument("--checked", help="how you confirmed it is disposable and cut off from the real system")
    s.add_argument("--evidence-only", help="why no sandbox is possible; nothing runs and the user decides")
    s.set_defaults(fn=cmd_safety)
    s = sub.add_parser("trial", help="record the with/without result; a tie keeps the version without the change")
    s.add_argument("id")
    s.add_argument("--benchmark", help="benchmark.json from the with/without run")
    s.add_argument("--with", dest="with_config", default="with_skill")
    s.add_argument("--without", help="baseline configuration (default: old_skill if present, else without_skill)")
    s.set_defaults(fn=cmd_trial)
    s = sub.add_parser("opinion", help="record the opinion of a model from another family")
    s.add_argument("id")
    s.add_argument("--model", required=True, help="provider/model that gave the opinion")
    s.add_argument("--family", help="its family, when the name does not tell")
    s.add_argument("--verdict", choices=["agree", "object"], required=True)
    s.add_argument("--notes")
    s.set_defaults(fn=cmd_opinion)
    s = sub.add_parser("approve", help="land the change the user approved (by its hash) and publish it")
    s.add_argument("id")
    s.add_argument("--hash", required=True)
    s.add_argument("--note", help="the user's answer, as they gave it")
    s.add_argument("--no-publish", action="store_true")
    s.set_defaults(fn=cmd_approve)

    s = sub.add_parser("publish", help="copy learned skills into the agents' skill folders")
    s.add_argument("--dest", action="append")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_publish)
    s = sub.add_parser("index", help="learned skills and the read-only skills around them")
    s.add_argument("--dest", action="append")
    s.add_argument("--also", action="append", help="another skills folder to list as read-only")
    s.set_defaults(fn=cmd_index)
    s = sub.add_parser("lifecycle", help="learned skills to propose for the archive")
    s.set_defaults(fn=cmd_lifecycle)
    s = sub.add_parser("restore", help="bring an archived learned skill back")
    s.add_argument("name")
    s.set_defaults(fn=cmd_restore)
    s = sub.add_parser("pin", help="keep a learned skill out of the archive")
    s.add_argument("name")
    s.add_argument("--unpin", action="store_true")
    s.set_defaults(fn=cmd_pin)

    args = p.parse_args(argv)
    args.fn(args)


if __name__ == "__main__":
    if sys.argv[1:2] == ["hook"]:  # fast path: hooks run on every tool call
        cmd_hook(None)
    else:
        main()
