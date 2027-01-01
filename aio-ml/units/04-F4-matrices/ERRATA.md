# F4-matrices Errata

## Practice p14: the words could shut out the pair that is asked for

**Corrected:** 2026-12-31 (Plan aio-008)

Part (b) asked for the largest |cosine| "below the exact-1 diagonal".
Two rows that lie on one line also have a |cosine| of 1, and with rounding it can come out as exactly 1.0.
Read word for word, the limit then left out the very pair that the problem looks for.

The statement now compares all pairs with i < j and leaves out only the diagonal.
The data, the solution and its answers are unchanged.

## Practice p16: covariance before it is taught, and a hint that was the answer

**Corrected:** 2027-01-01 (Plan aio-016)

Question (c) compared with covariance, which a later unit teaches; it compares with the dot product now.
The hint of (a) printed the whole line.

## Practice p09 and p14: right programs could be refused

**Corrected:** 2027-01-01 (Plan aio-016)

The check compared your result with the variables of the given cell.
A program that used one of them as scratch space after saving its results was refused.
The check now uses the given data itself.
