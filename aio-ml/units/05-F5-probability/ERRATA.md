# F5-probability Errata

## Practice p13: how to sample unequal probabilities

**Corrected:** 2026-12-31 (Plan aio-008)

Part (c) said to sample "as in p06", but p06 has equally likely sectors and this problem does not.
It now says that the lookup table must be adapted to the probabilities.
The data and the answers are unchanged.


## Practice p21: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check recomputed both rates, so it showed the counting formula and the Bayes formula.
It now tests the two functions on small cases worked out by hand, which do not use the rain data.
The solution states both rates, and its last cell keeps the recomputation.
No answer changed.

## Practice p22: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check wrote out both routes of the total-probability denominator.
It now compares the posterior with a simulated population, within 0.001, which catches a wrong route.
The solution states the exact posterior, and its last cell keeps the exact identity.
No answer changed.

## Practice p23: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed the squared-width sum and the exponent.
It now compares the student's own numbers with each other and with the printed option, and checks only the range of the sum.
The solution's last cell keeps the exact sum and the exact exponent, and now also asserts the correct option.
No answer changed.

## Practice p24: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed the Hoeffding bound, with its constant and its exponent.
It now checks the pinned draw, the counts, the means, the counted tail and the cap.
It does not confirm the bound itself: the solution states it, and the solution's last cell keeps the full comparison.
No answer changed.

## Practice p25: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed every requested rate, the bound and the decision.
It now compares the two posterior routes with each other, applies the decision rule to the student's own numbers, and rebuilds the simulation from the student's posterior.
The solution lists every value, and its last cell keeps the full comparison.
No answer changed.

## Practice p20 and p21: the check cells told too much

**Corrected:** 2027-01-01 (Plan aio-016)

The checks of p20 held the products that lead to both answers, and an example in p21 had an answer's value.
p20 checks the form only, and p21 uses other examples.
No answer changed.
