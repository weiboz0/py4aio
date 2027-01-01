"""Every weight table that C2 calls fitted is a fit (plan aio-016, phase A).

The tests read data, seed and table from the published notebooks and from `cases.yaml`, and fit
again. The objective is mean squared error plus strength times the penalty: the sum of the absolute
weights (L1) or of their squares (L2). The bias is never penalized. Each place has its own rule for
it: held at 1, or fitted. p15 and p16 print no training data: p15 is a named exception, and the
totals of p16 must meet the equation that two ridge fits of the same data obey.
"""

from __future__ import annotations

import ast
import importlib.util
import itertools
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml
from conftest import ROOT

from tools.aio.books import unit_dir

UNIT = unit_dir(ROOT / "aio-ml", "C2-linear-models")
CASES = yaml.safe_load((UNIT / "cases.yaml").read_text(encoding="utf-8"))["items"]
SETS = [(item, number) for item in ("C2-p10", "C2-p14") for number in range(len(CASES[item]["sets"]))]
P10, P14 = "practice/p10.ipynb", "practice/p14.ipynb"
LESSON_1 = "lessons/01-linear-regression-and-mse.ipynb"
LESSON_3 = "lessons/03-regularization-and-sparsity.ipynb"

# The digits after the point that each place prints. They are named here because the written
# numbers drop zeros at the end.
DIGITS = {P10: 2, P14: 3, "lesson 03, Section 6": 2, "lesson 03, Section 1": 4, "lesson 01": 6}
SLACK = 1e-9  # only for floating point: half a unit is 0.5e-6 at the finest


# --- reading the published files ------------------------------------------------------------------


def _cells(notebook: str, kind: str) -> list[str]:
    cells = json.loads((UNIT / notebook).read_text(encoding="utf-8"))["cells"]
    return ["".join(cell["source"]) for cell in cells if cell["cell_type"] == kind]


def _text(notebook: str) -> str:
    return " ".join("\n".join(_cells(notebook, "markdown")).split())


def _defined(node: ast.stmt) -> set[str]:
    if isinstance(node, ast.FunctionDef):
        return {node.name}
    targets = node.targets if isinstance(node, ast.Assign) else []
    return {name.id for target in targets for name in ast.walk(target) if isinstance(name, ast.Name)}


def _given(notebook: str, *names: str, **changes: str) -> dict[str, Any]:
    """The values of the cells that define `names`; prints and plots are left out.

    `changes` puts another expression in the place of an assigned one, as the sets do.
    """
    trees = [ast.parse(source) for source in _cells(notebook, "code")]
    wanted = []
    for name in names:
        found = [i for i, tree in enumerate(trees) if any(name in _defined(n) for n in tree.body)]
        assert len(found) == 1, f"{notebook}: {name} is defined in {len(found)} cells"
        wanted += found
    space: dict[str, Any] = {"np": np}
    left = dict(changes)
    for index in sorted(set(wanted)):
        body = [node for node in trees[index].body if _defined(node)]
        for node in body:
            for name in _defined(node) & left.keys():
                node.value = ast.parse(left.pop(name), mode="eval").body
        exec(compile(ast.Module(body, []), notebook, "exec"), space)  # noqa: S102
    assert not left, f"{notebook}: nothing to change for {sorted(left)}"
    return space


# --- the fit --------------------------------------------------------------------------------------


def _fit(X: np.ndarray, y: np.ndarray, lam: float, penalty: str, bias: float | None
         ) -> tuple[np.ndarray, float]:
    """The exact minimizer. `bias` is the held value; None fits it, without penalty."""
    x_mean, y_mean = (X.mean(axis=0), y.mean()) if bias is None else (np.zeros(X.shape[1]), bias)
    A, t = X - x_mean, y - y_mean
    n, d = A.shape
    gram, pull = A.T @ A / n, A.T @ t / n
    assert np.linalg.matrix_rank(A) == d  # so there is one minimizer
    if penalty == "L2":
        w = np.linalg.solve(gram + lam * np.eye(d), pull)
    else:
        w = _lasso(gram, pull, lam)
    b = float(y_mean - x_mean @ w)
    _assert_optimal(X, y, w, b, lam, penalty, bias)
    return w, b


def _lasso(gram: np.ndarray, pull: np.ndarray, lam: float) -> np.ndarray:
    """Solve for every support and every choice of signs; the one that fits itself is the answer."""
    d = len(pull)
    for size in range(d + 1):
        for support in map(list, itertools.combinations(range(d), size)):
            signs = np.array(list(itertools.product((-1.0, 1.0), repeat=size))).reshape(2**size, size)
            rows = np.linalg.solve(
                gram[np.ix_(support, support)], (pull[support] - lam * signs / 2).T).T
            for row, sign in zip(rows, signs, strict=True):
                w = np.zeros(d)
                w[support] = row
                slopes = np.delete(2 * (gram @ w - pull), support)
                if np.all(np.sign(row) == sign) and np.all(np.abs(slopes) <= lam + 1e-12):
                    return w
    raise AssertionError("no support meets the optimality conditions")


def _assert_optimal(X: np.ndarray, y: np.ndarray, w: np.ndarray, b: float, lam: float,
                    penalty: str, bias: float | None) -> None:
    """The conditions of a minimum, from the data alone; the objective is convex, so they suffice."""
    residuals = X @ w + b - y
    slopes = 2 * residuals @ X / len(y)
    if bias is None:
        assert abs(residuals.mean()) < 1e-10
    else:
        assert b == bias
    if penalty == "L2":
        assert np.max(np.abs(slopes + 2 * lam * w)) < 1e-10
    else:
        on = w != 0
        assert np.all(np.abs(slopes[on] + lam * np.sign(w[on])) < 1e-10)
        assert np.all(np.abs(slopes[~on]) <= lam + 1e-10)


def _mse(X: np.ndarray, y: np.ndarray, W: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.mean((W @ X.T + b[:, None] - y) ** 2, axis=1)


# --- one printed table ----------------------------------------------------------------------------


@dataclass
class Table:
    X: np.ndarray  # the training rows
    y: np.ndarray
    lams: np.ndarray
    W: np.ndarray
    b: np.ndarray
    penalty: str
    bias: float | None
    digits: int
    X_held: np.ndarray | None = None
    y_held: np.ndarray | None = None

    def fits(self) -> tuple[np.ndarray, np.ndarray]:
        pairs = [_fit(self.X, self.y, lam, self.penalty, self.bias) for lam in self.lams]
        return np.array([w for w, _ in pairs]), np.array([b for _, b in pairs])

    def wrong_rows(self) -> list[int]:
        """The rows with an entry that is not the rounded fit, or with a zero that is none."""
        W_fit, b_fit = self.fits()
        assert self.W.shape == W_fit.shape and self.b.shape == b_fit.shape
        printed = np.column_stack([self.W, self.b])
        fitted = np.column_stack([W_fit, b_fit])
        bad = np.abs(printed - fitted) > 0.5 * 10.0**-self.digits + SLACK
        bad |= np.abs(printed - np.round(printed, self.digits)) > 1e-12  # more digits than named
        bad |= (printed == 0) & (fitted != 0)
        return np.flatnonzero(bad.any(axis=1)).tolist()


def _p10(space: dict[str, Any], name: str) -> Table:
    b = np.full(len(space["lams"]), space["b"])
    assert space["b"] == 1.0
    return Table(space["X"], space["y"], space["lams"], space[name], b,
                 {"W_l1": "L1", "W_l2": "L2"}[name], 1.0, DIGITS[P10])


def _p14(space: dict[str, Any]) -> Table:
    return Table(space["X_train"], space["y_train"], space["lams"], space["W"], space["b_path"],
                 "L1", None, DIGITS[P14], space["X_test"], space["y_test"])


def _tables(item: str, space: dict[str, Any]) -> list[Table]:
    return [_p10(space, "W_l1"), _p10(space, "W_l2")] if item == "C2-p10" else [_p14(space)]


def _item(item: str, *, solution: bool = False, **changes: str) -> dict[str, Any]:
    notebook = {"C2-p10": P10, "C2-p14": P14}[item]
    if solution:
        notebook = notebook.replace(".ipynb", "_solution.ipynb")
    return _given(notebook, "X", **changes)


def _section_6() -> dict[str, Any]:
    return _given(LESSON_3, "SEED", "X6", "predict", "path_mse")


def _section_6_table(space: dict[str, Any], name: str) -> Table:
    assert space["b_path"] == 1.0
    return Table(space["X6_tr"], space["y6_tr"], space["lams"], space[name],
                 np.full(len(space["lams"]), space["b_path"]), {"W_l1": "L1", "W_l2": "L2"}[name],
                 1.0, DIGITS["lesson 03, Section 6"], space["X6_te"], space["y6_te"])


# --- what the tables lead to ----------------------------------------------------------------------


def _results(item: str, space: dict[str, Any]) -> dict[str, Any]:
    """The answers of the item, computed here from its rounded tables."""
    tables = _tables(item, space)
    if item == "C2-p10":
        l1, l2 = tables
        zeros = np.count_nonzero(l1.W == 0, axis=1)
        return {
            "zeros_l1": zeros, "zeros_l2": np.count_nonzero(l2.W == 0, axis=1),
            "mse_l1": _mse(l1.X, l1.y, l1.W, l1.b), "mse_l2": _mse(l2.X, l2.y, l2.W, l2.b),
            "first_all_zero_lam": float(l1.lams[zeros == l1.W.shape[1]].min()),
        }
    (path,) = tables
    held = _mse(path.X_held, path.y_held, path.W, path.b)
    best = int(np.argmin(held))
    return {
        "mse_train": _mse(path.X, path.y, path.W, path.b), "mse_test": held,
        "zeros_per_row": np.count_nonzero(path.W == 0, axis=1), "best_idx": best,
        "best_lam": float(path.lams[best]), "kept_features": np.flatnonzero(path.W[best]),
    }


def _assert_results_of_the_fit(table: Table) -> None:
    """The rounded table tells the same story as the fit that it was rounded from."""
    W_fit, b_fit = table.fits()
    assert np.array_equal(table.W == 0, W_fit == 0)
    half = 0.5 * 10.0**-table.digits + SLACK
    scored = [(table.X, table.y)]
    if table.X_held is not None:
        scored.append((table.X_held, table.y_held))
    for X, y in scored:
        printed, fitted = _mse(X, y, table.W, table.b), _mse(X, y, W_fit, b_fit)
        shift = half * (np.abs(X).sum(axis=1) + 1)  # the most that rounding moves a prediction
        errors = np.abs(W_fit @ X.T + b_fit[:, None] - y)
        assert np.all(np.abs(printed - fitted) <= np.mean(2 * errors * shift + shift**2, axis=1))
    # the last pair of `scored` chooses the row
    assert np.argmin(printed) == np.argmin(fitted)
    # a stronger penalty never fits the training rows better
    assert np.all(np.diff(_mse(table.X, table.y, W_fit, b_fit)) >= -1e-12)


def _assert_p14_dips(results: dict[str, Any], lams: np.ndarray) -> None:
    """Question (d) speaks of a dip at an intermediate strength."""
    assert 0 < results["best_idx"] < len(lams) - 1
    assert np.count_nonzero(results["mse_test"] == results["mse_test"].min()) == 1


# --- practice p10 and p14 -------------------------------------------------------------------------


@pytest.mark.parametrize("item", ["C2-p10", "C2-p14"])
@pytest.mark.parametrize("solution", [False, True], ids=["statement", "solution"])
def test_printed_tables_are_fits(item: str, solution: bool) -> None:
    for table in _tables(item, _item(item, solution=solution)):
        assert table.wrong_rows() == [], table.penalty
        _assert_results_of_the_fit(table)


@pytest.mark.parametrize("item", ["C2-p10", "C2-p14"])
def test_solution_has_the_data_and_tables_of_its_statement(item: str) -> None:
    statement, solution = _item(item), _item(item, solution=True)
    given = {"C2-p10": ("SEED", "X", "y", "b", "lams", "W_l1", "W_l2"),
             "C2-p14": ("SEED", "X_train", "y_train", "X_test", "y_test", "lams", "W", "b_path")}
    for name in given[item]:
        assert np.array_equal(statement[name], solution[name]), name


@pytest.mark.parametrize("item", ["C2-p10", "C2-p14"])
def test_solution_asserts_hold_for_the_statement(item: str) -> None:
    space = _item(item)
    results = _results(item, space)
    notebook = {"C2-p10": P10, "C2-p14": P14}[item].replace(".ipynb", "_solution.ipynb")
    (checks,) = [cell for cell in _cells(notebook, "code") if cell.startswith("# Checks")]
    for name in results:
        assert re.search(rf"\b{name}\b", checks.split("\n", 1)[1]), f"{name} has no assert"
    exec(compile(checks, notebook, "exec"), {"np": np, **results})  # noqa: S102
    if item == "C2-p14":
        _assert_p14_dips(results, space["lams"])


@pytest.mark.parametrize(("item", "number"), SETS, ids=[f"{i}-{n + 1}" for i, n in SETS])
def test_sets_are_fits_with_results_of_their_own(item: str, number: int) -> None:
    chosen = CASES[item]["sets"][number]
    space = _item(item, **chosen)
    for table in _tables(item, space):
        assert table.wrong_rows() == [], table.penalty
        _assert_results_of_the_fit(table)
    results = _results(item, space)  # p10: fails if no L1 row is all zero
    if item == "C2-p14":
        _assert_p14_dips(results, space["lams"])


# --- the lessons ----------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["W_l1", "W_l2"])
def test_lesson_3_section_6_tables_are_fits(name: str) -> None:
    table = _section_6_table(_section_6(), name)
    assert table.wrong_rows() == []
    _assert_results_of_the_fit(table)


def test_lesson_3_section_6_text_reads_its_tables() -> None:
    space, text = _section_6(), _text(LESSON_3)
    l1, l2 = (_section_6_table(space, name) for name in ("W_l1", "W_l2"))
    zeros = np.count_nonzero(l1.W == 0, axis=1)
    assert f"the L1 column climbs ${', '.join(map(str, zeros))}$" in text
    assert not np.any(l2.W == 0)
    for name, table in (("L1", l1), ("L2", l2)):
        held = _mse(table.X_held, table.y_held, table.W, table.b)
        (told,) = re.findall(rf"{name} is best at \$\\lambda = ([\d.]+)\$", text)
        assert float(told) == table.lams[np.argmin(held)], name


def test_lesson_3_section_1_model_is_the_plain_fit() -> None:
    space = _given(LESSON_3, "SEED", "predict")
    table = Table(space["X_train"], space["y_train"], np.zeros(1), space["w_fit"][None],
                  np.array([space["b_fit"]]), "L2", None, DIGITS["lesson 03, Section 1"])
    assert table.wrong_rows() == []
    (told,) = re.findall(r"w\^\{\\text\{fit\}\} = \(([^)]*)\)", _text(LESSON_3))
    assert [float(n) for n in told.replace(r"\,", "").split(",")] == space["w_fit"].tolist()
    (bias,) = re.findall(r"b\^\{\\text\{fit\}\} = ([\d.]+)", _text(LESSON_3))
    assert float(bias) == space["b_fit"]


def test_lesson_1_best_weights_are_the_plain_fit() -> None:
    space = _given(LESSON_1, "predict", "SEED", "mse", "mse_grad_w", "X4", "w_best")
    table = Table(space["X4"], space["y4"], np.zeros(1), space["w_best"][None],
                  np.array([space["b_best"]]), "L2", None, DIGITS["lesson 01"])
    assert table.wrong_rows() == []


def test_no_other_place_in_the_unit_calls_weights_fitted() -> None:
    """A notebook that starts to call weights "trained elsewhere" needs a test here, or a reason to have
    none. It sees notebooks and these words only: not a second table in a notebook with a test, and not
    a table in other words."""
    found = set()
    for path in sorted(UNIT.rglob("*.ipynb")):
        name = str(path.relative_to(UNIT))
        source = " ".join("\n".join(_cells(name, "markdown") + _cells(name, "code")).split())
        if re.search(r"(trained|fitted|computed)\b[^.]{0,60}\belsewhere|-penalized weights", source):
            found.add(name)
    no_data = {"practice/p15.ipynb", "practice/p16.ipynb"}
    assert found == {P10, P14, LESSON_1, LESSON_3} | no_data


# --- p16: two totals of the same training data ----------------------------------------------------


def _p16() -> dict[str, tuple[str, list[str], str]]:
    """For S and B: strength, weights and penalized total, as the statement prints them."""
    text = _text("practice/p16.ipynb")
    models = re.findall(
        r"model \*\*(\w)\*\*, trained at \$\\lambda = ([\d.]+)\$: \$w_\w = \(([^)]*)\)\$, "
        r"\$b_\w = [\d.]+\$, penalized training loss \$([\d.]+)\$", text)
    found = {name: (lam, w.replace(r"\,", "").replace(" ", "").split(","), total)
             for name, lam, w, total in models}
    assert found.keys() == {"S", "B"} and len(models) == 2
    return found


def _interval(number: str) -> tuple[float, float]:
    half = 0.5 * 10.0 ** -len(number.partition(".")[2])
    return float(number) - half, float(number) + half


def _most(s: tuple[float, float], b: tuple[float, float], lam_s: float, lam_b: float) -> float:
    """The largest (p - q) * (lam_b * q - lam_s * p) for p in s and q in b.

    It is a saddle, so the largest value is on an edge, and along an edge it is a parabola that opens
    down: its top, or the end of the edge that is nearer to the top. At strength 0 it is a line.
    """
    def near(x: float, ends: tuple[float, float]) -> float:
        return min(max(x, ends[0]), ends[1])

    both = lam_s + lam_b
    points = [(p, q) for p in s for q in b]
    points += [(near(both * q / (2 * lam_s), s), q) for q in b if lam_s]
    points += [(p, near(both * p / (2 * lam_b), b)) for p in s if lam_b]
    return max((p - q) * (lam_b * q - lam_s * p) for p, q in points)


def _totals_can_be(model_s: tuple[str, list[str], str], model_b: tuple[str, list[str], str]) -> bool:
    """total_B - total_S = (lambda_B - lambda_S) * (w_B . w_S), for ridge fits with a free bias.

    Weights and totals may be anything that rounds to the print. The strengths are settings that
    somebody chose, not results, so they are exact. The weights must also be able
    to meet (w_S - w_B) . (lambda_B w_B - lambda_S w_S) >= 0: each model is the best one at its own strength,
    which no total can repair.
    """
    (lam_s, w_s, total_s), (lam_b, w_b, total_b) = model_s, model_b
    corners = [[p * q for p in _interval(s) for q in _interval(b)]
               for s, b in zip(w_s, w_b, strict=True)]
    step = float(lam_b) - float(lam_s)
    low, high = step * sum(map(min, corners)), step * sum(map(max, corners))
    (s_low, s_high), (b_low, b_high) = _interval(total_s), _interval(total_b)
    if sum(_most(_interval(s), _interval(b), float(lam_s), float(lam_b)) for s, b in zip(w_s, w_b, strict=True)) < 0:
        return False
    return low <= b_high - s_low and b_low - s_high <= high


def test_p16_totals_belong_to_two_fits_of_the_same_data() -> None:
    models = _p16()
    assert float(models["B"][0]) > float(models["S"][0])
    assert _totals_can_be(models["S"], models["B"])
    # the teammate repeats the totals, and the code has the same weights
    (said,) = re.findall(r"its loss is ([\d.]+) against model S's ([\d.]+)\.\"", _text("practice/p16.ipynb"))
    assert said == (models["B"][2], models["S"][2])
    for notebook in ("practice/p16.ipynb", "practice/p16_solution.ipynb"):
        space = _given(notebook, "X_test")
        for name in "SB":
            assert space[f"w_{name}"].tolist() == [float(n) for n in models[name][1]], notebook


def test_p16_weights_that_no_data_can_give() -> None:
    """The total fits the equation, but the bigger penalty has the bigger weights."""
    assert not _totals_can_be(_p16()["S"], ("5", ["2.5", "0.7", "0.0", "0.1"], "25.7"))


def test_rounded_weights_may_meet_the_inequality_that_their_print_does_not() -> None:
    """(1.049, 1.049) and (1.051, 1.001) at 1 and 2 are possible; their print (1.0, 1.0), (1.1, 1.0) as such is not."""
    s, b = ("1.0", "1.0"), ("1.1", "1.0")
    assert sum((float(p) - float(q)) * (2 * float(q) - float(p)) for p, q in zip(s, b, strict=True)) < 0
    assert sum(_most(_interval(p), _interval(q), 1.0, 2.0) for p, q in zip(s, b, strict=True)) >= 0
    grid = [x / 1000 for x in range(-50, 51)]
    for p, q in ((1.0, 1.1), (-0.3, 0.2), (0.0, 0.1)):
        for lam_s, lam_b in ((1.0, 2.0), (0.0, 2.0)):
            brute = max((p + i - q - j) * (lam_b * (q + j) - lam_s * (p + i)) for i in grid for j in grid)
            assert abs(_most((p - 0.05, p + 0.05), (q - 0.05, q + 0.05), lam_s, lam_b) - brute) < 1e-3


def test_p16_equation_holds_for_real_ridge_fits() -> None:
    space = _item("C2-p14")
    X, y = space["X_train"], space["y_train"]
    (w_s, b_s), (w_b, b_b) = (_fit(X, y, lam, "L2", None) for lam in (0.01, 5.0))
    total_s = np.mean((X @ w_s + b_s - y) ** 2) + 0.01 * w_s @ w_s
    total_b = np.mean((X @ w_b + b_b - y) ** 2) + 5.0 * w_b @ w_b
    assert abs((total_b - total_s) - (5.0 - 0.01) * (w_b @ w_s)) < 1e-10


# --- twins: what the unit printed before must fail ------------------------------------------------

OLD_P10 = {
    "W_l1": [[2.96, -1.98, 0.09, -0.12, 0.05], [2.90, -1.92, 0.03, -0.05, 0], [2.78, -1.80, 0, 0, 0],
             [2.40, -1.45, 0, 0, 0], [1.35, -0.50, 0, 0, 0], [0, 0, 0, 0, 0]],
    "W_l2": [[2.96, -1.98, 0.09, -0.12, 0.05], [2.88, -1.90, 0.08, -0.11, 0.04],
             [2.70, -1.78, 0.07, -0.10, 0.04], [2.28, -1.50, 0.05, -0.07, 0.03],
             [1.55, -1.02, 0.03, -0.05, 0.02], [0.74, -0.49, 0.01, -0.02, 0.01]],
}
OLD_P14_SEED = 20260804
OLD_P14_W = [[2.553, 0.265, -1.645, -0.682, -0.174, -0.042], [2.510, 0.100, -1.620, -0.350, 0, 0],
             [2.480, 0, -1.550, 0, 0, 0], [2.300, 0, -1.380, 0, 0, 0], [1.950, 0, -1.050, 0, 0, 0],
             [0.950, 0, -0.350, 0, 0, 0], [0, 0, 0, 0, 0, 0]]
OLD_P14_B = [0.355, 0.500, 0.650, 0.720, 0.780, 0.850, 0.900]


@pytest.mark.parametrize(("name", "wrong"), [("W_l1", [0, 1, 2, 3, 4]), ("W_l2", [0, 1, 2, 3, 4, 5])])
def test_twin_the_old_tables_of_p10_fail(name: str, wrong: list[int]) -> None:
    space = _item("C2-p10", **{name: f"np.array({OLD_P10[name]}, dtype=float)"})
    assert _p10(space, name).wrong_rows() == wrong


def test_twin_the_old_seed_and_table_of_p14_fail() -> None:
    space = _item("C2-p14", SEED=str(OLD_P14_SEED), W=f"np.array({OLD_P14_W}, dtype=float)",
                  b_path=f"np.array({OLD_P14_B})")
    assert _p14(space).wrong_rows() == [1, 2, 3, 4, 5, 6]  # only the first row was a fit


def test_twin_a_small_weight_printed_as_zero_fails() -> None:
    table = _p10(_item("C2-p10"), "W_l2")
    table.W, table.digits = np.round(table.fits()[0], 1), 1
    W_fit, _ = table.fits()
    assert np.max(np.abs(table.W - W_fit)) <= 0.05
    assert table.wrong_rows() == np.flatnonzero((table.W == 0).any(axis=1)).tolist() != []


@pytest.mark.parametrize("total", ["8.1", "8.9"])
def test_twin_the_old_totals_of_p16_fail(total: str) -> None:
    models = _p16()
    lam, w, _ = models["B"]
    assert not _totals_can_be(models["S"], (lam, w, total))


# --- the planted mistakes that type in a printed table --------------------------------------------


def test_planted_mistakes_hold_the_printed_numbers() -> None:
    """They must be right for the printed data and wrong for the sets, or they test nothing."""
    path = Path(__file__).parent / "mistakes" / "C2_linear_models.py"
    spec = importlib.util.spec_from_file_location("c2_mistakes", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for item, title, table in (("C2-p10", "the printed table is scored again", "W_l1"),
                               ("C2-p14", "the printed biases are typed in", "b_path")):
        (new,) = [new for name, _, new in module.MISTAKES[item] if name == title]
        (typed,) = re.findall(r"np\.array\((\[.*\])\)\[", new)
        printed = _item(item)[table]
        assert np.array_equal(eval(typed), printed), item
        for chosen in CASES[item]["sets"]:
            assert not np.array_equal(eval(chosen[table], {"np": np}), printed), item
