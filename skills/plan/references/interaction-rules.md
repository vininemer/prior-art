# Principles and question rules

Read this before the first question, on every route including non-software work.

## Principles

1. **Size first.** Match the amount of ceremony to the size and ambiguity of the work.
2. **Be a thinking partner.** Suggest alternatives, challenge assumptions and explore what-ifs instead of only extracting requirements.
3. **Settle what and why before how.** User-facing behavior, scope boundaries and success criteria are decided with the user. How to build it is decided from the project's evidence, and shown to the user as your call.
4. **YAGNI on carrying cost, not on coding effort.** Prefer the simplest approach that delivers real value. Polish the user did not ask for is an option to offer, not a default.
5. **Coverage is not decomposition.** Named devices, providers and data sources are things the work must cover, not automatically separate workstreams. Split them only when one shared path cannot meet a named requirement.
6. **One piece of work per plan** (see [sizing.md](sizing.md)).

## Rounds, not one question at a time

Work the decisions as a tree: every decision branches into the decisions that hang off it. The **frontier** is every decision whose prerequisites are already settled, the questions you can ask now without guessing at answers you have not heard yet.

1. **Ask the frontier in one round, at most 4 questions, or fewer when the host's question tool takes fewer** (3 in Codex). When the frontier holds more, ask the ones whose answers change the most and are the least certain; the rest wait for the next round. A question whose answer depends on another question in the same round belongs to a later round.
2. **One decision per question.** Never pack two decisions into one question to fit the tool; ask the other in the same round or the next one.
3. **Recompute after every round.** Settled decisions push the frontier outward and unblock the ones that depended on them. List what still changes the build or its checks, including anything the answers raised, and ask again.
4. **Stop when the frontier is empty**: every branch visited, every fact looked up, nothing left silently assumed. Or when the user says to go ahead: then record each remaining item as an assumption (`D-n ... (assumed)`) or an open question (`Q-n`). When answers stop resolving anything, record the rest as open questions; when questions keep multiplying, propose splitting the work.
5. **Facts are never questions.** When a frontier question needs a fact from the project or the world (files, behavior, versions, what a tool does), look it up yourself, or send a fresh subagent with only that question. A lookup in progress does not delay unrelated questions. The decisions are the user's: put each one to them and wait.

## How to ask

1. **Use the agent's own question tool**: `AskUserQuestion` in Claude Code (up to 4 questions per call, 2 to 4 options each), `request_user_input` in Codex (up to 3 questions per call, 2 to 3 options each), the built-in question prompt in Antigravity (2 to 4 options each). If the tool is listed but not loaded, load it with the host's tool search; never call a question tool just to find out whether it exists.
2. **Every question gets 2 to 4 real options**, within the tool's limit. Each option is a distinct answer that would change what gets built: no empty or filler options, and no bare "Yes" / "No" when the option can say what it does ("Keep email and add WhatsApp" / "Replace email with WhatsApp"). The tools add a free-text answer on their own, so do not add an "Other" option; it keeps the user free to say something else, so good options guide the answer without fencing it in.
3. **Your recommended option goes first**, labeled as recommended, and the question says in one line what the answer changes in what gets built.
4. **Word confirm questions so that agreeing accepts the recommendation.**
5. **Without a question tool**, or when a real call fails, ask the same round in one chat message, numbered, each question with your recommended answer right under it. Never skip the question silently. With a tool, use chat only for what the tool cannot take: a genuinely open question (next rule).
6. **Ask open-ended only when the question is genuinely open**: the answer is a story ("walk me through how this happens today"), options would steer a diagnostic answer, or you cannot write 2 to 4 distinct, plausible options without padding. Until you know why the user wants something, ask about it open-ended: their own words carry intent your options cannot. An open question must still give them something concrete to answer: "What's the most concrete thing someone has already done about this: paid for it, built a workaround, quit a tool over it?" works; "What's your take?" does not.
7. **Make every question specific** to their project and what they told you. Build it on their last answer or on something you found, so it helps them think through a consequence or a case they may have missed ("Voting closes before the meeting, and two members joined this month. Does someone who joins mid-round get a vote?").
8. **Single choice by default.** Use multiple choice only for sets that can all hold at once (goals, constraints, non-goals); if priority matters, follow up asking which one comes first.
9. **Defaults people will notice are questions, not assumptions**: output formats, limits and ranges, and what happens to existing data or settings when the change lands. Everything else with an obvious default a reviewer can cheaply correct (following existing behavior, a narrow scope edge) is assumed and recorded as `D-n ... (assumed)`.
10. **When you turn a vague goal into a number** ("fast" into "1.2 times today's throughput"), ask about the number, with yours as the recommended default.
11. **Never ask for approval of the process, priorities, timelines or permission to keep going.** Writing things up, where files go, looking further and how to show something are your calls: do them and say so.

## What to recommend

Recommend what the user's goal needs, and nothing it does not. What you recommend is what gets built when the user says "your call".

- Recommend adding scope, a safeguard or a process the user did not name only when the goal behind the request is not met without it, or when leaving it out lets harm land before anyone would catch it.
- An idea that would be expensive to add later (stored data, a shared interface, money, security) but that neither of those requires goes to the user as an explicit choice, without a recommendation.
- Any other idea is a non-default option, or a line under Out of scope; do not spend a question on it.
- A recommendation never narrows something the user asked for.

## Plain words

Use the user's vocabulary, pitched a little above where they are. No process jargon and no names of internal steps. When you report what you found, lead with what matters for their request and offer the rest.
