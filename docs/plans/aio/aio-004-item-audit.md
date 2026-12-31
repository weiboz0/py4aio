# Plan aio-004 — The parity audit: how every practice item and concept will be checked

**Status:** plan gate and content gate CLOSED (2026-12-30); full gate run ALL GREEN; see the report.
**Spec:** design 019 v6 (feature parity; py4kids `docs/designs/019-aio-feature-parity.md`), §3 row aio-004.
**Autopilot** per AGENTS.md (author, 2026-12-30: end-to-end, no stops for trivial confirmations).

## Goal

Before any checking code is written, one reviewed table says for each of the 585 practice items how the site will check it,
and for each of the 186 taught concepts where it is taught and what kind of Try-it it gets.
The later plans read the table, so their scope is counted, not estimated.

## The table is public

`<book>/curriculum/parity-audit.yaml` is committed to a public repository, so it holds nothing derived from **running** a solution: no value, type, class, size or outcome.
What a solution contributes is static: its imports, whether it is runnable, and names the statement already prints.
Any private run output (value classes, for the reviewers) goes to the git-ignored `build/parity-audit/` only.

## Phase A — the tool

`tools/aio/parity_audit.py`, run as `py4kids-tools aio --book <id> parity-audit` (the default checks; `--write` regenerates; `--observe` runs the solutions and writes the private report).

**Computed per item** (statically, from both notebooks):

- `fingerprint`: a digest of the statement's and solution's cells, normalised by `audit_curriculum`'s existing function.
- `kind`, first match wins:
  1. `mc`: the type is in `site_export.MC_TYPES`; `answer: true` only in Set A and when `mc_key` finds a letter, as the exporter decides today;
  2. `proof`;
  3. `package-bound`: either notebook imports a package outside the standard library, the unit's own tracked modules and design 019 D1's five (the ones outside are listed);
  4. `not-runnable`: launches a process, or reads a file outside the computed shipping inventory (reason listed);
  5. `prose`: the statement has no code cell;
  6. `code`.
- `packages` and `files`.
- **Shipping inventory**, computed once per book and written at the head of the table: the tracked files under a unit's `data/` (mock tests stay read-only, so theirs never ship), less the guard's hidden and local-only list and any file a solution alone reads. aio-005 mounts exactly this list, so a tracked file outside it makes its reader `not-runnable`.
- `slots`, by one detector: a comment token matching `YOUR CODE` or "write (your|the required) implementation", in any case; an `...` assignment or body; a body that is only `raise NotImplementedError`; or a statement assignment whose right-hand side differs in the solution (which catches `0`, `""` and `"?"` placeholders).
- `inputs`: top-level assignments (tuple targets included) made once, with an equal syntax tree in both notebooks, each with its region (`given` or `later`), and whose right-hand side does not read, transitively, a name bound in a slot or a student-defined function.
  Assignments that do read one are listed as `derived`.
- `names`: identifiers in backticks or bold in the statement, or assigned in its code cells, that the solution binds at top level and the statement does not give.
- `functions`: those with a slot body, and those the statement names in a call form (`sinusoidal_table(length, width)`) that only the solution defines.

**Reviewed per `code` item**, kept by `--write` (every other kind is decided by `kind` and has no reviewed fields):

- `reviewed`: the fingerprint it was reviewed at. When it differs from `fingerprint`, the check fails until the row is reviewed again.
- `form`: `expression`, `program` or `self`; `fallback: <reason>` is required for `self`; a `code` item with no slot instead needs `note: <why it is still checkable>`.
- `program` form: `vary` (a subset of `inputs`) and `sets`; or `single_set: <reason>`, never both. `expression` form: `sets` counts the argument sets, and `vary` is absent.
  Cases are counted as printed parts once plus substituted parts × `sets`.
- `answers`: one row per answer the statement asks for: `what` (the statement's own words or name), and `place`: `part`, `checklist` or `self`.
  `self` is only for an item whose `form` is `self`.
  A `part` row also has `observe` (an expression), `under` (`printed` or `substituted`), and where they apply `predicate: true`, `enumerable: true`, `invariant: true`, `scalar: true`, `strict: <type>`, `raises: <class>`.
- `answers_digest`: a digest of the `answers` list, written by `--accept <item>` when a review is finished. Any later edit or deletion fails until it is accepted again, so an answer cannot drop out unnoticed.
- `forbid`, with its scope.

**Reviewed per concept:** `concept`, `notebook`, `cell`, `heading`, `shares_cell_with` (when one section teaches two concepts), `tryit` (`program` or `answer`), `task` (one line).

**The check fails on:**

- a missing or extra item or concept, or a computed field that differs;
- a `code` item with no form; an `answers` row with no place, or a `part` with no `observe`; a `code` item with no `answers`;
- fewer than ten cases without `single_set`; `vary` naming something that is not an input;
- a stale `answers_digest`; `place: self` on a scored item; a part `under: substituted` in a `single_set` item;
- in Sets B and C: an `enumerable` part in a `program` item, or `under: printed` in any form; a `scalar` part `under: printed` that is not a `predicate`.
  `scalar` is a reviewed judgment. Whether it is right, whether an array is long enough, and whether a predicate is really `True`, need values, so aio-006 checks them;
- **a leak**, in any reviewed text of a Set B or C item, or in a concept's `task` (compared with its unit's Set B and C solutions): a literal, or a normalised statement or expression, that is in the solution (its asserts included) and not in the statement.
  Exempt: tolerances used as a comparison bound or as `atol`/`rtol`, the literals 0 and 1, and bare `names` and `functions`.
  A `predicate` or `invariant` may match a solution assert if it holds no other solution-only literal (design 019 D4 asks for `abs(r) < 1e-9`).
  aio-006 reuses this function for `cases.yaml`, so passing fixtures for each exemption sit beside the failing ones;
- a concept row whose notebook is not in its unit's ordered lesson, whose cell id is missing or not unique, whose cell does not open with the recorded heading, or which disagrees with a manifest's `concept_sessions`.
  Order between concepts is a reviewer duty: the books declare prerequisites per unit, not per concept;
- `tryit: program` for a concept whose teaching unit has only package-bound code for it.

`--observe` runs `code` items only, from the notebook's own directory through the kernel (so `inspect.getsource` works), with a timeout, using what is installed and provisioned. It never downloads.

**Wiring.** `ci-local.sh` runs the check beside the other per-book checks. That file is not shared, so each repository has its own edit, and any test that pins it stays in the three unshared test files.
`ci_scope.route_exec` treats a change to `parity-audit.yaml` alone as touching no notebook, with a test.

**Tests** (`tools/aio/tests/test_parity_audit.py`): each kind and its precedence; each slot style; a slot inside a cell with data; tuple targets; a derived line; a solution-only function; a stale fingerprint; an unsupported fifth package, and a tracked, permitted CSV left out of the shipping inventory; the real command line; and every failure above, with a planted Set B and Set C leak in each free-text field and a deleted `answers` row.

## Phase B — the reviewed fields

Fresh Opus subagents fill the reviewed fields in named batches: `aio-ml` 01–05, 06–08, 09–11, 12–14, 15–17, 18–19, and `aio-dl` in two.
Their brief is design 019 D3, D4, D5 and D8 and the leak rule. Each batch is one commit, so a rejected one is redone alone.

### Rulings made during the reviews

Two rules settle what the rows cannot say one by one. aio-006 implements both for every scored item.

- **Rules line.** Every scored item carries one standard checklist line, "I kept to this problem's rules: its allowed and banned tools, and the methods it asks for", unless its statement has no such rule.
  So a restriction that `forbid` cannot express is never silently unchecked. A row adds its own line only when a rule needs naming.
- **"Loops" includes comprehensions.** These problems teach array operations, and a comprehension is a Python-level loop. The page shows an item's `forbid` list in words beside the editor, before any Check, so no student meets a ban for the first time in a zero.
- **`strict` has one meaning,** defined in the tool's docstring: `float` accepts `np.float64`, `integer` any integer, `int` a Python `int` only.
- **A container the statement does not name is free:** a part must accept a list where an array would do. aio-006 checks this by re-running each array-valued answer as a list.
- A slice stands for an array over the size limit. A gap whose true value is roundoff keeps its bound plus a checklist line.
- An integer array under printed inputs may be observed when its joint values cannot be enumerated (at least 1e9 combinations). aio-006 proposes this as an amendment to design 019 D5, whose text says "non-integer".

## Phase C — verification (named)

- The check passes for both books, and counts by kind, form, package set, `single_set` and Try-it form are recorded below and in design 019 §1.
- `overlap-scan --require-corpus` passes for both books. The full `scripts/ci-local.sh` is green; because `tools/aio/` and the script change, that run executes both books in full and renders every edition.
  It is run as `--all-books`, since the table is book content.
- **Gate sample:** 40 items drawn with a recorded seed, stratified by book, set and form, at least ten of them `self` or `single_set` code items, and 20 concepts.
  A batch with more than two wrong rows is redone and resampled.
- The table and tool are byte-identical in both repositories. Merge order: py4aio first, then the py4kids mirror PR.

## Out of scope

- **Verification-phase exemption:** ships no unit or mock test.
- `cases.yaml`, markers, Try-its, the runner and the site (aio-005 to aio-007).

## Plan Review

### Round 1 (ff5f781, v1)
**[codex] gpt-6.3-astra: REJECT.** All seven `[FIXED]`: published value classes disclose answers → nothing run-derived is public; command form; `under`, `predicate` and value checks deferred to aio-006; runnable classification; fingerprints; concept ordering narrowed; repository-specific wiring and `--all-books`.
**[opus] Opus 5.6: REJECT.** All seventeen `[FIXED]`: `derived`; `vary` and `sets`; slot detector; `kind` precedence and `mc_key`; name matching; the leak check; static check against `--observe`; concept order; shared cells; command form; `ci_scope`; verification scope; mirroring; `forbid`, `raises`, `invariant`; stratified sample; named batches; one fallback key.

### Round 2 (ab493ed, v2)
**[codex] gpt-6.3-astra: REJECT.** Round-1 items closed except as below.
1. `[FIXED]` MUST: a deleted answer went unnoticed. → `answers_digest`, `place: self` rule.
2. `[FIXED]` MUST: D5 checks incomplete. → `scalar`, printed enumerable and `single_set` rules; values deferred to aio-006.
3. `[FIXED]` MUST: runnable by denylist. → an allowlist, tracked and shippable files, negative fixtures.

**[opus] Opus 5.6: APPROVE WITH NITS.** All five notes `[FIXED]`: leak exemptions; expression and `single_set` counting; slot wording and `note`; reviewed fields for `code` only; spec version.

### Round 3 (808a3d2, v3)
**[codex] gpt-6.3-astra: REJECT.** Items 1 and 2 closed.
3. `[FIXED]` MUST: shippable is not shipped. → the computed shipping inventory and its negative fixture.

## Content Review

Samples are drawn with recorded seeds (20261230, 20261231, 20270101) and never repeat an item.

### Round 1 (28f223f; 37 items, 15 concepts of aio-ml, and the tool)
- **[opus] Opus 5.6: APPROVE WITH NITS.** 0 of 37 items and 1 of 15 concepts wrong; eight tool findings, all `[FIXED]` (66cf1c6).
- **[codex] gpt-6.1-terra: REJECT.** 14 of 37 items wrong: hard-coded values that pass, ban scopes, conditions on varied data, return contracts.
  → `[FIXED]` for the whole table, not the sample: all 228 scored rows were re-read; 110 rows and 3 concepts changed (1e682e5).

### Round 2 (1e682e5; 38 new items, 20 concepts, both books)
- **[opus]: APPROVE WITH NITS.** 1 of 38 wrong (C4-p19) `[FIXED]`, and the pattern searched across both books.
- **[codex]: REJECT.** 13 of 38 items and 2 of 20 concepts. Findings on required methods and on "loops" → settled by the rulings above; the rest `[FIXED]` (31 rows, 8 concepts, 5e1f944).

### Round 3 (5e1f944 to 7358a17; 12 new items of batches ml-4 and ml-5, rechecks, the tool's code)
- **[codex]: APPROVE** on the rows after rechecks, and **APPROVE WITH NITS** on the tool. Its eight code findings: six `[FIXED]` (1d49576), one of them an import that saved rows failing the leak check.
  Two `[WONTFIX]` in part: no full sandbox for `--observe`, because it runs this repository's own reviewed solutions, as `ci-local.sh` does; it now uses a disposable copy and refuses a failing table.
  Nits left open: constants inside a nested format field, and a write in a branch that never runs.
  Missing type demands were then searched for in every row (88 rows, c3d8653).
- **[opus]: APPROVE WITH NITS.** A correct list failed in C3-p17 `[FIXED]`; `strict` undefined `[FIXED]`; script magics `[FIXED]`; C9-p22 differs from p23 and p24 because its statement also says "using NumPy only" `[WONTFIX]`.

## Post-Execution Report

**2026-12-30.** Shipped together with aio-009 in one pull request, because the errata change the rows of this table.

- **Shipped:** `tools/aio/parity_audit.py` with its tests, wired into `ci-local.sh`, and the reviewed table of each book.
- **Counts, after the errata:**

| | `aio-ml` | `aio-dl` |
|---|---|---|
| items | 437 | 148 |
| code / multiple choice / package-bound / proof / prose | 241 / 83 / 58 / 48 / 7 | 7 / 30 / 75 / 23 / 13 |
| code items: program / expression / self | 150 / 67 / 24 | 1 / 6 / 0 |
| code items with a single input set | 52 | 0 |
| checked parts | 1,188 | 40 |
| concepts: program / answer Try-it | 102 / 47 | 6 / 31 |

- **Verification:** `ci-local.sh --all-books` on 895a05b: ALL GREEN, no skip (1,278 and 2,250 tests; both books executed; all editions rendered; `overlap-scan --require-corpus` passed for both).
  A first full run failed on one test of aio-009 that opened a book by its path instead of through the registry; fixed, and the whole run repeated.
- **Known and accepted:** the tool warns about nine items whose parts are all predicates tied to no data, and about shared names of enumerable answers. aio-006 and the roll-out plan look at both.
- **Open:** design 019 §1 still shows the counts from before the errata. It lives in py4kids and is updated there with the mirror; until then this table is the authority.
- **Follow-up:** the mirror pull request in py4kids travels with aio-005, as agreed with that repository's session.
