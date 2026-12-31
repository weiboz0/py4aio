# Plan aio-010 — Second errata batch: the four pilot units

**Status:** v1, in the plan gate.
**Origin:** independent solving and the case pilots of plan aio-006 (units F1, C1, C4, F6 of `aio-ml`).
**Diagnosis (AGENTS.md, 2-way, 2026-12-30):** [codex] gpt-6.3-astra on every item; Claude inline, from the notebooks, on every item, with the numbers of 1, 6 and 7 computed again. The two agree on every one; the fix of 7b is Claude's.
**Repository:** py4aio, stacked on aio-006; mirrored to py4kids afterwards.
**Autopilot** per AGENTS.md.

## Confirmed

"Both" means the statement and the copy of its text in the solution notebook.

| # | Where | Error | Fix |
|---|---|---|---|
| 1 | F6 p07 | `np.linalg.eig` returns `[[6, 2], [1, 5]]`'s eigenvalues already in descending order, so skipping the reorder passes; "unit-length" is scored but not said | `M = [[5, 2], [1, 6]]` (eigenvalues 4 and 7 as returned; 7 and 4 stay the answer), text, code and explanation; "unit-length eigenvectors as columns" |
| 2 | F6 p25 (e) | the shape of `tail_sq` is not given | "with shape `(9,)`"; the order stays free |
| 3 | C1 p03 | the most common label of a 20/20 split is undefined | "if the counts tie, label 0" |
| 4 | C1 p03, p14, p20 | which cutoff wins a tie is not said | "if several cutoffs tie, keep the smallest" |
| 5 | C4 p15 | the refitted model has no name, `cv_means` no container | `best_pipe`, in text and scaffold; "a NumPy array of shape `(6,)`" |
| 6 | C4 p06, p20 | no row lies on the threshold, so `>` and `>=` give the same answers | `temp_c > 66.92` and `mass_g > 0.698`, both values that occur; every correct answer stays (18 hot, 14 faulty; 33 and 28), and `>=` gives 19 and 15; 35 and 29 |
| 7a | C4 p07 | 1-NN, 3-NN and Manhattan 5-NN give the same `preds` | `SEED = 20260852`: `preds` becomes `[0, 1, 0, 0]`, the three wrong methods give `[0, 1, 1, 0]`, and a `train_acc_k1` computed with k = 5 gives 0.95 |
| 7b | C4 p16 | both protocols vote `ok`, so "comparing the two votes' quality" shows nothing | ask about machine **7** instead of 0, with the other 59 as training set, and a given line `rest = np.arange(60) != 7`; raw vote `ok` (4 to 1), scaled vote `faulty` (5 to 0), true status `faulty`; `col_stds`, the explanation and the checks follow |
| 8 | C4 p20 | "(int)" where NumPy integers are accepted, against the strict `int` elsewhere | "an integer (Python or NumPy)" for the four counts |
| 9 | C4 p08, p11, p14, p16 | the containers of scored or required results are open; p11's check reads `X_tr`, `X_val`, `X_te`, which its text does not name | a tuple of four arrays; "a NumPy array" with the shape; the split's names in steps 1 and 2 |
| 10 | F1 p02, p04, p11 | loops are banned with zero points, but the line saying so is missing | the "Banned (zero points)" line of p03 and p07, with comprehensions named, since the check counts them |
| 11 | F1 p13 | `neighbors` is used but never defined | "Call your function on `padded` and store the result as `neighbors`" |
| 12 | F1 p05 | that `SEED` stays unchanged, and that the rolls are integers, is only implied; "one generator, every draw from it" contradicts Tasks C to E | say both in Task D; "Normally one seeded generator; here you also make fresh ones, to test it" |
| 13 | F1 lessons/01 cells 14, 15, 34 | says `int64`; the browser's Python has 32-bit integers | "`int32` or `int64`, depending on the platform"; explicit `astype(np.int64)` stays |
| 14 | C1 p14 (b) | "Some cutoffs flag nothing": a midpoint always flags the largest reading | "Guard against zero denominators"; the solution's explanation too |
| 15 | F1 p11 | the exact bin edges are asserted, not asked for | "for example half-integer edges, 4.5 to 30.5"; the site accepts other right edges, and the solution's assert stays with its own choice |

## Phase A — fixes

- Statements and lesson: one fresh Opus subagent. Solutions: another, from the corrected statements.
- `ERRATA.md` entries for 1, 6, 7a, 7b, 11 and 14. The others are clarifications and need none.
- The scored rows, `cases.yaml`, the independent solutions and the wrong-solution files follow. New wrong solutions: `>=` in C4 p06 and p20; F6 p07 without the reorder; C4 p07 with 1-NN, 3-NN and Manhattan distance.
- Rows whose fingerprint changes are read and accepted again; no scored part of another item changes.

## Phase B — verification (named)

- Every changed solution runs clean; `cases-check`, `parity-audit`, `test_check_cells`, prereq, coverage, hygiene and `overlap-scan --require-corpus` pass.
- The new wrong solutions fail, and did not fail before the fix (shown once, recorded here).
- Both content reviewers solve 1, 6, 7a and 7b blind.
- In py4kids: the two-runtime run of the changed items.
- `ci-local.sh --all-books`, with aio-006 or aio-007 if they are ready at the same time.

## Out of scope

- New problems, renumbering, any change of difficulty, and the units outside the pilot (aio-008).
- Scoring C4 p15 now that its model has a name: aio-008.

## Plan Review

## Content Review

## Post-Execution Report
