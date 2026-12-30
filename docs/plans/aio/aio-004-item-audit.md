# Plan aio-004 — The parity audit: how every practice item and concept will be checked

**Status:** draft v1, for the plan gate.
**Spec:** design 019 (feature parity; py4kids `docs/designs/019-aio-feature-parity.md`), §3 row aio-004.
**Repository:** starts in py4aio; every file is a shared path and is mirrored to py4kids (D-007).
**Autopilot** per AGENTS.md (author, 2026-12-30: end-to-end, no stops for trivial confirmations).

## Goal

Before any checking code is written, one reviewed table says for each of the 585 practice items how the site will check it,
and for each of the 186 taught concepts where it is taught and what kind of Try-it it gets.
The later plans read the table, so their scope is counted, not estimated.

## Phase A — the tool

`tools/aio/parity_audit.py`, reached as `py4kids-tools --book <id> aio parity-audit [--write | --check]`, writes `<book>/curriculum/parity-audit.yaml`.

- **Items, computed** from the manifest, statement and reference solution:
  - `kind`: `answer` (Set A multiple choice), `self` (Sets B and C multiple choice, proof), `torch-bound`, `code`;
  - `packages`, `files`, `slots`, `functions` (defined in a slot);
  - `inputs`: assignments that design 019 D3 allows as inputs: top-level, assigned once, with an equal syntax tree in statement and solution, tuple targets included; each with its region (`given` or `later`);
  - `names`: the solution's own top-level results that the statement names, each with its value class under the printed inputs (`array:<n>`, `number`, `bool`, `text`, `other`), from running the solution once;
  - `mixed`: the statement also asks for prose.
- **Items, reviewed** (kept by `--write`, never overwritten):
  - `form`: `expression`, `program` or `self`, with `reason` for `self` on a `code` item;
  - `parts`: the names or expressions to observe; `enumerable`: those D5 bans; `strict`: a required type;
  - `answers`: every answer the statement asks for, each placed as a scored part, a checklist line, or covered by a whole-item `self` (design 019 D5: no required part may drop out);
  - `single_set: <reason>` when the data cannot vary.
- **Concepts, reviewed:** `concept`, `notebook`, `cell` (the id of the teaching section's opening cell), `heading`, `tryit` (`program` or `answer`), `task` (one line saying what the Try-it asks).
- `--check` fails on: a missing or extra item or concept; a computed field that differs; a `code` item with no form; a part that is not observable;
  in Sets B and C, a part that breaks D5; an answer with no place; a `cell` that does not exist, or does not open with a heading; two concepts whose sections are out of order with the prerequisites.
- Expected values are never written: only value classes. The file is public.

Tests in `tools/aio/tests/test_parity_audit.py`: one fixture per kind, the statement split inside a slot cell, tuple targets, a reassigned or differing given, each `--check` failure.
`ci-local.sh` runs `parity-audit --check` with the other per-book checks, in both repositories.

## Phase B — the reviewed fields

Fresh Opus subagents fill the reviewed fields, a few units each, from the statements, solutions and lessons.
They follow design 019 D3, D5 and D8. The author samples each batch.

## Phase C — verification (named)

- `parity-audit --check` passes for both books.
- Counts by kind, form, package set, `single_set` and Try-it form are recorded below and in design 019 §1.
- The full `scripts/ci-local.sh` is green. No notebook or manifest changes, so `--all-books` is not needed.
- The content gate checks a random sample of 30 items and 20 concepts against the sources, drawn with a recorded seed.

## Out of scope

- **Verification-phase exemption:** ships no unit or mock test; it is tooling and a curriculum table.
- `cases.yaml`, markers, Try-its, the runner and the site (aio-005 to aio-007).

## Plan Review

## Content Review

## Post-Execution Report
