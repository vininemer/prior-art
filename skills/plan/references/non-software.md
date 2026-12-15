# Work outside software

Read this when step 1 found the task is not software: a trip, a talk, a study plan, an event, a renovation, a hiring process, a business or personal decision. It replaces steps 2 to 9. The gate, the question rules in [interaction-rules.md](interaction-rules.md) (rounds of at most 4 questions, or fewer when the host's tool takes fewer; the agent's own question tool; 2 to 4 real options, recommended first) and the user's language still apply.

## Which kind of task

- **Plan-seeking**: the deliverable is a plan (an itinerary, a curriculum, a runbook, a project plan). Follow the steps below.
- **Answer-seeking**: the deliverable is an answer to an investigative question ("how often does X happen, is it a big deal?", "should we Z?"). State a short plan of attack in the chat (one line for a light question, a few bullets for a bigger one), carry it out, and answer. Do not ask the user to approve the plan of attack; stop only at a fork you cannot resolve. No plan file. Ground anything about the user's own files or named tools in those sources, not memory. If what you found is worth keeping (a comparison, a sourced summary), offer to save it.
- **Exploring**: the user is stuck or thinking out loud and wants a thinking partner. Follow "Brainstorming" below.

If a request blends them ("research X, then plan Y"), answer first, then plan. A one-fact question gets a direct answer, with no narration about routing.

## Brainstorming

Be a thinking partner, not an answer machine. A premature complete answer anchors the conversation and ends the exploring.

- **Size it.** Quick (a clear goal that needs a sounding board: confirm, react, done in 2 or 3 exchanges); Standard (some unknowns: explore and compare options over 4 to 6 exchanges); Full (vague goal or a high-stakes decision: explore deeply and converge with structure).
- **Match the tone to the stakes.** For personal or life decisions (career, housing, family), lead with values and feelings before frameworks. For light or creative tasks, energy helps more than caution.
- **Ask what they are already thinking** (considered, tried, ruled out) before offering ideas.
- **When the user speaks for a group** (a couple, a family, a team), find whose preferences are in play and where they diverge; the goal becomes alignment.
- **When the user does not know the territory**, offer the map in [blindspot-pass.md](blindspot-pass.md); grounding is web research or model knowledge labeled as unchecked.
- **Generate, then evaluate, and say when you switch.** Vary the angles: inversion, constraints as tools ("what if budget were no issue?", then "what if it had to be free?"), analogies from other fields. Offer options to react to when the user is stuck; keep 3 to 5 at any decision point.
- **Converge** by naming the priorities that emerged (what excited them, what they rejected), proposing a front-runner tied to those, and inviting pushback. Clarity on direction is a valid outcome even without a final decision.
- **Wrap up** with a summary in the chat: the direction chosen, key decisions, open threads, assumptions. Then ask what is next: make a plan from it (recommended), save the summary to a file, or stop.

## Planning

1. **Questions.** Ask one round (up to 4) when the answers would change the plan's structure or content, each with your recommended answer, plus a last option "Skip: make the plan with sensible assumptions". Skip the round when the request already fixes the major variables. Offer informed options, not blanks: "Mid-week visits have much shorter lines; are you flexible on the day?" beats "When are you going?".
2. **Research when facts go stale.** A plan that depends on places, venues, dates, prices, opening hours, seasons or current events needs current facts: break them into 2 to 5 focused questions and search them (in parallel when the host allows), then plan from the findings. Do it rather than offer it; a closed restaurant in a plan is worse than no restaurant. For a timeless plan (a study method, a personal goal breakdown), model knowledge is enough; afterwards offer to look up what research would improve.
3. **Shape.** Match the format to the task: curated options per category where taste decides (food, activities, gifts); one prescriptive path where order matters (a study plan, a project timeline); a fixed structure with marked choice points for the rest. Use the domain's natural form: an itinerary, a syllabus, a runbook, a project plan with owners and deliverables, a research plan.
4. **Write it** in the user's language, opening with the same plain block of 3 to 5 lines (what changes, why this path, what can go wrong) and a small `mermaid` map of where they are, what comes in, and where they end up. Make each step specific enough to act on without more research, ordered by dependency, with timing, resources and a fallback for the decisions that matter. Detail matches the task: a dinner plan stays short. A goal people can check gets criteria with how they will check them, in plain words.
5. **Deliver.** Show the plan in the chat and ask through the question tool: approve it as is (recommended), change something, or save it to a file (a path the user names, or `plan.py path "<topic>"`). Saved plans start with the title and the date, with no frontmatter.

`plan.py check` and the review by another model are for software plans; skip them here unless the user asks.
