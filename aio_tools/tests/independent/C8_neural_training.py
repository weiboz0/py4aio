"""Independent solutions of C8-neural-training, written from the statements and lessons alone."""

SOLUTIONS = {
    "C8-p05": [("opus", '''\
def stable_softmax(logits):
    z = np.array(logits, dtype=np.float64)
    top = z.max(axis=1, keepdims=True)
    weights = np.exp(z - top)
    return weights / weights.sum(axis=1, keepdims=True)


probe_p05 = np.array([[1000.0, 1001.0, 999.0], [-1000.0, -999.0, -1002.0]])
probs_p05 = stable_softmax(probe_p05)
'''), ("opus: classes down the columns, and one over the row total", '''\
def stable_softmax(logits):
    z = np.asarray(logits).astype("float64")
    gaps = np.max(z, axis=-1, keepdims=True) - z
    weights = np.exp(-gaps).T
    return (weights * (1.0 / np.sum(weights, axis=0))).T


probe_p05 = np.array([[1000.0, 1001.0, 999.0], [-1000.0, -999.0, -1002.0]])
probs_p05 = stable_softmax(probe_p05)
''')],
    "C8-p06": [("opus", '''\
def stable_cross_entropy(logits, labels):
    z = np.asarray(logits, dtype=np.float64)
    y = np.asarray(labels)
    if z.ndim != 2 or y.ndim != 1:
        raise ValueError("logits must be a table and labels a list")
    n, c = z.shape
    if y.shape[0] != n or n == 0:
        raise ValueError("one label for each row, and at least one row")
    if c == 0:
        raise ValueError("no classes")
    if y.min() < 0 or y.max() >= c:
        raise ValueError("a label names no class")
    shifted = z - z.max(axis=1, keepdims=True)
    log_norm = np.log(np.exp(shifted).sum(axis=1))
    return float(np.mean(log_norm - shifted[np.arange(n), y]))


probe_logits_p06 = np.array([[10000.0, 9999.0, 9997.0], [-8000.0, -7998.0, -8001.0]])
probe_labels_p06 = np.array([0, 1], dtype=int)
loss_p06 = stable_cross_entropy(probe_logits_p06, probe_labels_p06)
'''), ("opus: one row at a time, with only the checks that the statement names", '''\
def stable_cross_entropy(logits, labels):
    if np.ndim(logits) != 2:
        raise ValueError("rank of logits")
    if np.ndim(labels) != 1:
        raise ValueError("rank of labels")
    if len(logits) != len(labels):
        raise ValueError("batch lengths")
    classes = np.shape(logits)[1]
    if classes < 1:
        raise ValueError("class count")
    total = 0.0
    for row, label in zip(logits, labels):
        if not 0 <= label < classes:
            raise ValueError("label range")
        row = np.asarray(row, dtype=float)
        shifted = row - row.max()
        total += np.log(np.exp(shifted).sum()) - shifted[label]
    return float(total / len(labels))


probe_logits_p06 = np.array([[10000.0, 9999.0, 9997.0], [-8000.0, -7998.0, -8001.0]])
probe_labels_p06 = np.array([0, 1], dtype=int)
loss_p06 = stable_cross_entropy(probe_logits_p06, probe_labels_p06)
'''), ("opus: the correct logit picked by a table of ones and zeros", '''\
def stable_cross_entropy(logits, labels):
    z, y = np.asarray(logits, dtype=float), np.asarray(labels)
    if not (z.ndim == 2 and y.ndim == 1 and z.shape[0] == y.shape[0] and z.shape[1] > 0):
        raise ValueError("bad shapes")
    picked = (y[:, None] == np.arange(z.shape[1])).astype(float)
    if not np.all(picked.sum(axis=1) == 1):
        raise ValueError("bad label")
    shifted = z - np.max(z, axis=1, keepdims=True)
    log_norm = np.log(np.sum(np.exp(shifted), axis=1))
    return (log_norm.sum() - (shifted * picked).sum()).item() / z.shape[0]


probe_logits_p06 = np.array([[10000.0, 9999.0, 9997.0], [-8000.0, -7998.0, -8001.0]])
probe_labels_p06 = np.array([0, 1], dtype=int)
loss_p06 = stable_cross_entropy(probe_logits_p06, probe_labels_p06)
''')],
    "C8-p07": [("opus", '''\
def one_manual_step(X, y, params, learning_rate):
    def run(p):
        z1 = X @ p["W1"].T + p["b1"]
        h = np.maximum(z1, 0)
        scores = h @ p["W2"].T + p["b2"]
        return z1, h, scores, float(np.mean((scores - y) ** 2))

    z1, h, scores, loss_before = run(params)
    d_scores = 2 * (scores - y) / scores.size
    d_z1 = (d_scores @ params["W2"]) * (z1 > 0)
    grads = {"W1": d_z1.T @ X, "b1": d_z1.sum(axis=0),
             "W2": d_scores.T @ h, "b2": d_scores.sum(axis=0)}
    updated = {name: params[name] - learning_rate * grads[name] for name in params}
    _, _, scores_after, loss_after = run(updated)
    return {"loss_before": loss_before, "loss_after": loss_after, "grads": grads,
            "updated": updated, "scores_after": scores_after}


X_p07 = np.array([[-1.0, 0.5], [0.25, 1.5], [1.0, -0.75]], dtype=np.float64)
y_p07 = np.array([[0.2, -0.1], [0.8, 0.3], [-0.4, 0.9]], dtype=np.float64)
params_p07 = {
    "W1": np.array([[0.4, -0.2], [-0.3, 0.6], [0.2, 0.5]], dtype=np.float64),
    "b1": np.array([0.1, -0.05, 0.2], dtype=np.float64),
    "W2": np.array([[0.7, -0.4, 0.3], [-0.2, 0.5, -0.6]], dtype=np.float64),
    "b2": np.array([0.05, -0.1], dtype=np.float64),
}
result_p07 = one_manual_step(X_p07, y_p07, params_p07, learning_rate=0.05)
'''), ("opus: one example and one output at a time, added up", '''\
def one_manual_step(X, y, params, learning_rate):
    W1, b1, W2, b2 = (params[name] for name in ("W1", "b1", "W2", "b2"))
    N, K = y.shape
    grads = {name: np.zeros_like(value) for name, value in params.items()}
    loss_before = 0.0
    for i in range(N):
        z = W1 @ X[i] + b1
        h = np.where(z > 0, z, 0.0)
        for k in range(K):
            error = W2[k] @ h + b2[k] - y[i, k]
            loss_before += error ** 2 / (N * K)
            slope = 2 * error / (N * K)
            grads["W2"][k] += slope * h
            grads["b2"][k] += slope
            back = np.where(z > 0, slope * W2[k], 0.0)
            grads["b1"] += back
            grads["W1"] += np.outer(back, X[i])
    updated = {}
    for name in grads:
        updated[name] = params[name] - learning_rate * grads[name]
    hidden = (updated["W1"] @ X.T + updated["b1"][:, None]).clip(min=0)
    scores_after = (updated["W2"] @ hidden + updated["b2"][:, None]).T
    loss_after = ((scores_after - y) ** 2).sum() / (N * K)
    return {"loss_before": float(loss_before), "loss_after": float(loss_after), "grads": grads,
            "updated": updated, "scores_after": scores_after}


X_p07 = np.array([[-1.0, 0.5], [0.25, 1.5], [1.0, -0.75]], dtype=np.float64)
y_p07 = np.array([[0.2, -0.1], [0.8, 0.3], [-0.4, 0.9]], dtype=np.float64)
params_p07 = {
    "W1": np.array([[0.4, -0.2], [-0.3, 0.6], [0.2, 0.5]], dtype=np.float64),
    "b1": np.array([0.1, -0.05, 0.2], dtype=np.float64),
    "W2": np.array([[0.7, -0.4, 0.3], [-0.2, 0.5, -0.6]], dtype=np.float64),
    "b2": np.array([0.05, -0.1], dtype=np.float64),
}
result_p07 = one_manual_step(X_p07, y_p07, params_p07, learning_rate=0.05)
''')],
    "C8-p09": [("opus", '''\
def batchnorm_forward_audit(X, gamma, beta, running_mean, running_var, eps, momentum):
    X = np.asarray(X, dtype=np.float64)
    n = X.shape[0]
    mean = X.mean(axis=0)
    squares = ((X - mean) ** 2).sum(axis=0)
    biased = squares / n
    new_mean = (1 - momentum) * running_mean + momentum * mean
    new_var = (1 - momentum) * running_var + momentum * squares / (n - 1)
    return {
        "train_output": gamma * (X - mean) / np.sqrt(biased + eps) + beta,
        "eval_output": gamma * (X - new_mean) / np.sqrt(new_var + eps) + beta,
        "batch_mean": mean,
        "batch_var_biased": biased,
        "running_mean_new": new_mean,
        "running_var_new": new_var,
        "parameter_names": ("gamma", "beta"),
        "buffer_names": ("running_mean", "running_var"),
    }


X_p09 = np.array([[1.0, 4.0, 7.0], [3.0, 4.0, 9.0], [5.0, 4.0, 11.0], [7.0, 4.0, 13.0]])
gamma_p09 = np.array([1.2, -0.7, 0.5])
beta_p09 = np.array([0.1, 0.2, -0.3])
running_mean_p09 = np.array([0.5, -0.5, 1.0])
running_var_p09 = np.array([1.5, 0.75, 2.0])
result_p09 = batchnorm_forward_audit(X_p09, gamma_p09, beta_p09, running_mean_p09, running_var_p09, eps=1e-5, momentum=0.1)
'''), ("opus: NumPy's own variances, and the buffers moved by a step", '''\
def batchnorm_forward_audit(X, gamma, beta, running_mean, running_var, eps, momentum):
    def affine(center, spread):
        x_hat = (X - center) * (spread + eps) ** -0.5
        return x_hat * gamma + beta

    result = {"batch_mean": np.mean(X, axis=0), "batch_var_biased": np.var(X, axis=0)}
    result["running_mean_new"] = running_mean + momentum * (result["batch_mean"] - running_mean)
    result["running_var_new"] = running_var + momentum * (np.var(X, axis=0, ddof=1) - running_var)
    result["train_output"] = affine(result["batch_mean"], result["batch_var_biased"])
    result["eval_output"] = affine(result["running_mean_new"], result["running_var_new"])
    result["parameter_names"] = "gamma", "beta"
    result["buffer_names"] = "running_mean", "running_var"
    return result


X_p09 = np.array([[1.0, 4.0, 7.0], [3.0, 4.0, 9.0], [5.0, 4.0, 11.0], [7.0, 4.0, 13.0]])
gamma_p09 = np.array([1.2, -0.7, 0.5])
beta_p09 = np.array([0.1, 0.2, -0.3])
running_mean_p09 = np.array([0.5, -0.5, 1.0])
running_var_p09 = np.array([1.5, 0.75, 2.0])
result_p09 = batchnorm_forward_audit(X_p09, gamma_p09, beta_p09, running_mean_p09, running_var_p09, eps=1e-5, momentum=0.1)
''')],
    "C8-p14": [("opus", '''\
def softmax_ce_with_gradient(logits, labels):
    z = np.asarray(logits, dtype=np.float64)
    y = np.asarray(labels)
    if z.ndim != 2 or y.ndim != 1:
        raise ValueError("ranks")
    n, c = z.shape
    if n == 0 or c == 0 or len(y) != n:
        raise ValueError("dimensions")
    if (y < 0).any() or (y >= c).any():
        raise ValueError("label range")
    shifted = z - z.max(axis=1, keepdims=True)
    e = np.exp(shifted)
    total = e.sum(axis=1, keepdims=True)
    probabilities = e / total
    rows = np.arange(n)
    loss = float((np.log(total[:, 0]) - shifted[rows, y]).mean())
    gradient = probabilities.copy()
    gradient[rows, y] -= 1
    return {"probabilities": probabilities, "loss": loss, "gradient": gradient / n}


logits_p14 = np.array([[10000.0, 9998.0, 9999.0], [-9000.0, -8997.0, -9001.0], [0.5, -0.25, 1.5]])
labels_p14 = np.array([0, 1, 2], dtype=int)
result_p14 = softmax_ce_with_gradient(logits_p14, labels_p14)
'''), ("opus: a one-hot table, the loss as one sum", '''\
def softmax_ce_with_gradient(logits, labels):
    if logits.ndim != 2 or logits.shape[1] == 0:
        raise ValueError("logits need two axes and a class")
    if labels.shape != logits.shape[:1]:
        raise ValueError("labels need one entry for each row")
    if not set(labels.tolist()) <= set(range(logits.shape[1])):
        raise ValueError("a label names no class")
    N, C = logits.shape
    Y = np.eye(C)[labels]
    S = logits - np.max(logits, axis=1, keepdims=True)
    E = np.exp(S)
    R = np.sum(E, axis=1)
    P = E / R[:, None]
    loss = (np.sum(np.log(R)) - np.sum(Y * S)) / N
    return dict(gradient=(P - Y) / N, loss=float(loss), probabilities=P)


logits_p14 = np.array([[10000.0, 9998.0, 9999.0], [-9000.0, -8997.0, -9001.0], [0.5, -0.25, 1.5]])
labels_p14 = np.array([0, 1, 2], dtype=int)
result_p14 = softmax_ce_with_gradient(logits_p14, labels_p14)
''')],
    "C8-p15": [("opus", '''\
def train_numpy_mlp(seed=SEED, epochs=800, learning_rate=0.12):
    rng = np.random.default_rng(seed)
    centers = np.array([[-1.0, -1.0], [-1.0, 1.0], [1.0, -1.0], [1.0, 1.0]])
    X = np.repeat(centers, 24, axis=0) + 0.12 * rng.standard_normal((96, 2))
    y = np.repeat(np.array([0, 1, 1, 0]), 24)
    p = {}
    p["W1"] = rng.standard_normal((8, 2)) * np.sqrt(1 / 2)
    p["b1"] = np.zeros(8)
    p["W2"] = rng.standard_normal((2, 8)) * np.sqrt(1 / 8)
    p["b2"] = np.zeros(2)
    start = {k: v.copy() for k, v in p.items()}
    rows = np.arange(96)
    losses = np.zeros(epochs)
    for epoch in range(epochs):
        z1 = X @ p["W1"].T + p["b1"]
        h = np.maximum(z1, 0)
        z2 = h @ p["W2"].T + p["b2"]
        s = z2 - z2.max(axis=1, keepdims=True)
        e = np.exp(s)
        total = e.sum(axis=1, keepdims=True)
        losses[epoch] = (np.log(total[:, 0]) - s[rows, y]).mean()
        g2 = e / total
        g2[rows, y] -= 1
        g2 /= 96
        g1 = (g2 @ p["W2"]) * (z1 > 0)
        grads = {"W1": g1.T @ X, "b1": g1.sum(axis=0), "W2": g2.T @ h, "b2": g2.sum(axis=0)}
        for k in p:
            p[k] = p[k] - learning_rate * grads[k]
    scores = np.maximum(centers @ p["W1"].T + p["b1"], 0) @ p["W2"].T + p["b2"]
    movement = max(float(np.linalg.norm(p[k] - start[k])) for k in p)
    return {"params": p, "losses": losses, "predictions": scores.argmax(axis=1),
            "max_parameter_movement": movement}


result_p15 = train_numpy_mlp()
'''), ("opus: examples as columns, each bias kept as the last column of its weights", '''\
def train_numpy_mlp(seed=SEED, epochs=800, learning_rate=0.12):
    rng = np.random.default_rng(seed)
    centers = np.array([[-1, -1], [-1, 1], [1, -1], [1, 1]], dtype=np.float64)
    points = np.repeat(centers, 24, axis=0) + 0.12 * rng.standard_normal((96, 2))
    Y = np.repeat(np.array([[1.0, 0.0, 0.0, 1.0], [0.0, 1.0, 1.0, 0.0]]), 24, axis=1)
    first = np.column_stack([rng.standard_normal((8, 2)) * np.sqrt(1 / 2), np.zeros(8)])
    second = np.column_stack([rng.standard_normal((2, 8)) * np.sqrt(1 / 8), np.zeros(2)])
    A, B = first.copy(), second.copy()

    def forward(rows):
        x = np.vstack([rows.T, np.ones(len(rows))])
        z = A @ x
        h = np.vstack([np.where(z > 0, z, 0.0), np.ones(len(rows))])
        return x, z, h, B @ h

    losses = []
    for _ in range(epochs):
        x, z, h, out = forward(points)
        shifted = out - out.max(axis=0)
        weights = np.exp(shifted)
        totals = weights.sum(axis=0)
        losses.append(np.mean(np.log(totals) - (Y * shifted).sum(axis=0)))
        d_out = (weights / totals - Y) / x.shape[1]
        d_z = np.where(z > 0, B[:, :8].T @ d_out, 0.0)
        d_A, d_B = d_z @ x.T, d_out @ h.T
        A -= learning_rate * d_A
        B -= learning_rate * d_B
    out = forward(centers)[3]
    moves = [A[:, :2] - first[:, :2], A[:, 2] - first[:, 2], B[:, :8] - second[:, :8], B[:, 8] - second[:, 8]]
    return {"params": {"W1": A[:, :2].copy(), "b1": A[:, 2].copy(), "W2": B[:, :8].copy(), "b2": B[:, 8].copy()},
            "losses": np.array(losses, dtype=np.float64),
            "predictions": (out[1] > out[0]).astype(int),
            "max_parameter_movement": float(max(np.sqrt((move ** 2).sum()) for move in moves))}


result_p15 = train_numpy_mlp()
''')],
    "C8-p21": [("opus", '''\
def fused_ce_audit(logits, labels, directions, epsilon=1e-6):
    rows = np.arange(len(labels))

    def parts(z):
        shifted = z - z.max(axis=1, keepdims=True)
        e = np.exp(shifted)
        total = e.sum(axis=1)
        return e / total[:, None], float((np.log(total) - shifted[rows, labels]).mean())

    probabilities, loss = parts(logits)
    gradient = probabilities.copy()
    gradient[rows, labels] -= 1
    gradient /= len(labels)
    errors = np.zeros(len(directions))
    for k, V in enumerate(directions):
        centered = (parts(logits + epsilon * V)[1] - parts(logits - epsilon * V)[1]) / (2 * epsilon)
        errors[k] = abs((gradient * V).sum() - centered)
    return {"loss": loss, "probabilities": probabilities, "gradient": gradient, "directional_errors": errors}


rng_p21 = np.random.default_rng(SEED)
logits_p21 = rng_p21.normal(size=(5, 4)) * 3.0
labels_p21 = rng_p21.integers(0, 4, size=5)
directions_p21 = rng_p21.normal(size=(6, 5, 4))
logits_p21 += np.array([10000.0, -10000.0, 5000.0, -5000.0])
result_p21 = fused_ce_audit(logits_p21, labels_p21, directions_p21)
'''), ("opus: all directions at once, around the logits after their shift", '''\
def fused_ce_audit(logits, labels, directions, epsilon=1e-6):
    Z = np.asarray(logits, dtype=np.float64)
    V = np.asarray(directions, dtype=np.float64)
    N, C = Z.shape
    Y = (np.asarray(labels)[:, None] == np.arange(C)).astype(np.float64)
    S = Z - Z.max(axis=1, keepdims=True)

    def mean_loss(T):
        T = T - T.max(axis=-1, keepdims=True)
        return (np.log(np.exp(T).sum(axis=-1)) - (T * Y).sum(axis=-1)).mean(axis=-1)

    P = np.exp(S)
    P = P / P.sum(axis=1, keepdims=True)
    G = (P - Y) / N
    analytic = np.einsum("nc,knc->k", G, V)
    numeric = (mean_loss(S + epsilon * V) - mean_loss(S - epsilon * V)) / (2 * epsilon)
    return {"loss": float(mean_loss(S)), "probabilities": P, "gradient": G,
            "directional_errors": np.abs(analytic - numeric)}


rng_p21 = np.random.default_rng(SEED)
logits_p21 = rng_p21.normal(size=(5, 4)) * 3.0
labels_p21 = rng_p21.integers(0, 4, size=5)
directions_p21 = rng_p21.normal(size=(6, 5, 4))
logits_p21 += np.array([10000.0, -10000.0, 5000.0, -5000.0])
result_p21 = fused_ce_audit(logits_p21, labels_p21, directions_p21)
''')],
    "c8-try-softmax": [("opus", '''\
def logits_for(wanted):
    logs = np.log(wanted)
    return logs - logs.min(axis=1, keepdims=True)

print(logits_for(menu_wanted))
'''), ("opus: one shift for all, far from both ends", '''\
def logits_for(wanted):
    return 50.0 + np.log(wanted)

print(logits_for(menu_wanted))
''')],
    "c8-try-cross-entropy-loss": [("opus", '''\
rows = np.arange(len(true_class))
calm_each = -np.log(calm_probs[rows, true_class])
bold_each = -np.log(bold_probs[rows, true_class])
calm_loss = calm_each.mean()
bold_loss = bold_each.mean()
apart_at = int(np.abs(calm_each - bold_each).argmax())
kept = rows != apart_at
flips = bool((calm_loss < bold_loss) != (calm_each[kept].mean() < bold_each[kept].mean()))
print(calm_loss, bold_loss, apart_at, flips)
'''), ("opus: one-hot rows, and sums of differences", '''\
hot = np.eye(calm_probs.shape[1])[true_class]
calm_each = -(hot * np.log(calm_probs)).sum(axis=1)
bold_each = -(hot * np.log(bold_probs)).sum(axis=1)
calm_loss = calm_each.sum() / len(hot)
bold_loss = bold_each.sum() / len(hot)
lead = bold_each - calm_each
apart_at = max(range(len(lead)), key=lambda i: abs(lead[i]))
flips = bool(lead.sum() * (lead.sum() - lead[apart_at]) < 0)
print(calm_loss, bold_loss, apart_at, flips)
''')],
    "c8-try-manual-backpropagation": [("opus", '''\
colony_score = colony_w @ colony_x + colony_b
colony_size = np.exp(colony_score)
colony_loss = (colony_size - colony_seen) ** 2
d_size = 2 * (colony_size - colony_seen)
d_score = d_size * colony_size
slope_w = d_score * colony_x
slope_b = d_score
slope_seen = -d_size
print(colony_score, colony_size, colony_loss, slope_w, slope_b, slope_seen)
'''), ("opus: weight by weight, the square multiplied out", '''\
colony_score = sum(w * x for w, x in zip(colony_w, colony_x)) + colony_b
colony_size = np.e ** colony_score
colony_loss = colony_size ** 2 - 2 * colony_size * colony_seen + colony_seen ** 2
slope_b = 2 * np.exp(2 * colony_score) - 2 * colony_seen * colony_size
slope_w = np.array([slope_b * x for x in colony_x])
slope_seen = 2 * colony_seen - 2 * colony_size
print(colony_score, colony_size, colony_loss, slope_w, slope_b, slope_seen)
''')],
    "c8-try-trained-mlp": [("opus", '''\
def one_pass(x, y, start, batches, rate):
    net = {name: value.copy() for name, value in start.items()}
    log = []
    for rows in batches:
        log.append(mse_of(x[rows], y[rows], net))
        slopes = slopes_of(x[rows], y[rows], net)
        for name in net:
            net[name] -= rate * slopes[name]
    return net, log

print(one_pass(hill_x, hill_y, hill_start, hill_batches, 0.1))
'''), ("opus: a new dictionary at each step, nothing changed in place", '''\
def one_pass(x, y, start, batches, rate):
    net = dict(start)
    log = []
    for rows in batches:
        slopes = slopes_of(x[rows], y[rows], net)
        log = log + [mse_of(x[rows], y[rows], net)]
        net = {name: net[name] - rate * slopes[name] for name in net}
    return net, log

print(one_pass(hill_x, hill_y, hill_start, hill_batches, 0.1))
''')],
    "c8-try-batch-normalization": [("opus", '''\
new_hat = np.sign(gain) * old_hat
can_move = np.zeros(old_hat.shape, dtype=bool)
can_move[:, moved_col] = True
print(new_hat)
print(can_move)
'''), ("opus: the normalized batch stands in for the lost one", '''\
changed = gain * old_hat + offset
new_hat = (changed - changed.mean(axis=0)) / np.sqrt(((changed - changed.mean(axis=0)) ** 2).mean(axis=0))
can_move = np.array([[col == moved_col for col in range(old_hat.shape[1])] for _ in old_hat])
print(new_hat)
print(can_move)
''')],
}
