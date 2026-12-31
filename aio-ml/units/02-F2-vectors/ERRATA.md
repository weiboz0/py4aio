# F2-vectors Errata

## Practice p20 solution: the example pair did not have equal Euclidean sizes

**Corrected:** 2026-12-30 (Plan aio-009)

The discussion said that $(3, 3)$ and $(0.5, 4.24)$ have equal Euclidean sizes.
They do not: $3^2 + 3^2 = 18$, so the second entry must be $\sqrt{18 - 0.25} = \sqrt{17.75} \approx 4.21$.

The pair is now $(0.5, \sqrt{17.75}) \approx (0.5, 4.21)$, and its Manhattan size, about 4.71, is as printed before.
The check asserts both rounded values.
The three scenario answers are unaffected.
