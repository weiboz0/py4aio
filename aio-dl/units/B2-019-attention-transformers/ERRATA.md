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
It now names `TypeError` for a nonnumeric dtype and `ValueError` for every other invalid input.
The solution already raised these, and its check now tests them.
