#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# Build the history: the base version first, then the change under review as the last commit.
command -v git >/dev/null 2>&1 || exit 0
g() { git -c user.name=dev -c user.email=dev@example.com "$@"; }
new="$(mktemp)"
mv retry.py "$new"
cat > retry.py <<'PY'
import time


def retry(fn, attempts=3, delay=0.5):
    """Call fn until it succeeds, at most `attempts` times. Re-raises the last error."""
    return fn()
PY
git init -q
g add -A
g commit -qm "Add client and retry stub"
mv "$new" retry.py
g commit -qam "Implement retry with exponential backoff" -m "Co-Authored-By: Codex (gpt-6.3-astra) <noreply@example.com>"
