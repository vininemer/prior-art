# Trial, opinion and approval

A learned change goes live only after three gates, in this order. `learn.py approve` refuses to land a change that skipped one.

## 1. With and without (skill-creator)

1. Make a throwaway folder outside the project: `~/.state-of-the-art/learned/proposals/<id>/evals/`.
2. Write two or three realistic test cases in skill-creator's format (`<case>/prompt.md`, `case.yaml`, `graders/NN-*.md`), each a task where the lesson should matter. Build them from the episode: the same kind of request the user made, with the input files the session needed (in `files/`, copied by `place-files.sh`). The assertions must tell the change apart from no change: check what the lesson adds, not what any agent does anyway.
3. Run each case with the change and without it, as skill-creator's benchmark mode does: for a new learned skill, `with_skill` against `without_skill`; for a change to an existing learned skill, the new version (`with_skill`) against the live one (`old_skill`). Grade, aggregate into `benchmark.json`, and show the results to the user in the skill-creator viewer when they want to see them.
4. Make sure `benchmark.json` has `metadata.skill_name` set to the skill this change is for. You may add `metadata.proposal` (the id) and `metadata.hash`; when present they must match.
5. `learn.py trial <id> --benchmark <path to benchmark.json>`.

The trial is tied to the proposal's id, its hash and the live skill as it was when the trial ran. If the proposal file or the live skill changes afterwards, `approve` refuses and the change must be proposed again.

The change goes forward only when its mean pass rate is **higher** than the baseline's. A tie keeps the version without the change: a refined version is not adopted just because it is newer.

### Tools that change real things

A tool counts as changing real things (a deploy, a push, a database, a payment, the desktop) unless learn knows it only reads. Such a change needs a safety decision **before anything runs**:

- `learn.py safety <id> --sandbox "<where>" --checked "<how you confirmed it>"`: a disposable machine or container (for example a cua sandbox), a staging project, a database branch, a dry-run mode. `--checked` says how you confirmed it is disposable and cut off from the real system. A name such as `production`, `main` or `live`, or the user's project folder, is refused. The benchmark must be written after this decision; one written before it is refused.
- `learn.py safety <id> --evidence-only "<why no sandbox>"`: nothing runs. Then `learn.py trial <id>` with no benchmark; `show` marks the change NOT TESTED, and the user decides on the session evidence alone.

Never run such a case against the real system.

## 2. An opinion from another model family

Through `orchestrate`, send one `reviewers` target whose model family differs from the author's (`author_model` in the proposal) this brief: the full `learn.py show <id>` output, the `benchmark.json`, and the question "Should this change go live? Is the lesson supported by the evidence, is the form right (skill, script or hook), and does it duplicate or contradict anything?". Record the answer with `learn.py opinion`. The family comes from the model name, by the same vendor table the review skill uses; `--family` only names a model the table does not know and cannot relabel one it does. When no reviewer of another family can run, stop and tell the user; never fall back to another model.

## 3. The user approves the exact change

Send the user the full `learn.py show <id>` output (the diff or full text, the trial numbers, the opinion, and NOT TESTED when it applies), then ask through the native question tool whether to apply it, recommended answer first with the reason. The hash in `show` ties the answer to that exact version: if anything changes after they see it, it needs a new proposal and a new yes.

On a yes, `learn.py approve <id> --hash <hash> --note "<their answer>"`. It recomputes the hash, checks the trial, the safety decision and the opinion were for this exact version, and that the live skill is the one the trial ran against. Then it writes the skill under `learned/skills/<name>/`, keeps the previous version under `learned/proposals/<id>/before/`, appends the change and its evidence to the skill's `.ledger.jsonl`, and copies the skill into the agents' skill folders (`~/.claude/skills/` for Claude Code, `~/.agents/skills/` for Codex, `~/.gemini/config/skills/` for Antigravity, or the folders in `STATE_OF_THE_ART_LEARN_PUBLISH`). Each copy carries a manifest of the files learn copied, with their hashes; only those are ever replaced or removed. A file a person added or changed in a copy stays and is reported as changed by hand. A folder of the same name that is not ours, or a link, is left alone and reported.
