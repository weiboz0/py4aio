"""Independent solutions of C12-classical-models, written from the statements and lessons alone."""

SOLUTIONS = {
    "C12-p06": [("opus", '''\
def _numbers(value):
    try:
        array = np.asarray(value, dtype=np.float64)
    except (TypeError, ValueError) as exc:
        raise ValueError("not a numeric array") from exc
    if array.size == 0:
        raise ValueError("empty")
    if not np.isfinite(array).all():
        raise ValueError("not finite")
    return array


def stable_sigmoid(z):
    z = _numbers(z)
    out = np.empty_like(z)
    up = z >= 0
    out[up] = 1.0 / (1.0 + np.exp(-z[up]))
    e = np.exp(z[~up])
    out[~up] = e / (1.0 + e)
    return out


def mean_bce_from_logits(z, y):
    z, y = _numbers(z), _numbers(y)
    if z.shape != y.shape:
        raise ValueError("shapes differ")
    if not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("labels must be 0 or 1")
    return float(np.mean(np.maximum(z, 0) - y * z + np.log1p(np.exp(-np.abs(z)))))


probe_z_p06 = np.array([-10000.0, -3.0, 0.0, 3.0, 10000.0], dtype=np.float64)
probe_y_p06 = np.array([0.0, 1.0, 0.0, 1.0, 1.0], dtype=np.float64)
probabilities_p06 = stable_sigmoid(probe_z_p06)
loss_p06 = mean_bce_from_logits(probe_z_p06, probe_y_p06)
'''), ("opus: both branches through exp(-|z|) and np.where, with the checks inline", '''\
def stable_sigmoid(z):
    z = np.asarray(z)
    if not (np.issubdtype(z.dtype, np.floating) or np.issubdtype(z.dtype, np.integer)):
        raise ValueError("numeric input only")
    if z.size == 0 or not np.all(np.isfinite(z)):
        raise ValueError("nonempty and finite input only")
    small = np.exp(-np.abs(z.astype(np.float64)))
    return np.asarray(np.where(z >= 0, 1.0, small) / (1.0 + small), dtype=np.float64)


def mean_bce_from_logits(z, y):
    z, y = np.asarray(z), np.asarray(y)
    for a in (z, y):
        if a.dtype.kind not in "iuf":
            raise ValueError("numeric input only")
        if a.size == 0:
            raise ValueError("empty input")
        if np.isnan(a).any() or np.isinf(a).any():
            raise ValueError("finite input only")
    if z.shape != y.shape:
        raise ValueError("one label for each logit")
    if ((y != 0) & (y != 1)).any():
        raise ValueError("a label is neither 0 nor 1")
    terms = np.maximum(z, 0) - y * z + np.log1p(np.exp(-abs(z)))
    return float(terms.sum() / terms.size)


probe_z_p06 = np.array([-10000.0, -3.0, 0.0, 3.0, 10000.0], dtype=np.float64)
probe_y_p06 = np.array([0.0, 1.0, 0.0, 1.0, 1.0], dtype=np.float64)
probabilities_p06 = stable_sigmoid(probe_z_p06)
loss_p06 = mean_bce_from_logits(probe_z_p06, probe_y_p06)
''')],
    "C12-p07": [("opus", '''\
def _sigmoid(z):
    out = np.empty_like(z)
    up = z >= 0
    out[up] = 1.0 / (1.0 + np.exp(-z[up]))
    e = np.exp(z[~up])
    out[~up] = e / (1.0 + e)
    return out


def train_logistic(X, y, learning_rate=0.2, steps=300):
    X, y = np.asarray(X), np.asarray(y)
    if X.dtype != np.float64 or y.dtype != np.float64:
        raise ValueError("X and y must be float64")
    if X.ndim != 2 or X.shape[0] < 2 or X.shape[1] < 1 or y.shape != (X.shape[0],):
        raise ValueError("shapes")
    if not np.isfinite(X).all() or not np.isin(y, (0.0, 1.0)).all():
        raise ValueError("values")
    if isinstance(steps, bool) or not isinstance(steps, (int, np.integer)) or steps <= 0:
        raise ValueError("steps")
    if not np.isfinite(learning_rate) or learning_rate <= 0:
        raise ValueError("learning_rate")
    n, d = X.shape
    w, b = np.zeros(d), 0.0
    losses = np.zeros(steps)
    for k in range(steps):
        z = X @ w + b
        losses[k] = np.mean(np.maximum(z, 0) - y * z + np.log1p(np.exp(-np.abs(z))))
        r = _sigmoid(z) - y
        grad_w, grad_b = X.T @ r / n, r.mean()
        w = w - learning_rate * grad_w
        b = b - learning_rate * grad_b
    return {"w": w, "b": float(b), "losses": losses}


result_p07 = train_logistic(X_p07, y_p07)
'''), ("opus: one parameter vector with a column of ones, and only the checks that the words name", '''\
def train_logistic(X, y, learning_rate=0.2, steps=300):
    if getattr(X, "dtype", None) != np.float64 or getattr(y, "dtype", None) != np.float64:
        raise ValueError("dtype")
    if X.ndim != 2 or y.ndim != 1:
        raise ValueError("rank")
    N, D = X.shape
    if N < 2 or D < 1 or len(y) != N:
        raise ValueError("size")
    if not np.all(np.isfinite(X)):
        raise ValueError("X is not finite")
    if not np.all((y == 0) | (y == 1)):
        raise ValueError("labels")
    if learning_rate <= 0 or steps <= 0:
        raise ValueError("hyperparameters")
    A = np.hstack([X, np.ones((N, 1))])
    theta = np.zeros(D + 1)
    losses = []
    for _ in range(steps):
        z = A @ theta
        losses.append((np.maximum(z, 0) - y * z + np.log1p(np.exp(-np.abs(z)))).mean())
        small = np.exp(-np.abs(z))
        p = np.where(z >= 0, 1.0, small) / (1.0 + small)
        theta -= learning_rate * (A.T @ (p - y)) / N
    return {"w": theta[:-1], "b": float(theta[-1]), "losses": np.array(losses)}


result_p07 = train_logistic(X_p07, y_p07)
''')],
    "C12-p08": [("opus", '''\
def hinge_step(X, t, w, b, C, learning_rate):
    X, t, w = np.asarray(X), np.asarray(t), np.asarray(w)
    for a in (X, t, w):
        if a.dtype != np.float64 or not np.isfinite(a).all():
            raise ValueError("arrays must be finite float64")
    if X.ndim != 2 or X.shape[0] < 1 or X.shape[1] < 1:
        raise ValueError("X must be a nonempty matrix")
    if t.shape != (X.shape[0],) or w.shape != (X.shape[1],):
        raise ValueError("shapes")
    if not np.isin(t, (-1.0, 1.0)).all():
        raise ValueError("labels must be -1 or 1")
    for value in (b, C, learning_rate):
        number = np.asarray(value)
        if number.ndim != 0 or number.dtype.kind not in "iuf" or not np.isfinite(number):
            raise ValueError("b, C and learning_rate must be finite numbers")
    if C <= 0 or learning_rate <= 0:
        raise ValueError("C and learning_rate must be positive")
    margins = t * (X @ w + b)
    active = margins < 1.0
    scale = C / len(t)
    grad_w = w - scale * (X[active].T @ t[active])
    grad_b = -scale * t[active].sum()
    return {
        "objective": float(0.5 * (w @ w) + C * np.maximum(0, 1 - margins).mean()),
        "margins": margins, "active": active, "grad_w": grad_w, "grad_b": float(grad_b),
        "w_next": w - learning_rate * grad_w, "b_next": float(b - learning_rate * grad_b)}


result_p08 = hinge_step(X_p08, t_p08, w_p08, b_p08, C=1.5, learning_rate=0.1)
'''), ("opus: the mask as factors 0 and 1, and only the checks that the words name", '''\
def hinge_step(X, t, w, b, C, learning_rate):
    if any(getattr(a, "dtype", None) != np.float64 for a in (X, t, w)):
        raise ValueError("float64 arrays")
    if X.ndim != 2 or t.shape != X.shape[:1] or w.shape != X.shape[1:]:
        raise ValueError("shapes (N,D), (N,), (D,)")
    if not (np.isfinite(X).all() and np.isfinite(w).all() and np.isfinite([b, C, learning_rate]).all()):
        raise ValueError("finite values")
    if not (abs(t) == 1).all():
        raise ValueError("labels")
    if not (C > 0 and learning_rate > 0):
        raise ValueError("positive scalars")
    N = X.shape[0]
    margins = (X @ w + b) * t
    active = margins < 1.0
    pull = np.where(active, t, 0.0)
    grad_w = w - C * (pull @ X) / N
    grad_b = float(-C * pull.sum() / N)
    hinge = np.where(active, 1.0 - margins, 0.0)
    objective = float(np.sum(w ** 2) / 2 + C * hinge.sum() / N)
    return dict(objective=objective, margins=margins, active=active, grad_w=grad_w, grad_b=grad_b,
                w_next=w - learning_rate * grad_w, b_next=float(b) - learning_rate * grad_b)


result_p08 = hinge_step(X_p08, t_p08, w_p08, b_p08, C=1.5, learning_rate=0.1)
''')],
    "C12-p09": [("opus", '''\
def fit_kernel_svc(X_train, y_train, X_probe):
    X_train, y_train, X_probe = np.asarray(X_train), np.asarray(y_train), np.asarray(X_probe)
    for M in (X_train, X_probe):
        if M.dtype != np.float64 or M.ndim != 2 or not np.isfinite(M).all():
            raise ValueError("features must be a finite float64 matrix")
    if X_train.shape[1] != X_probe.shape[1] or X_train.shape[1] < 1 or len(X_probe) < 1:
        raise ValueError("feature or probe count")
    if y_train.shape != (len(X_train),) or not np.issubdtype(y_train.dtype, np.integer):
        raise ValueError("labels must be whole numbers of shape (N,)")
    if not np.array_equal(np.unique(y_train), [0, 1]):
        raise ValueError("labels must be 0 and 1, both present")
    model = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=4.0, gamma=1.25))
    model.fit(X_train, y_train)
    svc = model.named_steps["svc"]
    probes = model.named_steps["standardscaler"].transform(X_probe)
    squared = ((svc.support_vectors_[:, None, :] - probes[None, :, :]) ** 2).sum(axis=2)
    manual = svc.dual_coef_[0] @ np.exp(-svc._gamma * squared) + svc.intercept_[0]
    return {"model": model, "predictions": model.predict(X_probe),
            "scores": model.decision_function(X_probe), "support_indices": svc.support_,
            "manual_scores": manual}


result_p09 = fit_kernel_svc(X_train_p09, y_train_p09, X_probe_p09)
'''), ("opus: one probe at a time, scaled by hand, and only the checks that the words name", '''\
def fit_kernel_svc(X_train, y_train, X_probe):
    for M in (X_train, X_probe):
        if getattr(M, "dtype", None) != np.float64 or M.ndim != 2:
            raise ValueError("float64 matrices")
        if not np.all(np.isfinite(M)):
            raise ValueError("finite matrices")
    if X_train.shape[1] != X_probe.shape[1]:
        raise ValueError("feature counts differ")
    if X_probe.shape[0] == 0:
        raise ValueError("no probe")
    if getattr(y_train, "dtype", np.dtype(float)).kind not in "iu":
        raise ValueError("integer labels")
    if y_train.shape != (X_train.shape[0],):
        raise ValueError("label shape")
    if set(y_train.tolist()) != {0, 1}:
        raise ValueError("binary labels, both present")
    pipe = make_pipeline(StandardScaler(), SVC(kernel="rbf", C=4.0, gamma=1.25)).fit(X_train, y_train)
    scaler, svc = pipe[0], pipe[-1]
    manual_scores = []
    for row in (X_probe - scaler.mean_) / scaler.scale_:
        k = np.exp(-svc._gamma * np.sum((svc.support_vectors_ - row) ** 2, axis=1))
        manual_scores.append(np.sum(svc.dual_coef_[0] * k) + svc.intercept_[0])
    return dict(model=pipe, predictions=pipe.predict(X_probe), scores=pipe.decision_function(X_probe),
                support_indices=svc.support_.astype(np.int64), manual_scores=np.array(manual_scores))


result_p09 = fit_kernel_svc(X_train_p09, y_train_p09, X_probe_p09)
''')],
    "C12-p10": [("opus", '''\
def _gini(y):
    p = np.unique(y, return_counts=True)[1] / len(y)
    return 1.0 - np.sum(p ** 2)


def best_gini_split(X, y):
    parent, n = _gini(y), len(y)
    best = None
    for j in range(X.shape[1]):
        values = np.unique(X[:, j])
        for threshold in (values[:-1] + values[1:]) / 2:
            left = X[:, j] <= threshold
            n_left = left.sum()
            if n_left in (0, n):
                continue
            weighted = n_left / n * _gini(y[left]) + (n - n_left) / n * _gini(y[~left])
            key = (float(weighted), j, float(threshold))
            if best is None or key < best:
                best = key
    if best is None or parent - best[0] <= 1e-12:
        return None
    return {"feature": best[1], "threshold": best[2], "weighted_impurity": best[0],
            "gain": float(parent - best[0])}


split_p10 = best_gini_split(X_p10, y_p10)
'''), ("opus: exact fractions of whole counts, updated along each sorted column", '''\
from fractions import Fraction


def best_gini_split(X, y):
    N, D = X.shape
    classes, code = np.unique(y, return_inverse=True)
    total = [int(c) for c in np.bincount(code)]
    parent = 1 - Fraction(sum(c * c for c in total), N * N)
    best = None
    for feature in range(D):
        order = np.argsort(X[:, feature], kind="stable")
        column = X[order, feature]
        left = [0] * len(classes)
        for i in range(N - 1):
            left[code[order[i]]] += 1
            if column[i] == column[i + 1]:
                continue
            right = [a - b for a, b in zip(total, left)]
            kept = (Fraction(sum(c * c for c in left), i + 1)
                    + Fraction(sum(c * c for c in right), N - i - 1))
            impurity = 1 - kept / N
            if best is None or impurity < best[0]:
                best = (impurity, feature, float((column[i] + column[i + 1]) / 2))
    if best is None or best[0] >= parent:
        return None
    return dict(feature=best[1], threshold=best[2], weighted_impurity=float(best[0]),
                gain=float(parent - best[0]))


split_p10 = best_gini_split(X_p10, y_p10)
''')],
    "C12-p11": [("opus", '''\
def _gini(y):
    p = np.unique(y, return_counts=True)[1] / len(y)
    return 1.0 - np.sum(p ** 2)


def _best_split(X, y):
    best = None
    for j in range(X.shape[1]):
        values = np.unique(X[:, j])
        for threshold in (values[:-1] + values[1:]) / 2:
            left = X[:, j] <= threshold
            if left.all() or not left.any():
                continue
            weighted = left.mean() * _gini(y[left]) + (~left).mean() * _gini(y[~left])
            key = (float(weighted), j, float(threshold))
            if best is None or key < best:
                best = key
    return best


def _whole(value):
    return isinstance(value, (int, np.integer)) and not isinstance(value, bool)


def _matrix(X):
    X = np.asarray(X)
    if X.dtype != np.float64 or X.ndim != 2 or not np.isfinite(X).all():
        raise ValueError("X must be a finite float64 matrix")
    return X


def fit_depth_limited_tree(X, y, max_depth=2, min_samples_split=2):
    X, y = _matrix(X), np.asarray(y)
    if len(X) < 1 or X.shape[1] < 1:
        raise ValueError("empty X")
    if y.shape != (len(X),) or not np.issubdtype(y.dtype, np.integer):
        raise ValueError("y must hold one whole number for each row")
    if not _whole(max_depth) or max_depth < 0:
        raise ValueError("max_depth")
    if not _whole(min_samples_split) or min_samples_split < 1:
        raise ValueError("min_samples_split")

    def grow(rows, depth):
        labels, counts = np.unique(y[rows], return_counts=True)
        leaf = {"prediction": int(labels[counts.argmax()])}
        if len(labels) == 1 or depth == max_depth or len(rows) < min_samples_split:
            return leaf
        best = _best_split(X[rows], y[rows])
        if best is None or _gini(y[rows]) - best[0] <= 1e-12:
            return leaf
        _, feature, threshold = best
        left = X[rows, feature] <= threshold
        return {"feature": feature, "threshold": threshold,
                "left": grow(rows[left], depth + 1), "right": grow(rows[~left], depth + 1)}

    return grow(np.arange(len(X)), 0)


def predict_tree(tree, X):
    X = _matrix(X)
    out = np.empty(len(X), dtype=np.int64)
    for i, row in enumerate(X):
        node = tree
        while "prediction" not in node:
            node = node["left"] if row[node["feature"]] <= node["threshold"] else node["right"]
        out[i] = node["prediction"]
    return out


tree_p11 = fit_depth_limited_tree(X_p11, y_p11)
predictions_p11 = predict_tree(tree_p11, X_p11)
'''), ("opus: exact fractions, masks in the prediction, and only the checks that the words name", '''\
from fractions import Fraction


def check_matrix(X):
    if getattr(X, "dtype", None) != np.float64 or X.ndim != 2:
        raise ValueError("a float64 matrix")
    if not np.all(np.isfinite(X)):
        raise ValueError("finite values")


def squares(y):
    counts = np.unique(y, return_counts=True)[1]
    return sum(int(c) ** 2 for c in counts)


def fit_depth_limited_tree(X, y, max_depth=2, min_samples_split=2):
    check_matrix(X)
    if getattr(y, "dtype", np.dtype(float)).kind not in "iu" or y.shape != (X.shape[0],):
        raise ValueError("integer labels of shape (N,)")
    if X.shape[0] == 0:
        raise ValueError("no rows")
    if not isinstance(max_depth, (int, np.integer)) or max_depth < 0:
        raise ValueError("max_depth is a whole number from 0")
    try:
        positive = bool(min_samples_split > 0)
    except TypeError as exc:
        raise ValueError("min_samples_split is a positive number") from exc
    if not positive:
        raise ValueError("min_samples_split is positive")
    return build(X, y, max_depth, min_samples_split)


def build(X, y, depth_left, min_samples_split):
    n = len(y)
    names, counts = np.unique(y, return_counts=True)
    leaf = {"prediction": min(int(a) for a, c in zip(names, counts) if c == counts.max())}
    if len(names) == 1 or depth_left == 0 or n < min_samples_split:
        return leaf
    # The least weighted impurity is the greatest sum of squares / size over the two children.
    best_kept, best = Fraction(squares(y), n), None
    for feature in range(X.shape[1]):
        values = np.unique(X[:, feature])
        for low, high in zip(values[:-1], values[1:]):
            threshold = (low + high) / 2
            left = X[:, feature] <= threshold
            a = int(left.sum())
            if a == 0 or a == n:
                continue
            kept = Fraction(squares(y[left]), a) + Fraction(squares(y[~left]), n - a)
            if kept > best_kept:
                best_kept, best = kept, (feature, float(threshold), left)
    if best is None:
        return leaf
    feature, threshold, left = best
    return {"feature": feature, "threshold": threshold,
            "left": build(X[left], y[left], depth_left - 1, min_samples_split),
            "right": build(X[~left], y[~left], depth_left - 1, min_samples_split)}


def predict_tree(tree, X):
    check_matrix(X)
    if "prediction" in tree:
        return np.full(len(X), tree["prediction"], dtype=np.int64)
    left = X[:, tree["feature"]] <= tree["threshold"]
    return np.where(left, predict_tree(tree["left"], X), predict_tree(tree["right"], X))


tree_p11 = fit_depth_limited_tree(X_p11, y_p11)
predictions_p11 = predict_tree(tree_p11, X_p11)
''')],
    "C12-p12": [("opus", '''\
def fit_seeded_forest(X_train, y_train, X_probe):
    X_train, y_train, X_probe = np.asarray(X_train), np.asarray(y_train), np.asarray(X_probe)
    for M in (X_train, X_probe):
        if M.dtype != np.float64 or M.ndim != 2 or M.size == 0 or not np.isfinite(M).all():
            raise ValueError("features must be a finite float64 matrix")
    if X_train.shape[1] != X_probe.shape[1]:
        raise ValueError("feature counts differ")
    if y_train.shape != (len(X_train),) or not np.issubdtype(y_train.dtype, np.integer):
        raise ValueError("labels must be whole numbers of shape (N,)")
    if not np.array_equal(np.unique(y_train), [0, 1]):
        raise ValueError("labels must be 0 and 1, both present")
    model = RandomForestClassifier(n_estimators=25, max_depth=4, max_features="sqrt",
                                   bootstrap=True, random_state=20260804)
    model.fit(X_train, y_train)
    members = np.vstack([tree.predict(X_probe) for tree in model.estimators_]).astype(np.int64)
    return {"model": model, "predictions": (members.sum(axis=0) > 12).astype(np.int64),
            "probabilities": model.predict_proba(X_probe), "member_predictions": members,
            "feature_importances": model.feature_importances_}


result_p12 = fit_seeded_forest(X_train_p12, y_train_p12, X_probe_p12)
'''), ("opus: a count of each label, mean member probabilities, and only the checks that the words name", '''\
def fit_seeded_forest(X_train, y_train, X_probe):
    for M in (X_train, X_probe):
        if getattr(M, "dtype", None) != np.float64 or M.ndim != 2 or not np.all(np.isfinite(M)):
            raise ValueError("finite float64 matrices")
    if X_train.shape[1] != X_probe.shape[1]:
        raise ValueError("feature counts")
    if getattr(y_train, "dtype", np.dtype(float)).kind not in "iu" or y_train.shape != X_train.shape[:1]:
        raise ValueError("integer labels, one for each row")
    if set(np.unique(y_train).tolist()) != {0, 1}:
        raise ValueError("binary labels with both classes")
    forest = RandomForestClassifier(n_estimators=25, max_depth=4, max_features="sqrt",
                                    bootstrap=True, random_state=20260804).fit(X_train, y_train)
    member_predictions = np.array([t.predict(X_probe) for t in forest.estimators_])
    predictions = []
    for votes in member_predictions.T:
        labels, counts = np.unique(votes, return_counts=True)
        predictions.append(int(labels[np.argmax(counts)]))
    probabilities = np.mean([t.predict_proba(X_probe) for t in forest.estimators_], axis=0)
    return dict(model=forest, predictions=np.array(predictions), probabilities=probabilities,
                member_predictions=member_predictions, feature_importances=forest.feature_importances_)


result_p12 = fit_seeded_forest(X_train_p12, y_train_p12, X_probe_p12)
''')],
    "C12-p13": [("opus", '''\
def lloyd_kmeans(X, initial_centroids, max_iter=100, tol=1e-10):
    X, centroids = np.asarray(X), np.asarray(initial_centroids)
    for M in (X, centroids):
        if M.dtype != np.float64 or M.ndim != 2 or M.shape[1] < 1 or not np.isfinite(M).all():
            raise ValueError("finite float64 matrices")
    n, k = len(X), len(centroids)
    if X.shape[1] != centroids.shape[1] or not 1 <= k <= n:
        raise ValueError("sizes")
    if isinstance(max_iter, bool) or not isinstance(max_iter, (int, np.integer)) or max_iter < 1:
        raise ValueError("max_iter")
    if isinstance(tol, bool) or not isinstance(tol, (int, float, np.number)) or not 0 <= tol < np.inf:
        raise ValueError("tol")
    trace, previous = [], None
    for _ in range(max_iter):
        squared = ((X[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        labels = squared.argmin(axis=1).astype(np.int64)
        distance = squared[np.arange(n), labels]
        for j in range(k):
            counts = np.bincount(labels, minlength=k)
            if counts[j] == 0:
                labels[np.where(counts[labels] >= 2, distance, -1.0).argmax()] = j
        updated = np.array([X[labels == j].mean(axis=0) for j in range(k)])
        trace.append(((X - updated[labels]) ** 2).sum())
        movement = np.sqrt(((updated - centroids) ** 2).sum(axis=1)).max()
        same = previous is not None and np.array_equal(labels, previous)
        centroids, previous = updated, labels
        if same or movement <= tol:
            break
    return labels, centroids, np.array(trace, dtype=np.float64)


labels_p13, centroids_p13, objective_trace_p13 = lloyd_kmeans(
    X_p13, initial_centroids_p13
)
'''), ("opus: row by row, sums and counts per cluster, and only the checks that the words name", '''\
def lloyd_kmeans(X, initial_centroids, max_iter=100, tol=1e-10):
    for M in (X, initial_centroids):
        if getattr(M, "dtype", None) != np.float64 or M.ndim != 2 or not np.all(np.isfinite(M)):
            raise ValueError("finite float64 matrix")
    N, D = X.shape
    k = initial_centroids.shape[0]
    if initial_centroids.shape[1] != D or k < 1 or k > N:
        raise ValueError("centroid shape")
    if not isinstance(max_iter, (int, np.integer)) or max_iter <= 0:
        raise ValueError("max_iter")
    try:
        good = np.isfinite(tol) and tol >= 0
    except TypeError as exc:
        raise ValueError("tol") from exc
    if not good:
        raise ValueError("tol")

    centroids = initial_centroids.copy()
    old_labels = np.full(N, -1)
    objective_trace = []
    for step in range(max_iter):
        labels = np.zeros(N, dtype=np.int64)
        far = np.zeros(N)
        for i in range(N):
            d2 = np.sum((centroids - X[i]) ** 2, axis=1)
            labels[i] = np.argmin(d2)
            far[i] = d2[labels[i]]
        sizes = [int(np.sum(labels == j)) for j in range(k)]
        while 0 in sizes:
            hole = sizes.index(0)
            donors = [i for i in range(N) if sizes[labels[i]] >= 2]
            row = min(donors, key=lambda i: (-far[i], i))
            sizes[labels[row]] -= 1
            sizes[hole] += 1
            labels[row] = hole
        sums = np.zeros((k, D))
        np.add.at(sums, labels, X)
        new = sums / np.array(sizes)[:, None]
        objective_trace.append(sum(float(np.sum((X[i] - new[labels[i]]) ** 2)) for i in range(N)))
        moved = max(float(np.linalg.norm(new[j] - centroids[j])) for j in range(k))
        centroids = new
        if np.array_equal(labels, old_labels) or moved <= tol:
            break
        old_labels = labels
    return labels, centroids, np.array(objective_trace)


labels_p13, centroids_p13, objective_trace_p13 = lloyd_kmeans(
    X_p13, initial_centroids_p13
)
''')],
    "C12-p18": [("opus", '''\
def fit_linear_comparison(X_train, y_train, X_validation):
    logistic = make_pipeline(StandardScaler(), LogisticRegression(
        C=1.0, solver="lbfgs", max_iter=1000, random_state=20260804))
    svm = make_pipeline(StandardScaler(), SVC(kernel="linear", C=1.0))
    logistic.fit(X_train, y_train)
    svm.fit(X_train, y_train)
    probabilities = logistic.predict_proba(X_validation)[:, 1]
    svm_scores = svm.decision_function(X_validation)
    return {
        "logistic_pipeline": logistic,
        "svm_pipeline": svm,
        "logistic_probabilities": probabilities,
        "logistic_scores": logistic.decision_function(X_validation),
        "logistic_predictions": (probabilities >= 0.5).astype(np.int64),
        "svm_scores": svm_scores,
        "svm_predictions": (svm_scores >= 0).astype(np.int64),
    }


comparison_p18 = fit_linear_comparison(X_train_p18, y_train_p18, X_validation_p18)
for name in ("logistic_pipeline", "svm_pipeline"):
    fitted = comparison_p18[name].named_steps["standardscaler"]
    assert np.allclose(fitted.mean_, X_train_p18.mean(axis=0))
    assert np.allclose(fitted.scale_, X_train_p18.std(axis=0))
logistic_accuracy_p18 = float(np.mean(comparison_p18["logistic_predictions"] == y_validation_p18))
svm_accuracy_p18 = float(np.mean(comparison_p18["svm_predictions"] == y_validation_p18))
logistic_brier_p18 = float(np.mean((comparison_p18["logistic_probabilities"] - y_validation_p18) ** 2))
t_validation_p18 = 2 * y_validation_p18 - 1
svm_margins_p18 = t_validation_p18 * comparison_p18["svm_scores"]
svm_mean_hinge_p18 = float(np.maximum(0.0, 1.0 - svm_margins_p18).mean())
comparison_axes_p18 = (
    "Objective: logistic regression minimizes cross-entropy plus an L2 penalty, the SVM half the squared "
    "norm plus the hinge loss. Output: the first gives a modeled probability, the second a signed score, "
    "which is not a probability. Calibration: the Brier score judges the probabilities; the scores have "
    "only margins and hinge loss. Boundary: both are linear. Scaling: both penalties depend on it, and the "
    "scaler saw training rows only. Validation: one fixed split for both, nothing tuned on it.")
'''), ("opus: the metrics from the definitions, and the scores from the fitted coefficients", '''\
def fit_linear_comparison(X_train, y_train, X_validation):
    fitted = [make_pipeline(StandardScaler(), model).fit(X_train, y_train) for model in (
        LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000, random_state=20260804),
        SVC(kernel="linear", C=1.0))]
    scores = []
    for pipe in fitted:
        scaler, linear = pipe[0], pipe[1]
        Z = (X_validation - scaler.mean_) / scaler.scale_
        scores.append(Z @ linear.coef_[0] + linear.intercept_[0])
    p = fitted[0].predict_proba(X_validation)[:, 1]
    return dict(logistic_pipeline=fitted[0], svm_pipeline=fitted[1], logistic_probabilities=p,
                logistic_scores=scores[0], logistic_predictions=np.where(p >= 0.5, 1, 0).astype(np.int64),
                svm_scores=scores[1], svm_predictions=np.where(scores[1] >= 0, 1, 0).astype(np.int64))


comparison_p18 = fit_linear_comparison(X_train_p18, y_train_p18, X_validation_p18)
M = len(y_validation_p18)
logistic_accuracy_p18 = int(np.sum(comparison_p18["logistic_predictions"] == y_validation_p18)) / M
svm_accuracy_p18 = int(np.sum(comparison_p18["svm_predictions"] == y_validation_p18)) / M
errors = comparison_p18["logistic_probabilities"] - y_validation_p18
logistic_brier_p18 = float(errors @ errors / M)
t_validation_p18 = np.where(y_validation_p18 == 1, 1, -1).astype(np.int64)
svm_margins_p18 = np.where(t_validation_p18 == 1, comparison_p18["svm_scores"], -comparison_p18["svm_scores"])
svm_mean_hinge_p18 = float(sum(max(0.0, 1.0 - m) for m in svm_margins_p18) / M)
comparison_axes_p18 = """
Both models draw a straight line and were fitted on the same scaled training rows; the validation rows
only measured them. Logistic regression minimizes mean cross-entropy with a penalty and gives
probabilities, whose calibration the Brier score checks. The SVM minimizes hinge loss with a norm penalty
and gives signed scores: I report margins and hinge loss for it and read no probability from them.
"""
''')],
    "C12-p19": [("opus", '''\
def tree_bag_variance_audit(X_train, y_train, X_validation, y_validation):
    trees, bags = [], []
    for r in range(12):
        seed = 20260804 + r
        rows = np.random.default_rng(seed).integers(0, 120, size=120)
        settings = dict(criterion="gini", splitter="best", max_depth=None, min_samples_split=2,
                        min_samples_leaf=1, min_weight_fraction_leaf=0.0, max_features=None,
                        random_state=seed, max_leaf_nodes=None, min_impurity_decrease=0.0,
                        class_weight=None, ccp_alpha=0.0)
        trees.append(DecisionTreeClassifier(**settings).fit(X_train[rows], y_train[rows]))
        base_tree = DecisionTreeClassifier(**settings)
        bags.append(BaggingClassifier(
            estimator=base_tree, n_estimators=25, max_samples=1.0, max_features=1.0, bootstrap=True,
            bootstrap_features=False, oob_score=False, warm_start=False, n_jobs=1,
            random_state=seed).fit(X_train[rows], y_train[rows]))
    first, second = np.triu_indices(12, k=1)
    result = {}
    for name, models in (("tree", trees), ("bagging", bags)):
        P = np.array([m.predict(X_validation) for m in models], dtype=np.int64)
        accuracies = (P == y_validation).mean(axis=1)
        result[name + "_models"] = tuple(models)
        result[name + "_predictions"] = P
        result[name + "_accuracies"] = accuracies
        result[name + "_disagreement"] = (P[first] != P[second]).mean(axis=0)
        result[name + "_mean_accuracy"] = float(accuracies.mean())
        result[name + "_mean_prediction_variance"] = float(P.var(axis=0, ddof=0).mean())
    return result


audit_p19 = tree_bag_variance_audit(
    X_train_p19, y_train_p19, X_validation_p19, y_validation_p19
)
diagnosis_p19 = (
    "Over the 12 resamples the single trees change their predictions more than the bags do: mean pairwise "
    f"disagreement {audit_p19['tree_disagreement'].mean():.3f} against "
    f"{audit_p19['bagging_disagreement'].mean():.3f}, mean prediction variance "
    f"{audit_p19['tree_mean_prediction_variance']:.3f} against "
    f"{audit_p19['bagging_mean_prediction_variance']:.3f}. Accuracy moves from "
    f"{audit_p19['tree_mean_accuracy']:.3f} to {audit_p19['bagging_mean_accuracy']:.3f}. Averaging deep "
    "trees lowers variance; their low bias stays about the same.")
'''), ("opus: disagreement and variance from the number of ones in each column", '''\
def tree_bag_variance_audit(X_train, y_train, X_validation, y_validation):
    N, M, R = len(X_train), len(X_validation), 12
    tree_models, bagging_models = (), ()
    tree_predictions = np.zeros((R, M), dtype=np.int64)
    bagging_predictions = np.zeros((R, M), dtype=np.int64)
    for r in range(R):
        seed = 20260804 + r
        draw = np.random.default_rng(seed).integers(N, size=N)
        Xb, yb = X_train[draw], y_train[draw]

        def new_tree():
            return DecisionTreeClassifier(
                criterion="gini", splitter="best", max_depth=None, min_samples_split=2,
                min_samples_leaf=1, min_weight_fraction_leaf=0.0, max_features=None, random_state=seed,
                max_leaf_nodes=None, min_impurity_decrease=0.0, class_weight=None, ccp_alpha=0.0)

        tree = new_tree().fit(Xb, yb)
        base_tree = new_tree()
        bag = BaggingClassifier(
            estimator=base_tree, n_estimators=25, max_samples=1.0, max_features=1.0, bootstrap=True,
            bootstrap_features=False, oob_score=False, warm_start=False, n_jobs=1, random_state=seed)
        bag.fit(Xb, yb)
        tree_models += (tree,)
        bagging_models += (bag,)
        tree_predictions[r] = tree.predict(X_validation)
        bagging_predictions[r] = bag.predict(X_validation)

    def summary(P):
        ones = P.sum(axis=0)
        share = ones / R
        return ((P == y_validation[None, :]).sum(axis=1) / M, ones * (R - ones) / 66,
                float(np.mean(share * (1 - share))))

    ta, td, tv = summary(tree_predictions)
    ba, bd, bv = summary(bagging_predictions)
    return dict(tree_models=tree_models, bagging_models=bagging_models,
                tree_predictions=tree_predictions, bagging_predictions=bagging_predictions,
                tree_accuracies=ta, bagging_accuracies=ba, tree_disagreement=td, bagging_disagreement=bd,
                tree_mean_accuracy=float(np.mean(ta)), bagging_mean_accuracy=float(np.mean(ba)),
                tree_mean_prediction_variance=tv, bagging_mean_prediction_variance=bv)


audit_p19 = tree_bag_variance_audit(
    X_train_p19, y_train_p19, X_validation_p19, y_validation_p19
)
diagnosis_p19 = """
The disagreement matrix shows the instability of one deep tree: another resample, another rule. The vote of
25 trees disagrees less between runs and has the smaller prediction variance, and its mean accuracy is
higher. So the gain is mostly variance reduction; the measurement does not show lower bias.
"""
''')],
    "C12-p20": [("opus", '''\
def kmeans_stability_audit(X):
    seeds = np.arange(20260804, 20260812, dtype=np.int64)
    models = tuple(KMeans(n_clusters=3, init="random", n_init=1, max_iter=100, tol=1e-6,
                          random_state=int(seed)).fit(X) for seed in seeds)
    inertias = np.array([m.inertia_ for m in models], dtype=np.float64)
    labels = np.array([m.labels_ for m in models], dtype=np.int64)
    co_clustering = labels[:, :, None] == labels[:, None, :]
    minimum = inertias.min()
    eligible = np.abs(inertias - minimum) <= 1e-10 + 1e-8 * abs(minimum)
    best_index = int(np.flatnonzero(eligible)[0])
    i, j = np.triu_indices(90, k=1)
    pairs = co_clustering[:, i, j]
    return {
        "seeds": seeds, "models": models, "inertias": inertias,
        "iterations": np.array([m.n_iter_ for m in models], dtype=np.int64),
        "labels": labels, "centers": np.array([m.cluster_centers_ for m in models]),
        "co_clustering": co_clustering, "best_index": best_index, "best_seed": int(seeds[best_index]),
        "agreements_to_best": (pairs == pairs[best_index]).mean(axis=1),
    }


audit_p20 = kmeans_stability_audit(X_p20)
interpretation_p20 = (
    f"The final inertias run from {audit_p20['inertias'].min():.3f} to {audit_p20['inertias'].max():.3f}. "
    "All eight starts end at the same value and group the same pairs of rows, whatever numbers their "
    "clusters have: the agreements are all 1, so this result is stable. Three compact round groups suit the "
    "squared distance, and low inertia alone would not prove that three is the right number.")
'''), ("opus: one run at a time, the best as the least seed in the tolerance", '''\
def kmeans_stability_audit(X):
    N = X.shape[0]
    seeds = [20260804 + r for r in range(8)]
    models, together = [], np.zeros((8, N, N), dtype=bool)
    labels = np.zeros((8, N), dtype=np.int64)
    for r, seed in enumerate(seeds):
        model = KMeans(n_clusters=3, init="random", n_init=1, max_iter=100, tol=1e-6, random_state=seed)
        labels[r] = model.fit_predict(X)
        models.append(model)
        member = np.eye(3, dtype=np.int64)[labels[r]]
        together[r] = member @ member.T == 1
    inertias = [float(m.inertia_) for m in models]
    minimum = min(inertias)
    best_seed = min(s for s, v in zip(seeds, inertias) if abs(v - minimum) <= 1e-10 + 1e-8 * abs(minimum))
    best_index = seeds.index(best_seed)
    upper = np.triu_indices(N, k=1)
    agreements = np.array([np.mean(t[upper] == together[best_index][upper]) for t in together])
    return dict(seeds=np.array(seeds, dtype=np.int64), models=tuple(models), inertias=np.array(inertias),
                iterations=np.array([m.n_iter_ for m in models], dtype=np.int64), labels=labels,
                centers=np.stack([m.cluster_centers_ for m in models]), co_clustering=together,
                best_index=best_index, best_seed=best_seed, agreements_to_best=agreements)


audit_p20 = kmeans_stability_audit(X_p20)
interpretation_p20 = """
Each start ends in a local optimum, here the same one: the inertias agree. The pair agreement does not
depend on cluster numbers, and 1 means the same partition as the best run. The clusters are compact
and well apart, which is the geometry that k-means assumes.
"""
''')],
    "C12-p21": [("opus", '''\
from sklearn.model_selection import cross_val_score

SEED = 20260804


def _candidates():
    def logistic(C):
        return make_pipeline(
            StandardScaler(copy=True, with_mean=True, with_std=True),
            LogisticRegression(C=C, penalty="l2", fit_intercept=True, solver="lbfgs", dual=False, tol=1e-4,
                               max_iter=1000, class_weight=None, random_state=SEED))

    def svc(kernel):
        return make_pipeline(
            StandardScaler(copy=True, with_mean=True, with_std=True),
            SVC(kernel=kernel, C=1.0, gamma=1.0, degree=3, coef0=0.0, shrinking=True, probability=False,
                tol=1e-3, class_weight=None, max_iter=-1, decision_function_shape="ovr", break_ties=False,
                random_state=SEED))

    def tree(depth):
        return DecisionTreeClassifier(
            max_depth=depth, criterion="gini", splitter="best", min_samples_split=2, min_samples_leaf=1,
            max_features=None, max_leaf_nodes=None, min_impurity_decrease=0.0, ccp_alpha=0.0,
            random_state=SEED)

    def forest(depth):
        return RandomForestClassifier(
            max_depth=depth, n_estimators=40, criterion="gini", min_samples_split=2, min_samples_leaf=1,
            max_features="sqrt", bootstrap=True, oob_score=False, warm_start=False, max_samples=None,
            class_weight=None, max_leaf_nodes=None, min_impurity_decrease=0.0, ccp_alpha=0.0, n_jobs=1,
            random_state=SEED)

    return {
        "logistic_regression": [(logistic(C), {"C": C}) for C in (0.25, 1.0)],
        "svm": [(svc(k), {"kernel": k, "C": 1.0, "gamma": 1.0}) for k in ("linear", "rbf")],
        "decision_tree": [(tree(d), {"max_depth": d}) for d in (2, 4)],
        "random_forest": [(forest(d), {"max_depth": d}) for d in (3, None)],
    }


def benchmark_classical_models(X, y):
    train, test = train_test_split(np.arange(len(X)), test_size=0.25, train_size=None, random_state=SEED,
                                   shuffle=True, stratify=y)
    X_train, X_test, y_train, y_test = X[train], X[test], y[train], y[test]
    folds = StratifiedKFold(n_splits=4, shuffle=True, random_state=SEED)
    supervised = {}
    for family, candidates in _candidates().items():
        fold_scores = np.array([cross_val_score(model, X_train, y_train, cv=folds, scoring="accuracy")
                                for model, _ in candidates])
        mean_scores = fold_scores.mean(axis=1)
        # A difference in the last bits is a tie: accuracies are fractions of whole counts.
        chosen = 1 if mean_scores[1] > mean_scores[0] + 1e-12 else 0
        estimator, params = candidates[chosen]
        estimator.fit(X_train, y_train)
        predictions = estimator.predict(X_test).astype(np.int64)
        if family == "svm":
            scores, kind = estimator.decision_function(X_test), "decision_function"
        else:
            scores, kind = estimator.predict_proba(X_test)[:, 1], "probability"
        supervised[family] = {
            "candidate_names": P21_CANDIDATE_NAMES[family], "fold_scores": fold_scores,
            "mean_scores": mean_scores, "selected_index": chosen, "selected_params": params,
            "estimator": estimator, "test_predictions": predictions, "test_scores": scores,
            "score_kind": kind, "test_accuracy": float(np.mean(predictions == y_test))}

    scaler = StandardScaler().fit(X_train)
    Z = scaler.transform(X_train)
    models = tuple(KMeans(n_clusters=2, init="k-means++", n_init=10, max_iter=300, tol=1e-4, copy_x=True,
                          algorithm="lloyd", random_state=int(seed)).fit(Z) for seed in P21_KMEANS_SEEDS)
    labels = np.array([m.labels_ for m in models], dtype=np.int64)
    co_clustering = labels[:, :, None] == labels[:, None, :]
    i, j = np.triu_indices(len(Z), k=1)
    pairs = co_clustering[:, i, j]
    primary = models[P21_PRIMARY_KMEANS_INDEX]
    return {
        "split": {"train_indices": train, "test_indices": test, "X_train": X_train, "X_test": X_test,
                  "y_train": y_train, "y_test": y_test},
        "supervised": supervised,
        "kmeans": {"scaler": scaler, "models": models, "stability_seeds": P21_KMEANS_SEEDS.copy(),
                   "labels": labels, "co_clustering": co_clustering,
                   "agreements_to_primary": (pairs == pairs[0]).mean(axis=1),
                   "train_distances": primary.transform(Z),
                   "test_distances": primary.transform(scaler.transform(X_test)),
                   "inertia": float(primary.inertia_)}}


benchmark_p21 = benchmark_classical_models(X_p21, y_p21)
comparison_axes_p21 = (
    "1 Supervision: four classifiers learn from labels, k-means does not. 2 Objective: cross-entropy, hinge "
    "loss, impurity, an average of trees, within-cluster squares. 3 Output: probabilities, SVM scores, "
    "cluster ids and distances. 4 Geometry: one line, kernel curves, boxes, averaged boxes, cells around "
    "centroids. 5 Scaling: needed for logistic regression, SVM and k-means, not for trees. 6 Calibration: "
    "check the probabilities; SVM scores are none. 7 Interpretability: coefficients and small trees are "
    "the easiest to read. 8 Validation: the same four training folds for all, one look at the test rows; "
    "k-means is judged by stability and inertia, not by accuracy.")
'''), ("opus: folds by hand with whole counts, clones, and the selection from exact fractions", '''\
from fractions import Fraction

from sklearn.base import clone


def scaled(model):
    return make_pipeline(StandardScaler(copy=True, with_mean=True, with_std=True), model)


def benchmark_classical_models(X, y):
    seed = 20260804
    N = X.shape[0]
    X_train, X_test, y_train, y_test, train_indices, test_indices = train_test_split(
        X, y, np.arange(N), test_size=0.25, train_size=None, random_state=seed, shuffle=True, stratify=y)
    folds = list(StratifiedKFold(n_splits=4, shuffle=True, random_state=seed).split(X_train, y_train))

    logistic = LogisticRegression(penalty="l2", fit_intercept=True, solver="lbfgs", dual=False, tol=1e-4,
                                  max_iter=1000, class_weight=None, random_state=seed)
    svc = SVC(C=1.0, gamma=1.0, degree=3, coef0=0.0, shrinking=True, probability=False, tol=1e-3,
              class_weight=None, max_iter=-1, decision_function_shape="ovr", break_ties=False,
              random_state=seed)
    tree = DecisionTreeClassifier(criterion="gini", splitter="best", min_samples_split=2,
                                  min_samples_leaf=1, max_features=None, max_leaf_nodes=None,
                                  min_impurity_decrease=0.0, ccp_alpha=0.0, random_state=seed)
    forest = RandomForestClassifier(n_estimators=40, criterion="gini", min_samples_split=2,
                                    min_samples_leaf=1, max_features="sqrt", bootstrap=True,
                                    oob_score=False, warm_start=False, max_samples=None, class_weight=None,
                                    max_leaf_nodes=None, min_impurity_decrease=0.0, ccp_alpha=0.0, n_jobs=1,
                                    random_state=seed)
    grid = {
        "logistic_regression": (logistic, [{"C": 0.25}, {"C": 1.0}]),
        "svm": (svc, [{"kernel": "linear", "C": 1.0, "gamma": 1.0},
                      {"kernel": "rbf", "C": 1.0, "gamma": 1.0}]),
        "decision_tree": (tree, [{"max_depth": 2}, {"max_depth": 4}]),
        "random_forest": (forest, [{"max_depth": 3}, {"max_depth": None}]),
    }

    supervised = {}
    for family in P21_FAMILY_ORDER:
        base, settings = grid[family]
        models = [clone(base).set_params(**s) for s in settings]
        if family in ("logistic_regression", "svm"):
            models = [scaled(m) for m in models]
        fold_scores = np.zeros((2, 4))
        exact = [Fraction(0), Fraction(0)]
        for c, model in enumerate(models):
            for f, (fit_rows, held_rows) in enumerate(folds):
                guess = clone(model).fit(X_train[fit_rows], y_train[fit_rows]).predict(X_train[held_rows])
                right = int(np.sum(guess == y_train[held_rows]))
                fold_scores[c, f] = right / len(held_rows)
                exact[c] += Fraction(right, len(held_rows))
        best = exact.index(max(exact))
        estimator = clone(models[best]).fit(X_train, y_train)
        test_predictions = np.asarray(estimator.predict(X_test), dtype=np.int64)
        uses_probability = family != "svm"
        test_scores = (estimator.predict_proba(X_test)[:, 1] if uses_probability
                       else estimator.decision_function(X_test))
        supervised[family] = dict(
            candidate_names=P21_CANDIDATE_NAMES[family], fold_scores=fold_scores,
            mean_scores=fold_scores.sum(axis=1) / 4, selected_index=best,
            selected_params=dict(settings[best]), estimator=estimator, test_predictions=test_predictions,
            test_scores=test_scores, score_kind="probability" if uses_probability else "decision_function",
            test_accuracy=int(np.sum(test_predictions == y_test)) / len(y_test))

    scaler = StandardScaler()
    train_scaled = scaler.fit_transform(X_train)
    test_scaled = scaler.transform(X_test)
    models = []
    for s in P21_KMEANS_SEEDS.tolist():
        models.append(KMeans(n_clusters=2, init="k-means++", n_init=10, max_iter=300, tol=1e-4, copy_x=True,
                             algorithm="lloyd", random_state=s).fit(train_scaled))
    labels = np.stack([m.labels_.astype(np.int64) for m in models])
    co_clustering = np.stack([np.equal.outer(row, row) for row in labels])
    above = np.triu(np.ones(co_clustering.shape[1:], dtype=bool), k=1)
    agreements = np.array([np.mean(c[above] == co_clustering[0][above]) for c in co_clustering])
    centers = models[0].cluster_centers_

    def distances(Z):
        return np.sqrt(((Z[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2))

    return {
        "split": dict(train_indices=train_indices, test_indices=test_indices, X_train=X_train, X_test=X_test,
                      y_train=y_train, y_test=y_test),
        "supervised": supervised,
        "kmeans": dict(scaler=scaler, models=tuple(models),
                       stability_seeds=np.array(P21_KMEANS_SEEDS, dtype=np.int64), labels=labels,
                       co_clustering=co_clustering, agreements_to_primary=agreements,
                       train_distances=distances(train_scaled), test_distances=distances(test_scaled),
                       inertia=float(models[0].inertia_))}


benchmark_p21 = benchmark_classical_models(X_p21, y_p21)
comparison_axes_p21 = """
Supervision and objective: labels and a classification loss for four families, squared distance to centroids
for k-means. Output: probabilities from logistic regression, tree and forest; signed scores from the SVM;
cluster ids and distances from k-means, which I do not read as classes. Geometry: a line, a kernel curve,
boxes, averaged boxes, two cells. Scaling matters for the line, the kernel and the distances. Calibration is
a question for the probabilities only. A small tree is the easiest to explain, a forest the hardest. Cost at
prediction grows with support vectors and trees. Validation: equal folds, one final use of the test rows.
"""
''')],
    "C12-p26": [("opus", '''\
def separation_trace(w_values):
    z = np.outer(w_values, x_p26)
    small = np.exp(-np.abs(z))
    probabilities = np.where(z >= 0, 1.0, small) / (1.0 + small)
    losses = (np.maximum(z, 0) - y_p26 * z + np.log1p(small)).mean(axis=1)
    gradients = (probabilities - y_p26) @ x_p26 / len(x_p26)
    predictions = (probabilities >= 0.5).astype(np.int64)
    return {"losses": losses, "probabilities": probabilities, "gradients": gradients,
            "predictions": predictions, "accuracies": (predictions == y_p26).mean(axis=1)}


trace_p26 = separation_trace(w_values_p26)
assert np.all(trace_p26["accuracies"] == 1.0)
assert np.all(np.diff(trace_p26["losses"]) < 0)
assert np.all(trace_p26["gradients"] < 0)
analysis_p26 = (
    "Proof. With t = 2y - 1 every row has t x = |x| > 0, so for w > 0 the logit w x has the sign of t and "
    "p >= 0.5 exactly when y = 1. Each term of the loss is log(1 + exp(-w|x|)); its derivative "
    "-|x| / (1 + exp(w|x|)) is negative for every w, and the term tends to 0. So the mean falls strictly, "
    "stays above 0 and has no finite minimizer. Certificates: accuracy 1 in every row of the trace, losses "
    "that fall, gradients below 0. Remedies: an L2 penalty, or early stopping chosen on validation rows. "
    "Protocol: fit on training rows, choose the penalty on validation rows, then report the Brier score and "
    "a reliability table once on rows held out from both.")
'''), ("opus: everything from the signed margins w|x|, one coefficient at a time", '''\
def separation_trace(w_values):
    t = 2 * y_p26 - 1
    size = t * x_p26
    rows = {"losses": [], "probabilities": [], "gradients": [], "predictions": [], "accuracies": []}
    for w in w_values:
        m = w * size
        wrong_share = np.exp(-m) / (1.0 + np.exp(-m))
        p = np.where(y_p26 == 1, 1.0 / (1.0 + np.exp(-m)), wrong_share)
        guess = np.where(p >= 0.5, 1, 0)
        rows["losses"].append(np.mean(np.log1p(np.exp(-m))))
        rows["probabilities"].append(p)
        rows["gradients"].append(-np.mean(size * wrong_share))
        rows["predictions"].append(guess)
        rows["accuracies"].append(np.mean(guess == y_p26))
    out = {name: np.array(values, dtype=np.float64) for name, values in rows.items()}
    out["predictions"] = out["predictions"].astype(np.int64)
    return out


trace_p26 = separation_trace(w_values_p26)
analysis_p26 = f"""
For w > 0 the logits w x are negative for the rows with label 0 and positive for those with label 1, so the
threshold 0.5 classifies all six. Compare each term for w < v: log(1 + exp(-v|x|)) < log(1 + exp(-w|x|)),
because |x| > 0. The mean is therefore strictly decreasing; each term goes to zero; zero is never reached.
The trace agrees: the losses go from {trace_p26['losses'][0]:.4f} to {trace_p26['losses'][-1]:.1e}, and the
gradients stay below zero while the accuracy is always 1. Remedies: L2 regularization, or more data that
overlap; no finite optimum follows from the accuracy. Calibration: keep rows apart from fitting and tuning,
and compare there the predicted probabilities with the observed shares.
"""
''')],
    "C12-p27": [("opus", '''\
def reconstruct_scores(support_vectors, signed_dual, intercept, gamma, X_probe):
    gaps = support_vectors[:, None, :] - X_probe[None, :, :]
    kernel_matrix = np.exp(-gamma * (gaps ** 2).sum(axis=2))
    contributions = signed_dual[:, None] * kernel_matrix
    scores = contributions.sum(axis=0) + intercept
    return {"kernel_matrix": kernel_matrix, "contributions": contributions, "scores": scores,
            "predictions": np.where(scores >= 0, 1, -1).astype(np.int64)}


result_p27 = reconstruct_scores(
    support_vectors_p27, signed_dual_p27, intercept_p27, gamma_p27, X_probe_p27
)
first_probe_derivation_p27 = (
    "All four support vectors are at squared distance 1 from (0,0), so each kernel value is exp(-1/2). "
    "The coefficients add up to -0.8 + 0.6 + 0.7 - 0.5 = 0. The score is 0 * exp(-1/2) + 0.15 = 0.15, "
    "which is positive: the class is +1.")
support_audit_p27 = (
    "The coefficient is alpha_i t_i with alpha_i > 0, so its sign is the label: -1, +1, +1, -1 in the order "
    "given. A row pulls the score toward its own label, the more the nearer the probe. A row with "
    "alpha_i = 0 adds 0 * K = 0 for every probe, so it can be left out.")
'''), ("opus: np.square with the features summed by einsum, and the sign of the score plus a comparison", '''\
def reconstruct_scores(support_vectors, signed_dual, intercept, gamma, X_probe):
    S, M = len(support_vectors), len(X_probe)
    differences = X_probe.reshape(1, M, -1) - support_vectors.reshape(S, 1, -1)
    squared = np.einsum("smd,smd->sm", differences, differences)
    K = np.exp(-gamma * squared)
    parts = (K.T * signed_dual).T
    scores = intercept + np.sum(parts, axis=0)
    return dict(kernel_matrix=K, contributions=parts, scores=scores,
                predictions=2 * (scores >= 0).astype(np.int64) - 1)


result_p27 = reconstruct_scores(
    support_vectors_p27, signed_dual_p27, intercept_p27, gamma_p27, X_probe_p27
)
first_probe_derivation_p27 = """
K(x_i, 0) = exp(-0.5 * 1) = e^(-1/2) for i = 1..4.
f(0) = -0.8 e^(-1/2) + 0.6 e^(-1/2) + 0.7 e^(-1/2) - 0.5 e^(-1/2) + 0.15 = 0 + 0.15 = 0.15 >= 0, so +1.
"""
support_audit_p27 = """
Negative coefficients belong to rows with label -1 (the first and the last), positive ones to label +1.
The sizes 0.8, 0.6, 0.7, 0.5 are the alphas; distance decides how much of each reaches a probe.
A row that is no support vector has alpha = 0 and its whole contribution is zero.
"""
''')],
    "C12-p28": [("opus", '''\
def _gini(counts):
    n = sum(counts)
    return 1.0 - sum((c / n) ** 2 for c in counts)


def _candidates(X, y):
    found = []
    total = np.bincount(y, minlength=2)
    for feature in range(X.shape[1]):
        values = np.unique(X[:, feature])
        for threshold in (values[:-1] + values[1:]) / 2:
            left = np.bincount(y[X[:, feature] <= threshold], minlength=2)
            a, b = tuple(left.tolist()), tuple((total - left).tolist())
            weighted = (sum(a) * _gini(a) + sum(b) * _gini(b)) / len(y)
            found.append({"feature": feature, "threshold": float(threshold), "left_counts": a,
                          "right_counts": b, "weighted_impurity": weighted,
                          "gain": _gini(total.tolist()) - weighted})
    return tuple(found)


def _grow(X, y, path, ledger):
    counts = np.bincount(y, minlength=2)
    leaf = {"prediction": int(counts.argmax())}
    if counts.min() == 0 or len(path) == 2:
        return leaf
    candidates = _candidates(X, y)
    best = min(candidates, key=lambda c: (round(c["weighted_impurity"], 12), c["feature"], c["threshold"]),
               default=None)
    if best is None or best["gain"] <= 1e-12:
        return leaf
    ledger.append({"node_path": path, "candidates": candidates})
    left = X[:, best["feature"]] <= best["threshold"]
    return {"feature": best["feature"], "threshold": best["threshold"],
            "left": _grow(X[left], y[left], (*path, "left"), ledger),
            "right": _grow(X[~left], y[~left], (*path, "right"), ledger)}


_ledger = []
tree_p28 = _grow(X_p28, y_p28, (), _ledger)
split_ledger_p28 = tuple(_ledger)


def trace_tree_paths(tree, X):
    paths = []
    for row in X:
        node, steps = tree, []
        while "prediction" not in node:
            side = "left" if row[node["feature"]] <= node["threshold"] else "right"
            steps.append((node["feature"], node["threshold"], side))
            node = node[side]
        paths.append({"steps": tuple(steps), "prediction": node["prediction"]})
    return tuple(paths)


def predict_certified_tree(tree, X):
    return np.array([p["prediction"] for p in trace_tree_paths(tree, X)], dtype=np.int64)


predictions_p28 = predict_certified_tree(tree_p28, X_p28)
paths_p28 = trace_tree_paths(tree_p28, X_p28)


def _chosen(entry):
    return min(entry["candidates"],
               key=lambda c: (round(c["weighted_impurity"], 12), c["feature"], c["threshold"]))


certificates_p28 = {
    "max_depth": max(len(p["steps"]) for p in paths_p28),
    "nonempty_children": all(sum(c["left_counts"]) > 0 and sum(c["right_counts"]) > 0
                             for entry in split_ledger_p28 for c in entry["candidates"]),
    "positive_gains": all(_chosen(entry)["gain"] > 0 for entry in split_ledger_p28),
    "deterministic_ties": tree_p28 == _grow(X_p28, y_p28, (), []),
    "training_predictions": predictions_p28,
}
'''), ("opus: the tree and the ledger worked out on paper, and recursion over masks", '''\
def row(feature, threshold, left, right, impurity, gain):
    return dict(feature=feature, threshold=threshold, left_counts=left, right_counts=right,
                weighted_impurity=impurity, gain=gain)


tree_p28 = {
    "feature": 0, "threshold": 0.5,
    "left": {"prediction": 0},
    "right": {"feature": 0, "threshold": 1.5, "left": {"prediction": 0}, "right": {"prediction": 1}},
}
split_ledger_p28 = (
    {"node_path": (), "candidates": (
        row(0, 0.5, (2, 0), (2, 4), 1 / 3, 1 / 6),
        row(0, 1.5, (3, 1), (1, 3), 3 / 8, 1 / 8),
        row(0, 2.5, (3, 3), (1, 1), 1 / 2, 0.0),
        row(1, 0.5, (2, 2), (2, 2), 1 / 2, 0.0))},
    {"node_path": ("right",), "candidates": (
        row(0, 1.5, (1, 1), (1, 3), 5 / 12, 1 / 36),
        row(0, 2.5, (1, 3), (1, 1), 5 / 12, 1 / 36),
        row(1, 0.5, (1, 2), (1, 2), 4 / 9, 0.0))},
)


def predict_certified_tree(tree, X):
    if "prediction" in tree:
        return np.full(len(X), tree["prediction"], dtype=np.int64)
    left = X[:, tree["feature"]] <= tree["threshold"]
    answer = np.empty(len(X), dtype=np.int64)
    answer[left] = predict_certified_tree(tree["left"], X[left])
    answer[~left] = predict_certified_tree(tree["right"], X[~left])
    return answer


def trace_tree_paths(tree, X):
    def walk(node, x):
        if "prediction" in node:
            return (), node["prediction"]
        side = "left" if x[node["feature"]] <= node["threshold"] else "right"
        rest, label = walk(node[side], x)
        return ((node["feature"], node["threshold"], side), *rest), label

    found = [walk(tree, x) for x in X]
    return tuple({"steps": steps, "prediction": label} for steps, label in found)


predictions_p28 = predict_certified_tree(tree_p28, X_p28)
paths_p28 = trace_tree_paths(tree_p28, X_p28)
certificates_p28 = {"max_depth": 2, "nonempty_children": True, "positive_gains": True,
                    "deterministic_ties": True, "training_predictions": predictions_p28}
''')],
    "C12-p29": [("opus", '''\
def adaboost_two_rounds(t, h1, h2):
    t, h1, h2 = (np.asarray(a, dtype=np.float64) for a in (t, h1, h2))

    def one_round(q, h):
        error = float(q[h != t].sum())
        alpha = float(0.5 * np.log((1 - error) / error))
        raw = q * np.exp(-alpha * t * h)
        Z = float(raw.sum())
        return error, alpha, raw, Z, raw / Z

    q1 = np.full(4, 0.25)
    error1, alpha1, raw2, Z1, q2 = one_round(q1, h1)
    error2, alpha2, raw3, Z2, q3 = one_round(q2, h2)
    scores = alpha1 * h1 + alpha2 * h2
    return {"q1": q1, "unnormalized_q2": raw2, "q2": q2, "unnormalized_q3": raw3, "q3": q3,
            "error1": error1, "alpha1": alpha1, "Z1": Z1, "error2": error2, "alpha2": alpha2, "Z2": Z2,
            "scores": scores, "predictions": np.where(scores >= 0, 1, -1).astype(np.int64)}


ledger_p29 = adaboost_two_rounds(t_p29, h1_p29, h2_p29)
symbolic_ledger_p29 = (
    "Round 1: e1 = 1/4, a1 = (1/2) ln 3. Raw weights 1/(4 sqrt 3) for rows 1, 3, 4 and sqrt(3)/4 for row 2, "
    "Z1 = sqrt(3)/2, q2 = (1/6, 1/2, 1/6, 1/6). Round 2: row 3 is wrong, e2 = 1/6, a2 = (1/2) ln 5. Raw "
    "weights 1/(6 sqrt 5), 1/(2 sqrt 5), sqrt(5)/6, 1/(6 sqrt 5), Z2 = sqrt(5)/3, q3 = (1/10, 3/10, 1/2, "
    "1/10). Scores: -(1/2) ln 15, (1/2) ln(3/5), (1/2) ln(3/5), (1/2) ln 15; signs -1, -1, -1, +1.")
interpretation_p29 = (
    "Round 2 must see the weights that round 1 left: the missed row counts 1/2 there. With uniform weights "
    "its error would be 1/4 and its say (1/2) ln 3, as if round 1 had never happened, so the second learner "
    "would not correct the first.")
'''), ("opus: closed forms for the normalizers and the new weights", '''\
def adaboost_two_rounds(t, h1, h2):
    N = len(t)
    out = {"q1": np.ones(N) / N}
    q = out["q1"]
    alphas = []
    for m, h in enumerate((h1, h2), start=1):
        right = np.equal(h, t)
        error = 1.0 - float(np.sum(q * right))
        odds = (1.0 - error) / error
        out[f"error{m}"] = error
        out[f"alpha{m}"] = float(np.log(odds) / 2)
        out[f"Z{m}"] = float(2 * np.sqrt(error * (1.0 - error)))
        out[f"unnormalized_q{m + 1}"] = q * np.where(right, odds ** -0.5, odds ** 0.5)
        q = q / np.where(right, 2 * (1.0 - error), 2 * error)
        out[f"q{m + 1}"] = q
        alphas.append(out[f"alpha{m}"])
    out["scores"] = np.array(alphas) @ np.array([h1, h2])
    out["predictions"] = np.array([1 if s >= 0 else -1 for s in out["scores"]], dtype=np.int64)
    return out


ledger_p29 = adaboost_two_rounds(t_p29, h1_p29, h2_p29)
symbolic_ledger_p29 = """
e1 = 1/4; a1 = log(3)/2; factors 3^(-1/2) and 3^(1/2); Z1 = 3^(1/2)/2; q2 = (1/6, 1/2, 1/6, 1/6)
e2 = 1/6; a2 = log(5)/2; factors 5^(-1/2) and 5^(1/2); Z2 = 5^(1/2)/3; q3 = (1/10, 3/10, 1/2, 1/10)
F = (-(a1 + a2), a1 - a2, a1 - a2, a1 + a2), signs (-1, -1, -1, +1)
"""
interpretation_p29 = """
The second error is measured with the updated weights, where the row that round 1 missed weighs one half.
Uniform weights would forget that mistake, give another alpha, and train two learners side by side instead
of one after the other.
"""
''')],
    "C12-p30": [("opus", '''\
from itertools import permutations


def robust_lloyd(X, initial_centroids, max_iter=100, tol=1e-10):
    X, centroids = np.asarray(X), np.asarray(initial_centroids)
    for M in (X, centroids):
        if M.dtype != np.float64 or M.ndim != 2 or M.shape[1] < 1 or not np.isfinite(M).all():
            raise ValueError("finite float64 matrices")
    n, k = len(X), len(centroids)
    if X.shape[1] != centroids.shape[1] or not 1 <= k <= n:
        raise ValueError("sizes")
    if isinstance(max_iter, bool) or not isinstance(max_iter, (int, np.integer)) or max_iter < 1:
        raise ValueError("max_iter")
    if isinstance(tol, bool) or not isinstance(tol, (int, float, np.number)) or not 0 <= tol < np.inf:
        raise ValueError("tol")
    trace, previous, repairs = [], None, 0
    for _ in range(max_iter):
        squared = ((X[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        labels = squared.argmin(axis=1).astype(np.int64)
        distance = squared[np.arange(n), labels]
        for j in range(k):
            counts = np.bincount(labels, minlength=k)
            if counts[j] == 0:
                labels[np.where(counts[labels] >= 2, distance, -1.0).argmax()] = j
                repairs += 1
        updated = np.array([X[labels == j].mean(axis=0) for j in range(k)])
        trace.append(((X - updated[labels]) ** 2).sum())
        movement = np.sqrt(((updated - centroids) ** 2).sum(axis=1)).max()
        same = previous is not None and np.array_equal(labels, previous)
        centroids, previous = updated, labels
        if same or movement <= tol:
            break
    return {"labels": labels, "centroids": centroids, "objective_trace": np.array(trace, dtype=np.float64),
            "n_iter": len(trace), "repair_count": repairs}


runs_p30 = tuple(robust_lloyd(X_p30, init) for init in initializations_p30)
for run, init in zip(runs_p30, initializations_p30):
    assert np.bincount(run["labels"], minlength=3).min() > 0
    trace = run["objective_trace"]
    assert np.all(np.diff(trace) <= 1e-10 + 1e-8 * np.abs(trace[:-1]))
    assert np.array_equal(run["labels"], robust_lloyd(X_p30, init)["labels"])
final = [float(run["objective_trace"][-1]) for run in runs_p30]
selected_index_p30 = int(np.argmin(final))
all_labels = np.array([run["labels"] for run in runs_p30])
co_clustering_p30 = all_labels[:, :, None] == all_labels[:, None, :]
pairs = co_clustering_p30[:, *np.triu_indices(10, k=1)]
pairwise_agreements_p30 = (pairs[:, None, :] == pairs[None, :, :]).mean(axis=2)
sklearn_model_p30 = KMeans(n_clusters=3, init="k-means++", n_init=10, max_iter=100, tol=1e-10,
                           algorithm="lloyd", random_state=20260804).fit(X_p30)
sklearn_inertia_p30 = float(sklearn_model_p30.inertia_)
sklearn_centers_p30 = sklearn_model_p30.cluster_centers_
chosen_centers = runs_p30[selected_index_p30]["centroids"]
costs = {order: round(float(((chosen_centers - sklearn_centers_p30[list(order)]) ** 2).sum()), 10)
         for order in permutations(range(3))}
center_matching_p30 = np.array(min(costs, key=lambda order: (costs[order], order)), dtype=np.int64)
comparison_p30 = (
    f"The three final WCSS are {final}; scikit-learn reaches {sklearn_inertia_p30}. Matching the centers by "
    "the cheapest permutation compares them without cluster numbers. Every cluster of every run has a row, "
    "every trace never rises, and the partitions are compared pair by pair.")
'''), ("opus: row by row, WCSS cluster by cluster, and only the checks that the words name", '''\
import itertools


def robust_lloyd(X, initial_centroids, max_iter=100, tol=1e-10):
    for M in (X, initial_centroids):
        if getattr(M, "dtype", None) != np.float64 or M.ndim != 2 or not np.all(np.isfinite(M)):
            raise ValueError("finite float64 matrix")
    N, D = X.shape
    k = initial_centroids.shape[0]
    if initial_centroids.shape[1] != D or k < 1 or k > N:
        raise ValueError("centroid shape")
    if not isinstance(max_iter, (int, np.integer)) or max_iter <= 0:
        raise ValueError("max_iter")
    try:
        good = np.isfinite(tol) and tol >= 0
    except TypeError as exc:
        raise ValueError("tol") from exc
    if not good:
        raise ValueError("tol")

    centroids = initial_centroids.copy()
    old_labels = np.full(N, -1)
    objective_trace = []
    repair_count = 0
    for step in range(max_iter):
        labels = np.zeros(N, dtype=np.int64)
        far = np.zeros(N)
        for i in range(N):
            d2 = np.sum((centroids - X[i]) ** 2, axis=1)
            labels[i] = np.argmin(d2)
            far[i] = d2[labels[i]]
        sizes = [int(np.sum(labels == j)) for j in range(k)]
        while 0 in sizes:
            hole = sizes.index(0)
            donors = [i for i in range(N) if sizes[labels[i]] >= 2]
            row = min(donors, key=lambda i: (-far[i], i))
            sizes[labels[row]] -= 1
            sizes[hole] += 1
            labels[row] = hole
            repair_count += 1
        groups = [X[labels == j] for j in range(k)]
        new = np.array([g.sum(axis=0) / len(g) for g in groups])
        objective_trace.append(float(sum(np.sum((g - c) ** 2) for g, c in zip(groups, new))))
        moved = max(float(np.linalg.norm(new[j] - centroids[j])) for j in range(k))
        centroids = new
        if np.array_equal(labels, old_labels) or moved <= tol:
            break
        old_labels = labels
    return dict(labels=labels, centroids=centroids, objective_trace=np.array(objective_trace),
                n_iter=step + 1, repair_count=repair_count)


runs_p30 = tuple(robust_lloyd(X_p30, init) for init in initializations_p30)
selected_index_p30 = min(range(3), key=lambda r: (runs_p30[r]["objective_trace"][-1], r))
upper = np.triu_indices(10, k=1)
co_clustering_p30 = np.zeros((3, 10, 10), dtype=bool)
for r in range(3):
    co_clustering_p30[r] = np.equal.outer(runs_p30[r]["labels"], runs_p30[r]["labels"])
pairwise_agreements_p30 = np.zeros((3, 3))
for a in range(3):
    for b in range(3):
        pairwise_agreements_p30[a, b] = np.mean(co_clustering_p30[a][upper] == co_clustering_p30[b][upper])
sklearn_model_p30 = KMeans(n_clusters=3, init="k-means++", n_init=10, max_iter=100, tol=1e-10,
                           algorithm="lloyd", random_state=20260804)
sklearn_model_p30.fit(X_p30)
sklearn_inertia_p30 = float(sklearn_model_p30.inertia_)
sklearn_centers_p30 = np.array(sklearn_model_p30.cluster_centers_, dtype=np.float64)
mine = runs_p30[selected_index_p30]["centroids"]
best_cost, best_order = np.inf, None
for order in itertools.permutations(range(3)):
    cost = sum(float(np.sum((mine[j] - sklearn_centers_p30[order[j]]) ** 2)) for j in range(3))
    if cost < best_cost:
        best_cost, best_order = cost, order
center_matching_p30 = np.array(best_order, dtype=np.int64)
comparison_p30 = f"""
Selected run {selected_index_p30} with WCSS {runs_p30[selected_index_p30]['objective_trace'][-1]:.6f};
scikit-learn: {sklearn_inertia_p30:.6f}. After matching, the centers differ by {best_cost:.2e} in total
squared distance. No cluster is empty and no trace rises. Partitions are compared by pairs of rows,
because the cluster numbers are arbitrary.
"""
''')],
    "c12-try-logistic-regression": [("opus", '''\
def after_change(p, weight, change):
    odds = p / (1 - p) * np.exp(weight * change)
    return odds / (1 + odds)

print(after_change(old_risks, dose_weight, dose_change))
'''), ("opus: through the log-odds and the sigmoid, one patient at a time", '''\
def after_change(p, weight, change):
    now = []
    for old in p:
        z = np.log(old) - np.log(1 - old) + weight * change
        now.append(1 / (1 + np.exp(-z)))
    return np.array(now)

print(after_change(old_risks, dose_weight, dose_change))
''')],
    "c12-try-svm": [("opus", '''\
def canonical_line(X, t, w, b):
    closest = (t * (X @ w + b)).min()
    w_new = w / closest
    return w_new, b / closest, 2 / np.linalg.norm(w_new)

print(canonical_line(plot_rows, plot_signs, sent_w, sent_b))
'''), ("opus: the smallest distance to the line first, then the line from it", '''\
def canonical_line(X, t, w, b):
    length = np.sqrt((w ** 2).sum())
    near = np.abs(X @ w + b).min() / length
    return w / (length * near), float(b / (length * near)), float(2 * near)

print(canonical_line(plot_rows, plot_signs, sent_w, sent_b))
''')],
    "c12-try-margin-and-hinge-loss": [("opus", '''\
def balance(X, t, line_1, line_2):
    def terms(line):
        w, b = line
        return 0.5 * (w @ w), np.maximum(0.0, 1.0 - t * (X @ w + b)).mean()

    size_1, hinge_1 = terms(line_1)
    size_2, hinge_2 = terms(line_2)
    return (size_2 - size_1) / (hinge_1 - hinge_2), (1 if hinge_1 < hinge_2 else 2)

print(balance(field_rows, field_signs, steep_line, flat_line))
'''), ("opus: J at two prices, and the zero of the straight line between them", '''\
def balance(X, t, line_1, line_2):
    def J(line, C):
        w, b = line
        slack = [max(0.0, 1.0 - t[i] * (X[i] @ w + b)) for i in range(len(t))]
        return np.sum(w ** 2) / 2 + C * sum(slack) / len(t)

    at_0 = J(line_1, 0.0) - J(line_2, 0.0)
    at_1 = J(line_1, 1.0) - J(line_2, 1.0)
    C_equal = at_0 / (at_0 - at_1)
    above = 2 * C_equal
    return float(C_equal), 1 if J(line_1, above) < J(line_2, above) else 2

print(balance(field_rows, field_signs, steep_line, flat_line))
''')],
    "c12-try-tree-split-criteria": [("opus", '''\
def node_impurities(counts):
    p = counts / counts.sum(axis=1, keepdims=True)
    logs = np.zeros(p.shape)
    logs[p > 0] = np.log(p[p > 0]) / np.log(2)
    return 1 - (p ** 2).sum(axis=1), -(p * logs).sum(axis=1)

print(node_impurities(node_table))
'''), ("opus: node by node, with the absent classes left out first", '''\
def node_impurities(counts):
    ginis, entropies = [], []
    for row in counts:
        p = row[row > 0] / row.sum()
        ginis.append(1.0 - p @ p)
        entropies.append(np.sum(p * np.log(1 / p)) / np.log(2))
    return np.array(ginis), np.array(entropies)

print(node_impurities(node_table))
''')],
    "c12-try-decision-trees": [("opus", '''\
def loan_tree(income_limit, savings_limit, debt_limit):
    savings_test = {"feature": 1, "threshold": savings_limit,
                    "left": {"prediction": 0}, "right": {"prediction": 1}}
    low_income = {"feature": 2, "threshold": debt_limit,
                  "left": savings_test, "right": {"prediction": 0}}
    high_income = {"feature": 2, "threshold": debt_limit,
                   "left": {"prediction": 1}, "right": {"prediction": 0}}
    return {"feature": 0, "threshold": income_limit, "left": low_income, "right": high_income}

print(loan_tree(*bank_limits))
'''), ("opus: the tree grown from the rule, a test only where the answer still depends on the column", '''\
def loan_tree(income_limit, savings_limit, debt_limit):
    limits = [income_limit, savings_limit, debt_limit]

    def answers(known):
        # every answer that is still possible; known[column] says whether it is above its limit
        found = set()
        for income in (False, True):
            for savings in (False, True):
                for debt in (False, True):
                    case = [income, savings, debt]
                    if all(case[c] == above for c, above in known.items()):
                        found.add(int(not debt and (income or savings)))
        return found

    def grow(known):
        left_over = answers(known)
        if len(left_over) == 1:
            return {"prediction": left_over.pop()}
        for c in (0, 2, 1):
            if c not in known:
                return {"feature": c, "threshold": limits[c],
                        "left": grow({**known, c: False}), "right": grow({**known, c: True})}

    return grow({})

print(loan_tree(*bank_limits))
''')],
    "c12-try-ensemble-learning": [("opus", '''\
def late_member(known):
    members = known.shape[0] + 1
    missing = members / 2 - known.sum(axis=0)
    needed = np.where(missing > 1, -1.0, np.maximum(missing, 0.0))
    votes = (known >= 0.5).sum(axis=0)
    with_0 = 2 * votes > members
    with_1 = 2 * (votes + 1) > members
    return needed, with_0 != with_1

print(late_member(early_answers))
'''), ("opus: column by column, and the late member's two votes played through", '''\
def late_member(known):
    needed, open_vote = [], []
    for column in known.T:
        size = len(column) + 1
        if (column.sum() + 0.0) / size >= 0.5:
            needed.append(0.0)
        elif (column.sum() + 1.0) / size < 0.5:
            needed.append(-1.0)
        else:
            needed.append(0.5 * size - column.sum())
        winners = []
        for late in (0, 1):
            votes = [int(p >= 0.5) for p in column] + [late]
            winners.append(1 if votes.count(1) > votes.count(0) else 0)
        open_vote.append(winners[0] != winners[1])
    return np.array(needed), np.array(open_vote)

print(late_member(early_answers))
''')],
    "c12-try-k-means": [("opus", '''\
def best_groupings(X, labelings):
    wcss = []
    for labels in labelings:
        total = 0.0
        for j in range(labels.max() + 1):
            group = X[labels == j]
            total += ((group - group.mean(axis=0)) ** 2).sum()
        wcss.append(total)
    wcss = np.array(wcss)
    return np.flatnonzero(wcss <= wcss.min() + 1e-9)

print(best_groupings(shop_spots, shop_labelings))
'''), ("opus: the sum of squares less the part that the centroids explain, and a plain list", '''\
def best_groupings(X, labelings):
    k = len(np.unique(labelings))
    member = (labelings[:, None, :] == np.arange(k)[None, :, None]).astype(float)
    sums = member @ X
    sizes = member.sum(axis=2)
    wcss = (X ** 2).sum() - ((sums ** 2).sum(axis=2) / sizes).sum(axis=1)
    return [r for r in range(len(wcss)) if wcss[r] - min(wcss) <= 1e-9]

print(best_groupings(shop_spots, shop_labelings))
''')],
    "c12-try-lloyd-algorithm": [("opus", '''\
def largest_moves(X, proposals):
    moves = []
    for centroids in proposals:
        squared = ((X[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        labels = np.argmin(squared, axis=1)
        updated = np.vstack([X[labels == j].mean(axis=0) for j in range(len(centroids))])
        moves.append(np.linalg.norm(updated - centroids, axis=1).max())
    return np.array(moves)

print(largest_moves(lamp_spots, lamp_proposals))
'''), ("opus: point by point, where a later centroid must be strictly nearer", '''\
def largest_moves(X, proposals):
    result = np.zeros(len(proposals))
    for r, centroids in enumerate(proposals):
        sums = np.zeros(centroids.shape)
        sizes = np.zeros(len(centroids))
        for x in X:
            best, best_distance = 0, np.linalg.norm(x - centroids[0])
            for j in range(1, len(centroids)):
                distance = np.linalg.norm(x - centroids[j])
                if distance < best_distance:
                    best, best_distance = j, distance
            sums[best] += x
            sizes[best] += 1
        for j in range(len(centroids)):
            move = np.sqrt(((sums[j] / sizes[j] - centroids[j]) ** 2).sum())
            result[r] = max(result[r], move)
    return result

print(largest_moves(lamp_spots, lamp_proposals))
''')],
}
