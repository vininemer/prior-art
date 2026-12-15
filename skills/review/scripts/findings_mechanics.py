#!/usr/bin/env python3
"""Deterministic merge of reviewer returns: validation, exact dedup, gates, numbering.

Adapted from the base review skill's findings mechanics script (MIT; see
UPSTREAM.md). Our changes: every finding needs a concrete `failure_case`
(no case, no finding); a quoted `first_evidence` that is not at the cited place
demotes the finding; corroboration counts only when a reviewer from another model
family than the author agrees; the host's own read is never independent; an
advisory duplicate never makes a finding that needs action advisory;
`return_problems` checks a whole return before review.py counts its reviewer;
the module is imported by review.py instead of reading stdin.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

SEVERITIES = ("P0", "P1", "P2", "P3")
CONFIDENCES = (0, 25, 50, 75, 100)
AUTOFIX_CLASSES = ("gated_auto", "manual", "advisory")
OWNERS = ("downstream-resolver", "human", "release")
HOST = "host"  # the reviewing session's own read: attributed, never independent
REQUIRED_TOP = {
    "reviewer": str,
    "findings": list,
    "residual_risks": list,
    "testing_gaps": list,
}
REQUIRED_FINDING = {
    "title": str,
    "severity": str,
    "file": str,
    "line": (int, str),
    "confidence": int,
    "autofix_class": str,
    "owner": str,
    "requires_verification": bool,
    "pre_existing": bool,
}


def valid_return(value: Any) -> bool:
    return isinstance(value, dict) and all(
        isinstance(value.get(key), expected) for key, expected in REQUIRED_TOP.items()
    )


def nonempty_string(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def backfill(finding: Any) -> tuple[Any, bool]:
    """A copy of the finding with `first_evidence` taken from `evidence[0]` when it
    is missing. Returns the copy and whether it was filled in."""
    if not isinstance(finding, dict):
        return finding, False
    finding = dict(finding)
    evidence = finding.get("evidence")
    if (
        not nonempty_string(finding.get("first_evidence"))
        and isinstance(evidence, list)
        and evidence
        and nonempty_string(evidence[0])
    ):
        finding["first_evidence"] = evidence[0]
        return finding, True
    return finding, False


def finding_problems(value: Any) -> list[str]:
    """What makes a finding break the schema; empty when it is valid."""
    if not isinstance(value, dict):
        return ["is not a JSON object"]
    problems = []
    for key, expected in REQUIRED_FINDING.items():
        if not isinstance(value.get(key), expected):
            problems.append(f"`{key}` is missing or has the wrong type")
    if problems:
        return problems
    if type(value["confidence"]) is not int or value["confidence"] not in CONFIDENCES:
        problems.append(f"confidence {value['confidence']!r} is not one of "
                        + ", ".join(map(str, CONFIDENCES)))
    if value["severity"] not in SEVERITIES:
        problems.append(f"severity {value['severity']!r} is not one of " + ", ".join(SEVERITIES))
    if value["autofix_class"] not in AUTOFIX_CLASSES:
        problems.append(f"autofix_class {value['autofix_class']!r} is not one of "
                        + ", ".join(AUTOFIX_CLASSES))
    if value["owner"] not in OWNERS:
        problems.append(f"owner {value['owner']!r} is not one of " + ", ".join(OWNERS))
    if "first_evidence" in value and not nonempty_string(value["first_evidence"]):
        problems.append("`first_evidence` is empty")
    line = value["line"]
    if not ((type(line) is int and line > 0) or (isinstance(line, str) and bool(line.strip()))):
        problems.append(f"line {line!r} is not a positive number or a location")
    return problems


def valid_finding(value: Any) -> bool:
    return not finding_problems(value)


def return_problems(value: Any) -> list[str]:
    """Everything that makes a reviewer's return unusable; empty when all of it
    is valid. One bad finding makes the whole return unusable: dropping it would
    turn a reviewer that found something into one that found nothing."""
    if not isinstance(value, dict):
        return ["the return is not a JSON object"]
    problems = [f"`{key}` is missing or has the wrong type"
                for key, expected in REQUIRED_TOP.items()
                if not isinstance(value.get(key), expected)]
    if problems:
        return problems
    for number, raw in enumerate(value["findings"], 1):
        candidate, _ = backfill(raw)
        title = candidate.get("title") if isinstance(candidate, dict) else None
        label = f"finding {number}" + (f" ({title})" if nonempty_string(title) else "")
        problems.extend(f"{label}: {p}" for p in finding_problems(candidate))
    return problems


def fingerprint(finding: dict[str, Any]) -> tuple[str, str, str]:
    return (
        finding["file"].strip().lower().replace("\\", "/"),
        str(finding["line"]).strip(),
        " ".join(finding["title"].lower().split()),
    )


def promote(confidence: int) -> int:
    return {50: 75, 75: 100, 100: 100}.get(confidence, confidence)


# --- quote check -----------------------------------------------------------

_EVIDENCE = re.compile(r"^\s*(?P<path>[^\s:][^:]*?):(?P<line>\d+)(?:-\d+)?\s*(?:--|—|-|:)\s*(?P<text>.+?)\s*$", re.S)


def _norm(text: str) -> str:
    return " ".join(text.replace("`", "").split())


def quote_found(first_evidence: str, repo: Path, window: int = 3) -> Optional[bool]:
    """True when the quoted text is in the cited file within `window` lines of the
    cited line; False when the file exists and the text is not there; None when the
    quote cannot be checked (no parsable `path:line -- text`, or no such file)."""
    m = _EVIDENCE.match(first_evidence or "")
    if not m:
        return None
    path = (repo / m.group("path").strip()).resolve()
    try:
        path.relative_to(repo.resolve())
    except ValueError:
        return None
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return None
    want = _norm(m.group("text"))
    # Reviewers often shorten long lines with an ellipsis; check each piece.
    pieces = [p for p in (_norm(x) for x in re.split(r"\.\.\.|…", want)) if len(p) >= 4]
    if not pieces:
        return None
    line = int(m.group("line"))
    lo, hi = max(0, line - 1 - window), min(len(lines), line + window)
    block = _norm(" ".join(lines[lo:hi]))
    return all(piece in block for piece in pieces)


# --- merge -----------------------------------------------------------------

def merge_group(group: list[tuple[dict[str, Any], str, tuple[str, ...]]],
                cross_family: Callable[[str], bool]) -> dict[str, Any]:
    # Start with the most urgent/high-confidence representation, then merge conservatively.
    group.sort(key=lambda item: (SEVERITIES.index(item[0]["severity"]), -item[0]["confidence"]))
    merged = dict(group[0][0])
    # A current-diff classification wins a disagreement so an exact duplicate
    # cannot disappear merely because the pre-existing reviewer arrived first.
    merged["pre_existing"] = all(item[0]["pre_existing"] for item in group)
    reviewer_names: list[str] = []
    independent: set[str] = set()
    for finding, reviewer, independent_names in group:
        if reviewer not in reviewer_names:
            reviewer_names.append(reviewer)
        independent.update(independent_names)

        merged["requires_verification"] = (
            merged["requires_verification"] or finding["requires_verification"]
        )
        for key in ("first_evidence", "suggested_fix", "failure_case", "why_it_matters"):
            if not nonempty_string(merged.get(key)) and nonempty_string(finding.get(key)):
                merged[key] = finding[key]

    # When any duplicate requires action, the merged finding requires action: an
    # advisory note on the same line must not erase a blocker. Among the ones that
    # require action, keep the most cautious class and owner.
    acting = [item[0] for item in group if item[0]["autofix_class"] != "advisory"]
    pool = acting or [item[0] for item in group]
    merged["autofix_class"] = max((f["autofix_class"] for f in pool), key=AUTOFIX_CLASSES.index)
    merged["owner"] = max((f["owner"] for f in pool), key=OWNERS.index)

    confidence = max(item[0]["confidence"] for item in group)
    has_first_evidence = nonempty_string(merged.get("first_evidence"))
    if confidence >= 75 and not has_first_evidence:
        confidence = 50
    if any(item[0].get("_quote_missing") for item in group) and not any(
        item[0].get("_quote_ok") for item in group
    ):
        confidence = min(confidence, 50)
    # Reviewers of the author's own family share its blind spots, so their
    # agreement is one reading repeated; only another family corroborates.
    if len(independent) >= 2 and has_first_evidence and any(cross_family(n) for n in independent):
        confidence = promote(confidence)
    merged["confidence"] = confidence
    merged["reviewers"] = reviewer_names
    merged["independent_reviewers"] = [r for r in reviewer_names if r in independent]
    for key in ("_quote_missing", "_quote_ok"):
        merged.pop(key, None)
    return merged


def _sort_key(item: dict[str, Any]):
    return (
        SEVERITIES.index(item["severity"]),
        -item["confidence"],
        item["file"].lower(),
        str(item["line"]),
        item["title"].lower(),
    )


def merge(returns: Iterable[dict[str, Any]],
          cross_family: Callable[[str], bool],
          repo: Optional[Path] = None) -> dict[str, Any]:
    """Merge reviewer returns. `cross_family(reviewer_name)` says whether that
    reviewer ran on a model family other than the author's. `repo`, when given,
    is the reviewed tree, used to check each quoted line."""
    malformed_returns = 0
    malformed_findings = 0
    no_failure_case = 0
    quotes_missing = 0
    first_evidence_backfilled = 0
    grouped: dict[tuple[str, str, str], list[tuple[dict[str, Any], str, tuple[str, ...]]]] = {}
    residual_risks: list[Any] = []
    testing_gaps: list[Any] = []
    dropped: list[dict[str, Any]] = []

    for source in returns:
        if not valid_return(source):
            malformed_returns += 1
            continue
        reviewer = source["reviewer"]
        residual_risks.extend(source["residual_risks"])
        testing_gaps.extend(source["testing_gaps"])
        for finding in source["findings"]:
            finding, backfilled = backfill(finding)
            if not valid_finding(finding):
                malformed_findings += 1
                continue
            if not nonempty_string(finding.get("failure_case")):
                no_failure_case += 1
                dropped.append({"reviewer": reviewer, "title": finding["title"],
                                "reason": "no concrete failure case"})
                continue
            first_evidence_backfilled += int(backfilled)
            if repo is not None and nonempty_string(finding.get("first_evidence")):
                found = quote_found(finding["first_evidence"], repo)
                if found is False:
                    finding["_quote_missing"] = True
                    quotes_missing += 1
                elif found is True:
                    finding["_quote_ok"] = True
            if reviewer == HOST:
                finding["confidence"] = min(finding["confidence"], 50)
                independent_names: tuple[str, ...] = ()
            else:
                independent_names = (reviewer,)
            grouped.setdefault(fingerprint(finding), []).append((finding, reviewer, independent_names))

    merged = [merge_group(group, cross_family) for group in grouped.values()]
    suppressed: Counter[str] = Counter()
    suppressed_findings: list[dict[str, Any]] = []
    survivors: list[dict[str, Any]] = []
    pre_existing: list[dict[str, Any]] = []
    for finding in merged:
        if finding["pre_existing"]:
            pre_existing.append(finding)
            continue
        if finding["confidence"] < 75 and finding["severity"] != "P0":
            suppressed[str(finding["confidence"])] += 1
            suppressed_findings.append(finding)
            continue
        survivors.append(finding)

    suppressed_findings.sort(key=_sort_key)
    survivors.sort(key=_sort_key)
    for number, finding in enumerate(survivors, 1):
        finding["#"] = number

    return {
        "status": "complete",
        "findings": survivors,
        "suppressed_findings": suppressed_findings,
        "pre_existing_findings": pre_existing,
        "dropped_findings": dropped,
        "residual_risks": residual_risks,
        "testing_gaps": testing_gaps,
        "suppressed_by_confidence": dict(sorted(suppressed.items())),
        "malformed_returns": malformed_returns,
        "malformed_findings": malformed_findings,
        "no_failure_case": no_failure_case,
        "quotes_not_found": quotes_missing,
        "first_evidence_backfilled": first_evidence_backfilled,
    }
