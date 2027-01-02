"""Independent solutions of C3-gradient-descent, written from the statements and lessons alone."""

SOLUTIONS = {
    "C3-p05": [("opus", '''\
def descent_step(w, grad, eta):
    return w - eta * grad


w_new = descent_step(w, grad, eta)

w_after_two = w
for _ in range(2):
    w_after_two = descent_step(w_after_two, 2 * w_after_two, 0.25)
print(w_new, w_after_two)
'''), ("opus, on a copy, one step after the other", '''\
def descent_step(w, grad, eta):
    out = np.array(w, dtype=float)
    out -= np.multiply(eta, grad)
    return out


w_new = descent_step(w, grad, eta)

rate = 0.25
w_one = descent_step(w, w + w, rate)
w_after_two = descent_step(w_one, w_one + w_one, rate)
''')],
    "C3-p06": [("opus", '''\
pred = w_vals.reshape(1, 81, 1) * x.reshape(1, 1, 3) + b_vals.reshape(81, 1, 1)
L_grid = ((pred - y.reshape(1, 1, 3)) ** 2).mean(axis=2)
k = L_grid.argmin()
min_loss = L_grid.min()
best_w = w_vals[k % 81]
best_b = b_vals[k // 81]
print(min_loss, best_w, best_b)
'''), ("opus, meshgrid", '''\
W, B = np.meshgrid(w_vals, b_vals)
L_grid = np.mean(np.square(y - B[..., None] - W[..., None] * x), axis=-1)
row, col = np.unravel_index(np.argmin(L_grid), L_grid.shape)
min_loss = float(L_grid[row, col])
best_w, best_b = float(w_vals[col]), float(b_vals[row])
''')],
    "C3-p07": [("opus", '''\
def run_descent(w0, eta, steps):
    history = np.zeros((steps + 1, 2))
    history[0] = w0
    for t in range(steps):
        history[t + 1] = history[t] - eta * np.array([2.0, 20.0]) * history[t]
    return history


start = np.array([8.0, 3.0])
hist_a = run_descent(start, 0.09, 40)
final_a = hist_a[-1]

hist_b = run_descent(start, 0.11, 40)
final_b = hist_b[-1]
diverged_b = bool(np.abs(final_b).max() > 100)
print(final_a, final_b, diverged_b)
'''), ("opus, a list of points", '''\
def run_descent(w0, eta, steps):
    point = np.array(w0, dtype=float)
    path = [point]
    while len(path) <= steps:
        gradient = np.array([2 * point[0], 20 * point[1]])
        point = point - eta * gradient
        path.append(point)
    return np.array(path)


w0 = np.array([8.0, 3.0])
hist_a = run_descent(w0, eta=0.09, steps=40)
final_a = hist_a[40]
hist_b = run_descent(w0, eta=0.11, steps=40)
final_b = hist_b[40]
diverged_b = bool(np.abs(final_b).max() > 100)
''')],
    "C3-p08": [("opus", '''\
def mse_gradients(X, y, w, b):
    errors = (X * w).sum(axis=1) + b - y
    grad_w = 2 / len(y) * (errors[:, None] * X).sum(axis=0)
    grad_b = 2 / len(y) * errors.sum()
    return grad_w, grad_b


g_full_w, g_full_b = mse_gradients(X, y, w0, b0)
g_batch_w, g_batch_b = mse_gradients(X[idx], y[idx], w0, b0)
gap = max(np.abs(g_batch_w - g_full_w).max(), abs(g_batch_b - g_full_b))

sum_w, sum_b = np.zeros(3), 0.0
for row in batch_indices:
    gw, gb = mse_gradients(X[row], y[row], w0, b0)
    sum_w = sum_w + gw
    sum_b = sum_b + gb
avg_w, avg_b = sum_w / 2000, sum_b / 2000
avg_gap = max(np.abs(avg_w - g_full_w).max(), abs(avg_b - g_full_b))
print(gap, avg_gap)
'''), ("opus, all batches at once", '''\
def mse_gradients(X, y, w, b):
    twice = 2 * (np.sum(X * w, axis=-1) + b - y)
    return (twice[..., None] * X).mean(axis=-2), twice.mean(axis=-1)


g_full_w, g_full_b = mse_gradients(X, y, w0, b0)
g_batch_w, g_batch_b = mse_gradients(X[idx], y[idx], w0, b0)
gap = np.abs(np.append(g_batch_w - g_full_w, g_batch_b - g_full_b)).max()

all_w, all_b = mse_gradients(X[batch_indices], y[batch_indices], w0, b0)
avg_gap = np.abs(np.append(all_w.mean(axis=0) - g_full_w, all_b.mean() - g_full_b)).max()
''')],
    "C3-p09": [("opus", '''\
def mse_loss(X, y, w, b):
    return (((X * w).sum(axis=1) + b - y) ** 2).mean()


def mse_gradients(X, y, w, b):
    errors = (X * w).sum(axis=1) + b - y
    return 2 / len(y) * (errors[:, None] * X).sum(axis=0), 2 / len(y) * errors.sum()


def fit(X, y, eta, steps):
    w, b = np.zeros(X.shape[1]), 0.0
    losses = []
    for _ in range(steps):
        grad_w, grad_b = mse_gradients(X, y, w, b)
        w = w - eta * grad_w
        b = b - eta * grad_b
        losses.append(mse_loss(X, y, w, b))
    return w, b, np.array(losses)


w_fit, b_fit, losses = fit(X, y, eta=0.1, steps=500)
final_loss = losses[-1]
param_gap = max(np.abs(w_fit - w_true).max(), abs(b_fit - b_true))
print(w_fit, b_fit, final_loss, param_gap)
'''), ("opus, the sums over the data taken once", '''\
def mse_loss(X, y, w, b):
    return np.mean(np.square(y - b - np.sum(w * X, axis=1)))


def mse_gradients(X, y, w, b):
    residual = y - b - np.sum(w * X, axis=1)
    return -2 * np.mean(residual[:, None] * X, axis=0), -2 * np.mean(residual)


def fit(X, y, eta, steps):
    n, d = X.shape
    A = np.column_stack([X, np.ones(n)])
    second = (A[:, :, None] * A[:, None, :]).mean(axis=0)
    cross = (A * y[:, None]).mean(axis=0)
    theta = np.zeros(d + 1)
    losses = np.zeros(steps)
    for t in range(steps):
        theta = theta - eta * 2 * ((second * theta).sum(axis=1) - cross)
        losses[t] = mse_loss(X, y, theta[:d], theta[d])
    return theta[:d], theta[d], losses


w_fit, b_fit, losses = fit(X, y, 0.1, 500)
final_loss = losses[-1]
param_gap = np.abs(np.append(w_fit, b_fit) - np.append(w_true, b_true)).max()
''')],
    "C3-p10": [("opus", '''\
def run(eta, steps):
    w = 0.0
    path = [w]
    for _ in range(steps):
        w = w - eta * 6 * (w - 2)
        path.append(w)
    return np.array(path)


final_w = np.array([run(eta, 200)[-1] for eta in etas])
converged = np.abs(final_w - 2) < 1e-3
n_converged = int(converged.sum())

eta_crit = 1 / 3
print(converged, (etas > 0) & (etas < eta_crit))

first_five = run(eta_crit, 4)
print(final_w, first_five)
'''), ("opus, all rates at once; the boundary as a Fraction", '''\
from fractions import Fraction

w = np.zeros(10)
rows = [w]
for _ in range(200):
    w = w - etas * (6 * (w - 2))
    rows.append(w)
history = np.array(rows)

final_w = history[-1]
converged = np.abs(final_w - 2) < 1e-3
n_converged = int(converged.sum())
eta_crit = Fraction(1, 3)
w = 0.0
first_five = [w]
for _ in range(4):
    w = w - float(eta_crit) * (6 * (w - 2))
    first_five.append(w)
first_five = np.array(first_five)
'''), ("opus, by the error factor", '''\
error = np.full(etas.shape, 0.0 - 2)
for _ in range(200):
    error = (1 - 6 * etas) * error
final_w = 2 + error
converged = np.abs(final_w - 2) < 1e-3
n_converged = int(converged.sum())

eta_crit = 2 / 6
first_five = np.zeros(5)
for t in range(4):
    first_five[t + 1] = first_five[t] - eta_crit * 6 * (first_five[t] - 2)
''')],
    "C3-p13": [("opus", '''\
L_grid = ((w_vals[None, :, None] * x + b_vals[:, None, None] - y) ** 2).mean(axis=2)
k = L_grid.argmin()
best_w_grid = w_vals[k % 61]
best_b_grid = b_vals[k // 61]
min_grid = L_grid.min()


def loss(w, b):
    return ((w * x + b - y) ** 2).mean()


def descend(eta, steps):
    w, b = 0.0, 0.0
    for _ in range(steps):
        errors = w * x + b - y
        w, b = w - eta * 2 / len(x) * (errors * x).sum(), b - eta * 2 / len(x) * errors.sum()
    return w, b


w_fit, b_fit = descend(0.2, 100)
final_loss = loss(w_fit, b_fit)
grid_gap = max(abs(w_fit - best_w_grid), abs(b_fit - best_b_grid))
print(w_fit, b_fit, final_loss, min_grid, grid_gap)

loss_big = loss(*descend(1.2, 40))
diverged = bool(loss_big > 1e6)
print(loss_big, diverged)
'''), ("opus, the sums over the data taken once", '''\
W, B = np.meshgrid(w_vals, b_vals)
L_grid = np.mean((y - W[:, :, None] * x - B[:, :, None]) ** 2, axis=-1)
i, j = np.unravel_index(L_grid.argmin(), L_grid.shape)
best_w_grid, best_b_grid, min_grid = w_vals[j], b_vals[i], L_grid[i, j]

mean_x, mean_y, mean_xx, mean_xy = x.mean(), y.mean(), (x * x).mean(), (x * y).mean()


def end_of_run(eta, steps):
    p = np.zeros(2)
    for _ in range(steps):
        slope = np.array([p[0] * mean_xx + p[1] * mean_x - mean_xy, p[0] * mean_x + p[1] - mean_y])
        p = p - 2 * eta * slope
    return p[0], p[1], np.mean((p[0] * x + p[1] - y) ** 2)


w_fit, b_fit, final_loss = end_of_run(0.2, 100)
grid_gap = max(abs(w_fit - best_w_grid), abs(b_fit - best_b_grid))
loss_big = end_of_run(1.2, 40)[2]
diverged = bool(loss_big > 1e6)
''')],
    "C3-p14": [("opus", '''\
def gradients(Xs, ys, w, b):
    errors = (Xs * w).sum(axis=1) + b - ys
    return 2 / len(ys) * (errors[:, None] * Xs).sum(axis=0), 2 / len(ys) * errors.sum()


def descend(eta, batches=None):
    w, b = np.zeros(3), 0.0
    curve = np.zeros(300)
    for t in range(300):
        if batches is None:
            gw, gb = gradients(X, y, w, b)
        else:
            gw, gb = gradients(X[batches[t]], y[batches[t]], w, b)
        w = w - eta * gw
        b = b - eta * gb
        curve[t] = (((X * w).sum(axis=1) + b - y) ** 2).mean()
    return curve


loss_full = descend(0.1)
full_final = loss_full[-1]

loss_sgd = descend(0.1, batch_indices)
sgd_final = loss_sgd[-1]
sgd_floor = loss_sgd[-50:].mean()

examples_full = 300 * 300
examples_sgd = 300 * 10
cost_ratio = examples_full / examples_sgd

sgd_floor_big = descend(0.3, batch_indices)[-50:].mean()
full_final_big = descend(0.3)[-1]
print(full_final, sgd_final, sgd_floor, cost_ratio, sgd_floor_big, full_final_big)
'''), ("opus, the bias as a fourth weight, both rates in one run", '''\
A = np.column_stack([X, np.ones(len(X))])
rates = np.array([0.1, 0.3])


def curves(rows_at):
    theta = np.zeros((2, 4))
    out = []
    for t in range(300):
        part, target = A[rows_at[t]], y[rows_at[t]]
        miss = (theta[:, None, :] * part).sum(axis=2) - target
        theta = theta - rates[:, None] * 2 * (miss[:, :, None] * part).mean(axis=1)
        out.append((((theta[:, None, :] * A).sum(axis=2) - y) ** 2).mean(axis=1))
    return np.array(out)


everything = np.zeros((300, 1), dtype=int) + np.arange(300)
full, sgd = curves(everything), curves(batch_indices)

loss_full, loss_sgd = full[:, 0], sgd[:, 0]
full_final, sgd_final = loss_full[-1], loss_sgd[-1]
sgd_floor = np.mean(loss_sgd[250:])
examples_full, examples_sgd = everything.size, batch_indices.size
cost_ratio = examples_full / examples_sgd
sgd_floor_big = np.mean(sgd[250:, 1])
full_final_big = full[-1, 1]
''')],
    "C3-p15": [("opus", '''\
scale = n
factor_mean = 1 - 2 * eta
factor_sum = 1 - 2 * n * eta


def trace(rate, steepness):
    w = 0.0
    out = []
    for _ in range(4):
        w = w - rate * steepness * 2 * (w - 4)
        out.append(w)
    return np.array(out)


trace_mean = trace(eta, 1)
trace_sum = trace(eta, n)
eta_fixed = eta / n
trace_fixed = trace(eta_fixed, n)
print(trace_mean, trace_sum, trace_fixed)
'''), ("opus, each step by the hand-derived error factor", '''\
scale = float(n)
factor_mean = 1 - 2 * eta
factor_sum = 1 - 2 * n * eta
eta_fixed = eta / scale


def iterates(factor):
    out = np.zeros(4)
    error = 0 - 4
    for t in range(4):
        error = factor * error
        out[t] = 4 + error
    return out


trace_mean = iterates(factor_mean)
trace_sum = iterates(factor_sum)
trace_fixed = iterates(1 - 2 * n * eta_fixed)
'''), ("opus, gradients summed over the n points", '''\
xs, ys = np.ones(n), np.full(n, 4.0)


def sum_gradient(w):
    return (2 * (w * xs - ys) * xs).sum()


def mean_gradient(w):
    return (2 * (w * xs - ys) * xs).mean()


scale = sum_gradient(0.0) / mean_gradient(0.0)
factor_mean, factor_sum = 1 - 2 * eta, 1 - 2 * n * eta
eta_fixed = eta / scale


def first_four(gradient, rate):
    path = [0.0]
    for _ in range(4):
        path.append(path[-1] - rate * gradient(path[-1]))
    return np.array(path[1:])


trace_mean = first_four(mean_gradient, eta)
trace_sum = first_four(sum_gradient, eta)
trace_fixed = first_four(sum_gradient, eta_fixed)
''')],
    "C3-p16": [("opus", '''\
def mse(Xs, ys, w, b):
    return (((Xs * w).sum(axis=1) + b - ys) ** 2).mean()


full_A = mse(X, y, wA, bA)
full_B = mse(X, y, wB, bB)
full_decreased = bool(full_B < full_A)

batch_losses_A = np.array([mse(X[row], y[row], wA, bA) for row in batch_indices])
spread_min = batch_losses_A.min()
spread_max = batch_losses_A.max()

batch_losses_B = np.array([mse(X[row], y[row], wB, bB) for row in batch_indices])
n_worse = int((batch_losses_B > batch_losses_A).sum())
print(full_A, full_B, full_decreased, spread_min, spread_max, n_worse)
'''), ("opus, squared errors of all points first", '''\
squares_A = (y - bA - X[:, 0] * wA[0] - X[:, 1] * wA[1]) ** 2
squares_B = (y - bB - X[:, 0] * wB[0] - X[:, 1] * wB[1]) ** 2

full_A, full_B = squares_A.mean(), squares_B.mean()
full_decreased = bool(full_B < full_A)

batch_losses_A = squares_A[batch_indices].mean(axis=1)
batch_losses_B = squares_B[batch_indices].mean(axis=1)
spread_min, spread_max = batch_losses_A.min(), batch_losses_A.max()
n_worse = int((batch_losses_B > batch_losses_A).sum())
''')],
    "C3-p17": [("opus", '''\
def run(w0, eta, steps):
    w = w0
    path = [w]
    for _ in range(steps):
        w = w - eta * (4 * w**3 - 4 * w)
        path.append(w)
    return np.array(path)


finals = np.array([run(s, 0.05, 300)[-1] for s in starts])
print(finals)

run_02 = run(start_c, rates_c[0], 60)
run_03 = run(start_c, rates_c[1], 60)
settled_02 = bool(abs(run_02[-1] - 1) < 1e-6)
settled_03 = bool(abs(run_03[-1] - 1) < 1e-6)
first6_03 = run_03[:6]
print(settled_02, settled_03, first6_03)
'''), ("opus, arrays of runs", '''\
w = starts.copy()
for _ in range(300):
    w = w - 0.05 * 4 * w * (w * w - 1)
finals = w

paths = np.zeros((61, 2))
paths[0] = start_c
for t in range(60):
    here = paths[t]
    paths[t + 1] = here - rates_c * 4 * here * (here - 1) * (here + 1)
settled_02 = bool(abs(paths[60, 0] - 1) < 1e-6)
settled_03 = bool(abs(paths[60, 1] - 1) < 1e-6)
first6_03 = paths[:6, 1]
'''), ("opus, Python floats", '''\
def descend(w, eta, steps):
    path = [float(w)]
    for _ in range(steps):
        path.append(path[-1] - float(eta) * (4 * path[-1] ** 3 - 4 * path[-1]))
    return path


finals = np.zeros(4)
for i in range(4):
    finals[i] = descend(starts[i], 0.05, 300)[-1]

w60_at_02 = descend(start_c, rates_c[0], 60)[-1]
run_03 = descend(start_c, rates_c[1], 60)
w60_at_03 = run_03[-1]
settled_02 = bool(abs(w60_at_02 - 1) < 1e-6)
settled_03 = bool(abs(w60_at_03 - 1) < 1e-6)
first6_03 = np.array(run_03[:6])
''')],
    "C3-p18": [("opus", '''\
def run(rate_at):
    w, b = np.zeros(2), 0.0
    curve = np.zeros(2000)
    for t in range(2000):
        Xb, yb = X[batch_indices[t]], y[batch_indices[t]]
        errors = (Xb * w).sum(axis=1) + b - yb
        eta = rate_at(t)
        w = w - eta * 2 / 5 * (errors[:, None] * Xb).sum(axis=0)
        b = b - eta * 2 / 5 * errors.sum()
        curve[t] = (((X * w).sum(axis=1) + b - y) ** 2).mean()
    return curve


floors, at100 = np.zeros(3), np.zeros(3)
for i, constant in enumerate([0.1, 0.05, 0.01]):
    losses = run(lambda t: constant)
    floors[i] = losses[-200:].mean()
    at100[i] = losses[99]

losses = run(lambda t: 0.1 * 0.5 ** (t // 500))
floor_sched = losses[-200:].mean()
sched_at100 = losses[99]
print(floors, at100, floor_sched, sched_at100)
'''), ("opus, the four runs side by side", '''\
steps = np.arange(2000)
rates = np.zeros((2000, 4))
rates[:, :3] = [0.1, 0.05, 0.01]
rates[:, 3] = 0.1 * 0.5 ** np.floor(steps / 500)

A = np.column_stack([X, np.ones(200)])
theta = np.zeros((3, 4))
curves = np.zeros((2000, 4))
for t in steps:
    rows = batch_indices[t]
    miss = (A[rows][:, :, None] * theta).sum(axis=1) - y[rows][:, None]
    slope = 2 * (A[rows][:, :, None] * miss[:, None, :]).mean(axis=0)
    theta = theta - rates[t] * slope
    curves[t] = (((A[:, :, None] * theta).sum(axis=1) - y[:, None]) ** 2).mean(axis=0)

floor_all, at100_all = curves[-200:].mean(axis=0), curves[99]
floors, floor_sched = floor_all[:3], floor_all[3]
at100, sched_at100 = at100_all[:3], at100_all[3]
''')],
    # The unit's in-class Try-its (plan aio-011), solved from the page's text alone.
    "c3-try-loss-surfaces": [("opus", '''\
# with b fixed the loss is a parabola in w: equal heights lie mirrored about its lowest point
lowest = (valley_x * (valley_y - here_b)).sum() / (valley_x**2).sum()
twin_w = 2 * lowest - here_w
print(twin_w)
'''), ("opus, the other root of the quadratic", '''\
# L(w) = A w^2 + B w + C, and the two places with one height add up to -B / A
A = np.mean(valley_x * valley_x)
B = 2 * np.mean(valley_x * (here_b - valley_y))
twin_w = -B / A - here_w


def height(w):
    return np.mean((w * valley_x + here_b - valley_y) ** 2)


print(twin_w, height(twin_w), height(here_w))
''')],
    "c3-try-gradient-descent": [("opus", '''\
def product_step(u, v, goal, rate):
    miss = u * v - goal
    grad = np.array([2 * miss * v, 2 * miss * u])
    return np.array([u, v]) - rate * grad


print(product_step(u_now, v_now, goal_now, rate_now))
'''), ("opus, one number after the other", '''\
def product_step(u, v, goal, rate):
    push = 2 * rate * (goal - u * v)
    new_u = u + push * v
    new_v = v + push * u
    return np.array([new_u, new_v])
''')],
    "c3-try-learning-rate": [("opus", '''\
# each step multiplies the error by one factor, so it multiplies the jumps by it too
factor = (seen_w[2] - seen_w[1]) / (seen_w[1] - seen_w[0])
bowl_bottom = (seen_w[1] - factor * seen_w[0]) / (1 - factor)
a = (1 - factor) / (2 * used_rate)
perfect_rate = 1 / (2 * a)
print(factor, bowl_bottom, perfect_rate)
'''), ("opus, from the slopes at the first two points", '''\
# a step is -rate * slope, and the slope 2a(w - m) is a straight line in w
slopes = (seen_w[:2] - seen_w[1:]) / used_rate
twice_a = (slopes[1] - slopes[0]) / (seen_w[1] - seen_w[0])
bowl_bottom = seen_w[0] - slopes[0] / twice_a
perfect_rate = 1 / twice_a
''')],
    "c3-try-stochastic-gd": [("opus", '''\
def full_loss(w):
    return ((w * spring_x - spring_y) ** 2).mean()


after = []
for x, y in zip(spring_x, spring_y):
    w = spring_w - spring_rate * 2 * (spring_w * x - y) * x
    after.append(full_loss(w))
loss_after = np.array(after)
p_worse = (loss_after > full_loss(spring_w)).mean()
print(full_loss(spring_w), loss_after, p_worse)
'''), ("opus, all cases at once", '''\
next_w = spring_w - 2 * spring_rate * spring_x * (spring_w * spring_x - spring_y)
loss_after = np.mean((next_w[:, None] * spring_x[None, :] - spring_y[None, :]) ** 2, axis=1)
loss_now = np.mean((spring_w * spring_x - spring_y) ** 2)
p_worse = np.sum(loss_after > loss_now) / len(spring_x)
''')],
}
