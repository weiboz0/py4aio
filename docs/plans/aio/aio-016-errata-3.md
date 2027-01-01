# Plan aio-016 — Errata batch 3: wrong numbers, blind checks, answers given away

**Status:** v3, plan gate CLOSED (2027-01-01).
**Repository:** py4aio only. Nothing goes to py4kids: design 020 lets only wrong answers that could mark a student wrong go there, and these repairs are of wrong teaching and of checks. They reach students with the first release from the new setup.
**Diagnosis, 2-way (AGENTS.md, Errata):** [codex] gpt-6.3-astra on all items, with its own computations; Claude inline, the numbers of phase A by another method (proximal gradient against its coordinate descent). Both agree on every number below.
**Autopilot** per AGENTS.md.

## Goal

The gates and sweeps of aio-006 to aio-015 left a list of errors in older text and older checks. This plan repairs those that teach something wrong, accept wrong work, refuse right work, or give an answer away.

**This plan is public** and says what is done; where a repair needs a Set B or Set C answer, the private brief holds it.

## Phase A — wrong mathematics

| Place | Wrong | Repair |
|---|---|---|
| C2 p10 | both tables are called models trained on the seeded data; except for the zero row of L1, no row is | both tables computed on the same seed, bias 1, two decimals; asserts follow. The text says that the weights are rounded. The solution no longer says that L2 "shrinks every coordinate": one weight grows |
| C2 p14 | only the first row is a fit. The true path of this seed has its best held-out error at strength 0, so question (d) asks for something that is not there | seed 20260830: the new path has the dip that question (d) describes. New weights, biases and errors. The solution limits its claim on the kept features to this sample |
| C2 p16 | the two training losses are impossible for two models of the same training data | model B's total becomes 11.5, in the model line and in the teammate's words. Two exact ridge fits of the same data with a free bias fix it: total_B − total_S = (λ_B − λ_S) w_B·w_S. The held-out errors do not change |
| C2 lesson 03, Section 6, Checkpoint 6 | the tables of p10 on another dataset | its own tables on its own seed. The text follows the true numbers: L1 is best at 0.1, L2 at 0; two L2 weights change their sign; a strong L1 also drops a true feature. Checkpoint 6, question 2 and its answer, no longer say that the theorem for one weight predicts this path; the pull of L2 fades near zero, so an exact zero would be a coincidence |
| C2 lesson 03, Section 8, Pitfall 1 | the plain candidate is called "a strong run at 1"; it is the "modest guess" of Section 1 | it is called a guess |
| C2 p14, lesson 03 | the strength is chosen on the "test" rows, against C1 and C4 | one sentence says what validation rows are, that these rows serve as such, and that a final test needs rows of its own. The names `X_test` and `mse_test` stay. The checklist of p14 follows |
| C2 lesson 01; C3 p15 (c) with solution, lesson 01, review | the mean makes losses comparable, without limits | it removes the factor of the number of rows; units and data still matter |
| F3 lesson 02, Checkpoint 8, answer 2 | the two ratios in brackets are upside down | 1/2 and 40 |
| C3 p17 (c) and solution | "requires" a strict condition; at the boundary small errors still shrink, slowly | the condition that the linearization guarantees. (b) asks about these four starts: a start of 2.5 reaches the other minimum |
| C12 p12 | `predict` "returns an average of probabilities" | it returns the class with the highest averaged probability |

**So that it stays right:** a test for every table or weight vector that C2 calls fitted, in statements, solutions, the lesson and the sets in `cases.yaml`. It fits from the printed seed by the rule of its place (bias fixed at 1 in p10 and Section 6; fitted without penalty in p14), wants each entry within half a unit of the last digit that its table prints (the number of digits is named for each table, because the written numbers drop zeros at the end), and wants a printed zero to be a zero of the fit. From the rounded tables it computes errors, zero counts, the chosen row and its support again. The printed seed's results are compared with the solution's asserts; each set of `cases.yaml` is judged by its own results. p15 and p16 print no data and are named exceptions; p16's losses must meet the equation above, with room for rounding. Twins: p10's old table fails, and so do 8.1 and 8.9 in p16. The planted mistakes that hold old tables and biases are renewed.

## Phase B — checks that accept wrong work

1. **Ignored arguments:** F2 p06, p10, p16; F4 p05; F6 p22: each function is also called with changed values for every argument. F4 p05 promises any number of rows, so another number is tried; the others keep the shapes of their statements. F5 p06 varies its arguments already, yet a function that always draws 200,000 samples passes: with one spin the result must be one of the payouts.
2. **Sizes:** F2 p02 and F5 p21 promise any length: another length is tried. F6 p12 and p14: the statement says first which shapes the function takes. Not errors, unchanged: F1 p13, F2 p17, F3 p17, the vectors Try-it of F2 (their statements fix the shape).
3. **F6 p21:** slightly turned singular vectors pass. The check computes orthogonality, reconstruction and the reported gaps itself, at the statement's tolerances.
4. **Given data that a program can change:** the rows that compare a result with a given name (F1 p13; F2 p04 p11 p13 p21; F3 p09 p10 p14 p17 p18; F4 p09; C4 p05 p16 p18 p21; F6 p07 p08 p09 p10 p14 p17 p21). For each given name three changes in place are tried: all zeros, a copy of the student's own result, and the value that makes the comparison trivial. A row is repaired if a wrong program passes as a whole, **or if a right program is refused** because it used a given array again after its results were saved (C4 p16). Otherwise it stays; the report has the outcome for each row.

**Each repair:** a planted mistake that passes the old check and fails the new one; the worked and the independent solution pass both. For a refused right program, that program is the test.

## Phase C — answers given away by statements, and use before teaching

- F4 p16 (c) compares with covariance, which F5 teaches: it compares the absolute cosine with the absolute dot product instead, which F4 has taught.
- C3 p10: the critical rate stands in the starter and at the same place of all eleven grids, the printed one and the ten of `cases.yaml`. It leaves all of them. In the printed grid 0.335 takes its place, with a new final iterate; the seventh of the ten has 0.335 already and gets another rate, and every grid keeps ten different rates. Part (c) runs the boundary on its own, at the rate derived in (b). Starter comment, audit note and both independent solutions, which read that place, change together.
- C3 p13 and the unit's overview ("the blow-up"), p14 (d) (the reason in brackets): removed.
- Conditions in `cases.yaml` that tell something of the printed answer: F4 p14 p16 and F6 p22 go; weak bounds (F2 p06 p10 p11, F4 p10, F5 p21, C4 p09 p14) go where the sets keep their strength without them.
- F5 p21: the check cells use other example values. F5 p20: the two products that hold the answers move to the solution; form and range checks stay.

**Lessons that write out a function which an item asks for, or print its values, have their own plan, aio-017** (F2 03, C2 01 and 03, C3 01 and 02, F3 02, an F6 lesson; with the same finding for C11 and C12). There the worked example carries whole sessions: each replaced cell, the new example and the place that still teaches each assessed skill must be named. C2 03, Section 6 stops sharing p10's table here already.

## Phase D — promises kept in the browser, and wording

- **`int64`:** F1's array Try-it, C12 p19, p21, p27, p29 (and the remaining names of p20 and p28) say how to convert. NumPy's default integer has 32 bits in the browser.
- **C11 p05 p06 p08 p09 p10 p13 p14 p17 p18** allow matplotlib, which the site does not load for them and no solution needs: out of the allowed list.
- C12 p21: no arguments that scikit-learn 1.10 and 1.11 remove; its contract test and its independent solutions follow, the latter with 64-bit split indices. C12 p28: `candidates` is a tuple. C11 p18: what makes a cell `split`. C11 lesson 04, Section 4: the source of a display formula shown, and the code span short. Empty or broken table headers in lessons of C2 and F6, after a look at the rendered page.

## Phase E — verification (named)

1. Worked solutions by an author who has not seen the statements' outlines; an independent solver for each item whose statement or data changed.
2. **Numbers in prose:** every number in the text, checkpoints and checkpoint answers of a changed lesson, and every one in a changed statement or solution text, is compared with a fresh run by someone other than its author. The lessons of C2, C3 and F3 store no outputs, so no other gate sees them. A list goes into the report. Older wrong numbers and claims that this finds in the same notebooks are repaired here too.
3. The checklist texts that students read follow their items: F4 p16, C3 p15 and p17, C11's nine.
4. `cases-check --every-unit` for both books, the planted mistakes, the new fit test; every changed row reviewed and accepted.
5. Changed items and blocks in the browser's Python, in a py4kids worktree.
6. Generators for both books; editions and `publish_audit` of both books by hand; then `scripts/ci-local.sh --all-books`.
7. Content gate: both reviewers solve blind every problem whose statement, data or contract changed in A to D; B's checks and the fit test get the conventional review.
8. An `ERRATA.md` entry in each unit with a wrong number, statement or refused right answer, without an answer of Set B or C.

**Order:** A, then B, C and D. One branch, one pull request.

## Out of scope

- The runner (NumPy raises no LinAlgError or FloatingPointError in the browser), `site-check`'s remembered failures, the phone width of r2-001: other repository.
- Spaces inside the brackets of a short answer: with the plan on answer variants, because both change what stored answers mean.

## The questions of v1, answered by both reviewers

1. C2 p14 takes the new seed.
2. Phase B 4: a defined test decides, in both directions.
3. The mirror to py4kids of v1 is dropped. Its gate compares whole trees, so it would need a second branch of py4aio with a full gate of its own; and design 020 does not clearly allow it for these repairs.

## Plan Review

### Round 1 (0322a13, v1)
- **[codex] gpt-6.3-astra: REJECT,** five findings. **[opus] Opus 5.6: REJECT,** three findings, nine nits. Neither found a wrong number.
- `[FIXED]` [both] The mirror to py4kids could not pass its gate: dropped.
- `[FIXED]` [opus] Two more errors of the same kind in C2 (p16; lesson 03, Pitfall 1), and the sentence on the mean in lesson 01.
- `[FIXED]` [opus] The lesson rewrites had no cells, no examples and no check of what is still taught: plan aio-017.
- `[FIXED]` [both] Nothing checked numbers in prose, zero counts, chosen rows or solution copies: the fit test and E 2.
- `[FIXED]` [codex] C3 p10 kept its boundary in all grids, and two independent solutions read it there.
- `[FIXED]` [codex] F5 p06 needs a probe of the sample count; F4 p05 another number of rows; right programs that are refused count too.
- `[FIXED]` [codex] The content gate covers B and D too.
- `[FIXED]` All nits: validation rows, the L1 and L2 sentences, checklists, rules of the fit test, F5 p20, the C3 overview.

### Round 2 (87190f1, v2)
- **[codex] gpt-6.3-astra: REJECT,** four findings. **[opus] Opus 5.6: REJECT,** one finding, five nits. The findings of round 1 are closed but for p16 and the grids of C3 p10.
- `[FIXED]` [both] C2 p16: 8.9 is impossible too. Each derived 11.53 and built data that give both models; the author computed it again.
- `[FIXED]` [both] Two L2 weights change their sign; the grids of C3 p10 are eleven, one of them has 0.335 already, and (b) derives the rate; the row on p14 told a Set C answer.
- `[FIXED]` [codex] The fit test names the digits of each table and judges each set by its own results. [both] "Validation rows" is explained, and the checklist follows.

### Round 3 (c632ad1, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE WITH NITS. [opus] Opus 5.6: APPROVE WITH NITS.** All findings of both rounds are closed. `[FIXED]` The nits: the row on p14, the reason for naming digits, question 2 of Checkpoint 6.

## Content Review

### Round 1, texts and solutions (f0e8ac8)
- Both reviewers solved the 22 problems whose text, data or contract changed, blind. All answers agree with the solutions; in C11 p18 one reviewer chose another repair of a cell, and the new rule allows it.
- **[codex] gpt-6.1-terra: REJECT,** four points of older text. **[opus] Opus 5.6: APPROVE WITH NITS.**
- `[FIXED]` [codex must] C2 p10's solution took the first strength whose row is zero, not the smallest. C12 p12 did not say that the labels are 0 and 1.
- `[FIXED]` [codex should] F4 p16's hint held the whole line of (a). C12 p19's solution called accuracy a statistic of bias.
- `[FIXED]` [opus should] The errata entries were missing.
- `[FIXED]` [opus nit] The fit test lets p16's weights pass only if each model can be the best at its own strength. Its search for new tables says what it does not see.
- `[WONTFIX]` [opus nit] The other numbers in the prose of Section 6 have no test: the independent check of numbers (E 2) read them.

### Round 2, texts and solutions (8ae5805)
- **[codex] gpt-6.1-terra: REJECT;** its four findings of round 1 are closed, three new ones on the repairs:
- `[FIXED]` [must] Two errata entries told part of a Set C answer.
- `[FIXED]` The new condition of the fit test was asked of the printed weights, not of all weights that round to them. The entry on C2 p16 says for which models the old totals are impossible.

### Rounds 3 and 4, texts and solutions (4b383af, df48dfb): CONSENSUS
- **[codex] gpt-6.1-terra:** REJECT, then **APPROVE.** `[FIXED]` The entry on C2 p16 names the old totals as such; the fit test allows a strength of 0.

### Phase B, round 1 (6f35122)
- **[codex] gpt-6.1-terra: REJECT. [opus] Opus 5.6: REJECT,** both for the same row. Opus ran the 56 planted mistakes: 55 pass the old checks (the 56th was named as an exception), all fail the new ones; and some 45 programs of its own.
- `[FIXED]` [both must] F3 p17's check wrote the given data into the program's arrays, and so refused right programs that had changed their form (a column `y`, an added column, a table). It writes only where the form still fits. Two of them are independent solutions now.
- `[WONTFIX]` A program that deletes `X` or `y` is still refused: the statement says that the function reads them from the notebook.
- `[FIXED]` [opus should] C4 p21 did not say what `val_acc` is. C12 p12's labels were named before this round (8ae5805).

### Phase B, round 2 (33f2cf6): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE,** by reading. **[opus] Opus 5.6: APPROVE WITH NITS,** with its own programs. `[WONTFIX]` [opus nit] F3 p17 still refuses a right program that changes the values of `X` or `y` and adapts its function; Opus advises no change.
- Opus also ran the scratch program of every item that the errata entries name: each was refused before.

## Post-Execution Report

**Done (2027-01-01):** all five phases, for F1 to F6, C2 to C4, C11, C12 and the capstone units that the plan names. 11 units have new entries in `ERRATA.md`.

- **Full gate:** `scripts/ci-local.sh --all-books` at `624d962`, **ALL GREEN** at the first run: 1,276 and 3,357 tests (160 skipped, as in the run before: they need the code runner, which is in py4kids), register 437/437, the three mutation verifiers 5/5, all editions of both books, guard. Later commits change only this report.
- **Numbers in prose (E 2):** everything in the changed notebooks was compared with fresh runs by someone who had not written it. That found four older errors and nine unclear wordings, all repaired.
- **Blind solving (E 7):** both reviewers solved the 22 problems whose statement, data or contract changed; all answers agree.
- **Weak checks (phase B):** of 56 planted mistakes, 55 passed the old checks, and all fail the new ones. 59 rows of the audit were reviewed and accepted.
- **Browser's Python (E 5):** 47 blocks and solutions and 40 items run again in the site's Python, without a mismatch; C12 p21 on the site's older scikit-learn too. This is the runner in Node. **No page was opened in a browser.**

**Deviations**
- The plan's own number for C2 p16 (8.9, v2) was impossible as well; it is 11.5.
- After the gate closed, F5 p21's example changed once more (`624d962`), because its value was a step of the answer. Codex approved that change by itself.
- The message of commit `aa3ba31` says that the audit rows were accepted. They were not; `244c440` did it.

**Not live.** The website still shows the old texts. py4kids takes nothing of this; students get it with the first release of this repository's own bundles (design 020, step 8).

**Follow-ups:** lessons that write out what an item asks, aio-017; given data that a program uses as scratch, for the rows outside B 4's list, by a general repair in `case_program.py`; errors that NumPy does not raise in the browser.
