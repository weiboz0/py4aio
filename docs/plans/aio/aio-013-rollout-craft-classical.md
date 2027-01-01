# Plan aio-013 — Roll-out 4: scored checks and Try-its for C11 and C12

**Status:** plan gate CLOSED on v3 (2026-12-31).
**Spec:** design 019 v6 D3 to D9 and §3; the mechanisms of aio-006 and aio-007; the Condition and Rules of aio-008, the swept rules and sliced gate of aio-011, and what aio-012 settled bind here.
**Repository:** py4aio only. By the owner's decision of 2026-12-31 books and base code are separated (design 020); no new AI content goes into py4kids. The website's own browser run, id ledger, mirror and deployment belong to that separation's plan and are not part of this one.
**Needs first:** aio-011 and aio-012 merged; the branch is then rebuilt on `main`.
**Autopilot** per AGENTS.md.

## Goal

| Unit | Scored items | Rows that change | Try-its: programs / short answers |
|---|---|---|---|
| C11 competition craft | 14 | 13 | 3 / 9 |
| C12 classical models | 17 | 15 | 8 / 2 |
| | **31** | **28** | **11 / 11** |

Every row was tried before this plan was written: all references with trial sets, in CPython and in the browser's Python, with the same outcomes, and about 185 wrong and 30 right programs over this plan and the next. None becomes `self`; C11 p16, p22 and p23 stay `self`.
The remaining 7 rows and 26 Try-its, all in `aio-dl`, are plan aio-015.
**This plan is public** and says what is done, not what an answer is.

## Phase A — rows and statements

| Item | Trouble | Decision |
|---|---|---|
| C11, all items with a model | the recipe behind reference values is not pinned in the text, so a correct pipeline with another scaler fails; "no supervised model but kNN" is only a checklist line | each statement names the scaler and the settings wherever a reference value depends on them (p05 already does), p17's selection stages included; "any preprocessing" stays only where nothing depends on it. Bans hold what the statement names and no more; p08 bans `.score` for judging the sweep by a checklist line, not in the editor |
| C11 p05, p06, p09, p13 | rows of large tables are sampled; two truth values that are always equal; a Series is compared with its name | every row and label enters, order and index where the statement fixes them, never a name or dtype that it does not fix; `digits`; one part for the pair |
| C11 p07 | predicates read a table of counts; an answer with few values would be scored | data of other sizes, with the names sentence; values compared; row and column sums as a printed relation, integer type and shape kept; `presence` for the table and for the accuracy; comprehensions are allowed unless the statement says otherwise |
| C11 p08, p13, p14 | a prediction function with a constant label, or one that scales the incoming table by itself, passes; a chosen number of neighbors is scored | a part that compares the function **on a slice of the rows** with the printed recipe refitted with the student's own choice; the choice is `presence` and never selected by a shipped text |
| C11 p14 | nothing that it scores is safe under its single set | `SEED` varies, with the sentence; scores by value |
| C11 p15 | predicates repeat the given check cell; an `observe` would read a file | parts on a fresh input of the prediction function and on the table that the student reads back (the statement keeps that line); each part has a wrong program that the given checks let pass, else it becomes a checklist line |
| C11 p17, p18 | enumerable answers in predicates; observes lean on the check cell; a shipped text works out a selection; seeds without ties; a table read back is compared by dtype | `property` where the statement prints the rule, else `presence`, small-denominator scores included; the comparison is rebuilt from the required model and the fixed probe, for fits on tables and on arrays; trials with the check cell deleted; seeds with real ties; values to the stated tolerance |
| C11 p20 | the tool flags a number | the statement prints it inside its mathematics; relations as printed, with `property` |
| C11 p24 | array methods were not banned | those that the statement names |
| C12 p07, p08 | some invalid inputs raise by themselves, so a missing check is not seen | inputs that NumPy accepts silently, each in every role, wrong in one way only; no line for the probe result |
| C12 p11, p12, p13, p30 | the same fault in the roles of training and probe data | the same |
| C12 p30 | its tie rule is tested only between equal rows | a start where two different rows are equally far |
| C12 p09 | two answers equal by contract; the dtype of the probes is never wrong in a case | one becomes a comparison within the stated tolerance; a wrong dtype in each matrix alone, and labels as a column |
| C12 p13, p19, p20, p21, p26, p30 | predicates that test a dtype, or index a returned array, refuse lists | dtype tests stay as `strict` parts where the statement fixes the type (p20's labels), or as a checklist line (p26); the rest goes through `np.asarray` |
| C12 p19, p21 | the first rows or columns of large results are sampled | every row and entry |
| C12 p20 | the near-tie rule was not tested | it is, with data that the review found and tried in both runtimes |
| C12 p21 | the trial data let a program without any selection pass; the text does not say which families are scaled; swapped columns pass; slowest item | the statement pins the preprocessing of each family. One set, whose `require` keeps: each candidate position wins somewhere, an exact tie, at least two families that choose differently from the printed data, no near-tie that is not exact. An answer that all tried data leave the same gets its `survives` reason or a checklist line. Plain values in the fixed order of the clusters |
| C12 p18, p30 | data fixed in prose; the sets changed the shapes that the sentence promises | the names sentence; the shapes of the statement stay |
| C12 p26, p27, p28, p29 | answers without `presence`; a note that compares with the printed data; a tolerance tighter than the statement's; a parameter that the text fixes is varied | `presence`; neutral note; the statement's absolute tolerance (`decimals`); p27's function takes the parameter as an argument, so the sentence says that it works for other values and sizes, and both vary |

Unchanged: C11 p19; C12 p06, p10. Single set with a reason, fewer than ten cases: C11 p05, p15, p19, p20.
**Statement changes:** the recipe's scaler and settings where values depend on them (C11), the preprocessing of each family (C12 p21); the names sentence in C11 p07, p14 and C12 p18, p30; "your function must also work for other …" in C12 p19, p20, p21, p26, p29. C11 p17 and p18 keep their lines that read the files back. Nothing corrects an error.

## Phase B — cases

As aio-012, by its brief. Case authors: C11; C12. Independent solvers for the same two, from statements and lessons only.

- **The browser's Python** has other versions (NumPy 2.0, scikit-learn 1.6, pandas 2.2): each set gives the same outcome in both runtimes, and every trial outside the page loads the runner's `wide_ints`. Nothing relies on `LinAlgError` or `FloatingPointError`.
- C12 p09: for some invalid inputs scikit-learn's own error is enough; for a wrong dtype or other labels the program needs its own check.
- C11's data file is read from the page; no `observe` reads a file, p15 included.
- After the changed sets, parts are counted again (at least ten cases) and times measured again.
- **Time** of a whole warm Check, measured under load: C12 p21 4.4 s, p19 4.1 s, C11 p18 3.8 s, p17 3.4 s, others at most 2.3 s. Design 019 allows 10 s for scikit-learn items. Measured again on a quiet machine.

## Phase C — Try-its

As aio-012: statements, strict judgment, then solutions. Authors: C11; C12.

| Try-it | Clash | New task |
|---|---|---|
| C11 notebook-discipline | p14, Checkpoint 1 | two fresh runs differ in some cells; who reads whom and which cells call a random function are given: which of them certainly need a seed |
| C11 prediction-function-contract | the lesson's own line | two rules, each for part of the rows: one Series that keeps the contract |
| C11 metric-driven-iteration | p17 | a log in which some scores come from another split: which changes are accepted |
| C11 normal-form-answers | a row of the lesson's table | a result with a square root: bring it to the printed normal form, then decode (not the form of mock problem 4.1) |
| C11 api-constraint-compliance | one call does it | for each row the first column above a limit, under a closed ban list |
| C11 colab authoring | p15, asks for words | cells with their types: which names exist after Run All |
| C11 markdown math | free text; p15, p17, p18 | for five source lines: plain text, inline or display (no line of p15 or p18, only lines that every renderer treats alike) |
| C12 margin-and-hinge-loss | p08, worked example | two lines for the same data: the `C` at which their objectives are equal |
| C12 ensemble-learning | p12 | one member's probability is missing: what it must reach, with the threshold, the rule for equality and the answers "already" and "never" stated; and whether it can still change the hard vote |
| C12 k-means | Checkpoint 1, p05 | several labelings, no centroids: all best ones, within a stated tolerance |
| C12 decision-trees | its prediction function is scored in p11 and p28 | the statement fixes the order of the tests, so that one tree is right; it is compared by value, and no prediction function ships |
| C12 model comparison | Checkpoint 6A of lesson 02 | outputs of several models, **each with the model and the method that made it**: which may be read as probabilities and which are only scores, also where both lie between 0 and 1 |

**Clearer form, same idea:** C11 hidden-test, writeup, snippets (not the defect of p18), coding submission, CPU/GPU; C12 bagging and boosting: truth values or counts instead of words.
**As planned:** C12 logistic regression, SVM, split criteria; Lloyd with assignments that are never empty.

## Phase D — verification (named)

- `cases-check --every-unit`, `teaching-check`, `parity-audit`, hygiene, prereq and coverage checks.
- **Both runtimes, by a harness of this branch** (Phase A writes it from the research's scripts): it takes the runner's Python files, `wide_ints` among them, from the public repository weiboz0/py4kids at commit `0769661c` (the live release), by commit and with recorded checksums, into an ignored folder; after design 020 from the pinned `base/`. It runs references, independent solutions, wrong solutions and Try-its, bans and `presence` included, and reports counts and every mismatch. The research's scripts skip Try-its, bans and `presence`, and lean on other worktrees.
- **Leaks without a website:** the local export with sentinels planted in all solutions equals the export without them; distinctive values of Sets B and C are searched in it.
- Content gate: all practice items of both units for kind and form, 31 scored items and 22 Try-its solved blind by both reviewers, in slices, with the trial grader; leak reading of every shipped text.
- `ci-local.sh --all-books` in py4aio; PDF sample pages by eye.
- Page, ledger and live checks: with the new website's first content import, which names these units.

## Questions, answered by both reviewers in round 1

1. C11 p20 is scored by the three printed relations.
2. A shipped text may refit the printed recipe with the student's choice, once the recipe is pinned, and never makes the choice.
3. Another `SEED` does not change C11 p14, given the sentence.
4. C12 p21: one set, with the conditions above and every entry checked.
5. Row and column sums of the count table may be tested; they do not prove the table, so its `presence` line stays.
6. Lessons that show values or whole functions of items go to the errata and repair batch; the affected places are listed privately, and the new boxes do not repeat them.

## Out of scope

- `aio-dl` (aio-015), variants, final flags, the website and its separation, engine changes.
- New problems, changes of difficulty, lesson text beyond the Try-its.

## Plan Review

### Round 1 (4083848, v1)
- **[codex] gpt-6.3-astra: REJECT.** Seven blocking and four further findings, all `[FIXED]` in v2: pinned recipes, promised shapes, sampled rows, answers with few values, validation in every role, C11 p15, a harness for both runtimes, names and dtypes, families in C12 p21, check cells, three boxes.
- **[opus] Opus 5.6: REJECT**, after about 90 trial programs. Three must-fix, nine should-fix and five small findings, all `[FIXED]` in v2; repairs for four of them were tried in both runtimes.

### Round 2 (96a2871, v2)
- **[codex] gpt-6.3-astra: REJECT.** Nine of eleven closed; two `[FIXED]` in v3: where the harness gets the runner; the model comparison's missing evidence.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; five nits `[FIXED]` in v3.

### Round 3 (69c11e2, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** All eleven findings closed. [opus] Opus 5.6 had approved v2; its nits are in v3.

## Content Review

**Gate CLOSED (2027-01-01).** Codex gpt-6.1-terra in seven slices, blind first, two packets on kinds and disclosure, then one packet for each unit; Opus 5.6 by unit, blind first. All blind answers of both agree with the solutions (31 scored items, 22 Try-its), but for one Try-it whose text was unclear.

### Round 1 (8229318)
- **[codex] gpt-6.1-terra: REJECT** in all slices, four of them in part because the slice was not finished. **[opus] Opus 5.6: APPROVE WITH NITS** for C11, **REJECT** for C12.
- `[FIXED]` Wrong work accepted: a split search that skips a feature or a threshold, no gain test, the larger of two tied thresholds (C12 p10, p11); members counted once, `<` for `<=` (C12 p13, p30); a scaler fitted before the folds or put in front of the trees (C12 p21); a wrong `q2` (C12 p29); steps and row limits that are not whole (C12 p07, p11); typed sizes in two Try-its of C11; `ranks` tested only for its kind (C11 p24); row-by-row recursion and `np.frompyfunc` in a Try-it without loops.
- `[FIXED]` Shipped texts that told more than the statement: a note with the sign of an answer (C11 p09); the meaning of a co-clustering entry (C12 p21, p30) and of the centers (C12 p20), which the statements now print.
- `[FIXED]` Unclear texts: "without an error" in "Ready to hand in?", the anchors of C11 p07, the integer in C12 p11, two notes of C12.
- `[WONTFIX]` C12 p21's `require`: it never leaves the build (aio-006). C12 p26 and p29 accept an error below the ninth decimal: values are rounded before they are compared, by design. C12 p12 does not refuse the labels 1 and 2, which its text does not clearly forbid.

### Round 2 (660c935)
- **[codex] gpt-6.1-terra: APPROVE** for C11 and for C12. **[opus] Opus 5.6: APPROVE** for C11, **APPROVE WITH NITS** for C12: one checklist line in p21, `[FIXED]`.
- Known and accepted: C12 p21 does not see `C=100` typed for `C=1` in logistic regression (a checklist line covers it); a recursion that halves the table passes in the alarm Try-it, and its text says so.

**Follow-ups for the errata batch** (older text): lessons that print functions which items ask for (C11 lessons 01 and 03, C12 sessions 1 to 6); when a cell is `split` in C11 p18; "an average of probabilities" in C12 p12; whether `candidates` is a list or a tuple in C12 p28.

### Late repairs, after the gate had closed (192470d, 237683a, a5142f0 to c9b077c): CONSENSUS
The run in the browser's Python and the full gate asked for small changes; both reviewers read all of them.
- `[FIXED]` C12 p20 and p21: a list of labels became int32 in the browser and int64 here, so the verdict depended on the platform. The labels are read as they are, and the statement's `int64` array is what passes in both.
- **[codex] gpt-6.1-terra: REJECT,** then REJECT of the first wording, then **APPROVE** (c9b077c). **[opus] Opus 5.6: APPROVE WITH NITS** (p21 could name the conversion, as p20 does: next errata batch).

## Post-Execution Report

**Done (2027-01-01).** C11 and C12: 31 scored items and 22 Try-its, all solved blind by both reviewers.

- **Full gate, for both plans together (one branch):** `scripts/ci-local.sh --all-books` at `c9b077c`, **ALL GREEN** in 1 h 58 min: 1,276 and 3,322 tests passed, 437 problems in the register, mutation verifiers 5/5 three times, all notebooks and editions of both books. Later commits change only these reports.
- **Two full runs failed before it.** The first: four tests that list the files of B2-021 to B2-024 did not know the new ones. The second: two tables of B2-024 ran past the margin, by 9 and 6 pt; they have other column widths now.
- **Browser's Python** (node, in a py4kids worktree): 850 of 850 blocks and solutions and 317 of 317 items with cases in `aio-ml`; 25 of 25 and 13 of 13 in `aio-dl`. B2-021 p24 ran again after its last change. The slowest Check is C11 p17 with 5.7 s of processor time.
- **PDF:** five pages of C10 to C12 read by eye, four of them with new boxes of C11 and C12.

**Not done here:** no page was opened in a browser for these units (phone width, axe, a Check through the page), and nothing is deployed. Design 020: new AI content reaches students with the first AI release from the new setup; its plan holds these page checks.
