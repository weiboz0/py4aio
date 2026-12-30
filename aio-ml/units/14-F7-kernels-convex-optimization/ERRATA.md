# F7-kernels-convex-optimization Errata

## Practice p11 to p18 and p20: check cells that gave the answer

**Corrected:** 2026-12-30 (Plan aio-009)

The check cell in each of these statements computed what the student was asked to derive:

- p11, p13, p15 and p17: the Gram, feature and candidate matrices;
- p12: the closed-form gradient;
- p14 and p18: the dual function and the KKT residual formulas;
- p16: both derivatives;
- p20: the constraint values, the active set `[True, False]` and the stationarity formula.

The statements now check shapes, types, the relations that the task itself states, and tests on sampled points: central differences for a gradient, and sampled feasible points for an optimum.
These checks are weaker in places.
For example, p20 accepts any negative value for the inactive constraint, and p14 and p18 accept a multiplier that is off by about 0.01.
Each solution therefore keeps the full reference check, in a separate last cell, and pins the exact values.

No answer changed.
In the p20 solution, the term $\lambda_2 g_2'(1)$ of the stationarity line was written $-0(-1)$; it is $+0(-1)$, and the sum is still zero.
