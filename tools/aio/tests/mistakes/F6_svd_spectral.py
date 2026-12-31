"""Mistakes that students make in F6; read by `cases-check`, never run.

Counts, chosen ranks, shapes and truth values of Sets B and C are checklist lines (design 019 D5), so no
part can see a mistake in them, and none is listed here:

- p10, p13: the thin and the full form confused (the later lines then stop); p10, p18, p19, p21: an order test
  the wrong way round.
- p14: `raw_gap` taken after the sign fix.
- p17: the zero eigenvalues counted, or `k90` one too small.
- p18: `r_star` one too large, and the three storage counts.
- p25: the nonzero eigenvalues counted, or the rank read from the shape of `W`.
"""

MISTAKES = {
    "F6-p07": [
        ("the values are left in ascending order", "np.argsort(vals_raw)[::-1]", "np.argsort(vals_raw)"),
        ("the pairs keep the order in which eig returns them", "np.argsort(vals_raw)[::-1]", "np.arange(2)"),
        ("the eigenvectors are read from the rows", "vecs_raw[:, order]", "vecs_raw.T[:, order]"),
        ("the residual scales the rows, not the columns", "M @ vecs_desc - vecs_desc * vals_desc",
         "M @ vecs_desc - vals_desc[:, None] * vecs_desc"),
        ("the off-diagonal product is left out of the quadratic", "(6 - vals_desc) - 2)", "(6 - vals_desc))"),
    ],
    "F6-p08": [
        ("the root is missing", "np.sqrt((A * A).sum())", "(A * A).sum()"),
        ("absolute values are summed, not squares", "np.sqrt((A * A).sum())", "np.abs(A).sum()"),
        ("the mean replaces the sum", "(A * A).sum()", "(A * A).mean()"),
        ("the scaling law keeps the sign", "- 3 * frob_val", "- -3 * frob_val"),
    ],
    "F6-p09": [
        ("the values keep eigh's ascending order", "vals_asc[::-1]", "vals_asc"),
        ("the columns are not reordered with the values", "vecs_asc[:, ::-1]", "vecs_asc"),
        ("the rows are reversed, not the columns", "vecs_asc[:, ::-1]", "vecs_asc[::-1]"),
        ("the reconstruction leaves out the transpose", "np.diag(vals_desc) @ vecs_desc.T", "np.diag(vals_desc) @ vecs_desc"),
        ("the atoms use the rows of Q", "atoms.sum(axis=2)", "atoms.sum(axis=0)"),
    ],
    "F6-p10": [
        ("Vt is transposed once too often", "U @ np.diag(s) @ Vt - W", "U @ np.diag(s) @ Vt.T - W"),
        ("the rows of the thin U are tested, not its columns", "U.T @ U - np.eye(4)", "U @ U.T - np.eye(7)"),
    ],
    "F6-p11": [
        ("the values keep eigh's ascending order", "lam_asc[::-1]", "lam_asc"),
        ("the singular values are not squared", "s**2", "s"),
        ("the squares are given as singular values", "compute_uv=False)", "compute_uv=False) ** 2"),
    ],
    "F6-p12": [
        ("one atom too many is kept", "U[:, :r] @ np.diag(s[:r]) @ Vt[:r, :]",
         "U[:, :r + 1] @ np.diag(s[:r + 1]) @ Vt[:r + 1, :]"),
        ("the columns of Vt are cut, not its rows", "Vt[:r, :]", "Vt.T[:r, :]"),
        ("the tail sum is not squared", "np.sqrt((s[r:]**2).sum())", "np.sqrt(s[r:].sum())"),
        ("the kept values are summed, not the tail", "(s[r:]**2)", "(s[:r]**2)"),
        ("the error is read one rank too early", "errs_direct[2]", "errs_direct[1]"),
    ],
    "F6-p13": [
        ("the singular values are not squared", "s_full**2", "s_full"),
        ("the zeros go in front", "[s_full**2, np.zeros(4)]", "[np.zeros(4), s_full**2]"),
        ("the values keep eigh's ascending order", "lam_asc[::-1]", "lam_asc"),
        ("the bottom columns make the projector", "Q_asc[:, ::-1]", "Q_asc"),
    ],
    "F6-p14": [
        ("the first entry sets the sign", "np.abs(Q).argmax(axis=0)", "0"),
        ("the largest entry is found without its absolute value", "np.abs(Q).argmax(axis=0)", "Q.argmax(axis=0)"),
        ("the rows are fixed, not the columns", "Q * signs", "Q * signs[:, None]"),
        ("eig's order is trusted", "np.argsort(vals_raw)[::-1]", "np.arange(5)"),
        ("only one route is sign-fixed", "signfix(vecs_e) - signfix(vecs_h)", "signfix(vecs_e) - vecs_h"),
    ],
    "F6-p17": [
        ("the values keep eigh's ascending order", "lam_asc[::-1]", "lam_asc"),
        ("the columns are not reordered with the values", "vecs_asc[:, ::-1]", "vecs_asc"),
        ("the shares are of the squares", "lam_desc / lam_desc.sum()", "lam_desc**2 / (lam_desc**2).sum()"),
        ("the values are divided by the largest one", "lam_desc / lam_desc.sum()", "lam_desc / lam_desc.max()"),
        ("the entries of W are not squared", "(W * W).sum()", "np.abs(W).sum()"),
    ],
    "F6-p18": [
        ("the root is missing", "np.sqrt((s[r:]**2).sum())", "(s[r:]**2).sum()"),
        ("the error is not divided by the norm of W", "np.sqrt((s[r:]**2).sum()) / fro", "np.sqrt((s[r:]**2).sum())"),
        ("the tail starts one value too late", "(s[r:]**2)", "(s[r + 1:]**2)"),
        ("the direct error is not divided by the norm of W", "np.linalg.norm(W - W3) / fro", "np.linalg.norm(W - W3)"),
    ],
    "F6-p19": [
        ("the largest singular value is reported", "min_sigma = s.min()", "min_sigma = s.max()"),
        ("the smallest entry of W is reported", "min_sigma = s.min()", "min_sigma = W.min()"),
        ("the smallest eigenvalue of the Gram matrix is reported", "min_sigma = s.min()", "min_sigma = (s**2).min()"),
    ],
    "F6-p21": [
        ("the root is missing", "np.sqrt(np.maximum(lam, 0))", "np.maximum(lam, 0)"),
        ("the columns are not reordered with the values", "V_asc[:, ::-1]", "V_asc"),
        ("the columns of U are not divided", "(W @ V) / sig", "W @ V"),
        ("the singular values are not squared in the check", "(sig**2).sum()", "sig.sum()"),
    ],
    "F6-p22": [
        ("the iterate is divided by its largest entry", "np.sqrt((y**2).sum())", "np.abs(y).max()"),
        ("the iterate is never renormalized by the root", "np.sqrt((y**2).sum())", "(y**2).sum()"),
        ("the loop always starts from x0", "y = S @ x", "y = S @ x0"),
        ("the length of S q is not the energy", "lam_est = q_top @ (S @ q_top)", "lam_est = (S @ q_top).sum()"),
        ("one iteration too many", "power_iterate(S, x0, 5)", "power_iterate(S, x0, 6)"),
    ],
    "F6-p23": [
        ("the zeros are counted in the rank", "rank_a = 2", "rank_a = 4"),
        ("the singular values are added, not their squares", "np.sqrt(9**2 + 3**2)", "9 + 3"),
        ("the scale is squared", "sig_scale = 27", "sig_scale = 81"),
        ("the sign of the diagonal is kept", "np.array([5., 2., 1.])", "np.array([5., 1., -2.])"),
        ("the longer side is counted", "len_s = 3", "len_s = 7"),
    ],
    "F6-p24": [
        ("ascending order", "np.array([4., -1.])", "np.array([-1., 4.])"),
        ("the eigenvector of the other eigenvalue", "np.array([1., 0.])", "np.array([0., 1.])"),
        ("the sign is lost", "lam_b = -2", "lam_b = 2"),
        ("the entries of one row are given", "np.array([3., 3., 3.])", "np.array([3., 0., 0.])"),
        ("two eigen-directions are expected", "n_real_eigvecs = 0", "n_real_eigvecs = 2"),
    ],
    "F6-p25": [
        ("the columns are multiplied, not the rows", "(W[:, None, :] * W[None, :, :]).sum(axis=2)",
         "(W[:, :, None] * W[:, None, :]).sum(axis=0)"),
        ("the Gram matrix of an entrywise absolute product", "(W[:, None, :] * W[None, :, :])",
         "np.abs(W[:, None, :] * W[None, :, :])"),
        ("the columns are not reordered with the values", "Q_asc[:, ::-1]", "Q_asc"),
        ("the singular values are not squared", "lam_desc[:4] - sigma**2", "lam_desc[:4] - sigma"),
        ("the zero block starts one value too early", "lam_desc[rank_from_spectrum:]**2",
         "lam_desc[rank_from_spectrum - 1:]**2"),
        ("the numerical zeros are kept", "0.0, lam_desc\n)", "lam_desc, lam_desc\n)"),
        ("the spectrum is not squared", "(spectrum_for_tail**2)[::-1]", "spectrum_for_tail[::-1]"),
        ("the errors start at rank 0", "tail_sq[1:5]", "tail_sq[0:4]"),
    ],
}
