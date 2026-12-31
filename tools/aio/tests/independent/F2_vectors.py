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
''')],
    "F2-p12": [("opus", '''\
start, end = np.array([2, 3]), np.array([7, 9])
s1_euclid = np.linalg.norm(end - start)
s1_manhattan = np.abs(end - start).sum()
scenario_1 = "manhattan"

scenario_2 = "euclidean"

h1, h2 = np.array([6, 2, 4]), np.array([12, 4, 8])
s3_euclid = np.linalg.norm(h1 - h2)
s3_cosine = h1 @ h2 / (np.linalg.norm(h1) * np.linalg.norm(h2))
scenario_3 = "cosine"
print(s1_euclid, s1_manhattan, s3_euclid, s3_cosine)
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
    "F2-p20": [("opus", '''\
s1_error = np.linalg.norm(np.array([6, 8]) - np.array([3, 4]))
scenario_1 = "euclidean"

s2_work = np.sum(np.abs(np.array([8, 7, 7]) - np.array([10, 4, 7])))
scenario_2 = "manhattan"

m1, m2 = np.array([300, 150, 50]), np.array([60, 30, 10])
s3_cosine = (m1 @ m2) / (np.linalg.norm(m1) * np.linalg.norm(m2))
s3_euclid = np.linalg.norm(m1 - m2)
scenario_3 = "cosine"
print(s1_error, s2_work, s3_cosine, s3_euclid)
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
''')],
}
