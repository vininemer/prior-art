# Learning note templates

Notes go in `docs/learnings/<area>/<short-name>.md`, written in the user's language. Pick the template by the kind of lesson. In list items, wrap a value in double quotes when it starts with `` ` [ * & ! | > % @ ? `` or contains `: `.

---

## Bug

Use when something broke: a build or test failure, a runtime error, a wrong result, a performance or security problem.

```markdown
---
title: [Clear problem title]
date: [YYYY-MM-DD]
area: [Module or area]
kind: bug
symptoms:
  - [Observable symptom]
retire_when: [optional: the outside change that would make this note obsolete, and how to check for it]
tags: [keyword-one, keyword-two]
---

# [Clear problem title]

## Problem
[1-2 sentences: the issue and what users saw]

## Symptoms
- [Observable symptom or error]

## What didn't work
- [Attempted fix and why it failed]

## Solution
[The fix that worked, with key code when useful]

## Why this works
[Root cause and why the fix addresses it]

## Prevention
- [The test, check or practice that holds it, with its file when one exists]
```

---

## Knowledge

Use for a practice, pattern, convention, or tooling decision.

```markdown
---
title: [Clear, descriptive title]
date: [YYYY-MM-DD]
area: [Module or area]
kind: knowledge
applies_when:
  - [Condition where this applies]
retire_when: [optional]
tags: [keyword-one, keyword-two]
---

# [Clear, descriptive title]

## Context
[What situation or friction prompted this]

## Guidance
[The practice, with examples when useful]

## Why this matters
[What goes wrong without it]

## When to apply
- [Conditions]
```
