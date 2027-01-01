# C11-competition-craft Errata

## Practice p12 solution: lost inline-math delimiters

**Corrected:** 2026-10-27 (Plan 033)

The reasoning cell of `practice/p12_solution.ipynb` wrote six inline formulas with bare parentheses, where `\(…\)` was intended.
Jupyter therefore showed the raw TeX, and the Plan 030 editions printed it literally.

The six spans now use `\(…\)`, matching the cell's `\[…\]` display math.
No other text changed.

The answer, the code and the checks are unaffected.
A scan of every markdown cell in both books found no other cell with this defect.

## Practice p17: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The grader in the statement ran the baseline, both sweeps and the feature decision: the whole selection.
The check cells now apply the printed rules to the student's own log, recipe and two rebuilds.
They do not confirm the scores.
The solution states the selected recipe and score, and its last cell keeps the independent run.
No answer changed.

## Practice p18: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The grader in the statement ran both the raw search and the corrected grid search.
The check cell now tests the student's carve, models, log and files against the printed protocol and against each other.
It does not confirm the raw winner or the grid scores.
The solution states them, and its last cell keeps both searches.
No answer changed.

## matplotlib in the list of allowed imports

**Corrected:** 2027-01-01 (Plan aio-016)

Ten problems allowed it, but the site does not load it for them, and no solution needs it.
It is out of their lists.

## Practice p18: when a cell is `split`

**Corrected:** 2027-01-01 (Plan aio-016)

The text did not say it, and one row of the solution did not fit its own repair.
Both are right now.

## Lesson 04: a function that returned the wrong type

**Corrected:** 2027-01-01 (Plan aio-016)

The submission excerpt returned a bare array, which lesson 01 forbids.
It returns a `pd.Series` with the index of the test rows.
