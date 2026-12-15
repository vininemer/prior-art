# Approaches

Read this at step 5, after the user confirmed the story and criteria and before writing the plan.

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

The how is yours, not the user's: do not ask them to pick. Choose the approach that meets every criterion with the least added scope, record it as `D-n ... (assumed)`, and move on; the reviewer who approves the plan judges the choice. Ask the user only when an approach would change the story or a criterion, and then the contract goes back to them for confirmation.

The plan keeps the approaches: the ones considered, what each trades off, which was picked and why.
