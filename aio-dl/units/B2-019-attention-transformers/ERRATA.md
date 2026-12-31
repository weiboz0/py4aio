# B2-019-attention-transformers Errata

## Practice p09: statement and solution returned different things

**Corrected:** 2026-12-30 (Plan aio-009)

The statement asked `sinusoidal_table` to return `(table, positioned)`, but the function has no access to `X`, and the solution returned only the table.

The function returns the table alone, and `positioned = X + table` is a separate top-level result.
The statement also allows `np.empty`, which the solution uses, and names the exceptions: `TypeError` for a size that is not an integer, `ValueError` for any other invalid size.
The solution's code is unchanged; its check now tests the exceptions.

## Practice p06: unnamed exceptions

**Corrected:** 2026-12-30 (Plan aio-009)

The statement demanded input validation without naming the exceptions.
It now names `TypeError` for a nonnumeric dtype and `ValueError` for every other invalid input, a complex dtype included.
The solution already raised these, except that it accepted complex arrays and dropped their imaginary parts; it now rejects them.
Its check tests every case.

## Practice p11: the scaffold gave the answer away

**Corrected:** 2026-12-30 (Plan aio-009)

The scaffold computed the expected weights and output with the whole masked attention in NumPy.
It now holds the two expected arrays as numbers.
The solution's answer check recomputes both arrays independently in NumPy.
No answer changed.
