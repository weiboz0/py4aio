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

## Practice p16: the two protocols gave the same vote

**Corrected:** 2026-12-30 (Plan aio-010)

The problem asks students to compare the quality of the raw and the scaled vote.
For machine 0 both votes were the same, so the comparison showed little.

The problem now asks about machine 7, with the other 59 machines as the training set and a given mask `rest` that selects them.
The two votes now differ.
The solution states the new neighbor labels, votes, `col_stds` and class means.
