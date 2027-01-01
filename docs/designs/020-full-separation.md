# Design 020 — Full separation: one base, two book repositories, two websites

**Status:** v3, design review. The py4kids session has approved it with its ten findings folded in.
**Decided by the owner, 2026-12-31:** full separation; only base code is shared; the AI books leave py4kids and get their own website.
**Replaces** the mirroring rule of D-007 and the unmerged py4kids draft 016 (a pinned import of these books into py4kids).
**Evidence:** a map of both repositories, read from git at py4kids `0769661c` and py4aio `d1eda1b`. What was only inferred is marked and has a test in the step that depends on it.

## 1. Goal

1. A change to an AI book touches py4aio only. A change to a Python or contest book touches py4kids only.
2. Website, code runner, scoring, exporter and general checks exist once, in a third repository without books.
3. Each site decides when it takes a new version of that code.
4. No student loses a working page, a saved book or saved progress without being told and without a way to carry it over.
5. For the four py4kids books nothing visible changes.

## 2. Shape

| Repository | Holds | Site |
|---|---|---|
| **py4base** (new) | `tools/`, `runner/`, `site/`, `deploy/`, shared `scripts/`, mechanism tests, demo books | none |
| **py4kids** | its four books, their variant rules, book tests, `site/ids/`, timings, `books.yaml`, `project.yaml`, `base/` | `learn.futurespark.cc`, `run-learn.futurespark.cc` (unchanged) |
| **py4aio** | `aio-ml`, `aio-dl`, the AI checks (today `tools/aio/`), `site/ids/`, `books.yaml`, `project.yaml`, `base/` | `aio.futurespark.cc`, `run-aio.futurespark.cc` |

**D1. `base/` is a git submodule pinned to a released tag.**
Site, runner, deploy scripts and Python tools import each other by relative path and the TypeScript runs uncompiled, so they form one tree. Packages would need an API and a build step first. A subtree can be edited in place, which is the drift that we have now.
Its address in `.gitmodules` is relative (`../py4base.git`), so this machine's SSH alias and a public HTTPS clone both work.
If submodules prove a burden, a script that checks out the commit named in a lock file gives the same layout.

**D2. One code for both sites, no forked pages.** A feature that one side uses inside shared pages or the runner (turtle, judge cases, program checks, packages, mathematics) stays in the base behind a flag of the book's registry entry.
`judge.py` and `acsl.py` stay in the base too: the exporter needs the first, and the second sits behind its flag.

**D3. `tools/aio/` goes to py4aio under another package name.** Only these books use it and nearly every AI plan changes it. One file, `case_program.py`, moves to the base, because the runner imports it. The exporter calls an exporter named by the book's content model instead of importing the AI one.

**D4. `project.yaml`** in each book repository holds what is fixed in code today: site name and texts, repository links, origins, local ports (a different pair for each, both run on one machine), hosting project names, moved books. The file is public: no credentials, and no path to an environment file; the deploy script gets that path from the environment.

**D5. The contract** between base and book repository: bundle schema, runner envelope, fields of `books.yaml`, fields of `project.yaml`, command names.

**D6. Internal names keep the word `py4kids` on both sites**: storage, database, schema and hash prefixes. They enter saved progress and item revisions. Only visible text changes.

**D7. The base starts from py4kids**, whose shared code is the newer one, with its history (filtered, paths unchanged). One check that only py4aio has (`tools/cases.py` refuses an AI book with a hint) is ported first.

## 3. Who releases, and how a fix reaches both sites

- One session maintains the base; book sessions send pull requests to it. Nobody edits `base/` inside a book repository except to try something.
- The base has its own short `AGENTS.md` and the same two-reviewer gates.
- **Versions.** X: a consumer must change something. Y: a new feature behind a flag. Z: a fix. Dropping a runner message version is always X and needs the owner, because saved books speak old versions.
- **Route of a fix:** base PR and base CI; tag `vX.Y.Z-rcN`; both book repositories move the pin on a branch and pass their own CI; tag `vX.Y.Z` on the same commit; both merge; each site is deployed when its owner wants.
- A site may stay on an older version. An urgent fix for one site branches from that site's tag.
- **Before 1.0.0** the base carries `1.0.0-rcN` tags. CI accepts an rc pin on a branch and only a final tag on `main`. So steps 4 and 5 wait on their branches, both pass on the same rc, that commit becomes 1.0.0, and then both merge.
- **During the freeze** an urgent fix of a live site is made in the base, as a new rc that both branches take, and as the smallest possible patch in py4kids for the release itself.

## 4. Tests

| | py4base | py4kids | py4aio |
|---|---|---|---|
| Python | mechanism tests on demo books | tests of its books' content | AI checks and their tests |
| Books | a demo book as sources, two demo bundles | notebooks, judge, cases, variants | notebooks, cases, mutation verifiers, overlap scan, browser runs |
| Site | demo site: unit, browser, offline | contract suite on the real site, solvers | contract suite on the real site, AI specs |
| PDFs | one demo | its books | its books |

- **Contract suite:** the browser tests that hold for every site (journey, accessibility, headers, offline, phone width, leaks, build audit) read the list of books from the project. They run on the demo site in the base and on the real site in each book repository.
- Sorting loses no test: the lists of collected test ids, parametrised cases included, are compared before and after, with a count for each file.
- **Six places fail silently with a submodule** and are changed first:
  1. Both change-scope tools see only the path `base` and would skip: `base` means "everything changed".
  2. The exporter's cache key reads folders that are no longer there: it uses the pin.
  3. Paths taken from the package's own place (`parents[1]` and the like). Each gets its own decision, "the base" or "the book repository": the `--root` default, `judge.py`, `notebooks.py`, `fake_turtle.py`, `guard.py`, `patterns_doc.py`, `publish_output.py`, `variants/check.py`; `cases.py` rightly means the base.
  4. The browser-run record does not cover the harness: py4aio repeats the whole run after every new base.
  5. `base/` must be clean, at its pin, and the pin on the base's main branch: a CI check.
  6. **The merge guard.** It runs main's version of itself, not the branch's. If that script moves, the lookup is empty and it falls back to the branch's own guard with only a note; and a fresh worktree of main has an empty `base/`. So a thin trusted script stays in each book repository. It reads the pin from `origin/main`'s tree, never from the pull request, checks the base out at that commit and runs that guard. The fallback is deleted: no guard, no merge. A pull request that moves the pin is thus judged by the old pin.
- `tools/variants/view.py` makes the clean copy in which a generator author works without seeing answers. Its rules are tested in a repository with `base/` inside.

## 5. Students

**Progress** is kept by the browser for each address. The export file that exists today carries passes, cards and, if the student ticks the box, code from learn to the new site; importing twice changes nothing. Scratch text, the theme and the chosen variant numbers are not in it.
An automatic transfer would need a looser security header on learn and a new privacy text; not proposed.

**A saved AI book on learn** would never meet a redirect, because the saved copy answers first, even online. The base therefore gets one feature before the move, **moved books**: online, pages of such a book go to the network; offline, the saved copy still opens; the home page says that the book has moved, offers the export, and can remove the saved copy.

**Running code in a saved AI book after step 9.** Its pages and scripts are in the book's own cache and stay readable. Its code needs numpy, pandas and the others from the runner. If learn's runner stopped serving them, it would keep the old package files but replace the old Pyodide at its next update, and the two would no longer fit [inferred].
So learn's runner goes on serving the five packages, each time for its current Pyodide, for as long as saved AI copies are supported, which has no end date. It costs space, not work: the package list stays in py4kids' `project.yaml`.

**The export outlives the books.** A student who comes back months later has their AI progress only on learn. The home page there keeps the "moved" note and the export with no end date, also when no AI book is in the release.

**Old links:** paths do not change, so two rules (`/aio-ml/*`, `/aio-dl/*`) send every old link to its page. 302 first; 301 only after quiet weeks, because browsers keep it.

**Both sites serve the AI books for some weeks.** The copy on learn stays at the version of 2026-12-31; new content appears on the new site only.

## 6. The AI copy in py4kids is frozen now

By the owner's decision no new AI content goes into py4kids. aio-011 and later plans merge in py4aio only.
Comparisons between the repositories use the content of py4aio `d1eda1b`, which both have, on a throwaway branch with that commit's two book folders.
The mirror check in py4kids narrows to those two folders from step 1 on, because the tools are leaving.
The new site's first content import brings what was not mirrored: ids (only new keys), browser-run records, site tests of the units since aio-011.

## 7. Steps

Both sites work after every step.

| # | Where | Step | Verification | Undo |
|---|---|---|---|---|
| 0 | both | Comparison script; build py4kids twice as it is | the two builds differ only in release fields and known clock outputs | nothing changed |
| 1 | py4kids | Make shared code configurable: `project.yaml`, book data out of `tools/`, D3's two changes, separate roots for code and books, the six silent places | **same bundles and site** (below) for six books; `ci-local.sh --all-books` | revert |
| 2 | py4kids | Demo book; contract suite as data; tests sorted | mechanism tests pass in a clone without the book folders; no test lost | revert |
| 3 | new | Create py4base from that commit; tag 1.0.0-rc1. **Freeze** of shared code in the old places | secret scan of contents and commit messages; fixtures read for past-paper text; base CI | delete it |
| 4 | py4kids | On a branch: take `base/`, delete the copies; the AI books are still in | same bundles and site for six books; update of a book saved with the old build | drop the branch |
| 5 | py4aio | On a branch: take the same commit, delete the copies, own site build | bundles at `d1eda1b` equal py4kids' exports; ids equal; browser runs; contract suite | drop the branch |
| 6 | all | Tag 1.0.0, merge 4 and 5; end of the freeze | both CI records name the commit | revert the two pull requests |
| 7 | py4aio | PDF release; first deploy of the AI site with its current content | live checks; import of a file exported on learn; Safari by hand | remove the address |
| 8 | py4kids | Learn announces the move; moved books goes live | tests with a book saved before the release, online and offline | deploy the previous release |
| 9 | py4kids | Learn drops the AI books and redirects (302); `aio-*`, the AI tools and the mirror check are deleted; both book names join the retired roots, so that an old branch cannot bring them back | every old AI page reaches an existing page; same bundles and site for four books, against a four-book build of step 8; **a saved AI book still runs numpy code offline**, also after a change of the Pyodide version; export with AI records in the store and no AI book in the release | revert, deploy |
| 10 | py4kids | 301, or never | redirect test | hard |

**Same bundles and site:** same book commit, release tag and book list on both sides; bundles byte for byte except release fields and a raised schema version; equal content hash; `site/ids`, `mastery.json` and every check file byte for byte; same files in both build folders except `release.json`, after mapping generated names if a source path changed; a saved book from the old build updates; message versions 2 to 5 are answered.

**Who:** the py4kids session writes step 0's comparison script and noise check, so that the check is not written by whoever moves the code; it sorts its books' tests in step 2 and does steps 4, 8, 9 and 10 by its own plan and gates. The py4aio session does steps 1, 3, 5, 6 and 7, and the demo book and contract suite of step 2. Its changes to py4kids' shared code are pull requests that the py4kids session reviews.
The freeze lasts from 3 to 6 and is kept short: both sessions prepare 4 and 5 before 3 begins.

## 8. For the owner

| # | Question | Proposed |
|---|---|---|
| 1 | Address of the AI site | `aio.futurespark.cc` |
| 2 | Name of the base repository; public or private | `py4base`, public like the other two (a private one would complicate every checkout) |
| 3 | Visible name of the AI site | "AI Olympiad Prep"; the About text speaks to high-school students |
| 4 | Progress | export and import with clear instructions, no automatic transfer |
| 5 | How long both sites serve the AI books | until the new site has run without trouble for 4 weeks |
| 6 | Redirect of old links | 302, and 301 only after some quiet weeks |
| 7 | Governance files | on approval of this design: D-007's mirroring rule is replaced in py4aio's `AGENTS.md` and `decisions.md`; in py4kids, `AGENTS.md` follows in step 4 (where shared code is changed) and in step 9 (the AI laws go) |

New hosting projects, the address and the first deploy of the AI site happen only with the owner's yes at step 7.

## 9. Risks

- **Base code changes often** (12 of the last 13 py4kids pull requests). Two sites must follow: cheap for a fix, real work for a new feature. Variants for the AI books wait until after 1.0.
- **py4aio's CI grows** by the site build and the browser suites. Its book checks and the site part are separate stages, and change-scoped runs skip what a change cannot reach.
- **Not known:** whether generated file names survive the move below `base/` (step 4 maps them if not); file count of each site against the host's limit (step 0); Safari with two sites on one domain (step 7).

## Design Review

### The py4kids session on the map, folded in v2
The merge guard (sixth silent place); the list of package-relative paths; the relative submodule address; the clean view for generator authors; who does what; redirect and overlap as questions for the owner. Its list of tests to look at one by one (`test_variants_*`, `test_tryits.py`, `test_tryit_export.py`, the ACSL helpers) goes into step 2's plan.

### The py4kids session on v2: APPROVE with ten findings, all `[FIXED]` in v3
Must fix: the mirror check against step 1; running code in saved AI books; the export's life after step 9. Should fix: rc tags; the end of the freeze and urgent fixes; `AGENTS.md` at step 4; the throwaway branch; retired roots; nothing private in `project.yaml`; test ids instead of names.
