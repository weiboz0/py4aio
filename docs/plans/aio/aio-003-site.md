# Plan aio-003 — The website: both aio books on the learning site (read-only code)

**Status: SHIPPED** (content gate consensus; post-execution report below).
**v3.2** (2026-12-05) folds the round-4 [fable] NITs. **Plan gate CLOSED (consensus).**
**v3.1** folded round 3 ([sol] REJECT: 1 MUST + 1 NIT; [fable] REJECT: 2 MUST + 3 NIT).
**v3** folded plan-review round 2:
- [sol] REJECT: 2 BLOCKER + 2 MUST.
- [fable] REJECT: 4 MUST + 4 NIT.

**v2** folded plan-review round 1:
- [self] APPROVE WITH NITS: 1 MUST + 2 NIT.
- [sol] REJECT: 1 BLOCKER + 5 MUST + 1 NIT.
- [fable] REJECT: 1 BLOCKER + 8 MUST + 4 NIT.

**v1** was the first draft.

**Design:** `docs/designs/014-aio-books.md` (v4.2) §2 D7 and the §4 roadmap row **aio-003**, as split by the author on 2026-12-05 (below).
**Precondition:** aio-001 (PR #172) and aio-002 (PR #173, `5ef4e797`) merged; `ci-local.sh --all-books` green on `main` with the reference corpus provisioned.
**Autopilot** per AGENTS.md.

This plan puts `aio-ml` and `aio-dl` on the learning website (design 012).
It **writes no new content**: its only change to aio files is the mechanical cell-id backfill of Phase B.

## The split (author decision, 2026-12-05)
Design 014 D7 assumed the site's runner "runs numpy, pandas, scikit-learn, scipy and matplotlib".
It does not: `runner/src/worker.ts:98-125` boots Pyodide, writes its harness and seals the network, and never calls `loadPackage` or micropip.
Making those packages run means self-hosting their wheels inside the offline cache and the 25 MiB per-file deploy limit, then loading them before `seal()`.
Asked how to handle this, the author chose **"Split it out"**:
- **aio-003 (this plan):** both books on the site with **every aio code block and item read-only** (`runnable: false`), each code block shown with its output.
  Set A answers are revealed after an attempt; Set A multiple-choice items are auto-checked; every other item is self-checked.
- **aio-003b (new roadmap row):**
  - runner package loading;
  - the per-block runnable classification of D7 ("a block whose cumulative namespace imports an unsupported package is `runnable: false`");
  - runnable practice items with assert-based checking (`check-asserts`);
  - downloadable data files.

Phase A records the split in design 014.

## Goal
`bash scripts/build-site.sh` exports and builds both aio books beside the four py4kids site books. A student can:
- read every unit's lessons as parts, in the reading view and in slides;
- see each lesson code block read-only with its output, including torch blocks and matplotlib figures;
- open in-lesson and review answers (the Student Edition's `<details>`/answer sections) behind a collapsed reveal;
- attempt a practice item: a Set A multiple-choice answer is checked, a Set A answer is shown after an attempt, and Set B/C items never show one;
- open a unit's review page, the notation page and the glossary;
- read and attempt a mock test (`r1-001`, one day; `r2-001`, two days).

**No Set B or Set C answer, no mock-test answer, solution or rubric, and no `answer_key`/`answer_tolerance`/`spec` reaches any bundle.**
The py4kids books' bundles are unchanged apart from the schema version.
`ci-local.sh --all-books` is green.

## Global constraints
- **The repo is PUBLIC; the bundle boundary is the aio Student Edition.**
  A bundle ships only what the aio Student Edition (`tools/aio/publish.py:67-72`, a released edition per aio-002's release rule) prints, plus the mock-test statements, which no student-family edition prints (`mocktests: False`) and which ship under design 014 D7 (v4.3) as released mock papers without their solutions. That covers:
  - lessons, unit overviews and review notebooks, **including their answer units**. These are `<details>` blocks, `ANSWER_HEADING` sections such as "Self-quiz answers", and `ANSWER_PARAGRAPH` paragraphs (`publish.py:97-108`). The Student Edition prints them in its answer appendix (`details: appendix`), so the site shows them behind a collapsed reveal, never inline;
  - practice statements;
  - Set A practice answers (`publication.yaml` `student_answers: {set: A}`, `publish.py:581-585`).

  For mock tests it ships only the student-facing statement text: the `test.md` body and front-matter `instructions`, `theory/*.md`, and the `problems/*.ipynb` statements.
  It never ships `solutions/**`, `rubric.md` or `data/**`, and from `manifest.yaml` only allow-listed fields (D.5).
- **`rubric.md` is never shipped.**
  D7 says mock tests show "the rubric", but `aio-ml/mocktests/r1-001/rubric.md` states the answers ("10 for C; 0 otherwise", "concludes σ=1/13").
  Each mock-test manifest problem row also carries `answer_key` and `answer_tolerance` (and an item-design `spec:`).
  The mock-test view therefore shows only each problem's points, and Phase A corrects D7.
- **The answer gate is one rule, read from config.**
  An aio practice item's answer, or answer hash, ships only when `publish.Publisher.selected(row)` is true, using the same selector and code as the Student Edition.
  An MC hash is an answer: a hash over five letters is trivially reversible. So an MC item outside Set A is self-checked with no hash.
- **Leak safety is structural first, scanned second.**
  - The adapter opens a hidden source (`*_solution.ipynb`, `mocktests/*/solutions/**`, `rubric.md`) only in two places:
    - the Set A answer path (D.4), behind `selected(row)`;
    - the leak guard (D.10), which reads them to scan for leaks.
  - Mock-test manifests are read through one allow-list function.
  - The D.10 scan backs this up, and H.3 has a negative test per route.
- **py4kids bundles unchanged.**
  - The schema becomes 2.0.0 (closed enums change, D7). Every new field is optional, and is emitted only for aio books.
  - `book.content_model` is optional, and absent means `py4kids`. py4kids exports omit it.
  - py4kids books emit no `parts`, `runnable`, `images`, `set`/`type`/`difficulty`/`points`/`day`, `review` or `mocktest`.
  - Phase H.4 diffs the four py4kids bundles against `main` after normalising only the version strings and the hash they move.
- **Isolation.**
  - The aio adapter lives in `tools/aio/`. `tools/export/bundle.py` reaches it by a `content_model` branch taken before any py4kids-only reader (`book_registry`, `entries()`, `_settings`/`publication_config`).
  - Export-time execution runs under `uv run --group aio`.
  - The group-free `pytest -q` stays group-free, and the aio tests live in `tools/aio/tests/`.
- **No content edits** beyond Phase B's ids. `../usaaio` is never written.
- **Dispatch** (AGENTS.md):
  - Phases C–F are tooling and site code, written by Opus subagents briefed with this plan and design D7. C and D are one subagent (they share the schema), E is a second, and F a third, run after C/D land.
  - Phases A, B, G and H run inline.

## Phases

### Phase A — design 014 amendment (inline)
Design 014 → **v4.3**, with a revision-history line citing this plan and the author's 2026-12-05 decision:
1. **§4:** the aio-003 row reads as this plan's Goal.
   A new **aio-003b** row covers runner package loading (self-hosted wheels, the offline cache, the 25 MiB check), the per-block runnable classification, runnable items with `check-asserts`, and data downloads.
   Its verification: a numpy block runs offline, a torch block stays read-only, an assert-checked Set A item passes and fails, and the size checks pass.
2. **D7 "Runnable vs. read-only code":** the runner loads no packages today. Until aio-003b, every aio block and item is `runnable: false`.
3. **D7 "Mock tests":** the view shows points per problem (grouped by day for a two-day test). `rubric.md`, `solutions/**`, and the manifest's `answer_key`/`answer_tolerance`/`spec` are never shipped, because they state the answers.
4. **D7 "Checking":**
   - In aio-003, a Set A MC item with an extractable letter key gets `check-answer`, and every other item gets `check-self`. `check-asserts` moves to aio-003b.
   - A read-only self-check item unlocks its answer on the checklist alone.
5. **D7 "Answer gating":** the guard is the aio adapter's structural rule plus its D.10 scan, not py4kids' `student_answer_sources` (which never sees an aio book).
   In-lesson and review answer units ship behind a reveal, as the Student Edition prints them in its appendix.

### Phase B — cell-id backfill (inline, scripted)
Bundle keys are `book/entry/notebook/cell_id` (`tools/export/ids.py:30`), and every exported cell needs a stable id.
All student notebooks are already `nbformat_minor: 5`, but **71** student-facing aio notebooks have cells without an `id`:

| Folder | aio-ml | aio-dl |
|---|---|---|
| `practice/` statements | 30 | 24 |
| `lessons/` | 7 | 6 |
| `review.ipynb` | 1 | 1 |
| `lesson.ipynb` | 1 | 1 |

1. A scratch script (not committed) gives each id-less cell `id = sha256("<book-relative path>\0<cell index>")[:8]`, re-drawing on a collision within the notebook.
   It keeps existing ids.
   It touches only `units/*/{lesson,review}.ipynb`, `units/*/lessons/*.ipynb`, `units/*/practice/p*.ipynb` (never `*_solution.ipynb`) and `mocktests/*/problems/*.ipynb`.
2. **Proof the change is mechanical:** a check script compares each touched notebook with its `main` version after deleting `id` keys; they are equal.
   The report records the file count (71) and the check's output.
3. The aio notebook execution and hygiene checks pass unchanged, in the Phase H `--all-books` run.

### Phase C — bundle schema 2.0.0 (Opus subagent, with D)
`SCHEMA_VERSION` → `2.0.0` in:
- `tools/export/__init__.py:7`;
- the schema `$id` and its two `const`s;
- `site/src/lib/bundle.ts:19` `SCHEMA_ID`;
- the `'1.1.0'` literals in `types.ts`/`check-model.ts`.

Schema changes, each with a test (H.1):
1. **Entry ids:**
   - `$defs.entry_id` becomes `anyOf` four patterns:
     - the existing py4kids pattern;
     - the aio-ml unit `^[0-9]{2}-[A-Z][0-9]+(-[a-z0-9]+)+$`;
     - the aio-dl unit `^B2-0[0-9]{2}(-[a-z0-9]+)+$`;
     - a mock test `^r[0-9]+-[0-9]{3}$` (the registry's `_MOCKTEST_ID`, `tools/aio/books.py:724`).
   - **`book.entries[].file`'s own pattern** (`bundle.schema.json:1005`) is widened to match (`entries/<entry_id>.json`).
   - Every real aio unit and mock-test folder is accepted. `unit-01-x` is still accepted. `r1-01`, `b2-019-x` and `entries/r1-01.json` are rejected.
2. **Kinds:**
   - `entry_kind` gains `mocktest`.
   - `item.kind` gains `practice` (an aio unit practice item) and `mocktest`.
   - `book.json` `book` gains an **optional** `content_model` (`py4kids` | `aio`), emitted only for aio.
3. **The reveal rule** (`bundle.schema.json:733-757`, which today requires `after-attempt` items to be odd-numbered `unit` items) becomes per kind:
   - `unit`: unchanged (odd number);
   - `practice`: allowed only with `set: A`;
   - `challenge`/`checkpoint`/`project`: unchanged;
   - `mocktest`: forbidden.

   `answer_md` stays required with `after-attempt`. An `answer` check on a `practice` item requires `set: A`.
4. **Lesson parts:** `lesson` becomes `oneOf` `{blocks}` (py4kids, unchanged) or `{parts: [{title, blocks}]}` with at least one part (aio).
5. **Blocks:**
   - New optional fields:
     - `runnable: bool`;
     - `images: [bundle_path]` (export-time PNG outputs at `files/<entry>/_outputs/<sha256>.png`);
     - `summary: string`.
   - A new block type `answer-reveal`, with required `md` and `summary`, for an answer unit shown collapsed.
   - `output` keeps its meaning: the text outputs.
6. **Items:** new optional fields.
   - `set` (`A`|`B`|`C`), `type` (the manifest type string) and `difficulty` (`intro`|`core`|`advanced`): required when `kind` is `practice`.
   - `points` (integer): required when `kind` is `mocktest`.
   - `day` (integer): optional, `mocktest` only.
   - `runnable: bool`: when false, the site shows no Run.
   - Each field is forbidden on other kinds.
7. **Self-check:** `check_self` gains optional `unlock: "checklist"`, meaning the answer unlocks on the checklist alone, with no run required. It is emitted on every aio self-check item.
8. **Entry:**
   - `review: {title, blocks}`, unit only.
   - `mocktest: {total_points, instructions: [string], days: [{day, duration_minutes}]}`, mocktest only. A one-day test has one `days` row.
   - The `sections` points table is omitted: section names are internal.
9. **Book:**
   - optional `notation_md`;
   - glossary records gain optional `entries: [entry_id]`, which aio records use (their `units` is `[]`).

### Phase D — the aio adapter (Opus subagent, with C)
`tools/aio/site_export.py` produces an aio book's entry documents and book fields.
`tools/export/bundle.py` `export_book` branches on `content_model` right after the `site` gate.
The branch shares the tail: schema validation, `duplicate_key_findings`, the content hash, the write and the report.
1. **Entries:**
   - units in `publication.yaml` `chapters` order;
   - then the mock tests in `publication.yaml` `mocktests` order (both books list theirs; `publication_config` validates the list against the live folders, `tools/aio/books.py:944-955`);
   - ids are folder names, and the book entry `number` is the unit's position, or `null` for a mock test.
2. **Lesson parts:**
   - Part 1 is `lesson.ipynb`, the overview, titled from its `# ` heading. Then come `lessons/NN-*.ipynb` in name order, each titled from its first `# ` heading.
   - Markdown cells → `prose` blocks; the `<!-- api-card -->` cell → a `notice` block.
   - **Answer units** become `answer-reveal` blocks, split out of their cells with the publisher's own parsers so the site and the editions agree on what an answer is:
     - `<details>` blocks via `publish.parse_details`, with the summary as `summary`;
     - `ANSWER_HEADING` sections via `publish.answer_regions`, summary "Answers";
     - `ANSWER_PARAGRAPH` paragraphs, summary "Answers".
   - Code cells → `code` blocks with `runnable: false`. `output` comes from text outputs (stream, `text/plain`) and `images` from `image/png`.
   - **Outputs are chosen per notebook:** if every code cell has stored outputs, they are used. Otherwise every cell's output comes from the Phase E run, so stored and fresh outputs never mix. Eight aio-ml lessons are mixed today.
   - `probe` is `null` and `prelude` is empty.
3. **Review:** `review.ipynb` → `entry.review`, built as in D.2, answer units included.
4. **Practice items:** one per manifest `practice:` row, in manifest order.
   - Key: `book/<unit>/<pNN>/<first statement cell id>`. Fields: `runnable: false`, `set`, `type` and `difficulty` from the row, and `concepts` from the row.
   - `statement_md` is the statement notebook rendered as markdown: given code fenced, `# YOUR CODE HERE` slots kept as written, and the first cell's metadata paragraph dropped, because the site shows set, type and difficulty as a label.
     The metadata paragraph is the one opening with `**Type:**` (aio-ml) or `**Set:**` (aio-dl).
   - `starter` is the concatenated answer-slot code. The site shows it in an editable scratch editor, kept in local progress, without Run.
   - **`check`:**
     - **Set A MC** (`mc`, `mc-normal-form`, `mc-multipart`):
       - Gets `answer` when the solution notebook yields a letter key. Two sources are tried in order:
         1. the last simple assignment of a one-letter `"A"`–`"E"` string literal to `answer_pNN*`, `ANSWER` or `answer` (the literal rule of `tools/aio/checks/answerkey.py:53` `_answer_literal`, extended to those names);
         2. failing that, the last `assert` whose test is, or contains as a conjunct of a top-level `and`, the comparison `<one of those names> == "<letter>"`. This recovers C2-p01, C2-p02, B2-023-p03 and B2-024-p03, whose keys are computed.
       - `mc-multipart` (C1-p01) hashes Part A's letter; Part B, which is free text, becomes a checklist line in `also_check`.
       - `answer_format` is `{case: insensitive, hint: "One letter, A–E"}`. aio-ml's `mc-normal-form` Set A keys are letters (e.g. C10-p23, C12-p05).
       - A Set A MC item with no letter key becomes self-check. Three are known: aio-dl's B2-020-p02 and B2-021-p01 (integer normal forms) and B2-021-p04 (a Fraction).
         H.1 pins exactly these three and fails if the computed list differs.
     - **Every other item** → `self-check` with `unlock: "checklist"`.
       - Requirements come from the statement in order of preference, one requirement per prompt (its bold lead plus first sentence, or the bullet text):
         1. Prompt paragraphs opening with bold `**Task …**`, `**Part …**`, `**Compute …**`, `**Program …**`, `**Claim …**`, `**Scenario …**`, `**Reasoning …**`, or an enumerator such as `**(a)**` or `**(1)**`.
         2. Otherwise, the bullet list under a paragraph ending in "must:".
         3. Otherwise, the single generic requirement: "I worked the problem and wrote down my answer" (Set A) or "I worked the problem and can justify each step" (Sets B/C).
       - Bold leads `**Type:**`, `**Set:**`, `**Concepts:**`, `**Banned …**`, `**Qualified …**`, `**Time …**`, `**Minutes …**`, `**Remediation …**`, `**Data …**` and `**Your answer.**` are never requirements.
       - Measured on v3 over the non-MC rows (pinned in H.1 as a regression check): aio-ml routes 1/2/3 = 175/4/218, aio-dl 118/0/0.
         The three keyless Set A MC items are counted separately in the report.
         aio-ml's route-3 items have no recurring bold lead, so the generic requirement is the honest result.
   - **Answer gate:** `answer_visibility: after-attempt` and `answer_md` only when `selected(row)`.
     `answer_md` is the solution content the Student Edition prints for that row, never re-derived.
     The adapter instantiates `Publisher(repo_root, book, config, "student")` (`tools/aio/publish.py:558`) and runs the row through the existing `Publisher._solution_emitter(solution, unit, level=3)` (`publish.py:884-887`) into a scratch `Chapter`, then takes `Chapter.text()` (`publish.py:415-437`).
     **No existing publisher line changes.**
     If implementation finds one must change, Phase H adds a `pdftotext` diff of all 12 aio editions against `main`, and every diff must be empty.
     Every other item gets `answer_visibility: none`, no `answer_md` and no hash. The solution notebook is not opened.
5. **Mock tests:**
   - `entry.mocktest` comes from `test.md` front matter: `total_points`, `instructions`, and `days` from `duration_minutes` (one day) or `days` + `day_duration_minutes` (r2-001).
   - `intro` is the `test.md` body as prose.
   - **One item per problem `pNN`**, in `pNN` order, kind `mocktest`. Each sums its manifest sub-part rows' `points` once (r1-001: nine problems, 300 points).
     - The statement comes from `theory/pNN.md` or `problems/pNN.ipynb` (rendered as in D.4).
     - `day` comes from the rows' `day`, when present.
     - `check` is `self-check` (`unlock: "checklist"`), with one requirement per sub-part ("Part N"). `answer_visibility` is `none`.
   - The manifest is read only through `mock_rows(manifest)`, which returns the allow-listed `id`, `points`, `type`, `files`, `day`, `difficulty` and `concepts`. `answer_key`, `answer_tolerance` and `spec` never leave it.
   - `solutions/**`, `rubric.md` and `data/**` are never opened by the export path.
6. **Concepts:**
   - The syllabus canonical block's `concepts:` (id, cluster) is the registry.
   - Each concept's first teaching unit comes from the manifests' `concepts_taught`, in chapter order.
   - Item `concepts` are the row's. Each must be in the registry or be a qualified `aio-ml:` import, otherwise FAIL.
7. **Glossary:** a new parser for `**term** — definition *(LABEL)*` followed by `<!-- concept: id -->`.
   - aio-ml labels are unit codes (`C1`, `F1`), resolved to the folder whose second segment is the code.
   - aio-dl labels (`B2-019`) resolve to the folder with that prefix.
   - An unresolved label, or a record without a concept comment, is a FAIL.
   - Concept cards reuse `tools/export/cards.py` `concept_cards`, placed in the record's first resolved unit.
8. **Notation:** `back-matter/notation.md` → `book.notation_md`. `reference_md` is `""`.
9. **Ledger:** `site/ids/aio-ml.json` and `site/ids/aio-dl.json` are written by `py4kids-tools --book <id> export --update-ledger` (`tools/cli.py:159-160`) and committed. site-check's `continuity_findings` guards them from then on.
10. **The leak guard (scan), run before the write.** It guards against an *export-path* fault: hidden text reaching a bundle through the adapter.
    (A hidden answer written into a source statement is a content defect, caught by the aio hygiene and answer-key checks and by the content gate.)
    - **The shipped-source corpus** is every source the adapter may legitimately draw from. That is: every lesson, overview and review notebook, every practice statement, every `selected(row)` solution, and each mock test's `test.md`, `theory/*.md` and `problems/*.ipynb`, plus the glossary and notation.
    - **The hidden signatures** are the hidden-only spans: those found in no file of that corpus (whitespace-normalised), taken from:
      - every code cell of a Set B/C solution notebook and of `mocktests/*/solutions/*.ipynb` (at least one non-comment line);
      - every markdown paragraph of those notebooks of at least 40 characters;
      - the answer lines of `solutions/answers.md` (`answerkey.py:28` `MARKER_RE`);
      - the `rubric.md` and `answers.md` lines with at least three alphabetic words that are not LaTeX commands, skipping lines inside `\[…\]`/`$$` blocks and table rules;
      - every answer assignment (`answer_pNN… = <literal>`, `ANSWER = <literal>`) as written;
      - every manifest `answer_key` value of at least three characters.

      Shared scaffolding, such as the seed cell, the C5 book-folder boilerplate, display-math lines that the statements also print, and MC choice labels, is in the corpus, so it is never a signature.
    - It is an `ExportError` if any shipped **text-bearing** string contains a hidden signature, or if any JSON key is named `answer_key`, `answer_tolerance` or `spec`.
      Text-bearing strings are the fields `tools/export/answer_model.py:81` lists, plus `md`, `code`, `output`, `summary`, `statement_md`, `starter`, `answer_md`, `instructions`, `notation_md`, `glossary` text and every text file under `files/`.
      `title`, `subtitle` and `label` are title-tied (`answer_model.py` `FIELD_TIES`) and are deliberately not scanned.
      Opaque strings are not scanned: `sha256:` hashes (`answer_model.py:172`), `key`s and `content_hash`, which carry random hex in which a numeric key could occur by chance.
      A signature without whitespace (a numeric key, a marker value) matches only as a whole token.
    - One-letter and short keys cannot be scanned. They are covered structurally: `mock_rows` is the only manifest reader, hidden sources are opened only behind `selected(row)`, and H.3 asserts on per-item fields.

### Phase E — export-time output cache (Opus subagent)
`tools/aio/site_outputs.py` implements D7's export-time outputs. D.2 calls it for a lesson or review notebook that has a code cell with no stored outputs.
1. **Key:** sha256 over:
   - the notebook bytes;
   - the `uv.lock` bytes;
   - every git-tracked file under the unit directory and the book's `curriculum/` and `data/`, as sorted (path, bytes);
   - the SHA-256 of every provisioned artifact (D8) the unit consumes, from `scripts/aio/aio-provision-cache.sh`'s manifest.
   **Before any cache lookup** each consumed artifact's on-disk digest is computed and compared with the manifest. A mismatch or a missing file fails the export, naming `scripts/aio/aio-provision-cache.sh`.
   Entries live at `build/aio-outputs/<book>/<key>.json`, git-ignored under `build/`.
2. **Executor:** a new nbclient executor. It is not a reuse: ci-local step 3 runs `jupyter execute`, which writes no outputs.
   It matches step 3's environment (`scripts/ci-local.sh:358-366`):
   - **cwd = the book root**, with `AIO_BOOK_ROOT` set;
   - the `aio` group's kernel;
   - a per-cell timeout of 1200 s (as `tools/aio/verify_*_mutations.py`).
   It works on an in-memory copy, and the repo notebook is never written.
3. **Recorder:**
   - A first injected cell, run before the notebook's own cells and stripped from the outputs, installs `sys.addaudithook`.
     It records read-mode `open` events whose resolved path lies outside the allowed roots, and every `subprocess.Popen`, `os.system`, `os.exec*`, `os.spawn*` and `os.posix_spawn` event.
   - **Allowed roots**, resolved against the cwd:
     - the hashed set of E.1;
     - the interpreter prefix and site-packages;
     - `reference/cache/`;
     - `build/aio-outputs/`;
     - `$TMPDIR`;
     - `~/.cache`;
     - matplotlib's config dir.
   - A final injected cell dumps the telemetry.
   - The lesson is recorded **uncacheable**, and re-executed on every export, on any outside read, any process launch, or missing or unparsable telemetry.
4. **Failure:** a lesson that fails to execute fails the export with its error.
5. **Group routing:** `scripts/build-site.sh` step 1 reads each site book's `dependency_group` and runs `uv run --group <group> py4kids-tools --book <id> export`, or runs without `--group` when the book has none.
   - ci-local step 4's aio `site-check` already runs through `book_run`'s group.
   - The `build-site.sh` header and `deploy/README.md` state that a site build now needs the `aio` group and a provisioned cache (`scripts/aio/fetch-reference.sh` is not needed; `scripts/aio/aio-provision-cache.sh` is). `scripts/build-release.sh` inherits this.
6. **Budget** (D9; CI is local, since the repo has no hosted CI, so "CI-minutes" are local wall-clock minutes): with a warm `build/aio-outputs/`, the aio exports add at most **5 CI-minutes** to steps 4 and 6 together.
   The cold cost covers every notebook, because none has all its code cells stored: aio-ml 101 notebooks (714 code cells; sklearn, GloVe and torch in C7/C8/C10) and aio-dl 36 notebooks (84 code cells, mostly torch). It is measured in the report.
   The cold cost is recorded. If it exceeds **30 CI-minutes**, the report says so and Phase H.7 must show the warm path is what an ordinary local run hits.
   The cache persists under `build/` between local runs, like the timing and findings caches.

### Phase F — the site (Opus subagent)
1. **Types:**
   - `site/src/lib/types.ts` mirrors Phase C: `EntryKind` gains `mocktest`, `Item.kind` gains `practice`/`mocktest`, and the new optional fields and the `answer-reveal` block type are added.
   - `site/test/schema-keys.test.ts` stays green, with the schema keys landing in the same commit as their readers.
   - `check-model.ts` `ItemKind` follows. `eventKindOf` maps `practice` and `mocktest` to the `exercise` event kind, so **the progress-event and progress-export schemas are unchanged**.
2. **Parts:** a lesson without `parts` is one untitled part. One helper, `lessonParts(lesson)`, is the only reader of `lesson.blocks`/`lesson.parts`. Its callers:
   - `entry.ts` reading view (a heading per titled part);
   - the `checks.ts` run projection and file collection;
   - `lesson-blocks.ts`;
   - `slide-view.ts` and `slide-config.ts` (and so the slide audit);
   - `book-page.ts`.

   **Slides break at every part boundary**, and a part's first slide is its title.
   Resume and progress keys stay block keys.
3. **Read-only blocks:** `checks.ts` `isRunnable` is false when `block.runnable === false`, so there is no Run button.
   The block shows code, `output` and `images`. Each image is a lazy `<img>` with alt "Output of the code above".
4. **`answer-reveal` blocks** render as a native `<details>` element, collapsed, with the summary as its label.
   The site's markdown renderer stays `html: false` (`markdown.ts:5`); the element comes from the block type, not from raw HTML.
5. **Items:**
   - The practice page labels each aio item with its set, type and difficulty ("Set B · proof · core").
   - An item with `runnable: false` shows its statement and a scratch editor holding `starter`, with no Run.
   - It also carries the plain line design 012 D4 requires: "This course's code runs in your own Python (Jupyter); this site can't run or check it yet."
   - `check-model.ts`: a self-check with `unlock: "checklist"` unlocks on `checklistDone` alone, with no `runs > 0`.
   - `answer` items check as today. `answer_visibility: none` shows no reveal control.
6. **New views:**
   - **Mock test:** `[book]/[entry]/` for a `mocktest` entry shows total points and instructions, then the problems grouped by day (one day: no day headings), each with its points and attemptable as self-check.
     It shows no reveal, and the line "Data files and solutions are not provided online."
   - **Review:** `[book]/[entry]/review/`, linked from the unit page when `review` is present.
   - **Notation:** `[book]/notation/`, linked from the book page when `notation_md` is non-empty.
7. **Labels and counts:**
   - `book-page.ts` `KIND_LABELS`/`PRACTICE_LABELS` gain `mocktest` ("Mock test" / "Problems").
   - The counts and `[book]/index.astro` count text include mock tests.
   - `page-context.ts` labels gain `mocktest`.
   - Glossary unit links use `entries` when present.
8. **Tests:**
   - **Vitest:** a hand-written aio fixture bundle beside `site/test/fixtures/bundles/demo/`. It holds:
     - two parts;
     - a read-only block with output and an image;
     - an `answer-reveal` block;
     - a Set A MC item;
     - a Set A self-check item;
     - a Set B self-check item;
     - a review;
     - a one-day and a two-day mock test.

     Tests cover parts flattening, slide breaks at part boundaries, `isRunnable` false, the `unlock: "checklist"` rule, the reveal collapsed by default, the labels, and the three new views' data functions.
   - **Playwright (real content):** `site/e2e/helpers/site.ts` gains the aio books' lesson ids. A new `e2e/aio.spec.ts`:
     - reads an `aio-ml` lesson part;
     - steps slides across a part boundary;
     - reloads and resumes;
     - checks a Set A MC item (wrong, then right) and reveals its answer;
     - ticks a Set A self-check item's list and reveals its answer;
     - checks that a Set B item shows no reveal;
     - checks that an `aio-dl` torch block shows its output and no Run button;
     - checks that a review page's "Self-quiz answers" is collapsed until opened;
     - opens `r1-001` and `r2-001` (two days) and sees points, with no solution;
     - opens the notation page.

     The existing every-book e2e loops (offline, a11y) include the aio books.

### Phase G — registry and site config (inline)
1. `books.yaml`: `site: true` on `aio-ml` and `aio-dl`. The header comment says an aio book is exported by `tools/aio/site_export.py` (design 014 D7).
2. `aio-ml/site.yaml` and `aio-dl/site.yaml`:
   - `classification: proposed` (aio-004/005 confirm);
   - `fixture_budget_kb: 130` (read only by judge books; inert here);
   - `slides:` limits.

   The slide audit counts any oversized block, and each one is allow-listed with a reason (no source changes). The report gives the count.
3. `tests/test_books.py:241-244`: the site list gains the aio books. Lines 246-254 already expect `proposed`.
4. `tools/aio/tests/`: the adapter, cache and leak-guard tests of Phase H land with their phases, on small synthetic aio books.

### Phase H — verification (named)
1. **Schema and consumer tests,** one per Phase C part:
   - entry ids and the `entries[].file` pattern;
   - the `mocktest` kind;
   - the per-kind reveal rule (Set A practice `after-attempt` accepted; Set B and mocktest rejected; py4kids odd-unit rule unchanged);
   - parts `oneOf`, `runnable`/`images`, `answer-reveal`;
   - the set/type/difficulty/points/day rules;
   - `unlock`, `review`/`mocktest` per kind, `notation_md`;
   - aio glossary resolution on both real glossaries, plus an unresolved-label FAIL;
   - the `content_model` branch never calling `publication_config`/`book_registry`/`entries()`.

   On the real books:
   - the requirement-route counts equal D.4's measured numbers;
   - every Set A MC item has an `answer` check, except exactly the three pinned (B2-020-p02, B2-021-p01, B2-021-p04);
   - r1-001 has nine problems totalling 300 points;
   - r2-001 has two days.
2. **Output-cache tests** (the D7 / §4 list), each on a synthetic lesson:
   - changing a provisioned artifact's manifest checksum, `uv.lock`, or a tracked file under the unit's `data/` invalidates the key;
   - a corrupted artifact with an unchanged manifest fails before lookup;
   - a read outside the hashed set, a `subprocess.run`, or a missing telemetry dump marks the lesson uncacheable;
   - a matplotlib lesson and a lesson reading a cached file under `reference/cache/` stay cacheable;
   - the repo notebook is byte-identical after export.
3. **Leak-guard tests:**
   - **Negative, one per route, by fault injection into the export path.** Each test monkeypatches the adapter, on a synthetic book, to append the hidden text to a shipped field, and the export must fail. One test each for:
     - a Set B solution code cell into a statement;
     - Set B solution prose into an item;
     - a Set B `answer_pNN = "C"` assignment;
     - a rubric prose line into the mock-test intro;
     - an `answers.md` marker line into a theory statement;
     - a numeric manifest `answer_key` into its item;
     - an `answer_key` JSON key into an item;
     - a Set B solution's `answer_md` emitted as if selected.
   - **Positive tests:**
     - an answer hash or key whose hex happens to contain a numeric `answer_key`'s digits does not fail the export;
     - a seed cell shared by a Set A and a Set B solution does not fail the export;
     - the guard passes on real r1-001 and r2-001, despite display-math lines and table rules shared with the statements.
   - **On the real exported bundles:**
     - every Set B/C practice item and every mocktest item has `answer_visibility: none`, no `answer_md` and no `answer` check;
     - no string under `files/` comes from `solutions/`, `rubric.md` or `data/`;
     - no item of a mock test contains that test's own `answer_key` values as whole tokens;
     - the D.10 guard passes.
4. **py4kids bundles unchanged:**
   - Each of the four py4kids site books is exported on `main` and on this branch.
   - The diff normalises only `schema_version`, the schema `$id`/`SCHEMA_ID` string and the release `content_hash` (which moves with the version string). After that the trees are byte-identical.
   - The report records the command and its empty diff.
5. **site-check:** passes for all six site books (aio books in `proposed` mode) in the `--all-books` run.
   For an aio book, `tools/export/check.py:102-110` runs `continuity_findings` (the D.9 ledger) and `_classification_findings` (inert in `proposed`).
   It skips `answer_model_findings`, whose `entries()` path is py4kids-only and whose role the D.4 structural rule and the D.10 scan take; a test pins the skip.
6. **Site:**
   - inside ci-local step 6: `pnpm -C site test`, `pnpm -C runner test`, `pnpm -C site e2e` and `pnpm -C site e2e:solvers` pass, including `e2e/aio.spec.ts`;
   - the slide audit passes;
   - `deploy/release.mjs`'s 25 MiB check passes;
   - the report records the dist size by book.
7. **`TMPDIR=/dev/shm bash scripts/ci-local.sh --all-books`** is green with the reference corpus provisioned, so `overlap --require-corpus` runs (Phase B touches aio notebooks; design D4).
   The report records the aio export time in steps 4 and 6, cold and warm, against the E.6 budget, and the list of uncacheable lessons.
8. `pre-merge-guard.sh --pr` OK. `git ls-files` shows no `build/` path and no `output/` PDF.

## Out of scope
- Runner packages, runnable aio code or items, `check-asserts`, data-file downloads: **aio-003b**.
- Classification confirmation (`classification: confirmed`): aio-004/005.
- Any content change beyond Phase B's ids; any change to the aio editions (the publisher's selected-answers refactor in D.4 must leave every edition byte-identical, checked by H.7's step-5 render plus a text diff of one Student Edition) or to `../usaaio`.
- Phase H is this plan's verification. No unit, mock test or checkpoint ships.

## Plan Review

### Round 1 (v1, commit f2eba77b)
- **[self] APPROVE WITH NITS.**
  - MUST: a required `book.content_model` contradicts "py4kids unchanged" → optional, aio-only (v2 C.2).
  - NIT: say review answer units ship → Global constraints + D.2.
  - NIT: measure step-4 export cost → E.6/H.7.
- **[sol] REJECT** (first dispatch failed: the Codex CLI was not on `PATH`, since it is installed under nvm node v20; re-dispatched with that path).
  1. BLOCKER: the leak guard can't establish the boundary; lesson/review answer regions → structural rule + `answer-reveal` via the publisher's parsers + widened D.10 scan + per-route negative tests (v2 Global constraints, D.2, D.10, H.3).
  2. MUST: the schema's odd-`unit` reveal conditional → per-kind reveal rule (C.3).
  3. MUST: the `entries[].file` pattern → widened (C.1).
  4. MUST: `content_model` required → optional (C.2).
  5. MUST: a stale artifact behind an unchanged manifest → on-disk digest verified before lookup, plus a test (E.1, H.2).
  6. MUST: mock-test item granularity → one item per `pNN`, points summed once (D.5, H.1).
  7. NIT: the ledger needs `--update-ledger`; the executor is not reusable → D.9, E.2.
- **[fable] REJECT.**
  1. BLOCKER: manifest `answer_key`/`answer_tolerance`/`spec` → the allow-listed `mock_rows`, D.10 key and token scans, negative tests (D.5, D.10, H.3).
  2. MUST: the MC key source is wrong for aio-dl → the `answer_pNN*`/`ANSWER`/`answer` literal rule, self-check fallback, pinned list (D.4, H.1).
  3. MUST: `<details>` escaped by `html: false` → `answer-reveal` block + native `<details>` (C.5, D.2, F.4).
  4. MUST: self-check needs a run → `Item.runnable`, `unlock: "checklist"` (C.6-7, F.5).
  5. MUST: requirement markers and the circular fallback → enumerated markers, reworded fallback (D.4).
  6. MUST: `content_model` (as [sol] 4).
  7. MUST: r2-001's two days → `days`, item `day`, grouped view (C.8, D.5, F.6).
  8. MUST: executor cwd/env → book root, `AIO_BOOK_ROOT`, 1200 s (E.2).
  9. MUST: CI cost unbudgeted → E.6 budget; build-site/deploy docs (E.5).
  10. NIT: Phase B counts → 71, already minor 5 (B).
  11. NIT: mis-citations → fixed (D.1, E.1, D.4 multipart).
  12. NIT: `answer_format` → stated (D.4).
  13. NIT: plain "can't run" lines → F.5, F.6.

### Round 2 (v2, commit 3eab6e4a)
- **[self] APPROVE WITH NITS.** The round-1 folds hold. The leak-scan findings below are right: the v2 scan keyed signatures on the solution's own statement, not on what the book legitimately ships.
- **[sol] REJECT.**
  1. BLOCKER: D.10 rejects legitimate content (an MC letter in published choices; a seed setup shared with a lesson) → signatures are hidden-only spans absent from the whole shipped-source corpus, and letter keys are not scanned (v3 D.10).
  2. BLOCKER: negative tests planted in statements contradict the scan → fault injection into the export path, plus positive tests (H.3).
  3. MUST: the MC fallback list is incomplete (7 items) → a second key source (`assert name == "X"`) and exactly three pinned (D.4, H.1).
  4. MUST: the publisher fidelity proof covers one edition → no existing publisher line changes; otherwise a `pdftotext` diff of all 12 editions (D.4).
- **[fable] REJECT.**
  1. MUST: practice-scan false positives (58 code, 2 prose) → hidden-only corpus + positive seed test (D.10, H.3).
  2. MUST: mock-scan false positives (7) → `MARKER_RE` + prose-line rule, display math and table rules skipped, real r1-001/r2-001 positive (D.10, H.3).
  3. MUST: MC key sources → the assert source; three pinned (D.4, H.1).
  4. MUST: the requirement markers covered 9% → enumerator/Claim/Scenario/Reasoning leads, "must:" bullets, per-book route counts pinned (D.4).
  5. NIT: the aio-dl metadata line → `**Set:**` (D.4).
  6. NIT: mixed outputs → a per-notebook policy (D.2).
  7. NIT: citations and the mock id regex → fixed (C.1, F.8).
  8. NIT: local CI-minutes; the aio-dl cold cost → E.6.

### Round 3 (v3, commit 9ce808dc)
- **[self] APPROVE WITH NITS.** I re-ran the MC key rule with conjunctions accepted, over all 70 Set A MC items: the fallbacks are exactly B2-020-p02, B2-021-p01 and B2-021-p04.
- **[sol] REJECT.**
  1. MUST: B2-024-p03's `assert valid == ["B"] and ANSWER == "B"` is missed → source 2 accepts the comparison as a top-level `and` conjunct (v3.1 D.4); the three-item pin is verified.
  2. NIT: the constructor signature → `Publisher(repo_root, …)` (D.4).
- **[fable] REJECT.**
  1. MUST: as [sol] 1.
  2. MUST: hidden numeric keys could false-match the random hex of hashes, keys and `content_hash` → only text-bearing fields are scanned, whitespace-free signatures match as whole tokens, plus a positive test (D.10, H.3).
  3. NIT: route counts → stated and pinned (D.4, H.1).
  4. NIT: the cold-cost claim was inverted → both books' counts (E.6).
  5. NIT: name `_solution_emitter` → named (D.4).

### Round 4 (v3.1, commit 4dc78b95): CONSENSUS
- **[self] APPROVE.**
- **[sol] APPROVE.** No findings. Codex independently confirmed the 101/714 and 36/84 cold-cost counts.
- **[fable] APPROVE WITH NITS.** Every round-3 finding was confirmed resolved; the MC sweep gives 63 literal + 3 assert + 1 conjunct + 3 none.
  1. NIT: `notation_md` was unscanned → added; the title-tied fields are stated (v3.2 D.10).
  2. NIT: the route-pin denominator → non-MC rows, with the keyless three counted separately (D.4).
  3. NIT: the site-check sub-checks on an aio book → stated, with a pinned skip of `answer_model_findings` (H.5).

## Content Review

### Review 1 — [sol] (2026-12-05)
- **Verdict**: REJECT (GPT-6, static review).
1. `[FIXED]` A lesson output was added to the shipped-source corpus before the leak scan (`tools/aio/site_export.py` `_code_block`), so hidden text in an output would have been exempt. Priority: Must Fix.
   → Response: outputs are no longer corpus; new test `test_leak_solution_text_through_a_lesson_output` (fails on the old code). `0bd2f903`.
2. `[FIXED]` The schema allowed an `answer` check (a reversible hash of a one-letter key) on a `mocktest` item. Priority: Must Fix.
   → Response: the mocktest item rule now refuses an answer check; new test `test_a_mock_item_never_carries_an_answer_check`. `0bd2f903`.
3. `[FIXED]` `reference/cache/` was an allowed read directory, so a read of an unmanifested file there could be cached and go stale. Priority: Should Fix.
   → Response: only the consumed manifest artifacts are allowed (as hashed files); new test `test_an_unmanifested_file_under_the_reference_cache_is_uncacheable`. `0bd2f903`.

### Review 1 — [fable] (2026-12-05)
- **Verdict**: APPROVE WITH NITS. Exported both real books (outputs stubbed): no Set B/C or mock item carries `answer_md`, `after-attempt` or an `answer` check; no banned key; `files/` holds only output PNGs; the Phase B diff is ids only (289 ids added across 71 notebooks).
1. `[FIXED]` Every `answer-reveal` block became an empty code slide (`site/src/lib/slides.ts` `buildSlides`): 69 in aio-ml, 225 in aio-dl. Priority: Should Fix.
   → Response: `buildSlides` leaves answer-reveal blocks off the slides; new vitest case (fails without the fix).
2. `[FIXED]` aio-dl statements and lessons shipped dead relative `.ipynb` links and `**Concepts:**` / `**Program layer:**` provenance paragraphs (148 of 153 items). Priority: Should Fix.
   → Response: statements drop those metadata paragraphs, plus a `**Set:**` line wherever it sits in the first cell. All shipped markdown, including the Student Edition `answer_md`, has cross-book unit links rewritten to the entry URL (`/aio-ml/<folder>/`) and every other relative notebook link reduced to its text. `**Data boundary:**` and `**Banned:**` are student instructions and stay. New tests `test_real_bundles_ship_no_notebook_links_or_provenance_lines` (every rewritten target is a real entry) and `test_clean_rewrites_notebook_links`. Route counts are unchanged (175/4/218, 2/0/116).
3. `[FIXED]` The aio-dl requirement-route deviation (plan D.4 118/0/0, pinned 2/0/116) must be recorded. Priority: Should Fix (report); a `## Task` route is Nice to Have.
   → Response: recorded in the Post-Execution Report's deviations; a `## Task` route is a follow-up for aio-003b.
4. `[FIXED]` Mock-test checklist labels read `Part 1…N`, while the statements number parts `1.1…1.14`. Priority: Nice to Have.
   → Response: labels are now `Part <problem>.<n>`, with `n` taken from the manifest row id (`r2-001-p01-3` → `Part 1.3`).
5. `[FIXED]` Global constraints over-claimed that a bundle ships only what the Student Edition prints; mock statements ship under D7 (v4.3). Priority: Nice to Have.
   → Response: wording corrected.

### Review 2 — [sol] (2026-12-05)
- **Verdict**: REJECT (GPT-6). The round-1 fixes and the slide and label changes are sound.
1. `[FIXED]` The D.10 exemption corpus took the raw statement source, so a dropped metadata paragraph or a rewritten link target stayed exempt and could hide the same text shipped elsewhere. Priority: Must Fix.
   → Response: every corpus feed is now the text as it ships, computed from the source independently of the item fields (so an injected leak is never self-exempting):
   - the rendered statement plus starter, for practice and mock problem notebooks;
   - `_clean`ed lesson markdown;
   - the printed, link-rewritten `answer_md`;
   - the mock `.md` parts without their front matter;
   - the `test.md` body plus its shipped instructions;
   - the parsed glossary records.

   New fault-injection test `test_leak_through_text_the_statement_drops` fails on the previous code. The real-book guard tests still pass.

### Review 2 — [fable] (2026-12-05)
- **Verdict**: APPROVE WITH NITS. Re-verified on a fresh export: 0 `.ipynb)` links, 655 cross-book links all resolving, 0 provenance lines in statements, and the leak status clean.
1. `[FIXED]` A single-row mock problem got `Part 9.p09`. Priority: Should Fix.
   → Response: `mock_requirements` gives one line ("I worked Problem 9 and can justify each step") for a single unnumbered row and fails a multi-row problem missing a `-N` id. `MOCK_PROBLEM` captures the sub-part number. New test `test_real_mock_checklists_follow_the_statements`.
2. `[WONTFIX]` aio-dl lesson, review and `answer_md` provenance paragraphs remain (links now resolve). Priority: Nice to Have.
   → Response: deferred to aio-003b. Lesson text is the imported content shown as written; it is reader noise, not a defect.
3. `[WONTFIX]` Same-book unit links flatten to text rather than linking to `/aio-dl/<folder>/`. Priority: Nice to Have.
   → Response: deferred to aio-003b (it needs the book-aware rewrite).
4. `[FIXED]` `answer_md` now has links rewritten, while D.4 says the text is never re-derived. Priority: Nice to Have.
   → Response: recorded as a deliberate deviation in the Post-Execution Report (links only; the text is otherwise the Student Edition's).

### Review 3 — [fable] (2026-12-05)
- **Verdict**: APPROVE. No findings.
  - The guard passes on both real books and is not vacuous: aio-ml has 2190 hidden-only signatures of 2829 hidden spans; aio-dl has 1252 of 1483.
  - The corpus feeds match what ships, the mock labels are fixed and the leak status is clean.

### Review 3 — [sol] (2026-12-05)
- **Verdict**: REJECT (GPT-6). The other 14d3206d feeds and `mock_requirements` are sound.
1. `[FIXED]` The glossary corpus feed read the parsed records that later ship, so a change to those records could exempt itself. Priority: Must Fix.
   → Response: the feed is now its own `parse_glossary` of the source, never the shipped records. New test `test_leak_into_a_parsed_glossary_record` mutates a shipped record after parsing; the export fails.
   - The test also passes on the previous code: that feed built its corpus string immediately after parsing, before any later use of the records, so the route was not live.
   - The change makes the independence explicit, and the test pins it.

### Review 4 — [sol] (2026-12-05)
- **Verdict**: APPROVE (GPT-6). No findings: the glossary feed is an independent parse, and no remaining `guard.ship` feed is self-exempting.

### Review — [self] (2026-12-05)
- **Verdict**: APPROVE.
  - Checked the leak scan against [fable]'s exports of both books: no Set B/C or mock item carries `answer_md`, `after-attempt` or an `answer` check; no `answer_key`/`answer_tolerance`/`spec` key; no `.ipynb)` link; 655 cross-book links resolve.
  - Each round's fix carries a test that fails on the code before it (the round-3 glossary test excepted, recorded above).
  - The CI-found accessibility defect (below) was fixed and re-verified in the browser suite.

**Consensus:** [self] APPROVE, [fable] APPROVE (round 3), [sol] APPROVE (round 4). No `[OPEN]` finding.

## Post-Execution Report

**Status:** all phases A–H done on `feature/aio-003-site`. Commits `8276720a` (A) through `a1bc5a3c`; 145 files, +10.4k/−0.3k.

### Verification (Phase H)
1. **Schema, consumer and real-book tests:** `tools/aio/tests/test_site_export.py` and `site/test/aio.test.ts` pass.
   - Route counts (pinned): aio-ml 175/4/218; aio-dl 2/0/116 (deviation 1).
   - Keyless Set A MC items: exactly B2-020-p02, B2-021-p01 and B2-021-p04, pinned.
   - r1-001: nine problems, 300 points; r2-001: two days.
2. **Output cache:** `tools/aio/tests/test_site_outputs.py` passes.
   - Measured with `TMPDIR=/dev/shm`: aio-ml 480.3 s cold / 53.1 s warm (83 stored, 18 uncacheable); aio-dl 105.2 s cold / 4.5 s warm (36 stored, 0 uncacheable).
   - E.6 budget: the warm exports cost 57.6 s per pass, about 1.9 minutes for steps 4 and 6 together, within the 5-minute limit; the cold pass is about 9.8 minutes, under the 30-minute reporting threshold.
   - The 18 uncacheable aio-ml notebooks re-execute on every export. All read `/usr/share/zoneinfo/Etc/UTC` (pandas' timezone lookup); `04-seaborn-with-arrays` also reads a system font; three also launch a process (`subprocess.Popen`, from joblib/loky):
     - `01-F1-scientific-python`: `lessons/04-seaborn-with-arrays`, `review`;
     - `09-C4-classical-ml-practice`: `lesson`, `lessons/01-pandas-and-data-loading`, `lessons/02-knn-and-scaling` (process), `lessons/03-pipelines-and-validation` (process), `review`;
     - `18-C11-competition-craft`: `lesson`, `lessons/01-the-contract`, `lessons/02-metric-driven-iteration`, `lessons/03-notebook-and-writeup`, `review`;
     - `19-C12-classical-models`: `lesson`, `lessons/01-logistic-regression`, `lessons/03-kernel-svm-and-dual-intuition`, `lessons/04-decision-trees`, `lessons/05-ensembles`, `lessons/06-kmeans-and-model-comparison` (process).
   - Allowing system reads (tzdata, fonts) into the hashed set is a candidate follow-up for aio-003b; it is a speed matter only, never a correctness one (an uncacheable lesson is executed fresh).
3. **Leak guard:** the fault-injection tests (one per route, plus the content-review additions: lesson output, dropped statement text, glossary record) and the positive tests pass. On the real books the guard is not vacuous: aio-ml has 2190 hidden-only signatures of 2829 hidden spans, aio-dl 1252 of 1483.
4. **py4kids bundles unchanged:** `scratchpad/h4.sh` exports python-projects, python-concepts, usaco-bronze and acsl from a `main` worktree and from this branch (`a1bc5a3c`), normalises `schema_version` and the release `content_hash`, and runs `diff -r`: **empty** (the schema `$id` string needed no normalisation).
   - **Editions unchanged:** `tools/aio/publish.py` is untouched by this branch. `python -m tools.aio.publish --all-editions` for both books on `main` and on this branch generates 408 files with an **empty** `diff -r`.
5. **site-check:** passes for all six site books in the `--all-books` run (aio books `proposed`).
6. **Site:** after the CI fixes, `build-site.sh` built six books.
   - Slide audit OK (aio-ml 3379 slides, 4 allow-listed; aio-dl 1040 slides, 15 allow-listed).
   - 25 MiB check OK (largest file `runner/pyodide/0.27.8/pyodide.asm.wasm`, 9.6 MiB).
   - `pnpm -C site test` 457 passed; `pnpm -C runner test` 26; `pnpm -C site e2e` 187 passed (including `e2e/aio.spec.ts` and the aio lesson axe pages); the PWA suite 25 passed (9 `@hooks` cases skipped in the main build and run in the hooks build); `e2e:solvers` passed.
   - `site/dist` by book: python-projects 4.4 MB (398 files), python-concepts 7.0 MB (662), usaco-bronze 12 MB (1641), acsl 11 MB (1510), **aio-ml 24 MB (701)**, **aio-dl 7.0 MB (215)**; `site/dist` 70 MB, `runner/dist` 14 MB.
7. **`TMPDIR=/dev/shm bash scripts/ci-local.sh --all-books`** (run 5, on `92d0f034`): steps 1–5 green, including `overlap-scan --require-corpus` for both books (aio-ml corpus: 1 PDF part extracted, 37 index text parts, 0 extraction failures; warnings only, the same as `main`).
   Step 6 failed on two py4kids-only assumptions in `site/test/dist.test.ts`; once those were fixed, `e2e` found the accessibility defect below.
   Both fixes (`a1bc5a3c`) touch `site/` only, so steps 1–5 could not change. **Step 6 was re-run in full (`build-site.sh` through `e2e:solvers`) and step 7 after it: ALL GREEN.**
8. `pre-merge-guard.sh` OK (`--pr` before merge). `git ls-files` has no `build/` path and no `output/` PDF.

### Defects found by verification
- `[FIXED]` A stored or run output wide enough to scroll had no keyboard access (axe `scrollable-region-focusable`, serious, on `/aio-ml/06-C1-ml-fundamentals/` in both themes). `renderOutput` (`site/src/lib/markdown.ts`) and `textBlock` (`site/src/scripts/run-support.ts`) give the `<pre>` `tabindex="0"`, as code blocks, block math and card code already have. py4kids output blocks gain the same attribute.
- `[FIXED]` `site/test/dist.test.ts` assumed py4kids books: answer projections only for odd unit exercises (aio Set A practice items ship theirs after an attempt) and a reference page for every book (`reference_md` is `""` for aio).

### Deviations from the plan
1. **aio-dl requirement routes are 2/0/116, not D.4's measured 118/0/0.** The v3 measurement counted the `**Type:**`/`**Concepts:**` metadata leads that D.4 itself bans as requirements (`82ffb03e` made `NEVER_LEAD` enforce that). aio-dl statements put their prompts under a `## Task` heading, which no route reads; a `## Task` route is deferred to **aio-003b**.
2. **`answer_md` has its links rewritten** (cross-book unit links to `/aio-ml/<folder>/`, other notebook links reduced to their text). D.4 says the text is never re-derived; only links change, and the Student Edition is untouched.
3. **aio-dl statements drop their metadata paragraphs** (`**Type:**`, `**Set:**`, `**Concepts:**`, `**Program layer:**`), which shipped as provenance noise. Lesson, review and `answer_md` provenance paragraphs remain (deferred to aio-003b, Review 2 [fable] #2), as does the same-book link rewrite (#3).
4. **Mock-test checklist labels** are `Part <problem>.<n>` from the manifest row id, or one generic line for a single-row problem, instead of D.5's "Part N", so they match the statements' numbering.
5. **Slide allow-lists:** aio-ml 4, aio-dl 15 reviewed entries (Phase G, `0e6e2884`).
6. **py4kids site tests filter to py4kids-model books** (`11b18ed6`); the aio books have their own tests.
7. **The Phase E stub test was removed** once `site_outputs` existed (`16139bf4`).
8. **`reference/cache/` is not an allowed read directory**; only the consumed manifest artifacts are, as hashed files (content review). Lessons that read them stay cacheable.
9. **CI was resumed at step 6** after site-only fixes rather than re-running the 7-hour notebook steps (item 7).

### Follow-ups (aio-003b)
- A `## Task` requirement route for aio-dl; lesson/review provenance paragraphs; the same-book unit link rewrite.
- Optionally hash system reads (tzdata, fonts) so the 18 notebooks cache.
- Runner packages, runnable classification, `check-asserts` and data downloads (the split).
