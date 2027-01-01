"""Independent solutions of F3-multivar-calculus, written from the statements and lessons alone."""

SOLUTIONS = {
    "F3-p05": [("opus", '''\
def partial_v(f, u, v, h):
    ahead, behind = f(u, v + h), f(u, v - h)
    return (ahead - behind) / (2 * h)


f = lambda u, v: u**2 * v + 3*v
est = partial_v(f, 2.0, 1.0, 1e-6)
exact = 2.0**2 + 3  # u is frozen, so f is (u^2 + 3) times v
gap = abs(est - exact)
print(est, exact, gap)
''')],
    "F3-p06": [("opus", '''\
def num_gradient(f, point, h):
    nudges = h * np.eye(len(point))
    return np.array([(f(point + e) - f(point - e)) / (2 * h) for e in nudges])


f = lambda p: (p**2).sum() + 2*p[0]*p[1]
point = np.array([1.0, 2.0])
grad_est = num_gradient(f, point, 1e-6)
grad_exact = 2 * point + 2 * point[::-1]
max_gap = np.abs(grad_est - grad_exact).max()
print(grad_est, grad_exact, max_gap)
''')],
    "F3-p07": [("opus", '''\
def q_gradient(X, y, w):
    miss = np.sum(X * w, axis=1) - y
    return 2 * np.mean(X * miss[:, None], axis=0)


g = q_gradient(X, y, w)


def Q_rows(W):
    """Q at each row of W, all at once."""
    preds = np.sum(X[None, :, :] * W[:, None, :], axis=2)
    return np.mean((y - preds)**2, axis=1)


h = 1e-6
nudges = h * np.eye(len(w))
numeric = (Q_rows(w + nudges) - Q_rows(w - nudges)) / (2 * h)
check_gap = np.max(np.abs(g - numeric))
print(g, check_gap)
''')],
    "F3-p08": [("opus", '''\
def chain_exact(t):
    # (2 p0)(-sin t) + 3 cos t + 1 * 2t, with p0 = cos t
    return -2 * np.cos(t) * np.sin(t) + 3 * np.cos(t) + 2 * t


def path(t):
    return np.cos(t), np.sin(t), t**2


def f(p):
    return p[0]**2 + 3 * p[1] + p[2]


def chain_numeric(t, h):
    return (f(path(t + h)) - f(path(t - h))) / (2 * h)


vals = np.array([chain_exact(t) for t in (0.5, 1.0, 2.0)])
times = np.array([0.5, 1.0, 2.0])
gap = np.abs(vals - chain_numeric(times, 1e-6)).max()
print(vals, gap)
''')],
    "F3-p09": [("opus", '''\
def tanh_gradient(a, w):
    out = np.tanh(np.sum(a * w))
    return a * (1 - out) * (1 + out)


a = np.array([1.0, -2.0, 0.5])
w = np.array([0.3, 0.1, -0.4])
grad = tanh_gradient(a, w)

check_gap = 0.0
for j in range(len(w)):
    up, down = w.copy(), w.copy()
    up[j] += 1e-6
    down[j] -= 1e-6
    slope = (np.tanh(np.sum(a * up)) - np.tanh(np.sum(a * down))) / 2e-6
    check_gap = max(check_gap, abs(slope - grad[j]))
print(grad, check_gap)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def tanh_gradient(a, w):
    out = np.tanh(np.sum(a * w))
    return a * (1 - out) * (1 + out)


a = np.array([1.0, -2.0, 0.5])
w = np.array([0.3, 0.1, -0.4])
grad = tanh_gradient(a, w)

check_gap = 0.0
for j in range(len(w)):
    up, down = w.copy(), w.copy()
    up[j] += 1e-6
    down[j] -= 1e-6
    slope = (np.tanh(np.sum(a * up)) - np.tanh(np.sum(a * down))) / 2e-6
    check_gap = max(check_gap, abs(slope - grad[j]))
print(grad, check_gap)

# All results are saved: the given data is scratch space from here on.
a *= 2.0
w += 1.0
''')],
    "F3-p10": [("opus", '''\
def r_gradient(X, y, w, lam):
    miss = np.sum(X * w, axis=1) - y
    return 2 * (np.mean(miss[:, None] * X, axis=0) + lam * w)


g_reg = r_gradient(X, y, w, 0.1)
g_unreg = r_gradient(X, y, w, 0.0)
reg_effect = np.abs(g_reg - g_unreg)
# the difference should be |2 lam w|, entry by entry
formula_gap = np.max(np.abs(reg_effect - 2 * 0.1 * np.abs(w)))
print(g_reg, g_unreg, reg_effect, formula_gap)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def r_gradient(X, y, w, lam):
    miss = np.sum(X * w, axis=1) - y
    return 2 * (np.mean(miss[:, None] * X, axis=0) + lam * w)


g_reg = r_gradient(X, y, w, 0.1)
g_unreg = r_gradient(X, y, w, 0.0)
reg_effect = np.abs(g_reg - g_unreg)
# the difference should be |2 lam w|, entry by entry
formula_gap = np.max(np.abs(reg_effect - 2 * 0.1 * np.abs(w)))
print(g_reg, g_unreg, reg_effect, formula_gap)

# All results are saved: the given data is scratch space from here on.
X *= X
y -= y.mean()
w[:] = 3.0
''')],
    "F3-p13": [("opus", '''\
def q2_gradient(w0, w1):
    miss = w0 + w1 * hours - scores
    return np.array([2 * np.mean(miss), 2 * np.mean(miss * hours)])


w = np.zeros(2)
for _ in range(2000):
    w -= 0.01 * q2_gradient(w[0], w[1])
w_final = w
grad_norm_final = np.sqrt(np.sum(q2_gradient(w[0], w[1])**2))
print(w_final, grad_norm_final)
''')],
    "F3-p14": [("opus", '''\
def l_gradient(X, y, w):
    y_hat = np.tanh(np.sum(X * w, axis=1))
    pull = 2 * (y_hat - y) * (1 - y_hat**2)
    return np.mean(pull[:, None] * X, axis=0)


w = np.array([0.2, -0.3, 0.1])
grad = l_gradient(X, y, w)


def L(v):
    return np.mean((y - np.tanh(np.sum(X * v, axis=1)))**2)


numeric = np.array([(L(w + e) - L(w - e)) / 2e-6 for e in 1e-6 * np.eye(3)])
check_gap = np.abs(numeric - grad).max()
print(grad, check_gap)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def l_gradient(X, y, w):
    y_hat = np.tanh(np.sum(X * w, axis=1))
    pull = 2 * (y_hat - y) * (1 - y_hat**2)
    return np.mean(pull[:, None] * X, axis=0)


w = np.array([0.2, -0.3, 0.1])
grad = l_gradient(X, y, w)


def L(v):
    return np.mean((y - np.tanh(np.sum(X * v, axis=1)))**2)


numeric = np.array([(L(w + e) - L(w - e)) / 2e-6 for e in 1e-6 * np.eye(3)])
check_gap = np.abs(numeric - grad).max()
print(grad, check_gap)

# All results are saved: the given data is scratch space from here on.
X *= X
y -= y.mean()
w[:] = 3.0
''')],
    "F3-p17": [("opus", '''\
def m_gradients(u, c, b):
    z = np.sum(X * u, axis=1)
    dM_dpred = 2 * (c * z + b - y) / len(y)
    grad_b = np.sum(dM_dpred)
    grad_c = np.sum(dM_dpred * z)
    grad_u = np.sum((dM_dpred * c)[:, None] * X, axis=0)
    return grad_u, grad_c, grad_b


u = np.array([0.4, -0.2, 0.7]); c = 1.5; b = -0.3
grad_u, grad_c, grad_b = m_gradients(u, c, b)


def M(v):
    """M with all five numbers in one array: u, then c, then b."""
    z = np.sum(X * v[:3], axis=1)
    return np.mean((y - v[3] * z - v[4])**2)


at = np.array([*u, c, b])
by_hand = np.array([*grad_u, grad_c, grad_b])
max_check_gap = 0.0
for k in range(5):
    step = np.zeros(5)
    step[k] = 1e-6
    slope = (M(at + step) - M(at - step)) / 2e-6
    max_check_gap = max(max_check_gap, abs(slope - by_hand[k]))
print(grad_u, grad_c, grad_b, max_check_gap)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def m_gradients(u, c, b):
    z = np.sum(X * u, axis=1)
    dM_dpred = 2 * (c * z + b - y) / len(y)
    grad_b = np.sum(dM_dpred)
    grad_c = np.sum(dM_dpred * z)
    grad_u = np.sum((dM_dpred * c)[:, None] * X, axis=0)
    return grad_u, grad_c, grad_b


u = np.array([0.4, -0.2, 0.7]); c = 1.5; b = -0.3
grad_u, grad_c, grad_b = m_gradients(u, c, b)


def M(v):
    """M with all five numbers in one array: u, then c, then b."""
    z = np.sum(X * v[:3], axis=1)
    return np.mean((y - v[3] * z - v[4])**2)


at = np.array([*u, c, b])
by_hand = np.array([*grad_u, grad_c, grad_b])
max_check_gap = 0.0
for k in range(5):
    step = np.zeros(5)
    step[k] = 1e-6
    slope = (M(at + step) - M(at - step)) / 2e-6
    max_check_gap = max(max_check_gap, abs(slope - by_hand[k]))
print(grad_u, grad_c, grad_b, max_check_gap)

# All results are saved: the given data is scratch space from here on.
X *= X
y -= y.mean()
u[:] = 3.0
'''), ("the first solution, which then makes the given data read-only", '''\
def m_gradients(u, c, b):
    z = np.sum(X * u, axis=1)
    dM_dpred = 2 * (c * z + b - y) / len(y)
    grad_b = np.sum(dM_dpred)
    grad_c = np.sum(dM_dpred * z)
    grad_u = np.sum((dM_dpred * c)[:, None] * X, axis=0)
    return grad_u, grad_c, grad_b


u = np.array([0.4, -0.2, 0.7]); c = 1.5; b = -0.3
grad_u, grad_c, grad_b = m_gradients(u, c, b)


def M(v):
    """M with all five numbers in one array: u, then c, then b."""
    z = np.sum(X * v[:3], axis=1)
    return np.mean((y - v[3] * z - v[4])**2)


at = np.array([*u, c, b])
by_hand = np.array([*grad_u, grad_c, grad_b])
max_check_gap = 0.0
for k in range(5):
    step = np.zeros(5)
    step[k] = 1e-6
    slope = (M(at + step) - M(at - step)) / 2e-6
    max_check_gap = max(max_check_gap, abs(slope - by_hand[k]))
print(grad_u, grad_c, grad_b, max_check_gap)

# Nothing below may change the data by accident.
X.flags.writeable = False
y.flags.writeable = False
'''), ("`y` as a column, and a function written for it", '''\
y = y[:, None]                      # one column, like the predictions below


def m_gradients(u, c, b):
    z = np.sum(X * u, axis=1, keepdims=True)
    r = y - c * z - b               # (50, 1)
    grad_u = -2 * c * np.mean(r * X, axis=0)
    return grad_u, -2 * np.mean(r * z), -2 * np.mean(r)


u = np.array([0.4, -0.2, 0.7]); c = 1.5; b = -0.3
grad_u, grad_c, grad_b = m_gradients(u, c, b)


def loss(u, c, b):
    return np.mean((y - c * np.sum(X * u, axis=1, keepdims=True) - b) ** 2)


h = 1e-6
slopes = [(loss(u + h * e, c, b) - loss(u - h * e, c, b)) / (2 * h) for e in np.identity(3)]
slopes.append((loss(u, c + h, b) - loss(u, c - h, b)) / (2 * h))
slopes.append((loss(u, c, b + h) - loss(u, c, b - h)) / (2 * h))
max_check_gap = np.abs(np.array(slopes) - np.array([*grad_u, grad_c, grad_b])).max()
''')],
    # the smallest size is reached at two grid points: one solution takes each
    "F3-p18": [("opus", '''\
def g_grad_norm(xx, yy):
    return np.sqrt((1 - np.tanh(xx)**2)**2 + yy**2)


sizes = g_grad_norm(xs[:, None], ys[None, :])  # x runs down the rows here
last = sizes.size - 1 - np.argmin(sizes[::-1, ::-1])
flat_point = (xs[last // len(ys)], ys[last % len(ys)])
top = np.argmax(sizes)
steep_norm = sizes[top // len(ys), top % len(ys)]
print(flat_point, steep_norm)
'''), ("opus", '''\
def g_grad_norm(xx, yy):
    return np.hypot(4 / (np.exp(xx) + np.exp(-xx))**2, yy)


table = g_grad_norm(xs[None, :], ys[:, None])
row, col = np.unravel_index(np.argmin(table), table.shape)
flat_point = np.array([xs[col], ys[row]])
steep_norm = table.reshape(-1)[np.argmax(table)]
print(flat_point, steep_norm)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def g_grad_norm(xx, yy):
    return np.sqrt((1 - np.tanh(xx)**2)**2 + yy**2)


sizes = g_grad_norm(xs[:, None], ys[None, :])  # x runs down the rows here
last = sizes.size - 1 - np.argmin(sizes[::-1, ::-1])
flat_point = (xs[last // len(ys)], ys[last % len(ys)])
top = np.argmax(sizes)
steep_norm = sizes[top // len(ys), top % len(ys)]
print(flat_point, steep_norm)

# All results are saved: the given data is scratch space from here on.
xs *= 2.0
ys[:] = 9.0
''')],
    # The unit's in-class Try-its (plan aio-008), solved from the page's text alone.
    "f3-try-partial-derivatives": [("opus", '''\
def chair_rate(lamps, chairs):
    return 80 - lamps - 4 * chairs


def best_lamps(chairs):
    # the lamp slope 50 - 2x - y is zero at the top of the slice
    return 25 - chairs / 2
''')],
    "f3-try-gradient": [("opus", '''\
def sums_gradient(vec):
    return 2 * vec.sum() - 3 * vec**2
''')],
    "f3-try-multivar-chain-rule": [("opus", '''\
partials = np.array([temp_x, temp_h, temp_t])
rates = np.array([speed_x, speed_h, 1.0])  # t itself moves at the rate 1
reading_rate = partials @ rates
# change speed_h by just enough to cancel the whole rate
steady_h = speed_h - reading_rate / temp_h
''')],
    "f3-try-tanh-derivative": [("opus", '''\
largest_trusted = np.sqrt(1 - min_slope)
trusted = 1 - sent_values**2 >= min_slope
'''), ("opus: both limits, as tanh is odd", '''\
largest_trusted = (1 - min_slope)**0.5
trusted = (sent_values <= largest_trusted) & (sent_values >= -largest_trusted)
''')],
    "f3-try-sum-of-squares-gradients": [("opus", '''\
# Q is a parabola in c: mean(v^4) c^2 - 2 mean(d v^2) c + mean(d^2)
square = car_speed**2
score_slope = 2 * brake_coef * (square**2).mean() - 2 * (slide_dist * square).mean()
'''), ("opus", '''\
misses = slide_dist - brake_coef * car_speed**2
score_slope = -2 / len(misses) * np.sum(misses * car_speed**2)
''')],
}
