# F5-probability Errata

## Practice p21: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check recomputed both rates, so it showed the counting formula and the Bayes formula.
It now tests the two functions on small cases worked out by hand, which do not use the rain data.
The solution states both rates, $2/3$ and $8/11$, and its last cell keeps the recomputation.
No answer changed.

## Practice p22: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check wrote out both routes of the total-probability denominator.
It now compares the posterior with a simulated population, within 0.001, which catches a wrong route.
The solution states the exact posterior, $11/233$, and its last cell keeps the exact identity.
No answer changed.

## Practice p23: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed the squared-width sum and the exponent.
It now compares the student's own numbers with each other and with the printed option, and checks only the range of the sum.
The solution's last cell keeps the exact sum, 30, and the exact exponent, $12/5$, and now also asserts option B.
No answer changed.

## Practice p24: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed the Hoeffding bound, with its constant and its exponent.
It now checks the pinned draw, the counts, the means, the counted tail and the cap.
It does not confirm the bound itself: the solution states it, $2e^{-1.8}$, and the solution's last cell keeps the full comparison.
No answer changed.

## Practice p25: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed every requested rate, the bound and the decision.
It now compares the two posterior routes with each other, applies the decision rule to the student's own numbers, and rebuilds the simulation from the student's posterior.
The solution lists every value, and its last cell keeps the full comparison.
No answer changed.
