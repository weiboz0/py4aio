"""Mistakes that students make in C4; read by `cases-check`, never run.

Design 019 D5 leaves labels, votes, accuracies, counts and a chosen k of Sets B and C to the checklist,
so no part sees a mistake that changes only these, and none is listed here: an accuracy measured on the
training rows, a second split without stratify (p11), candidates that are not scaled or a refit on part
of the rows (p11), a tie given to the largest k (p11), a vote on raw distances (p14, p16), or
wrong selected columns (p22).
"""

MISTAKES = {
    "C4-p05": [
        ("the cells are counted, not the rows", "int(df.shape[0])", "int(df.size)"),
        ("the columns are sorted by name", "df[FEATURES]", "df[sorted(FEATURES)]"),
        ("shares instead of counts", ".value_counts()", ".value_counts(normalize=True)"),
    ],
    "C4-p06": [
        ("the healthy machines are counted", '(sensors["status"] == "faulty")', '(sensors["status"] != "faulty")'),
        ("the denominator is every machine, not the hot ones", '(hot["status"] == "faulty").mean()',
         '(hot["status"] == "faulty").sum() / len(sensors)'),
        ("the two columns change places", '["temp_c", "vibration_mm_s"]', '["vibration_mm_s", "temp_c"]'),
        ("the threshold counts as greater", 'sensors["temp_c"] > 66.92', 'sensors["temp_c"] >= 66.92'),
    ],
    "C4-p07": [
        ("the farthest rows vote", "[:, :k]", "[:, -k:]"),
        ("the number of neighbors is fixed", "[:, :k]", "[:, :5]"),
        ("the function measures Manhattan distance", "((X_tr[None, :, :] - X_q[:, None, :]) ** 2)",
         "np.abs(X_tr[None, :, :] - X_q[:, None, :])"),
        ("d2 holds distances, not their squares", "((X_train[None, :, :] - X_query[:, None, :]) ** 2).sum(axis=2)",
         "np.sqrt(((X_train[None, :, :] - X_query[:, None, :]) ** 2).sum(axis=2))"),
    ],
    "C4-p08": [
        ("sample instead of population standard deviation", "X_tr.std(axis=0)", "X_tr.std(axis=0, ddof=1)"),
        ("the test rows are scaled with their own statistics", "(X_te - mu) / sd",
         "(X_te - X_te.mean(axis=0)) / X_te.std(axis=0)"),
        ("the mean comes from all rows", "X_tr.mean(axis=0)", "np.vstack([X_tr, X_te]).mean(axis=0)"),
        ("the last test row instead of the first", "Z_test[0]", "Z_test[-1]"),
    ],
    "C4-p09": [
        ("the split is not stratified", ", stratify=y", ""),
        ("the pipeline is fitted on all rows", "pipe.fit(X_tr, y_tr)", "pipe.fit(X, y)"),
    ],
    "C4-p11": [
        ("the first split is not stratified", ", stratify=y\n", "\n"),
        ("the split's four results are unpacked in the wrong order", "X_tmp, X_te, y_tmp, y_te =",
         "X_te, X_tmp, y_te, y_tmp ="),
    ],
    "C4-p14": [
        ("the rows are not permuted", "X[perm[:70]], y[perm[:70]]", "X[:70], y[:70]"),
        ("the labels do not follow the permutation", "y[perm[:70]]", "y[:70]"),
        ("the test rows are scaled with their own statistics", "(X_te - mu) / sd",
         "(X_te - X_te.mean(axis=0)) / X_te.std(axis=0)"),
        ("sample instead of population standard deviation", "X_tr.std(axis=0)", "X_tr.std(axis=0, ddof=1)"),
    ],
    # C4-p15 is `self`: the parts left would score only the split, a line that its statement prints.
    "C4-p16": [
        ("machine 7 stays among the training rows", "X_rest, y_rest = Xs[rest], ys[rest]", "X_rest, y_rest = Xs, ys"),
        ("sample instead of population standard deviation", "X_rest.std(axis=0)", "X_rest.std(axis=0, ddof=1)"),
        ("the deviations include machine 7", "X_rest.std(axis=0)", "Xs.std(axis=0)"),
    ],
    "C4-p18": [
        ("the square root is forgotten", "np.sqrt(num / den)", "num / den"),
        ("the last grid point before the flip", "np.argmax(d2_A_grid < d2_B_grid)",
         "np.argmax(d2_A_grid < d2_B_grid) - 1"),
        ("the ratio is upside down", "sigma[1] / sigma[0]", "sigma[0] / sigma[1]"),
        ("the Manhattan threshold divides by a sum", "(B[0] - A[0])", "(B[0] + A[0])"),
    ],
    "C4-p20": [
        ("the second condition is forgotten", '((beans["mass_g"] > 0.698) & (beans["species"] == "cava"))',
         '(beans["mass_g"] > 0.698)'),
        ("total mass instead of mean mass by species", '.groupby("species")["mass_g"].mean()',
         '.groupby("species")["mass_g"].sum()'),
        ("the largest value of another column", 'beans["moisture_pct"].max()', 'beans["length_mm"].max()'),
        ("rows and columns change places", "n_rows = int(beans.shape[0])", "n_rows = int(beans.shape[1])"),
        ("the threshold counts as greater", 'n_heavy = int((beans["mass_g"] > 0.698)', 'n_heavy = int((beans["mass_g"] >= 0.698)'),
    ],
    "C4-p21": [
        ("a sum instead of a product", 'derived["ridge_temp_c"] * derived["soil_moisture_pct"]',
         'derived["ridge_temp_c"] + derived["soil_moisture_pct"]'),
        ("the table that was passed in is changed", "derived = frame.copy()", "derived = frame"),
        ("the pipeline is fitted on all rows", "pipe.fit(X_tr, y_tr)", "pipe.fit(X, y)"),
    ],
    "C4-p22": [
        ("the pipeline is fitted on all rows", "pipe.fit(X_tr, y_tr)", "pipe.fit(X, y)"),
    ],
}
