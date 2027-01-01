# Plan aio-013 — Roll-out 4: scored checks and Try-its for C11 and C12

**Status:** plan gate, v1.
**Spec:** design 019 v6 D3 to D9 and §3; the mechanisms of aio-006 and aio-007; the Condition and Rules of aio-008, the swept rules and sliced gate of aio-011, and what aio-012 settled bind here.
**Repository:** py4aio only. By the owner's decision of 2026-12-31 the AI books get their own website; no new AI content goes into py4kids. Browser run, id ledger, mirror and deployment belong to that separation's plan and are not part of this one.
**Needs first:** aio-011 and aio-012 merged; the branch is then rebuilt on `main`.
**Autopilot** per AGENTS.md.

## Goal

| Unit | Scored items | Rows that change | Try-its: programs / short answers |
|---|---|---|---|
| C11 competition craft | 14 | 13 | 3 / 9 |
| C12 classical models | 17 | 13 | 8 / 2 |
| | **31** | **26** | **11 / 11** |

Every row was tried before this plan was written: all references with trial sets, in CPython and in the browser's Python, with the same outcomes, and about 185 wrong and 30 right programs over this plan and the next. None becomes `self`; C11 p16, p22 and p23 stay `self`.
The remaining 7 rows and 26 Try-its, all in `aio-dl`, are plan aio-015.
**This plan is public** and says what is done, not what an answer is.

## Phase A — rows and statements

| Item | Trouble | Decision |
|---|---|---|
| C11, all items with a model | "no supervised model but kNN" is only a checklist line | ban the families that the statement names, in the editor; trees only where the statement's words cover them; p08 also bans `.score` |
| C11 p05, p06, p09, p13 | only the last rows of large tables are observed; two truth values that are always equal | mixtures of all rows, `digits`; one part for the pair |
| C11 p07 | predicates read a table of counts | data of other sizes, with the names sentence; values compared; row and column sums as a printed relation; `presence`; the two printed anchors are about the printed data |
| C11 p08, p13, p14 | a prediction function with a constant label passes, or a hint tells it apart; a chosen number of neighbors is scored | a part that compares the function with the printed recipe refitted with the student's own choice; the choice is `presence` |
| C11 p14 | nothing that it scores is safe under its single set | `SEED` varies, with the sentence; scores by value |
| C11 p15 | predicates on labels | `property`: the given check cell prints these tests |
| C11 p17, p18 | enumerable answers in predicates; observes lean on the check cell; a shipped text works out a selection; seeds without ties | `property` where the statement prints the rule, else `presence`; self-contained; seeds with real ties; no shipped text selects |
| C11 p20 | the tool flags a number | the statement prints it inside its mathematics; relations as printed, with `property` |
| C11 p24 | array methods were not banned | they are, as the statement says |
| C12 p07, p08 | some invalid inputs raise by themselves, so a missing check is not seen | inputs that NumPy accepts silently; no line for the probe result |
| C12 p09 | two answers equal by contract | one becomes a comparison within the stated tolerance |
| C12 p13, p19, p20, p21, p26, p30 | predicates that test a dtype, or index a returned array, refuse lists | dtype tests become `strict` parts or `presence`; the rest goes through `np.asarray` |
| C12 p20 | no data found that tests the near-tie rule | a checklist line |
| C12 p21 | distances sorted row by row, so swapped columns pass; the slowest item | plain values, because the statement fixes the order of the clusters; one set with 13 parts |
| C12 p18, p30 | data fixed in prose | the names sentence |
| C12 p27, p28, p29 | answers without `presence`; a note that compares with the printed data | `presence`; neutral note |

Unchanged: C11 p19; C12 p06, p10, p11, p12. Single set with a reason, fewer than ten cases: C11 p05, p15, p19, p20.
**Statement changes:** the names sentence in C11 p07, p14 and C12 p18, p30; "your function must also work for other …" in C12 p19, p20, p21, p26, p29. C11 p17 and p18 keep their lines that read the files back. Nothing corrects an error.

## Phase B — cases

As aio-012, by its brief. Case authors: C11; C12. Independent solvers for the same two, from statements and lessons only.

- **The browser's Python** has other versions (NumPy 2.0, scikit-learn 1.6, pandas 2.2): each set gives the same outcome in both runtimes, and every trial outside the page loads the runner's `wide_ints`. Nothing relies on `LinAlgError` or `FloatingPointError`.
- C12 p09: scikit-learn raises `ValueError` itself, so a program without its own checks is right.
- C11's data file is read from the page; no `observe` reads a file.
- **Time** of a whole warm Check, measured under load: C12 p21 4.4 s, p19 4.1 s, C11 p18 3.8 s, p17 3.4 s, others at most 2.3 s. Design 019 allows 10 s for scikit-learn items. Measured again on a quiet machine.

## Phase C — Try-its

As aio-012: statements, strict judgment, then solutions. Authors: C11; C12.

| Try-it | Clash | New task |
|---|---|---|
| C11 notebook-discipline | p14, Checkpoint 1 | two fresh runs differ in some cells, and who reads whom is given: which cells need their own seed |
| C11 prediction-function-contract | the lesson's own line | two rules, each for part of the rows: one Series that keeps the contract |
| C11 metric-driven-iteration | p17 | a log in which some scores come from another split: which changes are accepted |
| C11 normal-form-answers | a row of the lesson's table | a result with a square root: bring it to the printed normal form, then decode |
| C11 api-constraint-compliance | one call does it | for each row the first column above a limit, under a closed ban list |
| C11 colab authoring | p15, asks for words | cells with their types: which names exist after Run All |
| C11 markdown math | free text; p15, p17, p18 | for five source lines: plain text, inline or display |
| C12 margin-and-hinge-loss | p08, worked example | two lines for the same data: the `C` at which their objectives are equal |
| C12 ensemble-learning | p12 | one member's probability is missing: what it must reach, and whether it can still change the hard vote |
| C12 k-means | Checkpoint 1, p05 | several labelings, no centroids: all best ones |

**Clearer form, same idea:** C11 hidden-test, writeup, snippets, coding submission, CPU/GPU; C12 bagging and boosting, model comparison: truth values or counts instead of words.
**As planned:** C12 logistic regression, SVM, decision trees, split criteria, Lloyd.

## Phase D — verification (named)

- `cases-check --every-unit`, `teaching-check`, `parity-audit`, hygiene, prereq and coverage checks; every solution, independent solution and wrong solution in both runtimes by the node scripts of the research.
- Content gate: all practice items of both units for kind and form, 31 scored items and 22 Try-its solved blind by both reviewers, in slices, with the trial grader; leak reading of every shipped text.
- `ci-local.sh --all-books` in py4aio; PDF sample pages by eye.
- Page, ledger and live checks: with the new website's first content import, which names these units.

## Questions for the gate

1. C11 p20: scored by the three printed relations, or `self`? Proposed: scored.
2. C11 p08, p13, p14: may a shipped text refit the printed recipe with the student's own choice? Proposed: yes; without it a constant label passes.
3. C11 p14: does another `SEED` change the problem? Proposed: no, given the sentence.
4. C12 p21: one set with 13 parts, or two at more than 6 s? Proposed: one.
5. C11 p07: row and column sums of the count table as a test: the orientation is printed. Proposed: yes.
6. C11's lessons 02 and 03 and C12's lessons show values or whole functions that items ask for. Proposed: the errata and repair batch, as for the other units.

## Out of scope

- `aio-dl` (aio-015), variants, final flags, the website and its separation, engine changes.
- New problems, changes of difficulty, lesson text beyond the Try-its.

## Plan Review
