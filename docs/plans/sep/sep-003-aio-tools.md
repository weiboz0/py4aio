# sep-003, phases C and D — The grader moves to the runner, and the AI tools get their own package

**Status:** phase C is done.
Phase D has not started.
The full plan is [py4kids' `docs/plans/sep/sep-003-aio-tools.md`](https://github.com/weiboz0/py4kids/blob/main/docs/plans/sep/sep-003-aio-tools.md); its plan review is closed there.
This file is the record of the two phases that happen in this repository.
**Design:** 020, D4.
**Kind:** moves and renames.
No book changes, and a student sees no difference.

## Why

`tools` will come from a shared repository later, and a folder `tools/aio/` beside it could then no longer be imported.
So the AI tools become the package `aio_tools` (phase D).
One file of them, `case_program.py`, grades program answers and is part of the code runner.
It goes to the runner first (phase C).

## Phase C — what it does here

It is phase A, as merged in py4kids (`7ed7c61d`), without the files of the web page.

- `tools/aio/case_program.py` becomes `runner/py/case_program.py`, byte for byte.
- At the old place a small file loads it, so every import stays as it is.
- The test data that the grader shares with the page moves to `runner/test/fixtures/case_program_vectors.json`.
- `tools/aio/ci_scope.py` has `runner/py/` among its global folders.
  A change of the grader alone runs all editions and all notebooks of both books, as before.
- `tools/ci_scope.py` names the grader too.
  No step of this repository's gate calls that tool; it is kept like py4kids' because it will be shared.
- The wheel holds the grader where the loading file looks for it.
- `output/README.md` and a comment in `scripts/ci-local.sh` name the new place.

Nothing had to change in two places, and both are tested or pinned: `tools/export/check.py` has `runner/py` in the key of its cached pass already, and step 1 lints `runner/py` already.

## Differences from phase A

| Phase A in py4kids | Here |
|---|---|
| The page's worker, the harness, `program_runs.py`, the request schema and the browser tests change | This repository does not have them, or its copy does not name the grader |
| The mirror check narrows to the two book folders | The check exists in py4kids only |
| `compare_runner_move` compares two builds of the site | No site and no runner is built here |
| Step 2 names fifteen test files of the AI tools | Step 2 runs the whole folder `tools/aio/tests` already |
| The table of stages has the two-runtime run | There is no such stage here |
| The hash of the generated program text is tested in `test_case_runs.py` | That file skips here, because there is no runner; `tests/test_split_contract.py` tests the hash too |

Two effects are wider or narrower than before.
A change of any file in `runner/py/`, `harness.py` too, now runs both books' editions and notebooks; py4kids decided the same.
A change of the moved test data alone no longer runs the notebooks, which never read it; step 2 reads it in every run.
Nor does it refuse the cached pass of `site-check`, whose export does not read it either.

**Still shared with py4kids.** `AGENTS.md` lists `tools/aio/` as a shared path, and the grader has left that folder.
Until both repositories take the grader from the shared repository, `runner/py/case_program.py` and `runner/test/fixtures/case_program_vectors.json` stay shared in the sense of D-007: a change goes to both repositories.
The live site grades with py4kids' copy, so a correction made only here would not reach a student.

## Phase D — later

`tools/aio/` becomes `aio_tools/`, with this repository's own `ci-local.sh` and the tests that pin its lines.
The shell function `aio_tools` in `ci-local.sh` gets another name.
The words in `AGENTS.md` that name the folder are shown to the owner before D merges, and the two grader files of phase C are named among the shared paths there.

## Verification (named)

- The grader and the test data are compared byte for byte with what stood here before and with py4kids' files.
- The stages are tested for a committed, an uncommitted and an untracked change, and for each line that routes the grader a twin without that line must fail (`tests/test_grader_scope.py`).
- The cached pass is refused after a change of the grader, with the same three changes and a twin (`tests/test_site_bundle.py`).
- A wheel is built, unpacked outside the checkout, and grades one program (`tests/test_wheel.py`); it holds no tests, and `uv.lock` does not change.
- The hash of the generated program text stays `65756242cc878d79`.
- The names of all tests are compared before and after.
- `scripts/ci-local.sh --all-books` before the merge, for C and for D.
  For D also the bundles of both books before and after.

## Way back

D, then C, each by a revert.

## Out of scope

The shared repository itself and the submodule; the exporter chosen by content model (sep-004); any change of a book.
No unit and no mock test is added or changed, so there is no content verification phase.

## Content Review

### Round 1 (04dd3cc): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE,** no findings, by reading.
- **[opus] Opus 5.6: APPROVE WITH NITS,** with trials in a clone: six planted faults, each found by the test meant for it.
- `[FIXED]` [opus should] The grader had left the list of shared paths, and this note did not say that it is still shared.
- `[FIXED]` [opus nit] The cached pass was missing among the effects of a change of the test data.

## Post-Execution Report

### Phase C (2027-01-02)

**Done:** the grader is `runner/py/case_program.py`, byte for byte what stood in `tools/aio/` and what py4kids has; the loading file stands at the old place.
The code review is closed.

- **Names of the tests, before and after:** 50 new ones, none gone.
- **Wheel:** compared with main's, one file more, the grader; it grades a program outside the checkout.
- **The hash of the generated program text** is `65756242cc878d79`, as before.
- **Full gate:** `scripts/ci-local.sh --all-books` ALL GREEN at `be23a49`: 1,540 and 3,378 tests passed (161 skipped in the second group, 160 before this phase; the new one is the hash test that needs the runner), all notebooks, 437 of 437 registers, both books' PDFs, guard.
  Only this report was added afterwards.
- **Not live.** Nothing here reaches a student before the first release of this repository's own books.
