# Design 020 — Full separation behind one website

**Status:** v11, one website. Design review CLOSED (2026-12-31); **approved by the owner the same day**, with the proposals of section 8. The first deploy from py4base and the hosting credential still wait for the owner.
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

**D1. Book repositories use the base as a git submodule `base/`,** pinned to a commit that carries a final tag of the canonical base repository, on its main branch or on a `release/` branch (for an urgent fix from an older version). An rc is allowed only on a branch under test. Exporter, checks, runner and site import each other by relative path and the TypeScript runs uncompiled, so they form one tree. Its address in `.gitmodules` is relative; one setup script handles clones of local checkouts and new worktrees and fails clearly when `base/` is empty.

**D2. Two kinds of version in py4base that never mix.** *Base versions* (`vX.Y.Z`) are code; book repositories pin them. *Website releases* (`site-YYYY-MM-DD.N`) are a commit of `books.lock`; they make no new base version. So there is no circle: code, then bundles, then the website.

**D3. No forked pages.** A feature that one side uses inside shared pages or the runner stays in the base behind a flag of the book's registry entry. `judge.py` and `acsl.py` stay in the base too.

**D4. `tools/aio/` becomes `aio_tools/` and goes to py4aio.** `case_program.py` moves to `runner/py/` in the base, because the runner imports it. The exporter calls an exporter named by the book's content model. A book that declares runnable code without a runner at hand is an error, not a read-only book.

**D5. Internal names keep the word `py4kids`** (storage, databases, schema and hash prefixes): they enter saved progress and revisions.

**D6. The base starts from py4kids,** whose shared code is the newer one, with its filtered history.

## 3. The bundle: what a book repository publishes

One archive for each book, attached to a GitHub release `bundles-YYYY-MM-DD.N`. It holds everything of the book that the site build and its tests read:

| Part | Purpose |
|---|---|
| `content/<book>/`, variant texts | what the exporter writes. It has passed the leak scan. It holds a little more than the pages show, such as checks that a page withholds; all of it is in the public repositories already |
| `book.json` | registry fields, place in the order of books, packages that its code needs, slide limits and allowed exceptions |
| `ids.json`, `retired.json` | item keys; keys given up on purpose and what replaces them |
| `manifest.json` | book id, repository, commit, base version and commit of the exporter, schema version, tag of its PDF release or "none", content hash, SHA-256 of every file, the run record |

**The run record.** A trusted script of the book repository makes it, not a person and not a log reader. It starts from a clean checkout of a commit on `main`, notes repository, commit, base commit and command, runs the full CI, notes the result of each required stage, exports, and ties the record to the hash of what it exported. A missing stage, a skip that is not on the allowed list, or a tree that changed on the way: no release.
CI runs on this machine, so the record states what was run and does not prove it. The export can be repeated, and is (rule 6).
A published release is never changed. py4base keeps a copy of each archive that was ever live.

**`books.lock`** in py4base is the exact list of books on the site. For each: repository, release, commit, SHA-256 of the archive. A change is accepted only if
1. checksum, file hashes and content hash are right, and the archive holds only the expected folder: no other book, no absolute path, no `..`, no link, no file twice;
2. book id, repository, release, commit, base commit and run record agree everywhere they stand, and the repository is the one entitled to that book;
3. the commit is on the book repository's `main` (asked from GitHub), and **it descends from the commit that is live now**. Anything else is a declared rollback to an archive that was live before, with its reason in the pull request;
4. no key that was ever live is missing unless `retired.json` names it. Changed check revisions are listed for each book, and the pull request says that they are meant, because they reset a student's result for that item. After a rollback the keys that it took away stay excused for that book until a newer release of it is live;
5. the schema is one that the site reads (section 4), and the exporter's base is not newer than the site code;
6. for each line that changed, the book is exported again from the named commit, before the merge, and gives the same bytes, apart from the listed clock outputs.

The rules, the list of entitled repositories and the scripts are read from py4base's `main`, never from the pull request.

**A book changes its repository** by a declared transfer. The two repositories share no history, so rule 3 cannot hold for that one step.
- A first pull request of its own, with two reviewers, puts the transfer on `main`: book ids, old and new repository, the archives that are live, and the commit of the new repository that comes first.
- For the next change of exactly these books the transfer replaces rule 3's descent, and that commit becomes the new starting point. Rule 4 holds across the two repositories.
- Archives that were live before stay allowed for a declared rollback, whoever is entitled now.

**The first release** has nothing live before it. Its baseline for rules 3 and 4 is the commit of the last build that py4kids deployed, with its keys and retired keys.

## 4. Bundles of different exporter versions on one site

- The bundle schema has its own version. Today both sides accept exactly one version; step 1 makes the site read every bundle of its major version. A later minor version only adds optional fields; a missing one means the older behavior, written down for each field.
- Base CI keeps a bundle of each supported minor version, builds them together, and grades known right and wrong answers on them: old checks must give old results.
- A new major version: the site goes on reading the old one until every book has **two** releases in the new one that were live. So each book can always go back alone to something that the site still reads.
- Runner messages 2 to 5 stay: saved books speak them.

## 5. Tests

| | py4base, for a base version | book repository | **every website release** |
|---|---|---|---|
| Python | mechanism tests on demo books | content tests of its books; `aio_tools` | the rules of section 3 |
| Books | demo book as sources, demo bundles | notebooks, judge, cases, variants, mutation verifiers, overlap scan, browser runs | the export repeated |
| Site | demo site: unit, browser, offline, hook builds | a local preview site of its own books: contract suite, its own browser tests | **the real site from the locked archives: contract suite, offline, build audit, and all browser tests of all books** (solvers, ACSL, AI specs), with the test code of each book's locked commit |

- **Test code.** When a page changes its structure, or a book goes back, its old tests may not fit the page. A release may then name a newer commit of the book repository for the test code alone; the pull request says so and the release records it. The shared test helpers are those of the py4base commit that is released.
- **One kind of website release.** What goes live is what was tested: the same code, the same archives, every book's own tests. No list of harmless changes is needed, and a change of site code cannot pass without the books' tests. That is what one repository runs today.
- Approval holds for exactly one py4base commit, one `books.lock` and the hashes of both production builds. Website releases go one at a time; if `main` moves, the run is repeated.
- Tests that need books of both repositories (the update of a saved Python book and a saved AI book in two tabs) belong to the website's run. Each mixed test gets its place by name in step 2.
- **No test is lost:** run and skipped are compared before and after, parametrised cases included, for each invocation. The numbers of runnable blocks, scored items, Try-its and cases are compared too. The test that no hidden solution's digest ships moves to py4aio's release.
- Three suites build old clients from old commits with `git archive`; those sources become fixtures with checksums, not newer commits.

**Silent failures to prevent first**
- Change scope and cache keys know `base`, `.gitmodules`, the registry, timings, `aio_tools/` and its records. Test: with a good cache in place, change each input alone, committed, uncommitted and untracked; the right stages run and the cached result is refused.
- Paths taken from a package's own place are decided one by one: the base, or the book repository.
- `base/` is clean and at its pin, checked with `git status` before the scope is decided.
- **The merge guard:** a thin trusted script in each repository, py4base included, holds the base's address, reads the pin from `origin/main` and runs that guard. No fallback to the branch's own. Guard rules in project data are read from main and united with the branch's: a pull request can add one, never drop one.
- **Its start.** py4aio has no trusted guard: a PR of its own brings the trusted mode, `retired_roots.py`, an empty list and a "main has no base yet" state that ends with the first pin. py4kids' guard first learns to read the retired list at two places; a later PR moves the list. Adoption, a pin move and the way back are tried through the real script on throwaway clones.

## 6. Website releases

- **Who:** the session that maintains the base. A book session asks by a pull request on its lines of `books.lock`.
- **Route:** PR; merge; the release run on the merged commit. If it fails, nothing is deployed, and `main` is put back before any other release. Then production build; runner, then site; live checks; tag `site-…`. Live checks request every address that a browser must load for offline use and expect a direct 200; a later 404 page or redirect file stays out of those lists.
- **What is live is recorded apart from `main`:** a file of the release tag names commit, `books.lock`, both build hashes. "Descends from the live commit" and "was live before" refer to it.
- **One book goes back:** a declared rollback of its line, by the same route. Keys added since are missing again; progress on them stays in the browser and shows again later. Revisions that change back are listed.
- **Everything goes back:** the last three pairs of builds, runner and site together, are kept and can be deployed at once. Afterwards `main` is brought to the state that is live before any other release.
- **A half-finished deploy:** the runner goes first and serves the old site's messages too. If the site fails, it is tried again, else the old runner is put back; live checks tell which pair is up.
- **Only py4base deploys.** Turning off a script on `main` does not stop an old checkout. In step 7 the credential is replaced. Today's lies in another project's environment file, so only the owner replaces and revokes it, after saying what else uses it; no session reads that file. The new one lies where only the release script reads it, named by the environment. Builds of pull requests never see it. The script refuses unless the checkout is py4base's `main`, clean, with a passed run for exactly that commit, and unless project name, origins, books and both release ids agree with a list on `main`. It also accepts a kept pair of builds. An old checkout's attempt is tried and must fail.
- **A release must not touch saved books that did not change.** Today one search index serves all books and is part of each book's offline list, and its order changes on every run. So any release makes readers load every saved book again.
  Each book gets its own index, in a fixed order. The search page merges them around a small index that belongs to no book and comes with the shared pages, because the search engine starts from its first index. Offline it takes the indexes of the saved books in the version that is saved.
  Tested: one book saved, each in turn; two saved in different versions; one index missing; an interrupted update; a rollback. Measured: no file of an unchanged book is fetched again; the shared pages are, as at every release. A plan of its own in step 1; a changed order of results is an intended difference.
- **PDF links** keep their own tag for each book. A book that has them today must have them in its bundle; the links are compared.

## 7. Steps

Students see one unchanged website throughout.

| # | Where | Step | Verification | Way back |
|---|---|---|---|---|
| 0 | py4kids | Comparison in two stages: bundles; then two sites built from the same content folder. Until step 1 the search index is compared by its entries, later by its bytes | old code twice: only listed noise; the script finds changes put in on purpose; file count against the host's limit | nothing changed |
| 1 | both | Prepare the shared code in small PRs: guard first; `aio_tools` in both repositories, and in the same PR the mirror check narrows to the two book folders; roots for code and books; scope and caches; the site builds from archives and reads a whole major version; the index for each book | bundles, ids, progress maps, check files, runner and site as before for six books, intended differences written down first; `--all-books` | revert a PR |
| 2 | py4kids | Demo books, contract suite, old sources as fixtures, tests sorted | mechanism tests pass in a clone without book folders and old history; no test lost | revert a PR |
| 3 | new | **Freeze** of shared code. py4base is created **private**; all versions, messages and fixtures scanned for secrets, student data, past-paper text and hidden sets; base CI; then public, tag 1.0.0-rc1 | the scans' record | delete it while it is private |
| 4 | py4kids, branch | Take `base/`, delete the copies; the AI books are still in | bundles of six books and the site as before | drop the branch |
| 5 | py4aio, branch | Take the same commit, delete the copies; bundles; preview site | on a throwaway branch with the books, ids, records and flags that py4kids has: bundles equal py4kids'. Then its current content by its own full CI | drop the branch |
| 6 | all | Tag 1.0.0 on the commit that both passed, merge 4 and 5, end of the freeze. **py4kids publishes the bundles of all six books** | the rules of section 3 | revert the two PRs |
| 7 | py4base | `books.lock`, release run, credential replaced, **first deploy from py4base** | its site equals the one that py4kids builds from the same content folder, apart from release fields; update of a book saved before; live checks; an old checkout cannot deploy | deploy py4kids' kept build with py4base's script and the new credential; tried before the owner revokes the old one |
| 8 | py4base | First the declared transfer of `aio-ml` and `aio-dl` to py4aio, in a PR of its own; then py4aio's first bundles, with new content | the release run; rule 4 across the two repositories; no file of the four other books is fetched again | the AI lines go back to py4kids' bundles |
| 9 | py4kids | After two quiet weeks: delete `aio-*`, `aio_tools` and the mirror check; retire both names | CI; guard; its four bundles are unchanged | none: retirement is permanent by design, so it waits |

**Time limit:** if 4 and 5 have not both passed two weeks after the freeze begins, the freeze ends, work goes on in py4kids, the base is brought up to date before a second attempt, and the owner hears why. An urgent fix of the live site during the freeze is made in py4kids as the smallest patch and in the base as a new rc.

**The AI copy in py4kids** takes no new content. Wrong answers that could mark a student wrong are corrected in both repositories until step 8. aio-011 and later merge in py4aio at any time and reach students with step 8. py4aio's AI tools and py4kids' shared code are the ones that count.

**Who:** the py4kids session: 0, sorting its tests in 2, 4, its bundles in 6, 9. The py4aio session: 1, the rest of 2, 3, 5, 6, 7, 8. Each reviews the other's pull requests to shared code.

## 8. For the owner

| # | Question | Proposed |
|---|---|---|
| 1 | One website, built and deployed from the shared repository | yes |
| 2 | That repository: `py4base`, public | yes, private until the scans are clean |
| 3 | Gate for a PR that only takes a small fix of the base (Z), or only moves a line of `books.lock` forward to a release whose content passed its own gates | full CI and one reviewer; two for everything else |
| 4 | Deploys from py4base (you gave py4kids such a standing yes) | each website release that passed is deployed without asking; the first one (step 7) waits for the owner |
| 5 | Governance files | D-007's mirroring rule is replaced in py4aio when step 6 merges; py4kids' `AGENTS.md` follows in steps 4 and 9 |
| 6 | The hosting credential at step 7: what else uses today's, and replacing it | by you, when step 7 comes |

## 9. Risks

- **One release for all books:** a fault in shared code reaches every book. The website's run on the real site is the guard, and the builds kept for going back.
- **A shared feature is up to three PRs** (base, exporter pin, bundles). Most fixes of pages and runner need one, as long as the structure that the books' tests read stays the same.
- **Every website release costs a full run** on the real site with six books, as every site change does today. Small content releases are collected, not made one by one.
- **Bundles are public downloads,** with the little more than the pages show that section 3 names.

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

### Round 4 (3eeb9a9, v8, the first review of one website)
- **[codex] gpt-6.3-astra: REJECT.** Six must-fix and six should-fix findings, all `[FIXED]` in v9.
- **[opus] Opus 5.6: REJECT.** Two must-fix, ten should-fix and five small findings, all `[FIXED]` in v9.
- Found by both: step 6 could not publish what step 7 needs; changes that passed as harmless; older bundles; records that name other work; old checkouts that can still deploy; one exact schema version. Instead of two kinds of release there is one: everything is tested on exactly what goes live.

### Round 5 (b7d02e8, v9)
- **[codex] gpt-6.3-astra: REJECT.** Ten of twelve closed; two `[FIXED]` in v10: the transfer of a book between repositories without common history; keys and schema after a rollback.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All of round 4 closed; the transfer, old tests in a rollback and three small points `[FIXED]` in v10.
- The py4kids session: no objection; its two notes on the credential are in v10.

### Round 6 (a277da6, v10)
- **[codex] gpt-6.3-astra: REJECT** for one clause, `[FIXED]` in v11: an old schema goes only after two live releases of every book in the new one. All else closed.

### Round 7 (194192a, v11): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** No remaining findings. [opus] Opus 5.6 had approved v9; its nits are in v10.
