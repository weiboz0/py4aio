# Plan aio-007 — Teaching markers and in-class Try-its for the AI Olympiad books: the mechanism, and four pilot units

**Status:** plan gate CLOSED on v2 (2026-12-30: [codex] gpt-6.3-astra APPROVE, [opus] Opus 5.6 APPROVE WITH NITS); v3 folds the nits.
**Spec:** design 019 v6 D7, D8, D11; design 015 D4; the concept rows of plan aio-004's audit (`concept`, `notebook`, `cell`, `shares_cell_with`, `tryit`, `task`).
**Repositories:** `tools/aio/` (the aio exporter `site_export.py` and the ledgers' keys included) and the books start in py4aio and are mirrored; the page, the runner and the deployment are py4kids only.
**Needs first:** aio-006 (cases), aio-009 (errata), and the mirrors of both.
**Autopilot** per AGENTS.md.

## Goal

A student reading a lesson meets a short exercise right after each concept is taught: a boxed Try-it, run and checked in place, which counts toward that concept.
The concept strip under a unit's title links to the section that teaches each concept.
The printed Student Edition has the same box, and the Teacher's Edition adds its solution.

**Counts from the audit:** 186 concepts, 108 with a program Try-it (102 in `aio-ml`, 6 in `aio-dl`) and 78 with a short answer (47 and 31). Ten concept rows share a teaching cell with another.

## Phase A — markers

- The `teaches: [concept, …]` metadata goes on the cells the audit names; `--write-markers` puts it there from the table, so the two never disagree. The text of the lessons does not change.
- `teaching_markers` becomes legal on an aio book. The check is `py4kids-tools aio … teaching-check`: every `concepts_taught` id is marked exactly once, on a cell whose first non-blank line is a heading, in the notebook and cell the table names; ordered over the lesson's parts with the one shared `ordered_lesson`.
- Export: a block's `teaches`, as in the Python books; the strip's links and the chips on part sections.

## Phase B — the Try-it form

The notebook form of plans tryit-001 and acsl-tryit-001, over an aio lesson:

- In the lesson part: a markdown cell tagged `try-it`, first line `#### Try it: <title>`, then one starter code cell, or the short-answer line `**Your answer:** _(write your answer here)_`.
- In a new `lesson-solutions.ipynb` per unit: the same heading with metadata `tryit: <id>`, then the solution cell. A short answer has worked reasoning, one `**Answer:**` line, and a cell tagged `verify` that computes the answer.
  The notebook carries the unit's standard header (in `aio-dl`: "Round 2 extension", `compute.policy: cpu`, the remediation links).
- In the unit's `cases.yaml`, under `try-its:`, one self-contained entry per Try-it: `concept`, `minutes`, and either `check: answer` with its `answer_format`, or the whole grading contract (`form`, `answers` with their parts and flags, `forbid`, sets, rounding).
  For a practice item aio-006 reads that contract from the audit's item row; a Try-it has no such row, so it is written here, in the same schema, and validated by the same code in both repositories.
- **Placement:** after its concept's marker and before the next marker in reading order, in the same lesson part;
  and before the part's first answer region, inline collected answers included (`b2s1050`), and, for each concept, before the first pitfalls, exam-connection, going-deeper or answers cell after its marker. Best at the end of the section that finishes teaching the concept. Concepts that share a cell have their Try-its one after another, in the table's order, before the next marker.
- **Ordered closure:** a Try-it uses only concepts and library calls taught before it, in earlier units or above it in the ordered lesson, the bridge notebook (`00-…`) included.
  `api-comments-check`'s index knows only the unit, and counts solutions, so a new **position-aware index** is built from the teaching cells before the insertion point, Try-its excluded (a starter never vouches for itself). Starters and solutions are both checked against it.
- **The lesson's names are safe:** a starter brings its own imports and data, and binds no name that a later lesson cell reads before assigning it (C4 lesson 01 reuses `mini` through six sections). Checked by syntax tree; an import that binds the same name to the same module as the lesson does is allowed. In the lesson's own run, starters are left out; each runs alone, and clean. There is no `no-exec` exemption.
- **Size:** three to six minutes; at most ten lines of student code; one idea.
- **A short answer must need the concept** and have one accepted form (several values are one ordered tuple whose order the question states; never a free-text name), stated in its `answer_format` hint without giving the answer away. Shapes are written `(a, b)`; numbers state their rounding.
- **A new decision.** A Try-it is not a checkpoint: a checkpoint recalls the section, a Try-it applies the idea to a case that needs a different choice. New numbers in the lesson's own example or checkpoint are not enough.
- **No giveaway.** No Try-it repeats a practice or mock-test problem or hands over the core of one. The corpus overlap scan covers Try-its. Against the unit's Sets B and C, solutions are compared as normalised syntax trees (new code; similar code under other words would pass a text comparison), and reviewers judge what it lists.
- **The audit's `task` line is a starting point.** Where it breaks a rule above, the author amends it and the row is re-accepted, in both repositories. Known already: `transformer-residual-layernorm` (give the normalised rows: no formula is taught there), `query-key-value-attention` (only the corrected shape), `seaborn-programming` (only the keyword argument), `tabular-feature-engineering` (give the density column), the near-repeats `numpy-arrays`, `pandas-basics`, `vectorization`, `broadcasting`,
  and all seven of C7, none of which has one checkable answer yet (`manual-weights`: give the weights, ask for the outputs; `custom-layers`: show the `forward`, ask for the output and the parameter count; `torch-tensors`: the two shapes; `nn-module`: the returned value; `requires-grad`: one tuple; `parameter-counting`: two counts, in order; `python-inheritance`: plain Python, so a program Try-it).

`tools/tryits.py` and `tools/teaching.py` read one `lesson.ipynb` and py4kids headings. The aio readers go in `tools/aio/tryits.py` and reuse their cell-level functions; the Python books' code paths do not change.

## Phase C — checks that must learn the new notebook

| Check | Change |
|---|---|
| execution (`ci-local.sh` step 3) | the lessons loop already runs every notebook outside `practice/`, so `lesson-solutions.ipynb` runs once with it; lessons run without their Try-it starters, which run alone |
| hygiene | a lesson holds no Try-it solution or `**Answer:**` line; `lesson-solutions.ipynb` stores no outputs |
| prereq, coverage | a Try-it counts as practice **on top of** the three-problem floor, never toward it |
| overlap, api-comments, tolerance | read Try-its and their solutions |
| schedule and minutes | below |
| completeness | a unit marked `try-its-complete: true` has a Try-it for every taught concept, of the audited kind. Deleting a statement, its solution and its entry together fails. The pilot units are marked |
| generated files and pinned tests | `material-inventory.yaml` and the course structure are regenerated; the exact inventories in the statement tests (`test_b2_019_statements.py`: 56 notebooks, 241 links, the header rule) and in `test_integration.py` (each repository its own) are updated |
| publisher input | `read_notebook` keeps tags, ids and metadata |
| publish, audit | the box, and its solution in the Teacher's Edition only |
| site export, leak guard | Try-its export with cases or an answer hash; **`lesson-solutions.ipynb` is always a hidden source**: the site ships only hashes and grading data, never a Try-it's solution or worked answer, as in the sister books (`tools/export/answer_model.py`) |

**Minutes.** Try-its are **supplementary and unscheduled**. Sessions stay at 60 to 90 minutes and practice minutes stay as they are; `schedule-check` reconciles both exactly and does not change.
Each entry's `minutes` lives in `cases.yaml`, not in the manifest, whose exact `estimated_minutes` many tests pin. The generated course structure shows their sum on its own line, marked "optional".
`front-matter/for-teachers.md` in both books says what gives way in class: a Try-it may replace its section's checkpoint. `how-to-use.md` tells a self-study reader to do them as they read.

## Phase D — editions and site

- **Editions:** the Student Edition (full and print) prints each box where it sits; the Teacher's Edition adds the solution. The answer key is unchanged. The aio theme gets the box style the Python books have.
- **Site:** the Try-it panel of the sister books, in the aio reading view, with aio-006's Given panel, bans, per-part rows and "Try other values"; one slide with the statement in the slide view; the table of contents lists it under its section; the strip and map count it (design 015 D5).
  A Try-it shows right or wrong and never its solution.

## Phase E — pilot

F1 (9 concepts), C4 (7, all with pandas or scikit-learn), B2-019 (11, in numpy) and, for short answers about PyTorch code, C7 (7).
Fresh Opus subagents write statements from the audit's `task` lines and the lesson; **separate** fresh ones write the solutions and cases from the statements alone. Independent solutions run through every case.

## Phase F — verification (named)

- Failing fixtures for each new rule: a marker missing, doubled or in a wrong part; a Try-it before its marker, after the next, in another part, or after the answers (heading and inline forms); a call taught later in the same part, and one only the starter shows; a starter that rebinds a lesson's name; a solution in a lesson; a verify cell that only repeats its literal; an overlap in a later part; a solution with a Set B solution's core; a deleted triple; an entry of the wrong kind; a two-part program Try-it that passes.
- **Leaks:** sentinels in a program solution, a worked answer and a verify cell of `lesson-solutions.ipynb` reach no bundle, page, projection or student edition.
- `cases-check` and the two-runtime run over the pilot's program Try-its; mutants and authored mistakes as in aio-006.
- Both reviewers solve every pilot Try-it blind, from the page's text alone, and say for each whether a student without the concept could answer it, and whether it asks for a new decision.
- Playwright: solve one program and one short-answer Try-it in the reading view; the strip moves; the slide view; phone width; offline.
- Editions build and pass the audit; page counts are recorded; the box is checked by eye in all three PDFs.
- The Python books' bundles and editions are byte-identical except version and release stamps.
- `ci-local.sh --all-books` in both repositories; deploy; one live check.

## Out of scope

- The other 21 units (aio-008), short-answer variants (their own plan), `try_its_complete` (set when the last unit lands).
- Changing any lesson's text beyond adding Try-its, or any session's or practice set's minutes.

## Plan Review

### Round 1 (9f34bb0b, v1)
**[codex] gpt-6.3-astra: REJECT.** Six findings, all `[FIXED]`: worked answers would have leaked (the sister books never show them); a position-aware teaching index; the grading contract of a Try-it; unit completeness; minutes (now supplementary); starters outside the lesson's kernel.
**[opus] Opus 5.6: REJECT** ("I expect to approve once they are folded"), after placing all 27 pilot concepts: 23 fit as written. Eleven findings, all `[FIXED]`: 1 task lines may be amended; 2 the end of a part; 3 pinned tests and generated files; 4 the lesson's names; 5 a new decision; 6 Sets B and C by syntax tree; 7 no `no-exec`; 8 minutes; 9 bridge; 10 publisher; 11 C7 joins the pilot.

### Round 2 (2638088d, v2): CONSENSUS
**[codex]: APPROVE.** **[opus]: APPROVE WITH NITS:** C7's task lines, imports in starters, blank lines before headings, the closing cells, the title; all `[FIXED]` in v3.

## Content Review

### Site part (Phase D), at py4kids `85d3e491`

- [opus] (Opus 5.6) APPROVE WITH NITS.
- [codex] (gpt-6.1-terra) REJECT.

Findings, all from this round; the fixes are at py4aio `88ec75a` and py4kids `ac8e1fb9`, `ed9eb136`:

1. [opus] [FIXED] F1's matplotlib Try-it shipped the kind of plot of each data set in a compared literal.
   Its legend part is now a value: each name with the data of its own plot, so it also differs from set to set.
   None of the other 20 programs has this shape, and `cases-check` now refuses an `observe` that tests for equality with a literal that the statement does not show.
2. [opus] [FIXED] C7's page said at its top that a browser cannot run its code, above a Try-it that runs.
   A Try-it that runs now makes the page a mixed one: the line stands under each block that it is about.
3. [opus] [FIXED] The docstring of `tools/aio/tryits.py` said that a short answer has no aliases.
4. [codex] [FIXED] A tuple was right without its spaces only when the author had written them.
   Now either way of writing is the same answer (`tryits.site_format`).
5. [codex] [FIXED] The leak check of a short answer took its allowance from the title and the hint themselves.
   A title or hint that holds the answer, however it is spaced, now fails in `cases-check` and again in the export.
   A statement may hold it only with a reviewed reason under `discloses`. No pilot needs one.
6. [codex] [FIXED] Whole numbers under 100 in a Try-it's sets were exempt from the leak check without a word.
   The exemption is gone for Try-its. It hid 8 values in 6 of the 21 programs, all coincidences, and each has its reason in `cases.yaml`.
   Practice items keep it, since their own check asks about such numbers (`same_number`).

### Site part, round 2, at py4kids `3b868196`

- [opus] (Opus 5.6) APPROVE.
- [codex] (gpt-6.1-terra) REJECT; its three findings of round 1 are closed.

1. [codex] [FIXED] The rule on compared literals let `0`, `1`, `True` and `False` pass, so `result == True` gave an answer away.
   There is no exemption now. A truth value always counts, with `is`, `in` and `!=` too. No pilot needed the exemption.
2. [codex] [WONTFIX] F1's legend part takes all the plots of a handle's kind, not the handle's own plot.
   Two lines with each other's names already fail in that part, since the right value has one plot for each name.
   To go by the label of a plot would refuse two right programs, `plt.legend(["forecast", "measured"])` and `plt.legend(handles, names)`.
   Three authored mistakes and one more independent solution now hold this.
3. [opus] [FIXED] The rule now also reads `np.allclose`, `np.isclose` and `np.array_equal`, and a difference under a tolerance, with literals beside the answer (`abs(148 * p - 54) < 1e-9`).
   A test that can be solved for the answer counts even when the statement shows its numbers, as this one's 148 and 54, unless the statement gives the test itself.
   It is `cases.told_results`. `cases-check --every-unit` runs it on Sets B and C of units without cases, as warnings.
4. [opus] [FIXED] `STATEMENT_HOLDS` stood under the comment of `HEADER_LABELS`.

Also in this round: `cases-check` names, in an INFO line, the small numbers that practice items are allowed to share with their solutions.
All 18 were read and are coincidences.
`api-comments-check` no longer reads the `verify` cells of `lesson-solutions.ipynb`, which no student sees.

### Site part, round 3, at py4kids `5267f289`

- [opus] (Opus 5.6) had approved in round 2.
- [codex] (gpt-6.1-terra) APPROVE WITH NITS.

1. [codex] [FIXED] The rule on told results dropped the sign of a number, so a test against `-5` passed when the statement shows 5.
   A literal and a number in the statement are now compared with their signs. In `3-5` and `x - 5` the statement shows 5.

The legend of F1 stays as it is, for the reasons in round 2: swapped names fail already, and going by a plot's label would refuse two right programs.
The gate of the site part is closed.

### The merge for the common release (aio-005, aio-006, aio-007, aio-010), at py4kids `6dbe233a` and py4aio `098aad5`

- [codex] (gpt-6.1-terra) APPROVE WITH NITS; nothing found.
- [opus] (Opus 5.6) APPROVE WITH NITS, after a three-way comparison of every merge in both repositories: no further silent fault, and each envelope version works with the real clients of five releases.

1. [self] [FIXED] aio-005's new `canCheck` did not know `program-cases`, and git merged it without a conflict: every aio item with test cases would have refused its Check. It is listed, with a test.
2. [self] [FIXED] One merge had dropped ci-003's changes to py4kids' `tests/test_books.py`. They are back (`6dbe233a`).
3. [opus] [FIXED] py4aio's copy of plan aio-005 still said that version 2 is no longer served. It is py4kids' text again, and it is copied once more when aio-005's report is complete.

## Post-Execution Report

## Rulings during implementation (for the content gate)

1. Placement: "before the part's first answer region" counts only the answers after the concept's marker. Five `aio-dl` concepts are taught after an answered warm-up at the top of their part.
2. A Try-it reads no file, because lessons and `lesson-solutions.ipynb` run in different folders.
3. Against Sets B and C, sharing 60% or more of a practice solution fails; a smaller shared piece is a warning.
4. Try-its follow Set A's rules in `cases-check`: their answers may be shown.
5. `vary` and the number of sets are read from `sets`.
6. `try_its_complete` requires `teaching_markers` and `test_cases`.
7. **Keys.** As in design 015 D4 and `tools/export/ids.py` (`item_key`, `panel_key`), a Try-it has exactly two keys: its item `<book>/<unit>/<part>/<id>` and its panel block, the same with `#panel`.
   `<part>` is the lesson notebook's file stem, such as `01-arrays-and-indexing` (`lesson` for the overview), and `<id>` is the `try-it` cell's id. Its starter and its answer cell have no key.
   The ledgers in `site/ids/` are rebuilt only with the site export of Try-its, never before: a ledger written now would give the starters keys that must be retired later.
   So this branch merges after that export exists; until then `test_real_ledgers_match` fails by design.
