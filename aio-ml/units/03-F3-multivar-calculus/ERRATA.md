# F3-multivar-calculus Errata

## Practice p18: a tie, and only one tied point accepted

**Corrected:** 2026-12-30 (Plan aio-009)

The statement asked for "the" flattest grid point, and the check accepted only one point.
The smallest gradient size is tied, so another correct answer failed.

The statement now asks for *a* point with the smallest gradient size and says that any tied point counts.
The solution explains the tie, and its check accepts every tied point.
`steep_norm` is unaffected.

## Lesson 02, Checkpoint 8, answer 2: two ratios upside down

**Corrected:** 2027-01-01 (Plan aio-016)

Dropping only the 2 gives a ratio of 1/2, and dropping only the 1/N gives 40.

## Practice p09, p10, p14, p17 and p18: right programs could be refused

**Corrected:** 2027-01-01 (Plan aio-016)

The check compared your result with the variables of the given cell.
A program that used one of them as scratch space after saving its results was refused.
The check now uses the given data itself.
