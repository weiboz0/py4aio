"""Mistakes that students make in F2; read by `cases-check`, never run."""

MISTAKES = {
    "F2-p01": [
        ("the square root is forgotten", "return np.sqrt(np.sum(v**2))", "return np.sum(v**2)"),
        ("the entries are added without squaring", "return np.sqrt(np.sum(v**2))", "return np.sqrt(np.abs(np.sum(v)))"),
        ("the absolute values are added", "return np.sqrt(np.sum(v**2))", "return np.sum(np.abs(v))"),
        ("the minus sign counts against the square", "norm_v1_by_hand = 3.0", "norm_v1_by_hand = 1.0"),
        ("the entries are added, not squared", "norm_v2_by_hand = 10.0", "norm_v2_by_hand = 14.0"),
    ],
    "F2-p02": [
        ("the two rulers change places by hand", "euclid_pq_by_hand = 5.0", "euclid_pq_by_hand = 7.0"),
        ("the square root is forgotten", "return np.sqrt(np.sum((a - b) ** 2))", "return np.sum((a - b) ** 2)"),
        ("the absolute value is taken after the sum", "return np.sum(np.abs(a - b))", "return np.abs(np.sum(a - b))"),
        ("the distance is measured from the origin, not from `q`", "diffs = points - q", "diffs = points"),
        ("the absolute value is taken after the sum, for all points", "np.sum(np.abs(diffs), axis=1)",
         "np.abs(np.sum(diffs, axis=1))"),
        ("the farthest point is taken", "int(np.argmin(euclid_all))", "int(np.argmax(euclid_all))"),
        ("the Euclidean winner is reported for both rulers", "int(np.argmin(manhattan_all))", "int(np.argmin(euclid_all))"),
    ],
    "F2-p03": [
        ("a sign is lost in the third dot product", 'dot_3, angle_3 = -5.0, "obtuse"', 'dot_3, angle_3 = 1.0, "acute"'),
        ("a zero dot product is read as an acute angle", 'dot_1, angle_1 = 0.0, "right"', 'dot_1, angle_1 = 0.0, "acute"'),
        ("the norms are not divided out", "return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b))", "return a @ b"),
        ("the norms are added, not multiplied", "(np.linalg.norm(a) * np.linalg.norm(b))",
         "(np.linalg.norm(a) + np.linalg.norm(b))"),
        ("only one norm is divided out", "(np.linalg.norm(a) * np.linalg.norm(b))", "np.linalg.norm(a)"),
        ("the wrong pair is compared", "sim_23 = cosine_similarity(s2, s3)", "sim_23 = cosine_similarity(s2, s1)"),
    ],
    "F2-p04": [
        ("the squared norm divides", "return v / np.linalg.norm(v)", "return v / np.sum(v**2)"),
        ("the largest entry divides", "return v / np.linalg.norm(v)", "return v / np.max(np.abs(v))"),
        ("the sum of the entries divides, by hand", "u_by_hand = np.array([0.6, 0.8])", "u_by_hand = np.array([3 / 7, 4 / 7])"),
        ("the entries are swapped and no sign is flipped", "u2 = np.array([-0.8, 0.6])", "u2 = np.array([0.8, 0.6])"),
        ("the orthogonal vector is not a unit vector", "u2 = np.array([-0.8, 0.6])", "u2 = np.array([-4.0, 3.0])"),
        ("a dot product of 1 is taken for orthogonal", "np.isclose(c @ d, 0.0,", "np.isclose(c @ d, 1.0,"),
    ],
    "F2-p05": [
        ("the direction is not normalized", "return (a @ b) / (b @ b) * b", "return (a @ b) * b"),
        ("the norm divides once, not twice", "return (a @ b) / (b @ b) * b", "return (a @ b) / np.sqrt(b @ b) * b"),
        ("the projection goes onto the wrong vector", "return (a @ b) / (b @ b) * b", "return (a @ b) / (a @ a) * a"),
        ("the residual is taken the wrong way round", "return a - project(a, b)", "return project(a, b) - a"),
        ("the residual by hand is taken the wrong way round", "resid_by_hand = np.array([1.0, -1.0])",
         "resid_by_hand = np.array([-1.0, 1.0])"),
    ],
}
