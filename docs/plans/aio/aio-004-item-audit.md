# Plan aio-004 — The parity audit: how every practice item and concept will be checked

**Status:** draft v3, for the plan gate. v2 folded round 1 (both REJECT); v3 folds round 2.
**Spec:** design 019 (feature parity; py4kids `docs/designs/019-aio-feature-parity.md`), §3 row aio-004.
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
  4. `not-runnable`: launches a process, or reads a file that is not both tracked and shippable; hidden and local-only files (the guard's list) never are (reason listed);
  5. `prose`: the statement has no code cell;
  6. `code`.
- `packages` and `files` (resolved against the unit's tracked tree).
- `slots`, by one detector: a comment token matching `YOUR CODE` or "write your implementation"; an `...` assignment or body; a body that is only `raise NotImplementedError`; or a statement assignment whose right-hand side differs in the solution (which catches `0`, `""` and `"?"` placeholders).
- `inputs`: top-level assignments (tuple targets included) made once, with an equal syntax tree in both notebooks, each with its region (`given` or `later`), and whose right-hand side does not read, transitively, a name bound in a slot or a student-defined function.
  Assignments that do read one are listed as `derived`.
- `names`: identifiers in backticks or bold in the statement, or assigned in its code cells, that the solution binds at top level and the statement does not give.
- `functions`: those with a slot body, and those the statement names in a call form (`sinusoidal_table(length, width)`) that only the solution defines.

**Reviewed per item**, kept by `--write`:

- `reviewed`: the fingerprint it was reviewed at. When it differs from `fingerprint`, the check fails until the row is reviewed again.
- `form`: `expression`, `program` or `self`; `fallback: <reason>` is required for `self` on a `code` item, and for a `code` item with no slot.
- `vary` (a subset of `inputs`) and `sets`; or `single_set: <reason>`, never both.
- `answers`: one row per answer the statement asks for: `what` (the statement's own words or name), and `place`: `part`, `checklist` or `self`.
  `self` is only for an item whose `form` is `self`.
  A `part` row also has `observe` (an expression), `under` (`printed` or `substituted`), and where they apply `predicate: true`, `enumerable: true`, `invariant: true`, `scalar: true`, `strict: <type>`, `raises: <class>`.
- `answers_digest`: a digest of the `answers` list, written by `--accept <item>` when a review is finished. Any later edit or deletion fails until it is accepted again, so an answer cannot drop out unnoticed.
- `forbid`, with its scope.

**Reviewed per concept:** `concept`, `notebook`, `cell`, `heading`, `shares_cell_with` (when one section teaches two concepts), `tryit` (`program` or `answer`), `task` (one line).

**The check fails on:**

- a missing or extra item or concept, or a computed field that differs;
- a `code` item with no form; an `answers` row with no place, or a `part` with no `observe`; an item with no `answers`;
- parts × sets below ten without `single_set`; `vary` naming something that is not an input;
- a stale `answers_digest`; `place: self` on a scored item; a part `under: substituted` in a `single_set` item;
- in Sets B and C: an `enumerable` part in a `program` item, or `under: printed` in any form; a `scalar` part `under: printed` that is not a `predicate`.
  `scalar` is a reviewed judgment. Whether it is right, whether an array is long enough, and whether a predicate is really `True`, need values, so aio-006 checks them;
- **a leak**, in any reviewed text: a literal, or a normalised statement or expression, that is in the solution (its asserts included) and not in the statement. aio-006 reuses this function for `cases.yaml`;
- a concept row whose notebook is not in its unit's ordered lesson, whose cell id is missing or not unique, whose cell does not open with the recorded heading, or which disagrees with a manifest's `concept_sessions`.
  Order between concepts is a reviewer duty: the books declare prerequisites per unit, not per concept;
- `tryit: program` for a concept whose teaching unit has only package-bound code for it.

`--observe` runs `code` items only, from the notebook's own directory through the kernel (so `inspect.getsource` works), with a timeout, using what is installed and provisioned. It never downloads.

**Wiring.** `ci-local.sh` runs the check beside the other per-book checks. That file is not shared, so each repository has its own edit, and any test that pins it stays in the three unshared test files.
`ci_scope.route_exec` treats a change to `parity-audit.yaml` alone as touching no notebook, with a test.

**Tests** (`tools/aio/tests/test_parity_audit.py`): each kind and its precedence; each slot style; a slot inside a cell with data; tuple targets; a derived line; a solution-only function; a stale fingerprint; the real command line; and every failure above, with a planted Set B and Set C leak in each free-text field and a deleted `answers` row.

## Phase B — the reviewed fields

Fresh Opus subagents fill the reviewed fields in named batches: `aio-ml` 01–05, 06–08, 09–11, 12–14, 15–17, 18–19, and `aio-dl` in two.
Their brief is design 019 D3, D4, D5 and D8 and the leak rule. Each batch is one commit, so a rejected one is redone alone.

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

## Content Review

## Post-Execution Report
