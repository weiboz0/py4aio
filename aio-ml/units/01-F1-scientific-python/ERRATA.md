# F1-scientific-python Errata

## Practice p11 solution: histogram bins did not match the totals

**Corrected:** 2026-12-30 (Plan aio-009)

The statement asks for bins that cover every possible total, 5 through 30.
The solution used `bins=26`, which cuts the *observed* range into 26 equal pieces.
The seeded totals run only from 6 to 29, so the bins were not one per total, and the check rebuilt the same wrong bins.

The solution now uses `bins=np.arange(4.5, 31.5)`, whose 27 edges put one bin around each total.
The check asserts those edges and compares each bar with the count of its total.

The trials, the summaries and the written answer are unaffected.

## Practice p13: `neighbors` was never defined

**Corrected:** 2026-12-30 (Plan aio-010)

Task C uses `neighbors`, but no task said what it is.
Task B now ends: call your function on `padded` and store the result as `neighbors`.

The solution already did this, and its answers are unaffected.
