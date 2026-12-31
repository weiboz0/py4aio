"""Mistakes that students make in F4; read by `cases-check`, never run."""

MISTAKES = {
    "F4-p05": [
        ("the matrix is turned over: its columns act as rows", "(M[None, :, :] * points[:, None, :]).sum(axis=2)",
         "(M[None, :, :] * points[:, :, None]).sum(axis=1)"),
        ("the square root of the lengths is forgotten", "lengths_after = np.sqrt((turned * turned).sum(axis=1))",
         "lengths_after = (turned * turned).sum(axis=1)"),
        ("lengths of the columns, not of the points", "np.sqrt((points * points).sum(axis=1))",
         "np.sqrt((points * points).sum(axis=0))"),
    ],
    "F4-p06": [
        ("the products are averaged, not summed", "np.sum(A[i, :] * B[:, j])", "np.mean(A[i, :] * B[:, j])"),
        ("the empty matrix holds whole numbers, so every entry is cut off", "dtype=np.result_type(A, B)", "dtype=int"),
        ("the loops stop one short", "for j in range(B.shape[1]):\n            C[i, j] = np.sum(A[i, :] * B[:, j])",
         "C[i, -1] = 0.0\n        for j in range(B.shape[1] - 1):\n            C[i, j] = np.sum(A[i, :] * B[:, j])"),
        ("the fast product is taken entry by entry", "C_fast = A @ B", "C_fast = A[:, :1] * B[:1, :]"),
    ],
    "F4-p07": [
        ("the products are averaged, not summed", ".sum(axis=2)", ".mean(axis=2)"),
        ("the diagonal is compared with the lengths, not their squares", "(W * W).sum(axis=1)",
         "np.sqrt((W * W).sum(axis=1))"),
        ("both grids are rows", "np.arange(6).reshape(6, 1)", "np.arange(6).reshape(1, 6)"),
        ("the grid is compared with its diagonal", "G[J, I]", "G[J, J]"),
    ],
    "F4-p08": [
        ("the answers are stacked as rows, not columns", "np.stack(columns, axis=1)", "np.stack(columns, axis=0)"),
        ("the product runs down the columns", "(M * v[None, :]).sum(axis=1)", "(M * v[None, :]).sum(axis=0)"),
        ("the probes are twos, not ones", "basis = np.eye(d)", "basis = 2 * np.eye(d)"),
    ],
    "F4-p09": [
        ("rows and columns change places", "u[:, None] * v[None, :]", "u[None, :] * v[:, None]"),
        ("the first column of the product stands for the constants", "col_of_ratios = row_ratios[:, 0]",
         "col_of_ratios = P[:, 0]"),
        ("the rows are multiplied, not divided", "np.divide(P, v[None, :]", "np.multiply(P, v[None, :]"),
    ],
    "F4-p10": [
        ("divided by the squared lengths", "lengths = np.sqrt(np.diagonal(G))", "lengths = np.diagonal(G)"),
        ("divided by one of the two lengths only", "G / (lengths[:, None] * lengths[None, :])",
         "G / lengths[:, None]"),
        ("the products are averaged, not summed", ".sum(axis=2)", ".mean(axis=2)"),
    ],
    "F4-p13": [
        ("the coefficients are read into columns, not rows",
         "np.array([[1., 2., 0.], [3., 6., 0.], [-1., -2., 0.]])",
         "np.array([[1., 3., -1.], [2., 6., -2.], [0., 0., 0.]])"),
        ("the two factors change places", "u3 = np.array([1., 3., -1.])\nv3 = np.array([1., 2., 0.])",
         "u3 = np.array([1., 2., 0.])\nv3 = np.array([1., 3., -1.])"),
        ("a sign is lost in the left factor", "u3 = np.array([1., 3., -1.])", "u3 = np.array([1., 3., 1.])"),
        ("the gap adds errors that cancel", "np.abs(T - outer_T).max()", "(T + outer_T).max()"),
    ],
    "F4-p14": [
        ("the pair is reversed", "np.where(I < J,", "np.where(I > J,"),
        ("the sign of the cosine is not dropped, so the opposite rows are missed", "np.abs(C), -np.inf", "C, -np.inf"),
        ("the cosine stands for the scalar", "alpha = G[i, j] / G[i, i]", "alpha = C[i, j]"),
        ("the scalar is upside down", "G[i, j] / G[i, i]", "G[i, j] / G[j, j]"),
        ("the ratio of lengths, without the sign", "G[i, j] / G[i, i]", "lengths[j] / lengths[i]"),
    ],
    "F4-p16": [
        ("the products are averaged over time", "D[:, None, :]).sum(axis=0)", "D[:, None, :]).mean(axis=0)"),
        ("the channel means are taken off first", "Gc = (D[:, :, None] * D[:, None, :]).sum(axis=0)",
         "E = D - D.mean(axis=0)\nGc = (E[:, :, None] * E[:, None, :]).sum(axis=0)"),
        ("divided by the squared lengths", "np.sqrt(np.diagonal(Gc))", "np.diagonal(Gc)"),
    ],
    "F4-p17": [
        ("one outer product per nonzero column, so three rows",
         "us = np.array([[1., 2., 0., 3.], [0., 1., 1., 0.]])\nvs = np.array([[1., 0., -1., 0.], [0., 1., 0., 0.]])",
         "us = np.array([[1., 2., 0., 3.], [0., 1., 1., 0.], [-1., -2., 0., -3.]])\n"
         "vs = np.array([[1., 0., 0., 0.], [0., 1., 0., 0.], [0., 0., 1., 0.]])"),
        ("one outer product per row of the matrix",
         "us = np.array([[1., 2., 0., 3.], [0., 1., 1., 0.]])\nvs = np.array([[1., 0., -1., 0.], [0., 1., 0., 0.]])",
         "us = np.eye(4)\nvs = S"),
        ("the second output loses its last term", "[2., 1., -2., 0.]", "[2., 0., -2., 0.]"),
        ("the terms of the second piece are left out", "pieces.sum(axis=0)", "pieces[0]"),
    ],
    "F4-p18": [
        ("the columns are laid down as rows", "np.column_stack((z_e0, z_e1, z_e2))", "np.stack((z_e0, z_e1, z_e2))"),
        ("the outputs are taken for the columns", "np.column_stack((z_e0, z_e1, z_e2))", "np.column_stack((q1, q2, q3))"),
        ("a half is forgotten", "(q1 - q2 + q3) / 2", "(q1 - q2 + q3)"),
    ],
    "F4-p19": [
        ("three vectors are counted as three directions", "r_a = 2", "r_a = 3"),
        ("a multiple with the other sign is counted as new", "r_b = 1", "r_b = 2"),
        ("the last vector is taken for a combination", "r_d = 3", "r_d = 2"),
    ],
    "F4-p20": [
        ("proportional rows are missed", "inv_a = False", "inv_a = True"),
        ("a zero entry is taken for a lost direction", "inv_b = True", "inv_b = False"),
        ("a square product is taken to be invertible", "inv_d = False", "inv_d = True"),
    ],
}
