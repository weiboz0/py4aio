# C4-classical-ml-practice Errata

## Practice p06 and p20: no row lay on the threshold

**Corrected:** 2026-12-30 (Plan aio-010)

Both problems ask for rows strictly above a threshold, 67.0 °C in p06 and 0.7 g in p20.
No row had exactly that value, so `>=` gave the same answers as `>`.

The thresholds are now 66.92 °C and 0.698 g, which occur in the data.
Every correct answer stays: 18 hot machines, 14 of them faulty, and 33 heavy beans, 28 of them `cava`.
With `>=` the counts are 19 and 15, and 35 and 29.

## Practice p07: other methods gave the same predictions

**Corrected:** 2026-12-30 (Plan aio-010)

With the old seed, 1-NN, 3-NN and 5-NN with Manhattan distance all gave the same `preds` as the 5-NN that the problem asks for.
A `train_acc_k1` computed with k = 5 was also right by accident.

The seed is now 20260852.
Each of the three other methods now gives different `preds`, and k = 5 gives a different training accuracy.
The solution states the new answers.

## Practice p16: another machine

**Corrected:** 2026-12-30 (Plan aio-010)

The problem asked about machine 0, which was a poor example for the comparison in part (d).

It now asks about machine 7, with the other 59 machines as the training set and a given mask `rest` that selects them.
The solution states the new neighbor labels, votes, `col_stds` and class means.

## Practice p21: what `val_acc` is

**Corrected:** 2027-01-01 (Plan aio-016)

The text asked for a `float` and did not say which one.
It is the accuracy of the pipeline on the validation rows, not rounded, and the check now compares it.

## Practice p05, p16, p18 and p21: right programs could be refused

**Corrected:** 2027-01-01 (Plan aio-016)

The check compared your result with the variables of the given cell.
A program that used one of them as scratch space after saving its results was refused.
The check now uses the given data itself.
