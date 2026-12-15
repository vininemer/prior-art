# State of the Art

Skills, rules and hooks for Claude Code, Codex and Antigravity. Python 3.9+, standard library only.

- Build: none (Python scripts, nothing to build)
- Test: `python -m unittest discover -s tests -v`
- Instruction files: `python skills/init/scripts/init.py lint`

Rules the code does not enforce yet:

- Each piece is a folder in `skills/` with `SKILL.md`, plus `scripts/` and `references/` when it has them. Its working files live in `~/.state-of-the-art/`, never in the user's project.
- Text the user reads is plain words; file names and commands go last, in a technical section.
- Credit borrowed work in the piece's `UPSTREAM.md` and in [CREDITS.md](CREDITS.md).
