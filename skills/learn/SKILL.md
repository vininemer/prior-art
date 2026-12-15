---
name: learn
description: Turn what happened in real work sessions into lessons and learned skills, and put a learned change live only after it is tested with and without it, reviewed by a model from another family and approved by the user. Use when the user says "learn", "/learn", "remember this lesson", "what did we learn", "aprenda com isso", asks to save how to use a tool, when the session-start note says a lesson or a learned change is waiting, or to tidy, merge or archive learned skills.
---

# Learn

Find durable lessons in the sessions the hooks captured, keep a lesson only when the session itself proves it, and turn it into the cheapest form that works. A fact or a rule with no procedure behind it is saved in Engram (`references/reflect.md` says how) and closes its episode. A procedure becomes a learned skill, a script, or a suggested hook, and nothing of that goes live on its own: every change is tried with and without it, a model from another family gives its opinion, and the user approves the exact change. The version without the change wins any tie.

`learn.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows) from the user's project root. Everything it writes lives in `~/.state-of-the-art/learned/` (`$STATE_OF_THE_ART_HOME/learned/`), never in the project and never in the plugin folder, so updating the plugin keeps every lesson. Follow its output over your own sense of being done: when it refuses something, fix it or drop it; do not work around it.

Answer the user, and write lessons (`--situation`, `--lesson`), in the user's language. Learned `SKILL.md` files are skill text: write them in English.

## What it may change

- **Learned skills** (written by this skill, marked in their `.sidecar.json`): created, updated, patched or archived through the steps below.
- **Everything else** (skills and rules the user wrote by hand, a tool's own skill, this kit's own files, hook files): only a **suggestion**, which the user applies by hand or sends to the tool's maintainer. `learn.py` refuses any other change to them.
- A lesson about a tool goes into `<tool>-learned` (for example `craft-anything-learned`), published next to the tool's own skill. The tool's own skill is never rewritten.

## Steps

1. **Find the work.** `learn.py status` lists episodes the hooks marked (a stretch of 50 tool calls, or a session that ended), changes waiting for a gate, and archive candidates. When the user asks to learn from the session in front of you, `learn.py episode --latest` closes an episode up to now. For a session the hooks did not see (an older one, or a transcript file the user names), `learn.py import <transcript.jsonl>` makes an episode from a Claude Code or Codex transcript. Done when you have an episode id, or nothing is waiting (say so and stop).

2. **Read the episode.** `learn.py episode <id>` prints the tools used, every failed call, and failures that repeat with the same signature across sessions. Add `--records` for every call and `--window` for the redacted end of the transcript. Read [references/reflect.md](references/reflect.md) for what counts as a lesson and which form it takes. Done when you can name each lesson in one sentence with a quote that proves it, or you know there is none.

3. **Keep the lesson, or nothing.** For each lesson: `learn.py lesson <episode> --situation "<the shape of situation>" --lesson "<what to do>" --evidence "<word-for-word quote>" --confidence high|medium`. Add `--tool <name>` for a lesson about a tool and `--repeat <signature>` when the lesson fixes a failure that repeats. A tool counts as changing real things (a deploy, a push, a database, the desktop) unless learn knows it only reads; the script decides this and you cannot talk it down. The script refuses a quote it cannot find in the episode and keeps nothing on low confidence. When nothing is worth keeping, `learn.py close <episode> --reason "..."`. Done when every lesson is kept or dropped.

4. **Compare first.** `learn.py index` lists the learned skills (changeable) and the other skills around them, including the project's own `.agents/skills/` and `.claude/skills/` (read-only). Prefer, in order: patch a learned skill that was in play; patch one that covers the same class of work; create a new one named for the class of work, not for this session. When a read-only skill already covers the lesson, stage nothing or send a suggestion. When the new lesson contradicts an older learned skill, fix the older one in the same round. Done when each lesson has one target.

5. **Propose.** Write the change as JSON ([references/spec.md](references/spec.md)) and run `learn.py propose <file>` (or `-` for stdin); save the file as UTF-8. Name the model that wrote it in `author_model`. A failure that repeats the same way becomes a script (`form: script`, the file under `scripts/` in the learned skill) or a hook (`form: hook`, sent as a suggestion), not more text. Done when `propose` prints a proposal id and hash.

6. **Trial.** Read [references/trial.md](references/trial.md). When the change is about something that changes real things, decide safety before anything runs: `learn.py safety <id> --sandbox "<where>" --checked "<how you confirmed it is disposable>"`, or, when no sandbox is possible, `learn.py safety <id> --evidence-only "<why>"` and nothing runs. Then run two or three realistic cases with and without the change through skill-creator, in a throwaway folder (inside the sandbox when there is one), and record the result: `learn.py trial <id> --benchmark <benchmark.json>` (its `metadata.skill_name` names this skill). A tie or a loss keeps the version without the change, and nothing goes live. Suggestions and archive proposals skip this step. Done when `trial` prints `tested`, or the change is dropped.

7. **Opinion from another family.** Through `orchestrate`, send the output of `learn.py show <id>` and the benchmark to a `reviewers` target whose model family differs from the author's. Record it: `learn.py opinion <id> --model <provider/model> --verdict agree|object --notes "<their reasons>"`. The script refuses a reviewer from the author's family. When the reviewers role is not available, stop and say so; never fall back to another model. An objection ends the change unless you revise it as a new proposal. Done when the opinion is recorded.

8. **The user approves the exact change.** Show the full output of `learn.py show <id>` to the user (send it in full before asking, so they read the diff, the trial and the opinion), then ask through the native question tool: apply it, or not, recommended option first with your reason. Stop there until they answer. Only on a yes: `learn.py approve <id> --hash <hash> --note "<their answer>"`. It checks the hash again, checks that the trial and the opinion were for this exact version and that the live skill has not changed since, lands the change, keeps the previous version, logs it in the skill's ledger and copies the skill into the agents' skill folders. Never run `approve` without the user's yes in this conversation. Done when the change is applied, suggested, or turned down.

9. **Reply.** Tell the user, in their language: the lessons kept (situation, lesson, evidence), the ones saved, updated or deleted in Engram, what went live and where, what was suggested for files learn does not own, what was dropped and why (a tie keeps the old version), and which agent and model did each step (author, trial runs, reviewer).

## Tidying the library

When the user asks to tidy, merge or archive learned skills, or `status` lists archive candidates, read [references/curate.md](references/curate.md). In short: `learn.py lifecycle` lists learned skills unused after a fair trial period; merging near-duplicates into one skill is a normal proposal (steps 5 to 8); archiving is `action: archive`, approved by the user, and `learn.py restore <name>` brings a skill back. Nothing is ever deleted. `learn.py pin <name>` keeps a skill out of the archive.

## Capture

Hooks in Claude Code, Codex and Antigravity record each tool call in one short line of structured fields (tool, a short command with every value masked, exit status, a masked failure line and its signature, sizes) and count calls. Tool output is never kept. They never print anything, never block the agent, never call a model and never touch the learned library. [references/capture.md](references/capture.md) says what is stored and how to turn it off (`STATE_OF_THE_ART_LEARN=off`).
