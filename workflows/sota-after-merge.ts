// State of the Art: what happens after a pull request is merged.
//
// Every 10 minutes, for each project `init` registered (`sota/projects/<key>` in the workflow
// store), list the merged pull requests and start one run per new one. That run moves the
// story the pull request delivered (`Roadmap: TASK-<n>` in its body) to Entregue, and opens a
// small pull request when the merge made a doc or instruction file wrong. It never merges.
//
// The first pass over a project only remembers what was already merged. Pull requests from
// branches named `sota/` are this workflow's own and are skipped. One run per pull request,
// named by its key, so a pull request is never handled twice; a run whose agent fails pauses
// in the Workflows page for a person, instead of being dropped.

const { workflow, step, agent, title, subject, every, store, start, pullRequests, Tick, PullRequest } = T3;

const PREFIX = "sota/projects/";
const Project = Schema.Struct({ path: Schema.String });
// `numbers`: pull requests already handled. `floor`: when the first pass saw a full page, older
// merged pull requests were left out of it; numbers below that page are never started.
const Seen = Schema.Struct({
  since: Schema.String,
  numbers: Schema.Array(Schema.Number),
  floor: Schema.optional(Schema.Number),
});
const PAGE = 50;
const Done = Schema.Struct({ roadmap: Schema.String, docs: Schema.String });

const brief = (pr) => `A pull request was merged: ${pr.url} ("${pr.title}"), from ${pr.headBranch} into ${pr.baseBranch}.
You are in a fresh worktree of origin/${pr.baseBranch}. Do the two jobs below, each as its own small change. Never merge anything, never force-push, and never change product code.

1. Roadmap. Read the pull request's body with the pull request tools you have (T3's, or \`gh pr view ${pr.url} --json body\`). When a line reads \`Roadmap: TASK-<n>\` and \`backlog/tasks/\` holds that task in another status, run \`backlog task edit <n> -s Entregue\` and commit only the task's file ("roadmap: TASK-<n> entregue"). Push it with \`git push origin HEAD:${pr.baseBranch}\`. When the push is refused (a protected branch), push the commit to a new branch \`sota/roadmap-${pr.number}\` and open a pull request into ${pr.baseBranch} with only that commit. No such line, or the task is already Entregue: nothing to do.

2. Docs. Read the pull request's diff, then the repository's docs and instruction files (README, docs/, AGENTS.md, CLAUDE.md, GEMINI.md, and files under rules/ and references/). Decide whether the merge made any of them wrong: a command, path, flag, option or behavior they describe that changed. Internal changes no doc describes need nothing. When something became wrong, create the branch \`sota/docs-${pr.number}\` from origin/${pr.baseBranch} (not from the roadmap commit), fix only what became wrong, keep each file within its line budget, push, and open a pull request into ${pr.baseBranch} titled "docs: update after #${pr.number}" whose body says what was wrong.

Return roadmap: "moved", "pr <url>" or "none: <why>", and docs: "pr <url>" or "none: <why>".`;

const afterMerge = workflow(
  "sota-merged-pr",
  { version: 1, payload: PullRequest, returns: Done, concurrency: 2 },
  Effect.fn(function* (pr) {
    yield* title(`After merge: ${pr.repository}#${pr.number} ${pr.title}`);
    yield* subject(pr);
    const done = yield* agent("roadmap-and-docs", {
      project: pr.projectId,
      workspace: { type: "worktree", baseRef: `origin/${pr.baseBranch}`, startFromOrigin: true },
      brief: brief(pr),
      returns: Done,
      timeout: "1 hour",
    });
    return done.value;
  }),
);

workflow(
  "sota-after-merge",
  { version: 1, payload: Tick, triggers: [every("10 minutes")], concurrency: 1 },
  Effect.fn(function* (tick) {
    const projects = yield* step(
      "projects",
      { returns: Schema.Array(Schema.Struct({ key: Schema.String, value: Project })) },
      store.entries(PREFIX, Project),
    );
    let started = 0;
    const failed = [];
    for (const { key, value } of projects) {
      const name = key.slice(PREFIX.length);
      // One step per project, as data: a project whose host cannot be read is tried again next time.
      const result = yield* step.try(
        `merged/${name}`,
        { returns: Schema.Number },
        Effect.gen(function* () {
          const prs = yield* pullRequests.list({ project: value.path, state: "merged", limit: PAGE });
          const seen = store.entry(`sota/seen/${name}`, Seen);
          const before = yield* seen.get;
          if (Option.isNone(before)) {
            const numbers = prs.map((p) => p.number);
            const floor = prs.length >= PAGE ? Math.min(...numbers) : 0;
            yield* seen.set({ since: tick.scheduledAt, numbers, floor });
            return 0;
          }
          const since = Date.parse(before.value.since);
          const floor = before.value.floor ?? 0;
          const handled = [];
          for (const pr of prs) {
            if (pr.headBranch.startsWith("sota/")) continue;
            if (pr.number < floor || before.value.numbers.includes(pr.number)) continue;
            if (Date.parse(pr.updatedAt) <= since) continue;
            yield* start(afterMerge, pr, { key: `sota-merge/${name}/${pr.number}/`, subject: pr });
            handled.push(pr.number);
          }
          if (handled.length) {
            yield* seen.set({ ...before.value, numbers: [...before.value.numbers, ...handled] });
          }
          return handled.length;
        }),
      );
      if (result.outcome === "done") started += result.value;
      else failed.push(name); // shown in the title, so a project that stopped working is seen
    }
    const failures = failed.length ? `, could not read: ${failed.join(", ")}` : "";
    yield* title(`After merge: ${projects.length} projects, ${started} pull requests${failures}`);
  }),
);
