# Plan aio-011 — Roll-out 2: scored checks and Try-its for C2, C3, C5 and C6, and the Try-its of C1 and F6

**Status:** plan gate CLOSED on v4, content gate CLOSED (2026-12-31).
**Spec:** design 019 v6 D3 to D9 and §3; the audit tables of aio-004; the mechanisms of aio-006 and aio-007; the rules and lessons of aio-008 (its Phase A Condition and Rules bind here, word for word).
**Repositories:** py4aio, mirrored to py4kids; the browser run, the ledgers and the deployment are py4kids only.
**Needs first:** aio-008 merged in py4aio. The branch is then rebuilt on `main`, and warnings and counts are listed again.
**Autopilot** per AGENTS.md.

## Goal

The units on linear models, gradient descent, embeddings and neural networks get scored code problems with "Try other values" and a Try-it after each taught concept. C1 and F6, whose problems are scored since aio-006, get their Try-its.

| Unit | Scored items (audit) | Self-checked code | Try-its |
|---|---|---|---|
| C2 | 15 | p15 | 7 |
| C3 | 12 | p19 | 4 |
| C5 | 1 (p21) | those bound to gensim | 6 |
| C6 | 14 | p15 | 7 |
| C1 | done | | 9 |
| F6 | done | | 6 |
| | **42** | | **39** |

C4 p15, left to this plan by aio-008, was looked at again and stays `self` (below).
32 Try-its are programs and 7 short answers (C1 2, C5 5). Counts may shrink where Phase A finds that an item cannot be scored safely.

## Phase A — the rows first

One fresh Opus subagent, alone on the table. Every row meets the Condition of aio-008 before its unit gets cases.

**Order of choice for a row that gives too much** (from aio-008's gate, where the first choice settled every hard case):

1. **Vary the data and compare plain values.** If prose fixes the data, the statement first says "Use the names …, not their numbers: your code must also work for other values." A given `rng` may vary in the same way.
2. A predicate that states only a relation **which the statement prints**, or a bound on a rounding gap, with its `property`.
3. A checklist line with `presence`.
4. If only lines that the statement prints are left: `self`.

**Answers with few plausible values** (labels, verdicts, counts, a chosen k, an accuracy) of Sets B and C are never scored, under substituted inputs either (design 019 D5; the audit tool refuses them): always 3.
**This plan is public.** It says what is done with a row, not what its answer is; the authors get the details in a private file.

**Decided rows** (tried by the reviewer with `cases-check` in a private copy unless marked "to try")

| Item | Trouble | Decision |
|---|---|---|
| C2 p21 | hand work and computed work in one problem | `X`, `y` vary, with the names sentence and "Predictions, residuals and MSE use `beta_solve_p21`". By value: gram, rhs, beta_solve, pred, resid, mse; the gap a bound. All hand answers, exact coefficients and `*_check` names: `presence` lines "for the printed data" |
| C2 p24 | relations rewritten as formulas | 2, with `np.asarray`: the null equation (any nonzero integer multiple is right), normal equations, orthogonality to `z`, the family by the student's own names. Predictions and residuals of the family by value over other `t_grid`s (they do not depend on the chosen multiple); norms a `presence` line. The statement says "predictions minus targets" |
| C2 p20 | "ValueError when numerically singular": **in the browser NumPy never raises `LinAlgError`** but returns NaN, so a solution that only catches the error passes in Jupyter and fails on the page | a checklist line; the statement adds that a result that is not finite must raise too. An independent solution that only catches the error proves the line. The scored `raises` parts are those that do not need NumPy's own error |
| C2 p16 | its audit note tells a verdict | the note goes; the verdict stays a `presence` line |
| C3 p13 | its audit note tells a verdict | the note goes, and no `require` repeats it |
| C3 p15 | factors and recurrence written out | 1: `eta` and `n` vary, with the sentence; traces, factors and `eta_fixed` by value; `scale` a `presence` line |
| C3 p16 | its audit note tells a diagnosis | the note goes |
| C3 p17 | only `starts` is a name; (c) stands in prose | Given `start_c` and `rates_c`, and (c) reworded to use them; `first6_03` by value over ten sets; `finals` and the labels `presence` |
| C3 p14 | one answer cannot be told from another by its value | that one a `presence` line |
| C6 p08 | | `h1`, `y` by value |
| C6 p09 | small whole numbers | 2 with `property`; `rng` varies for `frac_in` |
| C6 p13, p14 | hand labels cannot be scored; sampled points | `rng` varies, with the sentence; `frac_in` by value; labels `presence` lines that say they are read off the student's own unit; p14's unit tested on all on/off patterns of its detectors |
| C6 p16 | invented numbers score full marks | Given `sigma = 0.5` and `C = 100`; the text says `SEED` where it said the number; `factor`, `pred_stds`, `sim_stds`, `fixed_final` by value; `sigma_fix` a `presence` line. If a reviewer finds the problem changed: `self` |
| C6 p17 | | `verts` and `rng` vary, with the sentence; hull weights by value |
| C6 p21 | whole-number weights and scores | 2: one part for `w` and `b` together, scores as printed (`w · P + b`), each with `property` |
| C5 p21 | an unstable `argsort` passes on short arrays | sets of 40 or more scores with ties |
| C4 p15 | its answers are accuracies, means of accuracies and a chosen k | stays `self`, with that reason in the row |

Sets avoid values that the printed solution holds. A name that becomes Given comes with "do not assign to it again" where the problem invites that (C3 p15, C6 p16).
Printed already, so no leak: C3 p15's factor formula, C2 p24's `pinv` call, C6 p14's half-integer requirement, C6 p17's centroid.

**`presence`:** 73 named checklist answers have none (C2 38, C3 21, C5 3, C6 11), counted by the tool's own rule (`cases.py`). They are counted again after the rows are settled; the number must be 0. F6 p25 has its `presence`; a second line that opens with the same name is reworded.

**Bans:** 27 rows (C2 p05 to p10, p13; C3 p05 to p10, p13, p14, p16 to p18; C6 p05, p08 to p10, p13, p14, p16 to p18) say that `@` or `.T` cannot be scanned; they can (`matmul`, `transpose`, `method:dot`). They become bans by aio-008's rule. C2 p14, p17 and p18 ban them for one part only: checklist lines.

**Notes count as shipped text** (also C6 p07's). The table is public, so no note, `single_set` or `reason` tells a verdict of Sets B and C either.

**Swept through every row from the start** (each cost a gate round in aio-008):

- a part that observes a student's function, or a long stored array, covers **every** row or entry, as a seeded mixture ("mixed together" in its name) or in slices that miss none. Known: C2 p05, p18; C3 p05, p06, p09, p13, p14; C6 p05, p07, p13, p14, p18;
- no text rearranges to the formula of an asked answer over the student's own results;
- each method that a statement demands and no part can test has a truthful checklist line in the statement's words;
- a ban has the scope that the statement gives it, and is run against starter and solution;
- lists are accepted for arrays; floats stay floats; a limit on closeness, size or conditioning that the statement does not state must be shown to refuse no answer that a student could give, or is stated;
- no sentence for authors ("scope to scan") stands in a line that students read.

**Statement changes** are written down with file, cell and exact words, and applied by script to the statement and its copy in the solution. No Set B or C answer in `ERRATA.md`, a commit message or this plan.

## Phase B — cases

As aio-008 Phase B, by its brief (`complete: true`, whole-number ranges, wrong solutions, a separate independent solver for each unit who sees statements and lessons only). One case author each for C2, C3 and C6; C5's one item goes with C6.

- **Independent solutions, two more kinds:** for each item with a `raises` part, one that follows only the statement's words; for each item whose data were fixed in prose, one that uses the student's hand results where the statement allows it. Both run in both runtimes.
- **Time**, measured on the references in the browser's Python: C3 p18 1.3 s a run, C6 p10 0.6 s, C2 p17 and C3 p14 0.25 s, all others at most 0.2 s. The whole warm Check, printed run and observations included, stays under 5 s on this machine. No set changes a step count or a sample size. **Never fewer than ten cases:** the author counts printed parts and varied parts times sets. C3 p18 has four varied parts, so three substituted sets; if its Check passes 5 s, a further observation of the same runs makes up the number.
- **Memory:** C6 p10 builds about 32 MiB per layer; the peak is reported beside F5 p13's.
- **Randomness:** where the statement leaves the order of draws open, only properties are observed.
- **`digits`** wherever a value can pass 1e6 or a run diverges, and where the default sixth decimal lies on a rounding boundary. The number of steps alone is no reason: runs of 300 to 2,000 converging steps were bit-identical in both runtimes.

## Phase C — Try-its

As aio-008 Phase C: statements by one author for two units (C1 with F6, C2 with C3, C5 with C6), solutions, cases and wrong solutions by another, independent solutions by a third. Before the solutions are written, the independent solver says for each box whether a student who skipped the section could answer it; a box that is "weak" goes back first.

- **No box repeats a checkpoint or hands over a problem of Set B or C or of the mock test r1-001.** The author and both reviewers compare each task with those texts by reading; the tool's comparison of code does not see it. Tasks of the audit that are replaced:

| Try-it | Clash |
|---|---|
| C1 supervised-vs-unsupervised, bias-variance-intuition | Checkpoints 2 and 5 |
| C1 clustering-concept | p17, p22 |
| C1 accuracy-precision-recall, f1-macro | p10 and p18; p11 |
| C1 class-imbalance | p12, mock 1.4 |
| C1 overfitting, train-test-split | p19 and p23; p20 |
| C2 sparsity; the normal equations; the pseudoinverse | p15 (c); p20 and p21; p24 |
| C3 gradient-descent, learning-rate, stochastic-gd | p04, p07, p10, p17; p08 |
| C5 tokenization, embedding-matrices | Checkpoint 1 of parts 01 and 02 |
| C5 nearest-neighbor-search, gensim-usage | mock 6.2, p09, p16; mock 5.3, p13, Checkpoint 4 |
| C6 decision-boundaries-geometric, weight-init-variance | p09, p13, Checkpoint 4; p12, p16, Checkpoint 5, mock 2.3 |
| C6 perceptron, relu-activation | p14, p21 |
| F6 svd, low-rank-approximation, eigenvalues-eigenvectors | p10; p12; mock 3.1 |

- Every function box says that the code must work for other values. No box asks for what the grader cannot see, unless a line says that it is not checked.
- **Short answers have one accepted form:** a number, a truth value, or a tuple of these (`tryits.py`), computed by a verify cell. C5: tokenization as an ordered tuple of counts or truth values for given texts; word-embeddings as a number or the index of a given option, worked out from given data; embedding-matrices and similarity-matrices as tuples of numbers; gensim-usage as a tuple of what given lookups return. C1: two tuples of coded choices from tables with one right answer each.

## Phase D — verification (named)

Exactly aio-008's Phase D, with these numbers: all 86 practice items of C2, C3, C5 and C6 (kind and form), all scored items and all 39 Try-its solved blind by both reviewers. And:

- **The gate runs in slices of at most ten items from the first round, with the trial grader for both reviewers** (`grade.py`, two correct and three wrong programs for each item).
- Before the content gate, the coordinator runs the full `tools/aio/tests` once and the three generators last; before the full gate, `ruff`.
- The browser-Python run comes before the full gate, with the slowest Check and the largest memory reported.
- The site part: ledger (78 new keys: an item and a panel for each Try-it), leak scan, the phone-width test of aio-014 on the new pages, one Try-it and one scored item of each unit in a browser.
- `ci-local.sh --all-books` in both repositories; the mirror; deployment; one live check per unit.

## Out of scope

- Engine, page and runner changes: a gap is a finding with its own plan.
- New problems, changes of difficulty, lesson text beyond the Try-its.
- The runner's missing `LinAlgError` (a finding for its own plan; no item merged so far depends on it: searched 2026-12-31).
- F7, C8 to C12 and the rest of `aio-dl` (aio-012, aio-013).
- The older lesson faults listed in aio-008's follow-ups: an errata batch of their own.

## Plan Review

### Round 1 (56efd76, v1)
- **[codex] gpt-6.3-astra: REJECT.** Nine findings, all `[FIXED]` in v2: C3 p17 has no names to vary; C2 p21's two contracts; answers told by notes and part names; clashes with practice and mock test; C5's answer forms; times, case minimum and digits; C2 p24's relations; C4 p15; the count of `presence`.
- **[opus] Opus 5.6: REJECT**, after trying the ways in a private copy. M1 to M4, S1 to S7, N1 to N6 `[FIXED]`: C2 p21; names for C3 p17 and C6 p16; NumPy's missing `LinAlgError` in the browser; C5's answers; 73 `presence`; C4 p15; wrong programs with full marks; 27 bans; samples; `digits`; clashing tasks.

### Round 2 (v2)
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; `[FIXED]` in v3: C2 p24's family by value, C3 p13's note, the number of sets, C6 p07's note, names that must not be assigned again.
- **[codex] gpt-6.3-astra: REJECT.** Six of nine closed. `[FIXED]` in v3: answers with few plausible values are not scored under substituted inputs either (C3 p17, C6 p13 and p14, C4 p15); the plan itself gave answers away.

### Round 3 (v3)
- **[codex] gpt-6.3-astra: REJECT.** All closed but one trace of an answer in the plan's own text, `[FIXED]` in v4.

### Round 4 (v4): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** **[opus] Opus 5.6: APPROVE WITH NITS** stands from round 2, its nits folded.

## Content Review

Every scored item and Try-it was solved blind by both reviewers, in slices, and graded with trial programs from the first round on; all blind values agree with the solutions.
Before the gate, independent solvers judged the 39 Try-its strictly: 9 of them went back to their authors because a student could answer them without the section.

### Round 1 (C2 and C3 at eee048a, the others up to e3fa532)
- **[opus] Opus 5.6: APPROVE WITH NITS**, all six units. **[codex] gpt-6.1-terra: APPROVE WITH NITS** for C3's problems and F6's Try-its, **REJECT** for the other slices.
- All `[FIXED]` unless noted:
  - Wrong work that passed: a function that ignores an argument (C2 p08) or has the number of rows typed in; almost-whole numbers (C6 p09); a detector just off its boundary (C6 p13); overwritten matrices and one null vector of two (Try-its of C6 and C2); given data read from the student's own, changeable names (C6 p18, p21).
  - Correct work that failed: a large multiple of a null vector (C2 p24); a set that broke its statement's promise (C2's lasso Try-it); starters without NumPy (three in C1).
  - Honesty: data that vary where a statement invites hand work (names sentence in ten items); substituted tables that were no fits of their data (C2 p10, p14); hand work that had been worded away (C6 p16) or is not checked (four Try-its); evidence called proof (two Try-its of C1).
  - Texts that told too much: a bound in `require` (C6 p17), comments on sets.
  - `[WONTFIX]` [codex] C5 p21's three ticked values: few plausible values are checklist lines by design; the lines now say what the student confirms. A norm scaled by 1e8 (C2 p24) is no case to serve.
- Each kind of fault was then searched in all items of the six units.

### Round 2 (e3fa532) and round 3 (5ae174b): CONSENSUS
- **[codex]: APPROVE**, every slice. **[opus]: APPROVE**, every unit but C6, where it found that the new boundary tests refused right detectors scaled by 0.1 or 1/3 (rounding). `[FIXED]`: C6 p13 and p14 ask for the numbers of the constraints as they stand; APPROVE with that sentence.

### Follow-ups, older than this plan (own errata and repair plan)
- The printed tables of C2 p10 and p14 are no fits of the seeded data at the stated strengths; a repair changes printed answers.
- Six items of merged units let an ignored argument pass, eight a typed size (F1 to F6); some `require` lines of merged units tell a result.
- Lessons of C2 and C3 hold code that practice items ask for; C3 p10, p13, p14, p15 and p17 have loose or telling sentences.
- NumPy in the browser raises no `LinAlgError`.

## Post-Execution Report

**Done (2026-12-31).** C2, C3, C5 and C6: 42 scored items and 24 Try-its; C1 and F6: 15 more Try-its. 78 new site keys, none lost.

- **Full gate:** `scripts/ci-local.sh --all-books` at `1ea85fe`, **ALL GREEN** in 2 h 37 min: 1,276 and 3,322 tests passed, every notebook run, 437 problems in the register, mutation verifiers 5/5 three times, all editions built. Later commits change only this report.
- **Browser's Python** (node, in a py4kids worktree): 822 of 822 blocks and solutions; 222 of 222 items with cases in `aio-ml`, 6 of 6 in `aio-dl`. One Try-it of C5 was run there only through the page, and the rows of C6 p13 and p14 date from before their last change of wording.
- **Page:** a Try-it and a scored item in each of ten units, phone width, axe; the slowest Checks take 4.4 to 4.7 s the first time and 2 s or less after that; no disclosure found in the export.
- **PDF:** three pages with new boxes read by eye.

**Deviations.** Statement changes were applied by script from the row author's list. Nine Try-its were reworked before the gate. Two detectors in C6 keep the constraints' numbers as they stand, because stricter tests refused correct scalings.

**Not done here:** the site part is not merged in py4kids. By the owner's decision of 2026-12-31 (design 020, one website from a shared repository) the AI copy there takes no new content; these units reach students with the first AI release from the new setup. The py4kids worktree keeps ids, rows and browser specs for it.
