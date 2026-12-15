#!/usr/bin/env python3
"""review.py: the mechanical parts of a State of the Art review.

The agent reads, judges and writes; this script keeps the rules it must not
bend: which reviewers count as another model family than the author, the
merge of reviewer returns, the round rules for plans and documents, and the
verdict, including BLOCKED when no reviewer from another family completed.

Commands (all print JSON):
    preflight --author <model> [--author ...] [--host-model <model>]
              [--reviewers "<p>/<m>, ..."] [--roles PATH]
    start     --kind code|document --target <what> --author <model> [...] [--report-only]
              (opens the run even when preflight is blocked; the verdict is then BLOCKED)
    record    --reviewer <name> --target <provider>/<model> (--file F | --stdin | --not-run REASON)
              (only a target the preflight listed; anything else is recorded as rejected)
    merge     [--repo PATH]   (a second merge of the same round changes nothing)
    resolve   --finding <key> --as fix|contest|escalate|decline [--same-as <key>] [--churn] [--note TEXT]
    next
    verdict

Working files live outside the project, under $STATE_OF_THE_ART_HOME (default
~/.state-of-the-art) in reviews/<project-key>/<run-id>/, with the same project
key the research piece uses. `start` marks its run active for the project, so
later commands need no --run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
import findings_mechanics as fm  # noqa: E402

MAX_ROUNDS = 5
CLEAN_ROUNDS_NEEDED = 2
BLOCKING = ("P0", "P1", "P2")  # a clean round has none of these left unsettled
SETTLED = ("contest", "escalate", "decline")
RESOLUTIONS = ("fix",) + SETTLED

# Model family by model name first; the provider instance name only when the
# model name says nothing (an instance like "antigravity" can serve several).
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
NATIVE = "native"  # provider name for the session's own model through its subagent tool
PROVIDER_FAMILIES = (
    ("anthropic", r"^claude"),
    ("openai", r"^(codex|openai)"),
)


# --- paths -----------------------------------------------------------------

def _state_home() -> Path:
    env = os.environ.get("STATE_OF_THE_ART_HOME") or os.environ.get("PRIOR_ART_HOME")
    return Path(env) if env else Path.home() / ".state-of-the-art"


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-") or "project"


def project_key(project: Path) -> str:
    """Same key scheme as the research piece's pa.py (_default_root)."""
    resolved = os.path.normcase(str(Path(project).resolve()))
    return f"{_slugify(Path(resolved).name)[:40]}-{hashlib.sha1(resolved.encode('utf-8')).hexdigest()[:8]}"


def reviews_root(project: Path) -> Path:
    return _state_home() / "reviews" / project_key(project)


# orchestrate's sample roles.md, used for a role the user's file leaves out.
ROLES_SAMPLE = Path(__file__).resolve().parents[2] / "orchestrate" / "roles.md"


def roles_path() -> Path:
    xdg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg) if xdg else Path.home() / ".config"
    return base / "state-of-the-art" / "roles.md"


# --- roles and families ----------------------------------------------------

def family_of(model: str, provider: str = "", options: Optional[dict] = None) -> str:
    if options and options.get("family"):
        return options["family"].strip().lower()
    m = (model or "").lower()
    for name, pattern in FAMILIES:
        if re.search(pattern, m):
            return name
    p = (provider or "").lower()
    for name, pattern in PROVIDER_FAMILIES:
        if re.search(pattern, p):
            return name
    return "unknown"


def parse_target(text: str) -> Optional[dict]:
    parts = text.strip().strip("`").split()
    if not parts or "/" not in parts[0]:
        return None
    provider, model = parts[0].split("/", 1)
    if not provider or not model:
        return None
    options = {}
    for opt in parts[1:]:
        if "=" in opt:
            k, v = opt.split("=", 1)
            options[k.strip()] = v.strip()
    return {"target": f"{provider}/{model}", "provider": provider, "model": model,
            "options": options, "family": family_of(model, provider, options)}


def parse_targets(text: str) -> list[dict]:
    return [t for t in (parse_target(x) for x in text.split(",")) if t]


def read_role(path: Path, role: str) -> Optional[str]:
    """The targets text of one role in roles.md, or None when the role is absent."""
    if not path.is_file():
        return None
    raw_bytes = path.read_bytes()
    # Same decoding as orchestrate's roles.py: PowerShell 5.1 writes UTF-16; strip a UTF-8 BOM.
    if raw_bytes[:2] in (b"\xff\xfe", b"\xfe\xff"):
        text = raw_bytes.decode("utf-16")
    else:
        text = raw_bytes.decode("utf-8-sig")
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith(("#", "<!--", ">")):
            continue
        line = re.sub(r"^[-*]\s+", "", line).replace("`", "").replace("**", "")
        if ":" not in line:
            continue
        name, rest = line.split(":", 1)
        if name.strip().lower() == role:
            return rest.strip()
    return None


def preflight(authors: list[str], reviewers_text: Optional[str] = None,
              roles: Optional[Path] = None, host_model: Optional[str] = None) -> dict:
    """Which reviewer targets this run may use, and whether one of them is from
    another model family than every author. `host_model` is the model this session
    runs on: its native subagents become the target `native/<model>`. A target not
    listed here is rejected at `record`, so no reviewer is moved elsewhere silently."""
    author_families = sorted({family_of(a) for a in authors if a.strip()})
    source = "argument"
    no_role = None
    if reviewers_text is None:
        path = roles or roles_path()
        reviewers_text = read_role(path, "reviewers")
        source = str(path)
        if reviewers_text is None and roles is None and ROLES_SAMPLE.exists():
            # Same rule as orchestrate: a role with no line in the user's roles.md (or no
            # roles.md at all) uses the line in the sample shipped with orchestrate.
            reviewers_text = read_role(ROLES_SAMPLE, "reviewers")
            source = f"sample ({ROLES_SAMPLE})"
        if reviewers_text is None:
            no_role = path
    targets = parse_targets(reviewers_text or "")
    if host_model and host_model.strip():
        own = parse_target(f"{NATIVE}/{host_model.strip()}")
        if own and own["target"] not in {t["target"] for t in targets}:
            own["native"] = True
            targets.append(own)
    for t in targets:
        t["cross_family"] = t["family"] != "unknown" and t["family"] not in author_families
    out = {"author_families": author_families, "reviewers": targets, "source": source}
    if "unknown" in author_families:
        out["warning"] = ("an author model's family is unknown; reviewers count as another "
                          "family only when the family is known and differs")
    if any(t["cross_family"] for t in targets):
        out["status"] = "ok"
    elif no_role is not None:
        out.update(status="blocked",
                   reason=f"no `reviewers` role in {no_role}; add a line such as "
                          "`reviewers: <providerInstance>/<model>` naming a model from another "
                          "family than " + (", ".join(author_families) or "the author"))
    else:
        named = ", ".join(f"{t['target']} ({t['family']})" for t in targets) or "none"
        out.update(status="blocked",
                   reason=f"no reviewer from another model family than the author "
                          f"({', '.join(author_families) or 'unknown'}); reviewers: {named}")
    return out


# --- run state -------------------------------------------------------------

def _load(run: Path) -> dict:
    return json.loads((run / "state.json").read_text(encoding="utf-8"))


def _save(run: Path, state: dict) -> None:
    tmp = run / "state.json.tmp"
    tmp.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(run / "state.json")


def _run_dir(args) -> Path:
    if getattr(args, "run", None):
        run = Path(args.run)
    else:
        active = reviews_root(Path.cwd()) / ".active"
        if not active.exists():
            sys.exit("no active review: pass --run or run `start` first")
        run = reviews_root(Path.cwd()) / active.read_text(encoding="utf-8").strip()
    if not (run / "state.json").exists():
        sys.exit(f"not a review run: {run}")
    return run


def _round(state: dict) -> dict:
    return state["rounds"][-1]


def _emit(obj: dict, code: int = 0) -> int:
    print(json.dumps(obj, indent=2, ensure_ascii=False))
    return code


def _return_path(run: Path, n: int, reviewer: str) -> Path:
    """Short on purpose: Windows refuses paths over 260 characters, and the state
    home plus a long reviewer name can pass that."""
    digest = hashlib.sha1(reviewer.encode("utf-8")).hexdigest()[:6]
    return run / f"round-{n}" / f"{_slugify(reviewer)[:16]}-{digest}.json"


def _parse_return(text: str) -> Any:
    text = text.strip()
    fence = re.match(r"^```[a-zA-Z]*\s*\n(.*)\n```\s*$", text, re.S)
    if fence:
        text = fence.group(1)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            return json.loads(text[start:end + 1])
        raise


# --- commands --------------------------------------------------------------

def cmd_preflight(args) -> int:
    res = preflight(args.author, args.reviewers, Path(args.roles) if args.roles else None,
                    args.host_model)
    return _emit(res, 0 if res["status"] == "ok" else 3)


def cmd_start(args) -> int:
    res = preflight(args.author, args.reviewers, Path(args.roles) if args.roles else None,
                    args.host_model)
    # A blocked preflight still opens the run: same-family fresh reviewers can still
    # find problems, but no verdict other than BLOCKED is possible.
    root = reviews_root(Path.cwd())
    run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + os.urandom(3).hex()
    run = root / run_id
    run.mkdir(parents=True)
    state = {"kind": args.kind, "target": args.target, "authors": args.author,
             "author_families": res["author_families"], "reviewers": res["reviewers"],
             "preflight": res["status"],
             "report_only": bool(args.report_only), "project": str(Path.cwd().resolve()),
             "started": time.strftime("%Y-%m-%dT%H:%M:%S"), "rounds": [_new_round(1)]}
    _save(run, state)
    (root / ".active").write_text(run_id, encoding="utf-8")
    out = {"status": res["status"], "run": str(run), "round": 1, "preflight": res}
    if res["status"] != "ok":
        out["verdict_will_be"] = "BLOCKED"
        out["reason"] = res["reason"]
    return _emit(out)


def _new_round(n: int) -> dict:
    return {"n": n, "records": [], "findings": [], "merged": False}


def _configured(state: dict, target: str) -> Optional[dict]:
    """The preflight's entry for this target (its family, with any family= option),
    or None when the run never listed it."""
    t = parse_target(target)
    if not t:
        return None
    return next((r for r in state["reviewers"] if r["target"] == t["target"]), None)


def _model_agrees(reported: str, conf: dict) -> bool:
    """A reported model agrees with its target when its family is the target's, or,
    when the name says no family, when it names the target's model."""
    fam = family_of(reported)
    if fam != "unknown":
        return fam == conf["family"]
    return conf["model"].lower() in reported.lower()


def _check_return(text: str, reviewer: str) -> tuple[Optional[dict], Optional[str]]:
    """The parsed return, or the reason it cannot be used. The whole return is
    checked before the reviewer counts as completed: a reviewer whose return is
    broken did not review, so it can never make a round clean."""
    try:
        data = _parse_return(text)
    except (json.JSONDecodeError, ValueError) as e:
        return None, f"return is not JSON: {e}"
    if isinstance(data, dict):
        data["reviewer"] = reviewer
    problems = fm.return_problems(data)
    if problems:
        more = f" (and {len(problems) - 3} more)" if len(problems) > 3 else ""
        return None, "return does not match the findings schema: " + "; ".join(problems[:3]) + more
    return data, None


def _put(rnd: dict, rec: dict) -> None:
    rnd["records"] = [r for r in rnd["records"] if r["reviewer"] != rec["reviewer"]] + [rec]


def cmd_record(args) -> int:
    run = _run_dir(args)
    state = _load(run)
    rnd = _round(state)
    if rnd["merged"]:
        sys.exit("this round is already merged; run `next` to open the next round")
    conf = _configured(state, args.target)
    rec = {"reviewer": args.reviewer, "target": args.target,
           "family": conf["family"] if conf else family_of(args.target.split("/", 1)[-1]),
           "cross_family": False}
    code = 0
    if conf is None:
        listed = ", ".join(r["target"] for r in state["reviewers"]) or "none"
        rec.update(status="rejected",
                   reason=f"{args.target} is not a reviewer target of this run (listed: {listed}); "
                          "a reviewer sent to another model does not count. Ask the user, then "
                          "start again with --reviewers naming the model they chose")
        code = 2
    elif args.not_run:
        rec.update(status="not_run", reason=args.not_run)
    else:
        text = Path(args.file).read_text(encoding="utf-8") if args.file else sys.stdin.read()
        data, problem = _check_return(text, args.reviewer)
        if problem:
            rec.update(status="failed", reason=problem,
                       next="retry once with a fresh reviewer on the same target; if that fails "
                            "too, record it with --not-run")
            code = 1
        else:
            cross = conf["cross_family"] and args.reviewer != fm.HOST
            reported = str(data.get("model") or "").strip()
            rec["model_reported"] = reported
            if reported and not _model_agrees(reported, conf):
                cross = False
                rec["identity"] = "mismatch"
                rec["warning"] = (f"the reviewer says it ran on {reported} "
                                  f"({family_of(reported)}), not {args.target} ({conf['family']}); "
                                  "it does not count as another model family. Find out which "
                                  "model ran before you trust it")
            rec["cross_family"] = cross
            if data.get("paraphrase"):
                rec["paraphrase"] = data["paraphrase"]
            # Mark the reviewer failed first, so a crash while saving leaves a visible
            # failure instead of a reviewer that silently never existed.
            _put(rnd, dict(rec, status="failed", reason="record did not finish saving the return"))
            _save(run, state)
            path = _return_path(run, rnd["n"], args.reviewer)
            try:
                path.parent.mkdir(exist_ok=True)
                path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
            except OSError as e:
                rec.update(status="failed", reason=f"the return could not be saved: {e}",
                           cross_family=False)
                code = 1
            else:
                rec.update(status="completed", file=str(path))
    _put(rnd, rec)
    _save(run, state)
    return _emit({k: v for k, v in rec.items() if k != "file"}, code)


def cmd_merge(args) -> int:
    run = _run_dir(args)
    state = _load(run)
    rnd = _round(state)
    if rnd["merged"]:
        # Merging twice must not wipe the resolutions recorded since the first merge.
        res = dict(rnd.get("merge_summary") or {})
        res.update(findings=rnd["findings"], already_merged=True, round=rnd["n"],
                   coverage=_coverage(rnd))
        return _emit(res)
    returns, cross = [], set()
    for r in rnd["records"]:
        if r["status"] != "completed":
            continue
        try:
            data = json.loads(Path(r["file"]).read_text(encoding="utf-8"))
        except (OSError, KeyError, ValueError) as e:
            r.update(status="failed", reason=f"its saved return could not be read: {e}")
            continue
        returns.append(data)
        if r["cross_family"]:
            cross.add(r["reviewer"])
    repo = Path(args.repo) if args.repo else None
    res = fm.merge(returns, lambda name: name in cross, repo)
    for f in res["findings"]:
        f["key"] = f"r{rnd['n']}-{f['#']}"
        f.setdefault("resolution", None)
    rnd["findings"] = res["findings"]
    rnd["merge_summary"] = {k: v for k, v in res.items() if k != "findings"}
    rnd["merged"] = True
    _save(run, state)
    res["round"] = rnd["n"]
    res["coverage"] = _coverage(rnd)
    return _emit(res)


def _coverage(rnd: dict) -> dict:
    recs = rnd["records"]
    return {
        "reviewers": [{k: r.get(k) for k in ("reviewer", "target", "family", "cross_family",
                                              "status", "reason", "model_reported", "identity")
                       if r.get(k) is not None}
                      for r in recs],
        "cross_family_completed": any(r["cross_family"] and r["status"] == "completed" for r in recs),
        "not_run": [r["reviewer"] for r in recs if r["status"] != "completed"],
    }


def _all_findings(state: dict) -> dict:
    return {f["key"]: f for rnd in state["rounds"] for f in rnd["findings"]}


def cmd_resolve(args) -> int:
    run = _run_dir(args)
    state = _load(run)
    allf = _all_findings(state)
    f = allf.get(args.finding)
    if f is None:
        sys.exit(f"no finding {args.finding}; keys look like r1-3")
    if args.same_as and args.same_as not in allf:
        sys.exit(f"no earlier finding {args.same_as}")
    f["resolution"] = args.as_
    if args.same_as:
        f["same_as"] = args.same_as
    if args.churn:
        f["churn"] = True
    if args.note:
        f["note"] = args.note
    _save(run, state)
    return _emit({"key": f["key"], "resolution": f["resolution"],
                  "same_as": f.get("same_as"), "churn": bool(f.get("churn"))})


def _settled_keys(state: dict, upto: int) -> set:
    """Keys settled (contested, escalated or declined) in rounds before `upto`."""
    keys = set()
    for rnd in state["rounds"]:
        if rnd["n"] >= upto:
            break
        for f in rnd["findings"]:
            if f.get("resolution") in SETTLED:
                keys.add(f["key"])
                if f.get("same_as"):
                    keys.add(f["same_as"])
    return keys


def round_clean(state: dict, rnd: dict) -> tuple[bool, list[str]]:
    """Decided from the review results, before that round's fixes."""
    why = []
    if not rnd["merged"]:
        return False, ["round not merged yet"]
    cov = _coverage(rnd)
    if not cov["cross_family_completed"]:
        why.append("no reviewer from another model family completed")
    if cov["not_run"]:
        why.append("not run, failed or rejected: " + ", ".join(cov["not_run"]))
    settled = _settled_keys(state, rnd["n"])
    open_blocking = [f["key"] for f in rnd["findings"]
                     if f["severity"] in BLOCKING and f.get("same_as") not in settled]
    if open_blocking:
        why.append("open P0-P2 findings: " + ", ".join(open_blocking))
    return not why, why


def status(state: dict) -> dict:
    results = [round_clean(state, r) for r in state["rounds"] if r["merged"]]
    consecutive = 0
    for clean, _ in reversed(results):
        if not clean:
            break
        consecutive += 1
    rnd = _round(state)
    clean, why = round_clean(state, rnd)
    unresolved = [f["key"] for f in rnd["findings"] if f.get("resolution") is None]
    churn = [f["key"] for f in rnd["findings"] if f.get("churn")]
    if not rnd["merged"]:
        decision = "review"
    elif not _coverage(rnd)["cross_family_completed"]:
        decision = "blocked"
    elif state["kind"] == "code":
        decision = "done"
    elif consecutive >= CLEAN_ROUNDS_NEEDED:
        decision = "converged"
    elif churn:
        decision = "churn"
    elif rnd["n"] >= MAX_ROUNDS:
        decision = "cap"
    elif state.get("report_only") and not clean:
        decision = "stop"
    elif not clean and unresolved:
        decision = "resolve"
    else:
        decision = "continue"
    return {"round": rnd["n"], "clean": clean, "why_not_clean": why,
            "consecutive_clean": consecutive, "unresolved": unresolved,
            "churn": churn, "decision": decision}


def cmd_next(args) -> int:
    run = _run_dir(args)
    state = _load(run)
    st = status(state)
    if st["decision"] == "continue":
        state["rounds"].append(_new_round(st["round"] + 1))
        _save(run, state)
        st["opened_round"] = st["round"] + 1
    return _emit(st)


def verdict(state: dict) -> dict:
    st = status(state)
    rnd = _round(state)
    cov = _coverage(rnd) if rnd["merged"] else {"cross_family_completed": False}
    findings = rnd["findings"]
    if not cov["cross_family_completed"]:
        v, why = "BLOCKED", "no reviewer from another model family than the author completed"
    elif state["kind"] == "document":
        if st["decision"] == "converged":
            escalated = [f["key"] for r in state["rounds"] for f in r["findings"]
                         if f.get("resolution") == "escalate"]
            v = "Ready with fixes" if escalated else "Ready"
            why = f"two consecutive clean rounds after {st['round']} rounds"
            if escalated:
                why += "; escalated to the user: " + ", ".join(escalated)
        else:
            v = "Not ready"
            why = {"cap": f"round cap ({MAX_ROUNDS}) reached without two clean rounds",
                   "churn": "fixes are churning: a new finding sits where a fix was applied",
                   "stop": "report-only review and this round is not clean",
                   }.get(st["decision"], "not converged: " + "; ".join(st["why_not_clean"]))
    else:
        actionable = [f for f in findings
                      if f["autofix_class"] != "advisory" and f.get("resolution") != "contest"]
        if any(f["severity"] in ("P0", "P1") for f in actionable):
            v, why = "Not ready", "P0 or P1 findings"
        elif actionable:
            v, why = "Ready with fixes", "only P2 or P3 findings"
        else:
            v, why = "Ready", "no actionable findings"
        if cov.get("not_run"):
            why += "; not run, failed or rejected: " + ", ".join(cov["not_run"])
    return {"verdict": v, "why": why, "rounds": st["round"], "status": st,
            "reviewers": cov.get("reviewers", []), "authors": state["authors"],
            "author_families": state["author_families"]}


def cmd_verdict(args) -> int:
    run = _run_dir(args)
    state = _load(run)
    res = verdict(state)
    state["verdict"] = res["verdict"]
    _save(run, state)
    active = run.parent / ".active"
    if active.exists() and active.read_text(encoding="utf-8").strip() == run.name:
        active.unlink()
    return _emit(res)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    def runarg(s):
        s.add_argument("--run", help="run dir (default: the active review for this project)")

    s = sub.add_parser("preflight", help="check that a reviewer from another model family is set")
    s.add_argument("--author", action="append", required=True,
                   help="a model that wrote the change (repeatable); your own model when "
                        "a person wrote it or the author is unknown")
    s.add_argument("--host-model", help="the model this session runs on; its native subagents "
                                        "become the reviewer target native/<model>")
    s.add_argument("--reviewers", help="override the `reviewers` role: '<provider>/<model>, ...'")
    s.add_argument("--roles", help="roles.md path (default: ~/.config/state-of-the-art/roles.md)")
    s.set_defaults(fn=cmd_preflight)

    s = sub.add_parser("start", help="preflight, then open a review run")
    s.add_argument("--kind", choices=("code", "document"), required=True)
    s.add_argument("--target", required=True, help="diff range, PR, or document path and section")
    s.add_argument("--author", action="append", required=True)
    s.add_argument("--host-model")
    s.add_argument("--reviewers")
    s.add_argument("--roles")
    s.add_argument("--report-only", action="store_true",
                   help="document review without permission to edit: stop at the first unclean round")
    s.set_defaults(fn=cmd_start)

    s = sub.add_parser("record", help="save one reviewer's return for the current round")
    runarg(s)
    s.add_argument("--reviewer", required=True, help="persona name, or `host` for your own read")
    s.add_argument("--target", required=True, help="<provider>/<model> the reviewer was sent to, as the preflight listed it "
                        "(native/<model> for your own subagents and the host read)")
    g = s.add_mutually_exclusive_group(required=True)
    g.add_argument("--file")
    g.add_argument("--stdin", action="store_true")
    g.add_argument("--not-run", metavar="REASON")
    s.set_defaults(fn=cmd_record)

    s = sub.add_parser("merge", help="merge the current round's returns")
    runarg(s)
    s.add_argument("--repo", help="reviewed tree, to check quoted lines (omit for remote scope)")
    s.set_defaults(fn=cmd_merge)

    s = sub.add_parser("resolve", help="record how a finding was handled (contest = disproved)")
    runarg(s)
    s.add_argument("--finding", required=True)
    s.add_argument("--as", dest="as_", choices=RESOLUTIONS, required=True)
    s.add_argument("--same-as", help="key of an earlier finding this one repeats")
    s.add_argument("--churn", action="store_true",
                   help="this finding sits where a fix was applied, and reverting that fix resolves it")
    s.add_argument("--note")
    s.set_defaults(fn=cmd_resolve)

    s = sub.add_parser("next", help="decide: continue, converged, cap, churn, stop or blocked")
    runarg(s)
    s.set_defaults(fn=cmd_next)

    s = sub.add_parser("verdict", help="final verdict, BLOCKED without another model family")
    runarg(s)
    s.set_defaults(fn=cmd_verdict)

    # Always UTF-8: a Windows pipe defaults to the locale code page, and an OS error
    # message in another language would otherwise break the JSON a caller reads.
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    raise SystemExit(main())
