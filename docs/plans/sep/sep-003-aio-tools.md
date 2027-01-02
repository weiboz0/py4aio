# sep-003, phases C and D — The grader moves to the runner, and the AI tools get their own package

**Status:** phase C is done.
Phase D is built on its own branch; its code review is closed.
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

## Phase D — what it does here

It is phase B, as built in py4kids (`93363009`), with this repository's own gate.

- `tools/aio/` becomes `aio_tools/`, and `tools.aio` becomes `aio_tools`, in code, tests and scripts.
- The five modules that find the repository by counting folders, and the five tests that do so, count one less.
- Both scope tools route the new folder like the old one.
- The cached pass of `site-check` for an AI book depends on the new folder.
- `scripts/ci-local.sh` lints and tests the package, and its shell function `aio_tools` is `aio_check` now.
- The wheel holds both packages, without the AI tools' tests and without what an old worktree still has in `tools/aio/`.
- The program text that the browser records are of keeps the old module name inside, byte for byte (hash `65756242cc878d79`).
- The first line of both books' `parity-audit.yaml` keeps the old path, in the books and in the code that writes it.
- `output/README.md` and the comments in `books.yaml` name the new folder.

**The note:** since phase D, `tools/aio/` in `AGENTS.md`, in `docs/architecture/decisions.md` (D-006), in the designs and in older plans means the folder `aio_tools/`.
The records of the past keep the old words.
The words in `AGENTS.md` that name the folder are shown to the owner before D merges, and the two grader files of phase C are named among the shared paths there.
The commit that changes them also takes the `AGENTS.md` entry out of the list in `tests/test_aio_tools_mentions.py`, and corrects three sentences here: the note above, the row on that list below, and the one of phase C on what `AGENTS.md` lists.

**Differences from phase B**

| Phase B in py4kids | Here |
|---|---|
| `tests/test_ci_aio.py` holds the list of permitted commands and the test of the lint line | That file does not exist here; `tests/test_split_contract.py` tests the lint line, with a twin, and that the gate's shell has no name `aio_tools` of its own |
| The scope tests are in `tests/test_ci_scope.py` | They are in `tests/test_grader_scope.py`, which phase C made; its table and its twins now hold the AI tools too |
| The cached pass depends on `uv.lock` and the runner's package lists too | This repository's older `tools/export/check.py` does not have them in its key; phase D adds the new folder only |
| `compare_runner_move`, `build-for-compare.sh`, the site's test and the guide of the comparison change | This repository does not have them |
| `tests/test_wheel.py` looks for `tools/aio_mirror.py` in the wheel | Here it looks for `tools/cases.py` |
| The list of lines with the old name | Its own list: three lines of `AGENTS.md`, and no line of files that exist only there |

## Verification (named)

- The grader and the test data are compared byte for byte with what stood here before and with py4kids' files.
- The stages are tested for a committed, an uncommitted and an untracked change, and for each line that routes the grader a twin without that line must fail (`tests/test_grader_scope.py`).
- The cached pass is refused after a change of the grader, with the same three changes and a twin (`tests/test_site_bundle.py`).
- A wheel is built, unpacked outside the checkout, and grades one program (`tests/test_wheel.py`); it holds no tests, and `uv.lock` does not change.
- The hash of the generated program text stays `65756242cc878d79`.
- The names of all tests are compared before and after.
- `scripts/ci-local.sh --all-books` before the merge, for C and for D.
  For D also the bundles of both books before and after, each exported without an output cache.
- For D, each silent place has a test, and its twin takes the line out: the default roots, the routing, the cached pass, the lint line, the wheel (`tests/test_aio_tools_package.py`, `test_grader_scope.py`, `test_site_bundle.py`, `test_split_contract.py`, `test_wheel.py`).
- For D, `tests/test_aio_tools_mentions.py` holds the lines that may still name the old folder.

## Way back

D, then C, each by a revert.

## Out of scope

The shared repository itself and the submodule; the exporter chosen by content model (sep-004); any change of a book.
No unit and no mock test is added or changed, so there is no content verification phase.

## Rulings during implementation

Phase D, 2027-01-02:

1. **The new name contains an old one.** `tools.ci_scope` is a part of `aio_tools.ci_scope`, so the test that keeps the shared scope tool out of this gate failed.
   It looks for the whole name now, quoted or not, and a test has examples of both names.
   The other tests that look for a path or module of `tools` in a text were read; none of them can pass or fail by this.
2. **Every book here is an AI book,** but the new folder is in the key of the cached pass only for AI books, as in py4kids, because that file will be shared.
3. **Not repaired:** the key of the cached pass has no `uv.lock` and no package lists of the runner, which py4kids added later.
   That was so before this plan, and it is no part of a rename.
4. **Files that were equal in both repositories stay equal,** but for `tests/test_wheel.py`, which names one file of `tools/` that must exist.

## Content Review

### Phase C

#### Round 1 (04dd3cc): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE,** no findings, by reading.
- **[opus] Opus 5.6: APPROVE WITH NITS,** with trials in a clone: six planted faults, each found by the test meant for it.
- `[FIXED]` [opus should] The grader had left the list of shared paths, and this note did not say that it is still shared.
- `[FIXED]` [opus nit] The cached pass was missing among the effects of a change of the test data.

### Phase D

#### Round 1 (cc986af): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE WITH NITS,** by reading.
- **[opus] Opus 5.6: APPROVE WITH NITS,** with trials in a clone: six planted faults, each found by a test meant for it.
- `[FIXED]` [codex should, opus nit] The test that keeps the shared scope tool out of the gate wanted a space before the name, so a quoted name passed. `test_the_shared_scope_tool_is_told_from_the_aio_one`.
- `[FIXED]` [opus should] What must change together with the words in `AGENTS.md` stands under phase D now.
- For the owner [opus nit]: `AGENTS.md` still asks for every change of the tools and the books in both repositories, and no check holds that any more. It is part of the words that the owner is shown.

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

### Phase D

**Done (2027-01-02):** the AI tools are the package `aio_tools`. The code review is closed.

- **Full gate:** `scripts/ci-local.sh --all-books` ALL GREEN at `f94151e`: 1,621 and 3,380 tests passed (161 skipped), all notebooks, 437 of 437 registers, both books' PDFs, guard.
  Later commits change texts only: this report, and the words in `AGENTS.md` with what follows from them.
- **Not live.** Nothing here reaches a student before the first release of this repository's own books.

Measured before the review (`cc986af`):

- `tests/`: 1,615 passed; `aio_tools/tests`: 3,380 passed, 161 skipped, all because this repository has no runner.
- The names of the tests, with the folder's name replaced: in `aio_tools/tests` the old 3,539 and two new ones.
  In `tests/` there were 1,540 and are 1,615; the only old names that are gone are the 12 twins in `test_grader_scope.py` and the 6 cases in `test_site_bundle.py` that wider tests replace.
- The bundles of both books, exported from clones of `be23a49` and of this branch, each with an empty output cache: the same 91 files.
  Three lessons differ, each only in the running times that its programs print (B2-024, F1, F4), and with them the content hash in each `book.json`.
