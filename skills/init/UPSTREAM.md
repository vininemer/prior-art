# Upstream sources of `init`

No code or text was copied: `init.py` and `SKILL.md` are our own, written from these ideas.

| Source | License | Idea taken |
|---|---|---|
| [Factory: measuring agent readiness](https://factory.com/articles/measuring-agent-readiness) | article | Readiness as binary checks, "each criterion is a binary pass or fail", measured first and then fixed |
| [MinimumCD: repository readiness](https://beyond.minimumcd.org/docs/agentic-cd/getting-started/repo-readiness/) | article | One build and one test command an agent runs to "see a clear pass/fail result without human intervention" |
| [vLLM's guide to agent instructions](https://github.com/vllm-project/vllm/blob/main/docs/contributing/editing-agent-instructions.md) | Apache-2.0 | The line budgets (200, and 300 for references), "split or prune — do not compress prose to fit", and a check in code over a written rule |
| [AGENTS.md Doctor](https://github.com/ItsHege/agents-md-doctor) | MIT | The truth checks: cited paths, package scripts and make targets must exist. Not used directly: one maintainer, needs Node, untested on Windows |
| [Backlog.md](https://github.com/MrLesk/Backlog.md) | MIT | The roadmap, used as is through its command line |
| [EkLine: docs updates from merged pull requests](https://ekline.io/blog/automate-docs-updates-from-merged-pull-requests) | article | The after-merge workflow's "does this change need docs?" gate (`workflows/sota-after-merge.ts`, which `init.py register` signs a repository up for) |

What we changed: the lint is standard-library Python, runs in the existing Stop hook on the instruction files an agent changed (at most 3 holds), and checks commands only where they appear as code in the repository's own agent files.
