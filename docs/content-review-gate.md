# Content-Review Gate

The pre-PR quality gate for course content
(the tailored equivalent of a code-review gate). 2-way, full-blocking consensus.

## Roster

| # | Reviewer | Dispatch | Model |
|---|----------|----------|-------|
| 1 | Codex | `codex exec -s read-only -m gpt-6.1-terra` (fresh, read-only; Node v20 on `PATH`, AGENTS.md) | gpt-6.1-terra |
| 2 | Independent Opus | `Agent` general-purpose, fresh context, read-only, `model: opus` | Opus 5.6 |

(GLM removed 2026-10-05; on 2026-12-06 the user moved this gate from 3-way [self]/[sol]/[fable]
to this 2-way roster, adopting the oddslab model pins; on 2026-12-22 Opus moved
from 5.5 to 5.6, with Codex unchanged here. Always pass the model explicitly.)

Dispatch both in parallel. The author self-reviews before dispatch, but that is not a verdict.
Tooling code changes (`tools/`, `scripts/`) in the same plan get conventional code review
by the same roster in the same round.

## Reviewer duties (content)

1. **Solve blind first.** Attempt each practice and mock-test problem from the student-facing
   materials alone, BEFORE reading the solution. Report your answer, then compare.
2. **Correctness.** Verify solutions against your independent solve.
3. **Clarity.** Flag ambiguous wording, underspecified inputs, unstated assumptions.
4. **Set-ladder integrity.** Sets A/B/C are honestly graded (fundamentals → exam register →
   integration and challenge), and the unit overview motivates the unit.
5. **Audience-appropriateness.** Reading level, references and content suit AI Olympiad students.
6. **Difficulty + pacing.** Judge against the manifest's `estimated_minutes` and the declared
   position in the concept progression.
   Mock tests match their `mocktests/blueprint.yaml` (points, sections, difficulty).
7. **Accessibility.** Read as the target student
   (Calculus AB + basic Python + declared prerequisites only);
   flag any silently-assumed concept.
8. **Provenance.** `adapted-from` tags present where content resembles a known source;
   note any resemblance the tags miss.
9. **No past papers.** The overlap scan ran with `--require-corpus` on the changed
   content, and nothing reproduces past-test text.

These are design 014's aio duties (D-006). There is no project-first or stretch duty.

## Format

Findings append to the plan file's `## Content Review`, one review round per reviewer pass:

    ### Review N — <reviewer> (YYYY-MM-DD)
    - **Verdict**: APPROVE / APPROVE WITH NITS / REJECT
    1. `[OPEN]` Finding with file/section reference. Priority: Must Fix / Should Fix / Nice to Have.

Authors respond inline with `→ Response:` and retag `[FIXED]` / `[WONTFIX]` (with reason).
Source tags: `[codex]` / `[opus]`.

## Acceptance

Both reviewers APPROVE or APPROVE WITH NITS and every `[OPEN]` item is resolved.
One REJECT blocks. Iterate fix → re-review to consensus.
