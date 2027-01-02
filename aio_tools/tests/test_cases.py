"""`cases-check` (plan aio-006 Phase B): each rule on a small book, once kept and once broken."""

from __future__ import annotations

import copy
import json
import os
import tempfile
import time
from pathlib import Path
from typing import Any

import case_program_items as pilot
import numpy as np
import pandas as pd
import pytest
import yaml
from conftest import ROOT
from site_fixture import write_notebook, write_yaml

from aio_tools import cases as cc
from aio_tools import parity_audit as pa
from aio_tools.cli import SUBCOMMANDS

MD, CODE = "markdown", "code"

# --- the fixture items: a Set C program, a Set C expression, a Set A item with one input set ---------

PROGRAM = {
    "set": "C",
    "statement": [
        (MD, "# p01\n\nCompute the array **`gaps`**, `share`, the mean gap over the limit, and `verdict`."),
        (CODE, "import numpy as np"),
        (CODE, "a = np.linspace(0.1, 2.3, 9)\nb = np.linspace(3.7, 0.4, 9)\n\ngaps = ...  # YOUR CODE HERE"),
        (CODE, "limit = 3.5\nshare = ...  # YOUR CODE HERE\nverdict = ...  # YOUR CODE HERE"),
    ],
    "solution": [
        (MD, "# p01"),
        (CODE, "import numpy as np"),
        (CODE, "a = np.linspace(0.1, 2.3, 9)\nb = np.linspace(3.7, 0.4, 9)\n\ngaps = np.abs(a - b)"),
        (CODE, ("limit = 3.5\nshare = gaps.mean() / limit\nif share > 8800:\n    verdict = 'odd'\n"
                "else:\n    verdict = 'fine'")),
        (CODE, "assert gaps.shape == (9,)"),
    ],
    "row": {
        "id": "F1-p01", "kind": "code", "slots": [{"cell": 2, "style": "ellipsis", "name": "gaps"}],
        "inputs": {"a": "given", "b": "given", "limit": "later"}, "names": ["gaps", "share", "verdict"],
        "form": "program", "vary": ["a", "b", "limit"], "sets": 3,
        "answers": [
            {"what": "gaps", "place": "part", "observe": "gaps", "under": "printed"},
            {"what": "gaps", "place": "part", "observe": "gaps", "under": "substituted"},
            {"what": "share", "place": "part", "observe": "share", "under": "substituted", "scalar": True},
            {"what": "verdict", "place": "checklist", "presence": {"name": "verdict", "kind": "text"}}],
        "forbid": [{"banned": ["for"], "scope": "editor"}]},
    "entry": {
        "sets": [
            {"a": "np.linspace(0.3, 1.9, 7)", "b": "np.linspace(1.2, 0.7, 7)", "limit": "2.6"},
            {"a": "np.linspace(0.6, 2.9, 5)", "b": "np.linspace(1.4, 0.8, 5)", "limit": "4.1"},
            {"a": "np.linspace(1.6, 4.9, 6)", "b": "np.linspace(0.4, 5.8, 6)", "limit": "1.7"}],
        "require": ["abs(share - 0.5) > 1e-3"],
        "unreachable": [{"at": "3:4", "reason": "No input makes the mean gap that large."}]},
    "mistakes": [("no absolute value", "np.abs(a - b)", "a - b")],
}
EXPRESSION = {
    "set": "C",
    "statement": [
        (MD, "# p02\n\nWrite `spread(v, w)`, the pair of weighted mean and range. Demand `ValueError`."),
        (CODE, ("import numpy as np\n\nreadings = np.array([4.0, 9.5, 7.25])\nweights = [1.0, 2.0, 5.0]\n\n"
                "def spread(v, w):\n    # YOUR CODE HERE\n    ...")),
    ],
    "solution": [
        (CODE, ("import numpy as np\n\nreadings = np.array([4.0, 9.5, 7.25])\nweights = [1.0, 2.0, 5.0]\n\n"
                "def spread(v, w):\n    if len(v) != len(w):\n        raise ValueError('lengths')\n"
                "    w = np.asarray(w)\n    return (v * w).sum() / w.sum(), v.max() - v.min()")),
        (CODE, "assert spread(readings, weights)[1] == 5.5"),
    ],
    "row": {
        "id": "F1-p02", "kind": "code", "slots": [{"cell": 1, "style": "ellipsis", "name": "spread"}],
        "inputs": {"readings": "given", "weights": "given"}, "functions": ["spread"],
        "form": "expression", "sets": 5,
        "answers": [
            {"what": "spread", "place": "part", "observe": "spread(np.asarray(data), scale)",
             "under": "substituted", "strict": "float"},
            {"what": "the ValueError", "place": "part", "observe": "spread(np.asarray(data), scale[1:])",
             "under": "substituted", "raises": "ValueError"}]},
    "entry": {"sets": [{"data": f"np.array([{one}, 3.6, {one} + 1.5])", "scale": f"[1.0, {two}, 0.5]"}
                       for one, two in ((8.25, 3.0), (6.5, 4.5), (0.75, 2.5), (9.25, 1.5), (3.5, 0.25))]},
    "mistakes": [("not divided by the weights", " / w.sum()", " / len(w)")],
}
SINGLE = {
    "set": "A",
    "statement": [(MD, "# p03\n\nSet the array `marks`."), (CODE, "import numpy as np\n# YOUR CODE HERE")],
    "solution": [(CODE, "import numpy as np\nmarks = np.linspace(0, 23, 5)")],
    "row": {
        "id": "F1-p03", "kind": "code", "slots": [{"cell": 1, "style": "marker"}], "names": ["marks"],
        "form": "program", "single_set": "The text fixes the marks.",
        "answers": [{"what": "marks", "place": "part", "observe": "marks", "under": "printed"}]},
    "entry": {},
    "mistakes": [("one mark too many", "23, 5", "23, 6")],
}
ITEMS = {"F1-p01": PROGRAM, "F1-p02": EXPRESSION, "F1-p03": SINGLE}


class Book:
    """A one-unit book whose cases a test then breaks."""

    def __init__(self, tmp_path: Path) -> None:
        self.root = tmp_path / "repo" / "aio-ml"
        self.unit = self.root / "units" / "01-F1-alpha"
        self.mistakes = tmp_path / "mistakes"
        self.items = copy.deepcopy(ITEMS)
        self.head: dict[str, Any] = {"cases_version": 1, "unit": "F1-alpha", "complete": True}
        self.flag = True

    def write(self) -> None:
        rows = []
        for name, item in self.items.items():
            number = name.rsplit("-", 1)[-1]
            for suffix, cells in (("", item["statement"]), ("_solution", item["solution"])):
                write_notebook(self.unit / "practice" / f"{number}{suffix}.ipynb", number + suffix, cells)
            rows.append({"id": name, "type": "drill", "set": item["set"], "path": f"practice/{number}.ipynb",
                         "solution_path": f"practice/{number}_solution.ipynb"})
        write_yaml(self.unit / "manifest.yaml", {"unit": "F1-alpha", "practice": rows})
        write_yaml(self.root.parent / "books.yaml", {"books_version": 2, "books": [
            {"id": "aio-ml", "root": "aio-ml", "content_model": "aio", "test_cases": self.flag}]})
        table = {"parity_audit_version": 1, "book": "aio-ml", "units": [
            {"unit": "F1-alpha", "concepts": [], "items": [item["row"] for item in self.items.values()]}]}
        pa.save_table(self.root, table)
        entries = {name: item["entry"] for name, item in self.items.items() if item["entry"] is not None}
        write_yaml(self.unit / cc.FILE, {**self.head, "items": entries})
        self.mistakes.mkdir(exist_ok=True)
        (self.mistakes / "F1_alpha.py").write_text(
            '"""Wrong answers."""\n\nMISTAKES = ' + repr({
                name: item["mistakes"] for name, item in self.items.items()
                if item["entry"] is not None and item["mistakes"]}) + "\n", encoding="utf-8")

    def check(self, **options: Any) -> Any:
        self.write()
        return cc.check_cases(self.root, **{"jobs": 0, "mistakes": self.mistakes, **options})

    def errors(self, name: str) -> list[str]:
        """The errors of one item alone."""
        self.items = {name: self.items[name]}
        report = self.check()
        assert all(error.startswith(f"{name}: ") for error in report.errors), report.errors
        return [error.removeprefix(f"{name}: ") for error in report.errors]


@pytest.fixture
def book(tmp_path: Path) -> Book:
    return Book(tmp_path)


def only(errors: list[str], fragment: str) -> None:
    assert len(errors) == 1 and fragment in errors[0], errors


def solve(item: dict[str, Any], cell: int, old: str, new: str) -> None:
    kind, source = item["solution"][cell]
    assert source.count(old) == 1
    item["solution"][cell] = (kind, source.replace(old, new))


def ask(item: dict[str, Any], cell: int, old: str, new: str) -> None:
    kind, source = item["statement"][cell]
    assert source.count(old) == 1
    item["statement"][cell] = (kind, source.replace(old, new))


# --- the whole ---------------------------------------------------------------------------------------


def test_a_sound_unit_passes(book: Book) -> None:
    report = book.check()
    assert (report.ok, report.errors, report.warnings) == (True, [], [])
    assert report.notes[0].startswith("1 of 1 units have cases (1 complete); 3 items checked")


def test_the_items_run_in_processes_of_their_own(book: Book) -> None:
    book.items["F1-p01"]["entry"]["require"] = ["share == 0"]
    del book.items["F1-p03"]
    report = book.check(jobs=1)
    assert [error for error in report.errors if "breaks a `require`" in error] == report.errors
    assert report.errors[0].startswith("F1-p01: ")


def test_a_book_without_cases_passes(tmp_path: Path) -> None:
    (tmp_path / "aio-ml").mkdir()
    report = cc.check_cases(tmp_path / "aio-ml", jobs=0)
    assert report.errors == report.warnings == []


def test_the_command_is_registered() -> None:
    assert SUBCOMMANDS["cases-check"][1] is cc.check_cases


def test_one_unit_or_item_can_be_chosen(book: Book) -> None:
    assert "1 items checked" in book.check(item="F1-p03").notes[0]
    assert "3 items checked" in book.check(unit="F1").notes[0]
    assert book.check(unit="F2").errors == ["no cases.yaml has F2"]
    assert book.check(item="F1-p09").errors == ["no cases.yaml has F1-p09"]


def test_the_flag_is_asked_for(book: Book) -> None:
    book.flag = False
    assert book.check(item="F1-p03").warnings == [
        "the book has cases, but no `test_cases: true` in books.yaml"]


# --- the file ----------------------------------------------------------------------------------------


@pytest.mark.parametrize(("change", "fragment"), [
    ({"cases_version": 2}, "cases_version must be 1"), ({"complete": False}, "`complete` is true or absent"),
    ({"parts": []}, "the file has exactly"), ({"unit": "F2-beta"}, "`unit` is 'F2-beta', but the manifest"),
])
def test_the_head_of_the_file(book: Book, change: dict[str, Any], fragment: str) -> None:
    book.head |= change
    only([error for error in book.check().errors if "cases.yaml" in error], fragment)


def test_a_repeated_key_is_refused(book: Book) -> None:
    book.write()
    path = book.unit / cc.FILE
    path.write_text(path.read_text() + "unit: F1-alpha\n")
    with pytest.raises(cc.CasesError, match="repeated key"):
        cc.load_cases(path)


def test_complete_needs_every_scored_item(book: Book) -> None:
    book.items["F1-p02"]["entry"] = None
    only(book.check().errors, "F1-p02: `complete: true`, but the item has no cases")
    del book.head["complete"]
    assert book.check().errors == []


def test_only_scored_items_have_cases(book: Book) -> None:
    row = book.items["F1-p03"]["row"]
    book.items["F1-p03"]["row"] = {**{key: row[key] for key in ("id", "kind")}, "form": "self"}
    assert "F1-p03: not a scored item of the unit" in book.check().errors[0]


@pytest.mark.parametrize(("change", "fragment"), [
    ({"parts": 3}, "unknown field 'parts'"),
    ({"sets": PROGRAM["entry"]["sets"][:2]}, "2 sets, but the audit table says 3"),
    ({"sets": [{"a": 3}] * 3}, "both text"),
    ({"sets": [*PROGRAM["entry"]["sets"][:2], {"a": "1"}]}, "set 4 gives a, not a, b, limit"),
    ({"sets": [*PROGRAM["entry"]["sets"][:2], {"a": "1 +", "b": "2", "limit": "3"}]}, "not an expression"),
    ({"rounding": {"places": 3}}, "`rounding` names 'places', which is no part"),
    ({"rounding": {"decimals": 40}}, "rounding is"), ({"rounding": {"share": {"digits": 0}}}, "rounding is"),
    ({"setup": "x = 1"}, "`setup` is only for an `expression` item"),
    ({"require": ["a b"]}, "`require` is a list of Python expressions"),
    ({"unreachable": [{"at": "line 3", "reason": "why"}]}, "`unreachable` is a list of"),
    ({"unreachable": [{"at": "3:4", "reason": " "}]}, "`unreachable` is a list of"),
])
def test_the_shape_of_an_entry(book: Book, change: dict[str, Any], fragment: str) -> None:
    book.items["F1-p01"]["entry"] |= change
    assert any(fragment in error for error in book.errors("F1-p01"))


@pytest.mark.parametrize("name", ["globals", "locals", "vars", "exec", "eval", "setattr", "delattr", "__import__"])
def test_nothing_reaches_around_its_scope(book: Book, name: str) -> None:
    item = book.items["F1-p02"]
    item["entry"] |= {"setup": f"x = {name}", "require": [f"{name}('a') is None"]}
    item["row"]["answers"][0]["observe"] += f" if {name} else 0"
    errors = book.errors("F1-p02")
    for where in ("`require`", "`setup`", "`observe`"):
        assert any(error.startswith(f"{where} may not use `{name}`") for error in errors), errors


def test_setup_runs_after_the_arguments(book: Book) -> None:
    item = book.items["F1-p02"]
    for values in item["entry"]["sets"]:
        values["raw"] = values.pop("data")
    item["entry"]["setup"] = "data = raw * 1.24"
    assert book.errors("F1-p02") == []
    item["entry"]["setup"] = "data ="
    only(book.errors("F1-p02"), "`setup` is not Python")


def test_rounding_goes_to_the_item_or_to_one_part(book: Book) -> None:
    book.write()
    split = cc.cp.split_statement([text for kind, text in PROGRAM["statement"] if kind == CODE],
                                  [text for kind, text in PROGRAM["solution"] if kind == CODE])
    row = PROGRAM["row"]
    cases = cc.build_cases(row, {**PROGRAM["entry"], "rounding": {"share": {"digits": 3}}}, split)
    assert [part.rounding.digits for part in cases[1].parts] == [None, 3]
    cases = cc.build_cases(row, {**PROGRAM["entry"], "rounding": {"decimals": 2}}, split)
    assert {part.rounding.decimals for case in cases for part in case.parts} == {2}
    assert [case.set for case in cases] == [1, 2, 3, 4]


# --- the reference -----------------------------------------------------------------------------------


def test_the_reference_must_run(book: Book) -> None:
    solve(book.items["F1-p03"], 0, "marks = ", "early = 1 / 0\nmarks = ")
    errors = book.errors("F1-p03")
    assert any("the reference program stops: ZeroDivisionError" in error for error in errors)
    assert any("the reference gives no sound value: not-reached" in error for error in errors)


def test_a_reference_of_the_wrong_type_fails(book: Book) -> None:
    book.items["F1-p03"]["row"]["answers"][0]["strict"] = "integer"
    only(book.errors("F1-p03"), "This answer must be a whole number")


def test_a_reference_over_the_size_limit_fails(book: Book) -> None:
    solve(book.items["F1-p03"], 0, "23, 5", "23, 5000")
    only(book.errors("F1-p03"), "This answer holds 5,000 values")


def test_a_predicate_must_be_true(book: Book) -> None:
    answer = book.items["F1-p03"]["row"]["answers"][0]
    answer |= {"observe": "np.shape(marks) == (6,)", "predicate": True}
    only(book.errors("F1-p03"), "a predicate must be True on the reference")


def test_an_input_is_assigned_once_and_alike(book: Book) -> None:
    solve(book.items["F1-p01"], 3, "limit = 3.5\n", "limit = 3.5\nlimit = 3.5\n")
    only(book.errors("F1-p01"), "the solution does not assign an input exactly once")


def test_require_must_hold_in_every_set(book: Book) -> None:
    entry = book.items["F1-p01"]["entry"]
    entry["require"] = ["abs(limit - 4.1) > 1e-3"]
    only(book.errors("F1-p01"), "set 3 breaks a `require`")
    entry["require"] = ["nothing > 0"]
    assert all("`require` raises NameError" in error for error in book.errors("F1-p01"))


@pytest.mark.parametrize(("text", "ok"), [
    ("abs(gaps[0] - gaps[1]) > 0", True), ("np.sort(gaps)[1] > 2 * np.sort(gaps)[0]", True),
    ("share > 0", True), ("gaps[0] > limit", True), ("gaps[0] < gaps[1]", False),
    ("gaps[0] - share > 0", False), ("share < gaps.max()", False), ("np.less(share, gaps).all()", False),
    ("share > 0 and gaps[0] < 0", False), ("share > 0; gaps[0] < 0", False), ("max(share, gaps[0]) == share", False),
    ("np.argmax([share, gaps[0]]) == 0", False), ("abs(share) > 1 and abs(gaps[0]) > 1", True),
    ("gaps.max() > 2 * gaps.min()", True), ("share != gaps[0]", True), ("np.max(gaps) > 0", True),
    ("np.sort([share, gaps[0]])[0] > 0", True), ("0 < share < 1", True), ("max(gaps) == share", False),
])
def test_require_names_no_direction(text: str, ok: bool) -> None:
    """Two results may be compared with each other, or each with a constant, only without a direction."""
    entry = {"require": text.split("; ")}
    assert (cc.direction_errors(entry, {"gaps", "share"}) == []) == ok


def test_a_direction_fails_in_set_c_and_not_in_set_a(book: Book) -> None:
    item = book.items["F1-p01"]
    item["entry"]["require"] = ["share < gaps[0] + 99"]
    item["set"] = "A"
    assert book.errors("F1-p01") == []
    item["set"] = "C"
    item["entry"]["require"] = ["share < gaps[0] + 1000"]
    assert any("orders more than one result" in error for error in book.errors("F1-p01"))


# --- values ------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("marks", "fragment"), [
    ("np.array([0.2000005, 0.7])", "at a rounding boundary"), ("np.array([4e-8, 0.7])", "rounded to zero"),
    ("np.array([5000.3, 0.7])", "too large for its decimals"),
])
def test_risky_numbers(book: Book, marks: str, fragment: str) -> None:
    item = book.items["F1-p03"]
    solve(item, 0, "np.linspace(0, 23, 5)", marks)
    item["mistakes"] = [("typed wrong", "0.7", "0.8")]
    only(book.errors("F1-p03"), fragment)
    item["entry"]["rounding"] = {"digits": 6} if "2000005" not in marks else {"decimals": 4}
    assert book.errors("F1-p03") == []


def test_a_part_must_differ_between_sets(book: Book) -> None:
    solve(book.items["F1-p01"], 3, "gaps.mean() / limit", "0.25 + 0 * gaps.mean() / limit")
    assert "part 'share': the same value in every set" in book.errors("F1-p01")


def flag(book: Book, name: str, answer: int, **changes: Any) -> None:
    row = book.items[name]["row"]["answers"][answer]
    for key, value in changes.items():
        if value is None:
            row.pop(key, None)
        else:
            row[key] = value


def test_a_lone_number_needs_its_flag(book: Book) -> None:
    flag(book, "F1-p01", 2, scalar=None)
    errors = book.errors("F1-p01")
    assert len(errors) == 3 and all("not flagged `scalar`" in error for error in errors)
    book.items["F1-p01"]["set"] = "A"
    assert book.errors("F1-p01") == []


def test_a_label_or_a_few_whole_numbers_need_their_flag(book: Book) -> None:
    item = book.items["F1-p01"]
    solve(item, 2, "np.abs(a - b)", "np.abs(np.round(a) - np.round(b))")
    item["mistakes"] = [("no absolute value", "np.abs(np.round(a) - np.round(b))", "np.round(a) - np.round(b)")]
    errors = [error for error in book.errors("F1-p01") if "`enumerable`" in error or "`combi" in error]
    assert any("set 1: Set C: under the printed data" in error for error in errors)
    assert any("set 2: the value is a label or a few whole numbers" in error for error in errors)
    flag(book, "F1-p01", 0, combinations=2e9)
    flag(book, "F1-p01", 1, combinations=2e9)
    assert not [error for error in book.errors("F1-p01") if "`enumerable`" in error or "`combi" in error]


def test_a_short_array_under_the_printed_data_fails(book: Book) -> None:
    flag(book, "F1-p01", 0, observe="gaps[:7]")
    only(book.errors("F1-p01"), "an array of 8 numbers")


def test_equal_results_are_told(book: Book) -> None:
    book.items = {"F1-p02": book.items["F1-p02"]}
    book.items["F1-p02"]["entry"]["sets"][1] = {"data": "np.array([4.0, 2.5, 8.0])", "scale": "[1.0, 1.0, 5.0]"}
    solve(book.items["F1-p02"], 0, "v.max() - v.min()", "(v * w).sum() / w.sum() + (len(set(w)) - 2) * v.max()")
    report = book.check()
    assert any("entries 0 and 1 of part 'spread' are equal in set 3" in warning
               for warning in report.warnings), (report.warnings, report.errors)


# --- inputs ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("source", ["np.linspace(3.7, 0.4, 9)", "np.linspace(0.4, 3.7, 9)[::-1].copy()"])
def test_each_input_differs_from_its_printed_value(book: Book, source: str) -> None:
    item = book.items["F1-p01"]
    item["entry"]["sets"][0] = {"a": "np.linspace(0.3, 1.9, 9)", "b": source, "limit": "2.6"}
    only(book.errors("F1-p01"), "set 2: `b` equals its printed value")
    item["set"] = "A"
    assert book.errors("F1-p01") == []


def test_predicates_may_use_a_printed_value(book: Book) -> None:
    item = book.items["F1-p01"]
    item["entry"]["sets"][0]["limit"] = "3.5"
    only(book.errors("F1-p01"), "`limit` equals its printed value")
    flag(book, "F1-p01", 1, observe="np.all(np.asarray(gaps) >= 0) and np.allclose(np.square(gaps), (a - b) ** 2)",
         predicate=True)
    flag(book, "F1-p01", 2, observe="np.isclose(share * limit, np.mean(gaps), atol=1e-9)", predicate=True, scalar=None,
         survives={"gaps.reversed": "A mean has no order."})
    assert book.errors("F1-p01") == []


def test_two_sets_differ(book: Book) -> None:
    sets = book.items["F1-p01"]["entry"]["sets"]
    sets[1] = dict(sets[2])
    assert "sets 3 and 4 have the same inputs" in book.errors("F1-p01")


@pytest.mark.parametrize(("name", "source", "fragment"), [
    ("data", "readings", "`data` equals the statement's `readings`"),
    ("data", "np.array([4.0, 9.5, 7.25])", "`data` equals the statement's `readings`"),
    ("scale", "[weight for weight in weights]", "`scale` equals the statement's `weights`"),
])
def test_an_argument_is_none_of_the_statements_data(book: Book, name: str, source: str, fragment: str) -> None:
    book.items["F1-p02"]["entry"]["sets"][0][name] = source
    only(book.errors("F1-p02"), fragment)


def test_every_input_is_read(book: Book) -> None:
    item = book.items["F1-p01"]
    solve(item, 3, " / limit", " / 1.5")
    assert "nothing reads the input `limit`" in book.errors("F1-p01")
    for number, values in enumerate(book.items["F1-p01"]["entry"]["sets"]):
        values["limit"] = f"{number}.75"
    other = Book(book.root.parent.parent / "two")
    for number, values in enumerate(other.items["F1-p02"]["entry"]["sets"]):
        values["spare"] = f"{number}.75"
    only(other.errors("F1-p02"), "nothing reads the input `spare`")


@pytest.mark.parametrize(("one", "two", "same"), [
    ("np.arange(3)", "[0, 1, 2]", True), ("np.arange(3)", "np.arange(3.0)", True), ("[1, 'a']", "[1, 'b']", False),
    ("np.array([np.nan])", "np.array([np.nan])", True), ("np.zeros(3)", "np.zeros((3, 1))", False),
    ("np.random.default_rng(1)", "np.random.default_rng(1)", True),
    ("np.random.default_rng(1)", "np.random.default_rng(2)", False),
    ("pd.DataFrame({'a': [1]})", "pd.DataFrame({'a': [1]})", True), ("{'a': [1]}", "{'a': np.ones(1)}", True),
    ("lambda x: x + 1", "lambda y: y + 1", True), ("lambda x: x + 1", "lambda x: x + 2", False),
    ("np.linspace(0.4, 3.7, 9)[::-1]", "np.linspace(3.7, 0.4, 9)", True), ("0.1 + 0.2", "0.3", True),
    ("1", "1.0", True), ("None", "0", False),
])
def test_same_value(one: str, two: str, same: bool) -> None:
    names = {"np": np, "pd": pd}
    assert cc.same_value(eval(one, names), eval(two, names)) is same


# --- lines and independence --------------------------------------------------------------------------


def test_every_line_runs_or_is_listed(book: Book) -> None:
    entry = book.items["F1-p01"]["entry"]
    listed = entry.pop("unreachable")
    only(book.errors("F1-p01"), "no case runs line 3:4 of the solution: `verdict = 'odd'`")
    entry["unreachable"] = [*listed, {"at": "3:6", "reason": "It never happens."}]
    only(book.errors("F1-p01"), "`unreachable` lists 3:6, but a case runs line 3:6")
    entry["unreachable"] = [{"at": "3:3-6", "reason": "One range may not cover it."}]
    assert book.errors("F1-p01") == [
        f"`unreachable` lists 3:3-6, but a case runs line 3:{line}" for line in (3, 6)]
    entry["unreachable"] = [{"at": "3:5", "reason": "An `else` is no statement."}]
    assert any("3:5 is no statement" in error for error in book.errors("F1-p01"))


def test_a_branch_that_only_an_error_reaches_counts_when_demanded(book: Book) -> None:
    flag(book, "F1-p02", 1, observe="spread(np.asarray(data), scale)[1] > 0", raises=None, predicate=True)
    errors = book.errors("F1-p02")
    assert any("no case runs line 0:8" in error for error in errors), errors


def test_statements_that_leave_no_trace_are_not_asked_for() -> None:
    source = ("'''Doc.'''\ndef f(x):\n    '''Doc.'''\n    global y\n    while True:\n        try:\n"
              "            pass\n        finally:\n            y = (1 +\n                 x)\n        break\n"
              "    n: int\n    return y\nf(1)\n")
    found: set[int] = set()
    with cc._lines_run(found):
        exec(compile(source, cc.cp.EDITOR_FILE, "exec"), {})  # noqa: S102
    spans = list(cc._statements(cc.ast.parse(source).body))
    assert spans == [(2, 2), (5, 5), (9, 10), (13, 13), (14, 14)]
    assert all(found & set(range(first, last + 1)) for first, last in spans)


def test_runs_must_not_depend_on_each_other(book: Book) -> None:
    solve(book.items["F1-p01"], 2, "gaps = np.abs(a - b)",
          ("import json\njson.kept = getattr(json, 'kept', 0) + 1\n"  # numpy itself is put back
           "gaps = np.abs(a - b) + json.kept"))
    try:
        errors = book.errors("F1-p01")
    finally:
        del json.kept
    assert any("another value in reverse order" in error for error in errors)
    assert any("another value alone" in error for error in errors)


# --- bans, lists, mutants, mistakes ------------------------------------------------------------------


def test_a_ban_must_spare_the_reference_and_the_starter(book: Book) -> None:
    item = book.items["F1-p01"]
    solve(item, 4, "assert gaps.shape == (9,)", "for gap in gaps:\n    assert gap >= 0")
    only(book.errors("F1-p01"), "`forbid` hits the reference solution: Line")
    item["row"]["forbid"] = [{"banned": ["np.linalg"], "scope": "editor"}]
    assert book.errors("F1-p01") == []
    ask(item, 3, "verdict = ...", "size = np.linalg.norm(a)\nverdict = ...")
    only(book.errors("F1-p01"), "`forbid` hits the starter")


def test_a_list_must_pass(book: Book) -> None:
    flag(book, "F1-p01", 0, observe="gaps[None, :]")
    only(book.errors("F1-p01"), "set 1: a list in place of an array does not pass")
    flag(book, "F1-p01", 0, observe="np.asarray(gaps)[None, :]")
    assert book.errors("F1-p01") == []
    flag(book, "F1-p01", 0, observe="gaps[None, :]", container="array")
    assert "set 1: a list" not in "".join(book.errors("F1-p01"))
    ask(book.items["F1-p01"], 0, "the array ", "")
    assert any("asks for no array, shape or dtype" in error for error in book.errors("F1-p01"))


def test_a_function_that_returns_a_list_must_pass(book: Book) -> None:
    item = book.items["F1-p02"]
    solve(item, 0, "v.max() - v.min()", "(v * w)")
    item["row"]["answers"][0] |= {"observe": "spread(np.asarray(data), scale)[1].sum()", "scalar": True}
    item["mistakes"] = [("squared", "(v * w)\n", "(v * w * w)\n"), ("added", ", (v * w)", ", (v + w)")][1:]
    errors = book.errors("F1-p02")
    assert len(errors) == 5 and all("a list in place of an array does not pass" in error for error in errors)


def test_a_surviving_mutant_needs_its_reason(book: Book) -> None:
    flag(book, "F1-p01", 2, observe="0 <= share < 9000", predicate=True)
    errors = book.errors("F1-p01")
    assert {error.split("`")[1] for error in errors if "the wrong value" in error} == {
        "share.zeros", "share.ones", "share.shifted"}
    reasons = dict.fromkeys(("share.zeros", "share.ones", "share.shifted"), "The part only bounds it.")
    flag(book, "F1-p01", 2, survives=reasons)
    assert book.errors("F1-p01") == []
    flag(book, "F1-p01", 0, survives={"gaps.reversed": "It does not matter."})
    only(book.errors("F1-p01"), "`survives` lists `gaps.reversed`, which the part rejects")


def test_a_function_may_not_return_its_argument(book: Book) -> None:
    item = book.items["F1-p02"]
    solve(item, 0, "return (v * w).sum() / w.sum(), v.max() - v.min()", "return v * w.sum()")
    item["row"]["answers"][0] |= {"observe": "len(spread(np.asarray(data), scale)) == 3", "predicate": True}
    del item["row"]["answers"][0]["strict"]
    assert any("`spread.first-argument` passes" in error for error in book.errors("F1-p02"))


@pytest.mark.parametrize(("value", "mutant", "wrong"), [
    ("np.array([1.5, 2.5])", "zeros", "np.zeros(2)"), ("np.array([1, 2])", "ones", "np.ones(2, int)"),
    ("np.array([[1, 2], [3, 4]])", "reversed", "np.array([[3, 4], [1, 2]])"), ("[1, 2.5]", "shifted", "[2, 3.5]"),
    ("(True, 3)", "zeros", "(False, 0)"), ("np.array([True, False])", "shifted", "np.array([False, True])"),
    ("{'a': np.ones(2), 'b': 'x'}", "zeros", "{'a': np.zeros(2), 'b': 'x'}"), ("2.5", "shifted", "3.5"),
    ("pd.Series([1.0, 2.0])", "reversed", "pd.Series([2.0, 1.0])"),
])
def test_mutants_keep_the_type(value: str, mutant: str, wrong: str) -> None:
    names = {"np": np, "pd": pd}
    right, expected = eval(value, names), eval(wrong, names)
    found = cc.mutate(right, mutant)
    assert type(found) is type(right) and cc.same_value(found, expected)
    assert getattr(found, "dtype", None) == getattr(right, "dtype", None)


@pytest.mark.parametrize("value", ["'text'", "None", "2.5"])
def test_some_mutants_do_not_apply(value: str) -> None:
    right = eval(value)
    assert cc._wrong(right, "reversed", ()) is right


def test_each_item_has_a_mistake_that_is_caught(book: Book) -> None:
    item = book.items["F1-p01"]
    item["mistakes"] = []
    only(book.errors("F1-p01"), "no authored mistake")
    item["mistakes"] = [("harmless", "np.abs(a - b)", "np.abs(b - a)")]
    only(book.errors("F1-p01"), "mistake 'harmless': every part still has its right value")
    item["mistakes"] = [("only a crash", "np.abs(a - b)", "np.abs(a - nothing)")]
    only(book.errors("F1-p01"), "every part still has its right value")
    item["mistakes"] = [("absent", "np.sign(a)", "a")]
    only(book.errors("F1-p01"), "is in the reference 0 times")


def test_mistakes_are_read_and_never_run(tmp_path: Path) -> None:
    path = tmp_path / "F1.py"
    path.write_text("raise SystemExit\nMISTAKES = {'F1-p01': [('what', 'old', 'new')]}\n")
    assert cc.read_mistakes(path) == {"F1-p01": [("what", "old", "new")]}
    for text in ("MISTAKES = dict()", "OTHER = {}", "MISTAKES = {'F1-p01': [('a', 'b')]}", "MISTAKES = ("):
        path.write_text(text)
        with pytest.raises(cc.CasesError):
            cc.read_mistakes(path)


def test_a_mistake_for_no_item_is_told(book: Book) -> None:
    book.write()
    (book.mistakes / "F1_alpha.py").write_text("MISTAKES = {'F1-p09': []}")
    report = cc.check_cases(book.root, item="F1-p03", jobs=0, mistakes=book.mistakes)
    assert any("F1-p09: `mistakes` has no such item" in error for error in report.errors)


# --- leaks -------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("change", "where"), [
    ({"require": ["abs(share) < 8800"]}, "leak in require: literal 8800"),
    ({"unreachable": [{"at": "3:4", "reason": "Only then is `verdict = 'odd'` right."}]}, "leak in unreachable"),
    ({"sets": [{**PROGRAM["entry"]["sets"][0], "limit": "8800 / 1000"}, *PROGRAM["entry"]["sets"][1:]]},
     "leak in set 2, limit: literal 8800"),
])
def test_a_planted_leak(book: Book, change: dict[str, Any], where: str) -> None:
    item = book.items["F1-p01"]
    item["entry"] |= change
    assert any(where in error for error in book.errors("F1-p01"))
    item["set"] = "A"
    assert not any("leak" in error for error in book.errors("F1-p01"))


def test_a_leak_in_setup(book: Book) -> None:
    item = book.items["F1-p02"]
    item["entry"]["setup"] = "spare = (data * 3).sum()\nlimit = 'lengths'"
    assert any("leak in setup: literal 'lengths'" in error for error in book.errors("F1-p02"))


def test_small_whole_numbers_are_data(book: Book) -> None:
    solve(book.items["F1-p01"], 3, "8800", "8800 + 77")
    book.items["F1-p01"]["entry"]["sets"][0]["limit"] = "2.6 * 77 / 70"
    assert book.errors("F1-p01") == []


# --- a real item --------------------------------------------------------------------------------------


def test_a_real_item_through_the_whole_check(tmp_path: Path) -> None:
    """F1-p01 with trial inputs: the published cases are a later plan's."""
    root = ROOT / "aio-ml"
    item = pilot.ITEMS["F1-p01"]
    row = next(row for _unit, name, row in pa._rows(pa.load_table(root), "items", "id") if name == "F1-p01")
    path = root / item.path
    result = cc.check_item(cc.Task(
        "F1-p01", "A", row, {"sets": item.sets}, str(path), str(path.with_name("p01_solution.ipynb")),
        str(root), [(what, old, new) for what, old, new, _parts in item.wrong]), tmp_path)
    assert result.errors == []


def test_a_check_that_takes_too_long_is_stopped(book: Book) -> None:
    book.items = {"F1-p03": book.items["F1-p03"]}
    solve(book.items["F1-p03"], 0, "marks = ", "while True:\n    pass\nmarks = ")
    book.write()
    cases = cc.load_cases(book.unit / cc.FILE)
    (task,), _errors = cc.unit_tasks(book.root, cases, yaml.safe_load(
        (book.root / pa.AUDIT_PATH).read_text()), book.mistakes)
    result, = cc.run_tasks([task], jobs=1, timeout=4)
    assert result.errors == ["the checks take longer than 4 s"]


# --- the first code review (codex, gate 7) -------------------------------------------------------------


def test_a_program_cannot_outlive_its_deadline(book: Book, tmp_path: Path) -> None:
    """It catches everything, and starts a child that would go on; the next item is still checked."""
    flag_file = tmp_path / "child"
    book.items = {name: book.items[name] for name in ("F1-p01", "F1-p03")}
    solve(book.items["F1-p03"], 0, "marks = ", (
        f"import subprocess\nchild = subprocess.Popen(['sleep', '60'])\n"
        f"open({str(flag_file)!r}, 'w').write(str(child.pid))\n"
        "while True:\n    try:\n        while True:\n            pass\n    except BaseException:\n        pass\n"
        "marks = "))
    started = time.monotonic()
    report = book.check(jobs=1, timeout=6)
    assert time.monotonic() - started < 40
    assert report.errors == ["F1-p03: the checks take longer than 6 s"]
    child = int(flag_file.read_text())
    for _ in range(50):
        if not Path(f"/proc/{child}").exists() or " Z " in Path(f"/proc/{child}/stat").read_text():
            break
        time.sleep(0.1)
    else:
        pytest.fail("the item's own child still runs")
    assert not list(Path(tempfile.gettempdir()).glob(f"{cc.FOLDER_PREFIX}{os.getpid()}-*"))


def test_a_worker_that_dies_is_an_error(book: Book) -> None:
    solve(book.items["F1-p03"], 0, "marks = ", "import os\nos._exit(3)\nmarks = ")
    book.items = {"F1-p03": book.items["F1-p03"]}
    assert book.check(jobs=1).errors == ["F1-p03: the check's process died (exit status 3)"]


def test_the_manifest_the_table_and_the_cases_agree(book: Book) -> None:
    book.write()
    path = book.unit / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text())
    rows = manifest["practice"]
    write_yaml(path, {**manifest, "practice": rows[1:]})
    report = cc.check_cases(book.root, jobs=0, mistakes=book.mistakes)
    only(report.errors, "F1-p01: the manifest does not list it")
    write_yaml(path, {**manifest, "practice": [*rows, rows[2]]})
    report = cc.check_cases(book.root, jobs=0, mistakes=book.mistakes)
    only(report.errors, "F1-p03: the manifest lists it 2 times")


def test_a_list_must_pass_in_every_set(book: Book) -> None:
    item = book.items["F1-p01"]
    flag(book, "F1-p01", 1, observe="gaps if len(gaps) != 6 else gaps.ravel()")
    only(book.errors("F1-p01"), "set 4: a list in place of an array does not pass")
    assert item["entry"]["sets"][2]["a"].endswith("6)")


@pytest.mark.parametrize(("value", "needs"), [
    ("[1, 2, 3, 4, 5, 6, 7.5]", True), ("[1.5, 2, 3, 4, 5, 6.5]", False), ("[0.5, 0.25]", False),
    ("[1.5]", True), ("[1, 2, 3, 4, 5, 6, 7, 8]", False), ("['a', 0.5]", True),
])
def test_a_mostly_whole_short_array_needs_its_flag(book: Book, value: str, needs: bool) -> None:
    check = cc.ItemCheck.__new__(cc.ItemCheck)
    check.task = cc.Task("F1-p01", "C", {}, {}, "", "", "", [])
    check.parts, check.result = [{"what": "gaps"}], cc.Result("F1-p01")
    check.cases = [cc.cp.Case(2, (cc.cp.Part(0, "gaps"),))]
    check.plausible(0, 2, eval(value))
    assert bool(check.result.errors) == needs


def test_every_result_that_a_part_reads_is_mutated(book: Book) -> None:
    flag(book, "F1-p01", 1, observe="gaps + 0 * share")
    errors = book.errors("F1-p01")
    assert {error.split("`")[1] for error in errors} == {"share.zeros", "share.ones", "share.shifted"}


@pytest.mark.parametrize(("value", "mutant"), [
    ("pd.Series([True, False])", "zeros"), ("pd.Series(['a', 'b'])", "zeros"),
    ("pd.Series([1, None], dtype=object)", "shifted"), ("np.array(['a', 'b'])", "ones"),
])
def test_a_mutant_of_another_type_is_not_tried(value: str, mutant: str) -> None:
    right = eval(value, {"np": np, "pd": pd})
    wrong = cc._wrong(right, mutant, ())
    assert wrong is right or cc.same_type(wrong, right)


@pytest.mark.parametrize(("one", "two", "same"), [
    ("np.ones(2)", "np.ones(2, int)", False), ("np.ones(2)", "np.zeros(3)", True), ("1", "1.0", False),
    ("pd.Series([1])", "pd.Series([1.0])", False), ("[1, 2.0]", "[3, 4.0]", True), ("[1, 2.0]", "[3.0, 4.0]", False),
    ("pd.DataFrame({'a': [1]})", "pd.DataFrame({'a': [2]})", True), ("(1,)", "[1]", False),
    ("pd.Series([1, None], dtype=object)", "pd.Series([2.0, np.nan], dtype=object)", False),
])
def test_same_type(one: str, two: str, same: bool) -> None:
    names = {"np": np, "pd": pd}
    assert cc.same_type(eval(one, names), eval(two, names)) is same


def test_a_missing_table_is_a_failure(book: Book) -> None:
    book.write()
    (book.root / pa.AUDIT_PATH).unlink()
    report = cc.check_cases(book.root, jobs=0, mistakes=book.mistakes)
    assert (report.ok, len(report.errors)) == (False, 1)


def test_odd_files_are_reported(book: Book) -> None:
    book.write()
    path = book.unit / cc.FILE
    text = path.read_text()
    path.write_text(text.replace("cases_version: 1", "cases_version: true"))
    with pytest.raises(cc.CasesError, match="cases_version must be 1"):
        cc.load_cases(path)
    path.write_bytes(b"unit: \xff\xfe")
    with pytest.raises(cc.CasesError, match="cannot read the file"):
        cc.load_cases(path)
    assert "cannot read the file" in cc.check_cases(book.root, jobs=0).errors[0]


def test_a_tuple_of_arrays_of_unequal_length_is_counted_and_compared() -> None:
    value = (np.arange(4), np.arange(6), 1.5)
    assert cc._numbers(value) == 11
    assert cc._kind(value) == cc._kind([1, 2]) == "array"
    assert cc._kind(np.array(3)) == "number"


def test_a_checklist_answer_that_a_part_reads_needs_no_presence(book: Book) -> None:
    item = book.items["F1-p01"]
    name = item["row"]["names"][0]
    assert any(name in part["observe"] for part in pa._parts(item["row"]))
    unread = "the_note"
    item["row"]["names"] = [*item["row"]["names"], unread]
    item["row"]["answers"] += [{"what": f"{name}, and its shape", "place": "checklist"},
                               {"what": f"{unread}, in words", "place": "checklist"}]
    book.items = {"F1-p01": item}
    warned = [text for text in book.check().warnings if "`presence`" in text]
    assert len(warned) == 1 and f"`{unread}`" in warned[0]


def test_an_observe_that_compares_a_function_with_is_says_so() -> None:
    functions = {"score", "helper"}
    said = cc.identity_errors("table['f'] is score and np.isclose(score(1), 2)", functions)
    assert len(said) == 1 and "`score`" in said[0] and "what it returns" in said[0]
    assert cc.identity_errors("helper is not made.func", functions)
    for fine in ("score(x) is not x", "score is not None", "ok is True", "type(score(1)) is int", "score == made"):
        assert cc.identity_errors(fine, functions) == [], fine


def test_a_constrained_part_does_not_hide_another_from_the_list_variant(book: Book) -> None:
    row = book.items["F1-p01"]["row"]
    row["answers"] += [{"what": "gaps as an array of floats", "place": "part", "observe": "gaps",
                        "under": "substituted", "strict": "float64"},
                       {"what": "the mean gap", "place": "part", "observe": "gaps.mean() + gaps[0]",
                        "under": "substituted", "scalar": True}]
    errors = book.errors("F1-p01")
    assert any("a list in place of an array does not pass" in text and "the mean gap" in text
               for text in errors)
    row["answers"][-1]["observe"] = "np.mean(gaps) + gaps[0]"
    assert book.errors("F1-p01") == []


def test_require_holds_on_the_printed_inputs_without_a_printed_part(book: Book) -> None:
    item = book.items["F1-p01"]
    item["row"]["answers"] = [part for part in item["row"]["answers"] if part.get("under") != "printed"]
    assert book.errors("F1-p01") == []
    item["entry"]["require"] = ["len(a) < 9"]  # the printed `a` has nine numbers
    assert book.errors("F1-p01") == ["set 1 breaks a `require`: len(a) < 9"]


def test_a_first_argument_of_another_type_is_no_mutant() -> None:
    right = np.array([1.0, 2.0])
    assert cc._wrong(right, "first-argument", ([3.0, 4.0],)) is right
    assert cc._wrong(right, "first-argument", (np.array([3, 4]),)) is right
    other = np.array([3.0, 4.0])
    assert cc._wrong(right, "first-argument", (other,)) is other


def test_a_part_is_graded_with_its_builtins_taken(book: Book, monkeypatch: pytest.MonkeyPatch) -> None:
    row = book.items["F1-p01"]["row"]
    row["answers"].append({"what": "the total gap", "place": "part", "observe": "sum(gaps) + max(gaps)",
                           "under": "substituted", "scalar": True,
                           "survives": {"gaps.reversed": "A sum has no order."}})
    assert book.errors("F1-p01") == []
    scope = cc.cp.Session.scope  # and as it was before the gate, over all the student's globals
    monkeypatch.setattr(cc.cp.Session, "scope", lambda self, run, case: {
        **scope(self, run, case), **{name: run.namespace[name] for name in ("sum", "max") if name in run.namespace}})
    errors = book.errors("F1-p01")
    assert errors and all("the total gap" in text and "a student's own `max` or `sum`" in text for text in errors)


INDEPENDENT = """limit = 3.5
gaps = abs(a - b)
share = float(sum(gaps)) / len(gaps) / limit
verdict = "any"
"""


def _solutions(book: Book, code: str, item: str = "F1-p01") -> list[str]:
    folder = book.mistakes.parent / "independent"
    folder.mkdir(exist_ok=True)
    (folder / "F1_alpha.py").write_text(f"SOLUTIONS = {{{item!r}: [('a tester', {code!r})]}}\n")
    book.items = {"F1-p01": book.items["F1-p01"]}
    return book.check(independent=folder).errors


@pytest.mark.parametrize(("old", "new", "said"), [
    ("", "", ""), ("abs(a - b)", "a - b", "part 'gaps', set 1: not the reference's value"),
    ("float(sum(gaps))", "sum(g for g in gaps)", ""),
    ("limit = 3.5\n", "limit = 3.5\nfor g in a: pass\n", "Line 2"),
    ('verdict = "any"\n', "", "`verdict` is not set yet"), ('"any"', "3", "`verdict` must be text"),
    ("limit = 3.5\n", "limit = 3.6\n", "line that sets `limit` was changed"),
    ("gaps = abs", "open('data/none.csv')\ngaps = abs", "FileNotFoundError")])
def test_an_independent_solution_passes_everything(book: Book, old: str, new: str, said: str) -> None:
    errors = _solutions(book, INDEPENDENT.replace(old, new) if old else INDEPENDENT)
    assert bool(errors) is bool(said), errors
    assert all("the independent solution 1 (a tester)" in text for text in errors)
    assert not said or any(said in text for text in errors), errors


def test_the_solutions_file_is_a_literal_for_items_with_cases(book: Book) -> None:
    assert any("no such item with cases" in text for text in _solutions(book, INDEPENDENT, "F1-p09"))
    (book.mistakes.parent / "independent" / "F1_alpha.py").write_text("SOLUTIONS = make()\n")
    assert any("must be a literal" in text for text in book.check(
        independent=book.mistakes.parent / "independent").errors)


def _disclosing(book: Book, observe: str, *, under: str = "substituted", set_: str = "B", more: str = "",
                shown: str = "", **fields: Any) -> list[str]:
    item = book.items["F1-p01"]
    item["set"] = set_
    solve(item, 2, "gaps = np.abs(a - b)", f"gaps = np.abs(a - b)\nchosen = int(np.argmax(gaps)) + 1\n"
          f"wide = [int(g > 4) for g in gaps]\nlabel = 'wide'{more}")
    item["row"]["names"] = [*item["row"]["names"], "chosen", "wide", "label"]
    item["row"]["answers"].append({"what": "a test", "place": "part", "observe": observe, "under": under,
                                   "predicate": True, **fields})
    if shown:
        item["statement"][0] = (item["statement"][0][0], item["statement"][0][1] + f"\n\nNote `{shown}`.")
    return [text for text in book.errors("F1-p01") if "a test" in text
            and ("works out" in text or "few plausible" in text)]


@pytest.mark.parametrize(("observe", "said"), [
    ("np.allclose(gaps, np.abs(a - b))", "`np.abs(a - b)` in its `observe` works out the answer `gaps`"),
    ("np.allclose(gaps, (lambda v: v)(np.abs(np.subtract(b, a))))", "works out the answer `gaps`"),
    ("np.allclose(gaps - gaps[0], [g - gaps[0] for g in gaps])", ""), ("gaps.min() >= 0", ""),
    ("chosen > 0", "reads `chosen`"), ("label == 'wide' or len(label) > 0", "reads `label`"),
    ("len(wide) == len(gaps)", "reads `wide`")])
def test_an_observe_may_not_give_an_answer_away(book: Book, observe: str, said: str) -> None:
    errors = _disclosing(book, observe)
    assert (len(errors) == 1 and said in errors[0]) if said else errors == [], errors


def test_what_an_observe_may_say(book: Book) -> None:
    fresh = copy.deepcopy(book.items)
    assert _disclosing(book, "np.allclose(gaps, np.abs(a - b))", shown="np.abs(a - b)") == []
    book.items = copy.deepcopy(fresh)
    assert _disclosing(book, "chosen > 0", set_="A") == []
    book.items = copy.deepcopy(fresh)
    assert _disclosing(book, "chosen > 0", property="Every number from 1 passes.") == []


def test_a_property_is_a_reason_on_a_predicate() -> None:
    part = {"what": "x", "place": "part", "observe": "x > 0", "under": "printed"}
    assert pa._answer_errors(0, {**part, "predicate": True, "property": "Any positive number."}, "program") == []
    for bad in ({"property": "why"}, {"predicate": True, "property": True}, {"predicate": True, "property": " "}):
        assert any("`property`" in text for text in pa._answer_errors(0, {**part, **bad}, "program"))


def test_an_answer_that_the_statement_sets_is_no_secret(book: Book) -> None:
    fresh = copy.deepcopy(book.items)
    assert len(_disclosing(book, "chosen > 0 and seed > 0", more="\nseed = 12")) == 1
    row = fresh["F1-p01"]["row"]
    row["names"] = [*row["names"], "seed"]
    book.items = copy.deepcopy(fresh)
    assert any("reads `seed`" in text for text in _disclosing(book, "seed > 0", more="\nseed = 12"))
    book.items = copy.deepcopy(fresh)
    assert _disclosing(book, "seed > 0", more="\nseed = 12", shown="seed = 12") == []
    book.items = copy.deepcopy(fresh)
    assert any("reads `seed`" in text for text in _disclosing(book, "seed > 0", more="\nseed = 12", shown="seed = 13"))


def test_a_unit_without_cases_is_read_for_leaks_on_request(book: Book) -> None:
    item = book.items["F1-p01"]
    item["set"] = "B"
    flag(book, "F1-p01", 1, observe="np.allclose(gaps, np.abs(a - b))", predicate=True)
    book.write()
    (book.unit / cc.FILE).unlink()
    assert cc.check_cases(book.root, jobs=0).warnings == []
    report = cc.check_cases(book.root, jobs=0, every_unit=True)
    assert report.ok and report.errors == []
    assert [text for text in report.warnings if text.startswith("F1-alpha (no cases.yaml): F1-p01: ")
            and "works out the answer `gaps`" in text]
    assert not any("F1-p03" in text for text in report.warnings)  # Set A


def test_small_numbers_that_the_solution_holds_too_are_named(book: Book) -> None:
    """They need no reason, but a reviewer can see which they are."""
    entry = book.items["F1-p01"]["entry"]
    book.items["F1-p01"]["solution"].append((CODE, "assert len(gaps) < 41 and share < 57"))
    assert not [note for note in book.check().notes
                if "small numbers" in note]
    entry["sets"][1]["limit"] = "41"
    entry["sets"][2]["limit"] = "57.0"
    report = book.check()
    assert report.ok, report.errors
    assert [note for note in report.notes if "small numbers" in note] == [
        "small numbers of the sets that the solution holds too, and the statement does not: F1-p01 (41, 57.0)"]


@pytest.mark.parametrize(("said", "observe"), [
    ("Draw 500,000 rolls.", "len(gaps) == 500_000"), ("Draw `500_000` rolls.", "len(gaps) == 500000"),
    ("Draw $500{,}000$ rolls.", "len(gaps) == 500000"), ("Stop at 1e-6.", "share == 1e-06"),
    ("Use the weights 3,100 and 2.", "share == 100"), ("Demand .25.", "share == 0.25")])
def test_a_number_is_shown_however_it_is_written(said: str, observe: str) -> None:
    row = {"names": ["gaps", "share"]}
    assert cc.told_results(observe, [cc.audit.Cell(MD, said)], "", row) == []
    assert cc.told_results(observe, [cc.audit.Cell(MD, "Draw 7.")], "", row)


@pytest.mark.parametrize(("said", "observe", "shown"), [
    ("Add 5.", "share == -5", False), ("Start at -5.", "share == -5", True), ("Start at $-5$.", "share == -5.0", True),
    ("Start at \u22125.", "share == -5", True), ("Start at -5.", "share == 5", False), ("Take x - 5.", "share == 5", True),
    ("Take x - 5.", "share == -5", False), ("Rows 3-5.", "share == -5", False), ("- 5 rows", "share == 5", True),
    ("Set `v = np.array([2,-5])`.", "np.allclose(gaps, [2, -5])", True), ("Use 5 and 2.", "np.allclose(gaps, -np.array([2, 5]))", False),
    ("Add 5.", "abs(share + -5) < 1e-9", False), ("Add 5.", "share == +5", True), ("Add 5.", "share in (5, -5)", False)])
def test_a_number_is_shown_with_its_sign(said: str, observe: str, shown: bool) -> None:
    found = cc.told_results(observe, [cc.audit.Cell(MD, said)], "", {"names": ["gaps", "share"]})
    assert (found == []) == shown, found


@pytest.mark.parametrize(("observe", "told"), [
    ("abs(148 * p - 54) < 1e-9", True), ("148 * p == 54", True), ("np.isclose(p, 54 / 148)", True),
    ("abs(p / 54 - 1 / 148) < 1e-9", True), ("abs(p - 54) < 1e-9", False), ("abs(q - 54 * p) < 1e-9", False),
    ("abs(148 * share(3) - 54) < 1e-9", True), ("148 * p < 54", False), ("len(p) % 54 == 0", False)])
def test_a_test_that_can_be_solved_gives_the_answer(observe: str, told: bool) -> None:
    """The statement shows 148 and 54, but that the answer is 54 / 148 is for the student to find."""
    statement = [cc.audit.Cell(MD, "Of 148 alerts, 54 were needed, and 0 were lost.")]
    found = cc.told_results(observe, statement, "", {"names": ["p", "q"], "functions": ["share"]})
    assert [said for _name, said in found] == [f"`{observe}`, from which the answer follows"] * told
    statement.append(cc.audit.Cell(MD, "Your value must satisfy `" + observe.replace(" ", "\n") + "`."))
    assert cc.told_results(observe, statement, "", {"names": ["p", "q"], "functions": ["share"]}) == []


def test_a_row_without_cases_is_warned_of_its_literals(book: Book) -> None:
    part = book.items["F1-p01"]["row"]["answers"][2]
    part |= {"observe": "abs(8 + share - 6.25) < 1e-9", "predicate": True}
    book.write()
    (book.unit / cc.FILE).unlink()
    report = cc.check_cases(book.root, jobs=0, mistakes=book.mistakes, every_unit=True)
    said = [text for text in report.warnings if "tests the answer against" in text]
    assert len(said) == 2 and "F1-p01" in said[0] and "against 8," in said[0] and "against 6.25," in said[1]


def test_a_small_number_that_equals_an_answer_needs_a_reason(book: Book) -> None:
    solve(book.items["F1-p01"], 2, "gaps = np.abs(a - b)", "gaps = np.abs(a - b)\nchosen = 37 + 0")
    item = book.items["F1-p01"]
    item["row"]["names"] = [*item["row"]["names"], "chosen"]
    item["entry"]["sets"][0]["limit"] = "37"
    fresh = copy.deepcopy(item)
    said = [text for text in book.errors("F1-p01") if "equals the answer" in text]
    assert len(said) == 1 and "set 2, limit" in said[0] and "`chosen`" in said[0] and "37" not in said[0]
    book.items["F1-p01"] = item = copy.deepcopy(fresh)
    item["entry"]["same_number"] = "The limit is a weight, and the answer is a place in a list."
    assert book.errors("F1-p01") == []
    item["entry"]["same_number"] = ""
    assert any("`same_number` is a reason in words" in text for text in book.errors("F1-p01"))
    book.items["F1-p01"] = item = copy.deepcopy(fresh)
    item["entry"]["sets"][0]["limit"] = "38"  # in no solution
    item["entry"]["same_number"] = "Not needed."
    assert any("`same_number` excuses nothing" in text for text in book.errors("F1-p01"))


@pytest.mark.parametrize(("printed", "warned"), [
    ("np.array([3, 1, 2, 5, 4, 9, 8, 7, 6])", True), ("[3, 1, 2, 5, 4, 0, 8, 7, 6]", True),
    ("np.array([3, 1, 2, 5, 4, 9, 8, 7, 7])", False), ("np.linspace(0.1, 2.3, 9)", False)])
def test_a_printed_input_that_is_a_ranking_is_a_warning(book: Book, printed: str, warned: bool) -> None:
    item = book.items["F1-p01"]
    if "linspace" not in printed:
        solve(item, 2, "a = np.linspace(0.1, 2.3, 9)", f"a = {printed}")
        ask(item, 2, "a = np.linspace(0.1, 2.3, 9)", f"a = {printed}")
    book.items = {"F1-p01": item}
    said = [text for text in book.check().warnings if "is a ranking" in text]
    assert bool(said) is warned and all("the printed `a`" in text for text in said)


def test_what_is_a_ranking() -> None:
    assert all(map(cc._is_ranking, (np.array([2, 0, 1]), [3, 1, 2], np.array([1.0, 2.0, 3.0]), pd.Series([1, 0, 2]))))
    assert not any(map(cc._is_ranking, (np.array([2, 0, 2]), [5, 6, 7], np.eye(3), [1], "abc", 3, None, ["a", "b"],
                                        np.array([0.5, 1.5]), np.array([np.nan, 1.0]), [], (1, [2]))))
