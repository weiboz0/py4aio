# Project Instructions

py4aio. Two self-study and classroom books that prepare students for the AI Olympiad (USAAIO):
`aio-ml` (*Machine Learning for the AI Olympiad*, Round 1) and
`aio-dl` (*Deep Learning for the AI Olympiad*, Round 2).
Content-as-code: notebooks are the source of truth, PDFs are built artifacts,
and correctness is enforced by executable verification.
Full design: `docs/designs/014-aio-books.md`.

This repository was split from `weiboz0/py4kids` on 2026-12-11 (`docs/architecture/decisions.md`, D-007).
It keeps that repository's plan-driven lifecycle, multi-model review gates, and autopilot through merge.
The shared CLI keeps its old name, `py4kids-tools`; the books' own checks are `py4kids-tools aio …`.
Design and PR numbers in commits and records from before the split refer to py4kids.

## CRITICAL RULES (never skip)

- **Autopilot is the DEFAULT operating mode.** For design, plans, and fixes, run the full
  lifecycle autonomously through merge — design → 2-way plan-review gate → phase-by-phase
  implementation → verification (`scripts/ci-local.sh`) → 2-way content-review gate →
  post-execution report → PR → `scripts/pre-merge-guard.sh --pr` → squash-merge — without
  per-step approval. **Pause only for:**
  - **Genuine judgment forks** (scope / curriculum-direction / trust decisions) via `AskUserQuestion`.
  - **Hard safeguards** (always stop): committing secrets (`.gh-token`, `.env*`, `*token*`,
    `*secret*`, `*credential*`); committing student data — names, rosters, grades, work
    (**the repo is PUBLIC**); committing raw past-test papers, verbatim past-problem text,
    or a hidden test set (design 014); `git push --force`/`reset --hard` on shared history;
    a direct commit to `main`; edits to this file / `docs/development-workflow.md` /
    `docs/content-review-gate.md` / `docs/architecture/decisions.md` (governance —
    human-reviewed, except when the user explicitly asks); plan-scope expansion beyond the
    plan file's phases; unresolved `[OPEN]` blockers at the gate round-cap; a failing
    `pre-merge-guard --pr` / `ci-local.sh`.
  - The user can redirect at any time. Gates are conducted by autopilot, never skipped by it.
- **Branch BEFORE drafting a plan.** `git checkout -b feature/plan-NNN-description` first;
  the plan file and all review verdicts live on that branch. Never commit directly to `main`.
- **Run the 2-way plan-review gate before any implementation** (see `## Plan-review gate`).
- **Run the 2-way content-review gate before opening a PR** (see `docs/content-review-gate.md`).
- **The aio laws bind every book (design 014 §2 D5, D-006).** `scripts/ci-local.sh` step 1 rejects any book
  that is not `content_model: aio`.
  - **Baseline:** Calculus AB + basic Python. Nothing else is assumed without being declared.
  - **Nothing may be used before it is taught** (prereq closure), nothing taught without practice (coverage),
    and nothing **assessed** that was not taught. A library API a student must write is taught before it is assessed, like any concept.
    **Taught-before-assessed is never relaxed.**
    `aio-dl` uses `aio-ml` concepts only through qualified registry contracts (`aio-ml:<id>`).
  - **Units** are an overview, `lessons/`, a `review.ipynb` and graded practice:
    Set A (fundamentals), Set B (exam register), Set C (integration and challenge).
    The unit overview motivates the unit. **Mock tests** match their blueprint.
  - **Hygiene:** student problem notebooks (practice and mock test) carry no solutions and no executed outputs.
    Solution notebooks run top to bottom clean with fixed seeds and contain executable asserts.
    Lesson and review notebooks may store outputs.
  - **Provenance:** original problems by default; adaptations carry `adapted-from:`.
    No raw past papers, no verbatim past-problem text, and no hidden test set in the repo.
  - py4kids' project-first, stretch, `teacher-notes.md`, checkpoint and 60–90 min laws do not apply here.
    Its "borrowed tools" exception (py4kids design 004) is not available here either.
  These are CI checks; reviewers enforce the judgment calls.
- **Shared paths are mirrored to py4kids (D-007).** The live site is built in `weiboz0/py4kids` from its own copy of these books.
  Until that copy is replaced by an import or removed, a change to a shared path is finished only when both repositories have it.
  Each repository merges its own PR through its own gates, `ci-local.sh` and guard.
  - **Shared:** `aio-ml/`, `aio-dl/`, `tools/aio/`, `scripts/aio/`, `docs/plans/aio/`, `docs/designs/014-aio-books.md`.
  - **Also mirrored:** a change to the `aio` dependency group, or to one of these books' `books.yaml` entries.
  - **Not shared:** everything else, and the three files that pin this repository's own `ci-local.sh`:
    `tools/aio/tests/ci_local_text.py`, `test_integration.py` and `test_r2_001_checks.py`.
- **Always run `scripts/ci-local.sh` before merge — local is the gate.**
- **Always write a post-execution report** in the plan file before shipping.

## Project Structure

`books.yaml` registers each book by id (= its folder) with a title, subtitle, `aio_round` and feature flags.
Each book (`aio-ml/`, `aio-dl/`) owns its `syllabus.md`, `curriculum/`, `units/`, `mocktests/`,
`front-matter/`, `back-matter/`, `reference/` and learner-facing `docs/`.
A unit holds `lesson.ipynb` (the overview), `lessons/`, `practice/`, `review.ipynb` and `manifest.yaml`.
The writing standards for both books are in `aio-ml/docs/` (`unit-standards.md`, `mocktest-generation.md`, `curriculum-architecture.md`).
`tools/` (Python verification package; the aio checks, publisher and site export are in `tools/aio/`), `scripts/` (ci-local, pre-merge-guard),
and top-level `docs/` (shared lifecycle, design, plan, and review records).
The website itself is built and deployed from py4kids; this repository checks its export (`site-check`)
with its own copy of `tools/export/`, so a pass here does not replace py4kids' check.

## Content Conventions

- Student-facing problem notebooks contain NO solutions and no executed
  outputs; solutions live in separate notebooks that run top-to-bottom clean with fixed seeds and executable asserts.
- Every unit and mock test carries a `manifest.yaml`
  (concepts taught and used, prerequisites, provenance, points, blueprint version and generation parameters where they apply).
- Practice sets are honestly graded: Set A is the only set whose answers student editions and the site may show.
- Datasets come from seeded generation scripts, never opaque blobs.
- Provenance: original content by default; adaptations carry `adapted-from: <reference id>`.
- Docs use semantic line breaks (one sentence per line).

## Verification (the "test suite")

`scripts/ci-local.sh` is authoritative: registry + lint, unit tests,
notebook hygiene + execution, curriculum and asset checks (including the mutation verifiers), PDF build,
pre-merge guard.
A plain run executes only the notebooks and editions the branch changed, or everything when shared tooling or the environment changed.
**A plan that changes book content must pass `ci-local.sh --all-books` before merge** (design 014 D9).
A check whose tool does not exist yet prints `SKIP (plan NNN)`; that skip is acceptable only while the named plan is unshipped.
Any other SKIP is gate-blocking, except the change-routed execution and edition skips of a plain run and the one below.
One declared standing skip (design 014 D4): the aio past-paper overlap scan without a local corpus.
It is fail-closed (`overlap-scan --require-corpus`) for `ci-local.sh --all-books` and for any plan
that changes aio content; a skip in such a plan is gate-blocking.
The corpus and the hidden sets are local-only and git-ignored; `scripts/aio/aio-provision-cache.sh` fills the download cache.

## Git

- Origin is `git@github-weiboz0:weiboz0/py4aio.git` (SSH alias `github-weiboz0` →
  `~/.ssh/id_ed25519_weiboz0`). Do NOT switch to HTTPS or plain `github.com` SSH —
  this machine's default credentials map to a different account.
- Every `gh` command needs `GH_TOKEN=$(cat .gh-token)` (file is gitignored).
- Git identity: Weibo Zhou <weibo.zhou6fe@gmail.com>.
- Never commit directly to `main`; feature branch + PR via `gh pr create`.
- Before any merge: `bash scripts/pre-merge-guard.sh --pr` — catches plan-number and
  unit/mock-test-ID collisions from parallel sessions, and tracked secret, student-data or local-only files.
- Commit messages: what changed and why. Batch related small fixes into one logical commit.

## Plan-review gate (mandatory — 2-way)

| # | Reviewer | Dispatch | Model |
|---|----------|----------|-------|
| 1 | Codex | `codex exec -s read-only -m gpt-6.3-astra` (fresh, read-only; Node v20 on `PATH`, see below) | gpt-6.3-astra |
| 2 | Independent Opus | `Agent` general-purpose, fresh context, read-only, `model: opus` | Opus 5.6 |

Dispatch both in parallel (one message). Design reviews use the same gate.
Consensus is full blocking: both APPROVE / APPROVE WITH NITS, no open blockers.
Verdicts use tags `[codex]` / `[opus]`; each verdict line names the model it ran on.
The author still self-reviews before dispatch and folds what it finds, but that is not a gate verdict.

**GPT model is pinned per job** (user directive, 2026-12-22):
`gpt-6.3-astra` for plan and design review, audits and errata diagnosis; `gpt-6.1-terra` for the
content-review gate (this repo's code-review equivalent). Always pass `-m` explicitly: an omitted
model silently runs on the default, which the verdict text does not reveal.
The Codex CLI on this machine runs under Node v20: `export PATH=$HOME/.nvm/versions/node/v20.20.1/bin:$PATH`
before `codex exec`, and run it with `< /dev/null` (it otherwise waits on stdin). If the `codex:codex-rescue` subagent is used as the wrapper, its prompt must
give the same PATH and model.
(History: GLM removed 2026-10-05; on 2026-12-06 the user moved the gates from 3-way
[self]/[sol]/[fable] to this 2-way roster; on 2026-12-22 the user moved plan and design review,
audits and errata diagnosis from `gpt-6.2-sol` to `gpt-6.3-astra`, and Opus from 5.5 to 5.6.)
Reviewers MUST REJECT a plan shipping units or mock tests without a named
verification phase (docs-only and tooling-only plans state the exemption in `## Out of scope`).

## Content-review gate (mandatory — 2-way, pre-PR)

Same roster and tags as the plan-review gate, with Codex on `gpt-6.1-terra`.
Duties and format: `docs/content-review-gate.md`.
Findings use `[OPEN]` / `[FIXED]` / `[WONTFIX]` in the plan file's `## Content Review`;
all `[OPEN]` resolve before merge.

## Agent dispatch

| Work | Dispatch |
|------|----------|
| Planning, review orchestration, curriculum architecture | Active session inline |
| Lesson content + practice/mock-test STATEMENTS | Opus subagent (`Agent`, `model: opus`) |
| SOLUTIONS to practice + mock tests | Opus subagent (`Agent`, `model: opus`) — SEPARATE fresh session, never reads statements' outlines; cross-model verification lives in the gates |
| Blind independent solving (content gate) | Gate roster (both reviewers solve blind) |
| Tooling code (`tools/`, `scripts/`) | Opus subagent (`Agent`, `model: opus`) |
| Teacher-facing notes | Active session inline (pedagogy judgment) |
| Trivially-scoped edits | Inline |

## Errata

Post-merge content bugs (wrong answer, broken exercise): 2-way diagnosis
(Claude inline + Codex `codex exec -s read-only -m gpt-6.3-astra`) → fix plan → gates → merge, plus an
`ERRATA.md` entry in the affected unit or mock-test directory. Typos skip diagnosis.

## Session Handoff

- Commit before ending a session (`WIP:` prefix fine); uncommitted work is invisible.
- Check `git status` at session start; ask before discarding leftovers.
- Verify prior work via plan files' post-execution reports + `git log`, not summaries.
