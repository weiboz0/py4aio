# Plan aio-005 — The runner: scientific packages, plots and data files; runnable aio code

**Status:** plan gate CLOSED on v6 (2026-12-30; [codex] APPROVE, [opus] APPROVE WITH NITS). v2 folded round 1 (both REJECT); v3 folds round 2 ([opus] APPROVE WITH NITS, [codex] REJECT on one MUST).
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

- **Envelope 4** (N−1: version 3 is still served, version 2 no longer). The JSON schemas, the hand-written validators and their agreement test change together. The site client sends 4. New, all optional:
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

- **Compatibility:** a version-3 client against this runner (runs, cases, observations, offline messages); this site against a version-3 runner gets `version-mismatch` and asks for a reload; `envelope-version.spec.ts` updated for the retired version 2.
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

## Post-Execution Report
