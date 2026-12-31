# Plan 001 — Make the process docs describe this repository

<<<<<<< HEAD
**Status:** plan gate closed (consensus); implemented as v2, which folds both reviews.
=======
**Status:** SHIPPED. Both gates reached consensus.
>>>>>>> origin/main
**Authorization:** the author approved these governance edits on 2026-12-30 ("yes, update the docs for this repo"),
naming `AGENTS.md`, `docs/development-workflow.md`, `docs/content-review-gate.md` and `docs/architecture/decisions.md`,
the 2026-12-22 reviewer models, and the mirroring rule.

## Goal

The governance docs were copied from py4kids at the split (`6864791`) and still describe that repository.
After this plan, a contributor or agent reading only this repository's docs gets the right remote, the right books,
the right content laws and the current reviewer models.

No rule is relaxed. Every hard safeguard, both 2-way gates, and the aio laws of design 014 §2 D5 stay in force.

## Changes

### Phase A — `AGENTS.md`

1. **Remote:** `weiboz0/py4aio.git` instead of `py4kids.git`. This is the most harmful error: the text also forbids changing the remote.
2. **Opening and Project Structure:** describe `aio-ml` and `aio-dl`; drop the Python, USACO and ACSL books.
   The full-design pointer becomes design 014 (design 000 is not in this repository).
   State that the shared CLI keeps the name `py4kids-tools`, and that the site is built in py4kids.
3. **Content laws:** replace the py4kids-model laws and their "except aio" clause with the aio laws themselves, from design 014 §2 D5:
   the baseline, prereq closure, coverage, taught-before-assessed, graded A/B/C sets, hygiene, blueprinted mock tests.
   State which py4kids laws do not apply (project-first, stretch, teacher notes, checkpoints, the 60–90 min budget, borrowed tools).
   Step 1 of `ci-local.sh` already rejects any non-aio book.
4. **Content conventions, verification, dispatch and guard wording:** the same substitution (mock tests for checkpoints and projects).
5. **Reviewer models (author directive 2026-12-22, already in py4kids #197):** `gpt-6.3-astra` for plan and design review, audits and
   errata diagnosis; `gpt-6.1-terra` stays for the content gate; the Opus reviewer is 5.6.
6. **Mirroring rule (author decision 2026-12-12):** py4kids keeps a copy of the books because the live site builds from it,
   so a change to a shared path is made in both repositories.
   `AGENTS.md` lists the shared paths and the exceptions, and D-007 the end condition.
7. **Existing rules stated where they were missing or wrong:** `overlap-scan --require-corpus` (the command's real name),
   and design 014 D9's `ci-local.sh --all-books` before any content merge.

### Phase B — the other docs

1. `docs/development-workflow.md`: the named verification phase lists the aio checks; `TODO.md` (absent here) is replaced by the
   post-execution report's follow-ups; the ship step gains the mirroring step; drop `docs/proposals/`-only wording that has no counterpart.
2. `docs/content-review-gate.md`: the aio duties become the duties, instead of an override section; Opus 5.6.
3. `docs/architecture/decisions.md` (append-only): D-003 gains the 2026-12-22 model note; new D-007 records the split,
   that D-001, D-002, D-004 and D-005 are inherited history here, and the mirroring rule.

### Phase C — verification

- Every repository path named in the four docs exists, or is a stated placeholder.
- `grep` finds no `gpt-6.2-sol` or `Opus 5.5` outside dated history, and no `py4kids.git` remote.
- The hard safeguards, the D5 laws, both gates' rules and the standing-skip rule are compared item by item with `main` and design 014.
- Every remaining mention of a py4kids book, design 000/011, stretch, checkpoint, teacher-notes, project-first or `TODO.md` is history or a "does not apply" statement.
- `scripts/ci-local.sh` is green.

## Acceptance criteria

All Phase C checks pass, and both gates reach consensus.

## Out of scope

- **Verification-phase exemption:** docs-only; ships no unit or mock test.
- Porting py4kids' trusted-base merge guard (split-002). It is a tooling change with its own plan; the docs here describe the guard this repository has.
- Any book content, tool or script; the dormant py4kids-model tools; design 014 (a historical record); the public `README.md`.

## Plan Review

### Round 1 — [codex] gpt-6.3-astra (2026-12-30): APPROVE WITH NITS
1. `[FIXED]` Correct `overlap` to `overlap-scan --require-corpus`; keep it mandatory for content changes. → A7.
2. `[FIXED]` Define the mirrored paths and each repository's own review. → A6.
3. `[FIXED]` Compare D5 and both gates item by item, not only the safeguards. → Phase C.

### Round 1 — [opus] Opus 5.6 (2026-12-30): APPROVE WITH NITS
1. `[FIXED]` Mirroring rule undefined. → A6: shared paths, exceptions, own PR per repository.
2. `[FIXED]` Record it as temporary, with a source. → D-007.
3. `[FIXED]` The law list omitted provenance, manifests, seeded data, asserts, qualified imports and hygiene scope. → all are in `AGENTS.md`.
4. `[FIXED]` Name the overlap rule and `--all-books` before a content merge. → A7, workflow Step 2.
5. `[FIXED]` Verification missed the laws and leftover text. → Phase C.
6. `[FIXED]` Say that D-003 and D-006 stay in force. → D-007.
7. `[WONTFIX]` Stale references outside the four docs. → Follow-ups: shared or out-of-scope files.
8. `[FIXED]` Guard wording. → `AGENTS.md ## Git`.

## Content Review

### Review 1 — [codex] gpt-6.1-terra (2026-12-30)
- **Verdict**: REJECT
1. `[FIXED]` Workflow Step 6 told every shipment to edit `decisions.md`, which the hard safeguards forbid without approval. Priority: Must Fix.
   → Response: inherited contradiction; the step is now conditional on a decision and the author's approval.
2. `[FIXED]` The general rule on `SKIP (plan NNN)` was dropped. Priority: Should Fix.
   → Response: restored in `AGENTS.md ## Verification`.


### Review 1 — [opus] Opus 5.6 (2026-12-30)
- **Verdict**: APPROVE WITH NITS
1. `[FIXED]` General skip rule lost. Priority: Should Fix. → restored; any other SKIP is gate-blocking.
2. `[FIXED]` The verdict-citing clause reads as a gate waiver and was never approved. Priority: Should Fix. → removed.
3. `[FIXED]` Plan location ambiguous. Priority: Should Fix. → workflow Step 2.5 names both folders.
4. `[FIXED]` Plain-run description too narrow. Priority: Nice to Have.
5. `[FIXED]` Dependency group and `books.yaml` entries are mirrored too. Priority: Nice to Have.
6. `[FIXED]` `site-check` here does not replace py4kids'. Priority: Nice to Have.
7. `[FIXED]` Garbled guard sentence. Priority: Nice to Have.
8. `[FIXED]` Follow-ups section missing. Priority: Nice to Have. → below.

<<<<<<< HEAD
## Post-Execution Report

Shipped as planned.
=======
### Review 2 — [codex] gpt-6.1-terra (2026-12-30)
- **Verdict**: APPROVE. Both round-1 findings closed.

## Post-Execution Report

Shipped as planned.
`scripts/ci-local.sh` on `a0ed2ff` plus the [opus] fold: ALL GREEN. Only this plan file changed after that run.
>>>>>>> origin/main
Deviation: the inherited workflow step that told every plan to edit `decisions.md` is now conditional on the author's approval.

**Follow-ups**
- `aio-ml/docs/mocktest-generation.md` still says "3-way" gate (shared path; fold into the next content plan).
- `aio-ml/IMPORTED.md` and `aio-dl/IMPORTED.md` cite `docs/history/aio-import/`, which stayed in py4kids.
- `output/README.md` still describes the Python books.
- Port py4kids' trusted-base merge guard (split-002).
