# Plan aio-012 — Roll-out 3: scored checks and Try-its for F7, C8, C9 and C10

**Status:** plan gate CLOSED on v3 (2026-12-31).
**Spec:** design 019 v6 D3 to D9 and §3; the mechanisms of aio-006 and aio-007; the Condition and Rules of aio-008 and everything that aio-011 settled (order of choice, swept rules, gate in slices) bind here.
**Repositories:** py4aio, mirrored to py4kids; the browser run, the ledger and the deployment are py4kids only.
**Needs first:** aio-011 merged in py4aio; the branch is then rebuilt on `main`.
**Autopilot** per AGENTS.md.

## Goal

| Unit | Scored items | Rows that change | Try-its: programs / short answers |
|---|---|---|---|
| F7 kernels and convex optimization | 14 | 13 | 7 / 0 |
| C8 neural training | 7 | 2 | 5 / 3 |
| C9 dimensionality reduction | 11 | 11 | 4 / 3 |
| C10 CNNs and transfer | 3 | 2 | 1 / 10 |
| | **35** | **28** | **17 / 16** |

Every row was tried before this plan was written: all 35 references with trial sets, in CPython and in the browser's Python, with the same outcomes, and about 145 trial programs. None becomes `self`. C9 p15, p19 and C10 p25 stay `self`.
**This plan is public** and says what is done, not what an answer is. The authors get the details in a private file.

## Phase A — rows and statements

One fresh Opus author, alone on the table; the coordinator applies the written statement changes by script.

| Item | Trouble | Decision |
|---|---|---|
| F7 p05, p07 | the stated tolerance is never tested near its limit; p07 refuses a list | parts just inside and just outside the limit; `np.asarray` |
| F7 p08 | the sets do not reach every kind of invalid input | four sets |
| F7 p09 | its value part shows nothing at an end point | a separate end-point argument with its own predicate; four sets |
| F7 p10 | an invalid input is tried in two of seven roles; **in the browser NumPy raises no `FloatingPointError`**, so a solution that relies on `np.errstate(..., "raise")` passes in Jupyter and fails on the page | two `raises` parts that go through all seven roles each: a complex array, and a plain list; shapes that broadcast silently for `g_grads`, `h_grads` and `g_values`; seven sets; `digits`. The statement says that computed values are tested with `np.isfinite`, because not every NumPy raises floating-point errors |
| F7 p13 | every part scores a line that the statement prints | `x_p13` varies, with the names sentence; values compared |
| F7 p14, p18 | the data belong to a proof and cannot vary; observes read helpers from the check cell, which a student may delete | printed relations with `property`, self-contained; the bound of the dual value by sampled points stays, in both; any real number type is accepted, or p14's starter says "plain float" as p18's does |
| F7 p15, p17 | data vary and no sentence says so | the sentence; p15 varies its third vector too |
| F7 p16, p20 | typed numbers score full marks | the given points vary (p20: point and multipliers), with the sentence, which adds "do not assert these values before the last answer is set" and says that the claims on optimality concern the printed points; values compared, sizes where the sign is left open; p20's boolean array `presence` |
| C8 p15 | its note asks for a set that the tool refuses; the promised check of the first step | longer histories, and a separate part that observes the updated parameter arrays after one epoch; the statement says that the convergence requirements concern the default run; its function's labels on other seeds stay scored |
| C8 p05, p06 | probe-result line, left from aio-006; p06 never tests labels of a wrong rank | no line: given lines that nobody is asked for; p06 gets labels of wrong rank with the right number of valid entries, and the program that flattens them as a mistake |
| C9 p05, p06, p08, p10, p13, p18 | samples of large arrays; functions called with the printed size only; `==` on rounding gaps; given data read from the student's names | mixtures of all rows; other rows and sizes; bounds; own index arrays; `digits`, `presence` where missing; neutral notes. p13 also tests both factors' shapes and orthonormality, signs free (rescaled columns and rows pass today). p10 keeps `isinstance(..., float)` |
| C9 p16 | data vary, but the text invites typing | the sentence; `presence` |
| C9 p17 | its note tells verdicts; only the first edges observed; slowest item | the note goes, and no `require` repeats it; mixture of all pairs; four `presence` lines; two sets, two parts under printed data as well |
| C9 p22, p23, p24 | a class that never refits, or keeps half of a failed fit, passes | five parts through `setup` take the place of checklist lines: a second fit replaces every fitted array; a failed refit keeps the old ones; a failed first fit leaves the model unfitted, so that `transform` raises; exactly one `np.linalg.eigh` call, and none for a covariance that is not finite. Six sets; every invalid `X` has at least `n_keep` columns and two rows unless its shape is the fault, so that no other error comes first. The statements get F7 p10's sentence on `np.isfinite` |
| C10 p18 | three named answers without `presence`; functions called on one size | `presence`; another shape |
| C10 p22 | "a single expression or literal" allows typed values | the sentence; neutral note |

Unchanged: F7 p19; C8 p05, p07, p09, p14, p21; C10 p06 (`digits` in some). F7 p06 gets a fixture that needs no `combinations`, or the estimate with its reason.
**Counting the `eigh` call:** the statements demand `np.linalg.eigh(covariance)` and say that the checker instruments it. The wrapper passes every argument and keyword on and restores the function in `finally`; the part's name says `np.linalg.eigh`, and the statements add "call it as `np.linalg.eigh`" where they do not say so, because an imported `eigh` cannot be seen.
**Bans:** p23 and p24 ban what their statements ban, sklearn's and scipy's PCA and helpers that use it, and nothing more. p22 says "using NumPy only", so all of sklearn and scipy stays banned inside its class.
In every F7 predicate the tolerance stands as a number, because a student can set the name again.
`presence`: 14 named answers lack it today; 13 get it. C9 p13's pair of distances may be loop variables, so its line names no variable.
**Statement changes:** the names sentence in seven items, in statement and copy; F7 p10, p14, C8 p15 and C9 p22 to p24 as above; the solutions of C9 p05, p06 and p15 write given data as the statement does. Nothing corrects an error.
aio-011's swept rules are applied to every row: every argument changed and another size in each function part; every promise of a statement kept by every set; whole numbers and boundaries tested exactly **and** correct scalings still accepted, or a sentence that rules them out; nothing told by notes, comments, part names or `require`.

## Phase B — cases

As aio-011, by its brief. Authors: F7; C8 with C10; C9. Independent solvers for the same three groups, who see statements and lessons only.

- The trial sets of the research are the start; authors add `survives`, `unreachable` and wrong solutions, eleven of C9 p18's among them.
- **The browser's Python:** `LinAlgError` is a `ValueError`, and `eigh` of a matrix with NaN does not fail there but returns finite eigenvalues. C9 p22 to p24 test "no decomposition when the covariance is not finite", so that both runtimes judge alike. Nor does NumPy raise `FloatingPointError` there, whatever `np.errstate` says. Independent solutions of F7 p10 and C9 p22 to p24 without a finite check, and with `errstate(..., "raise")` in its place, run in both runtimes. They show whether the statement is fair; one that follows the words must pass in both.
- **Time** of a whole warm Check, measured under load: C9 p22 to p24 2.7 to 3.5 s, all others about 1 s or less, and C9 p17 3.6 s in a longer form; its final form has run in CPython only and is measured before it is accepted. Under 5 s on a quiet machine, or a part moves to fewer sets, never below ten cases.

## Phase C — Try-its

As aio-011: statements, strict judgment by the independent solver, then solutions. Authors: F7 with C8; C9 with C10.

**New tasks** (the audit's task repeats a checkpoint, or hands over a practice or mock problem, or needs words):

| Try-it | Clash | New task |
|---|---|---|
| F7 first-order-optimality | p14, p18, the worked example | given the gradient at a candidate and a table of feasible points, which rows break the condition |
| F7 lagrangians | Checkpoint 1 | plans with one "at most" and one "at least" limit: each plan's Lagrangian for two given multipliers |
| C8 manual-backpropagation | Checkpoint 1A | a chain with a weighted sum, an exponential and a squared error: forward values and a slope for every weight |
| C8 trained-mlp | Checkpoint 3B of part 02, p12 | with the gradient function given, one step for each given mini-batch, each loss logged before its update |
| C9 pca | p20 | order the rows along the main axis, from the end where the first row lies |
| C9 truncated-svd-practice | p07, Checkpoint 3, mock 5.14 | which row a given rank rebuilds worst, and its error |
| C9 umap-concept | p17 | three changed distance tables: does the nearest-neighbor graph stay the same? Truth values |
| C9 local-vs-global-structure | p14, mock 6.2 | with each row's true nearest neighbor given: one number for the whole view, the average place that the true neighbors take, and a second view to compare it with |
| C9 covariance derivation | mock 3.1, Checkpoint 2.2, p20 | from a covariance matrix alone: which of several given directions are principal (truth values) |
| C9 pca-black-box-insufficiency | Checkpoint 4.3, asks for a word | which of four stated contract tests a routine's outputs pass: truth values |
| C10 feature-hierarchy | weak, Checkpoint 8, p20, and the receptive-field box of the same part | two maps of different depth: how finely, in input pixels, can a position in each place a pattern |
| C10 resnet-architecture | p15, known by heart | backwards: find the missing number of blocks |
| C10 bottleneck-blocks | Checkpoint 4.1, p04, mock 7.3 | one interior pixel of the input changes: how many positions **can** change after each convolution (geometry given) |
| C10 transfer-learning | Checkpoint 5.1, p11, p17 | audit lines of three builds: which are a frozen trunk with a fresh trainable head |
| C10 tensor-shape-tracing | Checkpoint 8.2 | the smallest and the largest input height that give a stated output height |
| C9 numpy-pca-class | the repair is printed in the lesson and asked in p22 to p24 | after a sequence of fits, some of them failed: the scores that the model gives to a new row (a program) |
| C10 convolution | p06 (d) | readings, an output and several kernels, mirror images among them: which kernel made the output |

**Clearer form, same idea:** F7 kernel-validity, convex-sets and convex-functions (a function, then free witnesses); C8 softmax (many right answers), autograd-training, batch-normalization; C10 model-truncation, layer-freezing (a name that the prefix also catches), cnn-training (numbers of a list, no words).
**As planned:** the other seven. F7 convex-sets also asks for a pair whose blends all stay inside. C8 trained-mlp keeps to a small regression with given mini-batches, away from p15.

- **Free witnesses** are graded by their property, never by value, and the statement says that many are right.
- **Short answers** (16): a number, a truth value or a tuple, with a verify cell that runs without torch. Ten of them stand in C10: each needs a decision, not a formula copied from the line above, and no two in one part ask for the same kind of sum.

## Phase D — verification (named)

Exactly aio-011's Phase D with these numbers: 95 practice items (kind and form), 35 scored items and 33 Try-its solved blind by both reviewers, in slices, with the trial grader; 66 new site keys.
Before each full gate the coordinator works through the written checklist (generators last, ruff, ledger, pinned counts, fixture, browser rows).
Timing of the slowest Checks is repeated on a quiet machine.
`ci-local.sh --all-books` in both repositories, the mirror, deployment, one live check per unit.

## Questions, answered by both reviewers in round 1

F7 p14 and p18 stay scored (the relations need the mathematical work and do not state the pair). Other points in F7 p16 and p20 do not change the problem, given the sentence. `setup` may count `np.linalg.eigh`, which the statements demand. C8 p15's function may be judged by its labels on other seeds.

## Out of scope

- Engine, page and runner changes; package-bound items, whose torch-free halves would need one.
- New problems, changes of difficulty, lesson text beyond the Try-its.
- C11, C12 and the rest of `aio-dl` (aio-013); the errata and repair batch that aio-008 and aio-011 list.

## Plan Review

### Round 1 (4293f4f, v1)
- **[codex] gpt-6.3-astra: REJECT.** All `[FIXED]` in v2: the `eigh` wrapper and the scope of the bans (C9 p22 to p24); labels of wrong rank (C8 p06); the first-step check (C8 p15); factors that are no SVD (C9 p13); the count of changed rows; the bottleneck box's assumptions; two boxes too near to p14 and p22; an extrapolated time; the `presence` exception.
- **[opus] Opus 5.6: REJECT**, after about 90 trial programs. All `[FIXED]` in v2: M1 NumPy's missing `FloatingPointError` in the browser (F7 p10); S1 both kinds in all roles and silent shapes; S2 invalid data hidden behind another error; S3 a failed first fit; S4, S5 F7 p14's bound and number types; S6, S7 two boxes; N1 to N6.

### Round 2 (9dbc411, v2): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** All nine findings closed.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; six nits `[FIXED]` in v3: two box tasks, the `np.isfinite` sentence in C9 p22 to p24, p22's wider ban, one more silent shape, five parts.

## Content Review

**Gate CLOSED (2026-12-31).** Codex gpt-6.1-terra in ten slices, blind first, then four unit packets and four packets on kinds and disclosure; Opus 5.6 by unit (F7; C8 with C10; C9), blind first. All blind answers of both agree with the solutions: 35 scored items, 33 Try-its.

### Round 1 (44f4ef3)
- **[codex] gpt-6.1-terra: REJECT** in all slices. **[opus] Opus 5.6: REJECT** for F7, APPROVE WITH NITS for C8 with C10 and for C9.
- `[FIXED]` Correct work refused: an exact equality in one set of a Try-it on convex functions; huge constant columns in a Try-it of C9; strict Slater points near the limit (F7 p14, p18).
- `[FIXED]` Wrong work accepted: a given vector that no set changed (F7 p13); a sampled segment (Try-it on convex sets); missing validation (C8 p14); invalid differences on the statement's own probe (C8 p21); an omitted entry (C10 p18); a worked solution and sets that skipped one test of the lesson's contract (C9's class Try-it); a small negative logit (C8 softmax).
- `[FIXED]` Shipped texts that told a relation or a bound which the statement does not print: F7 p14 and p18, C8 p21, C9 p08.
- `[FIXED]` Two answers under a permitted reading: pooling size and batch mean in two Try-its of C10; a margin in the sine box.
- `[WONTFIX]` F7 p07 accepts a list; a checklist line asks for the array. F7 p09 does not test a function that reuses its result array; the statement now excludes it.

### Round 2 (57a2628)
- **[opus] Opus 5.6: APPROVE** for C8 with C10 and for C9; **APPROVE WITH NITS** for F7 (rounding room for one witness, `[FIXED]`).
- **[codex] gpt-6.1-terra: APPROVE** for C8, C9, C10; **APPROVE WITH NITS** for F7. Kinds and disclosure: APPROVE for F7, C9, C10; REJECT for C8 with two points: one note `[FIXED]`, the scored function output of p15 `[WONTFIX]`, decided at the plan gate.

### Round 3 (8c00944)
- **[codex] gpt-6.1-terra: APPROVE** for C8; both points closed.

**Follow-ups for the errata batch** (older text): lessons that show functions or values which items ask for; two sentences in C9 p05 and p17; stored numbers in the prose of C9 p06.

## Post-Execution Report

**Done (2027-01-01).** F7, C8, C9 and C10: 35 scored items and 33 Try-its, all solved blind by both reviewers. 66 new site keys, none lost.

- **Full gate:** `scripts/ci-local.sh --all-books` at `ba2ff1b`, **ALL GREEN** in 2 h 8 min: 1,276 and 3,322 tests passed, 437 problems in the register, mutation verifiers 5/5 three times, both books' notebooks and editions. Later commits change only this report.
- **Browser's Python** (node, in a py4kids worktree): 839 of 839 blocks and solutions; 275 of 275 items with cases in `aio-ml`, 6 of 6 in `aio-dl`. The items of C9 and F7 ran again after their planted mistakes changed; the others date from the full run before. The slowest Check is C9 p17 with 2.8 s.
- **PDF:** six pages with new boxes (F7, C8, C9, C10) read by eye.

**Deviations.** Five planted mistakes of C9 depended on freedom that the libraries have (the order of equal values, signs), so they failed other cases in the browser than here. They and three others were rewritten before the full gate.

**Not done here:** no page was opened in a browser for these units (phone width, axe, a Check through the page), and nothing is deployed. By the owner's decision of 2026-12-31 (design 020, added with this pull request) new AI content reaches students with the first AI release from the new setup; its plan holds these page checks.
