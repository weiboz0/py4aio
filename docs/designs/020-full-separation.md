# Design 020 — Full separation: one base, two book repositories, two websites

**Status:** draft v1, for the py4kids session, then the 2-way design review.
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
If submodules prove a burden, a script that checks out the commit named in a lock file gives the same layout.

**D2. One code for both sites, no forked pages.** A feature that one side uses inside shared pages or the runner (turtle, judge cases, program checks, packages, mathematics) stays in the base behind a flag of the book's registry entry.
`judge.py` and `acsl.py` stay in the base too: the exporter needs the first, and the second sits behind its flag.

**D3. `tools/aio/` goes to py4aio under another package name.** Only these books use it and nearly every AI plan changes it. One file, `case_program.py`, moves to the base, because the runner imports it. The exporter calls an exporter named by the book's content model instead of importing the AI one.

**D4. `project.yaml`** in each book repository holds what is fixed in code today: site name and texts, repository links, origins, local ports (a different pair for each, both run on one machine), hosting project names, moved books.

**D5. The contract** between base and book repository: bundle schema, runner envelope, fields of `books.yaml`, fields of `project.yaml`, command names.

**D6. Internal names keep the word `py4kids` on both sites**: storage, database, schema and hash prefixes. They enter saved progress and item revisions. Only visible text changes.

**D7. The base starts from py4kids**, whose shared code is the newer one, with its history (filtered, paths unchanged). One check that only py4aio has (`tools/cases.py` refuses an AI book with a hint) is ported first.

## 3. Who releases, and how a fix reaches both sites

- One session maintains the base; book sessions send pull requests to it. Nobody edits `base/` inside a book repository except to try something.
- The base has its own short `AGENTS.md` and the same two-reviewer gates.
- **Versions.** X: a consumer must change something. Y: a new feature behind a flag. Z: a fix. Dropping a runner message version is always X and needs the owner, because saved books speak old versions.
- **Route of a fix:** base PR and base CI; tag `vX.Y.Z-rcN`; both book repositories move the pin on a branch and pass their own CI; tag `vX.Y.Z` on the same commit; both merge; each site is deployed when its owner wants.
- A site may stay on an older version. An urgent fix for one site branches from that site's tag.
- **1.0.0** is the commit on which both book repositories have passed.

## 4. Tests

| | py4base | py4kids | py4aio |
|---|---|---|---|
| Python | mechanism tests on demo books | tests of its books' content | AI checks and their tests |
| Books | a demo book as sources, two demo bundles | notebooks, judge, cases, variants | notebooks, cases, mutation verifiers, overlap scan, browser runs |
| Site | demo site: unit, browser, offline | contract suite on the real site, solvers | contract suite on the real site, AI specs |
| PDFs | one demo | its books | its books |

- **Contract suite:** the browser tests that hold for every site (journey, accessibility, headers, offline, phone width, leaks, build audit) read the list of books from the project. They run on the demo site in the base and on the real site in each book repository.
- Sorting loses no test: the number before equals the sum after, by name.
- **Five places fail silently with a submodule** and are changed first: both change-scope tools see only the path `base` and would skip; the exporter's cache key reads folders that are no longer there; `--root` defaults to the folder above the package; the browser-run record does not cover the harness, so py4aio repeats the whole run after every new base; CI checks that `base/` is clean, at its pin, and that the pin is on the base's main branch.

## 5. Students

**Progress** is kept by the browser for each address. The export file that exists today carries passes, cards and, if the student ticks the box, code from learn to the new site; importing twice changes nothing. Scratch text, the theme and the chosen variant numbers are not in it.
An automatic transfer would need a looser security header on learn and a new privacy text; not proposed.

**A saved AI book on learn** would never meet a redirect, because the saved copy answers first, even online. The base therefore gets one feature before the move, **moved books**: online, pages of such a book go to the network; offline, the saved copy still opens; the home page says that the book has moved, offers the export, and can remove the saved copy.

**Old links:** paths do not change, so two rules (`/aio-ml/*`, `/aio-dl/*`) send every old link to its page. 302 first; 301 only after quiet weeks, because browsers keep it.

**Both sites serve the AI books for some weeks.** The copy on learn stays at the version of 2026-12-31; new content appears on the new site only.

## 6. The AI copy in py4kids is frozen now

By the owner's decision no new AI content goes into py4kids. aio-011 and later plans merge in py4aio only.
Comparisons between the repositories use the content of py4aio `d1eda1b`, which both have.
The new site's first content import brings what was not mirrored: ids (only new keys), browser-run records, site tests of the units since aio-011.

## 7. Steps

Both sites work after every step.

| # | Where | Step | Verification | Undo |
|---|---|---|---|---|
| 0 | both | Comparison script; build py4kids twice as it is | the two builds differ only in release fields and known clock outputs | nothing changed |
| 1 | py4kids | Make shared code configurable: `project.yaml`, book data out of `tools/`, D3's two changes, separate roots for code and books, the five silent places | **same bundles and site** (below) for six books; `ci-local.sh --all-books` | revert |
| 2 | py4kids | Demo book; contract suite as data; tests sorted | mechanism tests pass in a clone without the book folders; no test lost | revert |
| 3 | new | Create py4base from that commit. **Freeze** of shared code in the old places | secret scan of contents and commit messages; fixtures read for past-paper text; base CI | delete it |
| 4 | py4kids | Take `base/`, delete the copies; the AI books are still in | same bundles and site for six books; update of a book saved with the old build | revert one PR |
| 5 | py4aio | Take the same commit, delete the copies, own site build | bundles at `d1eda1b` equal py4kids' exports; ids equal; browser runs; contract suite | revert one PR |
| 6 | base | Tag 1.0.0; end of the freeze | both CI records name the commit | move the pins back |
| 7 | py4aio | PDF release; first deploy of the AI site with its current content | live checks; import of a file exported on learn; Safari by hand | remove the address |
| 8 | py4kids | Learn announces the move; moved books goes live | tests with a book saved before the release, online and offline | deploy the previous release |
| 9 | py4kids | Learn drops the AI books and redirects (302); `aio-*`, the AI tools and the mirror check are deleted | every old AI page reaches an existing page; same bundles and site for four books, against a four-book build of step 8 | revert, deploy |
| 10 | py4kids | 301, or never | redirect test | hard |

**Same bundles and site:** same book commit, release tag and book list on both sides; bundles byte for byte except release fields and a raised schema version; equal content hash; `site/ids`, `mastery.json` and every check file byte for byte; same files in both build folders except `release.json`, after mapping generated names if a source path changed; a saved book from the old build updates; message versions 2 to 5 are answered.

**Who:** steps 0 to 3, 5, 6, 7: the py4aio session; where they change py4kids' shared code (1, 2), as pull requests that the py4kids session reviews. Steps 4, 8, 9, 10: the py4kids session, by its own plan and gates.
The freeze lasts from 3 to 5 and is kept short: both sessions prepare 4 and 5 before 3 begins.

## 8. For the owner

| # | Question | Proposed |
|---|---|---|
| 1 | Address of the AI site | `aio.futurespark.cc` |
| 2 | Name of the base repository; public or private | `py4base`, public like the other two (a private one would complicate every checkout) |
| 3 | Visible name of the AI site | "AI Olympiad Prep"; the About text speaks to high-school students |
| 4 | Progress | export and import with clear instructions, no automatic transfer |
| 5 | How long learn keeps its AI copy | until the new site has run without trouble for 4 weeks |
| 6 | Governance files | on approval of this design: D-007's mirroring rule is replaced in py4aio's `AGENTS.md` and `decisions.md`; py4kids' files follow in step 9 |

New hosting projects, the address and the first deploy of the AI site happen only with the owner's yes at step 7.

## 9. Risks

- **Base code changes often** (12 of the last 13 py4kids pull requests). Two sites must follow: cheap for a fix, real work for a new feature. Variants for the AI books wait until after 1.0.
- **py4aio's CI grows** by the site build and the browser suites. Its book checks and the site part are separate stages, and change-scoped runs skip what a change cannot reach.
- **Not known:** whether generated file names survive the move below `base/` (step 4 maps them if not); file count of each site against the host's limit (step 0); Safari with two sites on one domain (step 7).

## Design Review
