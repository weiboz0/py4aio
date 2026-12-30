"""Pilot items for the end-to-end test of `case_program`, in CPython and under Pyodide.

Standard library only, so the browser check of the runner can load it as it is. The parts come from
`parity-audit.yaml`; this file holds only trial inputs, wrong answers and half-finished ones. They
are test data, not the books' published cases.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

F1 = "units/01-F1-scientific-python/practice/"
C1 = "units/06-C1-ml-fundamentals/practice/"
C4 = "units/09-C4-classical-ml-practice/practice/"
F6 = "units/12-F6-svd-spectral/practice/"


@dataclass(frozen=True)
class Item:
    path: str  # the statement, relative to aio-ml
    sets: list[dict[str, str]]  # for each substituted set: input or argument -> source
    # (what is wrong, text in the right answer, its replacement, the parts that must then fail)
    wrong: list[tuple[str, str, str, set[int]]]
    # the starter, partly filled in: (text in the starter, its replacement), then the parts done
    filled: list[tuple[str, str]]
    done: set[int]
    as_lists: list[str] = field(default_factory=list)  # answers that may as well be lists


MARKER = "# YOUR CODE HERE"

ITEMS = {
    "F1-p01": Item(
        F1 + "p01.ipynb",
        [{"temps": "5 + (np.arange(7 * 24).reshape(7, 24) * 11) % 17"},
         {"temps": "12 + (np.arange(168).reshape(7, 24) * 5) % 11"}],
        [("the wrong day", "tuesday = temps[1]", "tuesday = temps[2]", {3}),
         ("a strict cutoff", "temps >= 18", "temps > 18", {6, 7, 8}),
         ("typed-in numbers", "noon = temps[:, 12]", "noon = np.full(7, 12)", {4})],
        [(MARKER, "hours = np.arange(24)")], {0},
        ["hours", "markers", "blank", "tuesday", "noon", "weekend_mornings", "warm_mask",
         "warm_values", "mwf", "picked"]),
    "F1-p03": Item(
        F1 + "p03.ipynb",
        [{"a": "np.array([1.0, 6.0, 2.5, 8.0])", "b": "np.array([0.5, 4.0, 9.0])",
          "weights": "np.array([2.5, 0.75, 4.0, 1.5, 8.0, 3.0])"},
         {"a": "np.array([3.0, 0.0, 5.0, 11.0])", "b": "np.array([7.0, 2.0, 1.5])",
          "weights": "np.array([1.0, 5.5, 2.25, 0.5, 2.0, 7.0])"}],
        [("no absolute value", "np.abs(a[:, None] - b[None, :])", "a[:, None] - b[None, :]", {0}),
         ("the full weight is charged", "2.0 * (weights - 2.0))", "2.0 * weights)", {1})],
        [(MARKER, "gaps = np.abs(np.subtract.outer(a, b))")], {0},
        ["gaps", "costs"]),
    "F1-p13": Item(
        F1 + "p13.ipynb",
        [{"seats": f"np.pad((np.random.default_rng({seed}).random((12, 16)) < 0.4).astype(int), 1)"}
         for seed in (1, 2, 3)],
        [("the seat counts itself", "return (padded[0:12, 0:16]",
          "return (padded[1:13, 1:17] + padded[0:12, 0:16]", {1}),
         ("padded one row too far", "padded[1:13, 1:17] = grid", "padded[2:14, 1:17] = grid", {0})],
        [(MARKER, "padded = np.pad(grid, 1)")], {0}),
    "F1-p21": Item(
        F1 + "p21.ipynb",
        [{"readings": "np.random.default_rng(3).normal(size=60)", "limits": "np.linspace(-1, 1, 6)"},
         {"readings": "np.array([0.0, 2.0, 4.0, 4.0, 1.0])", "limits": "np.array([0.0, 1.0, 4.0])"}],
        [("the right edge is lost", "counts[-1] += (values == edges[-1]).sum()", "counts[-1] += 0", {0}),
         ("left edges", "(edges[:-1] + edges[1:]) / 2", "edges[:-1]", {3})],
        [(MARKER, "def hist_counts(values, edges):\n    return np.histogram(values, edges)[0]")], {0}),
    "C1-p03": Item(
        C1 + "p03.ipynb",
        [{"data_rng": f"np.random.default_rng({seed})"} for seed in (11, 12)],
        [("tested on the training rows", "accuracy(y_test,  memorizer_predict(X_train, y_train, X_test))",
          "accuracy(y_train, memorizer_predict(X_train, y_train, X_train))", {1}),
         ("the largest candidate", "    return best_t", "    return candidates[-1]", {2, 3, 4})],
        [(MARKER + " (memorizer)", "mem_train_acc = 1.0")], {0}),
    "C1-p10": Item(
        C1 + "p10.ipynb",
        [{"labels": "np.array([1, 0, 1, 1, 0, 1])", "calls": "np.array([1, 1, 0, 1, 1, 1])"},
         {"labels": "np.array([0, 0, 1, 1, 1, 0, 0])", "calls": "np.array([0, 1, 1, 0, 0, 0, 1])"}],
        [("NumPy integers", "TP = int(np.sum((y_true == 1) & (y_pred == 1)))",
          "TP = np.sum((y_true == 1) & (y_pred == 1))", {0}),
         ("precision and recall swapped", "return float(precision), float(recall)",
          "return float(recall), float(precision)", {1})],
        [(MARKER, ("def confusion_counts(y, p):\n    return tuple(int(((y == a) & (p == b)).sum())"
                   "\n                 for a, b in ((1, 1), (0, 1), (1, 0), (0, 0)))"))], {0}),
    "C4-p07": Item(
        C4 + "p07.ipynb",
        [{"X_tr": f"np.random.default_rng({seed}).normal(size=(15, 2))",
          "y_tr": f"np.random.default_rng({seed + 50}).integers(0, 2, 15)",
          "X_q": f"np.random.default_rng({seed + 90}).normal(size=(12, 2))", "k": k}
         for seed, k in ((1, "3"), (2, "5"), (3, "1"))],
        [("the farthest neighbors", "np.argsort(distances, axis=1)[:, :k]",
          "np.argsort(-distances, axis=1)[:, :k]", {0}),
         ("a sum over rows", "d2 = ((X_train[None, :, :] - X_query[:, None, :]) ** 2).sum(axis=2)",
          "d2 = ((X_train[None, :, :] - X_query[:, None, :]) ** 2)[:, :, 0]", {1})],
        [("d2 = ... ", "d2 = ((X_query[:, None] - X_train) ** 2).sum(axis=-1) ")], {1}),
    "C4-p09": Item(
        C4 + "p09.ipynb",
        [{"SEED": "7"}, {"SEED": "21"}],
        [("fitted on every row", "pipe.fit(X_tr, y_tr)", "pipe.fit(X, y)", {3}),
         ("not stratified", "random_state=SEED, stratify=y", "random_state=SEED", {0, 1, 3}),
         ("three neighbors", '("knn", KNeighborsClassifier(n_neighbors=5))',
          '("knn", KNeighborsClassifier(n_neighbors=3))', {2})],
        [("X_tr, X_te, y_tr, y_te = ... ",
          ("X_tr, X_te, y_tr, y_te = train_test_split("
           "X, y, test_size=0.25, random_state=SEED, stratify=y) "))], {0, 1}),
    "C4-p14": Item(
        C4 + "p14.ipynb",
        [{"SEED": "3"}, {"SEED": "14"}],
        [("statistics from every row", "mu = X_tr.mean(axis=0)", "mu = X.mean(axis=0)", {5, 6}),
         ("a sample deviation", "sd = X_tr.std(axis=0)", "sd = X_tr.std(axis=0, ddof=1)", {5, 6}),
         ("the first rows are the test rows", "X_te, y_te = X[perm[70:]], y[perm[70:]]",
          "X_te, y_te = X[perm[:20]], y[perm[:20]]", {3, 4, 6})],
        [("X = ...", 'beans = pd.read_csv("data/beans.csv")\nX = beans[FEATURES]')], {0}),
    "F6-p22": Item(
        F6 + "p22.ipynb",
        [{"SEED": "2"}, {"SEED": "5"}],
        [("never normalized to one", "x = y / np.sqrt((y**2).sum())", "x = y / np.abs(y).max()",
          {0, 1, 2, 3, 4}),
         ("one step short", "q_short = power_iterate(S, x0, 5)", "q_short = power_iterate(S, x0, 4)",
          {4})],
        [("    # YOUR CODE HERE (banned: np.linalg.*)\n    ...",
          ("    for _ in range(iters):\n        x0 = S @ x0\n        x0 = x0 / np.sqrt(x0 @ x0)\n"
           "    return x0"))], {0}),
    "F6-p25": Item(
        F6 + "p25.ipynb",
        [{"W_basis": f"np.random.default_rng({seed}).integers(-5, 6, size=(9, 3))"} for seed in (4, 9)],
        [("columns against columns", "(W[:, None, :] * W[None, :, :]).sum(axis=2)",
          "(W[:, None, :] * W[None, :, :]).max(axis=2)",
          {0, 2, 4, 9, 11, 12, 13, 14, 15, 16}),
         ("ascending", "lam_desc = lam_asc[::-1]", "lam_desc = lam_asc",
          {4, 6, 7, 9, 10, 11, 12, 13, 14, 15}),
         ("singular values not squared", "sigma = np.linalg.svd(W, compute_uv=False)",
          "sigma = np.linalg.svd(W, compute_uv=False) ** 2", {8, 9})],
        [("S = ... ", "S = W @ W.T "), ("symmetry_ok = ... ", "symmetry_ok = bool((S == S.T).all()) ")],
        {0, 1}),
}


def code_cells(path: Path) -> list[str]:
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    return ["".join(cell["source"]) for cell in cells if cell["cell_type"] == "code"]


def cases(cp: Any, item: Item, row: dict[str, Any], split: Any) -> list[dict[str, Any]]:
    """The item's cases in their JSON form, from its audit row."""
    flags = ("strict", "raises")
    parts = [answer for answer in row["answers"] if answer["place"] == "part"]
    chosen = {under: [{"index": index, "observe": part["observe"],
                       **{flag: part[flag] for flag in flags if flag in part}}
                      for index, part in enumerate(parts) if part["under"] == under]
              for under in ("printed", "substituted")}
    found = [{"set": 1, "parts": chosen["printed"]}] if chosen["printed"] else []
    printed = cp.input_sources(split.given, split.editor, row.get("vary", []))
    for number, values in enumerate(item.sets, 2):
        case: dict[str, Any] = {"set": number, "parts": chosen["substituted"]}
        if row["form"] == "program":
            case["replace"] = [{"target": name, "expected": printed[name], "source": source}
                               for name, source in values.items()]
        else:
            case["arguments"] = [{"target": name, "source": source} for name, source in values.items()]
        found.append(case)
    return found
