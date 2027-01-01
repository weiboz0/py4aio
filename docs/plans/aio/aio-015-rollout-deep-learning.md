# Plan aio-015 — Roll-out 5: the deep-learning book, and the two completeness flags

**Status:** plan gate CLOSED on v4 (2026-12-31).
**Spec:** design 019 v6 D3 to D9 and §3; the mechanisms of aio-006 and aio-007; the Condition and Rules of aio-008, the swept rules and sliced gate of aio-011, and what aio-012 settled bind here.
**Repository:** py4aio only. By design 020 (approved by the owner on 2026-12-31, merged into py4aio before this plan) no new AI content goes into py4kids, and its step 6 ends the mirroring rule of D-007; the page side comes with the first AI release from the shared website.
**Needs first:** design 020 merged into py4aio; aio-012 and aio-013 merged, in this order: phase D uses aio-013's harness, and phase E closes both books.
**Autopilot** per AGENTS.md.

## Goal

| Unit of `aio-dl` | Scored items | Rows that change | Try-its, all short answers |
|---|---|---|---|
| B2-019 attention | 6 | 5 | done |
| B2-020 transformers and language models | 0 | – | 8 |
| B2-021 vision, graphs | 1 | 1 | 4 |
| B2-022 autoencoders, Gaussians | 0 | – | 5 |
| B2-023 GANs, diffusion | 0 | – | 3 |
| B2-024 practice and projects | 0 | – | 6 |
| | **7** | **6** | **26** |

B2-019 p23 changes its statement only.

Torch does not run on the page. Nearly all practice here needs it, so it keeps its self-check, and every new Try-it is a short answer that needs no torch: 26 concepts get one.
All 7 references passed with trial sets in CPython and in the browser's Python; B2-019 p06 and B2-021 p24 are tried again in phase B, because their rows changed since. No package-bound item can be scored without splitting its page; that is a follow-up.
**This plan is public** and says what is done, not what an answer is.

## Phase A — rows and statements

| Item | Trouble | Decision |
|---|---|---|
| B2-019 p06 | each kind of invalid input is tried in one role only | wrong type, rank, empty axis and non-finite entries in each of the three arrays; sets in which the faulty role changes |
| B2-019 p07, p10 | `.T` and loops are only checklist lines, and the statements forbid less than a ban would | both statements say "no loop and no comprehension inside the function, or anywhere in a function or class of your own that it uses", which is what the ban sees; p07's `x.T` is banned inside the function only |
| B2-019 p08 | a predicate refuses lists | `np.asarray`; other widths |
| B2-019 p09 | some rows and columns are never compared; zero is not tried as a length or width; a stated type is not tested; values on rounding boundaries | every entry, by a mixture; zero in each role; the type; 8 decimals |
| B2-019 p23 | the row varies both arrays already, and no sentence says so | the sentence |
| B2-021 p24 | three traces fixed in prose; in a wider set the faulty entry could stand always in one place | the function also works for other traces of this form; at least six traces with other sizes, faulty nodes and optimizer lists, the faulty id in different places; the returned form and the untouched input tested on them too. What a partly reversed source means is said in the statement or not tested |

The swept rules hold for all seven: every argument changed, every row and entry compared, invalid inputs in every role, no shipped text that tells an answer.

## Phase B — cases

One case author for the 7 items, one independent solver, as in aio-012.

## Phase C — Try-its

Statements by two authors (B2-020 with B2-021; B2-022 to B2-024), strict judgment by an independent solver, then solutions.

**New tasks** (proposed or checked by a reviewer, about half with numbers; the private brief has the instances, and the solver tries each with numbers)

| Try-it | Why another | New task |
|---|---|---|
| 020 embedding training | near p13 | different IDs in mixed order, gradients of the batch's mean loss: named entries of the table after one step, one of them in a row that was not looked up |
| 020 learned-token-embedding | Checkpoint 1B; matching rows needs no lesson | a table, an output and four input matrices: which of them is a one-hot lookup that gives this output. One of the others gives it too and is no lookup |
| 020 language-transformer | Checkpoint 1A, p23, mock | backwards: from the logits' shape and the number of values in the token table to all four sizes |
| 020 causal-language-modeling | mock 1.8, p18, p23, a Try-it of B2-019 | a long text cut into rows without overlap, each shifted as taught: which places of the text are never a target |
| 020 fine-tuning | one number copied, the other from Book 1 | an encoder, an old head left behind and a new one: values that arrive trained, and values that may change while the encoder is frozen and while everything is trained |
| 020 task-design | Checkpoints 1A, 2A, 7A; counting | sentences of different lengths: loss terms for classifying, tagging and next-token generation |
| 021 vision-transformers | p01, p13 | from one pixel to its token and its place in the flattened patch |
| 021 unet | Checkpoints 2A, 2B, p15, p23; not yet taught at its place | the **first** convolution has lost its padding, the bottleneck's has not: the side of the skip and of the bottleneck |
| 022 multivariate Gaussian | Checkpoint 4B of B2-024; one sum | several directions of the same length and one covariance matrix: along which one the data spread least |
| 022 autoencoder | Checkpoint 1A, p04 | sizes of both networks given, and the student decides what must be kept to rebuild the rows: from how many rows on does storing take strictly less room |
| 022 variational-autoencoder | Checkpoint 4A, p16; the lesson's condition on the encoder | the evidence, the bounds of two encoders and their KL to the prior: each one's reconstruction term and KL to the true posterior |
| 023 GAN | Checkpoint 1A; arithmetic | the real rows come from the first of five simple generators: against which of the other four no discriminator can do better than guessing. At least one has the same distribution with another formula |
| 023 DDPM | repeats Checkpoint 1A | noise draws for one chain that goes step by step to a middle step, and network calls for several new rows that are made one after the other, not in a batch |
| 023 stable-diffusion | Checkpoint 6A, p05 | the autoencoder's shrink factor, and how often its encoder, the denoiser (one run for each step, no guidance) and its decoder run for one new picture |
| 024 gpu-colab-l4-workflow | Checkpoints 1A, 1B, p02 | an alias of the input batch kept before the move, a rebound name, a tensor made in `forward`, a registered one: which are on the GPU |
| 024 experiment-design | p24 (c) | five planned comparisons: which are testable hypotheses in the sense of the section. Each faulty one breaks exactly one of its four parts, by a plain fact in the table |
| 024 evaluation | two means to compare | predicted and true values of several quantities, one of which is not scored: the metric for two models |
| 024 mixture-parameter-regression | Checkpoint 1A, p11 | four parameter lists: which describe the given function, and which is the canonical vector of this function |

**Clearer form, same idea:** 020 masked language modeling, pretraining objectives; 021 graph; 022 KL.
**As planned:** 021 detection; 022 reparameterization; 024 pseudo-labels, inverse problem.

**Rules for short answers, from aio-012's gate:**
- **it uses only what stands above it in its window, or is named in the box with its place:** in B2-021 to B2-024 every section ends with "Collected answers", so the window is one section;
- a number, a truth value or a tuple, in one form, with the rounding stated;
- no other answer under a reading that the text permits: every size, mode, default and starting state that matters is said. The private brief lists them for each box: counting from 0, order of the flattened patch, class token, half-open boxes, direction of edges and self-loops, direction of KL, storage per number, biases, mask convention, start and end tokens, "at least", no ties;
- no column and no single sum settles it; a student who skipped the section cannot answer;
- the verify cell runs without torch and computes the answer; where torch can run the situation, the judge runs it once outside the page (devices: on a real second device or by the documented rule, never with torch's `meta` device, which behaves otherwise);
- no two in one lesson part ask for the same kind of sum.

Near a Set B, C or mock problem, so judged first: 020 causal language modeling (p14, p18, p23, mock 1.8), 020 embedding training (p13), 021 U-Net (p15, p23), 022 KL (p03), 024 experiment design (p22, p24).

## Phase D — verification (named)

- `cases-check`, `teaching-check`, `parity-audit`, hygiene, prereq (qualified `aio-ml:` contracts) and coverage checks for `aio-dl`; both runtimes by the harness of aio-013.
- Content gate: kinds and forms of all practice items of the book; 7 scored items and 26 Try-its solved blind by both reviewers, in slices by unit; a separate slice for disclosure.
- `ci-local.sh --all-books`; PDF sample pages by eye.

## Phase E — the flags

`teaching_markers: true` and `try_its_complete: true` for both books in `books.yaml`, with the checks that they switch on: every introduced concept, 186 in both books, has its marker and its Try-it. Tried with both flags on: today exactly the concepts of aio-013 and of this plan are missing, and nothing else fails. The flags go on before the final full run of this plan, on a branch that holds aio-013.

## Out of scope

- `classification: confirmed`, which needs exporter code and a rule for the mock tests; variants of short answers; the errata and repair batch: later plans.
- Splitting pages to score torch-free halves; new problems; lesson text beyond the Try-its.

## Plan Review

### Round 1 (d1e0480, v1)
- **[codex] gpt-6.3-astra: REJECT.** Eight must-fix, four should-fix; all `[FIXED]` in v2. Counts confirmed: 148 practice items, 7 scored, 26 boxes, 186 concepts.
- **[opus] Opus 5.6: REJECT,** with trials and a concrete instance of every box. Six must-fix, six should-fix, three small; all `[FIXED]` in v2.
- Found by both: one box equal to a mock problem; bans wider than the words; invalid inputs in one role only; an example against the lesson's own condition; boxes that are arithmetic; the order of the plans.

### Round 2 (fba3703, v2)
- **[codex] gpt-6.3-astra: REJECT.** Nine of twelve closed; helpers under a loop ban, the Gaussian box and batches in the diffusion box `[FIXED]` in v3.
- **[opus] Opus 5.6: APPROVE WITH NITS.** All closed; eight points of wording `[FIXED]` in v3.

### Round 3 (adc1a5c, v3)
- **[codex] gpt-6.3-astra: REJECT** for one clause, `[FIXED]` in v4: the ban also sees unused methods of a class that the function uses, so the statements say so.

### Round 4 (v4): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** [opus] Opus 5.6 had approved v2; v3 and v4 change only what it or Codex asked for.

## Content Review

**Gate CLOSED (2026-12-31).** Codex gpt-6.1-terra in six slices, blind first, then two packets on the repairs and three on kinds, disclosure and neighbors; Opus 5.6 in two halves, blind first. All blind answers of both agree with the solutions: 7 scored items, 26 Try-its. Kinds and forms of all 148 practice items checked by both.

### Round 1 (353f6ff)
- **[codex] gpt-6.1-terra: REJECT** in five slices, APPROVE WITH NITS for B2-024. **[opus] Opus 5.6: APPROVE WITH NITS** for both halves.
- `[FIXED]` A program blind to one entry of the adjacency matrix passed (B2-021 p24); calls that do the same as banned ones (B2-019 p10); invalid inputs never tried in one role (B2-019 p06, found by the repair's own sweep).
- `[FIXED]` A second reading of what is stored (autoencoder box); a question that needed only an earlier unit (GAN box: it now asks about the discriminator); rules of Book 1 named with their place (three boxes); rounded terms that did not add up.
- `[WONTFIX]` Bans of B2-019 p07 and p10 that are wider than before: decided at the plan gate, and the statements say so. Spaces inside the brackets of a short answer: the same for every short answer of both books; it goes with the plan on variants.

### Round 2 (392d5b4)
- **[opus] Opus 5.6: APPROVE** for B2-022 to B2-024, **APPROVE WITH NITS** for B2-019 to B2-021 (one test value, `[FIXED]`).
- **[codex] gpt-6.1-terra: APPROVE** and **APPROVE WITH NITS** on the repairs; **APPROVE** on kinds of all items, on disclosure of the scored items, and on the nearest neighbors of all 26 boxes.

### Late repairs, after the gate had closed (192470d, 237683a, a5142f0 to c9b077c): CONSENSUS
The run in the browser's Python and the full gate asked for small changes; both reviewers read all of them.
- `[FIXED]` B2-021 p24: the statement allows NumPy, but the site gives an item only what its code imports; the given cell imports it. [codex must] Its worked report said that graph tokens are updated also when only one source is wrong; it names the contract that is not met. Statement, cases and scoring are as before.
- `[FIXED]` Two tables of B2-024: column widths only.
- **[codex] gpt-6.1-terra: REJECT,** then REJECT of the first wording, then **APPROVE** (c9b077c). **[opus] Opus 5.6: APPROVE WITH NITS** (its own solver and the worked one agree on 20,000 random traces).

## Post-Execution Report

**Done (2027-01-01).** `aio-dl`: 7 scored items and 26 Try-its, all solved blind by both reviewers, and the kinds of all 148 practice items checked. `teaching_markers` and `try_its_complete` are on for both books: 149 and 37 concepts, each with a marked section and a Try-it. With aio-013 the roll-out is complete: 222 scored items and 186 Try-its in both books.

- **Full gate, for both plans together (one branch):** `scripts/ci-local.sh --all-books` at `c9b077c`, **ALL GREEN** in 1 h 58 min: 1,276 and 3,322 tests passed, 437 problems in the register, mutation verifiers 5/5 three times, all notebooks and editions of both books. Later commits change only these reports.
- **Two full runs failed before it.** The first: four tests that list the files of B2-021 to B2-024 did not know the new ones. The second: two tables of B2-024 ran past the margin, by 9 and 6 pt; they have other column widths now.
- **Browser's Python** (node, in a py4kids worktree): 850 of 850 blocks and solutions and 317 of 317 items with cases in `aio-ml`; 25 of 25 and 13 of 13 in `aio-dl`. B2-021 p24 ran again after its last change. The slowest Check is C11 p17 with 5.7 s of processor time.
- **PDF:** seven pages of this book read by eye, the two repaired tables among them.

**Not done here:** no page was opened in a browser for these units (phone width, axe, a Check through the page), and nothing is deployed. Design 020: new AI content reaches students with the first AI release from the new setup; its plan holds these page checks.
