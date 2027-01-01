# aio-017 — Problems whose answer stands in a lesson

**Status:** draft v2.
**Repository:** py4aio only. Nothing goes to py4kids (design 020, step "The AI copy in py4kids": it takes no new content).
**Diagnosis:** two independent surveys of both books on main `48c3dbf` (Codex `gpt-6.3-astra`; Opus 5.6): lessons, overviews, reviews and Try-its against all 585 practice problems and both mock tests.

**This plan is public.** It says what is done; where a repair needs an answer of Set B, Set C or a mock, the private brief holds it.

## Goal

The points of a challenge problem, of a mock question, or of a number to be found are earned by the student and not by the copy key.

## The rules

- Teaching a method and then practising it is right. **No theorem, method or library call leaves a lesson,** because nothing may be assessed that was not taught.
- **The copy test.** After the repair: can the deliverable be made by pasting something that the student already has, and renaming? What the student has is the lessons, reviews, Try-its with their keys, **and the solutions of Set A, which the student edition prints,** of this unit and all earlier ones. New numbers pass this test only where a number is the deliverable; where a function or a proof is the deliverable, the demand must change.
- **Set C and mocks** must pass it, with one exception: **a helper** that a lesson builds may be one step of a larger task, when the points lie in the other steps. Each use of the exception is named below.
- **Set B** keeps its many problems that ask for a taught function or proof (about 60): rehearsing the exam's standard tasks is their purpose. Repaired are those where the **asked result** itself is already printed.
- **Set A** is not touched.

## Phase A — mock test r1-001

| Question | The book gives | Repair (problem) |
|---|---|---|
| 5.7 (15 points) | C5 02 §5: the whole proof | Same story, one row of length c, not 1, c > 0, the others normalized. Asked: every entry of the new matrix in terms of the old one; which property survives and where exactly the other fails; how c and the old matrix are found from the new one alone. Symmetry by itself gets few points. The matrix is hypothetical: the cell that later parts use stays |
| 8.1 | C7 02 §2: the same forward pass | The gate returns +1 where its input is at least 0, and -1 otherwise; same rules for the boundary, the type and the number of parameters. 8.2 and 8.3 follow with the new values, 8.4 stays |
| 5.11 (15 points) | C9 overview and 03 "Exam Connections" print the expression to be derived | There the two lines name the topic and no longer the result. The question stays |

With them: answer keys, rubric, `spec` and provenance in the manifest, the string checks of the solution. Points, time and topics as in the blueprint. 5.5, 5.12, 5.13, 7.1 and problem 9 stay: the lesson's part there is a helper.

## Phase B — Set C

| Problem | The book gives | Repair |
|---|---|---|
| F2 p11 | 03 §5, §7: direction and rows; its first step also in two Set A solutions | problem: a fresh direction and rows with one on the line, and one demand more in (c) |
| F7 p13 | 01 §6 example 2: inputs, kernel, table, gap | lesson: other inputs and another positive constant; Checkpoint 6 follows |
| F7 p15 | 01 §5, §6, 02 §6, review 5: all three candidates with verdict | problem: three candidates that meet no lesson example, one of them neither symmetric nor antisymmetric; each needs its own argument. The test against disclosure keeps its strength |
| C2 p13 (b) | 01 §5, and again 03 §2, §7 and C3 02 | problem: a mean loss with a given weight for each row; (a) stays, (c) uses (b) |
| C2 p17 (a), (b) | 03 §4, §8: both update lines | problem: both penalties at once, with coefficients that may be 0; (c) and (d) follow. Equality at the threshold and both one-penalty cases are tested |
| C3 p13 (b) | its own bracket says what the comparison shows | problem: the hint goes, the demand to say which is smaller stays |
| C8 p16 | 04 §6: the same training function | problem: each step gathers the gradients of two halves of the batch before one update (taught in 04 §3), with the scaling that makes it equal to the full batch, and a check of that |
| C9 p18, with p08 and p10 (Set B) | 04 §3 to §6: the same ribbon, scores, pairs, stretch and ratio | problems: one curve of their own for all three, and no more "Session 4's ribbon" |
| C9 p23 | 02 §5: the class | problem: one further method that no lesson has: a model with fewer components made from a fitted one, without a new fit, with its ratios right. The class itself is a helper (also in p22 and p24), and the lesson keeps it: it is the unit's first evidence for that concept |
| C10 p18 (a), (b) | 01 §8: both functions, and the labelled pair | lesson: the fraction on single maps; `np.diff` along an axis on a small array; roughness as formula and words; stacks built in another way. Checkpoint 8.2 follows |
| C10 p20 (a) | 01 §7 example 2 and Checkpoint 7.2: the same number | lesson: other kernels. In (d) `rf` is a helper: the points are the minimal depths and the measured case |
| C11 p13, p14, p17, p18, with p08 (Set B) | 02 and 03: the same split and its scores | problems: one split of their own, with a seed that no lesson uses; same model, settings and metric as taught, and where p13 and p08 sweep, another list of `n_neighbors`. In p14 only the numbers follow; its audit is its own work. The text says that a campaign keeps one split, so that nobody learns to shop for one |
| C11 p15, p18, row on the code excerpt | 04 §3: the finished excerpt | lesson: the repair shown on another function |
| C12 p15 | 02 §2, §3, 03 §1, §2: the derivation in this order | problem: each row has its own penalty, a proposed dual with faults is to be audited, and new witnesses are to be classed. Slack stays linear, and the old bounds are the special case |
| C12 p29 (1) | 05 §4: the same round with its results | lesson: another number of rows and another error; its Try-it is checked |
| B2-024 p18 | 04 §7: the complete procedure | lesson: two steps and the naming on a small table in the plane, the rest in words; the unit's rows no longer there. `torch.cdist`, ties and the empty cluster stay taught |

**Left, by the helper exception:** C5 p16 (c); C12 p30 (1), whose solver is also p13's printed solution (own work: counts of repairs, validation, parts 2 to 5); F3 p13 (a); B2-019 p17; B2-023 p17, p18, p19; C12 p27 (1); C11 p16. The remaining near copies of the surveys in Set C are left for the same reason; the report lists every row that a survey calls a copy, with "repaired" or "left, because".

## Phase C — Set B, asked result printed already

| Problem | Repair |
|---|---|
| F2 p18 (a) | problem: other vectors. The review's numbers are also those of Set A's p05 and stay |
| F3 p11 (c) | lesson 03: 0.7 leaves its list of points |
| F6 p05 | lesson 04, Checkpoint 4: another spectrum, with a tail that matters |
| C1 p17 | lesson 01 §3: other values and another context |
| C2 p11 (c) | lesson 03 §4: both pairs leave the table, the checking cell, the figure and the vector example |
| C3 p07 (c) | lesson 01, the footnote: another curvature |
| C4 p09 | problem: another split, none of lesson 03 §4's |
| C10 p04 | problem: another part of the block is counted; a different width would give the same fraction |
| C10 p05 | problem: another stack of layers, with its options |

C9 p08, p10 and C11 p08: phase B. B2-021 p06 and p08, C9 p20, C12 p07: left; the statement itself gives those values, or the lesson prints another result.

## What follows each change

- **Lesson:** text, code, stored outputs, checkpoint answers, review, overview and Try-its that use the example; anchors in `coverage-map.yaml`; the generated inventory; `test_c2_fitted_tables.py`.
- **Problem:** the solution by an author who has not seen the statement's outline; options and accepted answers; `cases.yaml` with substituted inputs; modules in `tests/independent` and `tests/mistakes`; the row in `parity-audit.yaml` and its review. Item keys stay.
- **Pinned tests and verifiers** keep their strength and get the new values: `verify_training_mutations.py`, `verify_classical_mutations.py`, `test_c8_solution_regressions.py`, `test_c12_solution_regressions.py`, `test_c12_statement_contracts.py`, `test_check_cells.py`, `test_scope.py`, `test_integration.py`. A test that would have to become weaker comes back to the plan.

## Phase D — verification (named)

1. **The copy test, by a person, for each changed part,** by someone who made neither the change nor the survey, with the open book: what must the student supply; what gave it before; what work is left now, after really trying to paste the old answer; does the new version meet another lesson, a Set A solution or a mock. A script that compares code structure, names and numbers proposes candidates; it does not decide. The table goes into the report.
2. Each changed statement solved blind by both reviewers of the content gate.
3. Every number in the prose of a changed notebook compared with a fresh run by someone other than its author.
4. Mock r1-001: blueprint check, points and time; the whole test solved once by an independent solver; answer key made again.
5. Book 1: register verification. Book 2: the statement-contract tests. Both: `cases-check --every-unit`, planted mistakes, `prereq`, `coverage`.
6. Changed blocks and items in the browser's Python, in a py4kids worktree.
7. Generators, editions and `publish_audit` of both books by hand, changed PDF pages read; then `scripts/ci-local.sh --all-books`.
8. `ERRATA.md` only where a statement was wrong; these are improvements, and the report lists them.

## Out of scope

Set B's taught functions and proofs; whether a proof that a lesson works out should count as Set A work (a later plan); near copies; new lessons; Set A; mock r2-001, whose overlap is the taught structure of a model under another contract.

## Plan Review

### Round 1 (99260d5, v1)
- **[codex] gpt-6.3-astra: REJECT. [opus] Opus 5.6: REJECT.** Both confirm the diagnosis and refuse repairs that change data where code or a proof is copied.

All `[FIXED]` in v2: the copy test, with the printed Set A solutions; concrete repairs for 5.7 and 8.1; C2 p13, C8 p16, C9 p23 and B2-024 p18 by the demand and not by numbers; C9 p10, C11 p18 and p15, C10 p04 and p20, C12 p29, C3 p07 added; C11 keeps what it sweeps; C12 p15 with a penalty for each row (Codex) in place of the squared slack (Opus found it right; it would have cost the tested teaching of the bounds); C12 p30 left; verification by a person.
