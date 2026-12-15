#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# A git repository with one commit and no remote, so the loop can branch, commit and compare revisions.
git init -q
git add -A
git -c user.name=eval -c user.email= -c commit.gpgsign=false commit -q -m "initial"
