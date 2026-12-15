# State of the Art: which model does each job. One line per role.
# A line is `<role>: <providerInstance>/<model> [option=value ...]`. Only `workers` and
# `reviewers` take several targets, separated by commas: one worker or one reviewer seat each.
#
# The part before the `/` is a T3 provider instance id. `claudeAgent`, `codex` and `antigravity`
# are T3's usual ids for the Claude, Codex and Antigravity instances. If yours differ (for
# example `claudeAgent_2` after adding a second Claude instance), change them here, or ask
# orchestrate to set up roles.md: it reads the instances and models your T3 can run and
# rewrites this file. Option names differ per provider: `effort` on Claude, `reasoningEffort`
# on Codex, `thought_level` on Antigravity.
#
# When a model named here cannot run, orchestrate stops and says so. It never swaps in
# another model on its own.
feature: claudeAgent/claude-opus-5-5 effort=xhigh
refactoring: claudeAgent/claude-opus-5-5 effort=xhigh
bug-fix: claudeAgent/claude-opus-5-5 effort=xhigh
perf-issue: claudeAgent/claude-opus-5-5 effort=xhigh
judgment and prose: claudeAgent/claude-opus-5-5 effort=xhigh
workers: claudeAgent/claude-opus-5-5 effort=high
reviewers: codex/gpt-6.3-astra reasoningEffort=xhigh, antigravity/gemini-4-neon thought_level=xhigh
