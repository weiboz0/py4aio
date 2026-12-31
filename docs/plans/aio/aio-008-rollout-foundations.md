# Plan aio-008 — Roll-out 1: scored checks and Try-its for F2, F3, F4 and F5

**Status:** plan gate CLOSED on v4 (2026-12-30). Branch rebuilt on `main` 24839b6 (2026-12-31); Phases A to C done; content gate CLOSED (2026-12-31); full gate green in py4aio.
**Spec:** design 019 v6 D3 to D9 and §3 ("a few units per plan"); the audit tables of aio-004; the mechanisms of aio-006 (cases) and aio-007 (markers, Try-its).
**Repositories:** py4aio, mirrored to py4kids; the browser run, the ledgers and the deployment are py4kids only.
**Needs first:** aio-006, aio-010 and aio-007 merged in py4aio, in this order. The branch is then rebuilt on `main`, and the counts and warnings are listed again before Phase A.
Deployment order: aio-005, aio-006 (with aio-010), aio-007, then this plan, each live and checked before the next.
**Autopilot** per AGENTS.md.

## Goal

A student in the four foundation units after F1 gets what the pilot units have: code problems scored on the page with "Try other values", and a Try-it after each taught concept.

## The whole roll-out

165 scored items and 152 Try-its are left, in four plans of about the pilot's size, in reading order where possible:

| Plan | Units | Scored items | Try-its |
|---|---|---|---|
| **aio-008** (this one) | F2, F3, F4, F5 | 13 + 10 + 14 + 13 = 50 | 8 + 5 + 8 + 11 = 32 |
| aio-011 | C2, C3, C5, C6; Try-its of C1 and F6 | 15 + 12 + 1 + 14 = 42 | 7 + 4 + 6 + 7 + 9 + 6 = 39 |
| aio-012 | F7, C8, C9, C10 | 14 + 7 + 11 + 3 = 35 | 7 + 8 + 7 + 11 = 33 |
| aio-013 | C11, C12 and the rest of `aio-dl` | 14 + 17 + 7 = 38 | 12 + 10 + 26 = 48 |

Counts are the audit's after aio-009. They may shrink where Phase A finds that an item cannot be scored safely; the final numbers go in each report.
Left by earlier plans, and assigned here: C4 p15, whose model now has a name (aio-011); wrong solutions for C9 p18 and the probe-result line of C8 p05 and p06 (aio-012); wrong solutions for C11 p17 and p18, the probe-result line of C12 p07 and p08, and C12 p21's row-wise sorting (aio-013). Each later plan has its own gates. The final flags (`classification: confirmed`, `try_its_complete`) and the short-answer variants follow the last one.

## Phase A — the rows first

**Condition for a unit's `cases.yaml`.** Both must hold:

1. `cases-check --every-unit` flags none of its rows (ruling 8 of aio-006): no open warning, and no exception in prose. An honest property is written into the row, so that the check passes; a row that cannot pass becomes `self`.
2. **A person has read every shipped text** (each `observe`, part name, `property`, checklist line and ban) of its Set B and C items against design 019 D5. The tool misses leaks that hold no name:
   - an answer in literals, or one that simple algebra gives back (`abs(148 * p - 54) < 1e-9`);
   - an answer up to scale or sign;
   - a part whose existence, or whose absence beside a sister part, tells a verdict;
   - an expression that works out the answer from the student's own earlier results, unless the statement prints it, or that does so with a call the statement bans.

   A residual stays allowed only where it states a relation that the problem prints, or where solving it is the problem's own work (an eigen equation, a stationarity condition).

**Known rows, to settle first:**

| Item | Trouble | Decision |
|---|---|---|
| F5 p25 (C) | five predicates give the numerators and denominators of the asked probabilities | checklist lines with `presence`; the item stays scored only if other parts remain |
| F4 p15 (C) | `K` is scored and `L` is a checklist line, which tells which style is linear | `self` |
| F2 p21 (C) | `np.cross(v1, v2)` is `u3` | `v2` lies in the plane of the student's own axes, `abs((v2 @ u1) * u1 + (v2 @ u2) * u2 - v2).max() < 1e-9`, beside unit length, right angles and `u2 @ v2 > 0`. Unit length and right angles alone pass wrong axes: a `u2` built from `v2 + v3` is an authored mistake |
| F5 p13 (C) | its parts are lines that the statement prints; a wrong program scores 100% | `values` varies and `probs` does not (the reference samples with the printed probabilities), so that `var_p`, `mu_T` and `var_T` are scored on substituted data; `self` if time or memory on a phone forbids it |
| F3 p13 (C) | `w_final`'s predicate is a closed formula that gives `w_final` without the 2,000 steps | `hours` and `scores` vary, and `w_final` and `grad_norm_final` are observed by value |
| F5 p18, F4 p09 | `np.cov(...)[0, 1]` and `np.outer(u, v)` work out the answer with the banned call | the definition, or the student's own function |
| F5 p24, p25 | `for` is banned in the editor, and the given check cell holds a `for` | the check cell is written without a loop, its asserts one by one (a listed statement change); the ban stays. In p24 the new form must not count the draws per row, which is the answer |
| F3 p18 | `ys.reshape(-1, 1)` is flagged; several flat points tie | predicates without the ready-made grid; every tied point is accepted |
| F4 p14, p17 | `alpha` depends on the order of the pair; a too large `I_min` passes | p14: a `property` that passes the check (its value is the printed -1.7 in every set, so it cannot be observed); p17: the ranks of `us` and `vs` equal their numbers of rows, and `I_min` stays a checklist line |
| F4 p18 | the editor-wide `np.linalg.solve` ban belongs to part (b) | a checklist line for (b) |
| F5 p16, p18 | whole-number slices need `combinations` | given, with the estimate |

**Rules.**

- **Varied data must be the student's contract.** Where prose fixes the data (`single_set`, design 019 D3), inputs vary only after the statement says so. F3 p13 and F5 p13 get one sentence each, in the statement and its copy: "Use the names `hours` and `scores` (`values` and `probs`), not their numbers: your code must also work for other values." In F5 p13 it says that only the parcel values change.
  If a reviewer finds that this changes the problem, the row keeps `single_set` and scores safe properties only, or becomes `self`. The same rule holds for any other row whose `single_set` is lifted.
- An item whose remaining parts score only lines that the statement prints becomes `self`, or gets substituted inputs (ruling 7 of aio-006).
- Every checklist answer written in code has `presence` (missing today in F2 p19, F4 p15 and p18, F5 p13, p18 and p25, among others).
- **Bans.** Thirteen rows (F3 p07, p09, p10, p14, p17; F4 p05 to p10, p14, p18) say that the scan has no name for `@` or `.T`. It has: `matmul`, `transpose`, `method:dot`. They become bans where the statement bans them for the whole item or for one function; a ban on one part stays a checklist line, truthfully worded.
  A ban that no statement prints is dropped. One that the check widens is said in the statement. Every ban is run against the starter and the solution.
- The other `self` items (F2 p12, p20; F3 p15, p16; F5 p14, p15, p17; all Set C) stay `self`.
- **Who writes.** One fresh Opus subagent changes the rows of all four units, alone, since the table has one writer at a time. A second changes statements, a third solutions. Each statement change is listed in the report and gets an `ERRATA.md` entry if it corrects an error. **No `ERRATA.md` entry shows a Set B or C answer** (aio-010).
- A changed row is read and accepted again.

## Phase B — cases

- One fresh Opus subagent per unit writes `cases.yaml` and the wrong solutions, by the authors' brief. A row change that it needs is handed in as a fragment, which the coordinator imports one after another.
- **A separate** fresh one per unit writes the independent solutions from the statements alone. When a row or statement changes afterwards, they run again.
- Each unit's `cases.yaml` sets `complete: true`. The report lists every scored item of the audit against its cases, or against the reviewed reason why it became `self`.
- Known, per unit:
  - F2 p19: every substituted `S` keeps a pair with perfect similarity.
  - F5 p05, p06, p08, p09: the order of draws is free, so only properties are observed. F5 p08's variances still let shifted draws pass: expect `survives`.
  - F5 p13 simulates 50,000 by 900 values: the likely slowest item, and about 720 MB at its peak: memory on a phone decides it. The two sizes stand in the prose, so no case can shrink them.
  - An `observe` wraps a printed list in `np.asarray`; a type check is a part of its own; roundoff gaps use a tolerance, never `==`.
- **Whole numbers in 32 bits** (the browser's default integer):
  - The author measures the largest and smallest whole-number value of every item, intermediate results included, over the printed and the substituted sets, and records them per unit.
  - Above 2^30 in size, the item gets an independent solution that takes that step, and it runs in both runtimes. If it goes wrong there, the substituted data shrink; printed data change only as an erratum.
  - A solution may hold `int64` arrays: each `observe` that passes a student's integers to `np.bincount`, `take`, `repeat`, `choose` or `put` (F5 p24's `success_counts`) runs with `int64` and `int32` input in the browser's Python.

## Phase C — Try-its

- Starts, for each unit, after that unit's Phase B commit, because both write its `cases.yaml`.
- As aio-007 Phase B: statements by one fresh subagent per two units; solutions, cases and **wrong solutions** by another, from the statements alone; **independent solutions** of all 27 programs by a third, also from the statements alone. The report lists all 27 against their wrong and independent solutions, because a missing independent solution raises no error.
- The audit's `task` lines are starting points and are amended where they break a rule. Known: `hoeffding-inequality` (F5) is the core of p23, a Set B problem, and needs another task.
- All 32 markers are written from the table. Each unit is marked `try-its-complete: true`.
- 27 are programs and 5 short answers (F4 3, F5 2). A short answer must need its concept.
- An `observe` holds no literal result that the statement does not show (aio-007, `f1-try-matplotlib-basics`).

## Phase D — verification (named)

- `cases-check`, `parity-audit`, `teaching-check`, `test_check_cells`, hygiene, prereq, coverage, schedule, tolerance and `overlap-scan --require-corpus` pass for `aio-ml`, with no warning left for these four units except those recorded with a reason.
- Every wrong solution fails and every independent solution passes, in both runtimes: the two-runtime run over all items of the four units, practice and Try-its.
- **Content gate, complete, not a sample:**
  - Both reviewers check the kind and form of **all 84 items** of the four units (design 019 D6), and read every shipped text of the scored Set B and C ones, by the condition of Phase A.
  - **Both** solve blind every newly scored problem, every Try-it and every problem whose statement changed in more than wording. The list is the final one after Phase A (49 or fewer, since F4 p15 is `self`). For each scored item each of them also looks for a correct solution that fails and a wrong one that passes; the packets go unit by unit.
  - For each Try-it they say whether a student without the concept could answer it, and whether it asks for a new decision.
- **Leaks:** the export of the four units is scanned with planted sentinels, and with every distinctive Set B and C value (a non-whole number of at least four digits that the statement does not print). Short values cannot be scanned for: the reading above covers them.
- Playwright, in py4kids: one scored item and one Try-it per unit, in the reading view, one of them at phone width; Check latency of the slowest item against D11's targets.
- Editions build and pass the audit; the new boxes are checked by eye.
- `ci-local.sh --all-books` in py4aio; the mirror with `AIO_VERIFIED_IN`; py4kids' full gate; deployment; one live check per unit.

## Out of scope

- Any change to the engine, the page or the runner. A gap in them is a finding: it stops the item, which stays unscored with a reason, and goes to its own plan.
- New problems, a change of difficulty, and lesson text beyond the Try-its.
- The other units.

## Plan Review

### Round 1 (2352688, v1)
- **[codex] gpt-6.3-astra: REJECT.** Six findings, all `[FIXED]`: 1 answers behind simple algebra (F5 p25); 2 `complete: true` and a list of every item; 3 authors for the Try-its' wrong and independent solutions; 4 all 50 items reviewed, not 20; 5 intermediate and printed whole numbers, and `int64` input; 6 the order of prerequisites and the work left by earlier plans.
- **[opus] Opus 5.6: REJECT.** M1 to M3 `[FIXED]`: `cases-check` is silent on three leaking rows, so a person reads all; F5 p24 and p25's ban hits the given check cell; items that score only printed lines. S1 to S7 and N1 to N3 `[FIXED]`: the scan's values, thirteen stale ban lines, one writer for the table, `presence`, `combinations`, the branch's base, hard items by name.

### Round 2 (0a454ff, v2)
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed. Folded in v3: A1 F2 p21's property was too weak; A2 F5 p13 varies `values` only; A3 F3 p13 joins the table, and a fourth test the condition.
  It then read all 40 scored Set B and C items of the four pilot units by the same tests: one minor hit (C4 p21), fixed in aio-010.
- **[codex] gpt-6.3-astra: REJECT.** Four of six closed. `[FIXED]` in v3: both reviewers solve every scored problem and check all 84 kinds; no exception to ruling 8; F2 p21, as A1.

### Round 3 (d3a4503, v3)
- **[codex] gpt-6.3-astra: REJECT.** All earlier findings closed. New, `[FIXED]` in v4: F3 p13 and F5 p13 fix their data in prose, so varying it would fail a correct solution. The statements now ask for it first.

### Round 4 (v4): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** Closed, no new finding. **[opus] Opus 5.6: APPROVE WITH NITS** stands from round 2, its nits folded.

## Content Review

Both reviewers solved every scored item and every Try-it blind, from the student's text alone; all their values agree with the solutions.
[opus] ran one fresh reviewer for each unit, [codex] first one call for each unit, then small slices.

### Round 1 (17db265)
- **[opus] Opus 5.6: APPROVE WITH NITS**, all four units. **[codex] gpt-6.1-terra: REJECT**, all four units; by its own words not exhaustive.
- All `[FIXED]` unless noted. Wrong work that passed: F2 p03 (the sign), F2 p16 (one wrong row), F2's axes Try-it, F3 p17 (one flat array), F3 p18 (a point beside the grid), F5 p18 (a sorted copy for a shuffled one).
  Correct work that failed: F3 p18 (sets that were no grids), F4 p07 and p09 (the ban's scope), F4's Gram and outer-product Try-its (number of vectors, whole-number arrays), F4 p09's own answer check.
  Shipped texts that gave too much: F5 p21's two results.
- `[WONTFIX]` F2 p16's bound on `max_err`: a bound on a rounding error is a residual bound, which D5 allows.
- New erratum: F4 p14, whose old wording could exclude the pair it asks for. Confirmed by both.

### Round 2 (7e14772)
- **[opus]: APPROVE** for F2 and F3, **APPROVE WITH NITS** for F4 and F5. **[codex]: REJECT**, in 11 slices.
- All `[FIXED]`: function results of which only some rows were observed (a sweep of all four units found seven, and long stored arrays that were only sampled); F5 p18's texts, which could be rearranged to the formula asked for (its `rng` now varies and plain values are compared); F4 p17's limit on nearly parallel rows; methods that a statement demands and no part tests now have a checklist line.
- `[WONTFIX]` [codex] F2's axes Try-it accepts a test of the squared length: the tolerance only absorbs rounding, so both are right. The statement now says so.

### Round 3 (ff27f74), with trial programs graded by both
- **[opus]: APPROVE**, all four units. F5 p08's variance texts are allowed, because the statement names `np.var` and the three arrays.
- **[codex]: APPROVE** for all practice items but one. `[FIXED]`: F4 p17 refused an exact answer with entries of 1e7, so the statement now asks for entries between -10 and 10, where every valid answer clears the limit by a factor of 6e4; a Try-it of F4 said "whole numbers" for integers.

### Round 4 (b91afb6, 7094074)
- **[opus]: APPROVE** (F4 p17). **[codex]: APPROVE** (Try-its), **APPROVE WITH NITS** (F4 p13 to p20). **CONSENSUS.**
- `[WONTFIX]` [codex], a nit: the test of F4 p17 does not enforce the stated range. A right decomposition outside it passes too, which is lenient and never unfair.

### Follow-ups, older than this plan
- Lesson text: F2 part 03 solves the `unit_rows` of p16, and Checkpoint 6 the core of p06; F3 part 02, answer 2 of Checkpoint 8, has two ratios upside down; F4 p16 (c) speaks of covariance, which comes in F5.
- F5 p20's and p21's given check cells print more than they need.
- They go to an errata batch with its own diagnosis.

## Post-Execution Report

**2026-12-31.**

- **Shipped, py4aio:** cases for 49 practice items (F2 13, F3 10, F4 13, F5 13) and 32 Try-its (F2 8, F3 5, F4 8, F5 11; 27 programs, 5 short answers), each unit `complete` and `try-its-complete`.
  F4 p15 became `self`: its examples stand in the text, and scoring one matrix would tell which style is linear. The other `self` items stayed.
- **Errata:** F2 p20 and p21, F4 p14, F5 p13. No answer changed. 24 statements in all say more clearly what is asked or what may vary.
- **The browser's Python:** all 149 items with cases of `aio-ml` and 6 of `aio-dl` give the verdicts of CPython; 790 and 25 programs run. F5 p10's product of two sums holds there. The slowest Check is F5 p13: 7.9 s on a new page, 2.4 s warm; a correct run needs about 0.8 GB, and no phone was tried.

**Verification**

- `ci-local.sh --all-books` in py4aio at `d870839`: **ALL GREEN**. The root suite 1,276 passed; `tools/aio/tests` 3,322 passed, 160 skipped (those that need py4kids' runner); both books' notebooks, checks, mutation verifiers, `overlap-scan --require-corpus` and all editions.
  Two starts before it stopped early: two unparenthesized strings; a generated inventory and a pinned hash that had not followed the last wording.
- Both reviewers solved everything blind, and graded trial programs for every scored item and program Try-it.
- Leak scan of the export: marks in 413 cells of 68 solution notebooks, none ships; 4,139 distinctive values, none stands in its own item.
- Editions: boxes looked at in the student and teacher volumes; no line of the Try-its' solutions in the student editions or the answer key.
- Site: 64 new keys, none lost; one Try-it and one scored item of each unit worked in a browser, one unit at 375 px; axe clean on one lesson.
- **Not done when this was written:** py4kids' full gate, its merge, the deployment and the live checks. They are recorded in py4kids' copy.

**Deviations**

1. The coordinator applied the decided wording by script, by cell id, instead of a statements and a solutions author: the exact words were written down, without answers.
2. Three Try-its went back to their author before the gate, because the independent solver could answer them without their section.
3. The site's phone-width test found long formulas wider than a phone's screen in F2, F4 and F5, an old fault of 54 pages. It has its own plan, aio-014.

**For later**

- Pages of the PDF stretch between paragraphs before a box (`\raggedbottom` is to be tried).
- A lesson of F3 and one of F6 print a number that F3 p11 and F4 p14 ask for. They join the follow-ups under Content Review.
