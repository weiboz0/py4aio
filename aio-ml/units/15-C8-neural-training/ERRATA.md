# C8-neural-training Errata

## Practice p09 solution: a banned comprehension

**Corrected:** 2026-12-30 (Plan aio-009)

The statement gives zero points for loops or comprehensions, and the solution converted its five inputs with a list comprehension.
It now uses five explicit `np.asarray` calls.

The results and the checks are unaffected.
