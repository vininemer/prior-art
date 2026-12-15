---
name: orchestrate
description: Send each step of a job to the model the user set for that kind of work in roles.md, with a fresh worker per step, and check every result yourself. Use when work has several steps or files and should be split across subagents or models, when the user asks which model does what, asks to delegate or run something on a given model, or asks to set up or change roles.md. Other State of the Art pieces (plan, review, loop) send their work through it.
---

# Orchestrate

Split the work into steps, send each step to the model `roles.md` names for that kind of work, give every step a fresh worker, and check each result yourself before the next one. When the model a role names cannot run, stop and say so: never swap in another model on your own. The reply ends with who did each step.

`roles.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows). Answer the user in their language.

## roles.md

The user's file is `~/.config/state-of-the-art/roles.md` (`$XDG_CONFIG_HOME/state-of-the-art/roles.md` when that is set); `roles.py path` prints it. One line per role, `<role>: <providerInstance>/<model> [option=value ...]`. A role with no line there uses the line in the sample shipped with this skill ([roles.md](roles.md)). A roles.md the user points to for this run wins (`--roles <file>`), and so does a model the user names for this task in their own words; say so in the ledger.

Which role a step takes:

- `feature`: new behavior. `refactoring`: the same behavior in a new shape. `bug-fix`: something broken, cause known or not. `perf-issue`: speed, memory or cost.
- `judgment and prose`: plans, decisions, docs, reports, anything where the output is words.
- `workers`: small mechanical edits and verification runs that need no design choice. Several targets form a pool; a wave takes them in order.
- `reviewers`: review seats, one per target. The `review` piece uses them, and needs at least one from another model family than the author.

An entry maps onto `delegate_task`'s `target`: the instance is `providerInstanceId`, the model is `model`, and the pairs are `options`. `roles.py target <role>` prints that JSON.

## Steps

1. **Split.** When the work comes from a saved plan file, first run `python <plan skill>/scripts/plan.py check <file>` (the `plan` skill sits next to this one): build only when it prints `"status": "ok"` and `"plan_status": "approved"`. Otherwise do not start: the plan is not approved yet (quote `plan_status` and any problem), so it goes back to `plan`, where the user confirms its story and criteria and a reviewer from another model family approves it. Read-only work for the plan itself (research, a review of the plan) may still run. Restate the goal and the smallest change that meets it. Break the work into steps that each end in a check (a test, a command, a file to read). Give each step its role and note which steps depend on which. A step too small to be worth a brief may run in this chat only when this chat's model and options are that role's target, or the user said to do it here; say why in the ledger. Otherwise it goes to a worker like any other step, however small. Done when every step has a role and a check.

2. **Resolve the targets.** In T3 (the `delegate_task` and `orchestrator_capabilities` tools exist; tools can load late, so try the names once), call `orchestrator_capabilities` once per thread, before the first `delegate_task`, and save its JSON to a file outside the project. For a model its short list omits, call it again with `search: "<model>"` and save that too. Then for each role you need: `roles.py target <role> --catalog <file> [--catalog <search file>]`. Without T3, see "Without T3" below. Done when every role prints no problems, or step 3 applies.

3. **Unavailable means stop.** When `target` prints a problem, or `delegate_task` rejects a target, do not dispatch that step anywhere else and never pass the rejected target again. Tell the user which role, which model, and why (quote the problem), and ask through the native question tool, recommended option first:
   - set up roles.md again (the Setup section below), recommended when an instance id or model name changed;
   - edit that line of roles.md themselves;
   - name the model to use for this run.

   Steps already running may finish; start no new step until the user answers. A worker that launched and then failed for another reason (a crash, a timeout) gets one fresh worker on the same target; a second failure stops the step the same way. A refusal because too many agents run is a wait, not a failure.

4. **Dispatch.** Each step goes to a fresh `delegate_task` child on its role's target, also when that target is this chat's own model, so every child shows in T3 and runs with the role's options. The brief opens with `Read <absolute path of this skill>/references/worker.md before anything else.` For more than one step, or any parallel wave, read [references/dispatch.md](references/dispatch.md) first: it says what a brief holds, when steps run together, when a worker needs `isolation: "worktree"`, and how to replace a worker. Done when every unblocked step has a running child or a noted reason to wait.

5. **Check every result yourself.** A worker's report is a hint, not a verdict. Look at the real change (`git status`, `git diff`, or the worktree branch), compare it with the step, run the step's check yourself, and only then move on. Fix or re-send before the next step; never build on a broken tree. Commit only when the user's request or the project's workflow calls for it. Done when each step's check passed on your own run, or the step is reported open.

6. **Reply.** Lead with what changed for the user. Then the ledger, one line per step:

   ```
   Who did each step
   - <step>: <role>, <providerInstance>/<model> <options>. <result>
   - <step>: in this chat, <model>. <why it was not delegated>
   - <step>: not run. <role> names <model>, which <problem>.
   Checked here: <the commands you ran in step 5 and what they printed>
   ```

   Never write a model you did not see run. If a worker's report and what `orchestrator_capabilities` or the native tool said disagree, write what you observed.

## Without T3

Without `delegate_task`, use the agent's own subagent tool (`Agent` in Claude Code, `spawn_agent` in Codex, `invoke_subagent` in Antigravity) with the same briefs, the same fresh-worker rule and the same checks.

- The tool runs only its own provider's models. When it lets you choose a model, choose the role's model. When the role names a model it cannot run (another provider's, or one it does not offer), stop as in step 3. The question offers to run this session in T3, or to name a model the tool can run.
- When the tool has no model choice, it runs this chat's model: fine when that is the role's model, a stop otherwise.
- When the tool cannot set the role's reasoning option, say at which level the worker ran, or that you could not tell.
- With no subagent tool, a step runs in this chat only when this chat's model is the role's model.
- The ledger names the tool and the model each step ran on.

## Setup

Run this when the user asks to set up or change roles.md, when step 3's answer is "set up again", or when roles.md is missing and the user wants it made for this machine. Ask the questions in one round, at most 4, through the native question tool.

1. **Detect.** Call `orchestrator_capabilities` and save its JSON to a file outside the project, plus a `search` result for each model the current lines name that the short list omits. A target is valid only when its instance has `canRunChildTask: true` and lists the model. Note each model's option names and values. Never write a target you have not seen there.
2. **Start from the current file.** Read the user's roles.md (`roles.py path`), or the sample when there is none. `roles.py check <file>` names lines for roles that do not exist; drop them and tell the user.
3. **Map to this machine.** Keep every line that runs here. For a line that does not, propose the same model on the instance that serves it here (for example `claudeAgent` to `claudeAgent_2`), else a model of the same family, else mark it as needing a choice. This is a proposal for the user, not a swap you make alone.
4. **Budget.** Ask for one: `large - xhigh reasoning` (matches the sample), `medium - high reasoning`, `small - medium reasoning`. Medium lowers every reasoning option one step, small two, on the ladder xhigh, high, medium, low, using each provider's own option name. A value the provider does not offer takes its highest value below.
5. **Confirm.** Show every role with its entry, marking what changed and what needs a choice. Ask to accept as is, or which roles to change, offering the detected targets. `reviewers` needs at least one family other than the code roles' family.
6. **Validate.** Write the candidate to a file outside the project and run `roles.py check <candidate> --catalog <file> [--catalog ...]`. Fix every line it prints.
7. **Write.** `roles.py write <candidate>`. When it says the file exists and differs, show the difference and, once the user agrees, rerun with `--force`. Tell the user the file applies from the next step on, and that rerunning setup updates it.

Without T3 there is nothing to detect. Say so, and offer to write the sample as is, saying its lines were not checked against any T3, or to leave roles.md for the user to edit by hand.

## As a worker

When you are a `delegate_task` child yourself, you are a leaf: do the work, start no subagent unless your brief names one, and follow [references/worker.md](references/worker.md).
