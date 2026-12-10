# Decisions

## Scope of v0.1.0

Context: the build ran without a terminal, using only a Python sandbox and a GitHub API connector. Decision: ship the core (analysis, CLI, Markdown reports, tests, CI, README, LICENSE). Consequence: HTML documents, six sample devices, portfolio, Hypothesis and golden tests, CodeQL and a release are not included.

## Worked example 2 discrepancy

Context: the brief gives discovery_probability(0.31, 5) = 0.843598. Independent computation gives 1 - 0.69^5 = 0.8435974, which rounds to 0.843597. Decision: trust the independent value. Consequence: tests and tools/independent_check.py use 0.843597.
