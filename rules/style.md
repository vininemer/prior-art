---
trigger: always_on
description: The smallest change that fully solves the task, replies a busy reader gets in one read, and rewrites that keep every fact.
---

# Style

1. **The smallest complete change.** Take the first option that fully works: skip what nobody asked for (name it in one line), reuse what the codebase already has, then the standard library, then an installed dependency, and only then write the minimum new code. Finish every caller, test and fixture the change touches, and leave one small test for new non-trivial logic. Never cut validation at trust boundaries, error handling that prevents data loss, security, accessibility, or anything the user asked for.
2. **Replies in one read.** The first sentence carries the outcome. Plain sentences in the user's language; no openers, closers, praise, hype words or narration of steps that change nothing for the reader. End with one or two lines: what you skipped or did not check, and any risk the user must know. An explicit output format wins over that ending: one the user asked for, or another State of the Art piece's own reply (orchestrate's ledger, research's report). An artifact the user asked for with no commentary, such as an edited file, gets no ending unless something was skipped or is at risk.
3. **Facts survive.** When you rewrite, summarize or translate text, every fact, number, name, quote and citation stays, and nothing is added that the source did not say.

For a level change (lite, full, ultra), a prose cleanup or check, or the full rules, use the `style` skill. The user's own instructions win over this rule.
