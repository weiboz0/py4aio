# Plan aio-010 — Second errata batch: the four pilot units

**Status:** plan gate and content gate CLOSED (2026-12-30); `ci-local.sh --all-books` green in py4aio 2026-12-31.
**Origin:** independent solving and the case pilots of plan aio-006 (units F1, C1, C4, F6 of `aio-ml`).
**Diagnosis (AGENTS.md, 2-way, 2026-12-30):** [codex] gpt-6.3-astra on every item; Claude inline, from the notebooks, on every item, with the numbers of 1, 6 and 7 computed again. The two agree on every one; the fix of 7b is Claude's.
**Repository:** py4aio, stacked on aio-006; mirrored to py4kids afterwards.
**Autopilot** per AGENTS.md.

## Confirmed

"Both" means the statement and the copy of its text in the solution notebook.

| # | Where | Error | Fix |
|---|---|---|---|
| 1 | F6 p07 | `np.linalg.eig` returns `[[6, 2], [1, 5]]`'s eigenvalues already in descending order, so skipping the reorder passes; "unit-length" is scored but not said | `M = [[5, 2], [1, 6]]` (eigenvalues 4 and 7 as returned; 7 and 4 stay the answer), in the text, task 3, the code, the explanation, `quad_max`, the independent solution and the mistake string that holds the old diagonal; "unit-length eigenvectors as columns" |
| 2 | F6 p25 (e) | the shape of `tail_sq` is not given | "with shape `(9,)`"; the order stays free |
| 3 | C1 p03 | the most common label of a 20/20 split is undefined | "if the counts tie, label 0" |
| 4 | C1 p03, p14, p20 | which cutoff wins a tie is not said | "if several cutoffs tie, keep the smallest" |
| 5 | C4 p15, p11 | the refitted model has no name, p15's `cv_means` no container | `best_pipe`, in text and scaffold; "a NumPy array of shape `(6,)`" |
| 6 | C4 p06, p20 | no row lies on the threshold, so `>` and `>=` give the same answers | `temp_c > 66.92` and `mass_g > 0.698`, both values that occur; every correct answer stays (18 hot, 14 faulty; 33 and 28), and `>=` gives 19 and 15; 35 and 29 |
| 7a | C4 p07 | 1-NN, 3-NN and Manhattan 5-NN give the same `preds` | `SEED = 20260852`: `preds` becomes `[0, 1, 0, 0]`, the three wrong methods give `[0, 1, 1, 0]`, and a `train_acc_k1` computed with k = 5 gives 0.95 |
| 7b | C4 p16 | both protocols vote `ok`, so "comparing the two votes' quality" shows nothing | ask about machine **7** instead of 0, with the other 59 as training set, and a given line `rest = np.arange(60) != 7`; raw vote `ok` (4 to 1), scaled vote `faulty` (5 to 0), true status `faulty`; `col_stds` (2.4279, 1.1807, 1167.75), the scaffold comments, part (a)'s row numbers, the explanation and the checks follow. The explanation quotes the class means of the 59 training rows (100485 and 100774 Pa) and says so |
| 8 | C4 p20 | "(int)" where NumPy integers are accepted, against the strict `int` elsewhere | "an integer (Python or NumPy)" for the four counts |
| 9 | C4 p08, p11, p14, p16 | the containers of scored or required results are open; p11's check reads `X_tr`, `X_val`, `X_te`, which its text does not name | a tuple of four arrays; "a NumPy array" with the shape; the split's names in steps 1 and 2 |
| 10 | F1 p02, p04, p11; F1 p03, C4 p05 to p09, p16, p18, p20 and F6 p08 | loops are banned with zero points, but the line saying so is missing; in the second group the line is there and does not name comprehensions, which the check counts | the line, or the word, in the scaffold comments too (C4 p07, p08, F6 p08); in F6 p08 it stays inside "Banned inside `frob`" |
| 11 | F1 p13 | `neighbors` is used but never defined | "Call your function on `padded` and store the result as `neighbors`" |
| 12 | F1 p05 | that `SEED` stays unchanged, and that the rolls are integers, is only implied; "one generator, every draw from it" contradicts Tasks C to E | say both in Task D; "Normally one seeded generator; here you also make fresh ones, to test it" |
| 13 | F1 lessons/01 cells `c4882dcc`, `43d92e38`, `82ff8512`; p08 solution, "`A` is `int64`" | says `int64`; the browser's Python has 32-bit integers | "`int32` or `int64`, depending on the platform"; explicit `astype(np.int64)` stays |
| 14 | C1 p14 (b) | "Some cutoffs flag nothing": a midpoint always flags the largest reading | "Guard against zero denominators"; the solution's explanation too |
| 15 | F1 p11 | the solution asserts exact bin edges; the statement does not say what the bins must do | "with exactly one bin for each possible total (5 through 30, so 26 bins), whether or not that total was rolled". The edges themselves are a scored Set C answer and are not named |

## Phase A — fixes

- Statements and lesson: one fresh Opus subagent. Solutions: another, from the corrected statements.
- `ERRATA.md` entries for 1, 6, 7a, 7b, 11 and 14 (new files in C1 and C4). The others are clarifications and need none.
- **Audit rows and cases.** Every row whose fingerprint changes is read and accepted again. Named, because no check would point to them:
  - F6 p07: a `survives` reason for `resid_max` (as `bridge_gap` in p25), and its checklist line "the pairs may arrive in the right one" goes.
  - C4 p16: `np.array_equal(np.vstack([q, X_rest]), Xs)` holds for machine 0 only. It becomes `np.array_equal(np.insert(np.asarray(X_rest), 7, q, axis=0), Xs)`: `q` put back as row 7 gives the table.
    (Changed while building: `Xs[7]` counts as a leak and `np.delete(Xs, 7, ...)` as working out the answer. It never reads `rest`, a name that a correct solution may use again.)
    `rest` joins the inputs; `single_set`, two mistakes and both independent solutions name row 0.
  - C4 p15 and p11: `slots` and `names` change with `best_pipe`; p15 stays `self`.
- **Wrong solutions** in `tools/aio/tests/mistakes/`: `>=` in C4 p06 and p20, and F6 p07 without the reorder.
  Not C4 p07: its `preds` and `train_acc_k1` are checklist lines (design 019 D5), so `cases-check` cannot see 1-NN or 3-NN there, and Manhattan distance is already listed and caught.
- `material-inventory.yaml` is regenerated.

## Phase B — verification (named)

- Every changed solution runs clean; `cases-check`, `parity-audit`, `test_check_cells`, prereq, coverage, hygiene and `overlap-scan --require-corpus` pass.
- The three new wrong solutions fail `cases-check`, and passed before the fix (shown once, recorded here).
- C4 p07: with the new seed, 1-NN, 3-NN, Manhattan distance and a `train_acc_k1` with k = 5 each fail the solution notebook's own answer check, and passed it before.
- A search for the old values (the old matrix, 67.0, 0.7, row 0, the old `col_stds`) finds none left in these problems, prose included; the content reviewers get the list. C4 lesson 01's own `mass_g > 0.7` example is correct and stays.
- Both content reviewers solve 1, 6, 7a and 7b blind.
- In py4kids: the two-runtime run of the changed items.
- `ci-local.sh --all-books`, with aio-006 or aio-007 if they are ready at the same time.

## Out of scope

- New problems, renumbering, any change of difficulty, and the units outside the pilot (aio-008).
- Scoring C4 p15 now that its model has a name: aio-008.

## Plan Review

### Round 1 (de87988, v1)
- **[codex] gpt-6.3-astra: REJECT.** P1 `[FIXED]`: the before-and-after proof of 7a cannot be had from `cases-check`. P2 `[FIXED]`: p16's predicate holds for machine 0 only.
- **[opus] Opus 5.6: REJECT.** All 15 diagnoses hold and every number of 1, 6, 7a and 7b reproduces. M1 `[FIXED]`: as P1. M2 `[FIXED]`: item 15's wording gave away a scored Set C answer.
  S1 to S4 and N1 to N5 `[FIXED]`: named rows and stale prose, cell ids, comprehensions in ten more statements.

### Round 2 (5bbcd21, v2)
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; item 10's list compared with every row that bans comprehensions: exactly these 13. Three nits `[FIXED]`: p16's predicate, scaffold comments, the scope in F6 p08.
- **[codex] gpt-6.3-astra: APPROVE.** Both findings closed, no new one; the numbers of 1, 6, 7a and 7b reproduced.

## Content Review

**Proofs (Phase B, 2026-12-30).**
- On da23203, `cases-check` calls the three new wrong solutions right ("every part still has its right value"); on 3e808d4 all three are caught.
- C4 p07, the solution notebook's own answer check: 1-NN, 3-NN and Manhattan 5-NN, and `train_acc_k1` with k = 5, pass the old one and fail the new one (`[0, 1, 1, 0]` against `[0, 1, 0, 0]`; 0.95 against 1.0).
- Old values are left only in `ERRATA.md` and in separate, correct examples (C4 lesson 01, `review.ipynb`, p01).

### Round 1 (36ad11c)
- **[codex] gpt-6.1-terra: REJECT.** **[opus] Opus 5.6: APPROVE WITH NITS.** All blind values match the solutions. The points of both, together:
  1. `[FIXED]` Must Fix: C4 `ERRATA.md`, p16 (Set C) told how the two votes relate.
  2. `[FIXED]` Must Fix: F1 `ERRATA.md`, p11 (from aio-009) printed the construction of the bins, a scored Set C answer.
  3. `[FIXED]` Every `ERRATA.md` of both books searched for Set B and C answers: also F2 p20, F3 p18, F5 p21 to p24, F7 p06, p07 and p20, C9 p20, C11 p12 and C12 p20. None in `aio-dl`.
  4. `[FIXED]` F1 p11 solution: the check asserts one bin for each possible total, not exact edges; integer edges 5 to 31 pass, `bins=26` fails.
  5. `[FIXED]` C4 p16 solution: the scaled vote is right for this machine; which protocol is better in general needs more held-out machines.
  6. `[FIXED]` C1 p14 solution: F1's denominator is never zero because the largest training reading belongs to a faulty part.

### Round 2 (f53f4f8)
- **[codex] gpt-6.1-terra: REJECT.** Its four findings are closed. New: F7's ERRATA.md speaks of "the inactive constraint" of p20 → `[FIXED]`, although p20's own check says that there is at least one of each kind.
- **[opus] Opus 5.6: APPROVE** (f53f4f8). All ERRATA files read against the sets; 17 choices of bins tried on F1 p11's check. C4 p16's part (d) stays as worded, by both reviewers.

### Round 3
- **[codex] gpt-6.1-terra: APPROVE.** CONSENSUS.
- Afterwards [opus] read every shipped text of the 40 scored Set B and C items of the pilot units (plan aio-008, round 2). One hit, `[FIXED]` as it proposed: C4 p21's first part listed all four columns, and so gave the checklist answer `n_features_after`. It observes the new column only; the second part compares the others.

## Post-Execution Report

**2026-12-31.** Released together with aio-006 and aio-007.

- **Shipped:** all fixes of Phase A in F1, C1, C4 and F6, with the three new wrong solutions, and the leak in C4 p21 that the later reading found.
- **Beyond the plan:** every `ERRATA.md` of both books was searched for answers of Sets B and C, and the entries that gave one away were reworded. Some had already been public.
- **Proofs:** recorded under `## Content Review`.

**Verification**

- `bash scripts/ci-local.sh --all-books` in py4aio at `de35989` (2026-12-31): **ALL GREEN**, exit 0. The root suite 1,276 passed; `tools/aio/tests` 3,322 passed, 160 skipped; both books' notebooks, checks, mutation verifiers, `overlap-scan --require-corpus` and all editions passed.
  A first run stopped at step 2 because `site/ids/` had not been copied from py4kids; `de35989` brings the ledgers.
  The 160 skipped tests are exactly those that need py4kids' runner (`test_site_tryits`, `test_site_cases`, `test_case_runs`, `test_site_runnable`). They passed in py4kids on the release branch before its last test fix (`2d6cdcc8`).
- The two-runtime run in py4kids agrees on all scored items, the changed ones included.

**py4kids, 2026-12-31.** `scripts/ci-local.sh --all-books` at `236fa8ae` (py4aio `24839b61` mirrored): **ALL GREEN**. Python tests 7,505 passed (2 skipped) and 85; site vitest 928, runner vitest 144; Playwright 500, offline 40, test-hooks build 10, reference solvers 5.
A first run, at `e6623dc9`, failed one offline test: the audit counted a runner frame's document that the browser dropped with its page as not answered from the caches. It could not be brought back in 22 repeats. The audit now excuses exactly that case (`236fa8ae`; [codex] gpt-6.1-terra APPROVE in round 3, [opus] Opus 5.6 APPROVE WITH NITS, folded).
By hand on the same commit, because the CI leaves aio content out: `browser-runs.sh --check` (all 763 and 25 programs run; all 73 and 6 items with cases agree in both runtimes) and the six site suites of `tools/aio/tests` (245 passed).
The Python, contest and ACSL bundles equal those of schema 3.4.0, stamps aside.

**Not done when this was merged:** the deployment and the live check.
