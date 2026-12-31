# C1-ml-fundamentals Errata

## Practice p14: no cutoff flags nothing

**Corrected:** 2026-12-30 (Plan aio-010)

Part (b) said that some cutoffs flag nothing.
Every cutoff is a midpoint between two training readings, so it always flags at least the largest one.

The statement now asks only to guard against zero denominators, and the solution says that none occurs here.
The code and the answers are unaffected.
