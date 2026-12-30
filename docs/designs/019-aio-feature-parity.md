# Design 019 — Feature parity for the AI Olympiad books

**Status:** APPROVED v6 (2026-12-30), after six rounds: [codex] gpt-6.3-astra APPROVE on v6; [opus] Opus 5.6 APPROVE WITH NITS on v3, nits folded.
**Author direction (2026-12-30):** "auto pilot all parity features update for this book against the sister books from ../py4kids (acsl & python learning books)".
**Builds on:** design 014 D7 (the aio site contract), 015 (cases, Try-its, mastery), 017 (question variants), 018 (short-answer variants), and the author's aio-003b decisions of 2026-12-06.
**Repositories:** the site, runner, exporter and case tools exist only here (py4kids). The books and `tools/aio/` are shared with `weiboz0/py4aio` and are mirrored there (py4aio D-007). This design is kept in both.

## 1. Purpose

A student of `aio-ml` or `aio-dl` should get what a student of *Python, Concept by Concept* or *Contest Python: ACSL* gets:
run code on the page, have work checked and scored, practise each concept where it is taught, retry with other values, and see progress per concept.

| Feature | Sister books | aio books today | Decision |
|---|---|---|---|
| Run lesson and practice code | yes | read-only | D1, D2 |
| Checked, scored exercises | ten or more cases | Set A multiple choice only | D3–D5 |
| Confirmed check tags | yes | `proposed` | D6 |
| Concept taught at a named section | `teaches:` markers | unit-level list | D7 |
| In-class Try-its, one per concept | yes | none | D8 |
| Try other values (017) | every case item | none | D9 |
| Generated short-answer variants (018) | ACSL, rolling out | none | D10 |
| Concept progress and unit status | yes | bars with no scored evidence | follows from D5, D7, D8 |

### Measured (2026-12-30, on the books at py4aio `e3d2295`)

- `aio-ml`: 19 units, 149 concepts, 69 lesson parts, 437 practice items. `aio-dl`: 6 units, 37 concepts, 37 parts, 148 items.
- **Code items a browser can run:** 268 (248 in `aio-ml`, 20 in `aio-dl`): neither multiple choice nor proof, and with a reference solution free of torch, torchvision, gensim and seaborn.
  In 120 of them the solution defines no function: the answers are top-level variables computed from given data.
- **Feasibility:** of all 418 solutions free of those packages (every type), 409 run unmodified under Pyodide 0.27.8 (numpy 2.0.2, pandas 2.2.3, scipy 1.14.1, scikit-learn 1.6.1, matplotlib 3.8.4).
  Six failures read their own source with `inspect`, which the probe did not support; three are wasm32's 32-bit integers.
- **Start-up cost** (Node, one run): no packages 2.1 s, numpy 2.3 s, all five with their usual imports 13.1 s. A run itself is at most 2.4 s.
- The 19 wheels total 44.7 MB; the largest (scipy) is 13.5 MB, under the 25 MiB per-file limit.

## 2. Decisions

- **D1 — Packages in the runner.**
  - The build fetches the Pyodide 0.27.8 wheels of numpy, pandas, scipy, scikit-learn, matplotlib and their dependencies from the official jsDelivr distribution,
    verifies each against the sha256 in the npm-pinned `pyodide-lock.json`, caches them under `build/`, and serves them from the runner origin (author, 2026-12-06). They are never committed.
  - **Their own release section.** Wheels live under `/pyodide-packages/<version>/`, listed in a new `packages` section of the runner's `release.json` with a cache kind of their own.
    They are in neither the shell set nor the shared Pyodide set, so a Python book's page or offline download never fetches them. An aio book's `precache` names them, and cleanup, sweep and the offline-upgrade path treat them as a third kind.
  - **Envelope version 4.** A `run`, `reset` or `ping` may carry `packages`, a subset of the closed set. Version 3 is still served (N−1) and means none.
  - **Workers are chosen by package set.** The page asks for its set with its first `ping`; the spare is booted for the last set asked for, and a spare of another set is retired, still within three workers.
    Packages load, and their modules are imported, before `seal()` and before any budget starts, so a student's `import` costs nothing.
    Packages are declared per item (computed from its imports), so a numpy-only item never waits for scikit-learn.
    A worker holding a superset serves a request, and the spare is booted for the union of the sets the page has used, so mixed pages do not reboot repeatedly.
    A lesson session boots with the whole lesson's set. A supported package the item did not declare may be absent; the error then names it and says this exercise does not provide it.
  - matplotlib uses the Agg backend. Figures open at the end of a run return as PNG images, capped in count and size, and are shown under the output.
- **D2 — What is runnable.**
  - A block or item is runnable when no code up to it, **and for an item its reference solution too**, imports a package outside D1's set or launches a process, and every file it reads is a tracked, shipped file.
    The rule is computed, never hand-set. Only the resulting boolean and the package list are exported from a solution.
  - seaborn, gensim, torch and torchvision code stays read-only with its output (author, 2026-12-06).
  - **Honesty about aio-dl.** Its subject is PyTorch, which no browser Python provides, so most of its code stays read-only. Parity there means checked concepts, Try-its and variants through numpy and short answers.
  - **Files.** A session mounts the unit's layout (`data/` beside `practice/`) and runs in `practice/`, so `../data/train.csv` works. Mounted paths keep the envelope's no-dot-segment rule; only the working directory changes. Hidden and local-only files are refused by name and by the leak guard.
- **D3 — The `program` case form.** Design 015's expression form stays for items whose slot defines functions. The new form covers the rest, and multi-slot items.
  - **The program** is the statement's code cells in order, split **by statement**, not by cell.
    The **Given** region is every top-level statement before the first slot (a `YOUR CODE HERE` marker, a placeholder comment alone in a cell, an `...` assignment, or a function whose body is `...`), including those inside the slot's own cell; it is the locked panel. Everything from the first slot on is the editor. The student sees one editor, as today.
  - **Inputs.** The entry names `inputs:`. Each is one top-level assignment (a tuple target such as `X, y = make_classification(...)` counts as one), in the Given region or in later authored code.
    Each case maps inputs to replacement **source expressions**. The right-hand side need not be a literal.
    An input in later authored code is replaced in the submission by syntax tree; if the student changed that line, Check says so and does not score.
    CI requires each input to be assigned exactly once, with an equal syntax tree, in both the statement and the solution. The reference program is the solution's code cells, less top-level asserts, with the same replacement.
  - **Observation.** Each case is (input set, named part), and a part has an `observe:` expression. An item with five parts and two sets has ten cases. A set is run once for all its parts.
    **If the program raises, the parts already computed are still graded**; the rest say "not reached" with the error. A part still equal to `...` says "not set yet". So partial work earns partial credit.
    A part may declare `raises: ValueError`, observed as the exception's class name.
  - **Fixed-data items** compute named answers from data the statement fixes in prose or in values that cannot change without contradicting it. They have one input set and declare `single_set: <reason>`; their cases are their parts, however many.
    Wherever the data can vary, the author adds sets to reach ten. The audit counts them (a first pass finds inputs before the first slot's cell in only 18 of 95; the statement split raises that), and the content gate decides each.
  - **Only the observed value is hashed.** Printed output is shown and never hashed, unless the entry declares `stdout: true` because the statement fixes the text.
  - **Design 015's eight rules, for `program` entries:**

    | Rule | Here |
    |---|---|
    | 1 ten distinct cases | changed: parts × sets at least ten, or `single_set`; the exact-ten wording was already superseded (acsl-cases-002) |
    | 2 clean and stable on two runs | kept |
    | 3 every given is read | kept, for `inputs` |
    | 4 observations not all identical | kept, per part across sets; a constant-`True` predicate is exempt |
    | 5 line coverage | changed: plotting statements and validation branches the statement does not demand are exempt, with a reason; demanded ones take a `raises` case |
    | 6 givens lead the solution | dropped: inputs are found by name |
    | 7 redefinition detector | kept, for `inputs` in the Given region |
    | 8 `setup` rebinds what `expr` reads | expression form only |
  - **`forbid:`** lists banned constructs (`for`, `while`, `comprehension`, calls by dotted name such as `np.histogram`), and its scope: `editor`, or `functions: [names]`. It never scans the Given panel. A violation is reported in words and scores zero, as the statement says.
- **D4 — Values and tolerance.** aio entries use a new canonical form, `n1`. The Python books keep today's `canonical` text byte for byte, pinned by a golden vector file.
  - **Scalars.** A numpy scalar equals the Python scalar of the same value (`np.int64(3)`, `np.int32(3)` and `3` are one value), unless the entry says `strict_type: true`. A bool is never a number, and otherwise numbers compare by value: `3` equals `3.0`, and an integer array equals the same float array. Infinities are the texts `inf` and `-inf`.
  - **Arrays** are (shape, class, values). The class is `bool`, `number`, `complex` or `text`, decided by content for object and string arrays, never a bit width. A 0-d array is its scalar.
    `strict_type: true` adds the container kind, the dtype (with its bit width for floats, and for integers only when the statement names one), and the number of dimensions. **It is required wherever the statement asks for a type** (C12 p06 demands `float64` arrays, 0-d included); the audit records that.
  - **pandas.** A Series is (index labels, name, values); a DataFrame is (index labels, ordered columns, each column's class and values). NaN, None, NaT and NA are one missing value. A categorical is its values; a datetime is its ISO text.
  - **Refused:** sparse matrices, estimators, and anything over 200 numbers or 50 non-integer ones. Observe an attribute, a predicate or a summary.
  - **Rounding.** `decimals: n` (absolute; default 6) or `digits: n` (significant). `-0.0` becomes `0.0`.
    In both modes and both runtimes, `|x| < 1e-9` is first taken as zero, so roundoff zeros in centred data or `Q.T @ Q` agree.
    CI fails a case when a reference value is within 0.1% of a unit from a rounding boundary, or lies between that floor and half a unit. About one number in 500 lands there by chance (one 50-number array in ten), and the author then picks another input.
    A residual is observed through a predicate (`abs(r) < 1e-9`).
  - **Non-unique answers** (eigenvector and SVD signs, cluster labels, tie order) are observed through an invariant; a reviewer duty.
  - **Two runtimes must agree.** A CI step runs every reference program through every case under the same Pyodide and wheels and requires the same hash. Inputs keep integers inside 32 bits.
    The gate also runs an independently written solution, and at least one wrong one, through every case.
  - An item that cannot satisfy these rules falls back to `check-self`, with the reason recorded in `cases.yaml`.
- **D5 — Which items are checked how, and what stays hidden.**
  - Runnable code items in every set: cases (D3), scored.
  - **Multiple choice: `check-answer` in Set A only, as today.** Sets B and C stay `check-self`. Their letter could be recovered from a published hash in five tries, which would break design 014 D7. (v1 proposed hashing them.)
  - Proofs, and code bound to torch, gensim or seaborn: `check-self`, as today.
  - **Mixed items** (prose and code) carry both: the cases score the code, and `also_check` lists the written parts.
    The score stays the cases' percentage. An item shows as passed at 100% of its cases, and counts toward its unit's status at the unit rule's 80% (design 015 D5), as in the sister books; both *also* need every `also_check` line ticked on the current revision; unticking one undoes it.
    The checklist text is part of the revision. The pager, concept strip, map, unit status and progress export all read this one rule.
  - **Set B and C cases must not reveal an answer to the printed problem.** The hashes are public and each can be guessed on its own, so the rule is about what is hashed, not how it is encoded:
    - **Never observed under the printed inputs, in any form:** a part with few plausible values, such as a choice, label, verdict, line number, name or count, alone or in an array. The audit marks these `enumerable`.
      In the `program` form such a part is never observed under substituted inputs either.
      In the expression form, a function's returned count or label may be observed on other data (C1 p10): the printed problem asks for the function, not for that value.
      Substituted inputs are chosen without reference to the printed answer, and no published rule relates the two, so nothing can be inferred from one to the other.
      For the expression form, a call on the statement's own data counts as the printed inputs.
    - **A scalar final answer is hashed only under substituted inputs**, never under the printed ones. Recovering it then says nothing about the printed problem.
    - **Under the printed inputs** (so in every `single_set` item) only two things are hashed: an array with at least eight non-integer numbers, or a predicate whose reference value is `True`, such as an invariant or a residual bound. A constant `True` reveals nothing.
    - **No required part may drop out.** Every answer the statement asks for is a scored part, or a line of the item's required checklist (`also_check`, revision-bound, so "done" needs it), or the whole item is `check-self`.
      C4 p14 (Set C) is the example: its predictions and its two accuracies (counts out of 20) are checklist lines, and its intermediate arrays are scored; the item is never complete while they are `...`. The audit records where each required answer goes, and CI fails an unplaced one.
    - An item left with no part is `check-self` (C4 p23, which asks for line numbers and names).
    - Case fields may not contain an expected value, or a statement of the reference solution that the shipped statement does not already contain, or an equivalent expression. CI compares normalised syntax trees and literals; reviewers check equivalence. Each rule has a failing fixture.
    - As in design 015 D3, a hash deters casual reading; it is not secrecy. These rules keep what it could reveal harmless.
  - Written solutions: unchanged, Set A only, after an attempt.
  - **The leak boundary is amended, not dropped.** One hash-only opener reads an unselected solution and returns only digests, the runnable boolean and the package list. `LeakGuard` scans the new fields with statement-level signatures, and the bundle ships an allow-listed case projection.
    A planted sentinel in a Set B and a Set C solution must appear in no bundle, page, projection or error message.
  - Mock tests are unchanged: read and attempt, with nothing to check on the page.
- **D6 — Confirmed tags.** Each item's check kind is reviewed once at its unit's rollout; `site.yaml` becomes `classification: confirmed` when a book is complete.
- **D7 — Teaching markers.**
  - Every `concepts_taught` id is marked once, by `teaches:` metadata on the opening cell of the section that teaches it.
  - One shared reader in `tools/aio/` gives the ordered lesson: the overview, then `lessons/NN-*.ipynb`. Markers, Try-it matching, ordered closure, export and overlap all use it.
- **D8 — Try-its.** At least one per taught concept (186), after its marker and before the next.
  - A concept practised in portable code gets a ten-case program Try-it. A theory concept, or one whose code needs torch, gensim or seaborn, gets a short-answer Try-it whose answer a verify cell computes (ACSL's rule: match the concept).
    Expected split, confirmed per unit: about 100 program and 85 short answer, with nearly all of `aio-dl`'s 37 short answer.
  - **A short-answer Try-it must test the concept.** The content gate rejects one that a student could answer by arithmetic without knowing the concept.
  - Solutions go in `lesson-solutions.ipynb`, one per unit, which joins solution execution, hygiene, prereq, overlap and the editions. The Student Edition prints the Try-it boxed; the Teacher's Edition adds the solution.
- **D9 — Try other values.** Design 017's control appears on every item whose cases have at least two input sets, stepping over sets. "Check these values" grades every part of the selected set.
- **D10 — Short-answer variants.** Design 018's `variants.yaml` and generators, for D8's numeric short-answer Try-its. Multiple choice is excluded.
- **D11 — One worker per Check, for package items.**
  - Ten fresh workers would take about two minutes with all packages. A package item's cases run in one worker instead: a fresh namespace and directory per case, reseeded `random` and `numpy.random`, `plt.close('all')`, and restored numpy error state, print options and pandas options.
    The first timeout ends the Check: the remaining cases are marked "not run: time limit", so a looping program costs one budget, not ten. **Stop also ends it:** the worker is replaced and the attempt is recorded as stopped and never scored, as today.
    Between cases the runner also drops modules loaded from the case directory and restores `os.environ`, `matplotlib.rcParams`, warning filters, and the top-level attributes of the loaded packages.
  - What is given up: a patch deep inside a library persists into later cases of the same Check. A statement that asks for patching uses one worker per case (`isolate: true`).
  - A contamination test runs each reference program's cases in order, in reverse, and alone; all must agree.
  - The Python books keep one worker per case.
  - **Target:** on the reference machine, a ten-case Check on a warm page takes under 5 s for numpy items and under 10 s for the full set.
- **D12 — Revisions.** An item's revision covers every grading field it uses: inputs, parts, `observe`, rounding, `forbid`, `strict_type`, `stdout`, and a mixed item's checklist. Absent fields are omitted, so no existing item's revision changes.
- **D13 — Content rules.** Every new statement and solution follows the aio laws. Separate fresh Opus sessions write statements and solutions, and the gate solves blind. No existing statement is rewritten; markers and Try-its are the only lesson edits.

### Amendments to earlier decisions

| Decision | Change |
|---|---|
| 014 D7 | An unselected solution may be read by the hash-only opener (D5); `answer_visibility: none` is unchanged |
| 014 D7 and §4, aio-003b | "Runnable Set A items with `check-asserts`" is replaced by cases (D3). Between aio-005 and an item's cases, a runnable item has Run and its self-check |
| 014 §4, aio-004/005 | Classification moves into the unit rollout (D6); the plan numbers are reused in §3 |
| 015 D3 | The `program` form, `n1` values, `forbid`, `single_set`, and D11's worker rule, for aio books only |
| 015 D4 | Markers and Try-its on aio books, over a multi-part lesson |
| 017 D6 | "The aio books show nothing new" ends with D9 |
| 018 D8 | aio books may opt in |
| `books.yaml` | `test_cases`, `teaching_markers`, `try_its_complete` and `answer_variants` become legal on an aio book, validated in both repositories |

## 3. Rollout

| Plan | Scope | Done when |
|---|---|---|
| **aio-004** Item audit | A computed and reviewed table of all 585 items: check kind, case form, inputs, parts, packages, files, fallback reason; the marker section and Try-it form of all 186 concepts | every item and concept has a row; both reviewers agree on a sample |
| **aio-005** Runner | D1, D2, D11: packages, version 4, images, files, one-worker checks, runnable classification, offline | a numpy block, an sklearn fit and a plot run online and offline; the latency targets hold; Python books download nothing new |
| **aio-006** Checks | D3, D4, D5, D12 and the two-runtime check; pilot on F1, C1, C4 (files, pandas, sklearn) and F6 (SVD, proofs) | pilot items score in the browser; wrong solutions and the planted leaks fail |
| **aio-007** Teaching and Try-its | D7, D8 and editions; pilot on F1, C4 and B2-019 | every pilot concept has its marker and Try-it |
| **aio-008 …** Roll-out | cases, markers and Try-its together, a few units per plan, `aio-ml` then `aio-dl` | each unit complete |
| **then** Variants | D9 with aio-006; D10 per unit group | numeric short answers have ten variants |
| **last** | D6 `confirmed`; `try_its_complete: true` on both books | §1's table holds |

**Who runs what.** py4kids runs the runner, site, two-runtime and browser checks, and deploys.
`n1`, the `program` transformations and `forbid` are one standard-library module in `tools/aio/`, which `runner/scripts/build.ts` bundles into the worker, so both runtimes and both repositories use the same file.
Everything that validates book content (the ordered-lesson reader, `cases.yaml` shape and rules, markers, Try-it closure, `lesson-solutions` execution, hygiene, overlap) lives in shared `tools/aio/`, so both repositories run it.
The two-runtime check is py4kids-only, and its result is recorded in the plan. Both pass `ci-local.sh --all-books` for a content plan.

## 4. Verification

- **Runner:** package-set worker selection and mixed-session requests; version 3 against version 4; images; a package outside the set is refused; the network stays sealed after packages load; cold download, offline use and an offline upgrade, for an aio and a Python book.
- **Cases:** design 015's rules as amended; the two-runtime agreement; boundary, near-zero and size rules; the contamination test; alternative correct solutions pass and wrong ones fail, in both runtimes.
- **Leaks:** D5's sentinels; a Set B or C multiple-choice item ships no hash.
- **Mastery:** adding a `forbid` or changing a rounding invalidates an old pass; legacy revisions are unchanged.
- **In the browser, as each pilot's exit criteria:** "Try other values" keeps its results out of the score; a mixed item is done only with its checklist, and unticking or a new revision undoes it in every progress view; Stop leaves an unscored attempt; a Set A solution appears only after an attempt, and a Set B or C one never.
- **Completion:** a fixture item with a required answer left as `...` is never passed, whatever its other parts score.
- **Regression:** the Python books' bundles are byte-identical to the merge base except the schema version and release stamps, and their golden canonical vectors are unchanged.
- **Lessons:** failing fixtures for a marker, a Try-it, an overlap hit and a closure breach in a *later* lesson part.

## 5. Non-goals

- PyTorch, gensim or seaborn in the browser. A server-side runner.
- Marks or accounts. Checking proofs automatically.
- Checked or varied mock tests. Published answers for Sets B and C.
- Rewriting existing lessons or practice statements.

## 6. Risks

- **Version skew** (numpy 2.0 in the browser, 2.5 in the exporter): caught per case by the two-runtime check.
- **First-run wait** (about 13 s, 44.7 MB for the full set): only on pages that need it, started when the page asks for Python, cached afterwards, and shown as progress.
- **Volume** (268 case candidates, 186 Try-its): the audit fixes the real numbers first; then a few units per plan.

## Design Review

### Round 1 (73cf55b5, v1)
**[codex] gpt-6.3-astra: REJECT.**
1. `[FIXED]` BLOCKER: Set B and C letters recoverable from a public hash. → D5: they stay `check-self`; enumerable observations are banned in those sets.
2. `[FIXED]` MUST: the case forms cannot represent the pilot. → D3 `program` form.
3. `[FIXED]` MUST: no numeric correctness contract. → D4.
4. `[FIXED]` MUST: offline packaging and worker selection. → D1.
5. `[FIXED]` MUST: stale mastery after a grading change. → D12.
6. `[FIXED]` MUST: Try-it checks miss lesson parts. → D7's shared reader; §4 later-part fixtures.
7. `[FIXED]` SHOULD: supersession and CI ownership. → the amendments table; "Who runs what".

**[opus] Opus 5.6: REJECT.**
1. `[FIXED]` BLOCKER: neither form fits top-level answers. → D3; aio-004 classifies every item first.
2. `[FIXED]` BLOCKER: hashing stdout fails correct students. → D3: only the observed value.
3. `[FIXED]` BLOCKER: ten workers per Check. → D11, with latency targets.
4. `[FIXED]` MUST: near-zero rounding. → D4 `decimals`, `-0.0`, noise floor, predicates.
5. `[FIXED]` MUST: numpy and pandas canonical form. → D4.
6. `[FIXED]` MUST: multiple-choice letters. → D5.
7. `[FIXED]` MUST: the structural leak rule. → D5 hash-only opener, statement-level signatures, sentinels.
8. `[FIXED]` MUST: runnable rule. → D2 reads the solution's imports.
9. `[FIXED]` MUST: offline claims. → D1's own section and cache kind.
10. `[FIXED]` MUST: amendments and flags. → the amendments table.
11. `[FIXED]` MUST: verification in py4aio. → "Who runs what".
12. `[FIXED]` SHOULD: volume. → §1. 13. `[FIXED]` mixed items → D5. 14. `[FIXED]` data files → D2. 15. `[FIXED]` wider pilots, audit first → §3. 16. `[FIXED]` Try-it quality → D8.
17. `[FIXED]` NIT: `forbid` scope → D3. 18. `[FIXED]` NIT: byte-identity wording → D12, §4.

### Round 2 (b6778584, v2)
**[codex] gpt-6.3-astra: REJECT.** Round-1 items 2, 4, 5 and 6 closed.
1. `[FIXED]` BLOCKER: enumerable answers inside arrays still leak. → D5 bans them by plausibility, not type, with a CI floor and fallback.
2. `[FIXED]` MUST: required dtype and dimensionality lost; infinities. → D4 `strict_type`.
3. `[FIXED]` MUST: mixed-item completion. → D5, D12.
4. `[FIXED]` MUST: Stop must not continue. → D11.
5. `[FIXED]` SHOULD: browser acceptance checks. → §4.

**[opus] Opus 5.6: REJECT** ("with A to E fixed I expect to approve"). Round-1 items closed except as below.
- `[FIXED]` BLOCKER A: whole-cell split misses data in the slot's cell. → D3 splits by statement; later inputs; tuple targets; once-only CI rule.
- `[FIXED]` MUST B: the Set B and C rule conflicted with predicates and did not hide scalars. → D5.
- `[FIXED]` MUST C: one failing slot zeroed every part. → D3 partial grading.
- `[FIXED]` MUST D: near-zero rule rejected ordinary arrays. → D4 floor.
- `[FIXED]` MUST E: rule-by-rule table and `raises`. → D3.
- `[FIXED]` SHOULD F timeouts, G package thrash, H isolation, I solution lines, J module home, K failure odds, L integer against float. → D11, D1, D11, D5, "Who runs what", D4, D4.
- `[FIXED]` NIT M plan number, N "Check these values". → amendments, D9.

### Round 3 (037d88f5, v3)
**[codex] gpt-6.3-astra: REJECT.** Round-2 items 1 to 5 closed.
1. `[FIXED]` MUST: a required part excluded as enumerable could vanish from completion. → D5 "No required part may drop out", §4.

**[opus] Opus 5.6: APPROVE WITH NITS.** A to N resolved.
1. `[FIXED]` SHOULD: the enumerable ban was too broad. → D5, scoped to the printed inputs.
2. `[FIXED]` NIT slots → D3. 3. `[FIXED]` NIT integer widths → D4. 4. `[FIXED]` NIT undeclared imports → D1. 5. `[FIXED]` NIT two thresholds → D5. 6. `[FIXED]` NIT status.

### Round 4 (7f2beef8, v4)
**[codex] gpt-6.3-astra: REJECT.** Round-3 item closed.
1. `[FIXED]` MUST: a "must differ from the printed answer" rule lets a binary answer be inverted. → D5: the rule is gone; enumerable program parts are never observed, and only a function's value on other data may be.

### Round 5 (332f2968, v5)
**[codex] gpt-6.3-astra: REJECT.** Round-4 item closed.
1. `[FIXED]` MUST: C4 p14's accuracies are enumerable (21 values) and may not be scored. → checklist lines.

### Round 6 (5bed630f, v6): CONSENSUS
**[codex] gpt-6.3-astra: APPROVE.** Round-5 item closed.
