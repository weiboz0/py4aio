# Plan aio-009 — Errata found by the parity audit

**Status:** draft v1, for the plan gate.
**Origin:** plan aio-004's reviewers read all 249 code items and the teaching sections of 186 concepts.
**Diagnosis (AGENTS.md, 2-way):** Claude inline on items 1 to 3; [codex] gpt-6.3-astra on items 1 to 8 (all CONFIRMED, 2026-12-30). Items 9 on are diagnosed in Phase A.
**Repository:** py4aio, stacked on aio-004; mirrored to py4kids afterwards.
**Autopilot** per AGENTS.md.

## Confirmed

| # | Where | Error | Fix |
|---|---|---|---|
| 1 | F2 p20 solution | the pair (0.5, 4.24) is not Euclidean-equal to (3, 3) | $(0.5, \sqrt{17.75}) \approx (0.5, 4.21)$ |
| 2 | F1 p11 solution and its check | `bins=26` spans the observed totals, 6 to 29, not 5 to 30 | `bins=np.arange(4.5, 31.5)`, and assert the edges |
| 3 | F3 p18 statement and check | "the" flat point: x = −3 and x = 3 tie | ask for *a* point, explain both, accept both |
| 4 | F7 p13, p14, p15, p17, p18, p20 statements (Sets B, C) | the given check cell states what the student must derive | keep shape, type, finiteness and consistency checks; move answer-bearing checks to the solution |
| 5 | F6 p25 scaffold | `lam_asc, Q_asc = ...` raises TypeError | `..., ...` |
| 6 | C7 lessons/02 | quotes an output the code does not print; says the course never trains | quote the real output; "We defer gradients and training to C8" |
| 7 | C2 | escaped backticks show literally | remove the escapes |
| 8 | overviews of C1, C4, C5, C6, C7, F6; C2 lessons/01; C3 lessons/02; C4 lessons/03; C5 lessons/01; F7 p07 | practice counts and tables, a wrong cross-reference, broken sentences, a wrong file name | per the diagnosis |

`\( \)` and `\[ \]` maths is **not** edited here: the PDFs render it, and aio-005 converts it at export for the site.

## Phase A — diagnose the rest, 2-way, before any edit

9. C9 p22 to p24 require atomic refits, non-finite checks and max-scaled ratios: are they taught before they are assessed?
10. C9 p08, p10, p18 cite the wrong session; C9 lessons/01 §5 has prose inside display maths; C10 session 3's scope note; C11's overview order for p06; C11 lessons/03 §4 "three accepted changes".
11. B2-019 p09's return contract against its solution; C12 p13 and p30's trace rule; C12 p12's unreachable tie rule; C12 p09, p11, p12, p13, p30 and B2-019 p06 demand validation without naming the exception; B2-020 p22's code cell against its task.
12. C8 p09's reference uses a comprehension that its statement bans; C9 p16 writes `evr_top6` differently in statement and solution; C4 p19 (c) "visibly above"; F3 p14 never asks for `grad`.

Each verdict (error or not, who is affected, smallest fix) is added to the table above. Item 9, if confirmed, is fixed by teaching: a short passage in the C9 lesson, never by weakening the problems.

## Phase B — fixes

- Statements and lesson prose: one fresh Opus subagent. Solutions: a separate fresh one, from the corrected statements.
- An `ERRATA.md` entry in every affected unit for each wrong answer, broken exercise or exposed answer (1 to 5, and the confirmed ones of 9, 11, 12). Typos need none.
- The audit rows whose fingerprints change are re-read and accepted again, and improved where the fix allows: F3 p18, C9 p16 (vary its data), B2-019 p09 (vary the width), F7's six.

## Phase C — verification (named)

- Every changed solution notebook runs clean; statements stay hygienic; the mutation verifiers, `parity-audit`, prereq, coverage and `overlap-scan --require-corpus` pass.
- For item 4: a test that no F7 statement check contains an expression of its solution that the statement's text does not state, using `parity_audit.py`'s leak function; run over **all** Set B and C statements of both books as a report, and each hit judged.
- Both reviewers solve every changed problem blind.
- `ci-local.sh --all-books`, together with aio-004's if the two are ready at the same time.

## Out of scope

- New problems, renumbering, or any change of difficulty.

## Plan Review

## Content Review

## Post-Execution Report
