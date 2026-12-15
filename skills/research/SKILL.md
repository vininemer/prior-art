---
name: research
description: >-
  Research before building (prior art): find, read and compare existing solutions before choosing or building. Use when the user asks how existing systems, libraries or products solve something ("don't reinvent the wheel"), which tools or projects are best for a job, whether to switch from a tool they use to an alternative, build vs. buy, or wants research before planning a feature or product.
---

# Research

Find how existing systems solve the user's problem, read the evidence for real, and hand back a decision: **adopt**, **extend** or **build**. Default is **fast mode** (minutes). Use **quick mode** for a small question that needs a verdict, not a survey: choosing between two or three named options, or checking whether a maintained tool for one narrow job exists. Use **deep mode** only when the user asks for deep, exhaustive or long research; then also read [references/deep-mode.md](references/deep-mode.md).

`pa.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows), from the user's project root. It keeps its working files outside the project (in `~/.state-of-the-art/runs/`), so a run adds nothing to the user's repository. The deliverable is your reply in the chat, not a file. Only when the user asks to save the research in the project, put `--root .` before every command; the files then go to `research/<slug>/`. It searches through Exa (needs `EXA_API_KEY`), reads pages in full, decides when to stop searching, groups copies of the same source, and checks the report. Follow its output over your own sense of being done.

Write `brief.md`, `candidates.md`, `report.md` and your reply in the user's language. Write them with the paths `pa.py start` prints.

## Steps

1. **Start.** `pa.py start "<topic in a few words>"` (add `--mode quick` or `--mode deep`). Quick mode needs any two lanes, two full reads and two independent sources, and stops after at most three rounds; the report is the same, only shorter. If a quick run turns up more than the question can settle, say so and offer a fast run. The run belongs to your session, read from `CLAUDE_CODE_SESSION_ID` or `CODEX_THREAD_ID`; in Antigravity, pass `--session <conversation id>`, so the Stop hook never holds back another session in the same folder. Done when it prints the run dir.

   **Quick mode replaces steps 4 to 7.** Search only for the options the user named, in the two lanes where the answer lives (usually `libraries` or `oss` for the options themselves and `discussion` for what broke), with no `variants` or `similar` unless the user named a tool for a place. Read at least one source per named option in full, and run one counter search on the option you lean toward. `candidates.md` lists the named options and anything else the searches named, one line each. The report keeps its sections, shorter. `round` refuses a fourth round: when three were not enough, run `finish --incomplete` and say what is missing.

2. **Read the request literally.** Before widening it, write down what the user named. When they name a tool they already use and a place they want it ("a factory inside T3 replacing pstack", "Sidekiq but for Node"), the first reading is **versions of that tool for that place**: its forks, ports and adaptations, and the place's own built-in equivalent. The general category ("agent software factories") is a second reading, searched only after the first or when the user asks for it. When two readings would give different candidate lists and the request does not settle which one, that is an essential gap: ask (step 3). Never mark your reading of the request as an `ASSUMPTION` and proceed. Done when you can restate the request in the user's own terms; that sentence opens `brief.md` in step 3.

3. **Gap check.** Decide whether something *essential* is missing: a fact that changes which systems are relevant (platform, scale, must be self-hosted, budget, language). If yes, ask at most 3 questions, each with your recommended answer first, and wait. Ask through the host's native question tool when it has one (`AskUserQuestion` in Claude Code, `request_user_input` in Codex): the user answers with one click and the answers come back structured. Only without such a tool, ask in one plain message. Otherwise proceed on stated assumptions. Write `brief.md`: the problem in one sentence, constraints, assumptions (each marked `ASSUMPTION`), out of scope. Done when `brief.md` exists and every guess is marked.

4. **Vocabulary.** The user's words are rarely the field's words. List 3-6 domain terms for the problem (pattern names, standard names, product category names), each backed by one source showing the field uses it that way. Keep the user's own phrasing as one query too, and the exact names they used (tools, hosts, products) as terms of their own. Add a `Search terms` section to `brief.md`. Done when each term has its source.

   Irrelevant results mostly come from queries built on generic words ("best tool for workflows", "AI agent memory"). Every query should carry at least one domain term, and a lane word when it helps ("self-hosted", "library", "vs", "migrated from").

5. **Landscape.** When the request names a tool, start with its versions: `pa.py variants <tool name> --repo <its repository> --host "<the place>"` lists GitHub repositories that name the tool (repositories naming the place too come first) and the forks of its repository that changed after forking. A port to another host is usually a new repository, not a fork, so also search code hosts and the place's own docs, issues and plugin listings for "<tool> <place>", "<tool> port", "<tool> fork", and read the original's README for ports it lists. Log each with `round`. Report these first, in their own group, before the general category.

   Then search every lane, using both the user's phrasing and the domain terms. Each lane searches where its answers live:
   - `libraries`: code hosts and package registries. Query with the mechanism plus the language or platform ("durable execution TypeScript library").
   - `oss`: code hosts. Query for the system ("self-hosted durable workflow engine").
   - `products`: the open web, for products and SaaS (docs, pricing). `--category company` narrows to company pages.
   - `build`: the open web, for how to build it yourself: architecture patterns, design docs, postmortems, papers. This lane is what the user needs if every candidate falls short, so cover the core mechanisms the brief names (for example, for retries: idempotency, outbox, dead-letter queues).
   - `discussion`: Hacker News, Reddit, Lobsters, GitHub issues and discussions, Stack Overflow. This is where users say what broke. Query the way people talk: "<X> vs <Y>", "<X> in production", "migrated away from <X>".

   One search: `pa.py search "<query>" --lane <lane>`. It drops results that share too few words with the query, marks GitHub repos with stars, last push and license, and Hacker News threads with points and replies. Then log it: `pa.py round --found "<every other solution, project or product the results name>"`. The search's URLs and every GitHub repo it returned are logged for you; you add the names that only appear in the text. The gate fails if a found name is missing from `candidates.md`, so list everything, including ones you expect to drop.

   Once you have one strong candidate, run `pa.py similar <its repo or homepage URL>` and log it with `round`. It finds projects like that one even when they use different words, which is how this skill finds the alternatives keyword search misses.

   If `search` prints an `error` (no key, quota), search with your own web tools and log with `pa.py round <result urls...> --lane <lane> --query "<q>" --found "<names>"`. Done when `round` prints `"decision": "stop"`.

6. **Candidates.** Write `candidates.md`: one row per candidate with name, link, what it does, fit to the brief, health (activity in the last 12 months, more than one maintainer, license, open issues and how long they stay open; the `health` fields from `search` give stars, last push, license and archived status), known adopters. When the request named a tool, list its versions in their own section first, each with what it changed from the original. Pick 3 finalists and give one line per dropped candidate saying why. Done when every candidate has a fit verdict.

7. **Full reads.** For each finalist, read at least one primary source in full (its code, docs, design doc or postmortem) and run at least one counter search ("<name> problems", "migrated away from <name>", its open issues). Read a page with `pa.py read <url>`: it fetches the full text, saves it and registers it as a source (it prints the saved file's path; read that file). For code, also clone the repo and read its entry points, then register files with `pa.py source <url> --file <path> --kind code`. When a read warns about a snippet, the page came back short: fetch it another way and register it with `source`. When it says `same_source_as`, the two count as one source. Done when every finalist has a registered full read and a counter search.

8. **Report.** Write `report.md` with these sections. It is a working file the gate checks; its content goes in your reply.
   - **Summary**: one paragraph.
   - **Findings**: a list; every item is a claim ending in `[S<n>]` (sources from step 7) or tagged `[inference]`.
   - **Directions**: 2-3 options (adopt X / extend Y / build), each with its trade-off.
   - **Counter-evidence and risks**: what argues against each direction.
   - **Decision**: your recommendation and why.
   - **Not verified**: what you could not confirm.

   Quote sources word for word. Write "consensus" only when two independent source groups say it. Done when every Findings item carries a citation or a tag.

9. **Gate.** `pa.py finish`. It lists every problem: uncited claims, quotes missing from the cited page, sources read only as snippets, too few independent sources, missing sections. Fix each one: find the source, or move the claim to *Not verified*, or tag it `[inference]`. Done when `finish` prints `"status": "complete"`. If a gap cannot be closed honestly, run `pa.py finish --incomplete` and say so to the user.

10. **Reply.** The reply in the chat is the deliverable. Give the user, in order: what you understood they asked; when they named a tool, its versions you found (or that you found none); the decision; the directions with trade-offs; what is not verified; and the time and source counts from `finish`. Replace each `[S<n>]` with a link to that source's URL. Do not point to the working files or their paths, unless the user asked to save the research in the project.
