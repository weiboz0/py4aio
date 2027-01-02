"""Independent solutions of C2-linear-models, written from the statements and lessons alone.

Further solutions of an item take another reading or another route: hand results where the statement asks
for them, a tool outside the part that bans it, integers that stay integers. The third one of p20 only
catches NumPy's error; where NumPy raises none, it misses the statement's last condition.
"""

SOLUTIONS = {
    "C2-p05": [("opus", '''\
def predict(X, w, b):
    return np.sum(X * w, axis=1) + b


preds = predict(X, w, b)
pred_first = float(preds[0])
print(preds.shape, pred_first)
'''), ("opus", '''\
def predict(X, w, b):
    # the bias as one more column of terms
    terms = np.hstack([X * w[None, :], np.full((X.shape[0], 1), b)])
    return terms.sum(axis=-1)


preds = predict(X, w, b)
pred_first = preds[0].item()
''')],
    "C2-p06": [("opus", '''\
def mse(X, y, w, b):
    resid = (X * w).sum(axis=1) + b - y
    return np.mean(resid ** 2)


mse_a = mse(X, y, np.array([2.0, -1.0]), 3.0)
mse_b = mse(X, y, np.array([1.5, -0.5]), 2.5)
better = "a" if mse_a < mse_b else "b"
print(mse_a, mse_b, better)
'''), ("opus", '''\
def mse(X, y, w, b):
    gaps = y - b - np.sum(X * np.array(w), axis=1)
    return float(np.sum(gaps * gaps) / len(y))


mse_a = mse(X, y, (2, -1), 3)
mse_b = mse(X, y, (1.5, -0.5), 2.5)
better = ["a", "b"][int(np.argmin([mse_a, mse_b]))]
''')],
    "C2-p07": [("opus", '''\
def residuals(X, y, w, b):
    return np.sum(X * w, axis=1) + b - y


def ridge_loss(X, y, w, b, lam):
    return np.mean(residuals(X, y, w, b) ** 2) + lam * np.sum(w ** 2)


def ridge_grad_w(X, y, w, b, lam):
    r = residuals(X, y, w, b)
    return 2 / X.shape[0] * np.sum(r[:, None] * X, axis=0) + 2 * lam * w


def ridge_grad_b(X, y, w, b, lam):
    return 2 * np.mean(residuals(X, y, w, b))


loss_val = ridge_loss(X, y, w0, b0, lam)
grad_w = ridge_grad_w(X, y, w0, b0, lam)
grad_b = ridge_grad_b(X, y, w0, b0, lam)

h = 1e-6
gaps = []
for j in range(len(w0)):
    step = np.zeros(len(w0))
    step[j] = h
    slope = (ridge_loss(X, y, w0 + step, b0, lam) - ridge_loss(X, y, w0 - step, b0, lam)) / (2 * h)
    gaps.append(abs(slope - grad_w[j]))
slope_b = (ridge_loss(X, y, w0, b0 + h, lam) - ridge_loss(X, y, w0, b0 - h, lam)) / (2 * h)
gaps.append(abs(slope_b - grad_b))
check_gap = max(gaps)
print(loss_val, grad_w, grad_b, check_gap)
'''), ("opus", '''\
def ridge_loss(X, y, w, b, lam):
    r = (X * w).sum(axis=1) + b - y
    return (r * r).sum() / len(y) + lam * (w * w).sum()


def ridge_grad_w(X, y, w, b, lam):
    r = (X * w).sum(axis=1, keepdims=True) + b - y.reshape(-1, 1)
    return (2 * r * X).mean(axis=0) + 2 * lam * w


def ridge_grad_b(X, y, w, b, lam):
    r = (X * w).sum(axis=1) + b - y
    return float(2 * r.sum() / len(y))


loss_val = float(ridge_loss(X, y, w0, b0, lam))
grad_w = ridge_grad_w(X, y, w0, b0, lam)
grad_b = ridge_grad_b(X, y, w0, b0, lam)

# the checker: weights and bias in one vector; the bans hold inside the three functions only
h = 1e-6
at = np.append(w0, b0)
numeric = np.array([
    (ridge_loss(X, y, (at + e)[:-1], (at + e)[-1], lam)
     - ridge_loss(X, y, (at - e)[:-1], (at - e)[-1], lam)) / (2 * h)
    for e in h * np.eye(len(at))
])
check_gap = np.linalg.norm(numeric - np.append(grad_w, grad_b), ord=np.inf)
''')],
    "C2-p08": [("opus", '''\
def lasso_loss(X, y, w, b, lam):
    resid = np.sum(X * w, axis=1) + b - y
    return np.mean(resid ** 2) + lam * np.sum(np.abs(w))


w_a, b_a = np.array([1.0, -2.0]), 0.5
w_b, b_b = np.array([0.0, -2.5]), 1.0
w_c, b_c = np.array([0.0, 0.0]), 3.0
pen_a, loss_a = lam * np.abs(w_a).sum(), lasso_loss(X, y, w_a, b_a, lam)
pen_b, loss_b = lam * np.abs(w_b).sum(), lasso_loss(X, y, w_b, b_b, lam)
pen_c, loss_c = lam * np.abs(w_c).sum(), lasso_loss(X, y, w_c, b_c, lam)
losses = {"a": loss_a, "b": loss_b, "c": loss_c}
lowest = min(losses, key=losses.get)

h = 1e-6
slope_right = (abs(h) - abs(0)) / h
slope_left = (abs(0) - abs(-h)) / h
kink_jump = slope_right - slope_left
print(losses, lowest, kink_jump)
'''), ("opus", '''\
def lasso_loss(X, y, w, b, lam):
    resid = y - ((X * w).sum(axis=-1) + b)
    return float((resid * resid).sum() / y.size + lam * np.where(w < 0, -w, w).sum())


# the bans hold inside the function only
settings = [(np.array([1, -2]), 0.5), (np.array([0, -2.5]), 1), (np.array([0, 0]), 3)]
(pen_a, loss_a), (pen_b, loss_b), (pen_c, loss_c) = [
    (lam * np.linalg.norm(w, 1), lasso_loss(X, y, w, b, lam)) for w, b in settings
]
lowest = "abc"[np.argmin([loss_a, loss_b, loss_c])]

g = np.abs
h = 10 ** -6
slope_right = (g(h) - g(0)) / h
slope_left = (g(0) - g(-h)) / h
kink_jump = slope_right - slope_left
'''), ("opus", '''\
def lasso_loss(X, y, w, b, lam):
    return ((np.sum(X * w, axis=1) + b - y) ** 2).mean() + lam * np.abs(w).sum()


# the penalties by hand: the statement fixes the candidates and "0.8 throughout"
pen_a = 2.4
pen_b = 2.0
pen_c = 0.0
loss_a = lasso_loss(X, y, np.array([1.0, -2.0]), 0.5, lam)
loss_b = lasso_loss(X, y, np.array([0.0, -2.5]), 1.0, lam)
loss_c = lasso_loss(X, y, np.array([0.0, 0.0]), 3.0, lam)
lowest = "a"
if loss_b < loss_a:
    lowest = "b"
if loss_c < min(loss_a, loss_b):
    lowest = "c"

slope_right = (np.abs(1e-6) - np.abs(0.0)) / 1e-6
slope_left = (np.abs(0.0) - np.abs(-1e-6)) / 1e-6
kink_jump = slope_right - slope_left
''')],
    "C2-p09": [("opus", '''\
preds = np.sum(X * w, axis=1) + b
resid = preds - y
mse_val = np.mean(resid ** 2)
worst_i = int(np.argmax(np.abs(resid)))
print(preds, resid, mse_val, worst_i)
'''), ("opus", '''\
preds = (w[None, :] * X).sum(axis=1) + b
resid = preds - y
squares = resid * resid
mse_val = float(squares.sum()) / len(squares)
worst_i = np.argmax(squares)
''')],
    "C2-p10": [("opus", '''\
def path_mse(W):
    all_preds = np.sum(X[None, :, :] * W[:, None, :], axis=2) + b
    return np.mean((all_preds - y) ** 2, axis=1)


zeros_l1 = np.sum(W_l1 == 0, axis=1)
zeros_l2 = np.sum(W_l2 == 0, axis=1)
mse_l1 = path_mse(W_l1)
mse_l2 = path_mse(W_l2)
first_all_zero_lam = float(lams[np.all(W_l1 == 0, axis=1)].min())
print(zeros_l1, zeros_l2, mse_l1, mse_l2, first_all_zero_lam)
'''), ("opus", '''\
both = np.stack([W_l1, W_l2])
zeros_l1, zeros_l2 = both.shape[2] - np.count_nonzero(both, axis=2)
# (2, 6, 1, d) * (n, d) -> (2, 6, n, d)
errors = (both[:, :, None, :] * X).sum(axis=-1) + b - y
mse_l1, mse_l2 = (errors ** 2).mean(axis=-1)
first_all_zero_lam = float(np.min(np.where(zeros_l1 == W_l1.shape[1], lams, np.inf)))
''')],
    "C2-p13": [("opus", '''\
# (a)
preds = (X * w).sum(axis=1) + b
resid = preds - y
mse_hand = np.mean(resid ** 2)


# (b) the loss is an average in which row i has the share s_i / sum(s)
def weighted_grad_w(X, y, w, b, s):
    share = s / s.sum()
    r = np.sum(X * w, axis=1) + b - y
    return (2 * share[:, None] * r[:, None] * X).sum(axis=0)


def weighted_grad_b(X, y, w, b, s):
    share = s / s.sum()
    return (2 * share * (np.sum(X * w, axis=1) + b - y)).sum()


def weighted_mse(X, y, w, b, s):
    return np.sum(s * (np.sum(X * w, axis=1) + b - y) ** 2) / np.sum(s)


grad_w = weighted_grad_w(X, y, w, b, s)
grad_b = weighted_grad_b(X, y, w, b, s)
h = 1e-6
check_gap = abs((weighted_mse(X, y, w, b + h, s) - weighted_mse(X, y, w, b - h, s)) / (2 * h) - grad_b)
for k in range(2):
    e = np.zeros(2)
    e[k] = h
    numeric = (weighted_mse(X, y, w + e, b, s) - weighted_mse(X, y, w - e, b, s)) / (2 * h)
    check_gap = max(check_gap, abs(numeric - grad_w[k]))

# (c)
ridge_grad = grad_w + 2 * lam * w
diff_vec = ridge_grad - grad_w
formula_gap = np.max(np.abs(diff_vec - 2 * lam * w))
print(grad_w, grad_b, check_gap, ridge_grad, formula_gap)
'''), ("opus", '''\
# (a) by hand, as the statement asks
preds = np.array([2.0, 4.0, 2.0, 4.0])
resid = np.array([-1.0, 1.0, 1.0, 0.0])
mse_hand = 3 / 4


# (b) np.average divides by the sum of its weights
def weighted_grad_w(X, y, w, b, s):
    r = (X * w).sum(axis=1) + b - y
    return np.average(2 * X * r.reshape(-1, 1), axis=0, weights=s)


def weighted_grad_b(X, y, w, b, s):
    r = (X * w).sum(axis=1) + b - y
    return np.average(2 * r, weights=s).item()


grad_w = weighted_grad_w(X, y, w, b, s)
grad_b = weighted_grad_b(X, y, w, b, s)

# the checker may use @: the bans hold inside the two functions
X1 = np.column_stack([X, np.ones(len(y))])
beta = np.append(w, b)


def loss(beta):
    return s @ (X1 @ beta - y) ** 2 / s.sum()


h = 1e-6
numeric = [(loss(beta + e) - loss(beta - e)) / (2 * h) for e in h * np.eye(3)]
check_gap = np.abs(numeric - np.append(grad_w, grad_b)).max()

# (c)
ridge_grad = grad_w + 2 * lam * w
diff_vec = ridge_grad - grad_w
formula_gap = np.abs(diff_vec - 2 * lam * w).max()
'''), ("opus, each row scaled by the root of its weight", '''\
preds = np.sum(X * w, axis=1) + b
resid = preds - y
mse_hand = float(np.mean(resid * resid))


def weighted_grad_w(X, y, w, b, s):
    # the weighted loss is a plain sum of squares of scaled rows
    root = np.sqrt(s / np.sum(s))[:, None]
    rows = root * X
    gaps = np.sum(rows * w, axis=1, keepdims=True) + root * (b - y)[:, None]
    return 2 * np.sum(rows * gaps, axis=0)


def weighted_grad_b(X, y, w, b, s):
    # w and the means alone: the mean prediction less the mean target
    total = np.sum(s)
    mean_row = np.sum(s[:, None] * X, axis=0) / total
    return 2 * (np.sum(mean_row * w) + b - np.sum(s * y) / total)


grad_w = weighted_grad_w(X, y, w, b, s)
grad_b = weighted_grad_b(X, y, w, b, s)


def loss_at(w, b):
    return np.sum(s * (np.sum(X * w, axis=1) + b - y) ** 2) / np.sum(s)


h = 1e-6
slopes = [(loss_at(w + np.array([h, 0]), b) - loss_at(w - np.array([h, 0]), b)) / (2 * h),
          (loss_at(w + np.array([0, h]), b) - loss_at(w - np.array([0, h]), b)) / (2 * h),
          (loss_at(w, b + h) - loss_at(w, b - h)) / (2 * h)]
check_gap = float(np.max(np.abs(np.array(slopes) - np.array([*grad_w, grad_b]))))
ridge_grad = grad_w + 2 * lam * w
diff_vec = ridge_grad - grad_w
formula_gap = float(np.max(np.abs(diff_vec - 2 * lam * w)))
''')],
    "C2-p14": [("opus", '''\
# (a)
def path_mse(X, y):
    preds = np.sum(W[:, None, :] * X[None, :, :], axis=2) + b_path[:, None]
    return np.mean((preds - y) ** 2, axis=1)


mse_train = path_mse(X_train, y_train)
mse_test = path_mse(X_test, y_test)

# (b)
zeros_per_row = np.sum(W == 0, axis=1)

# (c)
best_idx = int(np.argmin(mse_test))
best_lam = float(lams[best_idx])
kept_features = np.nonzero(W[best_idx])[0]
print(mse_train, mse_test, zeros_per_row, best_lam, kept_features)
'''), ("opus", '''\
# (a) examples first, models second
err_train = (X_train[:, None, :] * W).sum(axis=-1) + b_path - y_train[:, None]
err_test = (X_test[:, None, :] * W).sum(axis=-1) + b_path - y_test[:, None]
mse_train = (err_train ** 2).mean(axis=0)
mse_test = (err_test ** 2).mean(axis=0)

# (b) the ban on loops is for (a)
zeros_per_row = np.array([int((row == 0).sum()) for row in W])

# (c)
best_idx = np.argmin(mse_test)
best_lam = lams[best_idx]
rows, columns = np.nonzero(W)
kept_features = columns[rows == best_idx]
''')],
    "C2-p16": [("opus", '''\
mse_S = np.mean((X_test @ w_S + b_S - y_test) ** 2)
mse_B = np.mean((X_test @ w_B + b_B - y_test) ** 2)
better_model = "S" if mse_S < mse_B else "B"
print(mse_S, mse_B, better_model)
'''), ("opus", '''\
def plain_mse(w, b):
    total = 0.0
    for row, target in zip(X_test, y_test):
        total += (sum(x * weight for x, weight in zip(row, w)) + b - target) ** 2
    return float(total / len(y_test))


mse_S, mse_B = plain_mse(w_S, b_S), plain_mse(w_B, b_B)
better_model = min([(mse_S, "S"), (mse_B, "B")])[1]
''')],
    "C2-p17": [("opus", '''\
# (a)
def both_argmin(a, lam1, lam2):
    return np.sign(a) * np.maximum(np.abs(a) - lam1 / 2, 0) / (1 + lam2)


w_both = both_argmin(a, lam1, lam2)

# (b)
w_l1 = both_argmin(a, lam1, 0)
w_l2 = both_argmin(a, 0, lam2)

# (c)
grid = np.linspace(-5, 5, 1000001)
max_anchor_gap = 0.0
for k in range(len(a)):
    costs = (grid - a[k]) ** 2 + lam1 * np.abs(grid) + lam2 * grid ** 2
    max_anchor_gap = max(max_anchor_gap, abs(w_both[k] - grid[np.argmin(costs)]))

# (d)
zeros_both = int(np.sum(w_both == 0))
zeros_l1 = int(np.sum(w_l1 == 0))
zeros_l2 = int(np.sum(w_l2 == 0))
shrink_check = np.max(np.abs(w_l2 - a / (1 + lam2)))
print(w_both, w_l1, w_l2, max_anchor_gap, zeros_both, zeros_l1, zeros_l2, shrink_check)
'''), ("opus, the three cases one by one", '''\
# (a)
def both_argmin(a, lam1, lam2):
    return np.select([2 * a > lam1, 2 * a < -lam1],
                     [(2 * a - lam1) / (2 + 2 * lam2), (2 * a + lam1) / (2 + 2 * lam2)], default=0.0)


w_both, w_l1, w_l2 = (both_argmin(a, *pair) for pair in [(lam1, lam2), (lam1, 0.0), (0.0, lam2)])


# (c) the grid stays inside the checker
def grid_argmin(pull):
    grid = np.linspace(-5, 5, 1000001)
    return grid[((grid - pull) ** 2 + lam1 * np.abs(grid) + lam2 * grid * grid).argmin()]


max_anchor_gap = np.linalg.norm(w_both - np.array([grid_argmin(pull) for pull in a]), ord=np.inf)

# (d)
zeros_both, zeros_l1, zeros_l2 = (len(a) - np.count_nonzero(answer) for answer in (w_both, w_l1, w_l2))
shrink_check = float(np.abs(w_l2 - a / (1 + lam2)).max())
'''), ("opus, the pull less its clipped part", '''\
def both_argmin(a, lam1, lam2):
    return (a - np.clip(a, -lam1 / 2, lam1 / 2)) / (1 + lam2)


w_both = both_argmin(a, lam1, lam2)
w_l1 = both_argmin(a, lam1, 0)
w_l2 = both_argmin(a, 0, lam2)

grid = np.linspace(-5, 5, 1000001)
anchors = []
for pull in a:
    anchors.append(grid[np.argmin((grid - pull) ** 2 + lam1 * np.abs(grid) + lam2 * grid ** 2)])
max_anchor_gap = float(np.max(np.abs(w_both - anchors)))

zeros_both = np.count_nonzero(w_both == 0)
zeros_l1 = np.count_nonzero(w_l1 == 0)
zeros_l2 = np.count_nonzero(w_l2 == 0)
shrink_check = float(np.max(np.abs(w_l2 - a / (1 + lam2))))
''')],
    "C2-p18": [("opus", '''\
# (a)
family = w_base + t_grid[:, None] * u
preds = np.sum(family[:, None, :] * X[None, :, :], axis=2) + b
mse_vals = np.mean((preds - y) ** 2, axis=1)

# (b)
j_best = np.argmin(mse_vals)
t_best = float(t_grid[j_best])
mse_best = float(mse_vals[j_best])

# (c)
second_diffs = np.diff(mse_vals, 2)
parabola_gap = float(second_diffs.max() - second_diffs.min())
print(mse_vals.shape, t_best, mse_best, parabola_gap)
'''), ("opus", '''\
# (a) examples first, settings second
family = w_base + t_grid[:, None] * u
errors = (X[:, None, :] * family).sum(axis=-1) + b - y[:, None]
mse_vals = (errors * errors).sum(axis=0) / len(y)

# (b) the ban on loops is for (a)
mse_best, t_best = min((value, t) for value, t in zip(mse_vals, t_grid))

# (c)
second_diffs = mse_vals[2:] - 2 * mse_vals[1:-1] + mse_vals[:-2]
parabola_gap = float(np.max(second_diffs) - np.min(second_diffs))
''')],
    "C2-p20": [("opus", '''\
def ols_full_rank(X, y):
    X = np.asarray(X)
    y = np.asarray(y)
    if X.ndim != 2 or y.ndim != 1:
        raise ValueError("X must be (n, p) and y must be (n,)")
    n, p = X.shape
    if p == 0 or n < p or y.shape[0] != n:
        raise ValueError("need n >= p >= 1 and matching rows")
    if not (np.issubdtype(X.dtype, np.number) and np.issubdtype(y.dtype, np.number)):
        raise ValueError("the data must be numeric")
    X = X.astype(float)
    y = y.astype(float)
    if not (np.isfinite(X).all() and np.isfinite(y).all()):
        raise ValueError("the data must be finite")
    if np.linalg.matrix_rank(X) != p:
        raise ValueError("the columns of X are dependent")
    G = X.T @ X
    c = X.T @ y
    try:
        beta = np.linalg.solve(G, c)
    except np.linalg.LinAlgError:
        raise ValueError("the Gram matrix is numerically singular") from None
    if not np.isfinite(beta).all():
        raise ValueError("the Gram matrix is numerically singular")
    return beta
'''), ("opus", '''\
# only what the words say: whole numbers stay whole numbers up to the solve
def ols_full_rank(X, y):
    numeric = np.issubdtype(X.dtype, np.number) and np.issubdtype(y.dtype, np.number)
    if not numeric or X.ndim != 2 or y.ndim != 1:
        raise ValueError("malformed input")
    if len(X) != len(y) or X.shape[0] < X.shape[1]:
        raise ValueError("malformed input")
    if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):
        raise ValueError("non-finite input")
    if np.linalg.matrix_rank(X) < X.shape[1]:
        raise ValueError("rank-deficient input")
    G = X.T @ X
    c = X.T @ y
    try:
        beta = np.linalg.solve(G, c)
    except np.linalg.LinAlgError as error:
        raise ValueError("singular Gram matrix") from error
    if not np.all(np.isfinite(beta)):
        raise ValueError("singular Gram matrix")
    return beta
'''), ("opus", '''\
# catches NumPy's error and does not look at the result
def check_input(X, y):
    if X.ndim != 2 or y.ndim != 1 or X.shape[0] != y.shape[0] or X.shape[0] < X.shape[1]:
        raise ValueError("wrong shapes")
    if not (np.isfinite(X).all() and np.isfinite(y).all()):
        raise ValueError("nan or inf in the data")
    if np.linalg.matrix_rank(X) != X.shape[1]:
        raise ValueError("X needs full column rank")


def ols_full_rank(X, y):
    X = np.array(X, dtype=float)
    y = np.array(y, dtype=float)
    check_input(X, y)
    try:
        return np.linalg.solve(X.T @ X, X.T @ y)
    except np.linalg.LinAlgError:
        raise ValueError("singular Gram matrix") from None
''')],
    "C2-p21": [("opus", '''\
# by hand
gram_hand_p21 = np.array([[4, 6, 4], [6, 14, 8], [4, 8, 6]])
rhs_hand_p21 = np.array([10, 21, 13])
beta_num_p21 = np.array([1, 2, 1])
beta_den_p21 = 2

gram_p21 = X.T @ X
rhs_p21 = X.T @ y
beta_solve_p21 = np.linalg.solve(gram_p21, rhs_p21)
beta_exact_p21 = beta_num_p21 / beta_den_p21
pred_p21 = X @ beta_solve_p21
resid_p21 = pred_p21 - y
mse_p21 = np.mean(resid_p21 ** 2)
orthogonality_gap_p21 = np.max(np.abs(X.T @ resid_p21))

common = beta_den_p21
for numerator in beta_num_p21:
    common = gcd(common, int(numerator))
fraction_is_reduced_p21 = common == 1
gram_check_p21 = np.allclose(gram_p21, gram_hand_p21, atol=ATOL, rtol=RTOL)
rhs_check_p21 = np.allclose(rhs_p21, rhs_hand_p21, atol=ATOL, rtol=RTOL)
beta_check_p21 = np.allclose(beta_solve_p21, beta_exact_p21, atol=ATOL, rtol=RTOL)
orthogonality_check_p21 = np.allclose(X.T @ resid_p21, 0.0, atol=ATOL, rtol=RTOL)
print(beta_exact_p21, beta_solve_p21, mse_p21, orthogonality_gap_p21)
'''), ("opus", '''\
gram_hand_p21 = np.array([[4, 6, 4], [6, 14, 8], [4, 8, 6]], dtype=int)
rhs_hand_p21 = np.array([10, 21, 13], dtype=int)
beta_num_p21 = np.array([1, 2, 1], dtype=int)
beta_den_p21 = 2

# sums of outer products of rows; then everything from the normal equations
gram_p21 = (X[:, :, None] * X[:, None, :]).sum(axis=0)
rhs_p21 = (X * y[:, None]).sum(axis=0)
beta_solve_p21 = np.linalg.solve(gram_p21, rhs_p21)
beta_exact_p21 = np.array([n / beta_den_p21 for n in beta_num_p21])
pred_p21 = (X * beta_solve_p21).sum(axis=1)
resid_p21 = pred_p21 - y
mse_p21 = float(resid_p21 @ resid_p21) / len(y)
orthogonality_gap_p21 = float(np.linalg.norm(resid_p21 @ X, ord=np.inf))

fraction_is_reduced_p21 = gcd(*[int(n) for n in beta_num_p21], beta_den_p21) == 1
gram_check_p21 = np.allclose(gram_hand_p21, gram_p21, atol=ATOL, rtol=RTOL)
rhs_check_p21 = np.allclose(rhs_hand_p21, rhs_p21, atol=ATOL, rtol=RTOL)
beta_check_p21 = np.allclose(beta_exact_p21, beta_solve_p21, atol=ATOL, rtol=RTOL)
orthogonality_check_p21 = np.allclose(orthogonality_gap_p21, 0, atol=ATOL, rtol=RTOL)
''')],
    "C2-p23": [("opus", '''\
def ols_pinv(X, y):
    X = np.asarray(X)
    y = np.asarray(y)
    if X.ndim != 2 or y.ndim != 1:
        raise ValueError("X must be (n, p) and y must be (n,)")
    if X.size == 0 or X.shape[0] != y.shape[0]:
        raise ValueError("empty or mismatched data")
    if not (np.issubdtype(X.dtype, np.number) and np.issubdtype(y.dtype, np.number)):
        raise ValueError("the data must be numeric")
    X = X.astype(float)
    y = y.astype(float)
    if not (np.isfinite(X).all() and np.isfinite(y).all()):
        raise ValueError("the data must be finite")
    return np.linalg.pinv(X) @ y
'''), ("opus", '''\
# only what the words say; the product is written from the other side
def ols_pinv(X, y):
    numeric = np.issubdtype(X.dtype, np.number) and np.issubdtype(y.dtype, np.number)
    if not numeric or X.ndim != 2 or y.ndim != 1 or len(X) != len(y):
        raise ValueError("malformed input")
    if X.shape[0] == 0 or X.shape[1] == 0:
        raise ValueError("empty input")
    if not np.all(np.isfinite(X)) or not np.all(np.isfinite(y)):
        raise ValueError("non-finite input")
    return y @ np.linalg.pinv(X).T
''')],
    "C2-p24": [("opus", '''\
# column 3 = column 1 + column 2
z_p24 = np.array([1, 1, -1])
beta_plus_p24 = np.linalg.pinv(X) @ y
beta_family_p24 = beta_plus_p24 + t_grid[:, None] * z_p24
pred_family_p24 = beta_family_p24 @ X.T
resid_family_p24 = pred_family_p24 - y
norms_p24 = np.linalg.norm(beta_family_p24, axis=1)
row_null_dot_p24 = beta_plus_p24 @ z_p24
# the largest entry of X^T r, for each member
normal_gaps_p24 = np.max(np.abs(resid_family_p24 @ X), axis=1)

null_check_p24 = np.allclose(X @ z_p24, 0.0, atol=ATOL, rtol=RTOL)
pred_check_p24 = np.allclose(pred_family_p24, X @ beta_plus_p24, atol=ATOL, rtol=RTOL)
normal_check_p24 = np.allclose(normal_gaps_p24, 0.0, atol=ATOL, rtol=RTOL)
orthogonal_check_p24 = np.allclose(row_null_dot_p24, 0.0, atol=ATOL, rtol=RTOL)
minimum_index_p24 = int(np.argmin(norms_p24))
print(beta_plus_p24, norms_p24, normal_gaps_p24, minimum_index_p24)
'''), ("opus", '''\
# another multiple of the null vector, and the gaps as the length of G beta - c
z_p24 = np.array([-2, -2, 2])
beta_plus_p24 = np.linalg.pinv(X) @ y
beta_family_p24 = beta_plus_p24[None, :] + np.outer(t_grid, z_p24)
pred_family_p24 = (X @ beta_family_p24.T).T
resid_family_p24 = pred_family_p24 - y[None, :]
norms_p24 = np.sqrt((beta_family_p24 ** 2).sum(axis=1))
row_null_dot_p24 = float(beta_plus_p24 @ z_p24)
system_gaps = beta_family_p24 @ (X.T @ X) - X.T @ y
normal_gaps_p24 = np.sqrt((system_gaps ** 2).sum(axis=1))

null_check_p24 = np.allclose(X @ z_p24, np.zeros(5), atol=ATOL, rtol=RTOL)
pred_check_p24 = np.allclose(pred_family_p24, pred_family_p24[0], atol=ATOL, rtol=RTOL)
normal_check_p24 = np.allclose(normal_gaps_p24, np.zeros(len(t_grid)), atol=ATOL, rtol=RTOL)
orthogonal_check_p24 = np.allclose(row_null_dot_p24, 0, atol=ATOL, rtol=RTOL)
minimum_index_p24 = np.argmin(norms_p24)
''')],
    # The unit's in-class Try-its (plan aio-011), solved from the statements and the lesson text above them.
    "c2-try-linear-regression": [("opus: old = (new - shift) / scale, put into the old rule", '''\
new_w = old_w / unit_scale
new_b = old_b - np.sum(new_w * unit_shift)
'''), ("opus: a model is known from its predictions at 0 and at the unit rows", '''\
def old_rule(new_rows):
    return ((new_rows - unit_shift) / unit_scale * old_w).sum(axis=-1) + old_b


new_b = float(old_rule(np.zeros(len(old_w))))
new_w = old_rule(np.eye(len(old_w))) - new_b
''')],
    "c2-try-mse-loss": [("opus", '''\
total = n_rows * mse_before
without = total - (row_pred - typed_target) ** 2
mse_fixed = (without + (row_pred - true_target) ** 2) / n_rows
mse_dropped = without / (n_rows - 1)
'''), ("opus: only the change, and the other squares as an average", '''\
wrong_square = (row_pred - typed_target) ** 2
right_square = (row_pred - true_target) ** 2
mse_fixed = mse_before + (right_square - wrong_square) / n_rows
mse_dropped = mse_before + (mse_before - wrong_square) / (n_rows - 1)
''')],
    "c2-try-normal-equations": [("opus: a clinic's own fit gives back its right-hand side", '''\
rhs_a = gram_a @ beta_a
rhs_b = gram_b @ beta_b
joint_beta = np.linalg.solve(gram_a + gram_b, rhs_a + rhs_b)
'''), ("opus: clinic A's fit, moved by what clinic B disagrees with", '''\
pull_of_b = (gram_b * (beta_b - beta_a)).sum(axis=1)
joint_beta = beta_a + np.linalg.pinv(gram_a + gram_b) @ pull_of_b
''')],
    "c2-try-rank-and-pseudoinverse": [("opus: a settled row is its own projection onto the row space", '''\
P_row = np.linalg.pinv(seen_rows) @ seen_rows
settled = np.abs(fresh_rows @ P_row - fresh_rows).max(axis=1) < 1e-9
'''), ("opus: a settled row adds nothing to the rank", '''\
rank_seen = np.linalg.matrix_rank(seen_rows)
settled = np.array([
    bool(np.linalg.matrix_rank(np.vstack([seen_rows, row])) == rank_seen) for row in fresh_rows
])
'''), ("opus: the null part of each coordinate direction must not move a prediction", '''\
n_columns = seen_rows.shape[1]
null_part = np.eye(n_columns) - np.linalg.pinv(seen_rows) @ seen_rows
settled = []
for row in fresh_rows:
    moves = [abs(np.sum(row * null_part[:, j])) for j in range(n_columns)]
    settled.append(max(moves) < 1e-9)
settled = np.array(settled)
''')],
    "c2-try-l2-regularization": [("opus", '''\
switch_lam = (mse_rule2 - mse_rule1) / (np.sum(w_rule1 ** 2) - np.sum(w_rule2 ** 2))
'''), ("opus: the gap between the losses is a line in lambda", '''\
def gap(lam):
    ridge1 = mse_rule1 + lam * (w_rule1 ** 2).sum()
    ridge2 = mse_rule2 + lam * (w_rule2 ** 2).sum()
    return ridge1 - ridge2


switch_lam = -gap(0) / (gap(1) - gap(0))
''')],
    "c2-try-l1-regularization": [("opus", '''\
right_slopes = mse_slopes + np.where(lasso_w >= 0, lasso_lam, -lasso_lam)
left_slopes = mse_slopes + np.where(lasso_w > 0, lasso_lam, -lasso_lam)
'''), ("opus: an ordinary pull, and the two sides of the kink", '''\
pull = lasso_lam * np.sign(lasso_w)
at_kink = lasso_lam * (lasso_w == 0)
right_slopes = mse_slopes + pull + at_kink
left_slopes = mse_slopes + pull - at_kink
''')],
    "c2-try-sparsity": [("opus: the largest pull that must go sets the strength", '''\
sizes = np.sort(np.abs(feature_pulls))[::-1]
needed_lam = 2 * sizes[n_keep]
'''), ("opus: only the strengths 2|a| can change the count", '''\
needed_lam = np.inf
for size in np.abs(feature_pulls):
    lam = 2 * size
    used = np.sum(np.abs(feature_pulls) > lam / 2)
    if used <= n_keep:
        needed_lam = min(needed_lam, lam)
''')],
}
