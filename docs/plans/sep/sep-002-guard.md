# sep-002, phase C — The trusted merge guard for py4aio

**Status:** built and tested. The owner said yes to the exact words in `docs/development-workflow.md` on 2027-01-01. Tooling only.
The plan is py4kids' `docs/plans/sep/sep-002-guard.md` (five review rounds, consensus there); this file is the record of its phase C, which happens in this repository.

## Why

`pre-merge-guard.sh --pr` runs the **branch's** own copy of the guard.
A branch that drops a rule, a book or the guard itself is judged by what it left over.
After this phase main's guard judges every pull request, and takes nothing from the branch.
It also knows the shared base repository (design 020), which does not exist yet.

## What changes

- From py4kids main `a9e0828b`, byte for byte: `tools/guard.py`, `tools/retired_roots.py`, `scripts/pre-merge-guard.sh`, `scripts/pre-merge-guard-from-main.sh`, `tests/guard_repos.py`, `tests/test_guard*.py`.
- `retired_roots.txt`: this repository's own, empty.
- `tests/test_retired_roots.py`: as there, except that it expects the empty list.
- `docs/development-workflow.md`, Step 6 item 4: the command that counts. **Governance: only with the owner's yes to the exact words.**

## Every rule, before and after

| Rule | Before | After |
|---|---|---|
| Who judges | the branch's guard, in the branch's checkout | main's guard, from an empty folder |
| What is judged | the checkout, with main's names | the pushed head and the tree that the merge would write |
| Same number twice: plan, proposal, design, review, unit, project, checkpoint, mock test | yes | yes, other spellings of a name included |
| Secrets, student data | yes | yes, other spellings included |
| Local-only files of an AI book | yes | yes, other spellings, links and submodules included |
| Conflict markers; merge conflict | markers only | both |
| A registered book vanishes or changes its model | not seen | refused, unless its root is retired |
| Files under a retired root; a name dropped from the list | no list | refused |
| A merge that leaves no working guard | not seen | refused |
| A link or submodule anywhere in an AI book | not seen | refused |
| A file name that is not UTF-8 | not seen | refused |
| A submodule other than `base`; `.gitmodules` without a pin | not seen | refused, before the base is adopted too |
| Two names in the repository that some file system takes for one | not seen | refused |
| One name in a book that some file system changes (unseen characters, a dot at the end, ...) | not seen | refused; outside the books it may pass |
| `books.yaml` that is not plain | taken as YAML gives it | refused |
| Main moves during the check | not seen | refused |
| A pin of the base | unknown | rules of py4kids' plan, phase B |
| **Files not committed** | `--pr` looked at them | **only the ordinary run in `ci-local.sh` does** |

## Its own merge, once

Main has no trusted script yet, so the command that counts cannot judge this pull request. In its place, both must pass:
(a) main's present `guard.py` laid over a temporary checkout of the branch, with `--pr`;
(b) the new command on the same commit, in a temporary repository whose main is today's main plus the guard's files only.
Limit: in (b) the guard's five files stand on both sides, so the new guard does not judge their change. That they are right rests on (a), on the comparison with py4kids' files and on the two reviewers.
After the last commit: push, fetch, run both again, see that the printed `head` and `main` are the pushed head and GitHub's main, and merge with `--match-head-commit`.

## Open branches

A branch cut before this merge still has the old wrapper.
Main is merged into it before its gate, or the command in the header of main's `scripts/pre-merge-guard-from-main.sh` is run by hand.

## Verification (named)

The guard's tests, `scripts/ci-local.sh --all-books`, and the two judgments above.

## Way back

Not by a revert: that would remove the trusted script and the list, and the guard refuses it on purpose.
If a rule does harm, a pull request puts the earlier rule back into `tools/guard.py` and keeps the mechanism.

## Out of scope

The base repository and the submodule; the rename of `tools/aio` (sep-003). No unit or mock test changes, so no content verification phase.

## Content Review

### Round 1 (9f992c4)
- **[codex] gpt-6.1-terra: REJECT,** for the proposed wording; nothing in the code.
- **[opus] Opus 5.6: APPROVE WITH NITS,** with eight trials through the real command (aio-016's branch, the rename, a base as a local stand-in, two refusals, the plain revert) and main's last eight changes.

- `[FIXED]` [both, must-fix, text for the owner] The merge command had no `GH_TOKEN`; on this machine it would run under another account.
- `[FIXED]` [both, nit] The table of rules was incomplete and, on names, too strong.
- `[FIXED]` [opus, nit] The double judgment is run again on the pushed head against GitHub's main before the merge.
- `[FIXED]` [codex] The limit of judgment (b) is written down.

### Round 2 (396a9cb): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE.** All findings closed, none new.

## Post-Execution Report

**Done:** everything under "What changes", the paragraph in `docs/development-workflow.md` included.

- **Full gate:** `scripts/ci-local.sh --all-books` at `eae7296`, **ALL GREEN** at the first run: 1,499 and 3,357 tests (160 skipped, they need the code runner, which is in py4kids), register 437/437, the three mutation verifiers, all editions of both books, guard. Later commits change only text.
- **The double judgment:** both passed on `9f992c4`. They run again on the pushed head, and that output counts.
- **Trials of the Opus reviewer through the real command:** aio-016's branch, the rename of the AI tools and the adoption of a base (a local stand-in) pass; a dropped book, a removed guard and a plain revert are refused.
- **Not tried:** the real base repository, which does not exist yet.
