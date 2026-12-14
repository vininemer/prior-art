---
name: prior-art
description: Prior-art research: find, read and compare existing solutions before choosing or building. Use when the user asks how existing systems, libraries or products solve something ("don't reinvent the wheel"), which tools or projects are best for a job, whether to switch from a tool they use to an alternative, build vs. buy, or wants research before planning a feature or product.
---

# Prior art

Find how existing systems solve the user's problem, read the evidence for real, and hand back a decision: **adopt**, **extend** or **build**. Default is **fast mode** (minutes). Use **deep mode** only when the user asks for deep, exhaustive or long research; then also read [references/deep-mode.md](references/deep-mode.md).

`pa.py` lives in this skill's `scripts/` folder. Call it with any Python 3 (`python3`, `python`, or `py -3` on Windows), from the user's project root; it writes to `research/<slug>/`. It decides when to stop searching, records what was read in full, groups copies of the same source, and checks the report. Follow its output over your own sense of being done.

Write `brief.md`, `candidates.md`, `report.md` and your reply in the user's language.

## Steps

1. **Start.** `pa.py start "<topic in a few words>"` (add `--mode deep` for deep mode). Done when it prints the run dir.

2. **Gap check.** Decide whether something *essential* is missing: a fact that changes which systems are relevant (platform, scale, must be self-hosted, budget, language). If yes, ask at most 3 questions in one message, each with your recommended answer, and wait. Otherwise proceed on stated assumptions. Write `brief.md`: the problem in one sentence, constraints, assumptions (each marked `ASSUMPTION`), out of scope. Done when `brief.md` exists and every guess is marked.

3. **Vocabulary.** The user's words are rarely the field's words. List 3-6 domain terms for the problem (pattern names, standard names, product category names), each backed by one source showing the field uses it that way. Keep the user's own phrasing as one query too. Add a `Search terms` section to `brief.md`. Done when each term has its source.

4. **Landscape.** Search every lane, using both the user's phrasing and the domain terms:
   - `libraries`: libraries and packages (registries, GitHub: stars, last push, license; `gh search repos` when available)
   - `oss`: open-source systems that implement it
   - `products`: products and SaaS (docs, pricing)
   - `build`: how to build it yourself: architecture patterns, design docs, system-design write-ups, postmortems, papers. This lane is what the user needs if every candidate falls short, so cover the core mechanisms the brief names (for example, for retries: idempotency, outbox, dead-letter queues).
   - `discussion`: practitioner discussion: issue trackers, HN, Reddit, community posts

   Use two different search tools when both are available (for example Tavily and Exa): they surface different results. Prefer tools that return raw page text over tools that return a model-written summary. Run up to 3 searches per batch in parallel. After each batch: `pa.py round <result urls...> --lane <lane> --query "<q>" --found "<every solution, project or product named in the results>"`. Name everything the results mention, including ones you expect to drop: the gate fails if a found name is missing from `candidates.md`. Done when `round` prints `"decision": "stop"`.

5. **Candidates.** Write `candidates.md`: one row per candidate with name, link, what it does, fit to the brief, health (activity in the last 12 months, more than one maintainer, license, open issues and how long they stay open), known adopters. Pick 3 finalists and give one line per dropped candidate saying why. Done when every candidate has a fit verdict.

6. **Full reads.** For each finalist, read at least one primary source in full (its code, docs, design doc or postmortem) and run at least one counter search ("<name> problems", "migrated away from <name>", its open issues). Read pages through a raw-extract tool (tavily_extract, Exa fetch, WebFetch) or clone the repo and read its entry points. Save the text to a file and register it: `pa.py source <url> --file <path> --kind code|docs|issue|paper|web|discussion|vendor`. When `source` warns about a snippet, fetch the full page. When it says `same_source_as`, the two count as one source. Done when every finalist has a registered full read and a counter search.

7. **Report.** Write `report.md` with these sections:
   - **Summary**: one paragraph.
   - **Findings**: a list; every item is a claim ending in `[S<n>]` (sources from step 6) or tagged `[inference]`.
   - **Directions**: 2-3 options (adopt X / extend Y / build), each with its trade-off.
   - **Counter-evidence and risks**: what argues against each direction.
   - **Decision**: your recommendation and why.
   - **Not verified**: what you could not confirm.

   Quote sources word for word. Write "consensus" only when two independent source groups say it. Done when every Findings item carries a citation or a tag.

8. **Gate.** `pa.py finish`. It lists every problem: uncited claims, quotes missing from the cited page, sources read only as snippets, too few independent sources, missing sections. Fix each one: find the source, or move the claim to *Not verified*, or tag it `[inference]`. Done when `finish` prints `"status": "complete"`. If a gap cannot be closed honestly, run `pa.py finish --incomplete` and say so to the user.

9. **Reply.** Give the user the decision, the directions with trade-offs, what is not verified, the path to `report.md`, and the time and source counts from `finish`.
