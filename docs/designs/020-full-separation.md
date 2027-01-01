# Design 020 — Full separation behind one website

**Status:** v8, redrafted for one website; the py4kids session approves it with its eight findings folded in. 2-way design review, round 4.
**Direction, 2026-12-31:** books and code are fully separated and only base code is shared; students keep **one website**, learn.futurespark.cc. Versions 1 to 6 had a second website for the AI books; their review record stands below.
**Replaces** the mirroring rule of D-007 and the unmerged py4kids draft 016.
**Evidence:** a map of both repositories, read from git at py4kids `0769661c` and py4aio `d1eda1b`.

## 1. Goal

1. A change to an AI book touches py4aio only. A change to a Python or contest book touches py4kids only.
2. Website, code runner, scoring, exporter and general checks exist once, in a third repository without books.
3. **Students notice nothing:** same address, links, progress, saved books.
4. One book can go back to its last good version while the others go on.

## 2. Shape

| Repository | Holds | Publishes |
|---|---|---|
| **py4base** (new) | `tools/`, `runner/`, `site/`, `deploy/`, shared `scripts/`, mechanism tests, demo books, **`books.lock`** | base versions; **the website** |
| **py4kids** | its four books, their variant rules, book tests, `site/ids/`, timings, `books.yaml`, `base/` | bundles of its books |
| **py4aio** | `aio-ml`, `aio-dl`, the AI checks (`aio_tools/`), `site/ids/`, `books.yaml`, `base/` | bundles of its books |

```
py4kids  --bundles-->  \
                        py4base: books.lock -> one build -> learn.futurespark.cc
py4aio   --bundles-->  /
```

**D1. Book repositories use the base as a git submodule `base/`,** pinned to a released tag. Exporter, checks, runner and site import each other by relative path and the TypeScript runs uncompiled, so they form one tree. Its address in `.gitmodules` is relative; one setup script handles clones of local checkouts and new worktrees and fails clearly when `base/` is empty.

**D2. Two kinds of version in py4base that never mix.** *Base versions* (`vX.Y.Z`) are code; book repositories pin them. *Website releases* (`site-YYYY-MM-DD.N`) are a commit of `books.lock`; they make no new base version. So there is no circle: code, then bundles, then the website.

**D3. No forked pages.** A feature that one side uses inside shared pages or the runner stays in the base behind a flag of the book's registry entry. `judge.py` and `acsl.py` stay in the base too.

**D4. `tools/aio/` becomes `aio_tools/` and goes to py4aio.** `case_program.py` moves to the base, because the runner imports it. The exporter calls an exporter named by the book's content model. A book that declares runnable code without a runner at hand is an error, not a read-only book.

**D5. Internal names keep the word `py4kids`** (storage, databases, schema and hash prefixes): they enter saved progress and revisions.

**D6. The base starts from py4kids,** whose shared code is the newer one, with its filtered history.

## 3. The bundle: what a book repository publishes

One archive for each book, attached to a GitHub release `bundles-YYYY-MM-DD.N` of the book repository:

| Part | Purpose |
|---|---|
| `content/<book>/` | what the exporter writes today: pages, items, checks, files, cards. It has passed the leak scan; it is what the site shows anyway |
| `registry.json` | the book's public registry fields: title, flags, packages that its code needs |
| `ids.json` | the ledger of item keys |
| `manifest.json` | book repository and commit, base version and commit of the exporter, schema version, content hash, SHA-256 of every file, the CI record |

- **The CI record** holds the commit, the command, start, end and result of the book repository's full run. CI runs on this machine, so the record states what was run; it does not prove it. The release script writes it from the log and refuses without a green full run on exactly that commit.
- Bundles are made from a clean checkout of a commit on `main` with the pinned base. The same commit gives the same bytes, apart from listed clock outputs.
- A published release is never changed; a correction is a new one.

**`books.lock`** in py4base names for each book the repository, release, commit and SHA-256 of the archive. A change of it is accepted only if
1. the archive has that checksum and its files the manifest's,
2. the commit is on the book repository's `main` (asked from GitHub, not from the archive) and the CI record is green for it,
3. the repository is the one entitled to that book id (a list in the base),
4. no item key of the book's current pin is lost, and no id belongs to two books. A changed check revision resets a student's result for that item: the check prints the changed revisions for each book, and the pull request says that they are meant,
5. the schema fits (section 4), and the exporter's base version is not newer than the site code that builds the release.

## 4. Bundles of different exporter versions on one site

- The bundle schema has its own version. The site reads every bundle of its major version: a later minor version only adds optional fields, and their absence means the older behavior.
- Base CI keeps small bundles of each supported minor version and builds a site of them together.
- A major version needs new bundles of all books before the site moves; base and site release notes say so.
- The same rule holds for the runner's messages. Versions 2 to 5 stay: saved books speak them.
- **Who checks that everything fits:** the website's own run in py4base. It builds the real site from `books.lock` and runs on it what section 5 asks for that kind of release. Nothing is deployed that did not pass there as a whole.

## 5. Tests

| | py4base, for a base version | book repository | py4base, for a website release |
|---|---|---|---|
| Python | mechanism tests on demo books | content tests of its books; `aio_tools` | checks of `books.lock` |
| Books | demo book as sources, demo bundles | notebooks, judge, cases, variants, mutation verifiers, overlap scan, browser runs | none |
| Site | demo site: unit, browser, offline, hook builds | **preview site of its own books,** built from `base/`: contract suite and its own browser tests (solvers, ACSL, AI specs) | real site: contract suite, build audit, offline, and a short journey for each book (a page, a run, a check) |

- **Two kinds of website release.** One that only changes `books.lock` runs the column above: the new bundle's own tests ran in its repository. One that also changes code under `site/`, `runner/` or `deploy/` since the last release needs more, because the book repositories tested with an older base: **both book repositories' preview suites pass on exactly that base commit** (a branch that moves the pin; it need not merge). Their CI records go into the release. Without them the release is refused.
- The preview runs on local ports that differ between the repositories. It is never deployed.
- **Contract suite:** the browser tests that hold for every site read the list of books from the project.
- **No test is lost:** tests run and skipped are compared before and after, parametrised cases included, for each invocation. A new skip is a failure. The numbers of runnable blocks, scored items, Try-its and cases are compared with the content before.
- Three suites build old clients from old commits with `git archive`; those sources become fixtures with checksums, not newer commits.

**Silent failures to prevent first** (details in the map and the record below): change scope and cache keys know `base` and every relocated input; paths taken from a package's own place are decided one by one; `base/` is clean and at its pin; **the merge guard**: a thin trusted script stays in each book repository, holds the base's address, reads the pin from `origin/main` and runs that guard, without a fallback to the branch's own; guard rules in project data are read from main and united with the branch's, so a pull request can add a rule and never drop one. py4aio, which has no trusted guard today, gets it by a PR of its own; py4kids' guard first learns to read the retired list at two places. Adoption, a pin move and the way back are tried on throwaway clones.

## 6. Website releases

- **Who:** the session that maintains the base makes website releases and deploys. A book session asks for one by a pull request that changes its lines of `books.lock`.
- **Route:** PR on `books.lock`; the website's run (section 5); merge; production build; deploy runner, then site; live checks; tag `site-…`. The release records the base commit and `books.lock`. The deploy script refuses unless project name, origins, books and both release ids agree. It gets the place of the credentials from the environment: py4base is public and holds no secret and no path of this machine.
- **One place deploys.** py4kids' deploy script is switched off in step 7, not only deleted in step 9, so that an old checkout cannot put an old site over the new one.
- **A book goes back alone:** its line returns to the release before, and the route is the same. Rule 4 of section 3 needs a stated exception then, because keys added since are missing again: progress on them is kept in the browser and shows again later.
- **Everything goes back at once:** the last two builds are kept and can be deployed again without a build.
- **A release must not touch books that did not change.** Today one search index serves all books and is part of each book's list of offline files. So any change in any book makes readers load every saved book again; and because the index is written in another order on every run, even no change does.
  Each book gets its own index, written in a fixed order; the search page merges them, offline those of the saved books. Shared page code stays shared: when it changes, all books update, as today.
  This is a plan of its own within step 1, with the test "another book changed: nothing to download for this one".
- A base code change reaches the site with the next website release, after the suites above; a book repository moves its `base/` pin when it needs the new exporter or checks.

## 7. Steps

Students see one unchanged website throughout.

| # | Where | Step | Verification | Way back |
|---|---|---|---|---|
| 0 | py4kids | Comparison in two stages: bundles; then two sites built from the same bundle folder | old code twice: only listed noise; the script finds changes put in on purpose | nothing changed |
| 1 | both | Prepare the shared code in small PRs: guard first, `aio_tools`, separate roots for code and books, scope and caches, a build from a folder of bundles; the search index for each book (own plan) | bundles and site as before for six books, intended differences written down first; `--all-books` | revert a PR |
| 2 | py4kids | Demo books, contract suite, old sources as fixtures, tests sorted | mechanism tests pass in a clone without book folders and old history; no test lost | revert a PR |
| 3 | new | **Freeze** of shared code. py4base is created **private**; all versions, messages and fixtures scanned for secrets, student data, past-paper text and hidden sets; base CI; then public, tag 1.0.0-rc1 | the scans' record | delete it while it is private |
| 4 | py4kids, branch | Take `base/`, delete the copies; the AI books are still in | bundles of six books and the site as before | drop the branch |
| 5 | py4aio, branch | Take the same commit, delete the copies; bundles; preview site | its bundles equal py4kids' on the content both have; inventories; browser runs; CI time measured | drop the branch |
| 6 | all | Tag 1.0.0, merge 4 and 5, end of the freeze; first published bundles of all six books, the AI ones with the content that py4kids has | CI records of both name the commit | revert the two PRs |
| 7 | py4base | `books.lock`, website run, **first deploy from py4base** | both sites built from the same content folder are equal, apart from release fields; update of a book saved before; live checks | deploy py4kids' last build |
| 8 | py4base | First AI release with new content, by one change of `books.lock` | the website's run; nothing to download for a saved book that did not change | that book's line goes back |
| 9 | py4kids | After two quiet weeks: delete `aio-*`, `aio_tools`, the mirror check and its deploy; retire both names | CI; guard; its four bundles are unchanged | none: retirement is permanent by design, so it waits |

**Time limit:** if 4 and 5 have not both passed two weeks after the freeze begins, the freeze ends, work goes on in py4kids, the base is brought up to date before a second attempt, and the owner hears why. An urgent fix of the live site during the freeze is made in py4kids as the smallest patch and in the base as a new rc.

**The AI copy in py4kids** takes no new content. Wrong answers that could mark a student wrong are corrected in both until step 7. aio-011 and later reach students with step 8. py4aio's AI tools and py4kids' shared code are the ones that count; step 1's changes to the AI tools are made in both in the same week.

**Who:** the py4kids session: 0, sorting its tests in 2, 4, 9. The py4aio session: 1, the rest of 2, 3, 5, 6, 7, 8. Each reviews the other's pull requests to shared code.

## 8. For the owner

| # | Question | Proposed |
|---|---|---|
| 1 | One website, built and deployed from the shared repository | yes |
| 2 | That repository: `py4base`, public | yes, private until the scans are clean |
| 3 | Gate for a PR that only takes a small fix of the base (Z), or only moves a line of `books.lock` to a release whose content passed its own gates | full CI and one reviewer; two for everything else |
| 4 | Deploys from py4base (you gave py4kids such a standing yes) | each website release that passed is deployed without asking; the first one (step 7) waits for the owner |
| 5 | Governance files | D-007's mirroring rule is replaced in py4aio when step 6 merges; py4kids' `AGENTS.md` follows in steps 4 and 9 |

## 9. Risks

- **One release for all books:** a fault in shared code reaches every book. The website's run on the real site is the guard, and the builds kept for going back.
- **A shared feature is up to three PRs** (base, exporter pin, bundles). Most fixes of pages and runner need one, because site and base live together.
- **A change of site code is the expensive case:** both preview suites before the release. That is what runs today in one repository.
- **The website's run is long:** the real site with six books. Measured in step 7.
- **Bundles are public downloads.** They hold what the site shows, including what its pages need to check answers, as today.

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

### v7: one website
The owner preferred one website. What the reviews of v3 to v5 found on the guard, scope and caches, old sources in tests, history scan, deployment and retirement is kept. Redirects, moved books, the transfer of progress, the second address and the overlap are gone.

### The py4kids session on v7: APPROVE with eight findings, all `[FIXED]` in v8
Must fix: code changes need both books' suites on that commit; a search index for each book. Should fix: changed revisions shown; base commit recorded and newer exporters refused; the comparison from one content folder; no path or secret in py4base; one place deploys; questions 3 and 4 asked separately.
