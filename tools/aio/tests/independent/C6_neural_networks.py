"""Independent solutions of C6-neural-networks, written from the statements and lessons alone."""

SOLUTIONS = {
    "C6-p05": [("opus", '''\
def perceptron_forward(x, w, b):
    z = (x * w).sum(axis=1) + b
    return (z >= 0).astype(float)

outputs = perceptron_forward(X, w, b)
frac_on = float(outputs.mean())
print(outputs, frac_on)
'''), ("opus: the outputs start at one and lose the points below zero", '''\
def perceptron_forward(x, w, b):
    terms = np.multiply(x, w[None, :])
    z = b + np.sum(terms, axis=-1)
    return 1.0 - (z < 0)

outputs = perceptron_forward(X, w, b)
frac_on = np.count_nonzero(outputs) / len(X)
print(outputs, frac_on)
''')],
    "C6-p06": [("opus", '''\
def step_activation(z):
    return (z >= 0).astype(float)

def relu(z):
    return np.maximum(z, 0)

step_vals = step_activation(z_vec)
relu_vals = relu(z_vec)
tanh_vals = np.tanh(z_vec)

n_fired = int(step_activation(Z).sum())
relu_total = float(relu(Z).sum())
print(step_vals, relu_vals, tanh_vals, n_fired, relu_total)
'''), ("opus: relu as the input times its own step, which gives some zeros a minus sign", '''\
def step_activation(z):
    return 1.0 * (z >= 0)

def relu(z):
    return z * step_activation(z)

step_vals, relu_vals, tanh_vals = step_activation(z_vec), relu(z_vec), np.tanh(z_vec)

n_fired = int(np.count_nonzero(Z >= 0))
relu_total = float(Z[Z > 0].sum())
print(step_vals, relu_vals, tanh_vals, n_fired, relu_total)
'''), ("opus: relu as half of z plus its size", '''\
def step_activation(z):
    return 1.0 - (z < 0).astype(float)

def relu(z):
    return (z + np.abs(z)) / 2

step_vals = step_activation(z_vec)
relu_vals = relu(z_vec)
tanh_vals = np.tanh(z_vec)

n_fired = int(np.sum(step_activation(Z)))
relu_total = float(np.sum(relu(Z)))
print(step_vals, relu_vals, tanh_vals, n_fired, relu_total)
''')],
    "C6-p07": [("opus", '''\
def relu(z):
    return np.maximum(z, 0.0)

def ramp(z, a, b):
    return relu(z - a) - relu(z - b)

def g(z):
    return ramp(z, 0, 2) + 2 * ramp(z, 4, 5)

g_grid = g(grid)
g_probes = g(probes)
plateau_val = float(g(10.0))
print(g_probes, plateau_val)
'''), ("opus: the plateau from the heights of the two ramps, by hand", '''\
def ramp(z, a, b):
    return np.maximum(z - a, 0) - np.maximum(z - b, 0)

g_grid = ramp(grid, 0, 2) + 2 * ramp(grid, 4, 5)
g_probes = ramp(probes, 0, 2) + 2 * ramp(probes, 4, 5)
plateau_val = 4.0
print(g_probes, plateau_val)
''')],
    "C6-p08": [("opus", '''\
def affine_layer(x, W, b):
    return (x[:, None, :] * W[None, :, :]).sum(axis=2) + b

def step_activation(z):
    return (z >= 0).astype(float)

z1 = affine_layer(X, W1, b1)
h1 = step_activation(z1)
y = affine_layer(h1, W2, b2)
print(z1, h1, y)
'''), ("opus: the bias joins as one more term of each sum", '''\
def affine_layer(x, W, b):
    with_one = np.concatenate([x, np.ones((len(x), 1))], axis=1)
    with_bias = np.concatenate([W, b[:, None]], axis=1)
    return np.sum(np.expand_dims(with_one, 1) * with_bias, axis=-1)

def step_activation(z):
    return 1.0 - (z < 0)

z1 = affine_layer(X, W1, b1)
h1 = step_activation(z1)
y = affine_layer(h1, W2, b2)
print(z1, h1, y)
''')],
    "C6-p09": [("opus", '''\
w_vec = np.array([3.0, 2.0])
b_val = -6.0

def detector(points):
    return step_activation(affine_layer(points, w_vec[None, :], np.array([b_val])))[:, 0]

test_labels = detector(test_points)
frac_in = float(detector(pts).mean())
print(test_labels, frac_in)
'''), ("opus: the fraction straight from the inequality", '''\
w_vec = np.array([3.0, 2.0])
b_val = -6.0
test_labels = step_activation(affine_layer(test_points, w_vec.reshape(1, 2), b_val)).ravel()
fires = 3 * pts[:, 0] + 2 * pts[:, 1] - 6 >= 0
frac_in = np.count_nonzero(fires) / len(pts)
print(test_labels, frac_in)
''')],
    "C6-p10": [("opus", '''\
def propagate(sigma):
    rng = np.random.default_rng(20260804)
    h = rng.normal(0, 1, (256, 128))
    stds = []
    for _ in range(15):
        W = rng.normal(0, sigma, (128, 128))
        h = (h[:, None, :] * W[None, :, :]).sum(axis=2)
        stds.append(float(h.std()))
    return np.array(stds)

stds_a = propagate(1 / 128)
stds_b = propagate(1 / np.sqrt(128))
stds_c = propagate(0.3)

final_a = float(stds_a[-1])
final_b = float(stds_b[-1])
final_c = float(stds_c[-1])

which_stable = "b"
print(final_a, final_b, final_c, which_stable)
'''), ("opus: the layers once at scale 1, the scale of each run multiplied in", '''\
def propagate(sigma):
    rng = np.random.default_rng(SEED)
    h = rng.normal(0, 1, (256, 128))
    stds = np.zeros(15)
    for layer in range(15):
        W = sigma * rng.normal(0, 1, (128, 128))
        h = np.sum(np.expand_dims(h, 1) * W, axis=-1)
        stds[layer] = np.sqrt(np.mean((h - h.mean()) ** 2))
    return stds

stds_a, stds_b, stds_c = propagate(1 / 128), propagate(128 ** -0.5), propagate(0.3)
final_a, final_b, final_c = float(stds_a[14]), float(stds_b[14]), float(stds_c[14])

finals = np.array([final_a, final_b, final_c])
which_stable = "abc"[int(np.argmin(np.abs(np.log(finals))))]
print(finals, which_stable)
''')],
    "C6-p13": [("opus", '''\
inside_by_hand = [1.0, 0.0, 0.0, 1.0]

W1 = np.array([[1.0, 0.0], [-1.0, 0.0], [-1.0, 1.0]])
b1 = np.array([-1.0, 4.0, 2.0])

def network(points):
    h = step_activation(affine_layer(points, W1, b1))
    return step_activation(affine_layer(h, np.ones((1, 3)), np.array([-2.5])))[:, 0]

labels_hand_pts = network(hand_pts)
frac_in = float(network(pts).mean())
print(labels_hand_pts, inside_by_hand, frac_in)
'''), ("opus: the census straight from the three inequalities", '''\
inside_by_hand = [1.0, 0.0, 0.0, 1.0]

W1 = np.array([[1, 0], [-1, 0], [-1, 1]])
b1 = np.array([-1, 4, 2])
fired = step_activation(affine_layer(hand_pts, W1, b1))
labels_hand_pts = step_activation(fired.sum(axis=1) - 2.5)

x1, x2 = pts[:, 0], pts[:, 1]
inside = (x1 >= 1) & (x1 <= 4) & (x2 >= x1 - 2)
frac_in = float(np.mean(inside))
print(labels_hand_pts, inside_by_hand, frac_in)
''')],
    "C6-p14": [("opus", '''\
sides = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
W1 = np.concatenate([sides, sides])
b1 = np.array([0.0, 5.0, 0.0, 2.0, -1.5, 3.5, 0.0, 6.0])

W2 = np.array([[1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0, 0.0],
               [0.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0]])
b2 = np.array([-3.5, -3.5])

W3 = np.array([[1.0, 1.0]])
b3 = np.array([-0.5])

def network(points):
    h1 = step_activation(affine_layer(points, W1, b1))
    h2 = step_activation(affine_layer(h1, W2, b2))
    return step_activation(affine_layer(h2, W3, b3))[:, 0]

probe_by_hand = [1.0, 1.0, 1.0, 0.0, 1.0, 1.0]
probe_labels = network(probes)
frac_in = float(network(pts).mean())
print(probe_by_hand, probe_labels, frac_in)
'''), ("opus: the census straight from the two rectangles", '''\
W1 = np.array([[1, 0], [-1, 0], [0, 1], [0, -1]] * 2)
b1 = np.array([0, 5, 0, 2, -1.5, 3.5, 0, 6])
W2 = np.zeros((2, 8))
W2[0, :4] = 1
W2[1, 4:] = 1
b2 = np.full(2, -3.5)
W3 = np.ones((1, 2))
b3 = np.array([-0.5])

probe_by_hand = [1.0, 1.0, 1.0, 0.0, 1.0, 1.0]
hidden = step_activation(affine_layer(probes, W1, b1))
pieces = step_activation(affine_layer(hidden, W2, b2))
probe_labels = step_activation(affine_layer(pieces, W3, b3)).ravel()

x, y = pts[:, 0], pts[:, 1]
in_r1 = (0 <= x) & (x <= 5) & (0 <= y) & (y <= 2)
in_r2 = (1.5 <= x) & (x <= 3.5) & (0 <= y) & (y <= 6)
frac_in = np.count_nonzero(in_r1 | in_r2) / len(pts)
print(probe_by_hand, probe_labels, frac_in)
'''), ("opus: constraints with fractions multiplied out to whole numbers", '''\
W1 = np.array([[1.0, 0.0], [-1.0, 0.0], [0.0, 1.0], [0.0, -1.0],
               [2.0, 0.0], [-2.0, 0.0], [0.0, 1.0], [0.0, -1.0]])
b1 = np.array([0.0, 5.0, 0.0, 2.0, -3.0, 7.0, 0.0, 6.0])
W2 = np.array([[1.0] * 4 + [0.0] * 4, [0.0] * 4 + [1.0] * 4])
b2 = np.array([-3.5, -3.5])
W3 = np.array([[1.0, 1.0]])
b3 = np.array([-0.5])

def network(points):
    h1 = step_activation(affine_layer(points, W1, b1))
    h2 = step_activation(affine_layer(h1, W2, b2))
    return step_activation(affine_layer(h2, W3, b3))[:, 0]

probe_by_hand = [1.0, 1.0, 1.0, 0.0, 1.0, 1.0]
probe_labels = network(probes)
frac_in = float(np.mean(network(pts)))
print(probe_by_hand, probe_labels, frac_in)
''')],
    "C6-p16": [("opus", '''\
factor = float(sigma * np.sqrt(C))
pred_stds = factor ** np.arange(1, 5)

def run(s):
    rng = np.random.default_rng(SEED)
    h = rng.normal(0, 1, (200, C))
    stds = []
    for _ in range(4):
        W = rng.normal(0, s, (C, C))
        h = (h[:, None, :] * W[None, :, :]).sum(axis=2)
        stds.append(float(h.std()))
    return np.array(stds)

sim_stds = run(sigma)
sigma_fix = float(1 / np.sqrt(C))
fixed_final = float(run(sigma_fix)[-1])
print(factor, pred_stds, sim_stds, sigma_fix, fixed_final)
'''), ("opus: the fix divides the teammate's scale by the factor; variances, rooted at the end", '''\
factor = sigma * C ** 0.5
pred_stds = np.cumprod(np.full(4, factor))

def variances(s):
    rng = np.random.default_rng(SEED)
    h = rng.normal(0, 1, (200, C))
    out = np.empty(4)
    for layer in range(4):
        W = rng.normal(0, s, (C, C))
        h = np.sum(np.expand_dims(h, 1) * W, axis=-1)
        out[layer] = np.mean(h ** 2) - np.mean(h) ** 2
    return out

sim_stds = np.sqrt(variances(sigma))
sigma_fix = sigma / factor
fixed_final = float(np.sqrt(variances(sigma_fix)[3]))
print(factor, pred_stds, sim_stds, sigma_fix, fixed_final)
''')],
    "C6-p17": [("opus", '''\
d = np.roll(verts, -1, axis=0) - verts
W_hull = np.stack([-d[:, 1], d[:, 0]], axis=1)
b_hull = -(W_hull * verts).sum(axis=1)

def region_indicator(points, W, b):
    m = W.shape[0]
    h = step_activation(affine_layer(points, W, b))
    return step_activation(affine_layer(h, np.ones((1, m)), np.array([-(m - 0.5)])))[:, 0]

centroid = verts.mean(axis=0, keepdims=True)
centroid_label = float(region_indicator(centroid, W_hull, b_hull)[0])
vertex_labels = region_indicator(verts, W_hull, b_hull)
frac_in = float(region_indicator(pts, W_hull, b_hull).mean())
print(W_hull, b_hull, centroid_label, vertex_labels, frac_in)
'''), ("opus: each bias as p1 q2 - p2 q1, and the labels of (c) by thought", '''\
nxt = np.roll(verts, -1, axis=0)
W_hull = np.column_stack([verts[:, 1] - nxt[:, 1], nxt[:, 0] - verts[:, 0]])
b_hull = verts[:, 0] * nxt[:, 1] - verts[:, 1] * nxt[:, 0]

def region_indicator(points, W, b):
    fired = step_activation(affine_layer(points, W, b))
    gate = np.ones((1, len(W)))
    return step_activation(affine_layer(fired, gate, 0.5 - len(W))).ravel()

centroid_label = 1.0
vertex_labels = np.ones(5)
frac_in = float(np.mean(region_indicator(pts, W_hull, b_hull)))
print(W_hull, b_hull, frac_in)
''')],
    "C6-p18": [("opus", '''\
W1_f1 = np.array([[1.0], [1.0]])
b1_f1 = np.array([0.0, -3.0])
w2_f1 = np.array([[2.0, -2.0]])
b2_f1 = np.array([0.0])

W1_f2 = np.array([[1.0], [1.0], [1.0]])
b1_f2 = np.array([1.0, -1.0, -2.0])
w2_f2 = np.array([[1.0, -3.0, 2.0]])
b2_f2 = np.array([0.0])

def mlp_relu(x, W1, b1, w2, b2):
    return affine_layer(relu(affine_layer(x, W1, b1)), w2, b2)

column = grid[:, None]
gap1 = float(np.max(np.abs(mlp_relu(column, W1_f1, b1_f1, w2_f1, b2_f1)[:, 0] - target1)))
gap2 = float(np.max(np.abs(mlp_relu(column, W1_f2, b1_f2, w2_f2, b2_f2)[:, 0] - target2)))
print(gap1, gap2)

assert gap1 < 1e-12
assert gap2 < 1e-12
'''), ("opus: other hidden weights, another order of units", '''\
W1_f1 = np.array([[2.0], [2.0]])
b1_f1 = np.array([-6.0, 0.0])
w2_f1 = np.array([[-1.0, 1.0]])
b2_f1 = np.zeros(1)

W1_f2 = np.array([[2.0], [3.0], [1.0]])
b1_f2 = np.array([-4.0, -3.0, 1.0])
w2_f2 = np.array([[1.0, -1.0, 1.0]])
b2_f2 = np.zeros(1)

def mlp_relu(x, W1, b1, w2, b2):
    hidden = relu(affine_layer(x, W1, b1))
    return affine_layer(hidden, w2, b2)

x = grid.reshape(-1, 1)
gap1 = np.abs(mlp_relu(x, W1_f1, b1_f1, w2_f1, b2_f1).ravel() - target1).max()
gap2 = np.abs(mlp_relu(x, W1_f2, b1_f2, w2_f2, b2_f2).ravel() - target2).max()

assert gap1 < 1e-12
assert gap2 < 1e-12
'''), ("opus: hidden units of the other sign", '''\
W1_f1 = np.array([[-1.0], [-1.0]])
b1_f1 = np.array([0.0, 3.0])
w2_f1 = np.array([[2.0, -2.0]])
b2_f1 = np.array([6.0])

W1_f2 = np.array([[-1.0], [-1.0], [-1.0]])
b1_f2 = np.array([-1.0, 1.0, 2.0])
w2_f2 = np.array([[1.0, -3.0, 2.0]])
b2_f2 = np.array([0.0])

def mlp_relu(x, W1, b1, w2, b2):
    return affine_layer(relu(affine_layer(x, W1, b1)), w2, b2)

gap1 = float(np.abs(mlp_relu(grid[:, None], W1_f1, b1_f1, w2_f1, b2_f1)[:, 0] - target1).max())
gap2 = float(np.abs(mlp_relu(grid[:, None], W1_f2, b1_f2, w2_f2, b2_f2)[:, 0] - target2).max())

assert gap1 < 1e-12
assert gap2 < 1e-12
''')],
    "C6-p19": [("opus", '''\
step_by_hand = [0.0, 0.0, 1.0, 1.0, 1.0, 0.0]
n_fire_by_hand = 3
H_by_hand = [[1.0, 0.0, 1.0], [0.0, 1.0, 0.0]]

def step_activation(z):
    return (z >= 0).astype(float)

step_vals = step_activation(np.array(z_list))
H = step_activation(Z)
print(step_vals == np.array(step_by_hand))
print(int(step_vals.sum()) == n_fire_by_hand)
print(H == np.array(H_by_hand))
'''), ("opus: np.where, which this item does not ban", '''\
step_by_hand = [0.0, 0.0, 1.0, 1.0, 1.0, 0.0]
n_fire_by_hand = 3
H_by_hand = [[1.0, 0.0, 1.0], [0.0, 1.0, 0.0]]

def step_activation(z):
    return np.where(z < 0, 0.0, 1.0)

step_vals = step_activation(np.array(z_list))
H = step_activation(Z)
print(step_vals.tolist() == step_by_hand, H.tolist() == H_by_hand)
''')],
    "C6-p20": [("opus", '''\
X = np.array([[0.0, 0.0], [2.0, 1.0], [1.0, 3.0]])
W = np.array([[1.0, 1.0], [2.0, -1.0], [-1.0, 3.0]])
b = np.array([-2.0, 0.0, -3.0])

outputs_by_hand = [[0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [1.0, 0.0, 1.0]]
outputs = step_activation(affine_layer(X, W, b))
print(outputs)
print(np.array(outputs_by_hand))
print(np.array_equal(outputs, outputs_by_hand))
'''), ("opus: whole numbers throughout", '''\
X = np.array([(0, 0), (2, 1), (1, 3)])
W = np.array([(1, 1), (2, -1), (-1, 3)])
b = np.array([-2, 0, -3])

outputs_by_hand = [[0, 1, 0], [1, 1, 0], [1, 0, 1]]
outputs = step_activation(affine_layer(X, W, b))
print(outputs, outputs_by_hand)
''')],
    "C6-p21": [("opus", '''\
d = B - A
w = np.array([d[1], -d[0]]) // np.gcd(d[0], d[1])
b = -int(w @ A)
if w @ P + b < 0:
    w, b = -w, -b

boundary_scores = np.array([w @ A + b, w @ B + b])
probe_scores = np.array([w @ P + b, w @ N + b])
probe_outputs = step_activation(probe_scores)
print(w, b, boundary_scores, probe_scores, probe_outputs)
'''), ("opus: w and b by hand, the scores on stacked points", '''\
w = np.array([7, -11])
b = 9
boundary_scores = (np.stack([A, B]) * w).sum(axis=1) + b
probe_scores = (np.stack([P, N]) * w).sum(axis=1) + b
probe_outputs = step_activation(probe_scores)
print(boundary_scores, probe_scores, probe_outputs)
''')],
    "c6-try-perceptron": [("opus", '''\
def smallest_bias(weights, danger):
    sums = (danger * weights).sum(axis=1)
    return -sums.min()

print(smallest_bias(alarm_weights, danger_rows))
'''), ("opus: the bias that each row needs, and the largest of them", '''\
def smallest_bias(weights, danger):
    needed = [-sum(w * x for w, x in zip(weights, row)) for row in danger]
    return float(max(needed))

print(smallest_bias(alarm_weights, danger_rows))
''')],
    "c6-try-threshold-activation": [("opus", '''\
def horn(readings, limits, sides, need):
    fired = (sides * (readings - limits) >= 0).astype(float)
    return (fired.sum(axis=1) >= need).astype(float)

print(horn(plant_log, plant_limits, plant_sides, sensors_needed))
'''), ("opus: the two kinds of sensor apart", '''\
def horn(readings, limits, sides, need):
    high = (sides == 1) & (readings >= limits)
    low = (sides == -1) & (readings <= limits)
    silent = np.sum(high | low, axis=1) < need
    return 1.0 - silent

print(horn(plant_log, plant_limits, plant_sides, sensors_needed))
''')],
    "c6-try-activation-functions": [("opus", '''\
def which_activation(z, out):
    made = {"step": (z >= 0).astype(float), "tanh": np.tanh(z), "relu": np.maximum(z, 0)}
    errors = {name: np.abs(values - out).max() for name, values in made.items()}
    return min(errors, key=errors.get)

for z, out in [(z_unit_a, out_unit_a), (z_unit_b, out_unit_b), (z_unit_c, out_unit_c)]:
    print(which_activation(z, out))
'''), ("opus: two exact tests, and tanh is what is left", '''\
def which_activation(z, out):
    if np.array_equal(out, z >= 0):
        return "step"
    if np.array_equal(out, np.maximum(z, 0)):
        return "relu"
    return "tanh"

print(which_activation(z_unit_a, out_unit_a))
print(which_activation(z_unit_b, out_unit_b))
print(which_activation(z_unit_c, out_unit_c))
''')],
    "c6-try-relu-activation": [("opus", '''\
def hours_together(p_open, p_close, q_open, q_close):
    start = p_open + relu_unit(q_open - p_open)
    end = p_close - relu_unit(p_close - q_close)
    return relu_unit(end - start)

print(hours_together(p_from, p_until, q_from, q_until))
'''), ("opus: the ramp of shop Q, from P's opening to P's closing", '''\
def hours_together(p_open, p_close, q_open, q_close):
    def q_hours_until(t):
        return relu_unit(t - q_open) - relu_unit(t - q_close)
    return q_hours_until(p_close) - q_hours_until(p_open)

print(hours_together(p_from, p_until, q_from, q_until))
''')],
    "c6-try-mlp-architecture": [("opus", '''\
def find_widths(matrices):
    next_width = {W.shape[1]: W.shape[0] for W in matrices}
    width = (set(next_width) - set(next_width.values())).pop()
    widths = [width]
    while width in next_width:
        width = next_width[width]
        widths.append(width)
    return widths

print(find_widths(floor_weights))
'''), ("opus: a chain that grows at both ends", '''\
def find_widths(matrices):
    left = [W.shape for W in matrices]
    units, inputs = left.pop()
    widths = [inputs, units]
    while left:
        units, inputs = left.pop(0)
        if inputs == widths[-1]:
            widths.append(units)
        elif units == widths[0]:
            widths.insert(0, inputs)
        else:
            left.append((units, inputs))
    return widths

print(find_widths(floor_weights))
''')],
    "c6-try-decision-boundaries-geometric": [("opus", '''\
def early_bias(w, b, reach):
    return b + reach * np.sqrt((w ** 2).sum())

print(early_bias(shallow_w, shallow_b, warn_km))
'''), ("opus: from a point of the old line, reach km straight out to the new one", '''\
def early_bias(w, b, reach):
    length = np.sqrt(w[0] ** 2 + w[1] ** 2)
    on_old = -b * w / length ** 2
    on_new = on_old - reach * w / length
    return float(-(w * on_new).sum())

print(early_bias(shallow_w, shallow_b, warn_km))
''')],
    "c6-try-weight-init-variance": [("opus", '''\
def layer_sigmas(widths, input_var):
    inputs = np.array(widths[:-1], dtype=float)
    variances = np.ones(len(inputs))
    variances[0] = input_var
    return 1 / np.sqrt(inputs * variances)

print(layer_sigmas(plan_widths, plan_var))
'''), ("opus: layer by layer, with the variance that arrives", '''\
def layer_sigmas(widths, input_var):
    sigmas = []
    arriving = input_var
    for n_inputs in widths[:-1]:
        sigmas.append((n_inputs * arriving) ** -0.5)
        arriving = n_inputs * sigmas[-1] ** 2 * arriving
    return np.array(sigmas)

print(layer_sigmas(plan_widths, plan_var))
''')],
}
