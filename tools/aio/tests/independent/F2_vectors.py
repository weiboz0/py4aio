"""Independent solutions of unit F2-vectors (plan aio-008, Phase B).

Written from the statements and lessons alone. Each entry is the editor text of one item: everything
from the statement's first slot on, with the later given cells in place.
"""

SOLUTIONS = {
    "F2-p01": [("opus", '''\
norm_v1_by_hand = 3.0
norm_v2_by_hand = 10.0

def euclidean_norm(v):
    return np.sqrt(np.sum(v * v))

print(euclidean_norm(np.array([2.0, -2.0, 1.0])) == norm_v1_by_hand)
print(euclidean_norm(np.array([6.0, 8.0])) == norm_v2_by_hand)

SEED = 20260804
rng = np.random.default_rng(SEED)

v = rng.normal(size=5)
print(v)

mine = euclidean_norm(v)
builtin = np.linalg.norm(v)
print(mine, builtin, np.isclose(mine, builtin))
''')],
    "F2-p02": [("opus", '''\
euclid_pq_by_hand = 5.0
manhattan_pq_by_hand = 7.0

def euclidean_distance(a, b):
    gap = b - a
    return np.sqrt(gap @ gap)


def manhattan_distance(a, b):
    return np.abs(b - a).sum()

p0, q0 = np.array([1.0, 2.0]), np.array([4.0, 6.0])
print(euclidean_distance(p0, q0), manhattan_distance(p0, q0))

SEED = 20260804
rng = np.random.default_rng(SEED)

points = rng.integers(-9, 10, size=(6, 2)).astype(float)
q = np.array([1.0, 2.0])
print(points)

euclid_all = np.linalg.norm(points - q, axis=1)
manhattan_all = np.abs(points - q).sum(axis=1)
closest_euclid = int(np.argmin(euclid_all))
closest_manhattan = int(np.argmin(manhattan_all))
print(closest_euclid, closest_manhattan, closest_euclid == closest_manhattan)
''')],
    "F2-p03": [("opus", '''\
dot_1, angle_1 = 0.0, "right"
dot_2, angle_2 = 5.0, "acute"
dot_3, angle_3 = -5.0, "obtuse"

def cosine_similarity(a, b):
    return a @ b / np.sqrt((a @ a) * (b @ b))

print(cosine_similarity(np.array([1.0, 0.0]), np.array([1.0, 1.0])))

s1 = np.array([3.0, 2.0, 0.0, 0.0])
s2 = np.array([1.0, 2.0, 0.0, 0.0])
s3 = np.array([0.0, 0.0, 2.0, 3.0])

sim_12 = cosine_similarity(s1, s2)
sim_13 = cosine_similarity(s1, s3)
sim_23 = cosine_similarity(s2, s3)
pairs = ["s1-s2", "s1-s3", "s2-s3"]
most_alike = pairs[np.argmax([sim_12, sim_13, sim_23])]
print(sim_12, sim_13, sim_23, most_alike)
''')],
    "F2-p04": [("opus", '''\
def normalize(v):
    return v / np.sqrt(np.sum(v**2))


u_by_hand = np.array([0.6, 0.8])
print(np.allclose(normalize(np.array([3.0, 4.0])), u_by_hand))
print(np.linalg.norm(normalize(np.array([2.0, -1.0, 2.0]))))

a = np.array([2.0, 1.0, -2.0])
b = np.array([1.0, 2.0, 2.0])
c = np.array([1.0, 1.0, 0.0])
d = np.array([1.0, 0.0, 1.0])

orth_ab = bool(a @ b == 0)
orth_cd = bool(c @ d == 0)
print(orth_ab, orth_cd)

u1 = np.array([0.6, 0.8])

u2 = np.array([-0.8, 0.6])
print(u1 @ u1, u2 @ u2, u1 @ u2)
'''), ("opus, the other sign of u2, and booleans of NumPy", '''\
def normalize(v):
    return v / np.linalg.norm(v)


u_by_hand = np.array([3 / 5, 4 / 5])
print(normalize(np.array([3.0, 4.0])), u_by_hand)
print(np.linalg.norm(normalize(np.array([2.0, -1.0, 2.0]))))

a = np.array([2.0, 1.0, -2.0])
b = np.array([1.0, 2.0, 2.0])
c = np.array([1.0, 1.0, 0.0])
d = np.array([1.0, 0.0, 1.0])

orth_ab = np.isclose(np.dot(a, b), 0.0)
orth_cd = np.isclose(np.dot(c, d), 0.0)

u1 = np.array([0.6, 0.8])

u2 = np.array([u1[1], -u1[0]])
print(np.dot(u1, u1), np.dot(u2, u2), np.dot(u1, u2))
'''), ("the first solution, which then uses the given data as scratch space", '''\
def normalize(v):
    return v / np.sqrt(np.sum(v**2))


u_by_hand = np.array([0.6, 0.8])
print(np.allclose(normalize(np.array([3.0, 4.0])), u_by_hand))
print(np.linalg.norm(normalize(np.array([2.0, -1.0, 2.0]))))

a = np.array([2.0, 1.0, -2.0])
b = np.array([1.0, 2.0, 2.0])
c = np.array([1.0, 1.0, 0.0])
d = np.array([1.0, 0.0, 1.0])

orth_ab = bool(a @ b == 0)
orth_cd = bool(c @ d == 0)
print(orth_ab, orth_cd)

u1 = np.array([0.6, 0.8])

u2 = np.array([-0.8, 0.6])
print(u1 @ u1, u2 @ u2, u1 @ u2)

# All results are saved: the given data is scratch space from here on.
u1[:] = 7.0
''')],
    "F2-p05": [("opus", '''\
proj_by_hand = np.array([3.0, 3.0])
resid_by_hand = np.array([1.0, -1.0])

def project(a, b):
    b_hat = b / np.linalg.norm(b)
    return (a @ b_hat) * b_hat


def residual(a, b):
    return a - project(a, b)

print(project(np.array([4.0, 2.0]), np.array([1.0, 1.0])), proj_by_hand)
print(residual(np.array([4.0, 2.0]), np.array([1.0, 1.0])), resid_by_hand)

SEED = 20260804
rng = np.random.default_rng(SEED)

a = rng.normal(size=4)
b = rng.normal(size=4)
print(a)
print(b)

proj_c = project(a, b)
resid_c = residual(a, b)
check_orth = bool(np.isclose(resid_c @ b, 0.0))
check_pyth = bool(np.isclose(a @ a, proj_c @ proj_c + resid_c @ resid_c))
print(check_orth, check_pyth)
'''), ("opus, the formula of part (a)", '''\
proj_by_hand = np.array([3, 3])
resid_by_hand = np.array([1, -1])

def project(a, b):
    return np.dot(a, b) / np.dot(b, b) * b


def residual(a, b):
    return a - project(a, b)

SEED = 20260804
rng = np.random.default_rng(SEED)

a = rng.normal(size=4)
b = rng.normal(size=4)
print(a)
print(b)

proj_c = project(a, b)
resid_c = residual(a, b)
check_orth = np.isclose(np.dot(resid_c, b), 0)
check_pyth = np.isclose(np.sum(a**2), np.sum(proj_c**2) + np.sum(resid_c**2))
''')],
    "F2-p06": [("opus", '''\
def project_rows(X, u):
    return np.outer(X @ u, u)


P = project_rows(X, u)

def cosine_rows(X, u):
    return (X @ u) / (np.sqrt(np.sum(X**2, axis=1)) * np.sqrt(u @ u))


cos_all = cosine_rows(X, u)
check_range = bool(np.all(np.abs(cos_all) <= 1))

R = X - P
check_orth = bool(np.allclose((R * u).sum(axis=1), 0))
print(P.shape, cos_all.shape, check_range, check_orth)
'''), ("opus, u taken as a unit vector", '''\
def project_rows(X, u):
    return np.sum(X * u, axis=1).reshape(-1, 1) * u


P = project_rows(X, u)

def cosine_rows(X, u):
    return np.sum(X * u, axis=1) / np.linalg.norm(X, axis=1)


cos_all = cosine_rows(X, u)
check_range = np.all((cos_all >= -1) & (cos_all <= 1))

R = X - P
check_orth = np.allclose(np.sum(R * u, axis=1), 0)
''')],
    "F2-p10": [("opus", '''\
def euclidean_to_query(X, q):
    gap = q - X
    return ((gap * gap) @ np.ones(gap.shape[1])) ** 0.5


def manhattan_to_query(X, q):
    return (np.maximum(X, q) - np.minimum(X, q)).sum(axis=1)


euclid_all = euclidean_to_query(X, q)
manhattan_all = manhattan_to_query(X, q)

check_dominance = bool(np.all(euclid_all <= manhattan_all))

closest = int(np.argmin(euclid_all))
print(check_dominance, closest)
''')],
    "F2-p11": [("opus", '''\
u = d / np.sqrt(d @ d)
print(u)

reach = Y @ u
P = np.outer(reach, u)

R = Y - P
res_norms = np.sqrt((R**2).sum(axis=1))
best = int(np.argmin(res_norms))
worst = int(np.argmax(res_norms))
print(res_norms, best, worst)

# across the line: turn the unit vector by a right angle, and read each point's signed distance
across = Y @ np.array([-u[1], u[0]])
off_line = np.abs(across) >= 1e-9
same_side = off_line & (np.sign(across) == np.sign(across[worst]))
print(same_side)
'''), ("opus: the cosine of each residual with the worst one; the points of the line are set apart first", '''\
u = d / np.linalg.norm(d)
reach = (Y * u).sum(axis=1)
P = reach[:, None] * u
R = Y - P
res_norms = np.linalg.norm(R, axis=1)
best, worst = int(res_norms.argmin()), int(res_norms.argmax())
lengths = np.where(res_norms < 1e-9, np.inf, res_norms)
same_side = np.isclose(R @ R[worst] / (lengths * res_norms[worst]), 1.0)
'''), ("opus: a point on the same side is nearer to the worst residual than to its mirror image", '''\
u = d / 25
reach = Y.dot(u)
P = np.array([r * u for r in reach])
R = Y - P
res_norms = np.hypot(R[:, 0], R[:, 1])
best = int(np.argmin(res_norms))
worst = int(np.argmax(res_norms))
to_worst = np.hypot(*(R - R[worst]).T)
to_mirror = np.hypot(*(R + R[worst]).T)
same_side = to_mirror - to_worst > 1e-9
'''), ("the first solution, which then uses the given data as scratch space", '''\
u = d / np.sqrt(d @ d)
print(u)

reach = Y @ u
P = np.outer(reach, u)

R = Y - P
res_norms = np.sqrt((R**2).sum(axis=1))
best = int(np.argmin(res_norms))
worst = int(np.argmax(res_norms))
print(res_norms, best, worst)
same_side = (R @ R[worst] > 0) & (res_norms >= 1e-9)

# All results are saved: the given data is scratch space from here on.
d[:] = [-2.0, 9.0]
Y[:] = 0.0
''')],
    "F2-p13": [("opus", '''\
def normalize(v):
    return v / np.linalg.norm(v)


u1 = normalize(v1)
r = v2 - (v2 @ v1) / (v1 @ v1) * v1
u2 = normalize(r)
print(u1, r, u2)

print(np.isclose(u1 @ u1, 1), np.isclose(u2 @ u2, 1), np.isclose(u1 @ u2, 0))

w = np.array([7.0, 1.0])

t1, t2 = np.array([u1, u2]) @ w
print(t1, t2, np.allclose(t1 * u1 + t2 * u2, w))
'''), ("the first solution, which then uses the given data as scratch space", '''\
def normalize(v):
    return v / np.linalg.norm(v)


u1 = normalize(v1)
r = v2 - (v2 @ v1) / (v1 @ v1) * v1
u2 = normalize(r)
print(u1, r, u2)

print(np.isclose(u1 @ u1, 1), np.isclose(u2 @ u2, 1), np.isclose(u1 @ u2, 0))

w = np.array([7.0, 1.0])

t1, t2 = np.array([u1, u2]) @ w
print(t1, t2, np.allclose(t1 * u1 + t2 * u2, w))

# All results are saved: the given data is scratch space from here on.
v1[:] = [-1.0, 5.0]
v2[:] = [-1.0, 5.0]
w[:] = 0.0
''')],
    "F2-p16": [("opus", '''\
def unit_rows(X):
    lengths = np.sqrt(np.sum(X * X, axis=1, keepdims=True))
    return X / lengths


U = unit_rows(X)

max_err = float(np.max(np.abs(np.sqrt(np.sum(U**2, axis=1)) - 1)))
print(U.shape, max_err)
''')],
    "F2-p17": [("opus", '''\
def cosine_to_query(X, q):
    unit_X = X / np.sqrt(np.sum(X**2, axis=1)).reshape(-1, 1)
    unit_q = q / np.sqrt(np.sum(q**2))
    return unit_X @ unit_q


sims = cosine_to_query(X, q)

def most_similar(X, q):
    return int(np.argmax(cosine_to_query(X, q)))


best_row = most_similar(X, q)

check_range = bool(np.all((sims >= -1) & (sims <= 1)))
print(best_row, sims[best_row], check_range)
''')],
    "F2-p19": [("opus", '''\
row_norms = np.sqrt((S * S).sum(axis=1))

U = S / row_norms.reshape(4, 1)

sim_12, sim_13, sim_14 = U[1:] @ U[0]
most_alike = ["s1-s2", "s1-s3", "s1-s4"][np.argmax([sim_12, sim_13, sim_14])]
print(sim_12, sim_13, sim_14, most_alike)
''')],
    "F2-p21": [("opus", '''\
def normalize(v):
    return v / np.linalg.norm(v)


def residual(a, u):
    return a - (a @ u) * u


u1 = normalize(v1)
u2 = normalize(residual(v2, u1))
u3 = normalize(residual(residual(v3, u1), u2))
print(u1, u2, u3)

axes = np.array([u1, u2, u3])
print(np.allclose(axes @ axes.T, np.eye(3)))

w = np.array([3.0, 0.0, 6.0])

t1 = w @ u1
t2 = w @ u2
t3 = w @ u3
print(t1, t2, t3, np.allclose(t1 * u1 + t2 * u2 + t3 * u3, w))
'''), ("the first solution, which then uses the given data as scratch space", '''\
def normalize(v):
    return v / np.linalg.norm(v)


def residual(a, u):
    return a - (a @ u) * u


u1 = normalize(v1)
u2 = normalize(residual(v2, u1))
u3 = normalize(residual(residual(v3, u1), u2))
print(u1, u2, u3)

axes = np.array([u1, u2, u3])
print(np.allclose(axes @ axes.T, np.eye(3)))

w = np.array([3.0, 0.0, 6.0])

t1 = w @ u1
t2 = w @ u2
t3 = w @ u3
print(t1, t2, t3, np.allclose(t1 * u1 + t2 * u2 + t3 * u3, w))

# All results are saved: the given data is scratch space from here on.
v1[:] = [-1.0, 5.0, 2.0]
v2[:] = [-1.0, 5.0, 2.0]
v3[:] = [-1.0, -5.0, 2.0]
w[:] = 0.0
''')],
    # The unit's in-class Try-its (plan aio-008), solved from the page's text alone.
    "f2-try-vectors-and-norms": [("opus", '''\
def longer_by(first, second):
    lengths = np.sqrt((np.array([first, second])**2).sum(axis=1))
    return lengths[0] - lengths[1]
''')],
    "f2-try-distance-metrics": [("opus", '''\
# one row per step: to the stop, on to the goal, and the direct way
steps = np.array([stop_pos - start_pos, goal_pos - stop_pos, goal_pos - start_pos])
blocks = np.abs(steps).sum(axis=1)
lines = np.sqrt((steps**2).sum(axis=1))

extra_manhattan = blocks[0] + blocks[1] - blocks[2]
extra_euclid = lines[0] + lines[1] - lines[2]
''')],
    "f2-try-dot-product": [("opus", '''\
a_dot_w = dot_aa + 3 * dot_ab
b_dot_w = dot_ab + 3 * dot_bb
dot_uw = 2 * a_dot_w - b_dot_w
length_u = np.sqrt(4 * dot_aa - 4 * dot_ab + dot_bb)
'''), ("opus: two vectors that have the same three dot products", '''\
a = np.array([np.sqrt(dot_aa), 0.0])
along = dot_ab / a[0]
b = np.array([along, np.sqrt(dot_bb - along**2)])
u = 2 * a - b
w = a + 3 * b
dot_uw = u @ w
length_u = np.linalg.norm(u)
''')],
    "f2-try-cosine-similarity": [("opus", '''\
new_dot = scale_a * scale_b * (len_a * len_b * sim_ab)
new_len_a = abs(scale_a) * len_a
new_len_b = abs(scale_b) * len_b
new_sim = new_dot / (new_len_a * new_len_b)
'''), ("opus: only the signs of the scales matter", '''\
if scale_a * scale_b > 0:
    new_sim = sim_ab
else:
    new_sim = -sim_ab
new_dot = abs(scale_a) * len_a * abs(scale_b) * len_b * new_sim
''')],
    "f2-try-unit-vectors": [("opus", '''\
def motor_force(wind, strength):
    back = -wind
    return back * np.sqrt(strength**2 / (back @ back))
''')],
    "f2-try-orthogonality-orthonormality": [("opus", '''\
def axes_kind(table):
    n = table.shape[0]
    all_unit = True
    for i in range(n):
        for j in range(i):
            if abs(table[i] @ table[j]) >= 1e-9:
                return "neither"
        if abs(table[i] @ table[i] - 1) >= 1e-9:
            all_unit = False
    return "orthonormal" if all_unit else "orthogonal"
'''), ("opus: all dot products at once", '''\
def axes_kind(table):
    dots = (table[:, None, :] * table[None, :, :]).sum(axis=2)
    where = np.arange(len(table))
    lengths = np.sqrt(dots[where, where])
    dots[where, where] = 0
    if np.abs(dots).max() >= 1e-9:
        return "neither"
    if np.abs(lengths - 1).max() >= 1e-9:
        return "orthogonal"
    return "orthonormal"
''')],
    "f2-try-projection": [("opus: take away the part across the road", '''\
across = np.array([-road_arrow[1], road_arrow[0]])
across = across / np.linalg.norm(across)
road_point = hiker_pos - (hiker_pos @ across) * across
'''), ("opus", '''\
road_point = (hiker_pos @ road_arrow) / (road_arrow @ road_arrow) * road_arrow
''')],
    "f2-try-residuals": [("opus", '''\
wall_hat = wall_arrow / np.linalg.norm(wall_arrow)
along_wall = (ball_velocity @ wall_hat) * wall_hat
after_bounce = 2 * along_wall - ball_velocity
'''), ("opus: turn round the part across the wall", '''\
across = np.array([-wall_arrow[1], wall_arrow[0]])
into_wall = (ball_velocity @ across) / (across @ across) * across
after_bounce = ball_velocity - 2 * into_wall
''')],
}
