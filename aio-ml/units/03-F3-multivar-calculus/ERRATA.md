# F3-multivar-calculus Errata

## Practice p18: two flat points, only one accepted

**Corrected:** 2026-12-30 (Plan aio-009)

The statement asked for "the" flattest grid point, and the check accepted only $(-3, 0)$.
The gradient size is the same at $(-3, 0)$ and $(3, 0)$, because $\tanh^2 x$ is even, so a correct answer of $(3, 0)$ failed.

The statement now asks for *a* point with the smallest gradient size and says that any tied point counts.
The solution explains both points, and its check accepts either.
`steep_norm` is unaffected.
