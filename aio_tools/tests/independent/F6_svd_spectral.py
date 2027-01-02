"""Independent solutions of F6-svd-spectral, written from the statements and lessons alone."""

SOLUTIONS = {
    "F6-p07": [("opus", '''\
raw_vals, raw_vecs = np.linalg.eig(M)
order = np.argsort(-raw_vals.real)
vals_desc = raw_vals.real[order]
vecs_desc = raw_vecs.real[:, order]
resid_max = np.max(np.abs(M @ vecs_desc - vals_desc * vecs_desc))
quad_max = max(abs((5 - lam) * (6 - lam) - 2 * 1) for lam in vals_desc)
'''), ("the first solution, which then uses the given data as scratch space", '''\
raw_vals, raw_vecs = np.linalg.eig(M)
order = np.argsort(-raw_vals.real)
vals_desc = raw_vals.real[order]
vecs_desc = raw_vecs.real[:, order]
resid_max = np.max(np.abs(M @ vecs_desc - vals_desc * vecs_desc))
quad_max = max(abs((5 - lam) * (6 - lam) - 2 * 1) for lam in vals_desc)

# All results are saved: the given data is scratch space from here on.
M -= np.identity(2)
''')],
    "F6-p08": [("opus", '''\
def frob(A):
    return np.sqrt((A * A).sum())


frob_val = frob(A)
check_gap = abs(frob_val - np.linalg.norm(A))
scale_gap = abs(frob(-3 * A) - 3 * frob_val)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def frob(A):
    return np.sqrt((A * A).sum())


frob_val = frob(A)
check_gap = abs(frob_val - np.linalg.norm(A))
scale_gap = abs(frob(-3 * A) - 3 * frob_val)

# All results are saved: the given data is scratch space from here on.
A *= 2.0
''')],
    "F6-p09": [("opus", '''\
lam, Q = np.linalg.eigh(S)
vals_desc = lam[::-1]
vecs_desc = Q[:, ::-1]
orth_gap = np.abs(vecs_desc.T @ vecs_desc - np.eye(6)).max()
recon_gap = np.abs(vecs_desc @ np.diag(vals_desc) @ vecs_desc.T - S).max()

total = np.zeros((6, 6))
for value, q in zip(vals_desc, vecs_desc.T):
    total += value * np.outer(q, q)
sum_gap = np.abs(total - S).max()
'''), ("the first solution, which then uses the given data as scratch space", '''\
lam, Q = np.linalg.eigh(S)
vals_desc = lam[::-1]
vecs_desc = Q[:, ::-1]
orth_gap = np.abs(vecs_desc.T @ vecs_desc - np.eye(6)).max()
recon_gap = np.abs(vecs_desc @ np.diag(vals_desc) @ vecs_desc.T - S).max()

total = np.zeros((6, 6))
for value, q in zip(vals_desc, vecs_desc.T):
    total += value * np.outer(q, q)
sum_gap = np.abs(total - S).max()

# All results are saved: the given data is scratch space from here on.
S[:] = 0.0
''')],
    "F6-p10": [("opus", '''\
U, s, Vt = np.linalg.svd(W, full_matrices=False)
shapes = (U.shape, s.shape, Vt.shape)
recon_gap = np.abs((U * s) @ Vt - W).max()
u_gap = np.abs(U.T @ U - np.eye(4)).max()
v_gap = np.abs(Vt @ Vt.T - np.eye(4)).max()
desc_ok = all(a >= b for a, b in zip(s.tolist(), s.tolist()[1:]))
nonneg_ok = bool(s.min() >= 0)
'''), ("the first solution, which then uses the given data as scratch space", '''\
U, s, Vt = np.linalg.svd(W, full_matrices=False)
shapes = (U.shape, s.shape, Vt.shape)
recon_gap = np.abs((U * s) @ Vt - W).max()
u_gap = np.abs(U.T @ U - np.eye(4)).max()
v_gap = np.abs(Vt @ Vt.T - np.eye(4)).max()
desc_ok = all(a >= b for a, b in zip(s.tolist(), s.tolist()[1:]))
nonneg_ok = bool(s.min() >= 0)

# All results are saved: the given data is scratch space from here on.
W[:] = 0.0
''')],
    "F6-p11": [("opus", '''\
lam_asc, _ = np.linalg.eigh(S)
lam_desc = lam_asc[::-1]
s = np.linalg.svd(W, compute_uv=False)
bridge_gap = np.max(np.abs(lam_desc[:3] - s ** 2))
tail_max = np.max(np.abs(lam_desc[3:]))
''')],
    "F6-p12": [("opus", '''\
def truncate(U, s, Vt, r):
    return (U[:, :r] * s[:r]) @ Vt[:r]


U, s, Vt = np.linalg.svd(W, full_matrices=False)
errs_direct = np.array([np.linalg.norm(W - truncate(U, s, Vt, r)) for r in range(6)])
errs_formula = np.zeros(6)
errs_formula[:5] = np.sqrt(np.cumsum(s[::-1] ** 2)[::-1])
identity_gap = np.abs(errs_direct - errs_formula).max()
err_r2 = errs_direct[2]
''')],
    "F6-p13": [("opus", '''\
U_thin, s_thin, Vt_thin = np.linalg.svd(W, full_matrices=False)
U_full, s_full, Vt_full = np.linalg.svd(W)
shapes_thin = (U_thin.shape, s_thin.shape, Vt_thin.shape)
shapes_full = (U_full.shape, s_full.shape, Vt_full.shape)

lam_pad = np.pad(s_full ** 2, (0, 4))
pad_gap = np.abs((U_full * lam_pad) @ U_full.T - S).max()

lam_asc, Q_asc = np.linalg.eigh(S)
lam_desc, Q = lam_asc[::-1], Q_asc[:, ::-1]
val_gap = np.abs(lam_desc - lam_pad).max()

Q2, U2 = Q[:, :2], U_full[:, :2]
proj_gap = np.abs(Q2 @ Q2.T - U2 @ U2.T).max()
''')],
    "F6-p14": [("opus", '''\
def signfix(Q):
    fixed = Q.copy()
    for j in range(Q.shape[1]):
        column = Q[:, j]
        if column[np.argmax(np.abs(column))] < 0:
            fixed[:, j] = -column
    return fixed


vals_h, vecs_h = np.linalg.eigh(S)
vals_h, vecs_h = vals_h[::-1], vecs_h[:, ::-1]

vals_e, vecs_e = np.linalg.eig(S)
vals_e, vecs_e = np.real(vals_e), np.real(vecs_e)
order = np.argsort(vals_e)[::-1]
vals_e, vecs_e = vals_e[order], vecs_e[:, order]

val_gap = np.abs(vals_e - vals_h).max()
target_gap = np.abs(vals_h - target).max()
raw_gap = np.abs(vecs_e - vecs_h).max()
fixed_gap = np.abs(signfix(vecs_e) - signfix(vecs_h)).max()
resid_h = np.abs(S @ vecs_h - vecs_h * vals_h).max()
resid_e = np.abs(S @ vecs_e - vecs_e * vals_e).max()
resid_max = max(resid_h, resid_e)
'''), ("the first solution, which then uses the given data as scratch space", '''\
def signfix(Q):
    fixed = Q.copy()
    for j in range(Q.shape[1]):
        column = Q[:, j]
        if column[np.argmax(np.abs(column))] < 0:
            fixed[:, j] = -column
    return fixed


vals_h, vecs_h = np.linalg.eigh(S)
vals_h, vecs_h = vals_h[::-1], vecs_h[:, ::-1]

vals_e, vecs_e = np.linalg.eig(S)
vals_e, vecs_e = np.real(vals_e), np.real(vecs_e)
order = np.argsort(vals_e)[::-1]
vals_e, vecs_e = vals_e[order], vecs_e[:, order]

val_gap = np.abs(vals_e - vals_h).max()
target_gap = np.abs(vals_h - target).max()
raw_gap = np.abs(vecs_e - vecs_h).max()
fixed_gap = np.abs(signfix(vecs_e) - signfix(vecs_h)).max()
resid_h = np.abs(S @ vecs_h - vecs_h * vals_h).max()
resid_e = np.abs(S @ vecs_e - vecs_e * vals_e).max()
resid_max = max(resid_h, resid_e)

# All results are saved: the given data is scratch space from here on.
A[:] = 0.0
target[:] = 0.0
S[:] = 0.0
''')],
    "F6-p17": [("opus", '''\
lam_asc, Q_asc = np.linalg.eigh(S)
lam_desc = lam_asc[::-1]
vecs_desc = Q_asc[:, ::-1]
n_nonzero = int(np.count_nonzero(np.abs(lam_desc) > 1e-10))

# (b)
recon_gap = np.abs(vecs_desc @ np.diag(lam_desc) @ vecs_desc.T - S).max()

# (c)
frac = lam_desc / np.sum(lam_desc)
frac_top = frac[0]

# (d)
assert frac.sum() >= 0.90
running = 0.0
k90 = 0
while running < 0.90:
    running += frac[k90]
    k90 += 1

# (e)
content_gap = abs(lam_desc.sum() - (W ** 2).sum())
'''), ("the first solution, which then uses the given data as scratch space", '''\
lam_asc, Q_asc = np.linalg.eigh(S)
lam_desc = lam_asc[::-1]
vecs_desc = Q_asc[:, ::-1]
n_nonzero = int(np.count_nonzero(np.abs(lam_desc) > 1e-10))

# (b)
recon_gap = np.abs(vecs_desc @ np.diag(lam_desc) @ vecs_desc.T - S).max()

# (c)
frac = lam_desc / np.sum(lam_desc)
frac_top = frac[0]

# (d)
assert frac.sum() >= 0.90
running = 0.0
k90 = 0
while running < 0.90:
    running += frac[k90]
    k90 += 1

# (e)
content_gap = abs(lam_desc.sum() - (W ** 2).sum())

# All results are saved: the given data is scratch space from here on.
W[:] = 0.0
S[:] = 0.0
''')],
    "F6-p18": [("opus", '''\
U, s, Vt = np.linalg.svd(W, full_matrices=False)
desc_ok = bool((s[:-1] >= s[1:]).all())

# (b)
size = np.linalg.norm(W)
rel = np.array([np.sqrt(np.sum(s[r:] ** 2)) for r in range(13)]) / size
W3 = U[:, :3] @ np.diag(s[:3]) @ Vt[:3]
cross_gap = abs(rel[3] - np.linalg.norm(W - W3) / size)

# (c)
good = [r for r in range(13) if rel[r] <= 0.10]
assert good
r_star = good[0]

# (d)
floats_full = W.size
floats_rstar = r_star * (sum(W.shape) + 1)
floats_saved = floats_full - floats_rstar

# (e)
plt.plot(range(13), rel, marker="o")
plt.axhline(0.10, linestyle="--", color="gray")
plt.xlabel("rank r")
plt.ylabel("relative Frobenius error")
plt.grid(True)
plt.show()
''')],
    "F6-p19": [("opus", '''\
def sigma(A):
    return np.linalg.svd(A, compute_uv=False)


scale_gap = np.abs(sigma(2 * W) - 2 * sigma(W)).max()
claim1 = bool(scale_gap < 1e-10)
transpose_gap = np.abs(sigma(W.T) - sigma(W)).max()
claim2 = bool(transpose_gap < 1e-10)
desc_ok = bool(np.all(np.diff(sigma(W)) <= 0))
claim3 = not desc_ok
min_sigma = sigma(W).min()
claim4 = bool(min_sigma < 0)
print((W < 0).sum(), "negative entries, smallest singular value", min_sigma)
''')],
    "F6-p21": [("opus", '''\
lam, vecs = np.linalg.eigh(W.T @ W)
lam, V = lam[::-1], vecs[:, ::-1]
sig = np.sqrt(np.maximum(lam, 0))
U = W @ V / sig
recon_gap = np.abs(U @ np.diag(sig) @ V.T - W).max()
u_orth_gap = np.abs(U.T @ U - np.eye(4)).max()
desc_ok = bool(np.all(sig[1:] <= sig[:-1]))
fro_gap = abs(np.sum(sig ** 2) - np.sum(W ** 2))
'''), ("the first solution, which then uses the given data as scratch space", '''\
lam, vecs = np.linalg.eigh(W.T @ W)
lam, V = lam[::-1], vecs[:, ::-1]
sig = np.sqrt(np.maximum(lam, 0))
U = W @ V / sig
recon_gap = np.abs(U @ np.diag(sig) @ V.T - W).max()
u_orth_gap = np.abs(U.T @ U - np.eye(4)).max()
desc_ok = bool(np.all(sig[1:] <= sig[:-1]))
fro_gap = abs(np.sum(sig ** 2) - np.sum(W ** 2))

# All results are saved: the given data is scratch space from here on.
W[:] = 0.0
''')],
    "F6-p22": [("opus", '''\
def power_iterate(S, x0, iters):
    x = x0
    for _ in range(iters):
        y = S @ x
        x = y / np.sqrt((y**2).sum())
    return x


def energy(q):
    return q @ (S @ q)


q_top = power_iterate(S, x0, 200)
lam_est = energy(q_top)
resid_max = np.abs(S @ q_top - lam_est * q_top).max()
est_short = energy(power_iterate(S, x0, 5))
print(lam_est, est_short)
''')],
    "F6-p23": [("opus", '''\
rank_a = 2
frob_a = 3 * np.sqrt(10)
top_stretch = 9
sig_scale = 27
sig_d = np.array([5, 2, 1])
len_s = 3
''')],
    "F6-p24": [("opus", '''\
vals_a = np.array([4, -1])
e_a = np.array([-2, 0])
lam_b = -2
vals_c = np.array([3, 3, 3])
n_real_eigvecs = 0
''')],
    "F6-p25": [("opus", '''\
# The nine rows of W live in 4-D, so S has rank at most 4.
predicted_zero_count = W.shape[0] - W.shape[1]

S = (W[:, None, :] * W[None, :, :]).sum(axis=2)
symmetry_ok = bool((S == S.T).all())

# (b)
assert symmetry_ok
lam_asc, Q_asc = np.linalg.eigh(S)
lam_desc = lam_asc[::-1]
Q_desc = Q_asc[:, ::-1]
S_reconstructed = Q_desc @ np.diag(lam_desc) @ Q_desc.T
reconstruction_gap = np.sqrt(((S_reconstructed - S) ** 2).sum())

# (c)
assert np.isclose(reconstruction_gap, 0.0, atol=1e-9, rtol=0)
observed_zero_count = int(np.isclose(lam_desc, 0, atol=1e-9, rtol=0).sum())
rank_from_spectrum = len(lam_desc) - observed_zero_count

# (d)
assert observed_zero_count >= predicted_zero_count
sigma = np.linalg.svd(W, compute_uv=False)
bridge_gap = np.abs(lam_desc[:4] - sigma ** 2).max()
zero_block_energy = (lam_desc[rank_from_spectrum:] ** 2).sum()

# (e)
assert np.isclose(bridge_gap, 0.0, atol=1e-9, rtol=0)
assert np.isclose(zero_block_energy, 0.0, atol=1e-9, rtol=0)
spectrum_for_tail = np.where(np.isclose(lam_desc, 0, atol=1e-9, rtol=0), 0.0, lam_desc)
tail_sq = np.cumsum(spectrum_for_tail[::-1] ** 2)
# tail_sq[k] adds the k + 1 smallest squares; rank r leaves out the 9 - r smallest
rel_err2 = tail_sq[[7, 6, 5, 4]] / tail_sq[-1]
rank3_rel_err2 = rel_err2[2]
rank4_rel_err2 = rel_err2[3]
rank4_buys_nothing = bool(np.isclose(rank3_rel_err2, rank4_rel_err2, atol=1e-12, rtol=0))
assert np.isclose(rank3_rel_err2, 0, atol=1e-12, rtol=0)
assert np.isclose(rank4_rel_err2, 0, atol=1e-12, rtol=0)
''')],
    # The unit's in-class Try-its (plan aio-011), solved from the page's text alone.
    "f6-try-eigenvalues-eigenvectors": [("opus: another row gives the eigenvalue", '''\
other_row = 0 if lost_row != 0 else 1
out = worn_matrix @ kept_vec
its_eigenvalue = out[other_row] / kept_vec[other_row]
lost_entry = (its_eigenvalue * kept_vec[lost_row] - out[lost_row]) / kept_vec[lost_col]
'''), ("opus: all good rows together", '''\
good = np.arange(len(kept_vec)) != lost_row
its_eigenvalue = np.mean((worn_matrix[good] @ kept_vec) / kept_vec[good])
missing = its_eigenvalue * kept_vec - worn_matrix @ kept_vec
lost_entry = missing.sum() / kept_vec[lost_col]
''')],
    "f6-try-spectral-decomposition": [("opus", '''\
vals, vecs = np.linalg.eigh(full_run)
small_run = vecs @ np.diag(vals ** (1 / n_small)) @ vecs.T
'''), ("opus: a sum of atoms, the stretch by logarithms", '''\
vals, vecs = np.linalg.eigh(full_run)
small_run = np.zeros(full_run.shape)
for k in range(len(vals)):
    q = vecs[:, k]
    small_run = small_run + np.exp(np.log(vals[k]) / n_small) * np.outer(q, q)
''')],
    "f6-try-svd": [("opus", '''\
stretched = kept_s * (kept_vt @ new_input)
out_length = np.sqrt((stretched ** 2).sum())
'''), ("opus: the matrix without U, and the norm call", '''\
half_matrix = np.diag(kept_s) @ kept_vt
out_length = np.linalg.norm(half_matrix @ new_input)
'''), ("opus: the energy of the input", '''\
gram = kept_vt.T @ np.diag(kept_s ** 2) @ kept_vt
out_length = np.sqrt(new_input @ gram @ new_input)
''')],
    "f6-try-singular-values": [("opus", '''\
lengths = np.sqrt((perp_cols ** 2).sum(axis=0))
col_sigma = np.sort(lengths)[::-1]
col_rank = int((col_sigma > 0).sum())
'''), ("opus: the diagonal of the Gram matrix, with a tolerance", '''\
squares = np.diag(perp_cols.T @ perp_cols)
col_sigma = np.sqrt(-np.sort(-squares))
col_rank = int(np.sum(col_sigma > 1e-10))
''')],
    "f6-try-frobenius-norm": [("opus", '''\
after = tile_norms.copy()
after[tile_at] = abs(tile_factor) * after[tile_at]
whole_norm = np.sqrt((tile_norms ** 2).sum())
norm_after = np.sqrt((after ** 2).sum())
'''), ("opus: only the change, and the norm call", '''\
whole_norm = np.linalg.norm(tile_norms)
change = (tile_factor ** 2 - 1) * tile_norms[tile_at] ** 2
norm_after = np.sqrt(whole_norm ** 2 + change)
''')],
    "f6-try-low-rank-approximation": [("opus", '''\
vals, vecs = np.linalg.eigh(sym_table)
keep = np.argsort(np.abs(vals))[::-1][:keep_rank]
best_copy = vecs[:, keep] @ np.diag(vals[keep]) @ vecs[:, keep].T
'''), ("opus: take the small atoms away", '''\
vals, vecs = np.linalg.eigh(sym_table)
best_copy = sym_table.copy()
for k in np.argsort(np.abs(vals))[:-keep_rank]:
    best_copy = best_copy - vals[k] * np.outer(vecs[:, k], vecs[:, k])
'''), ("opus: the axes of the squared matrix", '''\
axes = np.linalg.eigh(sym_table @ sym_table)[1][:, -keep_rank:]
best_copy = axes @ axes.T @ sym_table
''')],
}
