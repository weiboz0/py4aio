"""A Set B or C statement's check cell must not state what the student is asked to derive.

Plan aio-009, item 4. The leak rule of `parity-audit` exempts whatever the statement shows, its check
cells included, so here both sides lose their check cells first: the evidence is what the solution
writes outside its answer checks and the statement shows nowhere else.

`python -m tools.aio.tests.test_check_cells` runs the comparison over every Set B and C statement of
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

from tools.aio import parity_audit as pa

ROOT = Path(__file__).resolve().parents[3]
# The check cells as they were at the parent of 03b6db8, before the correction.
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
    "F7-p15": "1.0 - x_p15[:, None] * x_p15[None, :]",
    "F7-p16": "4.0 * s_stationary_p16 ** 3 - 2.0 * s_stationary_p16",
    "F7-p17": "X_p17[:, 0] - X_p17[:, 1]",
    "F7-p18": "2.0 * lambda_star_p18 - 0.5 * lambda_star_p18 ** 2",
    "F7-p20": "2.0 * (x_star_p20 - 3.0) + lambda_star_p20[0] - lambda_star_p20[1]",
    "C9-p20": "X_p20.shape[0] - 1",
    "C9-p21": "np.linalg.svd(Xc_p21, full_matrices=False)",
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
        "K_B_p15.T": "the text calls the candidate antisymmetric",
    },
    "F7-p16": dict.fromkeys(
        ["f_p16(s_nearby_p16)", "f_p16(s_stationary_p16)", "g_p16(t_star_p16)", "g_p16(probe_p16)",
         "grad_g_p16 * (probe_p16 - t_star_p16)"],
        "the scaffold spells out both differences, and neither derivative appears"),
    "F7-p17": dict.fromkeys(
        ["Phi_p17 @ Phi_p17.T", "np.max(np.abs(K_p17 - Phi_p17 @ Phi_p17.T))"],
        "the text and the scaffold spell out the relation and the gap; the features are not stated"),
    "C9-p20": {"X_p20 - mu_p20": "the text defines the centered data as this difference"},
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
            for manifest in sorted((ROOT / book / "units").glob("*/manifest.yaml"))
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
    return practice("aio-ml")


@pytest.mark.parametrize("item", GIVEN_AWAY)
def test_the_old_check_cell_gave_the_answer_away(items, item) -> None:
    _set, statement, solution = items[item]
    found = matches(statement, solution, ["\n".join(BEFORE[item])])
    assert GIVEN_AWAY[item] in found
    assert GIVEN_AWAY[item] not in REVIEWED.get(item, {})


@pytest.mark.parametrize("item", GIVEN_AWAY)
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
