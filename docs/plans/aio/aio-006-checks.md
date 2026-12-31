# Plan aio-006 — Scored checks for the AI Olympiad books: the `program` cases, and four pilot units

**Status:** plan gate CLOSED on v2 (2026-12-30: [codex] gpt-6.3-astra APPROVE, [opus] Opus 5.6 APPROVE WITH NITS); v3 folds the nits.
**Spec:** design 019 v6 D3, D4, D5, D9, D11, D12; the audit tables and rulings of plan aio-004; aio-005 (runner, `run` with `cases`).
**Repositories:** shared `tools/aio/` and book files start in py4aio and are mirrored; the exporter's hash step, the site and the two-runtime check are py4kids only.
**Autopilot** per AGENTS.md.
**Needs first:** aio-004 merged and mirrored; aio-005 complete (`solution_facts`, Phases D and E); aio-009 (errata in pilot units).

## Goal

A student solves an aio code problem on the page, presses Check, and sees which parts pass, as a percentage, in every set.
Written parts stay on a checklist. Sets B and C never publish a solution or an answer to the printed problem.
"Try other values" works on every item with at least two input sets.

**What the audit found:** 224 of 249 code items can be scored (217 in `aio-ml`, 7 in `aio-dl`; 1,161 parts); 56 have one fixed input set, and 50 of the scored items have fewer than ten cases; 25 stay self-checked. Counts here are read from the tables, which aio-009 will change slightly.

## Phase A — `tools/aio/case_program.py`, one module for both runtimes

Standard library plus, only when present, numpy and pandas; bundled into the worker by `runner/scripts/build.ts`.

- **Split** a statement into Given and editor by statement (D3); find each input's assignment; **replace** its source span (so traceback lines still match the editor) in the submission and in the reference, tuple targets included. A changed input line, or a Given input assigned again in the editor, is reported in words, not scored (rule 7).
- **The reference program:** the solution's code cells without top-level asserts and top-level `np.testing.assert_*` calls.
- **`n1` values** (D4): scalars, arrays, pandas, nested dicts, lists and tuples; the 1e-9 floor, `decimals`, `digits`, `-0.0`, infinities, missing values; the size limits; the `strict` words exactly as `parity_audit.py` defines them.
- **`forbid`:** `for`, `while`, `comprehension`, dotted calls and package names with everything under them; scopes `editor` and `functions`, following a scoped function into the student's own helpers, and through import aliases (`from numpy import linalg as L`).
  New words the audit needs: `matmul` (`@`), `transpose` (`.T`), `method:<name>` (`.score`, `.sort`), `keyword:<name>=<value>`, and `allow:` (a list of the only calls permitted under a package).
  A ban on one part of an item, and "no import but these", stay checklist lines.
- **Partial grading** (D3): parts already computed are graded after an error; `...` reads "not set yet", also when a scaffold line such as `lam, Q = ...` cannot unpack; `raises`.

## Phase A2 — the runner carries programs (py4kids)

aio-005 runs `RunCase`s, which have one expression each, share one code text, and observe only after a clean run. This phase adds a second case shape; the first stays as it is for the Python books.

- **Envelope 5** (versions 4, 3 and 2 still served; ruling 12): `cases` may hold **program cases**: `{set, replace: [{target, expected, source}], parts: [{index, observe, rounding, strict, container, raises}]}`. `case-result` for one carries `outcomes: [{index, status: 'value' | 'not-set' | 'not-reached' | 'error', text, detail}]`. `forbid` and the editor's first line go with the run.
  A build-time span would be wrong as soon as a student types above a later input (F2-p01, p02, p05; F4-p08). So `case_program`, in the worker, finds the assignment to `target`, compares its syntax tree with `expected`, and splices at the place it finds; a mismatch is the "changed input line" message. Tested with lines inserted above a later input. Schemas, validators, limits and their agreement test change together.
- **A set is run once** for all its parts, in the kept worker, and each part is evaluated on its own afterwards, whether or not the program finished.
- **Expression items** (67, of which 23 also score printed parts):
  the program runs once on the printed data and its printed parts are observed first;
  each argument set is then bound in a separate scope over the student's globals, so an argument called `labels` cannot overwrite the student's;
  arguments are rebuilt for every call, because some items test that a function leaves them unchanged;
  identical calls on one set are made once and shared, unless a part asks for a fresh call;
  an authored assert that fails after a correct function loses no part.
- **Seeds:** `random` and `numpy.random` are seeded by the **set** number, in the exporter and the runner alike. The part's own case number is used only in its hash.
- Tests: a correct early part before an exception; a timeout and a Stop midway through a set; version 4 against 5 both ways.

### Rulings from building Phase A (2026-12-30)

- A program case also carries `arguments: [{target, source}]`, `setup` and `fresh`; the run carries `placeholders` (target and starter text), without which the worker cannot tell an untouched `0` from an answer.
- Set 1 is the printed data, and the run that argument sets share is seeded with 1. Seeds are reset before each part.
- A part calls the student's function itself when it repeats the call or also reads one of its arguments, so a mutation cannot hide behind a shared result.
- A wrong type keeps status `value`; its text starts with `!` and `detail` explains. A **reference** outcome with a `detail` fails `cases-check`.
- `strict: float64` and the like reject plain floats and lists; presence kind `array` means a NumPy array; `transpose` is `.T` and `.mT`, and `x.dot(y)` needs `method:dot`.
- Nesting over ten deep and texts over 20,000 characters are refused.
- **Precision:** with `decimals`, a value whose magnitude times 1e-12 exceeds 0.1% of the rounding unit is an authoring error; use `digits`. Six decimals on values above a million are finer than float roundoff.
- Authors choose sets on which an item's answers differ from each other: with precision equal to recall, swapped answers passed C1-p10.

## Phase B — `cases.yaml` and its checks

- One file per unit beside `practice/`, keyed by item id. It holds only what the audit table does not: the substituted input sets or argument sets, rounding (`decimals` or `digits`), `setup`, `require`, `unreachable` lines. Forms, parts, flags, bans and checklists are read from `curriculum/parity-audit.yaml`, so nothing is written twice.
  This plan may amend a table row where a case shows it to be wrong; the row is re-accepted, in both repositories. The table gains `presence: {name, kind}` on a checklist row (Phase C), and two part fields: `container: array`, and `combinations` (the reviewer's estimate behind an integer array under printed inputs).
- `py4kids-tools aio --book <id> cases-check`, in both repositories' gates:
  - the rules of design 019 D3's table, the rounding-boundary and near-zero rules, the size limits, D11's contamination test;
  - **Sets B and C only:** an array under printed inputs has at least eight numbers and `combinations` of at least 1e9; an unflagged part whose value turns out to be a scalar, a label or a short integer array fails; a predicate's reference value is `True`.
    Set A is exempt: `markers` in F1-p01 has five numbers, and its answers are published anyway;
  - **a substituted set must really differ, input by input:** in Sets B and C every name in `vary`, and every argument, differs from its printed value in every set (aliases and copies included), since a part may depend on one input alone (F1-p03's `costs` reads only `weights`). Sets differ from each other.
    An item whose substituted parts are all predicates is exempt (C11-p07 swaps the printed labels): a constant `True` reveals nothing;
  - rule 4 exempts constant `raises` parts as well as constant `True`;
  - **lists:** after the run, just before observing, each array-valued answer is replaced by its nested list and graded again. It must pass unless the part says `container: array`, which is allowed only when the statement asks for an array, a shape or a dtype. Rows that need it use `np.asarray` in `observe`;
  - **`forbid` against the reference and the starter:** a ban that hits the reference's own editor region, or the untouched starter's, fails. (F1-p13's ban covers the whole editor and would zero its own solution, whose check cell loops: it becomes `functions: [neighbor_counts]` and a checklist line.);
  - the leak function of `parity_audit.py` over every field;
  - **wrong solutions:** every scored part must reject each value mutant that applies to it (zeros, ones, shifted, reversed; a function returning its first argument), or the row lists the survivor with its reason. A wrong type never counts as a mutant.
    Every item also has at least one **authored mistake** a student would make (a wrong axis, `ddof=1`, statistics from test rows, unsorted eigenvalues) that fails some part.
    Authored mistakes live in `tools/aio/tests/mistakes/<unit>.py`, which the exporter never opens and the leak check skips;
  - a unit is `complete: true` only when every scored item of the table has its cases.
- **Input sets** follow the conditions in the table's `note`s (seeds that keep a stated gap, one best cutoff, a separated eigenvalue, …), which the author states as a `require:` expression, evaluated on the reference. A set that breaks its condition fails.
  In Sets B and C a `require` names no direction the student must explain (`abs(a - b) > 0.05`, not `a < b`), and `require`, `setup` reasons and `combinations` never leave the build.

## Phase C — export and leak boundary (py4kids)

- The hash-only opener (`solution_facts` of aio-005) also returns digests: it runs the reference on each set and hashes each part's `n1` text with the existing `case_hash` framing, in a mode that omits printed output.
- The bundle ships, per item, an allow-listed projection: inputs or arguments, `observe`, flags the page needs, rounding, `forbid` in words, checklist, hashes. Schema step, additive.
- **Checklist:** the table's written parts, plus the standard rules line ("I kept to this problem's rules: its allowed and banned tools, and the methods it asks for") unless the statement has no such rule.
- **Revision** covers every grading field and the checklist text; absent fields are omitted (D12).
- **Unfinished work cannot pass.** A required answer that is a checklist line but is written in code (C4-p14's `preds`, `test_acc`, `test_acc_raw`) also ships a **presence check**: the name exists, is set, and has the kind the statement asks for (array, number, bool, text, list, tuple or dict). "Not set" means its assignment is still the starter's, compared by syntax tree, or its value is `...`: some starters use `0`, `""` or a stub, and a right answer may equal it. The name and kind are the table's `presence` field, sent as an unscored part, and are in the revision. It reveals nothing and earns no percentage, but "passed" needs it.
- Multiple choice in Sets B and C still ships no hash.
- `LeakGuard` scans the new fields. Sentinels in a Set B and a Set C solution, as a value, a statement, a comment and an f-string, reach no bundle, page, projection, log or error.

## Phase D — the site (py4kids)

- An item with cases gets the locked Given panel, the editor, Run, Check, one row per part, and the percentage. The bans are listed beside the editor in words, before any Check.
- Check sends one `run` with program cases (Phase A2, envelope 5), shows each part as it arrives, and handles Stop, a timeout and a failed boot as designed.
- **Done:** design 019 D5. The score is the parts' percentage; passed also needs every presence check and every checklist line.
  The rule is switched on by an item field, `completion: 'cases+checklist'`, which only aio items carry. Many `python-concepts` case items have an `also_check` list and pass on cases alone today; they keep passing, and a regression test says so.
  Ticks are stored as events with the item's revision; a new revision or an untick clears them. The pager, strip, map, unit status and progress export read one function.
- **Fewer than ten cases:** the schema, `check-model`, `mastery-score`, the projection and the page attributes accept a smaller declared `n` when the item carries `single_set: true`. The Python books' floor of ten stays. Tested from a two-part item (C4-p16) to "passed".
- "Try other values" steps over input sets; "Check these values" grades every part of the selected set.

## Phase E — two runtimes

`site/scripts/aio-two-runtimes.ts`, run under Node with the pinned Pyodide and wheels: every reference program and set, every part, the same hash as the exporter's; every list variant; every independent solution; every authored mistake and value mutant, with the same verdict as in CPython; and D11's contamination runs in the real worker.
An item that cannot agree falls back to `self` in the table, with the reason. Results join `browser_runs.json`.

## Phase F — the pilot

F1 (numpy basics), C1 (metrics), C4 (files, pandas, scikit-learn) and F6 (SVD, invariants): 59 code items, all but the `self` ones scored.
Cases are written by fresh Opus subagents, one per unit, from the table and statements. Independent solutions (another fresh session, statements only) run through every case; each disagreement is settled before the gate.

## Phase G — verification (named)

- **Registry:** `test_cases` becomes legal on an aio book in `books.yaml`, `tools/books.py` and both `ci-local.sh` step-1 lists; aio books go to `tools/aio`'s check, never to `tools/cases.py`.
- Unit tests for each rule, with a failing fixture; golden vectors for `n1` and for the Python books' unchanged `canonical`.
- `cases-check` for the four units; the two-runtime run; the independent solutions; the mutants.
- Playwright: a correct, a partly correct and a wrong program in each set; a ban; a changed input line; "not set yet"; a mixed item that is passed only with its checklist, and not after unticking or a new revision; Try other values, whose results never enter the score; a changed rounding or ban that voids an old pass; all boxes ticked with `...` left in, which is not passed; Stop midway; a Set A solution only after an attempt, a Set B and C one never; offline.
- Latency on the pilot's real programs against D11's targets.
- The Python books' bundles are byte-identical except version and release stamps.
- `ci-local.sh --all-books` in both repositories (in py4kids, as plan ci-003 leaves it); then deploy and one live check.
- **Pages and runners of different releases** (ruling 12): this runner serves envelopes 2 to 5, so aio-005 and aio-006 may be deployed one after the other or together.
  `e2e-pwa/packages.spec.ts` runs saved books from the release before aio-005 on this one, both ways round, and `e2e/envelope-version.spec.ts` asks the real runner in each version.

## Proposed amendments to design 019

- **D5:** under printed inputs, "an array with at least eight non-integer numbers" becomes "an array of at least eight numbers whose joint values cannot be enumerated (at least 1e9 combinations)". Integer slices of simulated data qualify.
- **D3:** `forbid`'s added words; `require:`; presence checks; rule 4's exemption for `raises`.
- **D1, D11 (envelope):** a runner serves the versions that saved pages may still speak, and not only the release before (ruling 12).
- **D11:** an expression item's argument sets share one run of the student's program; each set gets its own scope. The contamination test covers argument sets forward, in reverse and alone.

## Out of scope

- The other 21 units (aio-008 on), Try-its (aio-007), variants of short answers.
- The errata found by the audit (aio-009): C2 formatting, F1-p11, F2-p20, F3-p18, F7's check cells and others. F1-p11, C4 and F6-p25 are in pilot units, so **aio-009 merges before Phase F**.

**Limits of the shared worker:** attributes of library modules that were loaded after the worker's snapshot are not restored when a program patches them, so such a patch reaches the student's later runs and Checks.
Reloading the page clears it, and so does any fresh worker.

**Left for the roll-out (aio-008):** wrong solutions for C9-p18, C11-p17 and C11-p18; the optional line for given probe results (C8-p05, p06; C12-p07, p08).
**Belongs to aio-005 Phase E:** always send `packages`; `RunnerBootError.message`; the plots note not labelled "Error"; the page's package set in `connectRunner`.

## Plan Review

### Round 1 (1b2dc370, v1)
**[codex] gpt-6.3-astra: REJECT.** Eight findings, all `[FIXED]`: substituted sets equal to the printed data; unfinished work passing on ticks (presence checks); the runner's multi-part shape (Phase A2); the printed-array rule scoped to Sets B and C; fewer than ten cases; independent and wrong solutions in both runtimes; the registry flag; the counts.
**[opus] Opus 5.6: REJECT** ("I expect to approve once they are folded"), after running the pilot's reference solutions. Nineteen findings, all `[FIXED]`: 1 Phase A2; 2 small counts; 3 `completion` for aio items only; 4 mutants that mean something; 5 lists and `container`; 6 `forbid` run on the reference and starter; 7 expression items; 8 scope; 9 `require` without direction; 10 mistakes outside the leak check; 11 seeds by set; 12 `raises`; 13 and 18 owners named; 14 prerequisites; 15 to 17 and 19 details.

### Round 2 (4d3549a3, v2): CONSENSUS
**[codex] gpt-6.3-astra: APPROVE.** **[opus] Opus 5.6: APPROVE WITH NITS:** four SHOULD and three NIT, all `[FIXED]` in v3: inputs found in the worker, `presence` as data, starter placeholders, difference input by input, wording.

## Content Review

### Site part, round 2 (0cb8b30d)
**[codex] gpt-6.1-terra: APPROVE.**
**[opus] Opus 5.6: APPROVE WITH NITS**, with 6fb1dc5d (`wide_ints.py`) reviewed too: 7,501 random calls compared with 64-bit Python, two differences.
- `[FIXED]` An `AxisError` came out as a plain `IndexError`.
- `[FIXED]` A single `np.uint64` beyond 32 bits gave an `OverflowError`.

### Delta review of the merge with aio-005 (d833010e to ae309166)
**[codex] gpt-6.1-terra: REJECT.** **[opus] Opus 5.6: REJECT**, one Must Fix.
- `[FIXED]` This page beside a runner of `[2, 3]` (an update cut off between the origins) refused a saved Python book.
- `[FIXED]` A saved book's old pages (version 3) beside this runner, after a complete update, got no answer at all. This is the common case.
- `[FIXED]` A stopped or unscored "Check these values" started the practice line.

**Round 2 (ae309166 to 8c081bfa): [codex] gpt-6.1-terra: REJECT**; the first finding is closed, one new.
- `[FIXED]` With two requests on their way to an older runner, a Stop pressed after the first was refused and before the run was did not reach the run. A run now remembers its Stop, which goes again after the run.

## Post-Execution Report

**2026-12-31.** Released together with aio-010 and aio-007.

- **Shipped, py4aio:** `tools/aio/case_program.py` for both runtimes, `cases.yaml` and `cases-check`, and the cases of the pilot units F1, C1, C4 and F6.
- **Shipped, py4kids:** programs with cases in the runner (envelope 5), the export with its leak boundary, Check and "Try other values" on the pages.
- **Scored:** 58 practice items. The rest of the pilot stays self-checked.

**Verification**

- `bash scripts/ci-local.sh --all-books` in py4aio at `de35989` (2026-12-31): **ALL GREEN**, exit 0. The root suite 1,276 passed; `tools/aio/tests` 3,322 passed, 160 skipped; both books' notebooks, checks, mutation verifiers, `overlap-scan --require-corpus` and all editions passed.
  A first run stopped at step 2 because `site/ids/` had not been copied from py4kids; `de35989` brings the ledgers.
  The 160 skipped tests are exactly those that need py4kids' runner (`test_site_tryits`, `test_site_cases`, `test_case_runs`, `test_site_runnable`). They passed in py4kids on the release branch before its last test fix (`2d6cdcc8`).
- Two runtimes, with the independent solutions and the authored mistakes: all scored items agree in CPython and in the browser's Python.
- Playwright on the merged release: `program-cases` 13, `envelope-version` and `aio-runs` 13, offline 6 and `packages` 13, all passed.
- Latency on the pilot's programs: a warm Check takes 0.3 to 1.5 s, the first one on a page 5.6 to 10.8 s.

**Changed on the way:** the runner serves every envelope that a saved book's pages may still speak (ruling 12), found by the delta reviews.

**py4kids, 2026-12-31.** `scripts/ci-local.sh --all-books` at `236fa8ae` (py4aio `24839b61` mirrored): **ALL GREEN**. Python tests 7,505 passed (2 skipped) and 85; site vitest 928, runner vitest 144; Playwright 500, offline 40, test-hooks build 10, reference solvers 5.
A first run, at `e6623dc9`, failed one offline test: the audit counted a runner frame's document that the browser dropped with its page as not answered from the caches. It could not be brought back in 22 repeats. The audit now excuses exactly that case (`236fa8ae`; [codex] gpt-6.1-terra APPROVE in round 3, [opus] Opus 5.6 APPROVE WITH NITS, folded).
By hand on the same commit, because the CI leaves aio content out: `browser-runs.sh --check` (all 763 and 25 programs run; all 73 and 6 items with cases agree in both runtimes) and the six site suites of `tools/aio/tests` (245 passed).
The Python, contest and ACSL bundles equal those of schema 3.4.0, stamps aside.

**Not done when this was merged:** the deployment and the live check.

## Rulings during implementation (for the content gate)

1. **The leak rule is design 019 D5, read strictly.** In Sets B and C an answer with few plausible values (a choice, label, verdict, count, accuracy or chosen k) is a checklist line with `presence`. No predicate computes it.
   The first pilot round scored such answers by predicates, on wrong advice from the coordinator; the gate refused that, and the rows were corrected.
2. **`cases-check` enforces it.** An `observe` of Sets B and C may hold no expression over Given names alone whose value is a named answer, unless the statement prints that value or expression.
3. **`property` (a proposed amendment to D5).** A predicate may read an answer that has few plausible values, or small whole numbers in an array, when it states a property that gives no value away and the row carries a reviewed reason. Used on F1-p11 (its faces, totals and averages), F1-p13 and C1-p13 (its row and column totals). F1-p11's histogram counts are a checklist line.
4. **Residuals.** A real-valued scalar may be tested by a residual under printed data (F1-p11 `per_die_mean`, F1-p20). D5 already allows residual bounds.
5. **`presence` has a kind `values`:** an array, a Series, or a flat list or tuple, for answers whose statement names no container.
6. **Putting printed values back into a replaced input is refused,** like rebinding it. The check reads the final values, so it does not stop a student who swaps them in and out on purpose. D5's hashes only deter casual reading.
7. **C4-p15 is `self`.** The parts that the leak rule leaves score only a line that its statement prints.
8. **The other units' rows** still break ruling 1 (73 warnings in `aio-ml`). Each is corrected at its roll-out. aio-008 must name this as a condition: no unit gets cases while `cases-check` flags its rows.
9. **`cases-check` grades the independent solutions** of each unit.
10. **Names added to a library.** A name that a part or a run adds to a library's module goes afterwards, whatever its value (`np.marker = np.linalg` too), unless its value is, or was defined by, a module of that library that was loaded since the last clean state.
    Such a name came with a late import (`scipy.optimize`, scikit-learn's halving search), so it joins the clean state for later parts, sets and Checks.
11. **An item with a blank required answer does not count toward its unit.** Such an item is not passed; it does not meet the unit's 80% rule either. (This replaces an earlier ruling of the coordinator, that the 80% needs the ticks alone.)
12. **The runner serves every version that a saved book's pages may speak: 2, 3, 4 and 5.** "The release before" (N−1) is not enough.
    A saved book is served from the site's own cache first, so its pages keep their old scripts until the book is opened again online, however many releases later that is.
    Version 2 came with the first release that could save a book (plan 105), so no saved page speaks version 1. A version can go only when no saved book can still hold its pages.
    (Version 2 was added when aio-005 and aio-006 were merged for one release; aio-005's own runner serves it too.)
    Until then the browser test's `DEPLOYED` stays at the release before aio-005 (2187c82d).
    A page speaks the highest version that both sides know. What that version cannot say is refused in the page, with the words of an unfinished update.
    A request of a version that the runner does not serve, older or newer, is answered with `version-mismatch` and never with silence.

    The clients and parsers of the releases, each page beside each runner (state, lesson run, Python Check, ACSL answer, reset and Stop):

    | page | runner before aio-005 `[2, 3]` | aio-005's `[2, 3, 4]` | this one `[2, 3, 4, 5]` |
    |---|---|---|---|
    | saved before test cases (2) | all work, in 2 | all work, in 2 | all work, in 2 |
    | before aio-005 (3) | all work, in 3 | all work, in 3 | all work, in 3 |
    | aio-005 (4) | all work, in 3; packages refused | all work, in 4, packages too | all work, in 4, packages too |
    | this one (5) | all work, in 3; packages and test cases of programs refused | all work, in 4, packages too; test cases of programs refused | everything works, in 5 |

    `runner/test/main.test.ts` runs the real clients of 8d669409 (version 2) and 2187c82d (version 3) against this runner. A page of version 2 asks for no test case, so its row has none.

    At ae309166 two of the first nine failed: page 3 beside `[4, 5]` had no answer, and page 5 beside `[2, 3]` refused everything.
