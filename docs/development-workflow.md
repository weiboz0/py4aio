# Development Workflow

Follow this process for every plan. Do NOT skip steps or batch them.
Trivial changes (typos, one-line fixes) use judgment; anything multi-file follows the workflow.

## Step 1 — Design

1. Clarify intent: what does the student gain, what does success look like?
2. Read `docs/architecture/decisions.md`, the design doc, and existing plans.
3. Brainstorm approaches, compare trade-offs, align with the user when the fork is genuine.

Output: verbal alignment, or a design in `docs/designs/`.
Skip when the task is well-defined (e.g. "add unit NN per the syllabus").

## Step 2 — Plan

1. Branch: `git checkout -b feature/plan-NNN-description`.
2. Write the plan: phases, file lists, per-phase verification, acceptance criteria.
3. **Named verification phase is mandatory** for any plan shipping units or mock tests:
   solutions execute and reproduce stated answers; manifests validate; prereq closure and
   practice coverage pass; problem notebooks are hygienic; A/B/C sets are honestly graded;
   mock tests match their blueprint; the overlap scan passes with `--require-corpus`;
   PDFs build; `scripts/ci-local.sh --all-books` is green.
   Exempt (docs-only, tooling-only, plan-design plans) must say so in `## Out of scope`.
4. Self-review, then run the 2-way plan-review gate (`AGENTS.md ## Plan-review gate`).
   A passing gate IS approval to implement.
5. Save as `docs/plans/aio/aio-NNN-name.md` when the plan touches a shared path (`AGENTS.md`, D-007),
   else as `docs/plans/NNN-name.md`; take the next free number, and commit before any implementation.

## Step 3 — Build

Per phase: implement (dispatch per `AGENTS.md ## Agent dispatch`) → verify → self-review
against the plan and `decisions.md` → update docs → commit.
Independent phases may run in parallel subagents; dependent phases run in order.

## Step 4 — Verify

1. Run `scripts/ci-local.sh` — the whole gate, not selected checks; add `--all-books` when book content changed.
2. Confirm the verification phase shipped exactly what its acceptance criteria promised.
3. Check cross-phase consistency (duplicate content, inconsistent terminology, orphan concepts).

## Step 5 — Review

Run the 2-way content-review gate per `docs/content-review-gate.md`.
Findings live in the plan file's `## Content Review`; all `[OPEN]` items resolve before merge.
Evaluate findings rigorously — push back with reasoning rather than agreeing performatively.

## Step 6 — Ship

1. Post-execution report in the plan file (deviations, limitations, follow-ups).
2. If the plan made an architecture decision, append it to `decisions.md`: that file is governance,
   so this needs the author's explicit approval (`AGENTS.md`, hard safeguards). Follow-ups stay in the post-execution report.
3. Final `scripts/ci-local.sh` run — must be green.
4. Push; `GH_TOKEN=$(cat .gh-token) gh pr create`; `bash scripts/pre-merge-guard.sh --pr`; squash-merge.
   The guard that counts is **main's**, not the branch's: a branch cannot weaken the rule that judges it.
   `pre-merge-guard.sh --pr` hands over to `origin/main`'s `scripts/pre-merge-guard-from-main.sh`,
   which notes the commit of main first, checks the merge result, and prints `head` and `base`.
   If the branch changes that wrapper, or is older than it, run the command in the header of main's script instead.
   Merge exactly what was checked, one merge at a time:
   `git fetch origin main && test "$(git rev-parse origin/main)" = <base> && GH_TOKEN=$(cat .gh-token) gh pr merge --squash --match-head-commit <head>`.
   If `main` has moved, run the guard again.
5. If a shared path changed, open the mirror PR in py4kids (`AGENTS.md`, D-007); the work is finished when both are merged.

## Session Handoff

Commit everything before ending (`WIP:` ok); push the branch;
check `git status` on start; trust `git log` + post-execution reports, not summaries.
