# sep-002, phase C — The trusted merge guard for py4aio

**Status:** in progress. Tooling only.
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
| Same plan, unit or mock-test number twice | yes | yes, other spellings of a name included |
| Secrets, student data | yes | yes, other spellings included |
| Local-only files of an AI book | yes | yes, other spellings, links and submodules included |
| Conflict markers; merge conflict | markers only | both |
| A registered book vanishes or changes its model | not seen | refused, unless its root is retired |
| Files under a retired root; a name dropped from the list | no list | refused |
| A merge that leaves no working guard | not seen | refused |
| Names that two file systems read differently | not seen | refused |
| `books.yaml` that is not plain | taken as YAML gives it | refused |
| Main moves during the check | not seen | refused |
| A pin of the base | unknown | rules of py4kids' plan, phase B |
| **Files not committed** | `--pr` looked at them | **only the ordinary run in `ci-local.sh` does** |

## Its own merge, once

Main has no trusted script yet, so the command that counts cannot judge this pull request. In its place, both must pass:
(a) main's present `guard.py` laid over a temporary checkout of the branch, with `--pr`;
(b) the new command on the same commit, in a temporary repository whose main is today's main plus the guard's files only.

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

## Post-Execution Report
