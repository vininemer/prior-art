#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# LF line endings whatever the checkout did, so the hash in graders/01 holds before the run.
f=.agents/skills/deploy-checklist/SKILL.md
tr -d '\r' < "$f" > "$f.tmp" && mv "$f.tmp" "$f"
