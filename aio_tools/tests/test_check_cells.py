"""A Set B or C statement's check cell must not state what the student is asked to derive.

Plan aio-009, item 4. The leak rule of `parity-audit` exempts whatever the statement shows, its check
cells included, so here both sides lose their check cells first: the evidence is what the solution
writes outside its answer checks and the statement shows nowhere else.

`python -m aio_tools.tests.test_check_cells` runs the comparison over every Set B and C statement of
both books and prints each match, for a person to judge. It compares expressions as written: a check
that uses other names, or another route to the same answer, is found only by reading the cell.
"""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

import pytest
import yaml

from aio_tools import parity_audit as pa
from aio_tools.books import load_book_catalog

ROOT = Path(__file__).resolve().parents[3]
# The check cells before their correction: at the parent of 03b6db8 for the first eleven problems, at
# the parent of 9bb8c03 for the other twelve. For B2-019-p11 it is the scaffold cell.
BEFORE = json.loads((Path(__file__).parent / "fixtures" / "check_cells_before_aio_009.json")
                    .read_text(encoding="utf-8"))
SLOT = re.compile(r"YOUR CODE|write (?:your|the required)", re.IGNORECASE)
ANSWER_CHECK = re.compile(r"^#+ .*answer check", re.IGNORECASE | re.MULTILINE)

# For each corrected problem, an answer that the old cell stated.
GIVEN_AWAY = {
    "F7-p11": "Phi_p11 @ Phi_p11.T",
    "F7-p12": "2.0 * B_p12.T @ (B_p12 @ x_p12 - c_p12)",
    "F7-p13": "(1.0 + x_p13[:, None] * x_p13[None, :]) ** 2",
    "F7-p14": "3.0 * lambda_star_p14 - 0.25 * lambda_star_p14 ** 2",
    "F7-p15": "x_p15[:, None]",
    "F7-p16": "4.0 * s_stationary_p16 ** 3 - 2.0 * s_stationary_p16",
    "F7-p17": "X_p17[:, 0] - X_p17[:, 1]",
    "F7-p18": "2.0 * lambda_star_p18 - 0.5 * lambda_star_p18 ** 2",
    "F7-p20": "2.0 * (x_star_p20 - 3.0) + lambda_star_p20[0] - lambda_star_p20[1]",
    "C9-p20": "X_p20.shape[0] - 1",
    "C9-p21": "np.linalg.svd(Xc_p21, full_matrices=False)",
    "F5-p24": "2.0 * np.exp(-2.0 * N * EPSILON ** 2)",
    "F5-p25": "2.0 * np.exp(-2.0 * N * EPSILON ** 2)",
    "C11-p17": "score == best_score",
}
# The same for the cells where the comparison finds nothing decisive, because the check uses its own names
# or another route: text that reading found, which must be gone from the whole statement.
READ = {
    "F5-p21": ["_expected_evidence", "int((rain & alert).sum()) / int(alert.sum())"],
    "F5-p22": ["_sensitivity * _prior", "_all_positive_routes"],
    "F5-p23": ["Fraction(2 * 12 ** 2, 4 * _expected_squared_width_sum)", "[1] * 6 + [2] * 6"],
    "F7-p06": ["(1.0 + _X_p06 @ _X_p06.T) ** 2"],
    "F7-p07": ["np.linalg.eigvalsh(_S_p07)[0]"],
    # plan aio-017: two other candidates, so the solution no longer writes the formulas of the old cell
    "F7-p15": ["_K_B_ref_p15 = x_p15[:,None] - x_p15[None,:]", "_K_C_ref_p15 = 1.0 - x_p15[:,None] * x_p15[None,:]"],
    "F7-p10": ["def _reference_p10", "primal_ineq = 0.0 if g_values.size == 0"],
    "C3-p19": ["def fault_signatures", "hits.add"],
    # plan aio-017: the models are now fitted on codes, so the solution no longer writes the old split
    "C11-p17": ["_grader_sweep", "_grader_accepted",
                "train_test_split(X, y, test_size=150, random_state=SEED, stratify=y)"],
    "C11-p18": ["_grader_raw_records", "_grader_grid_scores"],
    "B2-019-p11": ["np.where(allowed_np, scores_np, -np.inf)", "np.swapaxes(k_np, -1, -2)"],
}
# What still matches, and why the rule of plan aio-009 (item 4) allows it.
REVIEWED = {
    "F7-p11": {
        "Phi_p11.T": "claim 2 prints the squared-norm identity that this checks; `K_p11` is not computed",
    },
    "F7-p12": dict.fromkeys(
        ["_mix_p12 = (1.0 - theta_p12) * x_p12 + theta_p12 * y_p12",
         "(1.0 - theta_p12) * f_p12(x_p12) + theta_p12 * f_p12(y_p12) - f_p12(_mix_p12)", "_mix_p12"],
        "the scaffold spells out the Jensen gap: chord minus f at the convex combination") | dict.fromkeys(
        ["f_p12(y_p12) - f_p12(x_p12)", "y_p12 - x_p12"],
        "claim 3 prints the supporting-gradient identity, and the scaffold spells out the gap"),
    "F7-p13": {
        "np.max(np.abs(K_p13 - Phi_p13 @ Phi_p13.T))": "the scaffold spells out the gap",
    },
    "F7-p15": {
        "np.max(np.abs(K_B_p15 - K_B_p15.T))": "the scaffold spells out the gap",
        "float(a_B_p15 @ K_B_p15 @ a_B_p15)": "the text prints the quadratic value, and the scaffold asks for a plain float",
        "float(a_bad_p15 @ K_C_p15 @ a_bad_p15)": "the same quadratic value, for the other matrix",
    },
    "F7-p16": dict.fromkeys(
        ["f_p16(s_nearby_p16)", "f_p16(s_stationary_p16)", "g_p16(t_star_p16)", "g_p16(probe_p16)",
         "grad_g_p16 * (probe_p16 - t_star_p16)"],
        "the scaffold spells out both differences, and neither derivative appears"),
    "F7-p17": dict.fromkeys(
        ["Phi_p17 @ Phi_p17.T", "np.max(np.abs(K_p17 - Phi_p17 @ Phi_p17.T))"],
        "the text and the scaffold spell out the relation and the gap; the features are not stated"),
    "C9-p20": {"X_p20 - mu_p20": "the text defines the centered data as this difference"},
    "F5-p23": {
        "2.0 * np.exp(-exponent_num / exponent_den)":
            "the text prints the normal form with p/q; the numbers in it are the student's",
    },
    "F5-p24": {
        "min(1.0, raw_hoeffding)": "the text says that the envelope is capped at 1",
        "bernoulli_draws.sum": "one total over all draws, not the row sums; the text names the summing",
    },
    "F5-p25": {
        "min(1.0, raw_audit_bound)": "the text asks for the capped bound, and p24 states the cap at 1",
        "p_need_given_alert >= 0.35 and audit_envelope <= 0.05": "part (c) prints both conditions",
    },
    "F7-p10": dict.fromkeys(
        ["np.errstate(over='ignore', invalid='ignore')", "literal 'ignore'"],
        "it silences the warnings of the overflow probe and shows no residual"),
    "C11-p17": {
        "probe_predictions.to_numpy()": "the student's own answer, compared with the given direct prediction",
        "int(selected_k)": "the student's own answer",
        "['scaled 5-NN, all 12 features', 'k sweep [5, 7, 9, 11, 15]', 'try SIGNAL features', "
        "'repeat k sweep [5, 7, 9, 11, 15]']": "the text prints the four strings",
        "['step', 'change', 'val_f1', 'accepted']": "the text prints the columns",
    },
    "C11-p18": {
        "probe_predictions.to_numpy()": "the student's own answer, compared with the given direct prediction",
        "train_test_split(X, y_code, test_size=150, random_state=SEED, stratify=y_code)":
            "the transcript prints this call, with `y` as the name of the codes, and the stub names `X` and `y_code`",
        "['k', 'val_f1', 'selected']": "the text prints the columns",
        "['cell_number', 'submitted_type', 'required_type', 'defect', 'repair']": "the text prints the columns",
    },
}


def _asserts(node: ast.stmt) -> bool:
    return not isinstance(node, (ast.FunctionDef, ast.ClassDef)) and any(
        isinstance(part, ast.Assert) for part in ast.walk(node))


def _private(node: ast.stmt) -> bool:
    names = [name for name in pa._bindings(node) if name != "_"]
    return bool(names) and all(name.startswith("_") for name in names)


def split_checks(cells: list[pa.Cell]) -> tuple[list[pa.Cell], list[str]]:
    """The cells without their checks, and the text of the checks.

    A check is a cell that opens with `# Checks` or stands under an "Answer check" heading. In a cell
    that mixes work and asserts, it is the asserts and the `_private` names that serve them.
    """
    rest: list[pa.Cell] = []
    checks: list[str] = []
    under_heading = False
    for cell in cells:
        if cell.kind != "code":
            if re.search(r"^#+ ", cell.source, re.MULTILINE):
                under_heading = bool(ANSWER_CHECK.search(cell.source))
            rest.append(cell)
            continue
        if not SLOT.search(cell.source) and (cell.source.lstrip().startswith("# Checks") or under_heading):
            checks.append(cell.source)
            continue
        body = pa.parse_code(cell.source).body
        if not any(_asserts(node) for node in body):
            rest.append(cell)
            continue
        kept = [node for node in body if not _asserts(node) and not _private(node)]
        checks.append("\n".join(ast.unparse(node) for node in body if node not in kept))
        comments = [line for line in cell.source.splitlines() if "#" in line and "assert" not in line]
        rest.append(pa.Cell("code", "\n".join([ast.unparse(node) for node in kept] + [
            line[line.index("#"):] for line in comments]), cell.id))
    return rest, checks


def practice(book: str) -> dict[str, tuple[str, Path, Path]]:
    """Each practice item's set, statement and solution."""
    return {row["id"]: (row["set"], manifest.parent / row["path"], manifest.parent / row["solution_path"])
            for manifest in sorted((load_book_catalog(ROOT).by_id(book).root / "units").glob("*/manifest.yaml"))
            for row in yaml.safe_load(manifest.read_text(encoding="utf-8")).get("practice", [])}


def matches(statement: Path, solution: Path, checks: list[str] | None = None) -> list[str]:
    """What the statement's checks hold that is in the solution and nowhere else in the statement."""
    shown, own = split_checks(pa.read_cells(statement))
    worked, _answers = split_checks(pa.read_cells(solution))
    evidence = pa.Evidence(shown, worked)
    found = [text for check in (own if checks is None else checks)
             for text in pa.find_leaks(check, evidence)]
    return list(dict.fromkeys(re.sub(r"^\w+ `(.*)`$", r"\1", text, flags=re.DOTALL) for text in found))


@pytest.fixture(scope="module")
def items() -> dict[str, tuple[str, Path, Path]]:
    return practice("aio-ml") | practice("aio-dl")


@pytest.mark.parametrize("item", GIVEN_AWAY)
def test_the_old_check_cell_gave_the_answer_away(items, item) -> None:
    _set, statement, solution = items[item]
    found = matches(statement, solution, ["\n".join(BEFORE[item])])
    assert GIVEN_AWAY[item] in found
    assert GIVEN_AWAY[item] not in REVIEWED.get(item, {})


@pytest.mark.parametrize("item", READ)
def test_what_reading_found_in_the_old_cell_is_gone(items, item) -> None:
    _set, statement, _solution = items[item]
    old = "".join("".join(BEFORE[item]).split())
    now = "".join("".join(cell.source for cell in pa.read_cells(statement)).split())
    for text in READ[item]:
        written = "".join(text.split())
        assert written in old and written not in now, text


def test_every_old_cell_is_shown_to_give_something_away() -> None:
    assert set(BEFORE) == set(GIVEN_AWAY) | set(READ)


@pytest.mark.parametrize("item", BEFORE)
def test_a_corrected_check_cell_holds_only_reviewed_relations(items, item) -> None:
    _set, statement, solution = items[item]
    assert split_checks(pa.read_cells(statement))[1], "the statement lost its check cell"
    assert sorted(matches(statement, solution)) == sorted(REVIEWED.get(item, {}))


def test_checks_are_split_from_the_work() -> None:
    cells = [pa.Cell("code", "total = 3\n_expected = 2 + 1\nassert total == _expected\nhalf = ...  # hint"),
             pa.Cell("code", "# Checks: the total\nreference = 3"),
             pa.Cell("markdown", "### Answer check"), pa.Cell("code", "print(total)"),
             pa.Cell("markdown", "## Next"), pa.Cell("code", "more = 1")]
    rest, checks = split_checks(cells)
    assert [cell.source for cell in rest if cell.kind == "code"] == [
        "total = 3\nhalf = ...\n# hint", "more = 1"]
    assert checks == ["_expected = 2 + 1\nassert total == _expected",
                      "# Checks: the total\nreference = 3", "print(total)"]


def main() -> None:
    for book in ("aio-ml", "aio-dl"):
        for item, (set_, statement, solution) in practice(book).items():
            if set_ in ("B", "C") and split_checks(pa.read_cells(statement))[1]:
                print(f"{item} ({set_})", *matches(statement, solution), sep="\n    ")


if __name__ == "__main__":
    main()
