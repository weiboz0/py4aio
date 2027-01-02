"""Independent solutions of C9-dimensionality-reduction, written from the statements and lessons alone."""

SOLUTIONS = {
    "C9-p05": [("opus", '''\
mu = X.mean(axis=0)
Xc = X - mu
col_gap = float(np.max(np.abs(Xc.mean(axis=0))))
var_cols = X.var(axis=0, ddof=1)
total_var = float(var_cols.sum())
s = np.linalg.svd(Xc, full_matrices=False)[1]
total_var_svd = float((s ** 2).sum() / (X.shape[0] - 1))
route_gap = float(abs(total_var - total_var_svd))
assert route_gap < 1e-9
print(mu, col_gap, var_cols, total_var, total_var_svd, route_gap)
'''), ("opus: sums over rows in place of mean and var, and the whole square matrix U", '''\
n = len(X)
mu = X.sum(axis=0) / n
Xc = X - mu[None, :]
col_gap = float(np.max(np.abs(Xc.mean(axis=0))))
var_cols = (Xc * Xc).sum(axis=0) / (n - 1)
total_var = float(var_cols.sum())
U, s, Vt = np.linalg.svd(Xc)
total_var_svd = float(np.sum(s * s / (n - 1)))
route_gap = float(abs(total_var - total_var_svd))
assert route_gap < 1e-9
print(mu, col_gap, var_cols, total_var, total_var_svd, route_gap)
''')],
    "C9-p06": [("opus", '''\
U, s, Vt = np.linalg.svd(A, full_matrices=False)
shapes_ok = U.shape == (9, 5) and s.shape == (5,) and Vt.shape == (5, 5)
desc_ok = bool(np.all(s[:-1] >= s[1:]))
recon_gap = float(np.max(np.abs(U @ np.diag(s) @ Vt - A)))
assert recon_gap < 1e-12
fro_gap = float(abs((A ** 2).sum() - (s ** 2).sum()))
assert fro_gap < 1e-9
print(shapes_ok, desc_ok, recon_gap, fro_gap)
'''), ("opus: sigma scales the columns of U; the order check as the lesson writes it", '''\
U, s, Vt = np.linalg.svd(A, full_matrices=False)
shapes_ok = (U.shape, s.shape, Vt.shape) == ((9, 5), (5,), (5, 5))
desc_ok = np.all(np.diff(s) <= 0)
recon_gap = float(np.max(np.abs((U * s) @ Vt - A)))
assert recon_gap < 1e-12
fro_gap = float(np.abs(np.sum(A * A) - s @ s))
assert fro_gap < 1e-9
print(shapes_ok, desc_ok, recon_gap, fro_gap)
''')],
    "C9-p08": [("opus", '''\
Xc = X3 - X3.mean(axis=0)
U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
P2 = Xc @ Vt[:2].T
UV = np.column_stack([t, y])


def sq_dists(A):
    sq = (A ** 2).sum(axis=1)
    D2 = np.maximum(sq[:, None] + sq[None, :] - 2 * A @ A.T, 0.0)
    np.fill_diagonal(D2, np.inf)
    return D2


def knn_preservation(A_orig, A_view, k):
    near_orig = np.argsort(sq_dists(A_orig), axis=1)[:, :k]
    near_view = np.argsort(sq_dists(A_view), axis=1)[:, :k]
    total = 0.0
    for i in range(A_orig.shape[0]):
        total += np.intersect1d(near_orig[i], near_view[i]).size / k
    return total / A_orig.shape[0]


frac_pca = float(knn_preservation(X3, P2, 10))
frac_unroll = float(knn_preservation(X3, UV, 10))
local_winner = "unrolled" if frac_unroll > frac_pca else "pca"
print(frac_pca, frac_unroll, local_winner)
'''), ("opus: no loop, two tables of who lists whom; the scores as U times sigma", '''\
U, s, Vt = np.linalg.svd(X3 - X3.mean(axis=0), full_matrices=False)
P2 = (U * s)[:, :2]
UV = np.column_stack([t, y])


def neighbor_table(A, k):
    count = len(A)
    sq = np.sum(A * A, axis=1)
    D2 = sq[:, None] + sq[None, :] - 2 * A @ A.T
    np.fill_diagonal(D2, np.inf)
    table = np.zeros((count, count), dtype=bool)
    table[np.arange(count)[:, None], np.argsort(D2, axis=1)[:, :k]] = True
    return table


def knn_preservation(A_orig, A_view, k):
    both = neighbor_table(A_orig, k) & neighbor_table(A_view, k)
    return np.mean(both.sum(axis=1) / k)


frac_pca = float(knn_preservation(X3, P2, 10))
frac_unroll = float(knn_preservation(X3, UV, 10))
local_winner = ["pca", "unrolled"][int(frac_unroll > frac_pca)]
print(frac_pca, frac_unroll, local_winner)
''')],
    "C9-p10": [("opus", '''\
Xc = X3 - X3.mean(axis=0)
U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
P2 = Xc @ Vt[:2].T
UV = np.column_stack([t, y])


def dists(A):
    return np.sqrt(((A[:, None, :] - A[None, :, :]) ** 2).sum(axis=2))


D_orig = dists(X3)
D_pca = dists(P2)
D_unr = dists(UV)
proj_never_grows = bool(np.max(D_pca - D_orig) <= 1e-9)
iu = np.triu_indices(600, 1)
stretch_pca = float(np.max(D_pca[iu] / D_orig[iu]))
stretch_unr = float(np.max(D_unr[iu] / D_orig[iu]))
ends_ratio = float(D_unr[0, 599] / D_orig[0, 599])
print(proj_never_grows, stretch_pca, stretch_unr, ends_ratio)
'''), ("opus: the formulas copied as the statement prints them, no conversion added", '''\
U, s, Vt = np.linalg.svd(X3 - X3.mean(axis=0), full_matrices=False)
P2 = U[:, :2] * s[:2]
UV = np.column_stack([t, y])
D_orig = np.sqrt(((X3[:, None, :] - X3[None, :, :]) ** 2).sum(axis=2))
D_pca = np.sqrt(((P2[:, None, :] - P2[None, :, :]) ** 2).sum(axis=2))
D_unr = np.sqrt(((UV[:, None, :] - UV[None, :, :]) ** 2).sum(axis=2))
proj_never_grows = np.max(D_pca - D_orig) <= 1e-9
iu = np.triu_indices(n, 1)
stretch_pca = float(np.max(D_pca[iu] / D_orig[iu]))
stretch_unr = float(np.max(D_unr[iu] / D_orig[iu]))
ends_ratio = D_unr[0, 599] / D_orig[0, 599]
print(proj_never_grows, stretch_pca, stretch_unr, ends_ratio)
''')],
    "C9-p13": [("opus", '''\
mu = X.mean(axis=0)
Xc = X - mu
U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
assert np.max(np.abs(Xc.mean(axis=0))) < 1e-10
comp_var = s ** 2 / (X.shape[0] - 1)
assert abs(X.var(axis=0, ddof=1).sum() - comp_var.sum()) < 1e-9

evr = comp_var / comp_var.sum()
cum = np.cumsum(evr)
r90 = int(np.argmax(cum >= 0.90)) + 1
assert cum[r90 - 1] >= 0.90
assert r90 == 1 or cum[r90 - 2] < 0.90

Vfix = Vt * np.sign(Vt[np.arange(10), np.argmax(np.abs(Vt), axis=1)])[:, None]
T2 = Xc @ Vfix[:2].T
shrinks = []
for a, b in [(0, 1), (0, 2), (1, 2)]:
    full = X[labels == a].mean(axis=0) - X[labels == b].mean(axis=0)
    proj = T2[labels == a].mean(axis=0) - T2[labels == b].mean(axis=0)
    d_full = np.sqrt((full ** 2).sum())
    d_proj = np.sqrt((proj ** 2).sum())
    shrinks.append((d_full - d_proj) / d_full)
worst_shrink = float(max(shrinks))

pc1 = T2[:, 0]
lows, highs, means = np.zeros(3), np.zeros(3), np.zeros(3)
for c in range(3):
    lows[c] = pc1[labels == c].min()
    highs[c] = pc1[labels == c].max()
    means[c] = pc1[labels == c].mean()
order = np.argsort(means)
gaps = lows[order[1:]] - highs[order[:-1]]
j = int(np.argmin(gaps))
min_gap = float(gaps[j])
crowded_pair = tuple(sorted((int(order[j]), int(order[j + 1]))))
print(evr, cum, r90, worst_shrink, min_gap, crowded_pair)
'''), ("opus: no loop; a table of memberships, all three pairs at once, labels left as NumPy integers", '''\
mu = X.sum(axis=0) / len(X)
Xc = X - mu
U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
assert np.abs(Xc.mean(axis=0)).max() < 1e-10
assert abs(np.sum(Xc ** 2) / (len(X) - 1) - np.sum(s ** 2) / (len(X) - 1)) < 1e-9

evr = s ** 2 / np.sum(s ** 2)
cum = np.cumsum(evr)
r90 = int(np.sum(cum < 0.90)) + 1
assert cum[r90 - 1] >= 0.90 and (r90 == 1 or cum[r90 - 2] < 0.90)

largest = Vt[np.arange(10), np.argmax(np.abs(Vt), axis=1)]
Vfix = np.where(largest[:, None] > 0, Vt, -Vt)
T2 = Xc @ Vfix[:2].T

member = labels[:, None] == np.arange(3)
counts = member.sum(axis=0)[:, None]
means_full = member.T @ X / counts
means_proj = member.T @ T2 / counts
one, two = np.triu_indices(3, 1)
d_full = np.sqrt(((means_full[one] - means_full[two]) ** 2).sum(axis=1))
d_proj = np.sqrt(((means_proj[one] - means_proj[two]) ** 2).sum(axis=1))
worst_shrink = float(np.max(1 - d_proj / d_full))

scores = T2[:, :1]
lows = np.where(member, scores, np.inf).min(axis=0)
highs = np.where(member, scores, -np.inf).max(axis=0)
order = np.argsort(means_proj[:, 0])
gaps = lows[order][1:] - highs[order][:-1]
at = np.argmin(gaps)
min_gap = float(gaps[at])
crowded_pair = tuple(np.sort(order[at:at + 2]))
print(evr, cum, r90, worst_shrink, min_gap, crowded_pair)
''')],
    "C9-p16": [("opus", '''\
choices = {"i": "neighbor-map", "ii": "original-space", "iii": "pca"}
kept2 = float(evr_top6[:2].sum())
lost2 = 1 - kept2
print(choices, kept2, lost2)
'''), ("opus: the running total, read at the second component", '''\
choices = dict(i="neighbor-map", iii="pca", ii="original-space")
kept2 = np.cumsum(evr_top6)[1]
lost2 = 1 - kept2
print(choices, kept2, lost2)
''')],
    "C9-p17": [("opus", '''\
count = X.shape[0]
sq = (X ** 2).sum(axis=1)
D2 = np.maximum(sq[:, None] + sq[None, :] - 2 * X @ X.T, 0.0)
np.fill_diagonal(D2, np.inf)
ranked = np.argsort(D2, axis=1)


def graph(k):
    listed = np.zeros((count, count), dtype=bool)
    listed[np.arange(count)[:, None], ranked[:, :k]] = True
    return listed | listed.T


def components(adj):
    reach = adj | np.eye(count, dtype=bool)
    for _ in range(9):
        reach = reach @ reach
    return int(np.unique(reach, axis=0).shape[0])


Adj = graph(6)
different = labels[:, None] != labels[None, :]
n_edges = int(Adj.sum()) // 2
n_cross = int((Adj & different).sum()) // 2
n_components = components(Adj)
n_components_k4 = components(graph(4))

median_nn = float(np.median(np.sqrt(D2.min(axis=1))))
min_cross = float(np.sqrt(D2[different].min()))
print(n_edges, n_cross, n_components, n_components_k4, median_nn, min_cross)
'''), ("opus: distances from differences, the point itself dropped as the first of its row, number matrices", '''\
def build(k):
    D2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(axis=2)
    neighbors = np.argsort(D2, axis=1)[:, 1:k + 1]
    rows = np.repeat(np.arange(400), k)
    adj = np.zeros((400, 400), dtype=bool)
    adj[rows, neighbors.ravel()] = True
    adj[neighbors.ravel(), rows] = True
    reach = (adj | np.eye(400, dtype=bool)).astype(float)
    for _ in range(9):
        reach = (reach @ reach > 0).astype(float)
    return D2, adj, int(np.unique(reach, axis=0).shape[0])


D2, Adj, n_components = build(6)
n_components_k4 = build(4)[2]

one, two = np.where(Adj)
once = one < two
n_edges = int(np.sum(once))
n_cross = int(np.sum(labels[one[once]] != labels[two[once]]))

D = np.sqrt(D2)
median_nn = float(np.median(np.sort(D, axis=1)[:, 1]))
min_cross = float(np.min(D[labels == 0][:, labels == 1]))
print(n_edges, n_cross, n_components, n_components_k4, median_nn, min_cross)
''')],
    "C9-p18": [("opus", '''\
Xc = X3 - X3.mean(axis=0)
U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
P2 = Xc @ Vt[:2].T
P1 = Xc @ Vt[:1].T
UV = np.column_stack([t, y])


def dists(A):
    return np.sqrt(((A[:, None, :] - A[None, :, :]) ** 2).sum(axis=2))


def places(A):
    # row i, column j: the place of point j among the neighbors of point i; i itself has place 0
    D = dists(A)
    np.fill_diagonal(D, -1.0)
    return np.argsort(np.argsort(D, axis=1), axis=1)


def place_faults(A_orig, A_view, k):
    true_place, page_place = places(A_orig), places(A_view)
    intruders = (page_place <= k) & (true_place > k)
    lost = (true_place <= k) & (page_place > k)
    scale = len(A_orig) * k
    return (float((true_place - k)[intruders].sum() / scale),
            float((page_place - k)[lost].sum() / scale))


views = {"p2": P2, "p1": P1, "uv": UV}
faults = {key: place_faults(X3, views[key], 10) for key in views}

D_true, D_p2 = dists(X3), dists(P2)
iu = np.triu_indices(n, 1)
stretch = {"p2": float(np.max(D_p2[iu] / D_true[iu])),
           "p1": float(np.max(dists(P1)[iu] / D_true[iu])),
           "uv": float(np.max(dists(UV)[iu] / D_true[iu]))}

far = np.abs(t[:, None] - t[None, :]) > 2
masked = np.where(far, D_p2, np.inf)
i, j = np.unravel_index(np.argmin(masked), masked.shape)
fn_view_dist = float(D_p2[i, j])
fn_true_dist = float(D_true[i, j])
print(faults, stretch, fn_view_dist, fn_true_dist)
'''), ("opus: one list per point with set differences, the false neighbors from a list of pairs", '''\
U, s, Vt = np.linalg.svd(X3 - X3.mean(axis=0), full_matrices=False)
Vt = Vt * np.sign(Vt[np.arange(3), np.argmax(np.abs(Vt), axis=1)])[:, None]
scores = (X3 - X3.mean(axis=0)) @ Vt.T
P2, P1 = scores[:, :2], scores[:, :1]
UV = np.column_stack([t, y])


def neighbor_lists(A):
    sq = np.sum(A * A, axis=1)
    D2 = np.maximum(sq[:, None] + sq[None, :] - 2 * A @ A.T, 0.0)
    np.fill_diagonal(D2, np.inf)
    return np.argsort(D2, axis=1)[:, :-1]


def place_faults(A_orig, A_view, k):
    near_orig, near_view = neighbor_lists(A_orig), neighbor_lists(A_view)
    intruder_cost = lost_cost = 0.0
    for mine, page in zip(near_orig, near_view):
        # the lists are 0-based: entry number k is place k + 1
        intruder_at = np.nonzero(np.isin(mine, page[:k]))[0]
        lost_at = np.nonzero(np.isin(page, mine[:k]))[0]
        intruder_cost += np.maximum(intruder_at + 1 - k, 0).sum()
        lost_cost += np.maximum(lost_at + 1 - k, 0).sum()
    return float(intruder_cost / (k * len(near_orig))), float(lost_cost / (k * len(near_orig)))


one, two = np.triu_indices(600, 1)


def pair_dists(A):
    return np.sqrt(((A[one] - A[two]) ** 2).sum(axis=1))


true = pair_dists(X3)
faults, stretch = {}, {}
for key, view in (("uv", UV), ("p1", P1), ("p2", P2)):
    faults[key] = place_faults(X3, view, 10)
    stretch[key] = float(np.max(pair_dists(view) / true))

far = np.abs(t[one] - t[two]) > 2
worst = np.argmin(pair_dists(P2)[far])
fn_view_dist = float(pair_dists(P2)[far][worst])
fn_true_dist = float(true[far][worst])
print(faults, stretch, fn_view_dist, fn_true_dist)
''')],
    "C9-p22": [("opus", '''\
class NumpyPCA:
    def __init__(self, n_components):
        self.n_components = n_components

    @staticmethod
    def _check(X, min_rows):
        X = np.asarray(X)
        if X.ndim != 2 or X.shape[0] < min_rows or X.shape[1] < 1:
            raise ValueError("a matrix with enough rows and columns is needed")
        if X.dtype.kind not in "iuf":
            raise ValueError("the entries must be real numbers")
        X = X.astype(float)
        if not np.all(np.isfinite(X)):
            raise ValueError("the entries must be finite")
        return X

    def fit(self, X):
        X = self._check(X, 2)
        n, d = X.shape
        k = self.n_components
        if isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer)):
            raise ValueError("n_components must be an integer")
        if k < 1 or k > d:
            raise ValueError("n_components must lie in 1..d")

        mean = X.mean(axis=0)
        Xc = X - mean
        covariance = Xc.T @ Xc / (n - 1)
        if not np.all(np.isfinite(covariance)):
            raise ValueError("the covariance is not finite")
        eigenvalues, eigenvectors = np.linalg.eigh(covariance)
        if not (np.all(np.isfinite(eigenvalues)) and np.all(np.isfinite(eigenvectors))):
            raise ValueError("the eigenpairs are not finite")

        order = np.argsort(-eigenvalues)
        eigenvalues = np.where(eigenvalues < 0, 0.0, eigenvalues)[order]
        components = eigenvectors[:, order].T[:k]
        scale = eigenvalues.max()
        if scale == 0:
            ratios = np.zeros(k)
        else:
            scaled = eigenvalues / scale
            ratios = scaled[:k] / scaled.sum()

        self.mean_ = mean
        self.components_ = components.copy()
        self.explained_variance_ = eigenvalues[:k].copy()
        self.explained_variance_ratio_ = ratios
        return self

    def transform(self, X):
        if not hasattr(self, "mean_"):
            raise ValueError("fit first")
        X = self._check(X, 1)
        if X.shape[1] != len(self.mean_):
            raise ValueError("another number of features than in fit")
        return (X - self.mean_) @ self.components_.T
'''), ("opus: only the words: an array, a Python integer, `None` until fit succeeds, the argument named X_new", '''\
def is_good_matrix(X):
    if not isinstance(X, np.ndarray) or X.ndim != 2:
        return False
    if not (np.issubdtype(X.dtype, np.integer) or np.issubdtype(X.dtype, np.floating)):
        return False
    return bool(np.isfinite(X).all())


class NumpyPCA:
    def __init__(self, n_components):
        self.n_components = n_components
        self.mean_ = None
        self.components_ = None
        self.explained_variance_ = None
        self.explained_variance_ratio_ = None

    def fit(self, X):
        if not is_good_matrix(X):
            raise ValueError("X must be a finite real numeric matrix")
        n, d = X.shape
        if n < 2 or d < 1:
            raise ValueError("X needs two rows and one column")
        if type(self.n_components) is not int or not 1 <= self.n_components <= d:
            raise ValueError("n_components must be an integer from 1 to d")
        mean = X.mean(axis=0)
        Xc = X - mean
        covariance = Xc.T @ Xc / (n - 1)
        if not np.isfinite(covariance).all():
            raise ValueError("non-finite covariance")
        pairs = np.linalg.eigh(covariance)
        if not np.isfinite(pairs[0]).all() or not np.isfinite(pairs[1]).all():
            raise ValueError("non-finite eigenpairs")
        order = np.argsort(pairs[0])[::-1]
        eigenvalues = pairs[0][order]
        eigenvectors = pairs[1][:, order]
        eigenvalues[eigenvalues < 0] = 0.0
        scale = eigenvalues.max()
        scaled = eigenvalues if scale == 0 else eigenvalues / scale
        total = 1.0 if scale == 0 else scaled.sum()
        self.mean_ = mean
        self.components_ = eigenvectors[:, :self.n_components].T
        self.explained_variance_ = eigenvalues[:self.n_components]
        self.explained_variance_ratio_ = scaled[:self.n_components] / total
        return self

    def transform(self, X_new):
        if self.components_ is None:
            raise ValueError("the model is not fitted")
        if not is_good_matrix(X_new) or X_new.shape[0] == 0 or X_new.shape[1] != self.mean_.shape[0]:
            raise ValueError("X_new does not fit the model")
        return (X_new - self.mean_) @ self.components_.T
''')],
    "C9-p23": [("opus", '''\
def real_matrix(X, min_rows):
    X = np.asarray(X)
    if X.ndim != 2 or X.shape[0] < min_rows or X.shape[1] == 0 or X.dtype.kind not in "iuf":
        raise ValueError("a real numeric matrix is needed")
    X = X.astype(float)
    if not np.isfinite(X).all():
        raise ValueError("every entry must be finite")
    return X


class NumpyPCA:
    def __init__(self, n_components):
        self.n_components = n_components

    def fit(self, X):
        X = real_matrix(X, 2)
        k = self.n_components
        if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or not 1 <= k <= X.shape[1]:
            raise ValueError("n_components must be an integer from 1 to the number of features")
        mean = X.mean(axis=0)
        Xc = X - mean
        covariance = Xc.T @ Xc / (X.shape[0] - 1)
        if not np.isfinite(covariance).all():
            raise ValueError("the covariance overflowed")
        values, vectors = np.linalg.eigh(covariance)
        if not (np.isfinite(values).all() and np.isfinite(vectors).all()):
            raise ValueError("the decomposition failed")
        order = np.argsort(values)[::-1]
        values = np.maximum(values[order], 0.0)
        rows = vectors.T[order]
        if values.max() == 0:
            ratios = np.zeros_like(values)
        else:
            ratios = values / values.max()
            ratios = ratios / ratios.sum()
        self.mean_, self.components_ = mean, rows[:k]
        self.explained_variance_, self.explained_variance_ratio_ = values[:k], ratios[:k]
        return self

    def _need_fit(self):
        if not hasattr(self, "components_"):
            raise ValueError("call fit first")

    def transform(self, X):
        self._need_fit()
        X = real_matrix(X, 1)
        if X.shape[1] != self.components_.shape[1]:
            raise ValueError("wrong number of features")
        return (X - self.mean_) @ self.components_.T

    def fit_transform(self, X):
        self.fit(X)
        return self.transform(X)

    def inverse_transform(self, Z):
        self._need_fit()
        Z = real_matrix(Z, 1)
        if Z.shape[1] != self.components_.shape[0]:
            raise ValueError("wrong number of scores")
        return Z @ self.components_ + self.mean_

    def reduced(self, m):
        self._need_fit()
        if isinstance(m, bool) or not isinstance(m, (int, np.integer)) or m < 1 or m > len(self.components_):
            raise ValueError("m must be an integer from 1 to the number of kept components")
        small = NumpyPCA(m)
        small.mean_ = np.array(self.mean_)
        for name in ("components_", "explained_variance_", "explained_variance_ratio_"):
            setattr(small, name, np.array(getattr(self, name)[:m]))
        return small
'''), ("opus: only the words: the constructor refuses what is never valid, each fault has its own test", '''\
class NumpyPCA:
    def __init__(self, n_components):
        if isinstance(n_components, (bool, np.bool_)):
            raise ValueError("n_components must not be a boolean")
        if not isinstance(n_components, (int, np.integer)):
            raise ValueError("n_components must be an integer")
        if n_components < 1:
            raise ValueError("n_components must be at least 1")
        self.n_components = int(n_components)
        self.fitted = False

    def fit(self, X):
        X = self.checked(X)
        if X.shape[0] < 2:
            raise ValueError("at least two rows are needed")
        if self.n_components > X.shape[1]:
            raise ValueError("more components than features")
        mean = X.sum(axis=0) / X.shape[0]
        Xc = X - mean
        covariance = Xc.T @ Xc / (X.shape[0] - 1)
        if np.isfinite(covariance).sum() < covariance.size:
            raise ValueError("the covariance is not finite")
        eigenvalues, eigenvectors = np.linalg.eigh(covariance)
        if np.isfinite(eigenvalues).sum() < eigenvalues.size:
            raise ValueError("an eigenvalue is not finite")
        if np.isfinite(eigenvectors).sum() < eigenvectors.size:
            raise ValueError("an eigenvector is not finite")
        order = np.argsort(-eigenvalues)
        eigenvalues = eigenvalues[order]
        eigenvalues[eigenvalues < 0] = 0.0
        scale = eigenvalues.max()
        ratios = np.zeros(self.n_components)
        if scale > 0:
            scaled = eigenvalues / scale
            ratios = scaled[:self.n_components] / scaled.sum()
        self.mean_ = mean
        self.components_ = eigenvectors[:, order[:self.n_components]].T
        self.explained_variance_ = eigenvalues[:self.n_components]
        self.explained_variance_ratio_ = ratios
        self.fitted = True
        return self

    def checked(self, M):
        M = np.asarray(M)
        if M.ndim != 2:
            raise ValueError("not a matrix")
        if M.shape[0] == 0 or M.shape[1] == 0:
            raise ValueError("an empty matrix")
        if not np.issubdtype(M.dtype, np.number):
            raise ValueError("not numeric")
        if np.iscomplexobj(M):
            raise ValueError("not real")
        if not np.isfinite(M).all():
            raise ValueError("not finite")
        return M

    def transform(self, X_new):
        if not self.fitted:
            raise ValueError("not fitted yet")
        X_new = self.checked(X_new)
        if X_new.shape[1] != self.mean_.size:
            raise ValueError("wrong number of features")
        return (X_new - self.mean_) @ self.components_.T

    def fit_transform(self, X):
        return self.fit(X).transform(X)

    def inverse_transform(self, Z):
        if not self.fitted:
            raise ValueError("not fitted yet")
        Z = self.checked(Z)
        if Z.shape[1] != self.n_components:
            raise ValueError("wrong number of scores")
        return Z @ self.components_ + self.mean_

    def reduced(self, m):
        import copy
        if not self.fitted:
            raise ValueError("not fitted yet")
        small = NumpyPCA(m)                  # the constructor refuses what is no positive integer
        if m > self.n_components:
            raise ValueError("more components than the fitted model keeps")
        small.__dict__.update(copy.deepcopy(self.__dict__), n_components=int(m))
        keep = np.arange(self.n_components) < m
        small.components_ = small.components_[keep]
        small.explained_variance_ = small.explained_variance_[keep]
        small.explained_variance_ratio_ = small.explained_variance_ratio_[keep]
        return small
''')],
    "C9-p24": [("opus", '''\
class NumpyPCA:
    def __init__(self, n_components):
        self.n_components = n_components

    def _matrix(self, X, min_rows, width=None):
        X = np.asarray(X)
        if X.ndim != 2 or X.dtype.kind not in "iuf":
            raise ValueError("expected a real numeric matrix")
        if X.shape[0] < min_rows or X.shape[1] < 1:
            raise ValueError("too few rows or columns")
        if width is not None and X.shape[1] != width:
            raise ValueError("wrong number of columns")
        if not np.isfinite(X).all():
            raise ValueError("expected finite entries")
        return X.astype(float)

    def fit(self, X):
        X = self._matrix(X, 2)
        n, d = X.shape
        k = self.n_components
        if isinstance(k, bool) or not isinstance(k, (int, np.integer)) or k < 1 or k > d:
            raise ValueError("n_components must be an integer from 1 to d")
        mean = X.mean(axis=0)
        centered = X - mean
        covariance = centered.T @ centered / (n - 1)
        if not np.isfinite(covariance).all():
            raise ValueError("the covariance is not finite")
        values, vectors = np.linalg.eigh(covariance)
        if not np.isfinite(values).all() or not np.isfinite(vectors).all():
            raise ValueError("the eigenpairs are not finite")
        order = np.argsort(values)[::-1]
        values = np.maximum(values[order], 0.0)
        ratios = np.zeros(d)
        if values[0] > 0:
            scaled = values / values[0]
            ratios = scaled / scaled.sum()
        self.mean_ = mean
        self.components_ = vectors[:, order[:k]].T
        self.explained_variance_ = values[:k]
        self.explained_variance_ratio_ = ratios[:k]
        return self

    def transform(self, X):
        if not hasattr(self, "components_"):
            raise ValueError("fit must come first")
        X = self._matrix(X, 1, self.components_.shape[1])
        return (X - self.mean_) @ self.components_.T

    def fit_transform(self, X):
        return self.fit(X).transform(X)

    def inverse_transform(self, Z):
        if not hasattr(self, "components_"):
            raise ValueError("fit must come first")
        Z = self._matrix(Z, 1, self.components_.shape[0])
        return Z @ self.components_ + self.mean_


def subspace_projector(model):
    if not hasattr(model, "components_"):
        raise ValueError("fit must come first")
    return model.components_.T @ model.components_


def same_subspace(model_a, model_b):
    first, second = subspace_projector(model_a), subspace_projector(model_b)
    if model_a.components_.shape != model_b.components_.shape:
        return False
    return bool((np.abs(first - second) <= ATOL).all())


X_cut = np.array([
    [6.0, 3.0, -4.0, 1.0],
    [5.0, 0.0, -3.0, 4.0],
    [1.0, -2.0, -5.0, 0.0],
    [2.0, -1.0, 0.0, 5.0],
    [7.0, 4.0, 1.0, 6.0],
    [6.0, -1.0, 0.0, 1.0],
    [3.0, 2.0, -1.0, 2.0],
    [2.0, 3.0, -4.0, 5.0],
])


def cut_answers(X):
    _, sizes, directions = np.linalg.svd(X - X.mean(axis=0), full_matrices=False)
    variance = sizes ** 2 / (len(X) - 1)
    gap_after = np.append(variance[:-1] - variance[1:], np.inf)
    must_agree = [int(k) for k in np.flatnonzero(gap_after >= 1e-9) + 1]
    k = next(k for k in range(1, 5) if k not in must_agree)
    rows_1 = directions[:k]
    mixed = np.cos(1.0) * directions[k - 1] + np.sin(1.0) * directions[k]
    rows_2 = np.vstack([directions[:k - 1], mixed])
    return must_agree, rows_1, rows_2


must_agree, rows_1, rows_2 = cut_answers(X_cut)
'''), ("opus: only the words: ascending eigenpairs read from the back, `None` until fit succeeds", '''\
def check_matrix(M):
    M = np.asarray(M)
    if not (np.issubdtype(M.dtype, np.integer) or np.issubdtype(M.dtype, np.floating)):
        raise ValueError("real numbers only")
    if M.ndim != 2 or 0 in M.shape:
        raise ValueError("a matrix with rows and columns only")
    if not np.all(np.isfinite(M)):
        raise ValueError("finite numbers only")
    return M


def check_fitted(model):
    if model.components_ is None:
        raise ValueError("the model is not fitted")


class NumpyPCA:
    def __init__(self, n_components):
        self.n_components = n_components
        self.mean_ = self.components_ = None
        self.explained_variance_ = self.explained_variance_ratio_ = None

    def fit(self, X):
        X = check_matrix(X)
        k = self.n_components
        if isinstance(k, (bool, np.bool_)) or not isinstance(k, (int, np.integer)):
            raise ValueError("n_components must be a non-boolean integer")
        if X.shape[0] < 2 or not 1 <= k <= X.shape[1]:
            raise ValueError("too few rows, or n_components out of range")
        mean = X.mean(axis=0)
        Xc = X - mean
        covariance = Xc.T @ Xc / (X.shape[0] - 1)
        if not np.all(np.isfinite(covariance)):
            raise ValueError("non-finite covariance")
        w, Q = np.linalg.eigh(covariance)
        if not (np.all(np.isfinite(w)) and np.all(np.isfinite(Q))):
            raise ValueError("non-finite eigenpairs")
        order = np.argsort(w)
        w, Q = w[order][::-1], Q[:, order][:, ::-1]
        w = w * (w > 0)
        scale = w.max()
        if scale == 0:
            ratios = np.zeros(k)
        else:
            scaled = w / scale
            ratios = scaled[:k] / scaled.sum()
        new = (mean, Q.T[:k], w[:k], ratios)
        self.mean_, self.components_, self.explained_variance_, self.explained_variance_ratio_ = new
        return self

    def transform(self, X_new):
        check_fitted(self)
        X_new = check_matrix(X_new)
        if X_new.shape[1] != self.mean_.shape[0]:
            raise ValueError("wrong number of features")
        return (X_new - self.mean_) @ self.components_.T

    def fit_transform(self, X):
        self.fit(X)
        return self.transform(X)

    def inverse_transform(self, Z):
        check_fitted(self)
        Z = check_matrix(Z)
        if Z.shape[1] != self.components_.shape[0]:
            raise ValueError("wrong number of scores")
        return Z @ self.components_ + self.mean_


def subspace_projector(model):
    check_fitted(model)
    projector = model.components_.T @ model.components_
    if not np.all(np.isfinite(projector)):
        raise ValueError("non-finite projector")
    return projector


def same_subspace(model_a, model_b):
    check_fitted(model_a)
    check_fitted(model_b)
    if model_a.components_.shape[0] != model_b.components_.shape[0]:
        return False
    if model_a.components_.shape[1] != model_b.components_.shape[1]:
        return False
    difference = subspace_projector(model_a) - subspace_projector(model_b)
    return float(np.abs(difference).max()) <= ATOL


X_cut = np.array([
    [6.0, 3.0, -4.0, 1.0],
    [5.0, 0.0, -3.0, 4.0],
    [1.0, -2.0, -5.0, 0.0],
    [2.0, -1.0, 0.0, 5.0],
    [7.0, 4.0, 1.0, 6.0],
    [6.0, -1.0, 0.0, 1.0],
    [3.0, 2.0, -1.0, 2.0],
    [2.0, 3.0, -4.0, 5.0],
])


def cut_answers(X):
    spread = np.cov(X, rowvar=False)
    w, Q = np.linalg.eigh(spread)
    w, Q = w[::-1], Q[:, ::-1]
    must_agree, cuts = [], []
    for k in range(1, 5):
        if k < 4 and abs(w[k - 1] - w[k]) < 1e-9:
            cuts.append(k)
        else:
            must_agree.append(k)
    k = cuts[0]
    tied = np.flatnonzero(np.abs(w - w[k - 1]) < 1e-9)
    before = [Q[:, j] for j in range(tied[0])]
    inside = k - len(before)             # how many of the equal variances are kept
    rows_1 = np.array(before + [Q[:, j] for j in tied[:inside]])
    rows_2 = np.array(before + [Q[:, j] for j in tied[::-1][:inside]])
    return must_agree, rows_1, rows_2


must_agree, rows_1, rows_2 = cut_answers(X_cut)
''')],
    "c9-try-pca": [("opus", '''\
def shelf_order(table):
    centered = table - table.mean(axis=0)
    Vt = np.linalg.svd(centered, full_matrices=False)[2]
    place = centered @ Vt[0]
    if place[0] < 0:
        place = -place
    return np.argsort(place)[::-1]

print(shelf_order(melon_table))
'''), ("opus: the covariance route, and the finished line turned round where needed", '''\
def shelf_order(table):
    centered = table - table.mean(axis=0)
    values, vectors = np.linalg.eigh(centered.T @ centered / (len(table) - 1))
    place = centered @ vectors[:, np.argmax(values)]
    order = np.argsort(place)
    return order if place[0] < 0 else order[::-1]

print(shelf_order(melon_table))
''')],
    "c9-try-numpy-pca-class": [("opus", '''\
def sizes_after(tables, new_row, k):
    scores = None
    for table in tables:
        if len(table) < 2 or not np.isfinite(table).all():
            continue
        mean = table.mean(axis=0)
        centered = table - mean
        covariance = centered.T @ centered / (len(table) - 1)
        if not np.isfinite(covariance).all():
            continue
        values, vectors = np.linalg.eigh(covariance)
        if not (np.isfinite(values).all() and np.isfinite(vectors).all()):
            continue
        order = np.argsort(values)[::-1][:k]
        scores = np.abs((new_row - mean) @ vectors[:, order])
    return scores

print(sizes_after(daily_tables, late_row, 2))
'''), ("opus: backwards to the last good table, then the centered SVD", '''\
def sizes_after(tables, new_row, k):
    for table in reversed(tables):
        n = table.shape[0]
        if n < 2:
            continue
        mean = table.sum(axis=0) / n
        centered = table - mean
        # a nan or inf anywhere in the table also reaches this matrix
        if np.isfinite(centered.T @ centered / (n - 1)).all():
            _, s, Vt = np.linalg.svd(centered)
            if np.isfinite(s ** 2 / (n - 1)).all():  # the eigenvalues of the covariance
                return np.abs(Vt[:k] @ (new_row - mean))

print(sizes_after(daily_tables, late_row, 3))
'''), ("opus: the mean from weights, which cannot overflow", '''\
def sizes_after(tables, new_row, k):
    for table in tables:
        if len(table) < 2 or not np.isfinite(table).all():
            continue
        center = np.full(len(table), 1 / len(table)) @ table
        covariance = (table - center).T @ (table - center) / (len(table) - 1)
        if np.isfinite(covariance).all() and np.isfinite(np.linalg.eigvalsh(covariance)).all():
            mean, last = center, covariance
    values, vectors = np.linalg.eigh(last)
    return np.abs((new_row - mean) @ vectors[:, np.argsort(values)[::-1][:k]])
''')],
    "c9-try-truncated-svd": [("opus", '''\
def worst_row(table, r):
    U, s, Vt = np.linalg.svd(table, full_matrices=False)
    rebuilt = U[:, :r] @ np.diag(s[:r]) @ Vt[:r]
    damage = np.sqrt(((table - rebuilt) ** 2).sum(axis=1))
    i = int(np.argmax(damage))
    return i, float(damage[i])

print(worst_row(stock_table, stock_rank))
'''), ("opus: only the dropped components, row by row", '''\
def worst_row(table, r):
    U, s, _ = np.linalg.svd(table, full_matrices=False)
    lost = ((U[:, r:] * s[r:]) ** 2).sum(axis=1)
    return np.argmax(lost), np.sqrt(lost.max())

print(worst_row(stock_table, stock_rank))
''')],
    "c9-try-local-structure": [("opus", '''\
def compare_maps(map_1, map_2, nearest):
    def score(page):
        places = []
        for i in range(len(page)):
            distance = np.sqrt(((page - page[i]) ** 2).sum(axis=1))
            order = [j for j in np.argsort(distance) if j != i]
            places.append(order.index(nearest[i]) + 1)
        return sum(places) / len(places)
    score_1, score_2 = score(map_1), score(map_2)
    return score_1, score_2, 1 if score_1 < score_2 else 2

print(compare_maps(page_1, page_2, true_nearest))
'''), ("opus: a place is the number of songs that are not farther away, oneself left out", '''\
def compare_maps(map_1, map_2, nearest):
    rows = np.arange(len(nearest))
    scores = []
    for page in (map_1, map_2):
        squares = ((page[:, None, :] - page[None, :, :]) ** 2).sum(axis=2)
        true_one = squares[rows, nearest]
        places = (squares < true_one[:, None]).sum(axis=1)   # oneself counts here as the 1
        scores.append(places.mean())
    return scores[0], scores[1], int(np.argmin(scores)) + 1

print(compare_maps(page_1, page_2, true_nearest))
''')],
}
