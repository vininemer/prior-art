# Approaches

Read this at step 5, once you understand what the user wants and before writing anything up.

## When to lay them out

If several plausible directions remain, propose 2 or 3 concrete approaches, grounded in what the project actually does. Come up with more first and drop the weak ones, including any that work against why the user wants this and any the existing work rules out. If one way is clearly best, skip the menu: say so, and say in a line why the others do not fit.

Use at least one non-obvious angle: inversion (what if we did the opposite?), removing a constraint (what if X were not a limit?), or an analogy from how another field solves it. The first ideas that come to mind tend to vary along the same axis. If an approach would appear in a generic listicle for this kind of problem, sharpen it against what you found in the project or drop it.

When useful, add one deliberately bigger alternative: the adjacent addition or reframing that would most increase usefulness or durability without a disproportionate carrying cost. Present it as a challenger beside the baseline, never as the default. Leave it out when the work is already over-scoped or the request is plainly right.

## What each approach says

- what it is, in 2 or 3 sentences, concrete enough to picture
- what it gains and what it costs
- its main risk or unknown
- when it is the best fit

Keep approaches at the level of mechanism and product shape ("pause as a property of the rule" vs "pause as a filter on events" vs "pause as its own record"), with the trade-offs that matter to the user (coupling, complexity, how hard it is to migrate later). Column names, file paths, class names and data shapes are settled while writing the plan, not here; bringing them forward makes the user decide architecture on shallow research.

When the work is about what the product is (who it serves, its core outcome, its position against other products), the approaches differ on what gets built, not on how.

Say whether each one reuses an existing pattern, extends an existing capability, or builds something new.

## Recommending

Show all approaches first, then recommend. Leading with the recommendation anchors the user before they have seen the alternatives. Recommend the approach that meets the user's goal with the least added scope, and offer anything larger as the alternative it is.

Then ask which way they want to go, as a question in the next round, with your recommendation as the first option. If the user has handed you the how ("your call", or they only talk about outcomes), say which one you are going with and why, and move on; record it as `D-n ... (assumed)` so they can still reject it.

The plan keeps the approaches: the ones considered, what each trades off, which was picked and why.
