"""Mistakes that students make in C1; read by `cases-check`, never run.

Mistakes in `overall_accuracy` (p13), in the test metrics (p14, p20), and in the labels and accuracies of p20
are not here. Those answers have few plausible values, so design 019 D5 keeps them on the checklist, and no part
sees them.
"""

MISTAKES = {
    "C1-p02": [
        ("the labels are shuffled on their own", "X[order], y[order]", "X[order], y[rng.permutation(len(y))]"),
        ("the labels are not shuffled", "X[order], y[order]", "X[order], y"),
        ("the test set is the first four examples", "X_shuf[12:], y_shuf[12:]", "X_shuf[:4], y_shuf[:4]"),
    ],
    "C1-p03": [
        ("an unknown length is always called species 0", "table.get(float(v), majority)", "table.get(float(v), 0)"),
        ("the memorizer's table is built from the test beetles",
         "accuracy(y_test,  memorizer_predict(X_train, y_train, X_test))",
         "accuracy(y_test,  memorizer_predict(X_test, y_test, X_test))"),
        ("the cutoff is chosen on the test beetles", "t = choose_threshold(X_train, y_train)",
         "t = choose_threshold(X_test, y_test)"),
        ("the candidates are the lengths, not the midpoints", "candidates = (s[:-1] + s[1:]) / 2",
         "candidates = s"),
    ],
    "C1-p04": [
        ("precision and recall change places", "precision = TP / (TP + FP)\nrecall    = TP / (TP + FN)",
         "precision = TP / (TP + FN)\nrecall    = TP / (TP + FP)"),
        ("false positives and false negatives change places", "FP = int(np.sum((y_true == 0) & (y_pred == 1)))",
         "FP = int(np.sum((y_true == 1) & (y_pred == 0)))"),
        ("accuracy counts the positives only", "(TP + TN) / (TP + TN + FP + FN)", "TP / (TP + TN + FP + FN)"),
    ],
    "C1-p05": [
        ("F1 is the plain mean of precision and recall",
         "2 * precision_b * recall_b / (precision_b + recall_b)", "(precision_b + recall_b) / 2"),
        ("precision and recall change places", "precision_b = TP_b / (TP_b + FP_b)",
         "precision_b = TP_b / (TP_b + FN_b)"),
        ("accuracy counts the caught defects only", "(TP_b + TN_b) / 200", "TP_b / 200"),
    ],
    "C1-p06": [
        ("precision divides by the row sums", "diag / C.sum(axis=0)", "diag / C.sum(axis=1)"),
        ("recall divides by the column sums", "diag / C.sum(axis=1)", "diag / C.sum(axis=0)"),
        ("macro-F1 weights each class by its size", "f1_per_class.mean()",
         "np.sum(f1_per_class * C.sum(axis=1)) / C.sum()"),
    ],
    "C1-p10": [
        ("precision and recall change places", "return float(precision), float(recall)",
         "return float(recall), float(precision)"),
        ("false positives and false negatives change places", "return TP, FP, FN, TN", "return TP, FN, FP, TN"),
        ("F1 is the plain mean of precision and recall", "2 * precision * recall / (precision + recall)",
         "(precision + recall) / 2"),
    ],
    "C1-p11": [
        ("each class is weighted by its size", "float(f1.mean())", "float(np.sum(f1 * cm.sum(axis=1)) / cm.sum())"),
        ("the pooled accuracy is returned", "float(f1.mean())", "float(diag.sum() / cm.sum())"),
        ("the F1 of the mean precision and the mean recall", "2 * precision * recall / (precision + recall)",
         "2 * precision.mean() * recall.mean() / (precision.mean() + recall.mean()) * np.ones(len(cm))"),
        ("both ratios divide by the row sums", "diag / cm.sum(axis=0)", "diag / cm.sum(axis=1)"),
    ],
    "C1-p13": [
        ("rows and columns of the table change places", "C[actual, predicted] += 1", "C[predicted, actual] += 1"),
        ("precision divides by the row sums", "diag / C.sum(axis=0)", "diag / C.sum(axis=1)"),
        ("macro-F1 weights each class by its size", "float(f1_per_class.mean())",
         "float(np.sum(f1_per_class * C.sum(axis=1)) / C.sum())"),
    ],
    "C1-p14": [
        ("the readings are not sorted", "s = np.sort(X_train)", "s = X_train"),
        ("recall divides by the flagged parts", "TPs / (TPs + FNs)", "TPs / np.maximum(flagged, 1)"),
        ("the readings below the cutoff are flagged", "X_train[None, :] >= thresholds[:, None]",
         "X_train[None, :] < thresholds[:, None]"),
        ("precision divides by all examples", "TPs / np.maximum(flagged, 1)", "TPs / len(X_train)"),
        ("F1 is the plain mean of precision and recall",
         "2 * precisions * recalls / np.maximum(pr_sum, 1e-12)", "pr_sum / 2"),
        ("the best cutoff is the one with the highest precision", "np.argmax(f1s)", "np.argmax(precisions)"),
    ],
    "C1-p16": [
        ("the labels are not shuffled", "X[order], y[order]", "X[order], y"),
        ("the data is not shuffled at all", "np.random.default_rng(seed).permutation(len(X))", "np.arange(len(X))"),
        ("the seed is fixed inside the function", "default_rng(seed)", "default_rng(20260804)"),
        ("the pieces come back in another order",
         "return (X_shuf[:n_train], y_shuf[:n_train],\n            X_shuf[n_train:], y_shuf[n_train:])",
         "return (X_shuf[:n_train], X_shuf[n_train:],\n            y_shuf[:n_train], y_shuf[n_train:])"),
    ],
    "C1-p17": [
        ("the values are not sorted", "s = np.sort(values)", "s = values"),
        ("the cut is one place too early", "return s[:k + 1], s[k + 1:]", "return s[:k], s[k:]"),
        ("the cut is in the middle", "int(np.argmax(np.diff(s)))", "len(s) // 2 - 1"),
    ],
    "C1-p18": [
        ("the baseline is always the negative fraction", "max(pos_frac, 1 - pos_frac)", "1 - pos_frac"),
        ("recall divides by the positive calls", "recall = TP / (TP + FN)", "recall = TP / max(TP + FP, 1)"),
        ("F1 is the plain mean of precision and recall", "2 * precision * recall / (precision + recall)",
         "(precision + recall) / 2"),
        ("accuracy counts the positives only", "(TP + TN) / n", "TP / n"),
    ],
    "C1-p20": [
        ("the test set overlaps the training set", "X[60:], y[60:]", "X[30:60], y[30:60]"),
        ("the cutoff is chosen on the test readings", "acc = np.mean((X_train >= t).astype(int) == y_train)",
         "acc = np.mean((X_test >= t).astype(int) == y_test)"),
        ("the last candidate is kept, not the best", "t = best_t", "t = float(candidates[-1])"),
        ("the candidates are the readings, not the midpoints", "candidates = (s[:-1] + s[1:]) / 2",
         "candidates = s"),
    ],
    "C1-p22": [
        ("the biggest gap decides the cut", "return s[:best_k], s[best_k:], best_cost",
         "best_k = int(np.argmax(np.diff(s))) + 1\n    return s[:best_k], s[best_k:], best_cost"),
        ("squared distances are summed", "np.sum(np.abs(left - left.mean())) + np.sum(np.abs(right - right.mean()))",
         "np.sum((left - left.mean()) ** 2) + np.sum((right - right.mean()) ** 2)"),
        ("the last cut is never tried", "range(1, len(s))", "range(1, len(s) - 1)"),
        ("the first cut is never tried", "range(1, len(s))", "range(2, len(s))"),
        ("the spread of one group is left out", " + np.sum(np.abs(right - right.mean()))", ""),
    ],
    "C1-p23": [
        ("the gap has the wrong sign", "train_acc - test_acc", "test_acc - train_acc"),
        ("the gap has no sign", "train_acc - test_acc", "abs(train_acc - test_acc)"),
        ("the fraction of errors is returned", "np.mean(y_train == pred_train)", "np.mean(y_train != pred_train)"),
    ],
}
