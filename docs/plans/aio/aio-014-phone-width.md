# Plan aio-014 — Pages that fit a phone: long formulas, checklists and long words

**Status:** plan gate CLOSED on v4, content gate CLOSED (2026-12-31).
**Origin:** the site part of plan aio-008. Its phone-width test covers each lesson that has a Try-it, and F2, F4 and F5 failed it. The fault is older than that plan, and it is live.
**Repository:** py4kids only (page, styles, tests). No book content, runner or bundle schema. The plan file is mirrored to py4aio.
**Order:** the branch stands on the combined release of aio-006, 007 and 010. It merges before, or together with, aio-008's site part, whose full CI needs it.
**Autopilot** per AGENTS.md.

## What is wrong (measured 2026-12-31, all 335 pages of the six books)

At 360 px, 54 pages are wider than the screen, 38 at 390 px, so the whole page slides sideways. 12 of the 25 aio lesson pages show it as they open; the worst, B2-023, by 502 px.

1. **Inline formulas (312).** Chromium does not break a MathML formula across lines. In lists, paragraphs, closed answers, five checklist labels, two headings, and 35 table cells (these already scroll in `.table-wrap`).
2. **Checklists.** The label in `.self-check li` is a flex item that does not shrink, and the `fieldset` has a minimum width. The Python books have it too: five pages.
3. **Long words with slashes** in four practice statements: `.statement` has no `overflow-wrap`.

Display formulas and tables already scroll in their own box and stay as they are.

## Phase A — inline formulas break where printed mathematics breaks

Tried by the reviewer on 110 real aio pages at 360 px, all answers open: 23 too wide today, 0 with this phase and Phase B; on a wide line 0.00 px of change in Chromium.

**One formula for the reader, pieces for the eye.** A long inline formula is rendered as KaTeX's own default output does it, in two layers inside its `span.katex`:

- the **whole, unchanged `<math>`** with its annotation, visually hidden (the site's `.visually-hidden`, with `user-select: none`): the only thing that assistive technology and the search index see, as today;
- the **pieces**, `aria-hidden="true"` and `data-pagefind-ignore`: several `<math>` elements with `<wbr>` between them, without `xmlns` and without annotation. The browser wraps them like words, only where a line needs it.

So there is no script, no scroll box and no tab stop. Selecting and copying takes the pieces, whose text is the formula's glyphs, once.

**Where it breaks**

- At the top level: before a relation, after a comma, before a binary `+`, `−`, `·` (KaTeX writes `⋅`) or `×`. A piece is never only an operator, and never begins with a prefix sign that belongs to what stands before it.
- If a piece is still longer than the limit: the same places, one level down, inside plain parentheses or brackets. Never inside a fraction, root, script or matrix.
- KaTeX writes fences as flat siblings, so the splitter balances them itself: `(…)`, `[…]`, `\{…\}`, `\big(…\big)` (which has `fence="false" stretchy="true"`), `\lVert…\rVert`, `|x|` (written `<mi>∣</mi>`), closing fences that are the base of a script (`(x+y)^2`, `\|w\|_2^2`), and `\mid` and `\|` as separators (`KL(q\|p)`). **If a row does not balance, it is not split.**
- Every operator whose place in its row changes, at both ends of a piece, a sign after a comma included, gets the `form` that it had in the whole row.

**Which formulas:** those above an estimate of width: glyphs, with weights (a relation or binary operator counts about 2, a root sign adds about 1), because a plain count misses short but wide formulas such as `\lVert B\rVert_F^2 = 1+4+4+0+9+0 = 18`. The limit is the largest one that leaves no page too wide (by plain count at most 18, where F6 grows by 5.4% raw and 2.9% gzipped). Shorter formulas, formulas in table cells (they scroll in their box) and all of ACSL's stay byte-identical.

**Context.** `renderMath` sees only the TeX and is cached by it. Whether a formula stands in a table cell, and which punctuation follows it, is decided by a markdown-it rule on the tokens, outside that cache. The rule puts the last piece and the closing punctuation right after it into one `white-space: nowrap` span: today a full stop can fall alone onto the next line.

**What is left.** With the second level, the trials left one checklist label over by 2 px in isolation, and no page. There is no scroll box: if a later formula cannot break, the width test names it, and its author rewrites it or makes it a display formula.

**Script that reads a heading's text** (`practice.ts`, the item titles) must not see a split formula twice: titles stay unsplit.

## Phase B — checklists and long words

- `.self-check`: `min-inline-size: 0` on the fieldset and the label; `overflow-wrap: break-word` on the label.
- `.statement`: `overflow-wrap: break-word`. Not `anywhere`: that lets the columns of a table shrink to one letter (seen on `r2-001`).

## Phase C — verification (named)

- **Splitter, unit tests:** every kind of break and every fence above, with KaTeX's real output of rows 3, 61, 94, 191 and 244 of the measured table; refusal of unbalanced rows; the pieces joined give the old row; the hidden formula is byte-identical to today's; short formulas, table cells and the ACSL pages' four with math unchanged; punctuation.
- **Width, `e2e/phone-width.spec.ts`:** every page of the six books (lessons, reviews, practice with every item shown, overviews, cards, glossaries, references, notation, mock tests; slides in their reading form) at 360 and 390 px, `<details>` open and every answer file that carries mathematics put into the page. It fails on a page wider than the screen, **and on any visible inline formula that sticks out of the box of its line**, which a page can hide: every piece, and every formula that was not split, taken as one piece; without the hidden copies and without tables, which scroll. It compares the right edges of what is drawn (`mo`, `mi`, `mn`, `mtext`, `msqrt`), because a `<math>` box can be narrower than its glyphs. The limit of Phase A is chosen against this assertion and the weight limit together (rows 137, 237 and 243 of the table, with 14 to 16 glyphs, are too wide today).
  Cards are rendered by a script: the test puts **every** card definition with mathematics into the real card, front and back, at both widths, and asserts how many it saw; the same count guards the answer files. Its own timeout, sharded by book; measured in the trials at 20 s for 110 pages and one width.
- **Tables:** the CSS changes the height of no table at 360 px.
- **Nothing moved:** at 1280 px, against the unsplit rendering of the same build in the same page, every formula that stays on one line has the same width, height and baseline within 1 px, and so has each of its glyphs. Both versions are put in by the same script: Chromium draws upright single letters now and then in italics while a page loads, today already.
- **Other engines, by hand and recorded here:** the splitter's fixtures in Playwright's Firefox and WebKit: they wrap, keep the baseline, and lose nothing. Firefox may be narrower by some pixels in a few formulas (its operator spacing beside `\text`), which is accepted. A real Safari, a real iPhone and a real screen reader are not available here; the report says so.
- **Accessibility:** the accessibility tree has one math node for each formula, with the content of today; a checklist box keeps its name; axe is clean on one page with many split formulas; search finds and shows the same text for three formulas.
- **Python books and ACSL:** after the names of fingerprinted files are normalized, their HTML is the same as before.
- **Weight:** the HTML of the largest lesson (F6) grows by at most 5.5% raw and 3% gzipped.
- **Print and slides:** one printed page and the B2-023 deck are looked at; so are screenshots at 360 px of F5, B2-023, C10, `r2-001` and a practice page with a long label.
- vitest, tsc, the site suites, `ci-local.sh --all-books` (with aio-008's site part if both are ready), then deployment with it and one live look at phone width.

## Out of scope

- Shipping units or mock tests: none, so there is no content verification phase.
- Display formulas, tables, code, the slides' own layout.
- Rewriting formulas in the books.

## Plan Review

### Round 1 (v1)
- **[codex] gpt-6.3-astra: REJECT.** `[FIXED]` pieces alone break a formula apart for a screen reader (the whole formula stays, hidden); fences and operator forms in KaTeX's flat output; formulas that stick out while the page does not; table cells and the cache; engines other than Chromium; page kinds, fetched answers and timeouts; byte identity only after normalizing file names.
  `[WONTFIX]` a scroll box on every long formula instead: it moves baselines (all 17,026 formulas measured, up to 13.6 px, when put on every one), adds hundreds of tab stops, and cuts formulas in print.
- **[opus] Opus 5.6: REJECT**, after building a trial splitter; "the splitting idea is sound". `[FIXED]` M1 breaks one parenthesis level down; M2 `break-word`, not `anywhere`; M3 punctuation. S1 to S7 `[FIXED]`: no scroll box, weight, Firefox spacing, the sign after a comma, annotation and search, fetched answers, table cells.

### Round 2 (914133af, v2)
- **[codex] gpt-6.3-astra: REJECT.** Accessibility, operators and fences, byte identity: closed. Two gaps in the tests, `[FIXED]` in v3: formulas that were not split must be measured too; cards must be rendered one by one and counted.
- **[opus] Opus 5.6: APPROVE WITH NITS**, after a trial of the two layers on 85 pages: accessibility tree, label names and copied text as today, no overflow from the hidden layer, 0 pages too wide. N1 to N5 `[FIXED]` in v4: weights in the estimate and the weight limit, glyph edges in the width test, how to compare, headings read by a script, the existing hidden class.

### Round 3 (e4991e53, v3): CONSENSUS
- **[codex] gpt-6.3-astra: APPROVE.** Both blockers closed.

## Content Review

### Round 1 (788e8e02)

- **[codex] gpt-6.1-terra: REJECT.** All `[FIXED]`:
  1 a lone bar at the start or end of a row was taken for a separator; it separates only between two terms, otherwise the row is not split.
  2 the width test could pass on a wrong page or with nothing measured; it now checks the response, the address and the title of each page, the least number of formulas and answers for each book, and the formulas inside each card's own definition at both widths.
  3 "nothing moved" left out answers, cards and other page types, and the text beside a formula; it now covers all of them.
- **[opus] Opus 5.6: APPROVE WITH NITS**, if both specs pass on the final head with the least counts committed (they do). All `[FIXED]`:
  F2 the hidden formulas of a live slide counted toward the height of the document (863 px for 808 on a slide of B2-022): a live slide is now positioned, with a test. No other rule of the deck needs the old containing block.
  F3 no break after the comma inside a number (`10,000`); MathML does not keep the space of `1, 500`, so the TeX decides.
  F4 a sign after `/` is a prefix sign. F5 `\bigl(…\bigr)` has a size of its own and breaks like a plain parenthesis; `\left(` grows with its row and does not.

### Round 2 (4d3276df)

- **[codex] gpt-6.1-terra: REJECT.** Points 1 and 2 closed. 3 `[FIXED]`: "nothing moved" did not compare the formula's own box, so a space at the end of a formula that ends its paragraph would have passed.
  It now compares the sides, top, bottom and baseline of the whole formula, by the visible span around it and an empty inline block on each side.
  Proof that it bites: with a temporary space of 3 px at the end of each of the 162 split formulas that end their paragraph on one line, the new check reports all 162, at 3.00 px. Without it, 0.00 px everywhere.

### Round 3 (36cf5794): CONSENSUS
- **[codex] gpt-6.1-terra: APPROVE.** Point 3 closed.

## Post-Execution Report

**2026-12-31, branch `feature/aio-014-phone-width`.** Phases A, B and C are done as planned. No page of the six books is wider than the screen at 360 or 390 px.

- **Build measured:** this branch's code with the exported content of aio-008's site part (`wt-roll1k`, 8fd2c3bc), so F2 to F5 have their Try-its. The branch's own content was not exported and built.
- **Splitter:** `site/src/lib/math-split.ts`. **The limit is 24**, about digits: the weights are fitted to the 312 measured formulas (a relation 3, a binary operator 2.3, a sum sign 3, a capital 1.5). 24 is the largest whole number that passes; at 25 a heading of B2-022 sticks out by 7 px.

| Check | Result | How |
|---|---|---|
| Width | 0 pages too wide, 0 formulas sticking out | `phone-width.spec.ts`: 329 pages, 68 answers, 62 cards front and back, at 360 and 390 px. It fails on the build before this plan. |
| Nothing moved | at most 0.00 px | `math-split.spec.ts` at 1280 px: all 112 aio pages with their answers, and 124 sides of cards; 886 split formulas, 688 of them on one line; each formula's box and baseline, every glyph, the paragraph's box and 5,146 lines of text beside them |
| Tables | 0 of 107 changed height | by hand, 139 practice, review and mock-test pages at 360 px, the three new rules on and off. No committed test covers this. |
| Accessibility | the same tree and the same copied text | `math-split.spec.ts`: F6 lesson and practice, B2-023 practice with a split formula in a checkbox label; axe (WCAG 2.2 AA) clean on F6 |
| Search | the same results and text | by hand, "Cov", "Frobenius", "eigenvalue", old build against new |
| Python books, USACO, ACSL | identical | 2,256 HTML and JSON files, the names of fingerprinted files normalized |
| Weight of F6 | +4.87% raw, +2.91% gzipped | the limits are 5.5% and 3%. F5 grows most, by 7.6% and 3.6%. |
| Slides | none of 39 scrolls sideways | by hand, the decks of B2-023 and F6 at 1280 and 360 px |

**Other engines, by hand** (Playwright's builds, 565 different formulas): no glyph is lost, all wrap, line heights stay.

- WebKit: every width is exact. In one formula a large bracket sits 3 px differently.
- Firefox 132: 37 formulas are narrower, by up to 19 px (below).

**Other suites, on 3ef9ce8b:** vitest 1,017 passed, `tsc` clean, both new specs 19 passed; `aio` 10, `aio-tryits` 12 (its two phone tests failed before this plan), `a11y` 48, `journey` 4.
Before the review's fixes also `program-cases` 11, `sections` 18, `concept-strip` 7 and `pager` 26.

**Departures from the plan**

1. An operator that is the base of a script (`‖w‖²`) does not get the `form` it had in the whole row. With it Firefox is exact, but WebKit, the engine of iPhones, adds 9 px for each such bar. Without it WebKit and Chromium are exact, and Firefox leaves out space that it puts beside such a bar in the whole formula.
2. A row in `\left(…\right)` is never broken inside, because these brackets grow with their row.

**Known and accepted**

- After a short formula a full stop can still fall alone onto the next line: short formulas stay byte-identical.
- Three formulas in Chromium and four in WebKit do not fit a line of 223 px, such as `f(x)=\sum_k w_k\exp(-(x-c_k)^2/(2s_k^2))`. In Chromium they fit where they stand; the page test did not run in WebKit.
- The tables on `r2-001` have columns one letter wide. That is older: `.block` has `overflow-wrap: anywhere`, and the old build measures the same.

**Not run:** `ci-local.sh`, the Python site suites, the offline tests, the browser specs not named here, a real Safari, iPhone or screen reader, the deployment and the live look.
