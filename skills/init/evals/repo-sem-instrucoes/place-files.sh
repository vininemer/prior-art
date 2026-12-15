#!/usr/bin/env bash
set -eu
cp -R "$(dirname "$0")/files/." .
# A git repository with one commit on main and no instructions for agents.
git init -q
git add -A
git -c user.name=eval -c user.email= -c commit.gpgsign=false commit -q -m "initial"
git branch -M main
