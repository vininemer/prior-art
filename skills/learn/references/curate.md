# Tidying the learned library

Adapted from the base project's curator prompt and lifecycle rules, and the third source's curator. Sources, commits and licenses in [../UPSTREAM.md](../UPSTREAM.md).

The goal is a small set of learned skills, each covering a class of work, not one skill per session. Only learned skills are touched; every change still goes through trial (for merges), opinion and the user's approval, and nothing is ever deleted.

## Unused skills

`learn.py lifecycle` lists archive candidates. A new learned skill has a probation of 100 turns (counted by the Stop hook) during which it is never a candidate. After that, a skill that was never loaded **and** never looked into is a candidate; no use is absence of evidence, so a skill that was only read is spared. When more than 40 learned skills are in use, the least used (uses per turn since it was created) become candidates. Pinned skills (`learn.py pin <name>`) never are.

For each candidate the user agrees to drop, propose `{"action": "archive", "name": "...", "reason": "unused after probation", "evidence": "use=0, view=0 after N turns", "author_model": "..."}` and approve it with the user. Archiving moves the folder to `learned/skills/.archive/` and removes our published copies; `learn.py restore <name>` brings it back with its history.

## Merging near-duplicates

1. `learn.py index`. Look for clusters: learned skills sharing a first word, a tool or a class of work.
2. For each cluster, ask: would a maintainer write these as N skills, or as one skill with N short sections? If one, merge.
3. Merge into the broadest member (`patch` or `update` it with a labeled section per sibling) or create a new umbrella, then `archive` each absorbed sibling with `absorbed_into` set to the umbrella. Carry each sibling's `scripts/` and `references/` into the umbrella and fix the pointers; never leave an absorbed skill's instructions pointing at files left behind.
4. Where the siblings disagree, settle it in the umbrella; a merged skill that contradicts itself is worse than the two it replaced.
5. The merge is a change like any other: trial (the umbrella against the live siblings, `old_skill`), opinion from another family, the user's yes.

Judge overlap on content, not on usage counts. Do not keep two skills only because each has a slightly different trigger.
