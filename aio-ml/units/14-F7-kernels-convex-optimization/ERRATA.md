# F7-kernels-convex-optimization Errata

## Practice p11 to p18 and p20: check cells that gave the answer

**Corrected:** 2026-12-30 (Plan aio-009)

The check cell in each of these statements computed what the student was asked to derive:

- p11, p13, p15 and p17: the Gram, feature and candidate matrices;
- p12: the closed-form gradient;
- p14 and p18: the dual function and the KKT residual formulas;
- p16: both derivatives;
- p20: the constraint values, the active set and the stationarity formula.

The statements now check shapes, types, the relations that the task itself states, and tests on sampled points: central differences for a gradient, and sampled feasible points for an optimum.
These checks are weaker in places.
For example, p20 accepts any negative value for the inactive constraint, and p14 and p18 accept a multiplier that is off by about 0.01.
Each solution therefore keeps the full reference check, in a separate last cell, and pins the exact values.

No answer changed.
In the p20 solution, one term of the stationarity line had the wrong sign; it is corrected, and the sum is unchanged.

## Practice p06: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check compared the student's matrix with a one-line reference, which is the whole answer.
It now compares every entry with a value worked out by hand.
The solution's last cell keeps the comparison with the formula.
No answer changed.

## Practice p07: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check computed the requested `lam`, so it showed the call that gives it.
It now compares `lam` with a smallest eigenvalue worked out by hand, and has one more fixture, `[[-3, 1], [1, -3]]`, whose two eigenvalues are both negative.
The solution's last cell keeps the comparison with the eigenvalue solver.
No answer changed.

## Practice p10: the check cell gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The check contained a complete reference implementation of the five residuals.
It now compares each residual with a value worked out by hand.
The solution's last cell keeps the reference implementation and applies it to every case.
No answer changed.
