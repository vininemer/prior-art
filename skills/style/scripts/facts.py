#!/usr/bin/env python3
"""Check that a rewrite kept the facts of its source.

Usage: facts.py SOURCE RESULT

Lists numbers, links, citations and code spans that appear fewer times in
RESULT than in SOURCE, names from SOURCE that RESULT never uses, and numbers and
links that appear more times in RESULT than in SOURCE. A signed number, a date,
a time or a range is one token, so -12,5% and 12,5%, 03/04/2026 and 04/03/2026,
or 6h40 and 6h15 count as different values. Prints JSON and exits 1 when
anything is listed, 0 otherwise. It compares tokens, not meaning.
"""
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

URL = re.compile(r"https?://[^\s<>\"'()\[\]]+[^\s<>\"'()\[\].,;:!?]")
CODE = re.compile(r"`([^`\n]+)`")
# [1], [S3], [^2], (Silva, 2021), (Silva et al., 2021a)
CITE = re.compile(r"\[\^?[A-Za-z]{0,3}\d+\]|\([A-ZÀ-Þ][^()\n]{0,60}?\d{4}[a-z]?\)")
_DIGITS = r"\d+(?:[.,]\d+)*"
# A sign only where it cannot be a hyphen inside a word (RO-2026-11), then digits
# joined by / : h - or an en dash into one value: 03/04/2026, 14h30, 10:30, 2026-10-02.
NUMBER = re.compile(rf"(?:(?<![\w.,])[-+\u2212](?=\d))?(?<![\d.,]){_DIGITS}(?:[/:h\u2013-]{_DIGITS})*(?:\s?%)?")
WORD = re.compile(r"[^\W\d_][\w'’-]*")
# Text before a word that makes it the first word of a sentence or list item.
STARTS = re.compile(r"(?:^|[.!?:;]\s+|\n)\s*(?:[#>*+-]+\s*|\d+[.)]\s*)?[\"'“‘(«]*$")


def _clean(text):
    return unicodedata.normalize("NFC", text).replace(" ", " ")


def _strip(text):
    """Text with links and code spans removed, so their digits and words are not counted twice."""
    return CODE.sub(" ", URL.sub(" ", text))


def _numbers(text):
    """Each number with how many times it appears. A typographic minus or en dash counts as a hyphen."""
    return Counter(re.sub(r"\s", "", n).replace("\u2212", "-").replace("\u2013", "-")
                   for n in NUMBER.findall(_strip(text)))


def _names(text):
    """Capitalized words that do not open a sentence or list item, plus acronyms.

    shortcut: a name that only ever opens a sentence is not counted; upgrade to a
    named-entity tagger if that misses real losses (it needs a dependency).
    """
    body = _strip(text)
    names = set()
    for m in WORD.finditer(body):
        w = m.group()
        acronym = len(w) > 1 and w.isupper()
        if acronym or (w[0].isupper() and not STARTS.search(body[max(0, m.start() - 12):m.start()])):
            names.add(w)
    return names


def check(source, result):
    source, result = _clean(source), _clean(result)
    result_words = {w.lower() for w in WORD.findall(_strip(result))}
    src_nums, res_nums = _numbers(source), _numbers(result)
    src_urls, res_urls = Counter(URL.findall(source)), Counter(URL.findall(result))
    # Counts, not sets: a value the source states twice and the result once is a lost fact.
    missing = {
        "numbers": src_nums - res_nums,
        "names": Counter(w for w in _names(source) if w.lower() not in result_words),
        "links": src_urls - res_urls,
        "citations": Counter(CITE.findall(source)) - Counter(CITE.findall(result)),
        "code": Counter(CODE.findall(source)) - Counter(CODE.findall(result)),
    }
    added = {"numbers": res_nums - src_nums, "links": res_urls - src_urls}
    out = {}
    for key, groups in (("missing", missing), ("added", added)):
        found = {k: sorted(v.elements()) for k, v in groups.items() if v}
        if found:
            out[key] = found
    return out


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2:
        sys.stderr.write(__doc__)
        return 2
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    source, result = (Path(p).read_text(encoding="utf-8-sig", errors="replace") for p in argv)
    out = check(source, result)
    sys.stdout.write(json.dumps(out or {"status": "ok"}, ensure_ascii=False, indent=2) + "\n")
    return 1 if out else 0


if __name__ == "__main__":
    sys.exit(main())
