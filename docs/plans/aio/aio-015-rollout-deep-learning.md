# Plan aio-015 — Roll-out 5: the deep-learning book, and the two completeness flags

**Status:** plan gate, v1.
**Spec:** design 019 v6 D3 to D9 and §3; the mechanisms of aio-006 and aio-007; the Condition and Rules of aio-008, the swept rules and sliced gate of aio-011, and what aio-012 settled bind here.
**Repository:** py4aio only. By design 020 no new AI content goes into py4kids; the page side comes with the first AI release from the shared website.
**Needs first:** aio-012 merged. Independent of aio-013 but for phase E.
**Autopilot** per AGENTS.md.

## Goal

| Unit of `aio-dl` | Scored items | Rows that change | Try-its, all short answers |
|---|---|---|---|
| B2-019 attention | 6 | 4 | done |
| B2-020 transformers and language models | 0 | – | 8 |
| B2-021 vision, graphs | 1 | 1 | 4 |
| B2-022 autoencoders, Gaussians | 0 | – | 5 |
| B2-023 GANs, diffusion | 0 | – | 3 |
| B2-024 practice and projects | 0 | – | 6 |
| | **7** | **5** | **26** |

Torch does not run on the page. Nearly all practice here needs it, so it keeps its self-check, and every new Try-it is a short answer that needs no torch: 26 concepts get one.
All 7 references passed with trial sets in CPython and in the browser's Python. No package-bound item can be scored without splitting its page; that is a follow-up.
**This plan is public** and says what is done, not what an answer is.

## Phase A — rows and statements

| Item | Trouble | Decision |
|---|---|---|
| B2-019 p07, p10 | `.T` and loops are only checklist lines | banned in the scope that the statement gives: the editor for `.T`, inside the functions for loops |
| B2-019 p08, p09 | predicates refuse lists; values on rounding boundaries | `np.asarray`; other widths; 8 decimals |
| B2-019 p23 | a typed result passes | the names sentence; the two given arrays vary |
| B2-021 p24 | three traces fixed in prose | the function also works for other traces of this form; six traces with other sizes and other faulty nodes |

Unchanged: B2-019 p06. Its row and the others pass the swept rules: every argument changed, every row and entry compared, invalid inputs in every role, no shipped text that tells an answer.

## Phase B — cases

One case author for the 7 items, one independent solver, as in aio-012.

## Phase C — Try-its

Statements by two authors (B2-020 with B2-021; B2-022 to B2-024), strict judgment by an independent solver, then solutions.

**New tasks**

| Try-it | Clash | New task |
|---|---|---|
| 020 learned-token-embedding | Checkpoint 1B | backwards: from the output matrix to the IDs |
| 020 language-transformer | Checkpoint 1A, p23, mock | backwards: from the logits' shape and the size of the table to all four sizes |
| 020 causal-language-modeling | p04, Checkpoint 3 | one token of a row changes: which logit gets another target, and the first logit that may change |
| 020 task-design | Checkpoints 1A, 2A, 7A | padded predictions: the share of right tokens and the share of faultless sentences |
| 021 vision-transformers | p01, p13 | from one pixel to its token and its place in the flattened patch |
| 021 unet | Checkpoints 2A, 2B | three halvings: which input sides work without padding |
| 022 autoencoder | Checkpoint 1A, p04 | from how many rows on do codes and decoder together take less room than the rows |
| 022 variational-autoencoder | Checkpoint 4A, p16 | an encoder that puts everything on one value: how far the bound lies below the evidence |
| 023 GAN | Checkpoint 1A | a generator and a threshold discriminator on the line: how many of each kind are judged wrong |
| 023 stable-diffusion | Checkpoint 6A, p05 | the shrink factor, and how often encoder, denoiser and decoder run for one new picture |
| 024 gpu-colab-l4-workflow | Checkpoints 1A, 1B, p02 | an alias kept before the move, a rebound name, a tensor made in `forward`, a registered one: which are on the GPU |
| 024 mixture-parameter-regression | Checkpoint 1A, p11 | four parameter lists: which describe the given function, and which one is canonical |

**Clearer form, same idea** (numbers and truth values instead of words): 020 embedding training, masked language modeling, pretraining objectives, fine-tuning; 021 graph; 022 KL; 023 DDPM; 024 experiment design.
**As planned:** 021 detection; 022 Gaussian, reparameterization; 024 evaluation, pseudo-labels, inverse problem.

**Rules for short answers, from aio-012's gate:**
- a number, a truth value or a tuple, in one form, with the rounding stated;
- no other answer under a reading that the text permits: every size, mode, default and starting state that matters is said;
- no column and no single sum settles it; a student who skipped the section cannot answer;
- the verify cell runs without torch and computes the answer; where torch can run the situation, the judge runs it once outside the page;
- no two in one lesson part ask for the same kind of sum.

Near a Set B or C problem, so judged first: 020 causal language modeling (p14, p18, p23), 021 U-Net (p15, p23), 022 KL (p03), 024 experiment design (p22, p24).

## Phase D — verification (named)

- `cases-check`, `teaching-check`, `parity-audit`, hygiene, prereq (qualified `aio-ml:` contracts) and coverage checks for `aio-dl`; both runtimes by the harness of aio-013.
- Content gate: kinds and forms of all practice items of the book; 7 scored items and 26 Try-its solved blind by both reviewers, in slices by unit; a separate slice for disclosure.
- `ci-local.sh --all-books`; PDF sample pages by eye.

## Phase E — the flags, when aio-013 and this plan are both complete

`teaching_markers: true` and `try_its_complete: true` for both books in `books.yaml`, with the checks that they switch on: every introduced concept, 186 in both books, has its marker and its Try-it. The plan that merges second carries this phase.

## Out of scope

- `classification: confirmed`, which needs exporter code and a rule for the mock tests; variants of short answers; the errata and repair batch: later plans.
- Splitting pages to score torch-free halves; new problems; lesson text beyond the Try-its.

## Plan Review
