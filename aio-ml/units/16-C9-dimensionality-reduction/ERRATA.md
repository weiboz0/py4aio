# C9-dimensionality-reduction Errata

## Practice p20 and p21: check cells that gave the answer

**Corrected:** 2026-12-30 (Plan aio-009)

The check cells of both statements contained the whole requested computation: the covariance, its spectral decomposition, the SVD (p21) and the projectors.

They now check shapes, the score-variance identity at fixed vectors, the relations that the claims state, and, in p20, that no sampled direction has a larger variance.
Each solution keeps the full reference check in a separate last cell.
No answer changed.

## Session 2 and practice p22 to p24: requirements that were not taught

**Corrected:** 2026-12-30 (Plan aio-009)

The three problems require an atomic `fit`, finite checks on the covariance and on what `eigh` returns, and variance ratios scaled by the largest eigenvalue.
Session 2's own `NumpyPCA` did none of these: it set `mean_` before the rest was validated, checked only its input, and summed the raw eigenvalues.
A student who followed the lesson could not pass the checks.

Session 2 now teaches all three, and its class computes locally, checks, and assigns the four arrays last.
A short demonstration shows a failed refit and an overflowing sum.

The problems and their solutions are unchanged.
