# Plan aio-005 — The runner: scientific packages, plots and data files; runnable aio code

**Status:** content gate CLOSED (2026-12-31); full gate run green (2026-12-31). Plan gate CLOSED on v6 (2026-12-30; [codex] APPROVE, [opus] APPROVE WITH NITS). v2 folded round 1 (both REJECT); v3 folds round 2 ([opus] APPROVE WITH NITS, [codex] REJECT on one MUST).
**Spec:** design 019 v6 D1, D2, D11, and §3 row aio-005 (it replaces design 014's aio-003b).
**Repository:** py4kids (runner, site, export); the shared `tools/aio/` part is mirrored to py4aio.
**Autopilot** per AGENTS.md. **Depends on:** aio-004 (the shipping inventory). Rebase on runner-001 (stop signal), which edits `runner/src/worker.ts`.

## Goal

A student opens an aio lesson, presses Run on a numpy, pandas, scikit-learn or matplotlib block, and sees its output and plots, online or offline.
Blocks that need torch, torchvision, gensim or seaborn stay read-only and say why. Practice items whose code can run get an editor and Run, and keep their self-check until aio-006.
The Python books download nothing new and behave as before.

**Measured** (Node, local disk, core + load + import): numpy 2.3 s; with pandas 4.5 s; with scikit-learn 5.8 s; with matplotlib 4.2 s; all five 9.3 s and 188 MB of heap. Three such workers fit a desktop, not every phone (Phase B).

## Phase A — packages in the build

- `runner/packages.json`: the five names and the import names each provides. `runner/scripts/packages.ts` closes them over `pyodide-lock.json`, downloads each file once from jsDelivr's `pyodide/v<pin>/full/`,
  verifies the lock's sha256 (a mismatch fails the build), and caches in the git-ignored `build/pyodide-packages/<pin>/`. A complete cache needs no network; an incomplete one without a network fails with a message naming the files and the command that fills it.
- They are copied to `runner/dist/pyodide-packages/<pin>/`, with a **rewritten lockfile** there: `pyodide-lock.json` with every one of our files' `file_name` set to its absolute path `/pyodide-packages/<pin>/<file>`, and every other package removed.
  `loadPyodide({indexURL: '/pyodide/<pin>/', lockFileURL: '/pyodide-packages/<pin>/lock-<hash>.json'})` then loads the core from the one folder and wheels from the other.
  Probed 2026-12-30 in Chromium, in a worker, under the runner's own CSP: numpy and matplotlib load from the second folder, and a wrong sha256 is refused by the browser's integrity check. (Node does not enforce it, so that test is a browser test.)
  The lockfile's name carries its content hash (a build constant of the worker), and it is listed in every set, so a cached book always has the lockfile that matches its wheels.
  A worker with an empty set is booted exactly as today, with the core's own lockfile. `deploy/release.mjs` `describeRunner` puts them in a new `packages` section: `{dir, cache, sets: {numpy: {files, bytes}, …}}`, in neither the shell nor `pyodide`. The 25 MiB check covers them.
- The site's release info gains each book's package bytes, so the download button states the true size.

## Phase B — envelope 4 and workers

- **Envelope 4** (versions 3 and 2 are still served).
  **Ruling (2026-12-31):** a version may be dropped only when no saved book can still hold its pages. A saved book is served from the site's cache first, so its pages and their scripts are those of the release that saved it until the book is opened again online, however many releases ago that was.
  Version 2 came with the first release that could save a book (`8d669409`, 2026-10-12), so version 1 never was in one. A request of any other version is answered with `version-mismatch`, never with silence.
  The same holds for the files at fixed addresses that an older page may fetch from a newer release: check files, `run.json`, `deck.json` and `mastery.json`. They may gain fields and kinds, but an older page must go on doing with them what it did; one that meets a check of a kind it does not know still runs the program, and asks for a reload to check it.
  The JSON schemas, the hand-written validators and their agreement test change together. The site client sends 4. New, all optional:
  - on `run`, `reset`, `ping`: `packages` (closed names, sorted, unique);
  - on `run`: `cwd` (a relative path, no dot segments), `echo`, `figures: false`, and `cases` (exclusive with `case`);
  - on `result`: `images: {png: base64, width, height}[]` and `ran`;
  - replies `case-result`, `boot-progress {loaded, total}` and `boot-failed {reason: 'packages' | 'python'}`.
- **Slow and failed boots.** While packages load, `boot-progress` is sent when the loaded byte count grows (at most every 0.5 s), never as a bare heartbeat, and the client replaces its fixed 60 s limit by a 60 s *stall* limit for requests with packages, so a slow connection (45 MB at 5 Mbit/s is over a minute) still succeeds.
  A failed boot answers `ping`, `reset` and `run` with `boot-failed` at once; today it is only logged and the page waits out its timeout.
  For packages the page says: "The Python packages for this book aren't on this device. Connect once, or download the book again."
- **Loading.** `boot` carries the package list. The worker boots with the rewritten lockfile, calls `loadPackage(names, {checkIntegrity: true, errorCallback})` (which reports a failed fetch only through the callback, so the worker then checks `loadedPackages`), imports each package's listed modules, sets `MPLBACKEND=Agg`, then seals. Nothing is fetched after the seal.
- **Choosing a worker.** A `PyWorker` has its set. A request takes the spare if the spare holds a superset; otherwise the spare is retired and one is booted for the union of the sets this page has asked for. At most three workers, as now; at most two when the union holds scikit-learn or pandas.
  **Prewarm:** the site puts the page's set in the runner iframe's URL (validated against the closed names), so an aio page boots the right spare first; without it, today's behaviour.
  A lesson session boots with the lesson's whole set, which the site sends as the union of its blocks'. A reset keeps it.
  An empty set boots exactly today's worker.
- **Undeclared package.** `ModuleNotFoundError` for one of the five gains one line: "This exercise does not provide pandas."
- **Images.** After a run, the harness saves each open figure as PNG (at most 6, 1600 px on the longer side, 4 MB in all; the rest are counted in a note), then closes it. `plt.show()` is a no-op. A figure left open by an earlier block is not shown again.
- **`echo: true`** (aio lesson runs): a trailing expression is shown as its `repr`, as a notebook shows it.
- **`figures: false`** (silent prelude replays): figures are closed without being rendered. Rendering otherwise counts against the budget, and Stop during it returns `interrupted`.
- **`cwd` and the book's layout.** Files are mounted at book-root-relative paths (`units/<unit>/practice/data/beans.csv`), and `cwd` is the notebook's own folder (`units/<unit>`, `…/lessons` or `…/practice`), set per lesson part and per item.
  With a `cwd`, the harness sets `AIO_BOOK_ROOT` to the session root and mounts empty `syllabus.md` and `curriculum/` markers there, which the lessons' book-root search looks for; the variable is restored afterwards.
- **Practice Run reuses its worker.** A package item's Run goes to one kept worker, through the same resets as between cases, so a second Run does not wait for a boot. After a timeout or Stop it is replaced.
  A package item's Check uses the same kept worker, and it counts toward the worker limit: when a slot is needed it is retired first.
- **One worker per Check** (design 019 D11): the harness gains `run_cases`, taking a list of cases, with the per-case resets D11 lists. 
  - Request: a `run` with `check: {kind: 'cases'}` and `cases: RunCase[]` (envelope 4), and a budget per case.
  - Replies: `case-result {id, index, …}` per case, which do not settle the request, then one terminal `result` with `status` and `ran: n`. The client keeps the request pending until the terminal reply and passes each `case-result` to an `onCase` callback.
  - The harness takes a callback, bound before the seal, that posts each case's outcome as it finishes; the page owns the timer, restarted per case. The client's overall limit grows with the number of cases. A crash ends the batch like a timeout, and cases after the end are "not run".
  - The first timeout ends the batch: `status: 'timeout'`, `ran` counting the cases that finished. Stop does the same with `interrupted`. Either way the worker is retired, and the earlier `case-result`s stand as shown, unscored after a Stop.
  - This plan ships and tests it through the envelope; aio-006 is its first caller on the site.

## Phase C — offline

- **New cache names.** The worker now deployed takes no lock and may clean up while this release waits. It deletes only names it parses (`shell-<hex>`, `pyodide-<dir>`), so this release names its caches `shell2-<release>`, `pyodide2-<dir>` and `packages2-<dir>`, which the old `parseCacheName` returns null for.
  The new worker still reads the old names in `lookup`, fills `pyodide2-` by copying from a matching `pyodide-` cache before using the network, and removes old names in its own cleanup. `deploy/release.mjs` writes the new names. Later releases keep the prefixes, since every worker from here on follows the lock.
  `book-*` caches and the record format keep their names.
- `offline.ts` gains the cache kind `packages2-<dir>`. `homeOf` puts a fetched wheel there; `lookup` serves it; `cleanupPlan` treats it like `pyodide`.
- `precache` gains `packages`, the book's sets, sent by the site only for a book that has any. Its confirmed record stores them (records without the field mean none).
- An installing worker completes the package files of the sets that confirmed records name, and no others.
  **Invariant: every installing, waiting or active worker holds the complete shell, Pyodide and package sets of every confirmed record.** A browser may activate a waiting worker by itself when the last tab closes, so nothing may depend on `prepare-activate` running.
  The first upgrade is the one exception: the release live before this plan cannot be changed, and may confirm a book after this release's last scan; that is safe because this release then serves the book from the old release's caches, which cleanup keeps until this release's own files are complete, as the next visit online makes them.
  - *Install:* after completing the sets, the worker re-reads the records and repeats until none is new; if it cannot finish, the install fails and the old release stays.
  - *Download:* `precache` completes the files for the active worker, then asks any installing or waiting worker to complete its own, and only then writes the record. If the other worker cannot finish, the download reports failure and nothing is confirmed. Progress counts both.
  - **One lock.** The final record scan of an install, the "is another worker installing or waiting?" check plus the record write of a download, and cleanup each run under one exclusive Web Lock (`navigator.locks`, shared by every worker of the origin).
    If the install's scan comes first, the download then sees that worker (it is `registration.installing` from its start) and has it complete the book's files before writing. If the write comes first, the scan sees the record. There is no third order.
    The long downloads run outside the lock; after the other worker reports completion the check is repeated under it.
  - **Cleanup does nothing while any worker is installing or waiting,** checked under the lock, so a finished waiting release never loses its caches.
    An install also takes and releases the lock **before its first cache write**. So a cleanup already running finishes before the install writes anything, and a later cleanup sees the installing worker and does nothing.
  - `prepare-activate` therefore only checks, well inside its 10 s step limit.
  - Cleanup is allowed only when the shell, Pyodide **and** every set a record names are complete in the current caches.
  An `aio-ml` download made before this release has no `packages` in its record; its page offers the download again, and a Run offline gives the `boot-failed` message.

## Phase D — runnable classification and data

- `tools/aio/site_export.py`: a block is runnable unless its notebook, up to and including it, imports a package outside the five and the standard library, launches a process, or reads a file outside the shipping inventory. An item uses the same rule over its statement **and** its solution.
- **The hash-only opener** (design 019 D5) lands here in its first form: `solution_facts(row)` is the one function that reads an unselected solution, and it returns `{runnable: bool, packages: [...]}`.
  Everything else, paths, unsupported package names, parse errors and tracebacks included, is replaced by the item id and "solution not classifiable". The read-only reason a page shows comes from the statement's own imports, or is the general sentence.
  Sentinels planted in a Set B and a Set C solution (an import name, a file path, a syntax error, a comment) must appear in no bundle, projection, page, log or exception.
- A runnable block exports `needs_prelude: true` and `prelude` (every earlier runnable code block of its part, since notebook cells share state), `packages` and `files`.
- **One session per lesson part,** on the same worker. Parts reuse names (`X`, `y`, `rng`, `SEED`; 34 in F6), so a shared namespace would compute with another part's data.
  The harness already keeps a namespace and folder per session. `run.json` names a session per part, and `lesson-run.ts` tracks what has run per part; Reset clears them all. The Python books keep one session per lesson.
- **Files** come from the shipping inventory: every file it lists for the unit is mounted for that unit's runnable blocks and items. The list never comes from a solution.
- **Browser-verified** is a computed fact, not a hand mark: Phase F's two-runtime run writes `tools/aio/browser_runs.json` (block or item key, content hash, `ok` or the exception's class), and the exporter also requires `ok` there. CI fails on a missing or stale row in py4kids, which alone can regenerate it; in py4aio a stale row is reported, and the content change waits for the py4kids run before either PR merges.
  An item's row never carries more than `ok` or `failed`.
- Review pages stay read-only. Schema step (additive): `packages` on a block, item and entry, `cwd` and `session` on a lesson part, `cwd` on an item.
  Inventory files are copied into the bundle, listed in `entry.files`, and so reach the offline manifest. `run.json` and the self-check projection both carry `packages`, `cwd` and `files`.
- An item's `starter` becomes its whole program (given cells and slots, in order), so Run works. Its check stays `self-check`.
- Provenance paragraphs in lessons and the same-book link rewrite (deferred from aio-003) land here, as does the `## Task` requirement route for aio-dl.
- The read-only line now says what is missing: "This code needs PyTorch, which a browser can't run. Run it in Jupyter."

## Phase E — the site

- `lesson-run.ts`, `practice.ts` and `run-support.ts` pass packages and `cwd`, draw images on a `<canvas>` (the site's CSP allows only same-origin `img` sources) under the output, with `role="img"` and a label ("Plot 1 of 2 from your code"), and say "Loading numpy and pandas (first time only)…" while the set boots.
- The budget for a run with packages is 20 s; the Python books keep 5 s.

## Phase F — verification (named)

- **Compatibility:** the real clients of versions 2 and 3 against this runner (runs, Checks, Reset, Stop, offline messages); this site against an older runner gets `version-mismatch` and goes on in the highest version that both know; `envelope-version.spec.ts` covers versions 2, 3 and 4 and the answer to any other.
- **Unit:** package closure and a wrong hash (in a browser); worker choice (superset, union, retire, limits); offline plans; the classification rule, with a negative fixture for each clause; the harness's images, `cwd` and `run_cases` resets.
- **Contamination:** every runnable `aio-ml` solution of units 01 and 09 through `run_cases` in order, in reverse and alone gives the same observations.
- **Both runtimes:** a CI script runs every runnable lesson block and item solution under Node with the same Pyodide and wheels. It writes `browser_runs.json`.
  For lesson blocks it also compares stdout and image count with the notebook's stored output, and the differences are listed and reviewed in this plan.
- **Playwright:** a numpy block, C4 lesson 01 and C4 p05 (files found through the book root), C11's overview and a C11 lesson (the same file by two paths), part 1 then part 3 then part 1 of F6, an sklearn fit, a two-figure plot; a throttled first load that outlasts 60 s; a stalled one that ends at the limit; a refused package file giving the message at once; an undeclared package; a torch block's read-only line; Stop during package loading; network sealed after packages load; Run on a dependent block straight after Reset; a file-reading practice item; a batch with two good cases, then a timeout, and one stopped midway.
- **PWA:** download `aio-ml`, go offline, run a numpy block, an sklearn fit, a plot and a file-reading item; change the packages folder between releases, with a book downloaded while the new worker waits, then activate and go offline; the same, but closing every tab and reopening offline instead of activating; a download whose waiting worker cannot finish; the install scan before and after the record write, each forced with a test hook; cleanup requested while a worker waits, and cleanup already holding the lock when an install starts; the deployed release's worker, active, asked to clean up while this release waits, then every tab closed and the site reopened offline; upgrade a pre-aio-005 `aio-ml` download and go offline; download a Python book and assert that no wheel is fetched or cached.
- **Targets** (design D11), on this machine, warm: ten cases under 5 s for numpy and under 10 s for all five; a second practice Run under 2 s.
- **Regression:** the four Python books' bundles are byte-identical except the schema version and release stamps; their e2e suites pass unchanged.
- `scripts/ci-local.sh --all-books` green in py4kids, and in py4aio for the mirror. Then deploy, and check one block live.

## Out of scope

- Cases and scoring (aio-006), Try-its (aio-007). Any notebook change.
- **Verification-phase exemption:** none claimed; Phase F is the named phase.

## Plan Review

### Round 1 (d5d26b6d, v1)
**[codex] gpt-6.3-astra: REJECT.**
1. `[FIXED]` BLOCKER: `packageBaseUrl` does not exist. → a rewritten lockfile, probed in Chromium.
2. `[FIXED]` MUST: offline upgrade can lose wheels. → Phase C reconciles before activation; cleanup gated.
3. `[FIXED]` MUST: preludes and data incompletely wired. → Phase D.
4. `[FIXED]` MUST: streamed Check contract. → Phase B.
5. `[FIXED]` MUST: solution boundary. → `solution_facts` and sentinels.
6. `[FIXED]` SHOULD: compatibility directions, CSP for images, offline numpy and sklearn. → Phases E, F.

**[opus] Opus 5.6: REJECT** ("I expect to approve once they are folded").
1. `[FIXED]` MUST: package base. → the rewritten lockfile, a public option; `loadedPackages` checked.
2. `[FIXED]` MUST: one session across parts. → a session per part.
3. `[FIXED]` MUST: `cwd` and mounting. → book-root layout, `cwd` per part and item, `AIO_BOOK_ROOT` and markers.
4. `[FIXED]` MUST: source of an item's files. → the inventory only.
5. `[FIXED]` MUST: streamed cases unspecified. → Phase B.
6. `[FIXED]` MUST: first-load timeouts. → `boot-progress` and a stall limit.
7. `[FIXED]` MUST: failed boot unreported. → `boot-failed`.
8. `[FIXED]` prewarm. 9. `[FIXED]` cleanup and totals. 10. `[FIXED]` practice Run reuse. 11. `[FIXED]` silent replays. 12. `[FIXED]` output comparison and `echo`. 13. `[FIXED]` computed `browser_runs.json`. (all SHOULD)
14 to 18. `[FIXED]` NIT.

### Round 2 (6d2765fd, v2)
**[codex] gpt-6.3-astra: REJECT.** Round-1 items closed.
1. `[FIXED]` MUST: a waiting worker can activate by itself. → the Phase C invariant.
2. `[FIXED]` NIT: heartbeats defeat the stall limit. → progress only on bytes.

**[opus] Opus 5.6: APPROVE WITH NITS.** Round-1 items closed.
1. `[FIXED]` lockfile name and caching. 2. `[FIXED]` completion inside the handshake. 3. `[FIXED]` kept worker and the limit. 4. `[FIXED]` who regenerates `browser_runs.json`. 5. noted: matplotlib objects under `echo` are judged in Phase F's output comparison.

### Round 3 (0ce583a7, v3)
**[codex] gpt-6.3-astra: REJECT.** MUST `[FIXED]`: the confirmation race and the cleanup race. → one Web Lock; cleanup waits; both interleavings tested.

### Round 4 (85d786ba, v4)
**[codex] gpt-6.3-astra: REJECT.** Confirmation race closed. MUST `[FIXED]`: a cleanup already running could delete a new install's files. → the install takes the lock before its first write; tested.

### Round 5 (e731055a, v5)
**[codex] gpt-6.3-astra: REJECT.** New-to-new race closed. MUST `[FIXED]`: the deployed worker's lock-free cleanup on the first upgrade. → new cache prefixes it cannot parse; regression test.

### Round 6 (31fa996b, v6): CONSENSUS
**[codex] gpt-6.3-astra: APPROVE.**

## Content Review

`[codex]` is gpt-6.1-terra, `[opus]` is Opus 5.6. Five review steps before the last one carry the letters A to E; the numbered round 2 below is the second round on the offline fix.

**A, the whole branch** (`a2aea528`): `[codex]` REJECT in three areas, `[opus]` APPROVE WITH NITS. All `[FIXED]`, or settled by a stated decision that `[codex]` accepted in B:
a busy kept worker could be retired for a lesson's Run; lists such as `numpy.__all__` stayed changed between cases; the first upgrade, missing Web Locks, dropped package sets and a slow `ready` answer in the offline files; a stale record written by the page; Reset missed the sessions of an aio lesson's parts; a hidden solution's text could reach an error message; the browser run had no time limit, guessable digests, and wrote its report in `--check`.
**B** (`00bb01e4`): `[codex]` REJECT on two SHOULD, `[opus]` APPROVE WITH NITS. `[FIXED]`: a waiting worker says itself that it can be asked whether it is ready; `--check` writes its report only when asked to; a browser test that the new import messages broke.
**C** (`5607b38a`): `[codex]` REJECT on the wording of `--check`. `[FIXED]`: it says exactly what it leaves alone.
**D** (`f3c53f9b`): `[codex]` APPROVE. `[opus]` read the commits since B in the next step and had no finding.
**E, round 1 on the offline fix** (`3f953c2d`): `[codex]` REJECT, `[opus]` APPROVE WITH NITS. `[FIXED]`: a partly stored older shell could be served; a download in the half-updated state gave a wrong advice for ever, and now finishes the update or says to close every tab; an old runner page was counted as current; Stop during the switch to version 3; tests that could not tell the shells apart; `deploy/` in the browser run's scope.

**Round 2, on `d379e264`** (2026-12-30): `[codex]` REJECT, `[opus]` APPROVE WITH NITS.
1. `[WONTFIX]` `[codex]` MUST: taking over the waiting runner can interrupt another download in the same tab. → Shown not to happen, by tests with this release's and the deployed release's own workers (`site/test/offline-workers.test.ts`).
   The page takes over only when the site is already of the new release, and then the old runner refuses every download its pages ask for, so none runs.
   What can be cut off is a download that a page of the old release had begun before it was closed: finished books stay, and that one downloads again.
   One queue for all downloads was considered and left out: "Try again" after a stalled download would wait behind it.
2. `[WONTFIX]` `[codex]` MUST: a second tab can open between the count of the tabs and the takeover. → Shown harmless by a test: that tab's old runner page still gets its worker script, Python and packages, online and offline, and cleanup deletes nothing of its release until it closes.
   The count is already the last step before the takeover; the skip itself is done by the old release's page, which cannot be changed.
3. `[FIXED]` `[opus]` NIT: the runner gets 20 s to report its state, and "Reload this page" shows only when the runner is known to be of the site's release; otherwise the page asks to close every tab.
4. `[FIXED]` `[opus]` NIT: a browser test with a second tab: the sentence shows, the runner's update goes on waiting, and closing both tabs finishes it.
5. `[FIXED]` `[opus]` NIT: the lock test counts the waiting requests right before the install registers, and again after it has looked at the caches.

**Round 3, on `2c536031`** (2026-12-30): `[codex]` APPROVE: both points of round 2 closed on the evidence of the tests. `[opus]` APPROVE WITH NITS stands from round 2, its nits fixed. CONSENSUS.
Afterwards only the merge of runner-001 (reviewed in its own plan), the refreshed rows of the browser run, one pinned slide count and this plan changed.

**Last delta, on `87014b97`** (2026-12-31): the runner serves version 2 again, for books saved between 2026-10-12 and 2026-12-08; Run works with a check file of a later kind; a Stop during the switch is remembered.
`[codex]` REJECT, both `[FIXED]`: Run took the folder from a check file only together with packages; the browser test did not show that an unknown kind records nothing (now for a program and a typed answer).
Then `[codex]` APPROVE (`2ae59567`), `[opus]` APPROVE WITH NITS. Its nit `[FIXED]`: a reload can show the same cached page, so the sentence for an unknown kind names what helps: accept the update, or close every tab. CONSENSUS.

## Post-Execution Report

**Shipped** (2026-12-31):
- **A, B.** The runner serves numpy, pandas, scipy, scikit-learn and matplotlib from its own origin, speaks envelope 4 (and 3), draws plots, mounts data files and runs a Check's cases in one worker.
- **C.** A downloaded book holds its packages, and stays whole across releases, the first upgrade and an update cut off halfway included.
- **D, E.** 514 lesson blocks and 245 practice items of the two aio books run on their pages, each proven in the browser's own Python; the rest say what is missing.
- **F.** Verified as listed under "Results on the final code".

**Full CI:** `scripts/ci-local.sh --all-books` at `907dae57` (main `d1bcab09` merged, py4aio `488a919f` mirrored): **ALL GREEN**.
Python tests 7,474 passed (2 skipped) and 82 passed; site vitest 847 and runner vitest 109; Playwright 477, offline 38, test-hooks build 10, reference solvers 5.
The nine tests that the offline suite skips are those of the test-hooks build, which ran after it.
A first run, at `ebaeb20f`, stopped at step 2: `site-check` took its own `findings.json` of an earlier run for a file of the bundle. Fixed in `907dae57`.

**Run by hand on the same commit, because the CI does not include them:** `scripts/browser-runs.sh --check` (759 of 767 run, 31 solutions show no contamination, no row changed) and `test_site_runnable.py` (51 passed).
aio content was taken out of this CI by plan ci-003; whether these checks may join it is the user's decision. Until then they are run by hand before each merge that touches the runner, the aio books or their tools.

**Not done when this was merged:** the deployment and the check of one block live.
Cases and scoring for these items are aio-006, Try-its aio-007.

**Results on the final code** (`e1c2021f`: py4aio `488a919f` mirrored, runner-001 merged; one worker, no browser test retried; the browser run just before runner-001 was merged):

| Suite | Result |
|---|---|
| Runner vitest; site vitest | 100 passed; 835 passed, after one pinned slide count followed the errata |
| `tests/test_site_*`, `test_ci_*`, `test_runner_*`, `test_aio_mirror.py` (without the slow ones) | 875 passed |
| `test_site_export.py`, `test_site_outputs.py`, `test_site_runnable.py` | 133 passed |
| Offline suites; the same on the test-hooks build | 38 passed; 10 passed |
| `aio-runs`, `packages`, `runner`, `runner-unisolated`, `isolation`, `envelope-version`, `headers`, `aio` | 77 passed |
| `scripts/browser-runs.sh --write` | 759 of 767 run; 31 solutions show no contamination |
| `tools.aio_mirror` against `488a919f` | 1,618 files equal |

The Python books' suites, the reference solvers and Lighthouse last ran on `3f953c2d` (below); the full CI above ran them on the final code.

**Phases A and B: deviations** (confirmed by the coordinator, 2026-12-30):
1. The worker checks each package file's SHA-256 itself, over the bytes it streams, instead of leaving it to `fetch`: a browser hands over a response with an `integrity` value only once it is complete, which rules out byte progress.
   `checkIntegrity: true` stays set, and a browser test proves that one changed byte is refused.
2. A single `case` check with packages takes a fresh worker (design 019 D11, `isolate: true`).
3. Stop answers at once during a boot only for a request with packages.
4. "This exercise does not provide …" appears only when the request carries `packages`, even an empty list.
5. Case checks return no images; images are cropped to their content; the note about plots not shown goes to stderr.
6. When the union of a page's sets cannot load, the runner tries once more with the request's own set.
7. The resets also cover `builtins`, `math`, `random`, the recursion limit and scikit-learn's configuration.
8. A failed boot is answered with `boot-failed` to every version-4 request, the Python books' included.
9. The first six commits carry a second trailer line, dropped since.

**Phase C: decisions beyond the text** (confirmed by the coordinator, 2026-12-30):
1. The site's own worker keeps the same rules for its shell.
2. A release that waits while an older one confirms a book it knows nothing of reports itself as still installing, completes its files in the background, and only then takes part in the handshake. A worker of an older release (a rollback) is let through, because its answer to `release` does not name `ready`; one that is only slow is not ready yet.
3. Cleanup copies a matching old Pyodide to its new name before it deletes the old cache.
4. An install skips a package that its release no longer serves; cleanup keeps every package cache while a record names such a package.
5. Records that cannot be read make an install fail and a cleanup do nothing.
6. A package file whose hash does not match is fetched once more, past the cache.
7. The download's ten-minute limit counts from its last progress.

**Phase D: what runs** (rows of `tools/aio/browser_runs.json`, 2026-12-31, on the books of py4aio `488a919f`). The items that the rule passes are exactly the parity audit's `code` items.

| | Candidates | Run in the browser |
|---|---|---|
| `aio-ml` lesson blocks | 507 | 502 |
| `aio-ml` items | 241 | 238 |
| `aio-dl` lesson blocks | 12 | 12 |
| `aio-dl` items | 7 | 7 |

**Read-only although they import nothing missing:** seven in C12 and one in F1.
Two lesson blocks fail because `np.bincount` refuses the `int64` array they pass where the browser's integers have 32 bits (`04-decision-trees/1bef66a4`, `06-kmeans-and-model-comparison/2b294a4c`); three more need what those define (`04-decision-trees/810f7fae`, `b3ccf394`, `06-kmeans-and-model-comparison/5908c51d`).
Items p13 and p30 fail too; an item's row says no more than that.
Item p11 of F1 ran before the errata of aio-009 and does not since, for the same reason, in the solution's own check: what the item asks of a student would run.

**Output that differs from the stored one:** 56 of the 502 `aio-ml` blocks, none of the 12 in `aio-dl`. The number of plots is the same everywhere. None changes what a lesson says, except where noted:
- **Last digits** (35): residuals near 1e-15 and seventeenth digits, by unit C12 (1), C8 (1), C9 (2), F4 (2), F5 (7), F6 (22).
  In `F6/02-spectral-decomposition/dd910211` the "raw eigenvector gap" is 1.89 stored and 3e-16 here: here the two routes choose the same signs, so the block no longer shows the sign flip that it is there to show. aio-009 added a sentence to the lesson, not a fixed example.
- **Library versions** (11): the overviews print them (numpy 2.0.2, pandas 2.2.3, scikit-learn 1.6.1 and matplotlib 3.8.4 here).
- **`int32` for `int64`** (4): `F1/01-arrays-and-indexing/43d92e38`, `C4/03-pipelines-and-validation/03pipelinesa-c23`, `C11/01-the-contract/01contract-c27`, `C11/02-metric-driven-iteration/02metric-c03`.
- **`object` for `str`** as a pandas text dtype (3): `C4/01-pandas-and-data-loading/01pandasandd-c03`, `C4/01-pandas-and-data-loading/01pandasandd-c06`, `C11/01-the-contract/01contract-c09`.
- **A real array for a complex one** (1): `F6/01-eigenvalues-and-eigenvectors/ae2a32ce`.
- **Timings** (2): `F1/01-arrays-and-indexing/b6014f56`, `F4/02-multiplication-and-gram-matrices/3b745faf`.

**Contamination** (design 019 D11): the 31 runnable solutions of units 01 and 09 give the same observations through `run_cases` in order, in reverse and alone, and again after all the others.
`runner/scripts/browser-runs.ts` repeats this check on every run.

**Phases D and E: decisions beyond the text**
1. Multiple-choice, proof and prose items get no Run, whatever their code: there is no program to run. They no longer say that their code cannot run.
2. A read-only block or item exports `needs`: what its own shipped text imports. An item whose reason lies in its solution gets the general sentence.
3. A row's digest for an item covers every cell of both notebooks, as the audit's published fingerprint does, so that a short solution cannot be guessed from it.
4. Where the runner is absent (py4aio), the exporter makes nothing runnable and reads no solution.
5. aio-dl's opening provenance paragraph goes, but its links to the units it builds on stay, as "Before you start".
6. The leak guard compares maths in the dollar form on both sides; otherwise a hidden sentence with maths could have passed.
7. A `## Task` with multiple-choice options keeps the generic checklist line.
8. Standard error from a program that finished is labelled "Warnings" on aio pages.
9. A page's first Run shows a bar and the seconds, and Stop ends the wait at once while Python goes on loading.
10. C4 lesson 01 looks upwards for the book's root, which the audit's resolver does not follow; `site_runnable.py` resolves it, not the shared audit.
11. A runnable item's mounted data files enter its check revision, so that revision changes for the runnable items of the two units with data files (C4 and C11).
12. `ci-local.sh` runs neither `scripts/browser-runs.sh --check` nor `tools/aio/tests/test_site_runnable.py`: aio content left this repository's gate with plan ci-003.
    Both are run by hand before every merge that touches the runner, the aio books or their tools; `python -m tools.ci_scope --browser-runs` says whether a branch does.
    The gate still notices results that are out of date: `site-check` fails on a missing or stale row of `browser_runs.json`.
13. The job files and reports of that run lie in each book's own `build/browser-runs/`, since they hold solutions.
14. Downloads and cleanup refuse to run in a browser without Web Locks.
15. With pandas or scikit-learn the spare worker starts after the first result, not beside it.
16. The two origins' workers are activated and completed separately, so a device cut off during an update can hold the new pages beside the old runner. Found by the browser test of the first upgrade: the earlier tests looked at each origin alone.
    The page then speaks the highest version that both know, for the release before this one version 3, which is all that a Python book asks; package code is refused, and the page says how to finish the update.
    A new runner shell that is only begun does not take the place of the old whole one offline.
    A download then has the waiting runner take over when this is the only tab; otherwise the page asks to close every tab.

**Latency** (design 019 D11; `site/e2e/packages.spec.ts` in Chromium, warm, 2026-12-31, on the final code):

| | Target | numpy | All five packages |
|---|---|---|---|
| Boot | none | 2.3 s | 10.4 s |
| Ten cases | under 5 s; under 10 s for all five | 0.08 s | 0.37 s |
| Second practice Run | under 2 s | 0.01 s | 0.16 s |

On 2026-12-30, with the machine under load, the boots took 4.2 s and 17.0 s; the targets held then too.

**The Python books' browser suites** (2026-12-30, before the review's fixes): 262 tests in the `site` and `site-sw` projects passed, as did Lighthouse (4) and the offline suites (34 passed, then 10 of 10 on the test-hooks build).
After the merge of main (`3f953c2d`), with one worker: 356 tests of the Python books, the reference solvers (`e2e:solvers`, 314 solvers and 1,682 cases), Lighthouse (4) and every offline suite (36, and 10 on the test-hooks build) passed.
Of these suites' specs the plan changed only the ones about its own subject: the envelope version, the cache names, and the aio books.

**The Python books' bundles** against the merge base (`2187c82d`): the same files in all four, byte-identical except `schema_version` and `release.content_hash`.
