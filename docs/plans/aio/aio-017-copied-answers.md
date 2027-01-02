# aio-017 — Problems whose answer stands in a lesson

**Status:** plan gate CLOSED on v5 (2027-01-01).
**Repository:** py4aio only. Nothing goes to py4kids (design 020, step "The AI copy in py4kids": it takes no new content).
**Diagnosis:** two independent surveys of both books on main `48c3dbf` (Codex `gpt-6.3-astra`; Opus 5.6): lessons, overviews, reviews and Try-its against all 585 practice problems and both mock tests.

**This plan is public.** It says what is done; where a repair needs an answer of Set B, Set C or a mock, the private brief holds it.

## Goal

The points of a challenge problem, of a mock question, or of a number to be found are earned by the student and not by the copy key.

## The rules

- Teaching a method and then practising it is right. **No theorem, method or library call leaves a lesson,** because nothing may be assessed that was not taught.
- **The copy test.** After the repair: can the deliverable be made by pasting something that the student already has, and renaming? What the student has is the lessons, overviews, reviews, Try-its with their keys, **the statements of all other problems,** **and the solutions of Set A, which the student edition prints,** of this unit and all earlier ones. New numbers pass this test only where a number is the deliverable; where a function or a proof is the deliverable, the demand must change, or the ready-made version must leave the lesson while the method stays.
- **What must pass it: each demand that the tables of phases A, B and C change or add.** It is judged on that demand, by a person (phase D 1), not by counting a problem's scored parts: those also hold checks of steps that the lesson builds and the problem uses, and written work that no check sees. Existing checks stay.
- **What may stay as it is,** in Set C and the mocks: a step that a lesson builds and a larger task uses (a helper, scored or not); a mock question of five points that tests recall or one library call (5.2, 5.6, 5.8); an exact restatement of a rule of the contest, and the finding of a breach of it (the CPU/GPU boundary in C11's write-ups, which the coverage map wants practised). The report names each one that a survey or a review of this plan calls a copy, with its own reason.
- **Set B** keeps its many problems that ask for a taught function or proof (about 60): rehearsing the exam's standard tasks is their purpose. Repaired are those where the **asked result** itself is already printed.
- **Set A** is not touched.

## Phase A — mock test r1-001

| Question | The book gives | Repair (problem) |
|---|---|---|
| 5.7 (15 points) | C5 02 §5 and its Try-it key: the proof, and how lengths are read off a raw matrix | Same story: one row is its unit vector times c, c > 0 and not 1. Asked: every entry of the new matrix in terms of the old one, and where exactly each property holds or fails; **then a small case of its own,** three tokens, in which the diagonal is withheld: what of c and of the old entries is still certain, with a proof, and what is not, with two cases that look alike. Most points lie there. (On the large matrix of this question the withheld diagonal could be found again, by an argument above its level.) The matrix is hypothetical: the cell that later parts use stays |
| 8.1 | C7 02 §2: the same forward pass | The gate returns +1 where its input is at least 0, and -1 otherwise; same rules for the boundary, the type and the number of parameters. 8.2 and 8.3 follow with the new values, 8.4 stays |
| 5.11 (15 points) | C9 overview and 03, and the statement of C9 p12: the expression to be derived, with the route | The question gives the identity and asks for a consequence: at the same cut, compare the relative squared error of the matrix with that of its Gram matrix, and prove which is never larger. Overview, lesson and p12 stay |
| 5.13 (5 points) | C9 03: the whole selection line, the only blank | The rank must meet two budgets, for the matrix and for its Gram matrix, the second clearly the stricter, and the question asks which one decided, a tie included. The matrix's own curve is supplied; 5.14 follows with the new rank |

With them: answer keys, rubric, `spec` and provenance in the manifest, the string checks of the solution. Points, time and topics as in the blueprint. 5.5, 5.12 and 7.1 stay: shapes, spectrum and independent copies are work of their own. Problem 9 scores the submission around a given starter.

## Phase B — Set C

| Problem | The book gives | Repair |
|---|---|---|
| F2 p11 | 03 §5, §7: direction and rows; its first step also in two Set A solutions | problem: a fresh direction and rows with one on the line, and one demand more in (c) |
| F7 p13 | 01 §6 example 2: inputs, kernel, table, gap | lesson: other inputs and another positive constant; Checkpoint 6 follows |
| F7 p15 | 01 §5, §6, 02 §6, review 5: all three candidates with verdict | problem: three candidates that meet no lesson example, one of them neither symmetric nor antisymmetric; each needs its own argument. The test against disclosure keeps its strength |
| C2 p13 (b) | 01 §5, and again 03 §2, §7 and C3 02 | problem: a mean loss with a given weight for each row; (a) stays, (c) uses (b) |
| C2 p17 (a), (b) | 03 §4, §8: both update lines | problem: both penalties at once, with coefficients that may be 0; (c) and (d) follow. Equality at the threshold and both one-penalty cases are tested |
| C3 p13 (b) | its own bracket says what the comparison shows | problem: the hint goes, the demand to say which is smaller stays |
| C8 p16 | 04 §6: the same training function | problem: each step gathers the gradients of two parts of the batch before one update (taught in 04 §3). The parts differ in size and in their share of classes, so that each needs its weight and neither can stand for the whole; compared are the gathered gradients before the update with those of the full batch, because Adam hides a wrong factor. The mutation that clears gradients late must still fail |
| C9 p18, with p08 and p10 (Set B) | 04 §3 to §6: the same ribbon, scores, pairs, stretch and ratio; the metric and both searches as code | problems: one curve of their own for all three, with a parameter that measures length along it, and no more "Session 4's ribbon". p18 besides: its metric weighs intruders by their true place and lost neighbours by their place in the view, because their bare numbers are equal; the search for pairs and the stretch are helpers |
| C9 p23 | 02 §5: the class | problem: one further method that no lesson has: a model with fewer components made from a fitted one, without a new fit, with its ratios right. The class itself is a helper (also in p22), and the lesson keeps it: it is the unit's first evidence for that concept |
| C9 p24 | 02 §5, §6: the class and the projector, and nothing else is asked | problem: the cut goes through a repeated eigenvalue: two right fits may then keep different subspaces, and may not when the whole block is kept. To show on a case of its own, with reasons; comparing two fitted models is a helper, with unequal sizes and unfitted models as named cases |
| C10 p18 (a), (b) | 01 §8: both functions, and the labelled pair | lesson: the fraction of active cells stays as the worked mean over two axes; `np.diff` along an axis on a small array; roughness as formula and words; stacks built in another way. Checkpoint 8.2 follows. The share itself stays in p18 as a helper; its numbers are new, and the roughness and the judgment are the work |
| C10 p20 (a) | 01 §7 example 2 and Checkpoint 7.2: the same number | lesson: other kernels. In (d) `rf` is a helper: the points are the minimal depths and the measured case |
| C11 p13, p14, p17, p18, with p08 (Set B) | 02 and 03: the same split and its scores | problems: one split of their own, with a seed that no lesson uses; same model, settings and metric as taught, and where p13 and p08 sweep, another list of `n_neighbors`. In p14 the flow is a helper; its audit is its own work. p18's raw draft must still look better by accuracy than by macro-F1; the seed is not chosen by any score. The text says that a campaign keeps one split, so that nobody learns to shop for one |
| C11 p15, p17, p18, rows 3 and 4 | 04 §3, and an option of Set A's p01: the finished excerpt; 04 and review: the formula with its reading | lesson: the excerpt's repair shown on another function. Problems: the excerpt is of a function with a line of the contract that p01's lacks. In p15 and p18 the formula to be repaired is another taught metric, not F1, with other faults; p17 keeps its metric and fills the formula with its own run's values for each class |
| C11 p16, submissions 1 and 2 | 01 §5 and review: the same two functions with their diagnosis | problem: two other breaches of the same contract |
| C12 p15 | 02 §2, §3, 03 §1, §2: the derivation in this order | problem: each row has its own penalty, above 0. The chain is asked for briefly; the points lie in the audit of a proposed dual, whose faults need different reasons, and in classing new witnesses, one of which a common penalty would class otherwise. Slack stays linear, and the old bounds are the special case |
| C12 p29 (1) | 05 §4: the same round with its results | lesson: another number of rows and another error, not that of its Try-it either |
| B2-024 p18 | 04 §7: the complete procedure | lesson: two steps and the naming on a small table in the plane, the rest in words; the unit's rows no longer there. `torch.cdist`, ties and the empty cluster stay taught |
| B2-019 p17 | 04 §3, §4: the same row of tokens | lesson: another row of tokens, with its probes |

**Left, by the helper exception:** C5 p16 (c); C12 p30 (1), whose solver is also p13's printed solution (own work: counts of repairs, validation, parts 2 to 5); F3 p13 (a); B2-023 p17, p18, p19; C12 p27 (1). The remaining near copies of the surveys in Set C are left too.

## Phase C — Set B, asked result printed already

| Problem | Repair |
|---|---|
| F2 p18 (a) | problem: other vectors. The review's numbers are also those of Set A's p05 and stay |
| F3 p11 (c) | lesson 02, the list of points and its checker: 0.7 leaves them |
| F6 p05 | lesson 04, Checkpoint 4: another spectrum, with a tail that matters |
| C1 p17 | lesson 01 §3: other values and another context |
| C2 p11 (c) | lesson 03 §4: both pairs leave the table, the checking cell, the figure and the vector example |
| C3 p07 (c) | lesson 01, the footnote: another example, in which the other coordinate sets the limit |
| C4 p09 | problem: another split, neither the running one of lesson 03 nor one of its §4 |
| C10 p04 | problem: a share that depends on the width and that the table of 02 §5 does not hold, for example with the normalization's parameters |
| C10 p05 | problem: another stack of layers, with its options |

C9 p08, p10 and C11 p08: phase B. B2-021 p06 and p08, C9 p20, C12 p07: left; the statement itself gives those values, or the lesson prints another result.

## What follows each change

- **Lesson:** text, code, stored outputs, checkpoint answers, review, overview and Try-its that use the example; anchors in `coverage-map.yaml`; the generated inventory; `test_c2_fitted_tables.py`.
- **Problem:** the solution by an author who has not seen the statement's outline; options and accepted answers; `cases.yaml` with substituted inputs; modules in `tests/independent` and `tests/mistakes`; the row in `parity-audit.yaml` and its review. Item keys stay.
- **Pinned tests and verifiers** keep their strength and get the new values: `verify_training_mutations.py`, `verify_classical_mutations.py`, `test_c8_solution_regressions.py`, `test_c12_solution_regressions.py`, `test_c12_statement_contracts.py`, `test_check_cells.py`, `test_scope.py`, `test_integration.py`. A test that would have to become weaker comes back to the plan.

## Phase D — verification (named)

1. **The copy test, by a person, for each changed part,** by someone who made neither the change nor the survey, with the open book: what must the student supply; what gave it before; what work is left now, after really trying to paste the old answer; does the new version meet another lesson, a Set A solution, another statement or a mock. A script that compares code structure, names and numbers proposes candidates; it does not decide. The table goes into the report.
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

### Round 2 (026257f, v2)
- **[codex] gpt-6.3-astra: REJECT:** five must-fix (5.7 and the Try-it key; 5.11 and the statement of C9 p12; 5.13; C9 p18's metric; C11's formula and p16), three should-fix. All of round 1 closed but two rows.
- **[opus] Opus 5.6: REJECT:** two must-fix (C8 p16's equal halves; C9 p24), four should-fix, nits. C12 p15 accepted, with conditions.

All `[FIXED]` in v3.

### Round 3 (19926a2, v3)
- **[codex] gpt-6.3-astra: REJECT:** C11's excerpt in a Set A option; p17's formula and the declarations; helpers against partial credit. It finds both new mock proofs sound.
- **[opus] Opus 5.6: REJECT** for one sentence: on the mock's own matrix the withheld diagonal can be found again, so "not determined" would be a wrong key. With a small case of its own: APPROVE WITH NITS, no further round.

All `[FIXED]` in v4.

### Round 4 (35666d5, v4)
- **[codex] gpt-6.3-astra: REJECT,** for the three rules as worded (a majority of scored parts, every mock question, quoted declarations) and C10 p18's share of active cells. All changed repairs are found sound.

`[FIXED]` in v5: the copy test is asked of each demand that this plan changes or adds, and what may stay is named by kind. `[WONTFIX]` 5.2, 5.6 and 5.8 change: recall and single calls are what such questions test.

### Round 5 (cfdcea0, v5): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE WITH NITS;** the nit is in. [opus] Opus 5.6 had asked for no further round after v3's one sentence.

## Content Review

### Phase D 1 and D 3, before the gate
- **Copy test,** by someone who made neither the surveys nor the changes, with the old sources pasted and run: 28 of 32 rows passed. `[FIXED]` mock 8.3 (the lesson's old readout still passed: now "at least one" decision), F7 p13 (one question more), C11 p15 and p18 (the excerpt of one was the answer of the other). `[WONTFIX]` B2-019 p17: the lesson's model and loop stay close; new are the row of tokens and its probes. It is a helper case, and its points lie in putting taught parts together.
- **Numbers:** no wrong number, no wrong key, no gap in a proof; three stale sentences and eight wordings `[FIXED]`.
- **Mock r1-001 solved whole and blind:** 39 of 39 closed parts agree. 5.7 was too long and is shorter now.

### Round 1, texts and solutions (uncommitted state of 16:00)
- **[opus] Opus 5.6, two reviewers: APPROVE WITH NITS** twice. All blind answers agree.
- **[codex] gpt-6.1-terra, two parts: REJECT** twice. Its blind answers agree where it finished them; the computed values of C8, C9 and C11 it did not work out.
- `[FIXED]` [codex must] C9 p24: nearly equal variances made two conditions contradict. Other tables are described now, and the answer is a function that is graded on six tables; before, the answer `[1]` passed.
- `[FIXED]` [opus should] Mock 5.7 and C11 p16 named a part of their own answer; C12 p15 was longer than its 45 minutes.
- `[FIXED]` [codex should] Mock 8.1's input type; the fixed sign in the check cells of F7 p13 and p15.
- `[FIXED]` Nits of both: carried errors in the rubric, a starter line in F2 p11, C9 p23's citation, provenance of C9 p18, C12's review question 10, and wordings.
- `[FIXED]` Found by the owner of the checks: pinned values inside loops ran on other data (C9 p18, F7 p15); mock 8.1's key did not tell a strict gate from the right one.

### Round 2 (fc67533)
- **[opus] Opus 5.6, on the checks and the changed texts: APPROVE WITH NITS,** with its own right and wrong programs.
- **[codex] gpt-6.1-terra: REJECT** on the texts (one check cell) and on the checks (F2 p11). It worked out the numbers of C9 p08, p10, p18 and C11 p08, p13, which agree; those of C8 p16, C11 p15, p17, p18 rest on Opus's blind solution.
- `[FIXED]` [both] F2 p11: `same_side` was judged by the student's own `worst`, so a wrong one carried a wrong grouping through.
- `[FIXED]` [opus should] C9 p24's tables left out just the printed pattern; C11 p08, p13 and p14 trusted a list that a program can overwrite, p13 and p14 did not test `best_k` at all.
- `[FIXED]` [codex] F7 p15's check cell asked for a positive gap on every input.
- `[WONTFIX]` [codex should] C9 p24's own check cell accepts an incomplete list: a stricter cell would print the answer (Opus agrees). The cell says so now, and the grader tests the whole list on seven tables.

### Round 3 (4f23b39): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE;** the `[WONTFIX]` is accepted. [opus] Opus 5.6 had asked for no further round.

## Post-Execution Report

**Done (2027-01-01):** phases A to C as planned. The mock keeps its points, parts and topics.

### The copy test (phase D 1), by row

Old sources were pasted, renamed and, where code is asked, run. "After repair" means that the first version failed the test and the present one was made from its finding; the repair was checked by its author and both gates, not by the tester again.

| Row | Result |
|---|---|
| Mock 5.7, 5.11, 5.13 with 5.14, 8.1 | pass |
| Mock 8.3 | after repair |
| F2 p11; C2 p13 (b), p17; C3 p13 (b); C8 p16 | pass |
| F7 p13 | after repair |
| F7 p15 | pass; one question reworded |
| C9 p18 with p08, p10; C9 p23, p24 | pass; p24's answer became a function afterwards |
| C10 p18, p20 (a) | pass |
| C11 p08, p13, p14, p17, p18 (new split); p16 | pass |
| C11 p15 and p18, rows 3 and 4 | after repair |
| C12 p15, p29 (1); B2-024 p18 | pass |
| B2-019 p17 | **fails, left:** the lesson's model and loop can still be used with other numbers; see below |
| F2 p18, F3 p11, F6 p05, C1 p17, C2 p11, C3 p07, C4 p09, C10 p04, p05 | pass |

### What a survey or a review names and this plan leaves (Set C and the mock)

- **Steps of a larger task:** C12 p30 (1); F3 p13 (a); F4 p14 (b); F6 p18 (b), p22 (1); C3 p14, p16 (c); C5 p13; C9 p14 (b); C10 p18's share of active cells and p20 (d)'s `rf`; C11 p17's function; mock 5.5, 5.12, 7.1, 9.
- **The statement itself prints the structure:** B2-022 p19, p20, p24; B2-023 p17; B2-024 p19, p20.
- **Own numbers or own work beside it:** C2 p16, p24; C8 p14; B2-024 p17.
- **Recall or one call, five points:** mock 5.2, 5.6, 5.8.
- **Left although the reason is weak;** the next plan of this kind should begin here: B2-019 p17; C5 p16 (c), a whole function that nothing later uses; C12 p27 (1); and near copies whose lesson could take another example: F3 p15, F5 p15, C3 p15, C4 p15, p17, p19, C8 p15, F6 p20, B2-023 p18, p19, p20.

### Checks

- **Browser's Python (phase D 6):** 46 lesson blocks, 19 solutions and the cases of 17 items run again, all right, with the site's NumPy 2.0.2, pandas 2.2.3 and scikit-learn 1.6.1. Two differences from CPython, both in planted mistakes and not in the book: C9 p24's "equal to the last digit" depends on rounding, C11 p18's "fitted on the words" gets another error message from another scikit-learn. Both are removed. This is the runner in Node. **No page was opened in a browser.**
- **Time of one whole Check,** CPU seconds: C11 p17 about 11, C11 p18 7, C9 p24 6.6, the others under 5. p17 is above the 10 s at which the runner's script warns; its third set of data stays, because two sets let a planted mistake pass.
- **PDFs:** both books built and audited by hand; six changed pages read.
- **The first full run** stopped in the unit tests with one failure. C12 p15 has named parts now, so the site shows them as its checklist and no longer one general line; the pinned count of such problems follows (176 and 217).
- **Full gate:** `scripts/ci-local.sh --all-books` ALL GREEN at 62e96b3 (2027-01-01, 21:43 to 23:34): 1,276 and 3,370 tests passed (160 skipped in the second group), all notebooks, 437 of 437 registers, both books' PDFs, guard. Only this line was added afterwards.

**Not live.** Students get this with the first release of this repository's own bundles (design 020, step 8).
