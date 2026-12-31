# Plan aio-009 — Errata found by the parity audit

**Status:** plan gate and content gate CLOSED (2026-12-30); full gate run ALL GREEN; see the report.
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
| 3 | F3 p18 statement and check | "the" flat point: x = −3 and x = 3 tie | ask for *a* point in (b), reword (c) to match, explain both, accept both |
| 4 | F7 p11 to p18 and p20, C9 p20 and p21 statements (Sets B, C) | the given check cell states what the student must derive (p16: both derivatives; C9: the whole covariance, `eigh`, SVD and projector computation) | the check-cell rule below; full checks stay in the solutions |
| 5 | F6 p25 scaffold | `lam_asc, Q_asc = ...` raises TypeError | `..., ...` |
| 6 | C7 lessons/02 | quotes an output the code does not print; says the course never trains | quote the real output; "We defer gradients and training to C8" |
| 7 | C2 | escaped backticks show literally | remove the escapes |
| 8 | overviews of C1, C4, C5, C6, C7, F6; C2 lessons/01; C3 lessons/02; C4 lessons/03; C5 lessons/01; F7 p07 | practice counts and tables, a wrong cross-reference, broken sentences, a wrong file name; `aio-ml/docs/mocktest-generation.md` says "3-way" gate | per the diagnosis; "2-way" |

`\( \)` and `\[ \]` maths is **not** edited here: the PDFs render it, and aio-005 converts it at export for the site.

| 9 | C9 p22, p23, p24, against C9 lessons/02 §5's `NumpyPCA` | the problems demand an atomic refit, finite intermediate results and max-scaled ratios; the lesson's class sets `self.mean_` before it has validated the rest, checks only its input, and sums raw eigenvalues | **teach them**: the lesson's class computes locally and commits last, checks the covariance and both `eigh` results, and divides by the largest eigenvalue before summing, with the zero-spectrum branch; prose and a short demonstration of a failed refit and of an overflow. Details below |
| 10 | C9 p08, p10, p18; C9 lessons/01 §5; C10 lessons/03; C11 overview and p06; C11 lessons/03 §4 | ribbon references name Session 3 (it is Session 4 §§1, 3); prose inside display maths; "training is beyond this course"; p06 assigned before Session 3; "three accepted changes" (`03craft-c09`, `03craft-c19`, and `03craft-c19`'s "THREE selection decisions") are a baseline and two | per the diagnosis; two, in all three places |
| 11a | B2-019 p09 | the statement returns `(table, positioned)`, the solution only the table | the function returns the table; `positioned = X + table` is a separate top-level result; `np.empty` is allowed; "length and width are positive integers, width even; anything else raises" with the solution's two exceptions named. The solution keeps the literal texts that `test_b2_019_statements.py` mutates (`np.log(10000.0)`, `    return table`), and the statement keeps `10000` and `2i/width` |
| 11b | C12 p13, p30 | the trace at the stopping pass is unstated | "append the objective once after every repaired update, the last one included"; `n_iter` counts it |
| 11c | C12 p09, p11, p12, p13, p30; B2-019 p06 | validation demanded, no exception named | `ValueError` for the listed invalid inputs; p30, which lists none, gets p13's conditions written out; B2-019 p06: `TypeError` for a nonnumeric dtype, `ValueError` for the rest |
| 11d | B2-020 p22 | a code cell asks for an implementation, the task for a written comparison | a markdown prompt in place of both the code cell and cell `ede28204`, which asks for a "training certificate"; the solution still ends with its asserting code cell (`test_b2_020_statements.py`); the audit row becomes `prose` |
| 12a | C8 p09 solution | a comprehension, which its statement bans | five explicit conversions |
| 12b | C9 p16; F3 p14; C4 p19 (c); C12 p12 | `evr_top6` written two ways; `grad` checked but never asked for; "visibly above" for a small margin; a tie rule that cannot apply with 25 members | remove the `dtype` from the solution; ask for it; "slightly above"; drop the parenthesis |

Not errors, on Codex's reading and mine: C4 p19's numbers, and C12 p12's results.

**Added while fixing (same kinds as 6, 8 and 11c, found by the statements' author, 2026-12-30):**
the C6 overview and C6 lessons/01, and C10 p19, say backpropagation or training is beyond the course, although C8 teaches it → "C8 teaches it";
the C11 overview says 24 problems and lists p01 to p18 → list them all;
C12 p09 and p12 ask for "binary labels" while their solutions also reject data with one class → the statements say both classes must be present.

### Item 4: what a Set B or C check cell may hold

- **May:** shape, type and finiteness; relations among the student's own names that the statement or scaffold spells out (`feature_gap`, `a @ K_bad @ a`); outcomes the statement announces (a zero gap, a negative energy); tests that sample the *given* problem.
- **May, for a function or class the student writes:** hand-worked outcomes on small fixtures. They are test results: they show no method and let the student confirm exactness.
- **May not:** a derived closed form or derivative, an answer literal, or a finished computation of a requested array.
- **No hollow checks.** Where a formula goes, a test that reveals nothing takes its place: F7 p14 and p18 check that `x_star` is feasible and that no sampled feasible point has a lower objective; p20 keeps shapes, dtypes and zero residuals and loses `[True, False]` and both reference formulas.
- Labels such as "against reference values" change with the cell.
- F7 p12's Jensen-gap relation stays: the scaffold spells it out in words. It goes on the reviewed list.
- F7 p11 (`Phi_p11` is given, `K_p11` is asked for): `K_p11` is symmetric, and `v @ K_p11 @ v` equals `np.linalg.norm(Phi_p11.T @ v) ** 2` for fixed vectors, the identity its claim 2 prints. p12: `gradient_p12` against central differences of the given `f_p12`, with a tolerance suited to differences.

**Added by Phase B's report over all 53 Set B and C statements with a check (2026-12-30).**
Twelve more expose an answer. Two readings agree on every one: the report's author ([opus]) and [codex] gpt-6.3-astra (12 CONFIRMED).

| Problem | What the check or scaffold gives away |
|---|---|
| F7 p10; C11 p17; C11 p18; F5 p25 | the full solution |
| F5 p21, p22, p23, p24; F7 p06 | the key formula or value |
| F7 p07 | a requested return value |
| C3 p19 | the mapping from trace field to bug. "Do not read this first" does not work on the site |
| B2-019 p11 | the scaffold computes the whole attention in NumPy |

The same rule and the same "no hollow checks" apply. Replacements follow the second reading, kept with the plan's working notes.

### Item 9: how it fits

- C9 session 2 stays at 90 minutes and the unit at 340 (`unit-standards.md`: 60 to 90 per session). To make room, §7 (`c9s2-worked-code`), which mostly repeats §6's reconstruction and projector checks, is cut to what §6 does not show.
- The cells that must agree with the new class: `c9s2-class-contract` (the ratio, the atomic-fit rule), `c9s2-class-notes` (its "three details" and Checkpoint 4), `c9s2-pitfalls` (Pitfall 5 divides by the trace), the answers cell, `review.ipynb`'s fit-state row, the overview's session 2 row.
- The ratio is computed in the order p22 prescribes and checks exactly: `scaled = eigenvalues / scale`, then `scaled[:k] / scaled.sum()`.
- The overflow demonstration explains `np.errstate` at its first use.

## Phase A — fixes

- Statements and lesson prose: one fresh Opus subagent. Solutions: a separate fresh one, from the corrected statements.
- A solution notebook repeats its statement, so every changed statement text changes there too.
- An `ERRATA.md` entry in every affected unit for each wrong answer, broken exercise or exposed answer (1 to 5, 9, 11 and 12a). Typos need none.
- The audit rows whose fingerprints change are re-read and accepted again, and improved where the fix allows: F3 p18, C9 p16 (vary its data), B2-019 p09 (vary the width), every problem of item 4.

## Phase B — verification (named)

- Every changed solution notebook runs clean; statements stay hygienic; the mutation verifiers, `parity-audit`, prereq, coverage and `overlap-scan --require-corpus` pass.
- **Item 4, failing first:** a test compares each statement *check cell* with evidence built from the solution and from the statement **without its check cells** (the leak function otherwise exempts what the statement shows, checks included). The solution's own answer-check cell is left out of the evidence as well, because the solutions repeat the asserts.
  Before the fix the test must flag every problem of item 4. Afterwards the named answer-bearing expressions are gone, and what still matches is a short reviewed list in the test, each entry with its reason under the rule above.
  It then runs over every Set B and C statement of both books as a report, and each hit is judged and recorded here. A hit that exposes an answer joins item 4.
- **Item 9:** the lesson's class passes the behavioural checks of p22, p23 and p24 (failed refit keeps the old state, a covariance that overflows raises, ratios stay finite for huge spectra), and lesson 02's stored outputs are updated.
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

### Rounds 3 and 4 (v3, v4)
**[codex]: APPROVE** on v4, once C12 p30 was diagnosed.

### Round 1 — [opus] Opus 5.6 (2026-12-30, on v2)
**REJECT:** "The diagnoses are sound." Twelve findings, all `[FIXED]`: 1 the leak test could not pass; 2 a written check-cell rule, and F7 p16, C9 p20 and p21; 3 no room in C9 session 2; 4 the cells around the class; 5 p30's conditions; 6 pinned strings; 7 the second cell of B2-020 p22; 8 solution copies; 9 to 12 details.
C4 p18's `s^\*` is not an error: the PDFs handle it, and aio-005 owns the site's maths.

### Round 5 (adc0e1e, v5): CONSENSUS
**[codex]: APPROVE.** **[opus]: APPROVE WITH NITS:** F7 p11 and p12 broke the plan's own rule `[FIXED]` in v6.

## Content Review

Both reviewers solved the changed problems **blind** (statements only) before opening a solution.

### Round 1 (4b0a414)
- **[opus] Opus 5.6: APPROVE WITH NITS.** All 46 problems attempted, 45 with code or a worked answer; every answer agrees with the solution; all 43 changed solutions run clean. Seven findings, all `[FIXED]`:
  F5 p22's check passed the main wrong route; C12 p11's solution demanded an exception its statement did not name; B2-019 p06's solution dropped imaginary parts; C9's lesson class likewise; wording in F5 p23 and B2-020 p22; the leak test covers all 23 problems.
- **[codex] gpt-6.1-terra: REJECT.** Its worked numerical answers agree. Findings on wording and checks, `[FIXED]`: residual signs in F7 p14 and p18; hard votes in C12 p12; `n >= 2` and roundoff eigenvalues in C9 p21 and p22; projectors under tied eigenvalues in C9 p23; score tests in C11 p17 and p18 and the tail comment in F5 p24 and p25 speak of the pinned data only.
  `[WONTFIX]`, each accepted by [codex] in round 2: rules a statement takes from a named session or problem (C12 p11 and p30, C9 p23 and p24); the prescribed draw in F5 p25 (it pins the stream); C9 p22's order of operations (its text prescribes it); booleans and step sizes.

### Round 2 (d703b9a, b11691f)
- **The audit rows** changed by this plan (20 re-reviewed by [codex], 6 of them marked wrong at first): three `[FIXED]` (F1 p11 and p05 no longer observe a draw whose call the statement leaves open; C12 p30 pairs whole centres and exercises `max_iter` and `tol`; B2-019 p09 checks more rows), three `[WONTFIX]` with reasons it accepted. **APPROVE** (1a4307c).
- **[codex]: APPROVE** after seven contracts say exactly which inputs they cover (C12 p09, p13, p30; C8 p09; F7 p06, p10; B2-019 p06; C9 p22).

## Post-Execution Report

**2026-12-30.** Shipped with aio-004 in one pull request.

- **Shipped:** every item of the table above, the twelve further check cells of item 4, `ERRATA.md` entries in the affected units, and `tools/aio/tests/test_check_cells.py`, which keeps answers out of the Set B and C check cells.
- **Verification:** `ci-local.sh --all-books` on 895a05b: ALL GREEN, no skip. Both reviewers solved the changed problems blind, and their answers agree with the solutions.
- **Went wrong on the way:** the first full run failed because the new test opened a book by its path instead of through the registry. A merge of `main` left conflict marks in plan 001 for one commit (4a9dbf7); 895a05b restores the file.
- **Not in this plan:** smaller errors found later, while the scoring and Try-it pilots were written, are collected for a second errata batch.
- **Follow-up:** until the py4kids mirror merges and deploys, the live site still shows the old text.
