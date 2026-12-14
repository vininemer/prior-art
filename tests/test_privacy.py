"""Privacy check: the public repository must not carry personal data.

Fails on a path with a user name, an email address, an API key, or a term from the private
list kept outside the repository, in ~/.config/state-of-the-art/private-terms.txt (one term
per line, # for comments). Without that file the private-term check is skipped; the others run.
"""
import os
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TERMS_FILE = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "state-of-the-art" / "private-terms.txt"

USER_PATH = re.compile(r"(?i)(?:[a-z]:[\\/]+users[\\/]+|/users/|/home/)(?!<|\$|\{|%|example|you|user|me\b|runner)[a-z0-9._-]+")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
ALLOWED_EMAIL = re.compile(r"(?i)@(example\.(com|org)|anthropic\.com|users\.noreply\.github\.com)$|^noreply@|^git@github\.com$|\.enabled$")  # last: a Codex plugin id in config syntax
KEY = re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|tvly-[A-Za-z0-9]{20,}|xox[bp]-[A-Za-z0-9-]{20,})\b")
# The study documents quote public web pages; they are checked for keys and private terms only.
QUOTED = ("docs/study/",)


def tracked_files():
    out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                         cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout
    for name in filter(None, out.split("\0")):
        p = ROOT / name
        if p.is_file() and p.suffix not in {".png", ".jpg", ".ico", ".svg"} and "/results/" not in name:
            yield name, p.read_text(encoding="utf-8", errors="replace")


def private_terms():
    if not TERMS_FILE.exists():
        return []
    lines = TERMS_FILE.read_text(encoding="utf-8").splitlines()
    return [t.strip() for t in lines if t.strip() and not t.strip().startswith("#")]


class Privacy(unittest.TestCase):
    def test_no_user_paths_or_emails(self):
        hits = []
        for name, text in tracked_files():
            if name.startswith(QUOTED) or name == "tests/test_privacy.py":
                continue
            hits += [f"{name}: {m.group(0)}" for m in USER_PATH.finditer(text)]
            hits += [f"{name}: {m.group(0)}" for m in EMAIL.finditer(text) if not ALLOWED_EMAIL.search(m.group(0))]
        self.assertEqual(hits, [])

    def test_no_api_keys(self):
        hits = [f"{name}: {m.group(0)[:8]}..." for name, text in tracked_files() for m in KEY.finditer(text)]
        self.assertEqual(hits, [])

    def test_no_private_terms(self):
        terms = private_terms()
        if not terms:
            self.skipTest(f"no private terms list at {TERMS_FILE}")
        hits = []
        for name, text in tracked_files():
            if name == "tests/test_privacy.py":
                continue
            low = text.lower()
            hits += [f"{name}: term #{i + 1}" for i, t in enumerate(terms) if t.lower() in low]
        self.assertEqual(hits, [])


if __name__ == "__main__":
    unittest.main()
