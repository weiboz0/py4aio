# Plan aio-009 — Errata found by the parity audit

**Status:** draft v4, for the plan gate. The 2-way diagnosis is complete.
**Origin:** plan aio-004's reviewers read all 249 code items and the teaching sections of 186 concepts.
**Diagnosis (AGENTS.md, 2-way, 2026-12-30):** [codex] gpt-6.3-astra on every item. Claude inline, from the notebooks, on every substantive item: 1 to 5, 9, 11a, 11b (p13 and p30: both solutions append the objective, then test for stopping, so the last pass counts; neither statement says so), 11c (all six problems: none names an exception; the C12 solutions raise `ValueError`), 11d, 12a, and C9 p16 and C12 p12 of 12b. The two agree on every one.
Items 6 to 8 and 10 and the rest of 12b are wording and navigation, checked by Codex.
**Repository:** py4aio, stacked on aio-004; mirrored to py4kids afterwards.
**Autopilot** per AGENTS.md.

## Confirmed

| # | Where | Error | Fix |
|---|---|---|---|
| 1 | F2 p20 solution | the pair (0.5, 4.24) is not Euclidean-equal to (3, 3) | $(0.5, \sqrt{17.75}) \approx (0.5, 4.21)$ |
| 2 | F1 p11 solution and its check | `bins=26` spans the observed totals, 6 to 29, not 5 to 30 | `bins=np.arange(4.5, 31.5)`, and assert the edges |
| 3 | F3 p18 statement and check | "the" flat point: x = −3 and x = 3 tie | ask for *a* point, explain both, accept both |
| 4 | F7 p13, p14, p15, p17, p18, p20 statements (Sets B, C) | the given check cell states what the student must derive | keep shape, type, finiteness and consistency checks; move answer-bearing checks to the solution |
| 5 | F6 p25 scaffold | `lam_asc, Q_asc = ...` raises TypeError | `..., ...` |
| 6 | C7 lessons/02 | quotes an output the code does not print; says the course never trains | quote the real output; "We defer gradients and training to C8" |
| 7 | C2 | escaped backticks show literally | remove the escapes |
| 8 | overviews of C1, C4, C5, C6, C7, F6; C2 lessons/01; C3 lessons/02; C4 lessons/03; C5 lessons/01; F7 p07 | practice counts and tables, a wrong cross-reference, broken sentences, a wrong file name | per the diagnosis |

`\( \)` and `\[ \]` maths is **not** edited here: the PDFs render it, and aio-005 converts it at export for the site.

| 9 | C9 p22, p23, p24, against C9 lessons/02 §5's `NumpyPCA` | the problems demand an atomic refit, finite intermediate results and max-scaled ratios; the lesson's class sets `self.mean_` before it has validated the rest, checks only its input, and sums raw eigenvalues | **teach them**: the lesson's class computes locally and commits last, checks the covariance and both `eigh` results, and divides by the largest eigenvalue before summing, with the zero-spectrum branch; prose and a short demonstration of a failed refit and of an overflow |
| 10 | C9 p08, p10, p18; C9 lessons/01 §5; C10 lessons/03; C11 overview and p06; C11 lessons/03 §4 | ribbon references name Session 3 (it is Session 4 §§1, 3); prose inside display maths; "training is beyond this course"; p06 assigned before Session 3; "three accepted changes" are a baseline and two | per the diagnosis |
| 11a | B2-019 p09 | the statement returns `(table, positioned)`, the solution only the table | the function returns the table; `positioned = X + table` is a separate top-level result; `np.empty` is allowed |
| 11b | C12 p13, p30 | the trace at the stopping pass is unstated | "append the objective once after every repaired update, the last one included"; `n_iter` counts it |
| 11c | C12 p09, p11, p12, p13, p30; B2-019 p06 | validation demanded, no exception named | `ValueError` for the listed invalid inputs; B2-019 p06: `TypeError` for a nonnumeric dtype, `ValueError` for the rest |
| 11d | B2-020 p22 | a code cell asks for an implementation, the task for a written comparison | a markdown prompt; the audit row becomes `prose` |
| 12a | C8 p09 solution | a comprehension, which its statement bans | five explicit conversions |
| 12b | C9 p16; F3 p14; C4 p19 (c); C12 p12 | `evr_top6` written two ways; `grad` checked but never asked for; "visibly above" for a small margin; a tie rule that cannot apply with 25 members | write it alike; ask for it; "slightly above"; drop the parenthesis |

Not errors, on Codex's reading and mine: C4 p19's numbers, and C12 p12's results.

## Phase A — fixes

- Statements and lesson prose: one fresh Opus subagent. Solutions: a separate fresh one, from the corrected statements.
- An `ERRATA.md` entry in every affected unit for each wrong answer, broken exercise or exposed answer (1 to 5, 9, 11 and 12a). Typos need none.
- The audit rows whose fingerprints change are re-read and accepted again, and improved where the fix allows: F3 p18, C9 p16 (vary its data), B2-019 p09 (vary the width), F7's six.

## Phase B — verification (named)

- Every changed solution notebook runs clean; statements stay hygienic; the mutation verifiers, `parity-audit`, prereq, coverage and `overlap-scan --require-corpus` pass.
- **Item 4, failing first:** a test compares each statement *check cell* with evidence built from the solution and from the statement **without its check cells** (the leak function otherwise exempts what the statement shows, checks included). Before the fix it must find all six leaks; afterwards none.
  It then runs over every Set B and C statement of both books as a report, and each hit is judged and recorded here. A hit that exposes an answer joins item 4.
- **Item 9:** the lesson's class passes the behavioural checks of p22, p23 and p24 (failed refit keeps the old state, a covariance that overflows raises, ratios stay finite for huge spectra), and lesson 02's stored outputs and minutes are updated.
- Both reviewers solve every changed problem blind.
- `ci-local.sh --all-books`, together with aio-004's if the two are ready at the same time.

## Out of scope

- New problems, renumbering, or any change of difficulty.

## Plan Review

### Round 1 (9cb0d8e, v1)
**[codex] gpt-6.3-astra: REJECT.**
1. `[FIXED]` P1: the leak test exempts the leaks. → Phase B, evidence without check cells, failing first.
2. `[FIXED]` P1: the 2-way diagnosis was incomplete. → done for every substantive item.
3. `[FIXED]` P2: the lesson's worked PCA is itself unsafe. → item 9 changes the class and the prose.

### Round 2 (49607be, v2)
**[codex] gpt-6.3-astra: REJECT.** Items 1 and 3 closed. Item 2 `[FIXED]`: Claude's diagnosis now covers 11c, 11d and the rest.

## Content Review

## Post-Execution Report
