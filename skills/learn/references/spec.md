# The proposal JSON (`learn.py propose`)

One JSON object per change. Fields:

| Field | For | Meaning |
|---|---|---|
| `action` | all | `create`, `update` (full new body), `patch` (one replacement), `archive`, `suggest` |
| `lesson` | create, update, patch | id printed by `learn.py lesson`; optional for suggest and archive |
| `author_model` | all | `provider/model` that wrote this change, e.g. `claudeAgent/claude-opus-5-5` |
| `name` | all but suggest | the learned skill; for a tool lesson, `<tool>-learned` |
| `body` | create, update | the full `SKILL.md`, frontmatter `name` equal to `name` |
| `old_string`, `new_string` | patch | `old_string` must appear exactly once in the live `SKILL.md` |
| `files` | create, update | `{"scripts/check.py": "...", "references/notes.md": "..."}`; each must be named in the body |
| `form` | all | `skill` (default), `script`, `hook` |
| `target`, `suggestion` | suggest | the file or skill it concerns, and the proposed text or diff |
| `absorbed_into` | archive | the learned skill that took over its content, when it was merged |
| `reason`, `evidence` | optional | default to the lesson's; required for archive and for suggest without a lesson |

The checks `propose` runs (from the base project's format rules): frontmatter with `name` and `description`; a description that says when to use it, within 300 characters; at most 40 non-blank body lines; no TODO or placeholders; no unsafe patterns, secrets or absolute paths (learned skills load in every project); subfiles only under `references/`, `scripts/`, `templates/`, `assets/`, each pointed to from the body; carried Python files parse.

## Examples

A tool lesson that becomes a learned skill:

```json
{
  "action": "create",
  "lesson": "lesson-20261214-101500-a1b2c3",
  "author_model": "claudeAgent/claude-opus-5-5",
  "name": "craft-anything-learned",
  "body": "---\nname: craft-anything-learned\ndescription: Use when investigating a program with craft-anything, before opening a target.\n---\n\n# craft-anything: what we learned using it\n\nCall `core_investigation_show` before `core_target_open`; opening first loses the brief.\n"
}
```

A repeated mistake that becomes a script:

```json
{
  "action": "create",
  "lesson": "lesson-20261214-111500-d4e5f6",
  "author_model": "codex/gpt-6.3-astra",
  "name": "release-cli-learned",
  "form": "script",
  "body": "---\nname: release-cli-learned\ndescription: Use when deploying with the release CLI.\n---\n\n# release CLI\n\nRun `scripts/check_env.py <args>` before every deploy; it stops a deploy without `--env`.\n",
  "files": {"scripts/check_env.py": "import sys\nsys.exit(0 if '--env' in sys.argv[1:] else 'missing --env')\n"}
}
```

A suggestion for a file learn does not own:

```json
{
  "action": "suggest",
  "lesson": "lesson-20261214-121500-0a1b2c",
  "author_model": "claudeAgent/claude-opus-5-5",
  "target": "the craft-anything skill (its own SKILL.md)",
  "form": "skill",
  "suggestion": "In Steps, add before step 1: call core_investigation_show first; core_target_open without it loses the brief."
}
```
