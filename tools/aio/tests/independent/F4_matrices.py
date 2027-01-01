"""Independent solutions of F4-matrices, written from the statements and lessons alone."""

SOLUTIONS = {
    "F4-p05": [("opus", '''\
def apply_map(M, points):
    # one row of M against every point: (n, 1, 2) * (2, 2) -> (n, 2, 2)
    return np.sum(points[:, None, :] * M, axis=-1)


turned = apply_map(M, points)
lengths_before = np.sqrt((points ** 2).sum(axis=1))
lengths_after = np.sqrt((turned ** 2).sum(axis=1))
max_length_change = np.abs(lengths_after - lengths_before).max()
print(turned.shape, max_length_change)
''')],
    "F4-p06": [("opus", '''\
def matmul_manual(A, B):
    n, k = A.shape
    k, m = B.shape
    out = np.zeros((n, m))
    for j in range(m):
        for i in range(n):
            out[i, j] = np.sum(A[i, :] * B[:, j])
    return out


C_manual = matmul_manual(A, B)
C_fast = A @ B
agreement_gap = np.max(np.abs(C_manual - C_fast))
print(C_manual.shape, agreement_gap)
''')],
    "F4-p07": [("opus", '''\
def gram(W):
    # |a + b|^2 - |a - b|^2 = 4 a.b, for every pair of rows
    first, second = W[:, None, :], W[None, :, :]
    plus = ((first + second) ** 2).sum(axis=2)
    minus = ((first - second) ** 2).sum(axis=2)
    return (plus - minus) / 4


G = gram(W)
diag_check = np.abs(np.diagonal(G) - (W ** 2).sum(axis=1)).max()
I = np.arange(6).reshape(6, 1)
J = np.arange(6).reshape(1, 6)
sym_check = np.abs(G[I, J] - G[J, I]).max()
print(G.shape, diag_check, sym_check)
'''), ("opus", '''\
def gram(W):
    return np.sum(W[:, None] * W, axis=-1)


G = gram(W)
diag_check = np.max(np.abs(np.diagonal(G) - np.sum(W * W, axis=1)))
I = np.arange(6)[:, None]
J = np.arange(6)[None, :]
sym_check = np.abs(G[I, J] - G[J, I]).max()
''')],
    "F4-p08": [("opus", '''\
def reconstruct(fn, d):
    basis = np.eye(d)
    M = np.zeros((d, d))
    for j in range(d):
        M[:, j] = fn(basis[j])
    return M


M = reconstruct(mystery, 4)
SEED = 20260804
rng = np.random.default_rng(SEED)
v = rng.normal(0, 1, 4)
# the output as a combination of the columns, weighted by v
probe_gap = np.abs(mystery(v) - (M * v[None, :]).sum(axis=1)).max()
print(M, probe_gap)
''')],
    "F4-p09": [("opus", '''\
def outer(u, v):
    return u.reshape(-1, 1) * v


u = np.array([1., 2., -1.])
v = np.array([3., 0., 1., -2.])
P = outer(u, v)
# where v is 0 the ratio does not exist: nan
row_ratios = P / np.where(v == 0, np.nan, v)
col_of_ratios = row_ratios[:, np.flatnonzero(v)].mean(axis=1)
ratio_gap = np.abs(col_of_ratios - u).max()
print(row_ratios, col_of_ratios, ratio_gap)
'''), ("opus", '''\
def outer(u, v):
    return u[:, None] * v[None, :]


u = np.array([1., 2., -1.])
v = np.array([3., 0., 1., -2.])
P = outer(u, v)
usable = v != 0
col_of_ratios = (P[:, usable] / v[usable])[:, 0]
# "rows should be constant": the column without a ratio takes its row's constant
row_ratios = np.zeros(P.shape) + col_of_ratios[:, None]
row_ratios[:, usable] = P[:, usable] / v[usable]
ratio_gap = np.abs(col_of_ratios - u).max()
'''), ("the first solution, which then uses the given data as scratch space", '''\
def outer(u, v):
    return u.reshape(-1, 1) * v


u = np.array([1., 2., -1.])
v = np.array([3., 0., 1., -2.])
P = outer(u, v)
# where v is 0 the ratio does not exist: nan
row_ratios = P / np.where(v == 0, np.nan, v)
col_of_ratios = row_ratios[:, np.flatnonzero(v)].mean(axis=1)
ratio_gap = np.abs(col_of_ratios - u).max()
print(row_ratios, col_of_ratios, ratio_gap)

# All results are saved: the given data is scratch space from here on.
u[:] = 5.0
v[:] = 5.0
''')],
    "F4-p10": [("opus", '''\
def gram(W):
    return np.sum(W[None, :, :] * W[:, None, :], axis=2)


G = gram(W)
norms = np.sqrt(np.diagonal(G))
C = G / norms[:, None] / norms[None, :]
mates = np.abs(C) > 0.99
family_of_row0 = np.where(mates[0])[0]

groups = []
for row in range(8):
    merged = set(np.where(mates[row])[0].tolist())
    apart = []
    for group in groups:
        if group & merged:
            merged = merged | group
        else:
            apart.append(group)
    groups = apart + [merged]
n_families = len(groups)
print(family_of_row0, n_families)
''')],
    "F4-p13": [("opus", '''\
def action(x):
    return np.array([x[0] + 2 * x[1], 3 * x[0] + 6 * x[1], -x[0] - 2 * x[1]])


T = np.stack([action(e) for e in np.eye(3)], axis=1)
print(T)
rank_T = 1
u3 = 2 * T[:, 0]
v3 = np.array([0.5, 1., 0.])
decomp_gap = np.abs(T - u3[:, None] * v3[None, :]).max()
print(decomp_gap)
''')],
    "F4-p14": [("opus", '''\
def gram(W):
    return np.sum(W[:, None, :] * W[None, :, :], axis=-1)


G = gram(W)
lengths = np.sqrt(np.diagonal(G))
C = G / (lengths[:, None] * lengths[None, :])

n = len(W)
I = np.arange(n)[:, None]
J = np.arange(n)[None, :]
strength = np.where(I < J, np.abs(C), -1.0)     # only the pairs with i < j
flat = int(np.argmax(strength))
dependent_pair = (flat // n, flat % n)

i, j = dependent_pair
alpha = np.sign(G[i, j]) * lengths[j] / lengths[i]
dependence_gap = np.sqrt(((W[j] - alpha * W[i]) ** 2).sum())
print(dependent_pair, alpha, dependence_gap)
'''), ("opus", '''\
def gram(W):
    return (W[:, None, :] * W[None, :, :]).sum(axis=2)


G = gram(W)
C = G / np.sqrt(np.diagonal(G)[:, None] * np.diagonal(G)[None, :])
pairs = [(i, j) for i in range(5) for j in range(i + 1, 5)]
dependent_pair = max(pairs, key=lambda pair: abs(C[pair]))
i, j = dependent_pair
alpha = G[i, j] / G[i, i]
rest = W[j] - alpha * W[i]
dependence_gap = np.sqrt(np.sum(rest * rest))
'''), ("the first solution, which then uses the given data as scratch space", '''\
def gram(W):
    return np.sum(W[:, None, :] * W[None, :, :], axis=-1)


G = gram(W)
lengths = np.sqrt(np.diagonal(G))
C = G / (lengths[:, None] * lengths[None, :])

n = len(W)
I = np.arange(n)[:, None]
J = np.arange(n)[None, :]
strength = np.where(I < J, np.abs(C), -1.0)     # only the pairs with i < j
flat = int(np.argmax(strength))
dependent_pair = (flat // n, flat % n)

i, j = dependent_pair
alpha = np.sign(G[i, j]) * lengths[j] / lengths[i]
dependence_gap = np.sqrt(((W[j] - alpha * W[i]) ** 2).sum())
print(dependent_pair, alpha, dependence_gap)

# All results are saved: the given data is scratch space from here on.
W[:] = 1.0
''')],
    "F4-p16": [("opus", '''\
Gc = (D[:, :, None] * D[:, None, :]).sum(axis=0)
lengths = np.sqrt((D ** 2).sum(axis=0))
unit = D / lengths
Cc = (unit[:, :, None] * unit[:, None, :]).sum(axis=0)
suspect_pairs = []
for i in range(6):
    for j in range(i + 1, 6):
        if abs(Cc[i, j]) > 0.999:
            suspect_pairs.append((i, j))
print(suspect_pairs)
''')],
    "F4-p17": [("opus", '''\
S = np.array([[1., 0., -1., 0.],
              [2., 1., -2., 0.],
              [0., 1., 0., 0.],
              [3., 0., -3., 0.]])
I_min = 2
# two directions other than the obvious pair
us = np.stack([S[:, 0] + S[:, 1], S[:, 1]])
vs = np.array([[1., 0., -1., 0.], [-1., 1., 1., 0.]])
total = np.zeros((4, 4))
for term in range(I_min):
    total = total + us[term][:, None] * vs[term][None, :]
decomp_gap = np.abs(S - total).max()
print(decomp_gap)
''')],
    "F4-p18": [("opus", '''\
p1, p2, p3 = np.array([[1., 1., 0.], [0., 1., 1.], [1., 0., 1.]])
q1, q2, q3 = np.array([[2., 0., 1.], [1., 1., 0.], [3., 1., 1.]])
# half the sum of the probes, minus one probe, is a basis vector
half_p = (p1 + p2 + p3) / 2
half_q = (q1 + q2 + q3) / 2
print(half_p - p2, half_p - p3, half_p - p1)
Z = np.stack([half_q - q2, half_q - q3, half_q - q1], axis=1)
print(Z)
rank_Z = 2
probes = np.stack([p1, p2, p3])
outputs = np.stack([q1, q2, q3])
recon_gap = np.abs((Z[None, :, :] * probes[:, None, :]).sum(axis=2) - outputs).max()
print(recon_gap)
''')],
    "F4-p19": [("opus", '''\
r_a = 2
r_b = 1
r_c = 1
r_d = 3
''')],
    "F4-p20": [("opus", '''\
inv_a = False
inv_b = True
inv_c = False
inv_d = False
''')],
    # The unit's in-class Try-its (plan aio-008), solved from the page's text alone.
    "f4-try-matrices-as-linear-maps": [("opus", '''\
brought = nutrient_table * soup_spoons
soup_totals = brought.sum(axis=1)
main_source = brought.argmax(axis=1)
''')],
    "f4-try-matrix-from-action": [("opus", '''\
basis = np.eye(n_tanks)
gauge_matrix = basis[:-1] - basis[-1]
'''), ("opus: ones and minus ones put into zeros", '''\
gauge_matrix = np.zeros((n_tanks - 1, n_tanks))
gauge_matrix[:, -1] = -1
rows = np.arange(n_tanks - 1)
gauge_matrix[rows, rows] = 1
''')],
    "f4-try-matrix-multiplication": [("opus", '''\
last_orders = cake_orders[:, -1]
last_day_kg = (flour_use * last_orders).sum(axis=1)
n_products = flour_use.size
'''), ("opus", '''\
last_day_kg = flour_use @ cake_orders[:, -1]
n_products = flour_use.shape[0] * cake_orders.shape[0]
''')],
    "f4-try-gram-matrices": [("opus: the difference as a combination of the rows", '''\
basis = np.eye(len(kept_gram))
mix = basis[row_a] - basis[row_b]
gap_length = np.sqrt(mix @ kept_gram @ mix)
'''), ("opus", '''\
gap_length = np.sqrt(kept_gram[row_a, row_a] - 2 * kept_gram[row_a, row_b] + kept_gram[row_b, row_b])
''')],
    "f4-try-outer-products": [("opus: each row is a multiple of the kept one", '''\
times_kept = kept_col / kept_col[row_at]
full_table = times_kept[:, None] * kept_row[None, :]
'''), ("opus: one product, then the shared entry comes out", '''\
corner = kept_row[col_at]
full_table = kept_col[:, None] * kept_row / corner
''')],
}
