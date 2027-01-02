"""Independent solutions of F7-kernels-convex-optimization, written from the statements and lessons alone."""

SOLUTIONS = {
    "F7-p05": [("opus", '''\
def psd_report(A):
    if not isinstance(A, np.ndarray) or A.dtype.kind not in "iuf":
        raise ValueError("A must be a real-numeric array")
    if A.ndim != 2 or A.shape[0] != A.shape[1] or A.shape[0] < 1:
        raise ValueError("A must be square and nonempty")
    if not np.isfinite(A).all():
        raise ValueError("A must be finite")
    M = A.astype(float)
    if not np.allclose(M, M.T, atol=ATOL, rtol=RTOL):
        return {"symmetric": False, "min_eigenvalue": None, "psd": False}
    smallest = float(np.linalg.eigvalsh((M + M.T) / 2).min())
    return {"symmetric": True, "min_eigenvalue": smallest, "psd": smallest >= -ATOL}
'''), ("opus: halves added, and the values of eigh", '''\
def psd_report(A):
    good = (isinstance(A, np.ndarray) and np.issubdtype(A.dtype, np.number) and np.isrealobj(A)
            and A.ndim == 2 and A.shape[0] == A.shape[1] and A.size > 0 and bool(np.all(np.isfinite(A))))
    if not good:
        raise ValueError("A must be a finite real square array")
    report = {"symmetric": bool(np.allclose(A, A.T, atol=ATOL, rtol=RTOL)), "min_eigenvalue": None, "psd": False}
    if report["symmetric"]:
        values, _ = np.linalg.eigh(0.5 * A + 0.5 * A.T)
        report["min_eigenvalue"] = float(values[0])
        report["psd"] = bool(values[0] >= -ATOL)
    return report
''')],
    "F7-p06": [("opus", '''\
def poly2_gram(X):
    if not isinstance(X, np.ndarray) or X.dtype.kind not in "iuf":
        raise ValueError("X must be a real-numeric array")
    if X.ndim != 2 or 0 in X.shape or not np.isfinite(X).all():
        raise ValueError("X must be finite with shape (n, d)")
    rows = X.astype(float)
    return (1.0 + rows @ rows.T) ** 2
'''), ("opus: an explicit feature map", '''\
def poly2_gram(X):
    if not (isinstance(X, np.ndarray) and np.issubdtype(X.dtype, np.number) and np.isrealobj(X)):
        raise ValueError("X must be a real-numeric array")
    if X.ndim != 2 or X.size == 0 or not np.all(np.isfinite(X)):
        raise ValueError("X must be finite with shape (n, d)")
    n, d = X.shape
    Z = np.array(X, dtype=float)
    products = [Z[:, i] * Z[:, j] for i in range(d) for j in range(d)]
    Phi = np.column_stack([np.ones(n), np.sqrt(2.0) * Z] + products)
    return Phi @ Phi.T
'''), ("opus: pair by pair", '''\
def poly2_gram(X):
    if type(X) is not np.ndarray or X.dtype.kind not in "iuf" or X.ndim != 2:
        raise ValueError("X must be a real-numeric array of shape (n, d)")
    if X.shape[0] < 1 or X.shape[1] < 1 or not np.isfinite(X).all():
        raise ValueError("X must be nonempty and finite")
    n = len(X)
    K = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            K[i, j] = (1.0 + sum(float(u) * float(w) for u, w in zip(X[i], X[j]))) ** 2
    return K
''')],
    "F7-p07": [("opus", '''\
def negative_eigen_witness(K):
    if not isinstance(K, np.ndarray) or K.dtype.kind not in "iuf":
        raise ValueError("K must be a real-numeric array")
    if K.ndim != 2 or K.shape[0] != K.shape[1] or K.shape[0] < 1 or not np.isfinite(K).all():
        raise ValueError("K must be finite, square and nonempty")
    M = K.astype(float)
    if not np.allclose(M, M.T, atol=ATOL, rtol=RTOL):
        raise ValueError("K must be symmetric")
    values, vectors = np.linalg.eigh((M + M.T) / 2)
    if not values[0] < -ATOL:
        raise ValueError("no eigenvalue below the tolerance")
    return float(values[0]), vectors[:, 0]
'''), ("opus: the top singular vector of a shifted matrix", '''\
def negative_eigen_witness(K):
    if not (isinstance(K, np.ndarray) and np.issubdtype(K.dtype, np.number) and np.isrealobj(K)):
        raise ValueError("K must be a real-numeric array")
    if K.ndim != 2 or K.shape[0] != K.shape[1] or K.size == 0 or not np.all(np.isfinite(K)):
        raise ValueError("K must be finite, square and nonempty")
    if not np.allclose(K, K.T, atol=ATOL, rtol=RTOL):
        raise ValueError("K must be symmetric")
    S = 0.5 * K + 0.5 * K.T
    lam = np.linalg.eigvalsh(S).min()
    if lam >= -ATOL:
        raise ValueError("no eigenvalue below the tolerance")
    # shift * I - S has no negative eigenvalue, and its largest belongs to the smallest of S
    shift = np.abs(S).sum(axis=1).max()
    v = np.linalg.svd(shift * np.eye(len(S)) - S)[2][0]
    return float(lam), -v / np.linalg.norm(v)
''')],
    "F7-p08": [("opus", '''\
def halfspace_combinations(A, b, X, Y, theta):
    for array in (A, b, X, Y):
        if not isinstance(array, np.ndarray) or array.dtype.kind not in "iuf" or not np.isfinite(array).all():
            raise ValueError("every array must be finite and real-numeric")
    if A.ndim != 2 or A.size == 0 or b.shape != (A.shape[0],):
        raise ValueError("A must have shape (m, d) and b shape (m,)")
    if X.ndim != 2 or X.size == 0 or X.shape != Y.shape or X.shape[1] != A.shape[1]:
        raise ValueError("X and Y must have the same shape (n, d)")
    if isinstance(theta, bool) or not isinstance(theta, (int, float, np.integer, np.floating)):
        raise ValueError("theta must be a real number")
    if not 0 <= theta <= 1:
        raise ValueError("theta must lie in [0, 1]")
    A, b, X, Y = A.astype(float), b.astype(float), X.astype(float), Y.astype(float)
    theta = float(theta)
    for points in (X, Y):
        if (points @ A.T > b + ATOL).any():
            raise ValueError("every row must be feasible")
    Z = (1 - theta) * X + theta * Y
    return Z, b[None, :] - Z @ A.T
'''), ("opus: a step from X towards Y, and slacks mixed", '''\
def halfspace_combinations(A, b, X, Y, theta):
    def real(array, ndim):
        if not isinstance(array, np.ndarray) or array.ndim != ndim or array.size == 0:
            raise ValueError("wrong type or shape")
        if not np.issubdtype(array.dtype, np.number) or np.iscomplexobj(array) or not np.all(np.isfinite(array)):
            raise ValueError("values must be finite real numbers")
        return np.array(array, dtype=float)

    A, b, X, Y = real(A, 2), real(b, 1), real(X, 2), real(Y, 2)
    m, d = A.shape
    if len(b) != m or X.shape != Y.shape or X.shape[1] != d:
        raise ValueError("the shapes do not match")
    if type(theta) is bool or not isinstance(theta, (int, float, np.integer, np.floating)):
        raise ValueError("theta must be a real number")
    if not np.isfinite(theta) or theta < 0 or theta > 1:
        raise ValueError("theta must lie in [0, 1]")
    weight = float(theta)
    slack_X = b - np.einsum("nd,md->nm", X, A)
    slack_Y = b - np.einsum("nd,md->nm", Y, A)
    if min(slack_X.min(), slack_Y.min()) < -ATOL:
        raise ValueError("every row must be feasible")
    return X + weight * (Y - X), (1 - weight) * slack_X + weight * slack_Y
''')],
    "F7-p09": [("opus", '''\
def jensen_gaps(f, X, Y, theta):
    def check(array, shape=None):
        if not isinstance(array, np.ndarray) or array.dtype.kind not in "iuf":
            raise ValueError("expected a real-numeric array")
        if array.size == 0 or not np.isfinite(array).all():
            raise ValueError("expected finite values")
        if shape is not None and array.shape != shape:
            raise ValueError("expected the input shape")

    check(X)
    check(Y, X.shape)
    if isinstance(theta, bool) or not isinstance(theta, (int, float, np.integer, np.floating)):
        raise ValueError("theta must be a real number")
    if not 0 <= theta <= 1:
        raise ValueError("theta must lie in [0, 1]")
    if not callable(f):
        raise ValueError("f must be callable")
    theta = float(theta)
    mix = (1 - theta) * X + theta * Y
    values = []
    for points in (X, Y, mix):
        out = f(points.copy())
        check(out, X.shape)
        values.append(out.astype(float))
    return (1 - theta) * values[0] + theta * values[1] - values[2]
'''), ("opus: float copies, one call after another", '''\
def jensen_gaps(f, X, Y, theta):
    if not callable(f):
        raise ValueError("f must be callable")
    for array in (X, Y):
        if not isinstance(array, np.ndarray) or not np.issubdtype(array.dtype, np.number) or np.iscomplexobj(array):
            raise ValueError("X and Y must be real-numeric arrays")
        if array.size < 1 or not np.all(np.isfinite(array)):
            raise ValueError("X and Y must be nonempty and finite")
    if X.shape != Y.shape:
        raise ValueError("X and Y must have the same shape")
    if type(theta) is bool or not isinstance(theta, (int, float, np.integer, np.floating)):
        raise ValueError("theta must be a real number")
    if not np.isfinite(theta) or theta < 0 or theta > 1:
        raise ValueError("theta must lie in [0, 1]")

    def call(points):
        out = f(np.array(points, dtype=float))
        if not isinstance(out, np.ndarray) or out.shape != X.shape:
            raise ValueError("f must return an array of the input shape")
        if not np.issubdtype(out.dtype, np.number) or np.iscomplexobj(out) or not np.all(np.isfinite(out)):
            raise ValueError("f must return finite real numbers")
        return np.array(out, dtype=float)

    weight = float(theta)
    at_x = call(X)
    at_y = call(Y)
    at_mix = call(X + weight * (Y.astype(float) - X))
    return at_x + weight * (at_y - at_x) - at_mix
''')],
    "F7-p10": [("opus: only what the words say", '''\
def kkt_residuals(grad_f, g_values, g_grads, h_values, h_grads, lam, nu):
    arrays = (grad_f, g_values, g_grads, h_values, h_grads, lam, nu)
    for array in arrays:
        if not isinstance(array, np.ndarray) or array.dtype.kind not in "iuf":
            raise ValueError("every input must be a real-numeric array")
        if not np.isfinite(array).all():
            raise ValueError("every input must be finite")
    if grad_f.ndim != 1 or g_values.ndim != 1 or h_values.ndim != 1:
        raise ValueError("grad_f, g_values and h_values must be one-dimensional")
    d, m, r = len(grad_f), len(g_values), len(h_values)
    if d < 1 or lam.shape != (m,) or nu.shape != (r,) or g_grads.shape != (m, d) or h_grads.shape != (r, d):
        raise ValueError("the shapes do not match")
    grad_f, g_values, g_grads, h_values, h_grads, lam, nu = [array.astype(np.float64) for array in arrays]

    gradient = grad_f + g_grads.T @ lam + h_grads.T @ nu
    products = lam * g_values
    if not np.isfinite(gradient).all() or not np.isfinite(products).all():
        raise ValueError("a computed value is not finite")
    return {
        "primal_inequality": max(0.0, float(g_values.max())) if m > 0 else 0.0,
        "primal_equality": float(np.abs(h_values).max()) if r > 0 else 0.0,
        "dual_feasibility": max(0.0, float((-lam).max())) if m > 0 else 0.0,
        "stationarity": float(np.abs(gradient).max()),
        "complementarity": float(np.abs(products).max()) if m > 0 else 0.0,
    }
'''), ("opus: the constraints stacked, and a zero put before each maximum", '''\
def kkt_residuals(grad_f, g_values, g_grads, h_values, h_grads, lam, nu):
    def real(array, *shape):
        if not isinstance(array, np.ndarray) or not np.issubdtype(array.dtype, np.number) or np.iscomplexobj(array):
            raise ValueError("expected a real-numeric array")
        if array.shape != shape or not np.all(np.isfinite(array)):
            raise ValueError("wrong shape, or a value that is not finite")
        return np.array(array, dtype=np.float64)

    def largest(values):
        if not np.all(np.isfinite(values)):
            raise ValueError("a computed value is not finite")
        return float(np.max(np.concatenate([np.zeros(1), values])))

    d, m, r = np.size(grad_f), np.size(g_values), np.size(h_values)
    if d < 1:
        raise ValueError("d must be at least 1")
    gradient = real(grad_f, d)
    g, lam = real(g_values, m), real(lam, m)
    h, nu = real(h_values, r), real(nu, r)
    slopes = np.vstack([real(g_grads, m, d), real(h_grads, r, d)])
    return {
        "primal_inequality": largest(g),
        "primal_equality": largest(np.abs(h)),
        "dual_feasibility": largest(-lam),
        "stationarity": largest(np.abs(gradient + np.concatenate([lam, nu]) @ slopes)),
        "complementarity": largest(np.abs(lam * g)),
    }
'''), ("opus: loops over plain numbers", '''\
def kkt_residuals(grad_f, g_values, g_grads, h_values, h_grads, lam, nu):
    dims = ((grad_f, 1), (g_values, 1), (g_grads, 2), (h_values, 1), (h_grads, 2), (lam, 1), (nu, 1))
    for array, ndim in dims:
        if not isinstance(array, np.ndarray) or array.dtype.kind not in "iuf" or array.ndim != ndim:
            raise ValueError("wrong type or number of axes")
        if not np.isfinite(array).all():
            raise ValueError("every input must be finite")
    d, m, r = grad_f.shape[0], g_values.shape[0], h_values.shape[0]
    if d == 0 or g_grads.shape != (m, d) or h_grads.shape != (r, d) or lam.shape != (m,) or nu.shape != (r,):
        raise ValueError("the shapes do not match")

    def finite(value):
        if not np.isfinite(value):
            raise ValueError("a computed value is not finite")
        return value

    inequality = equality = dual = stationarity = slackness = 0.0
    for i in range(m):
        inequality = max(inequality, float(g_values[i]))
        dual = max(dual, -float(lam[i]))
        slackness = max(slackness, abs(finite(float(lam[i]) * float(g_values[i]))))
    for j in range(r):
        equality = max(equality, abs(float(h_values[j])))
    for k in range(d):
        total = float(grad_f[k])
        for i in range(m):
            total = finite(total + float(g_grads[i, k]) * float(lam[i]))
        for j in range(r):
            total = finite(total + float(h_grads[j, k]) * float(nu[j]))
        stationarity = max(stationarity, abs(total))
    return {"primal_inequality": inequality, "primal_equality": equality, "dual_feasibility": dual,
            "stationarity": stationarity, "complementarity": slackness}
''')],
    "F7-p13": [("opus", '''\
K_p13 = (1.0 + x_p13[:, None] * x_p13[None, :]) ** 2
Phi_p13 = np.column_stack([np.ones(len(x_p13)), np.sqrt(2.0) * x_p13, x_p13 ** 2])
feature_gap_p13 = float(np.abs(K_p13 - Phi_p13 @ Phi_p13.T).max())
K_bad_p13 = K_p13 - 2.0
bad_energy_p13 = float(a_p13 @ K_bad_p13 @ a_p13)
'''), ("opus: loops, rows and a sum over pairs", '''\
K_p13 = np.array([[1.0 + 2.0 * x * z + (x * z) ** 2 for z in x_p13] for x in x_p13])
Phi_p13 = np.array([[1.0, np.sqrt(2.0) * t, t * t] for t in x_p13])
feature_gap_p13 = float(np.max(np.abs(np.einsum("ik,jk->ij", Phi_p13, Phi_p13) - K_p13)))
K_bad_p13 = K_p13 - np.full(K_p13.shape, 2.0)
bad_energy_p13 = float((np.outer(a_p13, a_p13) * K_bad_p13).sum())
''')],
    "F7-p14": [("opus: results by hand", '''\
x_star_p14 = 2.0
lambda_star_p14 = 6.0
primal_value_p14 = 9.0
residuals_p14 = np.array([0.0, 0.0, 0.0, 0.0])
dual_value_p14 = 9.0
slater_x_p14 = 3.0
'''), ("opus: each value from the one before", '''\
def g(x):
    return 2.0 - x


def L(x, lam):
    return (x + 1.0) ** 2 + lam * g(x)


x_star_p14 = max(-1.0, 2.0)
lambda_star_p14 = 2.0 * (x_star_p14 + 1.0)
primal_value_p14 = (x_star_p14 + 1.0) ** 2
residuals_p14 = np.array([
    max(g(x_star_p14), 0.0),
    max(-lambda_star_p14, 0.0),
    abs(2.0 * (x_star_p14 + 1.0) - lambda_star_p14),
    abs(lambda_star_p14 * g(x_star_p14)),
])
lowest_x = lambda_star_p14 / 2.0 - 1.0
dual_value_p14 = L(lowest_x, lambda_star_p14)
slater_x_p14 = 2.0 + 5e-11
''')],
    "F7-p15": [("opus", '''\
xz = np.outer(x_p15, x_p15)
K_B_p15 = 1.0 + xz + 3.0 * np.subtract.outer(x_p15, x_p15)
symmetry_gap_p15 = float(np.abs(K_B_p15 - K_B_p15.T).max())
energy_B_p15 = float(a_B_p15 @ K_B_p15 @ a_B_p15)
K_C_p15 = 1.0 + xz * (1.0 - xz)
bad_energy_p15 = float(a_bad_p15 @ K_C_p15 @ a_bad_p15)
'''), ("opus: one function for each candidate, loops, and sums over pairs", '''\
def k_B(x, z):
    return 1 + x * z + 3 * x - 3 * z


def k_C(x, z):
    return 1 + x * z - x ** 2 * z ** 2


def energy(K, a):
    return float(sum(a[i] * a[j] * K[i, j] for i in range(len(a)) for j in range(len(a))))


K_B_p15 = np.array([[k_B(x, z) for z in x_p15] for x in x_p15], dtype=float)
K_C_p15 = np.array([[k_C(x, z) for z in x_p15] for x in x_p15], dtype=float)
symmetry_gap_p15 = float(max(abs(k_B(x, z) - k_B(z, x)) for x in x_p15 for z in x_p15))
energy_B_p15 = energy(K_B_p15, a_B_p15)
bad_energy_p15 = energy(K_C_p15, a_bad_p15)
'''), ("opus: the numbers from the algebra of the memo: the range of the points, and sums of squares", '''\
x = x_p15[:, None]
K_B_p15 = (1.0 + 3.0 * x) + (x - 3.0) * x.T
K_C_p15 = np.ones((3, 3)) + x @ x.T - (x ** 2) @ (x ** 2).T
symmetry_gap_p15 = float(6.0 * np.ptp(x_p15))
energy_B_p15 = float(a_B_p15.sum() ** 2 + (a_B_p15 @ x_p15) ** 2)
bad_energy_p15 = float(a_bad_p15.sum() ** 2 + (a_bad_p15 @ x_p15) ** 2 - (a_bad_p15 @ x_p15 ** 2) ** 2)
''')],
    "F7-p16": [("opus", '''\
grad_g_p16 = float(2.0 * (t_star_p16 - 2.0))
grad_f_p16 = float(4.0 * s_stationary_p16 ** 3 - 2.0 * s_stationary_p16)
nearby_drop_p16 = f_p16(s_nearby_p16) - f_p16(s_stationary_p16)
support_gap_p16 = g_p16(probe_p16) - g_p16(t_star_p16) - grad_g_p16 * (probe_p16 - t_star_p16)
'''), ("opus: factored forms, and the gap as a squared remainder", '''\
def slope_f(s):
    return 2.0 * s * (2.0 * s * s - 1.0)


grad_g_p16 = float(2.0 * t_star_p16 - 4.0)
grad_f_p16 = float(slope_f(s_stationary_p16))
u, w = s_nearby_p16 ** 2, s_stationary_p16 ** 2
nearby_drop_p16 = float((u - w) * (u + w - 1.0))
support_gap_p16 = float((probe_p16 - t_star_p16) ** 2)
''')],
    "F7-p17": [("opus", '''\
x1, x2 = X_p17[:, 0], X_p17[:, 1]
diff = x1 - x2
K_p17 = (2.0 + X_p17 @ X_p17.T) ** 2 + 3.0 * np.outer(diff, diff)
Phi_p17 = np.column_stack([
    np.full(len(X_p17), 2.0), 2.0 * x1, 2.0 * x2,
    x1 ** 2, np.sqrt(2.0) * x1 * x2, x2 ** 2,
    np.sqrt(3.0) * diff,
])
feature_gap_p17 = float(np.max(np.abs(K_p17 - Phi_p17 @ Phi_p17.T)))
'''), ("opus: another feature map, row by row", '''\
def k(x, z):
    return (2.0 + x[0] * z[0] + x[1] * z[1]) ** 2 + 3.0 * (x[0] - x[1]) * (z[0] - z[1])


def phi(x):
    a, b = x
    root = np.sqrt(2.0)
    return [np.sqrt(3.0) * (b - a), (a * a + b * b) / root, (a * a - b * b) / root, root * a * b,
            root * (a + b), root * (a - b), -2.0]


K_p17 = np.array([[k(x, z) for z in X_p17] for x in X_p17])
Phi_p17 = np.array([phi(x) for x in X_p17])
feature_gap_p17 = float(np.abs(K_p17 - Phi_p17 @ Phi_p17.T).max())
''')],
    "F7-p18": [("opus: results by hand", '''\
x_star_p18 = np.array([1.0, 1.0])
lambda_star_p18 = 2.0
primal_value_p18 = 2.0
dual_value_p18 = 2.0
kkt_residuals_p18 = np.zeros(4)
slater_point_p18 = np.array([2.0, 2.0])
'''), ("opus: the multiplier first, then the point", '''\
def g(p):
    return 2.0 - p[0] - p[1]


lambda_star_p18 = 2.0
dual_value_p18 = 2.0 * lambda_star_p18 - lambda_star_p18 ** 2 / 2.0
x_star_p18 = np.full(2, lambda_star_p18 / 2.0)
primal_value_p18 = float(x_star_p18 @ x_star_p18)
grad_L = 2.0 * x_star_p18 + lambda_star_p18 * np.array([-1.0, -1.0])
kkt_residuals_p18 = np.array([
    max(g(x_star_p18), 0.0),
    max(-lambda_star_p18, 0.0),
    np.abs(grad_L).max(),
    abs(lambda_star_p18 * g(x_star_p18)),
])
slater_point_p18 = np.array([2.0 + 5e-11, 0.0])
''')],
    "F7-p19": [("opus", '''\
def f(t):
    return -t ** 2


midpoint_p19 = (1.0 - theta_p19) * x_p19 + theta_p19 * y_p19
endpoint_products_p19 = np.array([x_p19[0] * x_p19[1], y_p19[0] * y_p19[1]])
midpoint_product_p19 = float(midpoint_p19[0] * midpoint_p19[1])
chord = (1.0 - theta_p19) * f(s_p19) + theta_p19 * f(r_p19)
jensen_gap_p19 = float(chord - f((1.0 - theta_p19) * s_p19 + theta_p19 * r_p19))
'''), ("opus: results by hand", '''\
midpoint_p19 = np.array([0.0, 0.0])
endpoint_products_p19 = np.array([1.0, 1.0])
midpoint_product_p19 = 0.0
jensen_gap_p19 = -1.0
'''), ("opus: the points as rows, and the gap of a square", '''\
ends = np.vstack([x_p19, y_p19])
midpoint_p19 = np.array([1.0 - theta_p19, theta_p19]) @ ends
endpoint_products_p19 = ends.prod(axis=1)
midpoint_product_p19 = float(midpoint_p19.prod())
jensen_gap_p19 = float(-theta_p19 * (1.0 - theta_p19) * (s_p19 - r_p19) ** 2)
''')],
    "F7-p20": [("opus", '''\
g_values_p20 = np.array([x_star_p20 - 1.0, -x_star_p20 - 2.0])
active_p20 = np.isclose(g_values_p20, 0.0, atol=ATOL, rtol=RTOL)
stationarity_p20 = float(2.0 * (x_star_p20 - 3.0) + lambda_star_p20[0] - lambda_star_p20[1])
complementarity_p20 = lambda_star_p20 * g_values_p20
'''), ("opus: every residual as a size", '''\
slopes = np.array([1.0, -1.0])
g_values_p20 = slopes * x_star_p20 - np.array([1.0, 2.0])
active_p20 = np.abs(g_values_p20) <= ATOL
stationarity_p20 = float(abs(2.0 * x_star_p20 - 6.0 + slopes @ lambda_star_p20))
complementarity_p20 = np.abs(lambda_star_p20 * g_values_p20)
''')],
    "f7-try-positive-semidefinite-matrices": [("opus", '''\
def ruled_out(matrices, probes):
    nonzero = (probes != 0).any(axis=1)
    not_psd, not_pd = [], []
    for A in matrices:
        energy = ((probes @ A) * probes).sum(axis=1)
        not_psd.append(bool((energy < 0).any()))
        not_pd.append(bool(((energy <= 0) & nonzero).any()))
    return not_psd, not_pd

print(ruled_out(some_matrices, some_probes))
'''), ("opus: one vector at a time, zero vectors skipped", '''\
def ruled_out(matrices, probes):
    useful = [v for v in probes if v @ v > 0]
    lowest = [min([v @ A @ v for v in useful], default=1.0) for A in matrices]
    return [bool(e < 0) for e in lowest], [bool(e <= 0) for e in lowest]

print(ruled_out(some_matrices, some_probes))
''')],
    "f7-try-kernel-validity": [("opus", '''\
def tested_number(k, xs, coefs):
    total = 0.0
    for a_i, x_i in zip(coefs, xs):
        for a_j, x_j in zip(coefs, xs):
            total += a_i * a_j * k(x_i, x_j)
    return total

points = [0, 1]
coefs_gap = [1, -1]
coefs_minus = [1, 1]
print(tested_number(gap, points, coefs_gap), tested_number(minus_gap, points, coefs_minus))
'''), ("opus: the matrix first, and three inputs", '''\
def tested_number(k, xs, coefs):
    K = np.array([[k(x, z) for z in xs] for x in xs])
    a = np.array(coefs)
    return float(a @ K @ a)

points = [-4, 2, 7]
coefs_gap = [1, -2, 1]
coefs_minus = [3, 0, 2]
print(tested_number(gap, points, coefs_gap), tested_number(minus_gap, points, coefs_minus))
''')],
    "f7-try-convex-sets": [("opus", '''\
def in_ring(p, center, inner, outer):
    square = ((p - center) ** 2).sum()
    return bool(inner ** 2 <= square <= outer ** 2)

pair_a = np.array([0.5, 1.0])
pair_b = np.array([6.0, 1.0])
share = 0.25
safe_a = np.array([5.0, 1.0])
safe_b = np.array([5.0, 2.5])
print(in_ring((pair_a + pair_b) / 2, ring_center, ring_inner, ring_outer))
print(in_ring((1 - share) * pair_a + share * pair_b, ring_center, ring_inner, ring_outer))
'''), ("opus: a slanted pair, found by a search for the share", '''\
def in_ring(p, center, inner, outer):
    distance = np.linalg.norm(np.array(p) - np.array(center))
    return bool(distance >= inner and distance <= outer)

pair_a = ring_center + np.array([-2.4, -3.2])
pair_b = ring_center + np.array([0.9, 1.3])
shares = np.linspace(0.0, 1.0, 101)
apart = [np.linalg.norm((1 - s) * pair_a + s * pair_b - ring_center) for s in shares]
share = float(shares[np.argmin(apart)])
safe_a = ring_center + np.array([-2.0, 2.0])
safe_b = ring_center + np.array([1.0, 3.0])
''')],
    "f7-try-convex-functions": [("opus", '''\
def refutes(f, left, mid, right):
    theta = (mid - left) / (right - left)
    return bool((1 - theta) * f(left) + theta * f(right) < f(mid))

sine_bad = (0.5, 1.5, 2.5)
sine_quiet = (3.5, 6.0)
print(refutes(np.sin, *sine_bad))
'''), ("opus: the slopes of the two halves", '''\
def refutes(f, left, mid, right):
    first = (f(mid) - f(left)) / (mid - left)
    second = (f(right) - f(mid)) / (right - mid)
    return bool(first > second)

sine_bad = (0.0, 1.0, 6.5)
sine_quiet = (np.pi, 2 * np.pi)
print(refutes(np.sin, *sine_bad))
'''), ("opus: f at the combination, as the definition writes it", '''\
def refutes(f, left, mid, right):
    theta = (mid - left) / (right - left)
    return bool(f((1 - theta) * left + theta * right) > (1 - theta) * f(left) + theta * f(right))

sine_bad = (0.5, 1.5, 2.5)
sine_quiet = (3.5, 6.0)
''')],
    "f7-try-first-order-optimality": [("opus", '''\
def judge(grad_now, now, corners):
    no_better = (corners - now) @ grad_now >= 0
    return no_better, bool(no_better.all())

print(judge(plan_grad, plan_now, plan_corners))
'''), ("opus: the lowest corner of the supporting plane", '''\
def judge(grad_now, now, corners):
    level = sum(g * x for g, x in zip(grad_now, now))
    heights = np.array([sum(g * x for g, x in zip(grad_now, corner)) for corner in corners])
    return np.array([bool(h >= level) for h in heights]), bool(heights.min() >= level)

print(judge(plan_grad, plan_now, plan_corners))
''')],
    "f7-try-lagrangians": [("opus", '''\
g_hours = plan_hours - hours_max
g_loaves = loaves_min - plan_loaves
lagrange = plan_cost + lam_hours * g_hours + lam_loaves * g_loaves
never_above = (g_hours <= 0) & (g_loaves <= 0)
print(lagrange, never_above)
'''), ("opus: a matrix of constraint values", '''\
g = np.column_stack([plan_hours - hours_max, loaves_min - plan_loaves])
lagrange = plan_cost + g @ np.array([lam_hours, lam_loaves])
never_above = g.max(axis=1) <= 0
print(lagrange, never_above)
''')],
    "f7-try-optimization-duality": [("opus", '''\
dual_values = (list_cost[None, :] + tried[:, None] * list_g[None, :]).min(axis=1)
best_bound = dual_values[tried >= 0].max()
best_cost = list_cost[list_g <= 0].min()
print(dual_values, best_bound, best_cost)
'''), ("opus: plan by plan", '''\
dual_values = np.array([min(c + lam * g for c, g in zip(list_cost, list_g)) for lam in tried])
best_bound = max(q for q, lam in zip(dual_values, tried) if lam >= 0)
best_cost = min(c for c, g in zip(list_cost, list_g) if g <= 0)
print(dual_values, best_bound, best_cost)
''')],
}
