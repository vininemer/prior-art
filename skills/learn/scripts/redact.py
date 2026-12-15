"""Redact secrets and personal data before anything is written to disk (learn, State of the Art).

Adapted from the base project's `lib/redact.py` and `lib/redaction_rules.toml` (MIT; source and
commit in ../UPSTREAM.md, license in ../LICENSES/autoharness.txt). Changed: the rules live in this file instead of a TOML file (Python 3.9
has no tomllib); the private-key rule drops possessive quantifiers (3.11+); vendor-specific URL rules
(claude.ai, api.anthropic.com) are dropped; the span merge is simplified to one pass over all rules,
earliest rule wins an overlap. Each match becomes [REDACTED:<category>:<name>].
Added by State of the Art: any Authorization header (Basic, Bearer, Token, Digest, of any length),
key=value secrets whose value holds punctuation or is quoted, more token prefixes. This is the second
layer: capture keeps only structured fields and masks every value that is not a plain word first.
"""
from __future__ import annotations

import re

_PEM = r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----"

RULES = [
    ("secret", "aws_access_key_id", r"(?:AKIA|ASIA)[0-9A-Z]{16}"),
    ("secret", "private_key_block",
     _PEM + r"[\s\S]{0,8192}?-----END [A-Z ]*PRIVATE KEY(?: BLOCK)?-----|" + _PEM + r"[^\n]*"),
    ("secret", "authorization_header",
     r"(?i)\b(?:proxy-)?authorization\s*[:=]\s*['\"]?(?:(?:basic|bearer|token|digest|negotiate|ntlm|apikey)\s+)?"
     r"[^\s'\",;]{1,4096}"),
    ("secret", "basic_credentials", r"\bBasic\s+[A-Za-z0-9+/]{6,}={0,2}(?![A-Za-z0-9+/=])"),
    ("secret", "github_token", r"gh[posru]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,}"),
    ("secret", "slack_token", r"xox[abprs]-[A-Za-z0-9-]{10,}"),
    ("secret", "bearer_token", r"(?i)\bbearer\s+[A-Za-z0-9._~+/=-]{8,}"),
    ("secret", "api_key_assignment",
     r"""(?i)(?:api[_-]?key|secret(?:[_-]?access)?[_-]?key|client[_-]?secret|secret|token|password|passwd|pwd"""
     r"""|passphrase|credentials?)(?:\\?['"])?\s*[:=]\s*(?:\\?"[^"\n]{1,512}?\\?"|\\?'[^'\n]{1,512}?\\?'"""
     r"""|[^\s'",;)}\]]{1,512})"""),
    ("secret", "cli_password_flag", r"""(?i)(?:--password|--passwd|--token|--api-key|--secret)(?:\s+|=)(?:"[^"\n]{1,512}"|'[^'\n]{1,512}'|\S{1,512})"""),
    ("secret", "stripe_key", r"(?<![A-Za-z0-9])[sr]k_(?:live|test)_[A-Za-z0-9]{16,}"),
    ("secret", "anthropic_api_key", r"(?<![A-Za-z0-9])sk-ant-[A-Za-z0-9_-]{20,}"),
    ("secret", "openai_api_key", r"(?<![A-Za-z0-9])sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{20,}"),
    ("secret", "google_api_key", r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{35}"),
    ("secret", "npm_token", r"(?<![A-Za-z0-9])npm_[A-Za-z0-9]{36}"),
    ("secret", "token_prefix",
     r"(?<![A-Za-z0-9])(?:glpat-|xai-|tvly-|hf_|pypi-|dop_v1_|shpat_|shpss_|sq0atp-|SG\.|pk_live_|rk_live_"
     r"|AGE-SECRET-KEY-|ya29\.|figd_|lin_api_|ntn_|secret_)[A-Za-z0-9._-]{16,}"),
    ("secret", "exa_or_generic_key", r"(?i)(?:x-api-key|x-auth-token|api-key)\s*[:=]\s*['\"]?[A-Za-z0-9._-]{8,}"),
    ("secret", "jwt", r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
    ("secret", "url_credentials",
     r"(?i)\b[a-z][a-z0-9+.-]{0,31}://[^\s:/@]+:[^\s]{1,512}@(?=[A-Za-z0-9._-]+(?::\d+)?(?:[/?#\s),.;}\]'\"]|$))"),
    ("pii", "email", r"[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    ("pii", "ssn", r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d)"),
    ("pii", "us_phone", r"(?<!\d)(\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}(?!\d)"),
    ("pii", "credit_card", r"(?<!\d)(?:\d[ -]?){13,16}(?!\d)"),
]

_COMPILED = [(cat, name, re.compile(pat)) for cat, name, pat in RULES]
_PLACEHOLDER = re.compile(r"\[REDACTED:(?:secret|pii):[a-z_]+\]")


def _passes_luhn(text: str) -> bool:
    digits = re.sub(r"\D", "", text)
    total = 0
    for i, ch in enumerate(reversed(digits)):
        d = int(ch)
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def _spans(text: str):
    held = [m.span() for m in _PLACEHOLDER.finditer(text)]
    found = []
    for rank, (cat, name, rx) in enumerate(_COMPILED):
        for m in rx.finditer(text):
            if m.end() == m.start():
                continue
            if name == "credit_card" and not _passes_luhn(m.group(0)):
                continue  # snowflake ids and timestamps stay as evidence
            if any(s <= m.start() and m.end() <= e for s, e in held):
                continue  # already redacted
            found.append([m.start(), m.end(), rank, f"[REDACTED:{cat}:{name}]"])
    found.sort()
    merged = []
    for span in found:
        if merged and span[0] < merged[-1][1]:
            last = merged[-1]
            last[1] = max(last[1], span[1])
            if span[2] < last[2]:
                last[2:] = span[2:]
        else:
            merged.append(span)
    return merged


def redact(text: str) -> str:
    if not text:
        return text
    out, cursor = [], 0
    for start, end, _, token in _spans(text):
        out.append(text[cursor:start])
        out.append(token)
        cursor = end
    out.append(text[cursor:])
    return "".join(out)


def secret_hits(text: str) -> list:
    """Names of the secret rules the text matches: a gate, not a rewrite."""
    return sorted({token.split(":")[2].rstrip("]") for _, _, _, token in _spans(text or "")
                   if token.startswith("[REDACTED:secret:")})
