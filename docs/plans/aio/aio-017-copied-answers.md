# aio-017 — Problems whose answer stands in a lesson

**Status:** draft v1.
Diagnosis: two independent surveys of both books on main `48c3dbf` (Codex `gpt-6.3-astra`; Opus 5.6). Each read lessons, overviews, reviews and Try-its against all 585 practice problems and both mock tests. Nothing here goes to py4kids.

## Goal

A challenge problem, a mock question, or a number that a lesson has already printed is worth its points again. A student who only copies from the lesson does not get them.

## The rule

- Teaching a method and then practising it is right. What is taught stays taught: **no theorem, method or library call leaves a lesson**, because nothing may be assessed that was not taught.
- A repair changes the example, not the lesson's content: other data, another function of the same kind, another number. Only where the lesson must show exactly this does the problem change.
- **Set A** repeats taught routines on purpose and is not touched.
- **Set B** keeps its many problems that ask for a function or a proof which the lesson works out (about 60). They are practice of the exam's standard tasks. Here only those are repaired whose **numbers** are printed already.
- **Set C and mocks** must ask for something that no lesson gives.

## Phase A — mock test r1-001

| Question | The lesson gives | Repair |
|---|---|---|
| 5.7 (15 points) | C5 lesson 02 §5: the whole proof, symmetry and unit diagonal, entry by entry | the question asks another claim of the same area and weight, which follows from the taught facts but is proved nowhere in the book: what happens to both properties when one row is not normalized |
| 8.1 | C7 lesson 02 §2: the same forward pass under another class name | another activation that is taught, with its own behavior at the boundary |

Points, time and topics stay as the blueprint has them. Everything around a changed part (later parts, solution, scoring) follows.

## Phase B — Set C

| Problem | The lesson gives | Repair |
|---|---|---|
| F2 p11 (b), (c) | 03 §5, §7: the same unit vector and four of the five rows | lesson: other numbers |
| F7 p13 | 01 §6 example 2: the same inputs, kernel, table and gap | lesson: other inputs and another constant in the kernel |
| F7 p15 | 01 §5, §6, 02 §6, review 5: all three candidates with verdict | problem: three other candidates of the same kinds |
| C2 p13 (b) | 01 §5: both gradient functions, same names | lesson: one function that returns the gradient for one row, and the mean in words and formula |
| C2 p17 (a), (b) | 03 §4, §8: both update lines, and one shared entry with the same strength | lesson: other numbers in the pitfall; problem: the combined penalty, so that both lines must be joined |
| C3 p13 (b) | its own statement: the bracket says what the comparison shows | problem: the bracket goes |
| C8 p16 | 04 §6: the same data, network, seed, rate and epochs | lesson: other data |
| C9 p18 (b), (d) | 04 §3, §5: the same ribbon with its scores and the pair | lesson: another ribbon (see C9 p08) |
| C9 p23 | 02 §5: the whole class | lesson: a class with the same life cycle for centring and scaling, and PCA's steps as functions; p22 (Set B) gains by it too |
| C10 p18 (a), (b) | 01 §8: both functions and the same pair of stacks, labelled | lesson: the fraction of active cells as code, roughness as formula and picture, on other stacks |
| C11 p13 (c) to (e), p14 (b), (c) | 02 and 03: the same table, split, seed and scores | problems: another split and seed, and another knob to sweep; p08, p16 and p17 follow where they use the same numbers |
| C12 p15 | 02 §2, §3, 03 §1, §2: the whole derivation in this order | problem: the primal with the squared slack, so that each step is made anew |
| C12 p30 (1) | 06 §5: the whole function with the repair of empty clusters | lesson: an empty cluster raises an error, and the repair is described in words; p13 (Set A) keeps its statement |
| B2-024 p18 | 04 §7: the same rows and features | lesson: other rows |

C5 p16 (c) needs one helper that a lesson shows, inside a larger task: left.

## Phase C — Set B, numbers printed already

F2 p18 (a) (review question 12: other numbers there); F6 p05 (Checkpoint 4 of lesson 04: another matrix); C1 p17 (lesson 01 §3: other heights); C2 p11 (c) (lesson 03 §4: both pairs leave the table); C4 p09 (lesson 03: another split); C9 p08 (lesson 04 §5: one ribbon for both p08 and p18); C10 p05 (problem: another stack of layers); C11 p08 (with phase B); C12 p07 (lesson 01 §5: other rows).

## What follows each change

- **A lesson's example:** text, code, stored outputs, checkpoint answers, review questions and Try-its that use its numbers; `tools/aio/tests/test_c2_fitted_tables.py` for C2. Its replacement must not meet another problem: a script compares the new numbers and function names with all statements and solutions of the unit and the later ones.
- **A problem's statement:** solution by an author who has not seen the statement's outline, options or accepted answers, test cases, independent solutions, planted mistakes, the row in `parity-audit.yaml` and its review. Item keys stay.
- **Coverage:** each concept, and each library call that a problem needs, is still taught before it. Checked by the book's checks and read by both reviewers.

## Phase D — verification (named)

1. The two surveys' rows for the changed problems, looked up again by someone who did neither the change nor the survey: no copy is left, no new one has come.
2. Each changed statement solved blind by both reviewers of the content gate.
3. Every number in the prose of a changed notebook compared with a fresh run by someone other than its author.
4. Mock r1-001: blueprint check, points and time; the whole test once by an independent solver.
5. `cases-check --every-unit`, the planted mistakes, `prereq`, `coverage` and the register for both books; the changed blocks and items in the browser's Python, in a py4kids worktree.
6. Generators, editions and `publish_audit` of both books by hand, changed PDF pages read; then `scripts/ci-local.sh --all-books`.
7. `ERRATA.md` gets an entry only where a statement was wrong (C3 p13). The others are improvements, listed in the report.

## Out of scope

- Set B's taught functions and proofs, and the near copies (about 60 rows): they stand in the surveys. Whether a proof that a lesson works out should count as Set A work is a question for a later plan.
- New lessons, new problems, Set A, `aio-dl` beyond B2-024 p18, and mock r2-001: its overlap with the lessons is the taught structure of a model, with another contract.

## Plan Review
