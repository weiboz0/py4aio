# F6-svd-spectral Errata

## Practice p25: a scaffold line that could not run

**Corrected:** 2026-12-30 (Plan aio-009)

The scaffold line `lam_asc, Q_asc = ...` raised `TypeError`, because Python cannot unpack a single `...` into two names.
It now reads `lam_asc, Q_asc = ..., ...`.

The task, the solution and its answers are unaffected.

## Practice p07: the reorder could be skipped

**Corrected:** 2026-12-30 (Plan aio-010)

The problem asks for the eigenvalues in descending order, and `np.linalg.eig` already returned those of the old matrix, `[[6, 2], [1, 5]]`, as 7 and then 4.
A program without the reorder therefore passed.

The matrix is now `[[5, 2], [1, 6]]`, whose eigenvalues are returned as 4 and then 7, and the quadratic in task 3 follows it.
The statement now also says that the eigenvectors have unit length, which was checked but not said.
The answers 7 and 4 stay.

## Lesson 03, Checkpoint 3, and lesson 04, Checkpoints 7 to 9

**Corrected:** 2027-01-01 (Plan aio-016)

`Vt.T @ Vt` is the identity whenever `Vt` is square, also when the matrix has a low rank.
The noise floor of lesson 04 falls slowly; it is not flat.
Two checkpoint questions had more than one right answer, or an answer that did not fit its numbers.

## Practice p12 and p14: which shapes the functions take

**Corrected:** 2027-01-01 (Plan aio-016)

The text says now that both functions must work for other sizes too.

## Practice p07 to p10, p14, p17 and p21: right programs could be refused

**Corrected:** 2027-01-01 (Plan aio-016)

The check compared your result with the variables of the given cell.
A program that used one of them as scratch space after saving its results was refused.
The check now uses the given data itself.
