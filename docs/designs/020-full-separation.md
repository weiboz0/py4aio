# Design 020 — Full separation: one base, two book repositories, two websites

**Status:** v6. Design review CLOSED (2026-12-31); waiting for the owner's answers to section 8.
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
Its address in `.gitmodules` is relative (`../py4base.git`), so this machine's SSH alias and a public HTTPS clone both work. A relative address fails in a clone of a local checkout, and a new worktree has an empty `base/`: one setup script handles both and fails clearly when `base/` is empty.
If submodules prove a burden, a script that checks out the commit named in a lock file gives the same layout.

**D2. One code for both sites, no forked pages.** A feature that one side uses inside shared pages or the runner (turtle, judge cases, program checks, packages, mathematics) stays in the base behind a flag of the book's registry entry.
`judge.py` and `acsl.py` stay in the base too: the exporter needs the first, and the second sits behind its flag.

**D3. `tools/aio/` becomes the package `aio_tools/` and goes to py4aio.** It is renamed in both repositories first: once `tools` comes from `base/`, a leftover `tools/aio/` beside it can no longer be imported. Only these books use it and nearly every AI plan changes it. One file, `case_program.py`, moves to the base, because the runner imports it. The exporter calls an exporter named by the book's content model instead of importing the AI one. Today the AI exporter turns runnable content off when it finds no runner at a fixed path; a project that serves a site declares its runner instead, and a missing one is an error.

**D4. `project.yaml`** in each book repository holds what is fixed in code today: site name and texts, repository links, origins, local ports (a different pair for each, both run on one machine), hosting project names, moved books. The file is public: no credentials, and no path to an environment file; the deploy script gets that path from the environment.

Every value is required, without defaults.

**D5. The contract** between base and book repository: bundle schema, runner envelope, fields of `books.yaml`, fields of `project.yaml`, command names.

**D6. Internal names keep the word `py4kids` on both sites**: storage, database, schema and hash prefixes. They enter saved progress and item revisions. Only visible text changes.

**D7. The base starts from py4kids**, whose shared code is the newer one, with its history (filtered, paths unchanged). One check that only py4aio has (`tools/cases.py` refuses an AI book with a hint) is ported first.

## 3. Who releases, and how a fix reaches both sites

- One session maintains the base; book sessions send pull requests to it. Nobody edits `base/` inside a book repository except to try something. The base has its own short `AGENTS.md` and the same two-reviewer gates.
- **Versions.** X: a consumer must change something. Y: a new feature behind a flag. Z: a fix. Dropping a runner message version is always X and needs the owner, because saved books speak old versions.
- **Normal route:** base PR and base CI; tag `vX.Y.Z-rcN`; a book repository moves its pin on a branch and passes its CI; tag `vX.Y.Z` on the same commit; the pin merges; the site is deployed when its owner wants.
- **A book repository need not take every release.** A release needs one consumer that passed; only 1.0.0 needs both.
- **Urgent fix for one site:** from that site's tag, on a branch `release/X.Y`, tagged as a patch release, and carried to the base's main branch afterwards.
- **What a pin may be:** a commit that carries a final tag in the canonical base repository, on its main branch or on a `release/` branch. An rc is allowed on a branch under test. The check runs for the pull request, before the merge. The repository's address stands in the trusted script of main (section 4), never in the pull request.
- **Cost.** A shared change is one base PR and up to two pin moves. A PR that only moves the pin gets a light gate if the owner agrees (section 8): full CI and one reviewer.

## 4. Guards, CI and tests

**Trusted guard.** Main's guard judges a pull request, as today, never the branch's own.
- A thin trusted script stays in each book repository. It holds the canonical address of the base itself, reads the pin from `origin/main`, checks that commit out and runs its guard. There is no fallback to the branch's guard.
- Guard rules that become project data (retired roots, files that must stay out of the public repository, hidden test sets among them) are read from main and united with the branch's. A pull request can add a rule, never drop one.
- **Start in py4kids:** a first PR teaches the guard to read the retired list at the old and the new path; a later one moves it. Step 4 is judged by the guard of main before it.
- **Start in py4aio,** whose main has no trusted guard today: a PR of its own brings py4kids' guard with its trusted mode, `retired_roots.py`, an empty retired list and the trusted script, with an explicit "main has no base yet" state, which ends with the first pin on main. That one PR is judged by the old guard and by both reviewers.
- Adoption, a pin move, and the way back are each tried through the real script on throwaway clones before step 4.

**Change scope and caches.** `base`, `.gitmodules` and `project.yaml` mean "everything changed". The timings folder, `aio_tools/`, its browser-run records and each other relocated input are routed by name. The exporter's cache key holds the pin and all of these, changed and untracked files included. Test: with a good cache in place, change each input alone; the right stages must run and the cached result must be refused.

**Paths taken from a package's own place** (`parents[1]` and the like: `--root`, `judge.py`, `notebooks.py`, `fake_turtle.py`, `guard.py`, `patterns_doc.py`, `publish_output.py`, `variants/check.py`, `cases.py`) are each decided: the base, or the book repository.

**`base/` is clean and at its pin:** checked with `git status`, which also sees untracked files, before the change scope is decided.

**Tests**

| | py4base | py4kids | py4aio |
|---|---|---|---|
| Python | mechanism tests on demo books | content tests of its books | AI checks and their tests |
| Books | a demo book as sources, two demo bundles | notebooks, judge, cases, variants | notebooks, cases, mutation verifiers, overlap scan, browser runs (whole, after every new base) |
| Site | demo site: unit, browser, offline, hook builds | contract suite on the real site, solvers | contract suite on the real site, AI specs |

- **Contract suite:** the browser tests that hold for every site read the list of books from the project.
- **No test is lost.** Compared before and after: tests *run and skipped*, parametrised cases included, for each project and invocation (hook builds, solvers and offline suites are separate invocations), with a map for split files. A new skip is a failure.
- **Positive inventories:** the numbers of runnable blocks, scored items, Try-its and their cases are compared with the frozen content. A test deletes the runner and expects an error, not a read-only book.
- **Old releases in tests.** Three suites build old clients from old commits with `git archive`; the filtered history has other commits. Those sources become fixtures with checksums and a note of their origin. They are not moved to newer commits: they prove that saved books keep working.
- **Saved books with packages** have a permanent test in the contract suite, a saved demo book that runs numpy after an update of runner and Pyodide, for every project that lists packages.
- `tools/variants/view.py` makes the clean copy in which a generator author sees no answers; its rules are tested with `base/` inside.
- Shared Python packages have the same versions in the three lock files: a CI check.

**Deployment.** Both repositories run one script with one account. It refuses unless the project name, the origins in both `_headers` files, the list of books in the build and the release ids of site and runner all agree with `project.yaml`, and the repository itself is the one entitled to that project name (a short list in the base). Tests show each refusal, the other site's runner included.

## 5. Students

**Progress** is kept by the browser for each address. The export file carries passes, cards and, if the student ticks the box, code from learn to the new site; importing twice changes nothing. The import refuses files over 20 MB, and today's export has no limit. Learn gets an export of the AI books only, in parts that each stay below the limit and can be imported alone, in any order and more than once; if a part is missing, the page says which. Work done later in an old offline copy needs another transfer, and the page says so. Scratch text, the theme and chosen variant numbers are not in it. A pass counts only while the item's check is the same, and the page says so.
An automatic transfer would need a looser security header on learn and a new privacy text; not proposed.

**A saved AI book on learn** would never meet a redirect, because the saved copy answers first, even online. The base gets one feature before the move, **moved books**:
- Online, pages *and data files* of such a book (checks, cards, progress map) come from the network, so that a new page is never judged by an old check file. Offline, the saved copy opens, without a message about an unfinished update.
- The home page says that the book has moved and offers the export. It can remove the saved copy, in site and runner both, also when it is interrupted or the runner cannot be reached; progress stays, and so do packages that another saved book needs.
- Tested too: the first visit after the release, which the old worker still answers; and a jump from a release before the move straight to step 9.

**Running code in a saved AI book after step 9** needs the scientific packages from learn's runner, each time for its current Pyodide. Without them the old package files would meet a new Pyodide. Learn therefore goes on serving them for as long as saved AI copies are supported. That is work at each Pyodide update, not only space.

**The export stays on learn** with no end date, also when no AI book is in the release.

**Old links:** paths do not change, so two rules send every old link to its page, 302 first. The host answers an unknown path with the home page and status 200. So both sites get a real 404 page first, and the redirect test compares book and entry of the page that answers, with and without the final slash.

**What a browser must download for offline use holds only addresses that the host answers directly with 200.** An update of someone with a saved book fails as soon as one listed file is redirected or missing. `_redirects` would be listed today, and so would `404.html`, which the host redirects to `/404`.
- `_headers`, `_redirects` and `404.html` stay out of both lists. The build refuses any listed address that the host would redirect or hide.
- The local test server behaves like the host: it redirects `.html` addresses, hides the hosting files and applies their rules. Today it does not, so the offline tests would stay green.
- Each live check requests every listed address of site and runner and expects a direct 200.

**Both sites serve the AI books for some weeks.** Learn's copy stays as it is; new content appears on the new site only.

## 6. The AI copy in py4kids is frozen now

By the owner's decision no new AI content goes into py4kids. aio-011 and later plans merge in py4aio only.
- **Comparisons** use a throwaway branch of py4aio with what py4kids has: the two book folders at `d1eda1b`, and py4kids' ids, browser-run records, registry flags and export settings. The current content of py4aio is verified separately.
- **The AI tools:** py4aio's are the ones that count. Step 1's changes to them are made in both repositories in the same week. The mirror check narrows to the two book folders, in the same PR.
- The shared code that counts is py4kids'.

## 7. Steps

Both sites work after every step.

| # | Where | Step | Verification | Way back |
|---|---|---|---|---|
| 0 | py4kids | Comparison script; two builds of the old code; file count of each site against the host's limit | the two builds differ only in listed noise; the script finds a changed check, file and revision that were put in on purpose | nothing changed |
| 1 | both | Prepare the shared code in small PRs: guard first (section 4), `aio_tools`, `project.yaml`, separate roots for code and books, scope and caches, deployment refusals. In a PR of its own: the 404 page, the offline lists and the test server | same bundles and site for six books; `ci-local.sh --all-books`; section 4's trials | revert a PR |
| 2 | py4kids | Demo books, contract suite, old sources as fixtures, tests sorted; moved books and the AI export, switched off | mechanism tests pass in a clone without the book folders and without the old history; no test lost | revert a PR |
| 3 | new | **Freeze** of shared code. Create py4base **private**; scan all versions, messages and fixtures for secrets, student data, past-paper text and hidden sets; base CI; then make it public, tag 1.0.0-rc1 | the scans' record; file list equals the source commit's | delete it while it is private |
| 4 | py4kids, branch | Take `base/`, delete the copies; the AI books are still in | same bundles and site for six books; update of a book saved with the old build | drop the branch |
| 5 | py4aio, branch | Take the same commit, delete the copies, own site build | its bundles equal py4kids' on the frozen content; inventories; browser runs; contract suite; CI time measured | drop the branch |
| 6 | all | Tag 1.0.0 on the commit that both passed, merge 4 and 5, end of the freeze | both CI records name the commit | revert the two PRs |
| 7 | py4aio | First deploy of the AI site with its current content, **behind a login for testers only**. The login stands before the site, its default host address included; the runner stays open, because a login page cannot work inside its frame | live: a package block, a scored item, a download, the saved book reopened offline, import of a file from learn; headers; Safari by hand | take the site down: only testers have been there |
| 8 | py4kids | Learn announces the move; moved books and the AI export go on | first the AI site opens: the whole live check again without the login; only then learn's release. Tests of section 5 with a book saved before the release | learn: deploy the previous release; the AI site stays up with its export |
| 9 | py4kids | Learn's release leaves the AI books out and redirects (302). The folders are still in the repository | every old AI page answers with the right page of the new site; same bundles and site for four books against a four-book build of step 8; section 5's tests | deploy the previous release, or turn the flag back |
| 10 | py4kids | After 4 quiet weeks: delete `aio-*`, `aio_tools` and the mirror check, retire both names. The list of moved books, the two redirects and the five packages stay in `project.yaml`, and the export needs only the names: retiring them must not touch these | CI; guard; the built site is byte for byte the same | none: retirement is permanent by design, so it waits |
| 11 | py4kids | Later, each by its own release: 301 if wanted; after the time of question 7, tell readers, then stop serving the packages and say in saved AI books why code no longer runs. Saved pages run their old scripts, so that text comes from the runner's reply, in a form they already show | redirect test; a page saved before step 8 with the packages gone | the 301: hard, browsers keep it; the packages: deploy the previous release |

**Same bundles and site:** same book commit, release tag and book list; no schema change during the move; bundles byte for byte except release fields and the listed noise; equal content hash; ids, progress maps and check files byte for byte; same files in both build folders except `release.json`. **Intended differences** (the 404 page in step 1, `_redirects` and the home page in step 9) are written down with their exact content before the run; the script checks them and refuses every other. If a source path changes generated names, they are mapped and every hash that depends on them is computed again by the script, never skipped. Message versions 2 to 5 are answered.

**As soon as the new site is open to everyone, students may have progress there,** so taking it down is no longer a way back. If it fails then, it stays up with its export, and learn's redirect is taken off.

**Time limit:** if steps 4 and 5 have not both passed two weeks after the freeze begins, the freeze ends, shared work goes on in py4kids, and the owner hears why. Before a second attempt the base is brought up to date from py4kids. During the freeze an urgent fix of a live site is made in py4kids as the smallest patch and in the base as a new rc.

**Who:** the py4kids session does step 0, sorts its books' tests in step 2, and does 4, 8, 9 and 10 by its own plans and gates. The py4aio session does 1, the rest of 2, 3, 5, 6 and 7; its changes to py4kids are pull requests that the other session reviews.

## 8. For the owner

| # | Question | Proposed |
|---|---|---|
| 1 | Address of the AI site | `aio.futurespark.cc` |
| 2 | Name of the base repository; public or private | `py4base`, public like the other two |
| 3 | Visible name of the AI site | "AI Olympiad Prep", its About text written for high-school students |
| 4 | Progress | export and import with clear instructions, no automatic transfer |
| 5 | How long both sites serve the AI books | 4 weeks without trouble |
| 6 | Old links | 302; 301 only in step 11 |
| 7 | AI books that students saved on learn: for how long must their code keep running | 12 months after step 9, then reading only; the export stays for good |
| 8 | Corrections of wrong answers in learn's AI copy | until step 8 yes, because learn is the only open site; the frozen content then moves with the correction. After step 8 on the new site only |
| 9 | PDFs on the new site at the start | not needed; the books have no PDF links on the site today |
| 10 | A lighter gate for a PR that only moves the pin | yes: full CI and one reviewer |
| 11 | Governance files | on approval: D-007's mirroring rule is replaced in py4aio's `AGENTS.md` and `decisions.md`; py4kids' `AGENTS.md` follows in step 4 and step 10 |

Questions 8 and 10 change rules that the owner set; they are asked separately.

Base releases are made by the session that maintains the base; each site's deployment by its own repository. Hosting project, address and first deploy of the AI site (7), and the redirect (9), each wait for the owner's yes.

## 9. Risks

- **Base code changes often** (12 of the last 13 py4kids pull requests): three PRs where there is one today. The light gate and optional releases keep it bearable. Variants for the AI books wait until after 1.0.
- **py4aio's CI grows** by the site build and the browser suites; measured in step 5.
- **Not known:** whether generated names survive the move below `base/` (step 4); Safari with two sites on one domain, and whether an installed learn app opens the new site in its own window (step 7).

## Design Review

### The py4kids session on the map, folded in v2
The merge guard (sixth silent place); the list of package-relative paths; the relative submodule address; the clean view for generator authors; who does what; redirect and overlap as questions for the owner. Its list of tests to look at one by one (`test_variants_*`, `test_tryits.py`, `test_tryit_export.py`, the ACSL helpers) goes into step 2's plan.

### The py4kids session on v2: APPROVE with ten findings, all `[FIXED]` in v3
Must fix: the mirror check against step 1; running code in saved AI books; the export's life after step 9. Should fix: rc tags; the end of the freeze and urgent fixes; `AGENTS.md` at step 4; the throwaway branch; retired roots; nothing private in `project.yaml`; test ids instead of names.

### Round 1 (45f11e2, v3)
- **[codex] gpt-6.3-astra: REJECT.** Six must-fix and seven should-fix findings, all `[FIXED]` in v4.
- **[opus] Opus 5.6: REJECT**, with trials on throwaway clones. Four must-fix, ten should-fix and four small findings, all `[FIXED]` in v4.
- Found by both: step 9 could not be undone through the merge guard; no start for the trusted guard; old commits missing from the filtered history; deployment to the wrong site.
- One proposal changed on their advice: code in saved AI books is supported for a stated time, not without end.

### Round 2 (d162bb5, v4)
- **[codex] gpt-6.3-astra: REJECT.** All six must-fix findings of round 1 closed. Three left, `[FIXED]` in v5: the comparison against intended changes; exports over the limit; visitors of the new site before its announcement.
- **[opus] Opus 5.6: REJECT** for one new blocker, `[FIXED]` in v5: the 404 page in the offline lists, unseen by the local tests. Also fixed: what py4aio's guard PR brings; where the address stands; corrections on learn; an end for question 7; three small ones.
- The py4kids session: no blocking findings on v4; its note on step 10 is in v5.

### Round 3 (87addae, v5): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** All findings closed.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; four nits on steps 7, 8 and 11 `[FIXED]` in v6.
