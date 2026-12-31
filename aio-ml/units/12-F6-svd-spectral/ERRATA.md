# F6-svd-spectral Errata

## Practice p25: a scaffold line that could not run

**Corrected:** 2026-12-30 (Plan aio-009)

The scaffold line `lam_asc, Q_asc = ...` raised `TypeError`, because Python cannot unpack a single `...` into two names.
It now reads `lam_asc, Q_asc = ..., ...`.

The task, the solution and its answers are unaffected.
