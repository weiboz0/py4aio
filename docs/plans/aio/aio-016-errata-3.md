# Plan aio-016 — Errata batch 3: wrong numbers, blind checks, answers given away

**Status:** draft v1 (2027-01-01), for the plan gate.
**Repository:** py4aio. Phase F mirrors phase A to py4kids (D-007; design 020 lets corrections of wrong answers, and no other content, go there until the site is built from py4base).
**Diagnosis, 2-way (AGENTS.md, Errata):** [codex] gpt-6.3-astra on all items, with its own computations; Claude inline, the numbers of phase A by another method (proximal gradient against its coordinate descent). Both agree on every number below.
**Autopilot** per AGENTS.md.

## Goal

The gates and sweeps of aio-006 to aio-015 left a list of errors in older text and older checks. This plan repairs those that teach something wrong, accept wrong work, refuse right work, or give an answer away.

**This plan is public** and says what is done; where a repair needs a Set B or Set C answer, the private brief holds it.

## Phase A — wrong mathematics

| Place | Wrong | Repair |
|---|---|---|
| C2 p10 | both tables are called models trained on the seeded data; except for the zero row of L1, no row is | both tables computed on the same seed, bias 1, two decimals; asserts and explanation follow. The text says that the weights are rounded |
| C2 p14 | only the first row is a fit. The true path of this seed has its best test error at strength 0, so question (d) asks for something that is not there | seed 20260830: the interior minimum, its strength and its support are as the question says. New weights, biases and errors |
| C2 lesson 03, Section 6, Checkpoint 6 | the tables of p10 on another dataset | its own tables on its own seed; plot, text and checkpoint follow. They no longer equal p10's |
| F3 lesson 02, Checkpoint 8, answer 2 | the two ratios in brackets are upside down | 1/2 and 40 |
| C3 p17 (c) and solution | "requires" a strict condition; at the boundary small errors still shrink, slowly | the condition that the linearization guarantees. (b) asks about these four starts: a start of 2.5 reaches the other minimum |
| C3 p15 (c), lesson 01, review | the mean makes losses comparable, without limits | the mean removes the factor of the number of rows; units and data still matter |
| C12 p12 | `predict` "returns an average of probabilities" | it returns the class with the highest averaged probability |

**So that it stays right:** a test fits every supplied path of C2 (statement, lesson, the sets in `cases.yaml`) from the printed seed and compares it with the printed table. Its twin: the old table of p10 fails.

## Phase B — checks that accept wrong work

1. **Ignored arguments:** F2 p06, p10, p16; F4 p05; F5 p06; F6 p22. Each function is also called with changed values for every argument. Shapes stay as the statements fix them.
2. **Sizes:** F2 p02 and F5 p21 promise any length: another length is tried. F6 p12 and p14: the statement says first which shapes the function takes. Not errors, unchanged: F1 p13, F2 p17, F3 p17, the vectors Try-it of F2 (their statements fix the shape).
3. **F6 p21:** slightly turned singular vectors pass. The check computes orthogonality, reconstruction and the reported gaps itself, at the statement's tolerances.
4. **Given data that a program can change:** the rows that compare a result with a given name (F1 p13; F2 p04 p11 p13 p21; F3 p09 p10 p14 p17 p18; F4 p09; C4 p05 p16 p18 p21; F6 p07 p08 p09 p10 p14 p17 p21). Where a planted wrong program passes as a whole, the row compares with data of its own. Where none can be made, the row stays and the report says so. In-place work that a statement allows stays allowed.

**Each repair:** a planted mistake that passes the old check and fails the new one; the worked and the independent solution pass both.

## Phase C — answers given away, and use before teaching

- F4 p16 (c) compares with covariance, which F5 teaches: another comparison that F4 has taught.
- C3 p10 (the critical rate stands in the starter), p13 ("the blow-up"), p14 (d) (the reason in brackets): removed from the statements. p10 gets another rate and its final iterate.
- F3 lesson 02 and an F6 lesson print values of F3 p11 and F4 p14: another point, another seed in the lessons.
- Lessons that write out the function a Set B or C item asks for (F2 03 with p06, p16; C2 03 with p07, p10; C3 02 with p08, p09; C3 01 with p15): the lesson works a neighboring example and still teaches the idea. Set A overlaps (C2 p05; C3 p05, p06) stay: Set A repeats the lesson.
- Conditions in `cases.yaml` that tell something of the printed answer: F4 p14 p16 and F6 p22 go; weak bounds (F2 p06 p10 p11, F4 p10, F5 p21, C4 p09 p14) go where the sets keep their strength without them.
- F5 p20 and p21: the check cells use other example values.

## Phase D — promises kept in the browser, and wording

- **`int64`:** F1's array Try-it, C12 p19, p21, p27, p29 (and the remaining names of p20 and p28) say how to convert. NumPy's default integer has 32 bits in the browser.
- **C11 p05 p06 p08 p09 p10 p13 p14 p17 p18** allow matplotlib, which the site does not load for them and no solution needs: out of the allowed list.
- C12 p21: no arguments that scikit-learn 1.10 and 1.11 remove; its contract test follows. C12 p28: `candidates` is a tuple. C11 p18: what makes a cell `split`. C11 lesson 04, Section 4: the source of a display formula shown, and the code span short. Empty or broken table headers in lessons of C2 and F6, after a look at the rendered page.

## Phase E — verification (named)

1. Worked solutions by an author who has not seen the statements' outlines; an independent solver for each item whose statement or data changed.
2. `cases-check --every-unit` for both books, the planted mistakes, the new fit test; every changed row reviewed and accepted.
3. Changed items and blocks in the browser's Python, in a py4kids worktree.
4. Generators for both books; editions and `publish_audit` of both books by hand; then `scripts/ci-local.sh --all-books`.
5. Content gate: both reviewers solve blind what changed in A and C.
6. An `ERRATA.md` entry in each unit with a wrong number, statement or refused right answer, without an answer of Set B or C.

## Phase F — the live site

The pages of C2, F3 and C3 with the errors of phase A are live. After the merge, a py4kids pull request takes phase A's files only, with `AIO_VERIFIED_IN`, through its own gate. It goes live with the next release; the owner is asked before a deployment that the earlier approvals do not cover.

## Out of scope

- The runner (NumPy raises no LinAlgError or FloatingPointError in the browser), `site-check`'s remembered failures, the phone width of r2-001: other repository.
- Spaces inside the brackets of a short answer: with the plan on answer variants, because both change what stored answers mean.

## Questions for both reviewers

1. C2 p14: a new seed, or the old seed with a question (d) that fits its true path (no regularization wins)? The draft takes the seed, because the unit teaches the dip and has no second item for it.
2. Phase B 4: is "repair only where a whole wrong program passes" the right line?
3. May phase F take A alone, although cases and rows of the same units differ between the repositories since aio-011?

## Plan Review

## Content Review

## Post-Execution Report
