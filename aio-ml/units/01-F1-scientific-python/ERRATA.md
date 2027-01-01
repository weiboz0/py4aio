# F1-scientific-python Errata

## Practice p11 solution: histogram bins did not match the totals

**Corrected:** 2026-12-30 (Plan aio-009)

The statement asks for one bin for each possible total, 5 through 30.
The solution's bins did not match the totals, and its check rebuilt the same wrong bins.

The solution's histogram now meets the requirement.
Its check tests the requirement itself, so any correct choice of bins passes, and it compares each bar with the count of its total.

The trials, the summaries and the written answer are unaffected.

## Practice p13: `neighbors` was never defined

**Corrected:** 2026-12-30 (Plan aio-010)

Task C uses `neighbors`, but no task said what it is.
Task B now ends: call your function on `padded` and store the result as `neighbors`.

The solution already did this, and its answers are unaffected.

## Lesson 01, the array Try-it: 64-bit integers in the browser

**Corrected:** 2027-01-01 (Plan aio-016)

The text names the type `np.int64`, because a plain `int` may give 32 bits in the browser.

## Practice p13: right programs could be refused

**Corrected:** 2027-01-01 (Plan aio-016)

The check compared your result with the variables of the given cell.
A program that used one of them as scratch space after saving its results was refused.
The check now uses the given data itself.
