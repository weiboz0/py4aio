"""Try-its: their form, matching, contracts and answers (plan aio-007 Phase B), kept and broken."""

from __future__ import annotations

import copy
import subprocess
import sys

import pytest
import yaml
from conftest import ROOT
from tryit_fixture import MD, SPREAD, TryItBook, cell

from tools.aio import cases as cc
from tools.aio import tryits as ti


@pytest.fixture
def book(tmp_path) -> TryItBook:
    return TryItBook(tmp_path)


def only(errors: list[str], *fragments: str) -> None:
    """Exactly one error, which has every fragment."""
    assert len(errors) == 1, errors
    for fragment in fragments:
        assert fragment in errors[0], errors


def test_a_sound_unit_passes_both_checks(book) -> None:
    taught, cased = book.teaching(), book.cases()
    assert taught.ok and not taught.warnings, (taught.errors, taught.warnings)
    assert taught.notes == ["2 units checked: 3 marked cells, 4 Try-its"]
    assert cased.ok, cased.errors
    assert "2 items checked" in cased.notes[0]  # the two programs; a verify cell runs with its notebook
    found, errors = ti.unit_tryits(book.unit)
    assert errors == []
    assert [(item.id, item.kind, item.concept) for item in found] == [
        ("t-centre", "program", "centring"), ("t-spread", "answer", "spread"),
        ("t-scale", "answer", "scale"), ("t-rank", "program", "ranking")]


# --- the form -------------------------------------------------------------------------------------------


def both(book: TryItBook, *fragments: str) -> None:
    """Both checks report it: either may be the one an author runs."""
    for report in (book.teaching(), book.cases()):
        assert any(all(fragment in error for fragment in fragments) for error in report.errors), report.errors


def test_the_tag_and_the_heading(book) -> None:
    book.find("t-centre")["metadata"] = {}
    both(book, "cell t-centre", "without the `try-it` tag")
    book.find("t-centre")["metadata"] = {"tags": ["try-it"]}
    book.find("t-centre")["source"] = "### Try it: centre\n\nSet `centred` and `width`."
    both(book, "cell t-centre", "begins `#### Try it: <title>`")
    book.find("t-centre")["source"] = "#### Try it: centre the prices"
    both(book, "cell t-centre", "has no text")


def test_the_cell_after_the_statement(book) -> None:
    book.drop("t-centre-code")
    both(book, "cell t-centre", "neither a starter code cell nor")
    book.lessons["lessons/01-first.ipynb"].insert(4, cell("x", MD, "**Your answer:**"))
    both(book, "cell t-centre", "neither a starter code cell nor")


def test_a_second_code_cell_is_no_starter(book) -> None:
    book.move(["a4"], before="a3")
    both(book, "cell t-centre", "more than one code cell follows")


def test_a_tagged_code_cell(book) -> None:
    book.find("a4")["metadata"]["tags"] = ["try-it"]
    both(book, "cell a4", "belongs on a markdown cell")


# --- the match --------------------------------------------------------------------------------------------


def test_each_place_must_have_every_tryit(book) -> None:
    book.drop("s1", "s2")
    both(book, "Try-it t-centre has no solution")


def test_an_entry_is_needed_and_may_not_be_left_over(book) -> None:
    entry = book.entries.pop("t-spread")
    both(book, "Try-it t-spread has no entry")
    book.entries |= {"t-spread": entry, "t-old": copy.deepcopy(entry)}
    both(book, "`try-its:` has t-old, which is not in the lesson")


def test_a_solution_without_a_statement(book) -> None:
    book.drop("t-spread", "t-spread-answer")
    both(book, "lesson-solutions.ipynb: Try-it t-spread is not in the lesson")


def test_order_title_and_repetition(book) -> None:
    book.solutions[1:5] = [*book.solutions[3:5], *book.solutions[1:3]]
    both(book, "not in the lesson's order")
    book.solutions[1:5] = [*book.solutions[3:5], *book.solutions[1:3]]
    book.find("s1")["source"] = "#### Try it: centre them"
    both(book, "Try-it t-centre", "'centre them'")
    book.find("s1")["source"] = "#### Try it: centre the prices"
    book.find("s3")["metadata"]["tryit"] = "t-centre"
    both(book, "has Try-it t-centre 2 times")


def test_solutions_open_with_the_units_header_and_store_no_outputs(book) -> None:
    book.solutions.pop(0)
    both(book, "the first cell is the unit's header")
    book.solutions.insert(0, cell("s0", MD, "# F2-beta — Lesson solutions"))
    book.lessons["lesson.ipynb"][0]["source"] += "\n\n**Program layer:** Round 2 extension"
    both(book, "the header has no `**Program layer:**`")
    book.solutions[0]["source"] += "\n\n**Program layer:** Round 2 extension"
    assert book.teaching().ok
    book.find("s2")["execution_count"] = 3
    both(book, "cell s2 stores outputs or an execution count")


# --- the entries ---------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("name", "change", "error"), [
    ("t-centre", {"concept": None}, "`concept` is missing"),
    ("t-centre", {"minutes": 2}, "`minutes` is a whole number from 3 to 6"),
    ("t-centre", {"minutes": 7}, "`minutes` is a whole number from 3 to 6"),
    ("t-centre", {"minutes": 4.5}, "`minutes` is a whole number from 3 to 6"),
    ("t-centre", {"check": "answer"}, "either `check: answer` or a `form`"),
    ("t-centre", {"form": "self"}, "`form` is program or expression"),
    ("t-centre", {"vary": ["prices"]}, "unknown field 'vary'"),
    ("t-centre", {"answer_format": {}}, "unknown field 'answer_format'"),
    ("t-spread", {"check": "exact"}, "`check` is answer"),
    ("t-spread", {"sets": []}, "unknown field 'sets'"),
    ("t-spread", {"answer_format": {"case": "insensitive"}}, "`answer_format` is"),
    ("t-spread", {"answer_format": {"case": "any", "hint": "A number"}}, "`answer_format` is"),
    ("t-spread", {"answer_format": {"case": "sensitive", "hint": "A number", "aliases": {}}},
     "`answer_format` is"),
])
def test_entry_shapes(book, name, change, error) -> None:
    book.entries[name].update(change)
    only(book.cases().errors, f"Try-it {name}", error)


def test_an_entry_of_the_other_kind(book) -> None:
    book.entries["t-spread"] = {**book.entries["t-centre"], "concept": "spread"}
    only(book.cases().errors, "Try-it t-spread", "the lesson has a short answer")


def test_a_tryit_has_no_checklist(book) -> None:
    book.entries["t-centre"]["answers"].append({"what": "why", "place": "checklist"})
    only(book.cases().errors, "Try-it t-centre", "only `part` answers")


@pytest.mark.parametrize(("text", "error"), [
    ("try-its: []", "`try-its` maps a Try-it's id"), ("try-its: {12345678: {}}", "quote the id 12345678"),
    ("try-its-complete: false", "`try-its-complete` is true or absent"),
])
def test_the_file(tmp_path, text, error) -> None:
    path = tmp_path / "cases.yaml"
    path.write_text(f"cases_version: 1\nunit: F2-beta\nitems: {{}}\n{text}\n", encoding="utf-8")
    with pytest.raises(cc.CasesError, match=error):
        cc.load_cases(path)


# --- the grading contract: the rules of a practice item, on an entry of its own -----------------------------------


def test_the_audits_rules_apply(book) -> None:
    del book.entries["t-centre"]["answers"][0]["observe"]
    only(book.cases().errors, "Try-it t-centre", "needs `observe`")


def test_ten_cases_are_needed(book) -> None:
    book.entries["t-centre"]["sets"].pop()
    only(book.cases().errors, "Try-it t-centre", "8 cases, fewer than 10")


def test_a_single_set_with_a_reason(book) -> None:
    entry = book.entries["t-centre"]
    del entry["sets"]
    entry["single_set"] = "the prices are fixed in the text"
    for answer in entry["answers"]:
        answer["under"] = "printed"
    assert book.cases().ok, book.cases().errors


def test_the_cases_rules_apply(book) -> None:
    book.entries["t-centre"]["sets"][1] = copy.deepcopy(book.entries["t-centre"]["sets"][0])
    only(book.cases().errors, "t-centre: sets 2 and 3 have the same inputs")


def test_a_varied_name_must_be_an_input(book) -> None:
    for values in book.entries["t-centre"]["sets"]:
        values["cost"] = values.pop("prices")
    only(book.cases().errors, "Try-it t-centre", "`vary` names 'cost', which is not an input")


def test_a_wrong_answer_must_be_caught(book) -> None:
    book.mistakes["t-centre"] = [("no change", "centred.max()", "max(centred)")]
    only(book.cases().errors, "t-centre: mistake 'no change': every part still has its right value")
    del book.mistakes["t-centre"]
    only(book.cases().errors, "t-centre: no authored mistake")


@pytest.mark.parametrize(("code", "said"), [
    ("centred = prices - sum(prices) / len(prices)\nwidth = max(centred) - min(centred)", None),
    ("centred = prices - 1\nwidth = 0.5", "not the reference's value in the independent solution 1 (a tester)"),
    ("centred = prices.oops", "in the independent solution 1 (a tester)"),
])
def test_an_independent_solution_of_a_tryit_runs(book, code, said) -> None:
    folder = book.mistakes_folder.parent / "independent"
    folder.mkdir()
    (folder / "F2_beta.py").write_text(f"SOLUTIONS = {({'t-centre': [('a tester', code)]})!r}\n", encoding="utf-8")
    errors = book.cases(independent=folder).errors
    if said is None:
        assert errors == []
    else:
        assert errors and all(error.startswith("t-centre: ") and said in error for error in errors), errors


def test_a_ban_that_hits_the_reference(book) -> None:
    book.entries["t-centre"]["forbid"] = [{"banned": ["method:mean"], "scope": "editor"}]
    assert any("`forbid` hits the reference" in error for error in book.cases().errors)


def _show_the_minimum(book) -> None:
    """The check's text holds the solution's own `prices.mean()`, which the statement does not name."""
    book.entries["t-centre"]["answers"][0]["observe"] = "centred + 0 * prices.mean()"


def test_a_text_that_ships_may_not_hold_what_only_the_solution_has(book) -> None:
    _show_the_minimum(book)
    only(book.cases().errors, "t-centre", "`program/parts/0/observe` holds expression `prices.mean()`",
         "`discloses`")


def test_a_reviewed_exception_has_its_reason(book) -> None:
    _show_the_minimum(book)
    entry = book.entries["t-centre"]
    entry["discloses"] = {"expression `prices.mean()`": "the task is to take this away; the title says so"}
    assert book.cases().ok, book.cases().errors
    entry["discloses"]["literal 41.5"] = "an old one"
    only(book.cases().errors, "t-centre", "`discloses`", "literal 41.5", "not found")
    entry["discloses"] = {"expression `prices.mean()`": " "}
    only(book.cases().errors, "t-centre", "`discloses`", "a reason")
    entry["discloses"] = ["expression `prices.mean()`"]
    only(book.cases().errors, "t-centre", "`discloses`", "a reason")


def test_a_small_number_that_only_the_solution_shows_needs_a_reason_too(book) -> None:
    book.find("s2")["source"] += "\nassert len(prices) < 41"
    book.entries["t-centre"]["sets"][0]["prices"] = "np.array([41, 2.5, 4.0, 0.25])"  # 4.0 is in the starter
    only(book.cases().errors, "t-centre", "`program/sets/0/replace/0/source` holds literal 41")
    book.entries["t-centre"]["discloses"] = {"literal 41": "one of this set's prices, and a bound in an assert"}
    assert book.cases().ok, book.cases().errors


@pytest.mark.parametrize(("test", "said"), [
    ("[str(width.dtype), width.ndim] == [\"float64\", 0]", "'float64'"), ("width.ndim in (0, 2)", "2"),
    ("[round(float(width), 1)] == [[6.25]]", "6.25"), ("bool(width > 6) == True", "True"),
    ("bool(width > 9) is False", "False"), ("bool(width > 6) != False", "False"),
    ("bool(width > 6) in (True,)", "True"), ("width.ndim == 0", "0"), ("centred.ndim == 1", "1"),
    ("abs(width - 6.25) < 1e-9", "6.25"), ("1e-9 > np.abs(148 + width - 54).max()", "148"),
    ("abs(148 - width - 54) < 1e-9", "54"), ("np.allclose(centred, [6.25, 8], atol=1e-9)", "6.25"),
    ("np.array_equal(centred, np.array([6.25, 8]))", "8"), ("np.isclose(width, 25 - 4)", "25"),
    ("148 + width == 54", "148"), ("np.sum(np.abs(centred - 6.25)) <= 1e-6", "6.25")])
def test_a_test_does_not_say_what_the_answer_is(book, test, said) -> None:
    """The page gets the text of a test: a result that it compares with must stand in the statement."""
    part = book.entries["t-centre"]["answers"][1]
    part |= {"observe": test, "predicate": True}
    assert any(f"compares with {said}, which the statement does not show" in error for error in book.cases().errors)


def test_a_truth_value_in_the_statement_frees_no_test_for_it(book) -> None:
    book.find("t-centre")["source"] += " `wide` is `True` when `width` is over 5."
    book.entries["t-centre"]["answers"][1] |= {"observe": "bool(width > 5) == True", "predicate": True}
    assert any("compares with True" in error for error in book.cases().errors)
    book.entries["t-centre"]["discloses"] = {"compares with True": "the check asks for something else"}
    assert not [error for error in book.cases().errors if "compares with" in error]


@pytest.mark.parametrize("test", [
    "abs(width - (prices.max() - prices.min())) < 1e-9", "np.allclose(centred, prices - prices.mean(), atol=1e-9)",
    "abs(width - 3 * prices[2]) < 1e-9", "centred[25] < 1e-9", "width > 6.25", "abs(width ** 25) < 1e-9",
    "np.linspace(width, 25, 9)[0] - width < 1e-9"])
def test_a_test_against_the_data_tells_nothing(book, test) -> None:
    """Data of the statement in the test, an index, an argument, an exponent or a mere bound gives no result."""
    book.entries["t-centre"]["answers"][1] |= {"observe": test, "predicate": True}
    assert not [error for error in book.cases().errors if "compares with" in error]


def test_a_test_may_compare_with_what_the_statement_shows(book) -> None:
    book.find("t-centre")["source"] += " `kind` is the text `spread of 3`."
    for name in ("t-centre-code", "s2"):
        book.find(name)["source"] += "\nkind = ..." if name == "t-centre-code" else "\nkind = 'spread of 3'"
    book.entries["t-centre"]["answers"].append(
        {"what": "kind", "place": "part", "observe": "kind == 'spread of 3'", "under": "substituted", "predicate": True})
    assert not [error for error in book.cases().errors if "compares with" in error]


def test_one_tryit_can_be_checked_alone(book) -> None:
    report = book.cases(item="t-rank")
    assert report.ok and "1 items checked" in report.notes[0], report.errors


# --- the program --------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("name", "change", "error"), [
    ("t-centre-code", ("import numpy as np\n", "import numpy as np\nimport torch\n"),
     "the starter imports torch, which no browser Python has"),
    ("s2", ("import numpy as np\n", "import numpy as np\nimport seaborn as sns\n"),
     "the solution imports seaborn"),
    ("s2", ("import numpy as np\n", "import numpy as np\nimport subprocess\n"), "launches subprocess"),
    ("s2", ("width =", "text = open('x.csv')\nwidth ="), "reads or writes a file"),
    ("s2", ("width =", "np.savetxt('x.csv', prices)\nwidth ="), "reads or writes a file"),
    ("t-centre-code", ("prices = np.array([4.0, 7.0, 10.0])", "prices = raw * 2"),
     "the starter reads `raw`, which it never binds"),
    ("t-centre-code", ("import numpy", "%matplotlib inline\nimport numpy"), "the starter has an IPython magic"),
    ("t-centre-code", ("centred = ...", "centred = "), "the starter does not parse"),
])
def test_what_a_program_may_not_do(book, name, change, error) -> None:
    source = book.find(name)["source"]
    assert change[0] in source
    book.find(name)["source"] = source.replace(*change, 1)
    assert any("Try-it t-centre" in found and error in found for found in book.cases().errors)


def test_there_is_no_exemption_from_running(book) -> None:
    book.find("t-centre-code")["metadata"]["tags"] = ["no-exec"]
    only(book.cases().errors, "Try-it t-centre: the starter has the tag no-exec")


def test_ten_student_lines(book) -> None:
    extra = "".join(f"step_{n} = centred + {n}\n" for n in range(9))
    solution = book.find("s2")
    solution["source"] = solution["source"].replace("width =", extra + "# a comment does not count\nwidth =")
    only(book.cases().errors, "Try-it t-centre: the student writes 11 lines; at most 10")
    solution["source"] = solution["source"].replace("step_8 = centred + 8\n", "")
    assert book.cases().ok, book.cases().errors


def test_a_starter_that_does_not_run_clean(book) -> None:
    book.find("t-centre-code")["source"] += "\nprint(centred.max())"
    book.find("s2")["source"] = book.find("s2")["source"].replace("\n\nassert", "\nprint(centred.max())\n\nassert")
    only(book.cases().errors, "t-centre: the starter does not run clean")


def test_a_starter_that_holds_the_solution(book) -> None:
    starter = book.find("t-rank-code")
    starter["source"] = starter["source"].replace("    ...", "    return (-values).argsort()[:count]")
    only(book.cases().errors, "t-rank: the starter passes every case")


# --- short answers -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(("text", "error"), [
    ("Nine less two.", "exactly one line"),
    ("Nine less two.\n\n**Answer:** 7", "exactly one line"),
    ("Nine less two.\n\n**Answer:** `7`\n\n**Answer:** `8`", "exactly one line"),
    ("**Answer:** `7`", "no worked reasoning"),
])
def test_the_worked_answer(book, text, error) -> None:
    book.find("s3")["source"] = f"#### Try it: a range by hand\n\n{text}"
    only(book.cases().errors, "Try-it t-spread", error)


def answer(book: TryItBook, text: str, verify: str, hint: str = "One form") -> list[str]:
    """The errors of a short answer with another answer, computed by `verify`."""
    book.find("s3")["source"] = f"#### Try it: a range by hand\n\nWorked out.\n\n**Answer:** `{text}`"
    book.find("s4")["source"] = verify
    book.entries["t-spread"]["answer_format"]["hint"] = hint
    return [error.partition("Try-it t-spread: ")[2] for error in book.cases().errors]


@pytest.mark.parametrize(("text", "verify", "hint"), [
    ("(3, 2, 4)", "import numpy as np\nx = np.zeros((2, 3, 4)).swapaxes(0, 1)\nassert str(x.shape) == '(3, 2, 4)'",
     "Three whole numbers, written (a, b, c)"),
    ("True", "a = [1, 2]\nassert str(sum(a) == 3) == 'True'", "True or False"),
    ("0.25", "assert '0.25' == f'{1 / 4:.2f}'", "Rounded to two decimals"),
    ("kde=True", "options = {'kde': 1 == 1}\nassert '='.join(map(str, *options.items())) == 'kde=True'",
     "The keyword argument, written name=value"),
    ("(0.5, 1.5)", "a = [1, 3]\nassert str(tuple(v / 2 for v in a)) == '(0.5, 1.5)'", "Exact decimals, (a, b)"),
])
def test_good_answers(book, text, verify, hint) -> None:
    assert answer(book, text, verify, hint) == []


@pytest.mark.parametrize(("text", "verify", "hint", "error"), [
    ("overfitting", "a = 'over'\nassert a + 'fitting' == 'overfitting'", "A word", "free text"),
    ("the second", "a = ['the', 'second']\nassert ' '.join(a) == 'the second'", "Words", "free text"),
    ("(2,3)", "a = [1, 2]\nassert str(tuple(v + 1 for v in a)).replace(' ', '') == '(2,3)'", "A shape",
     "not written `(a, b)`"),
    ("7", "assert str(9 - 2) == '7'", "A number such as 7", "the hint gives the answer away"),
    ("0.25", "assert f'{1 / 4:.2f}' == '0.25'", "A number", "does not say how to round"),
])
def test_bad_answers(book, text, verify, hint, error) -> None:
    only(answer(book, text, verify, hint), error)


@pytest.mark.parametrize(("where", "text"), [
    ("hint", "Enter 7"), ("title", "a range of 7"), ("hint", "one of 5, 7 or 9")])
def test_neither_hint_nor_title_says_the_answer(book, where, text) -> None:
    if where == "hint":
        book.entries["t-spread"]["answer_format"]["hint"] = text
    else:
        for name in ("t-spread", "s3"):
            book.find(name)["source"] = book.find(name)["source"].replace("a range by hand", text)
    only(book.cases().errors, "t-spread", f"the {where} gives the answer away")


@pytest.mark.parametrize("written", ["(2,3)", "( 2, 3 )", "(2 ,3)"])
def test_no_form_of_a_tuple_is_in_the_hint(book, written) -> None:
    book.entries["t-scale"]["answer_format"]["hint"] = f"A shape, as {written}"
    only(book.cases().errors, "t-scale", "the hint gives the answer away")


def test_an_answer_that_the_statement_holds_needs_a_reason(book) -> None:
    book.find("t-spread")["source"] = "#### Try it: a range by hand\n\nWhat is the range of 2, 9, 4 and 7?"
    only(book.cases().errors, "t-spread", "the statement holds the answer", "`discloses`")
    entry = book.entries["t-spread"]
    entry["discloses"] = {"the statement holds the answer": "7 is one of the data"}
    assert book.cases().ok, book.cases().errors
    entry["discloses"] = {"the statement holds the answer": ""}
    only(book.cases().errors, "t-spread", "a reason")
    book.find("t-spread")["source"] = "#### Try it: a range by hand\n\nWhat is the range of 2, 9 and 4?"
    entry["discloses"] = {"the statement holds the answer": "7 is one of the data"}
    only(book.cases().errors, "t-spread", "which was not found")


@pytest.mark.parametrize(("verify", "error"), [
    ("assert str(7) == '7'", "only repeats the answer"),
    ("found = 7\nassert str(found) == '7'", "only repeats the answer"),
    ("assert '7' == '7'", "needs one top-level `assert"),
    ("found = 9 - 2\nassert str(found) == '8'", "needs one top-level `assert"),
    ("found = 9 - 2\nassert found", "needs one top-level `assert"),
    ("found = 9 - 2\nif found:\n    assert str(found) == '7'", "needs one top-level `assert"),
    ("found = '7' if 9 > 2 else ''\nassert found == '7'", "holds the answer that it should compute"),
    ("x = 7\nassert str(x + 0) == '7'", "only repeats the answer"),
    ("x = 7\nassert str(1 * x - 0) == '7'", "only repeats the answer"),
    ("assert str(raw.max()) == '7'", "reads `raw`, which it never binds"),
    ("assert str(9 -) == '7'", "does not parse"),
])
def test_a_verify_cell_computes(book, verify, error) -> None:
    assert any(error in found for found in answer(book, "7", verify))


def test_a_verify_cell_that_holds_its_tuple(book) -> None:
    verify = "a = [(2, 3)]\nassert str(a[0] if len(a) == 1 else a) == '(2, 3)'"
    only(answer(book, "(2, 3)", verify), "holds the answer that it should compute")
    verify = "a = [2, 3]\nassert str(tuple(v + 0 for v in a)) == '(2, 3)'"
    assert any("holds the answer that it should compute" in error for error in answer(book, "(2, 3)", verify))


def test_the_verify_cell_is_tagged_and_runs(book) -> None:
    book.find("s4")["metadata"]["tags"] = []
    only(book.cases().errors, "needs the tag `verify`")
    book.find("s4")["metadata"]["tags"] = ["verify", "no-exec"]
    only(book.cases().errors, "so it does not run")


# --- the lesson's run and the command line -----------------------------------------------------------------------------


def run_lesson(book: TryItBook, part: str = "lessons/01-first.ipynb") -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "tools.aio.tryits", "run-lesson",
                           str(book.write().unit / part)], cwd=ROOT, capture_output=True, text=True, check=False)


def test_a_lesson_runs_without_its_starters_which_run_alone(book) -> None:
    # The starter would spoil the lesson's `raw`, were it run in the same kernel.
    starter = book.find("t-centre-code")
    starter["source"] = starter["source"].replace("width = ...", "width = ...\nraw = None")
    result = run_lesson(book)
    assert result.returncode == 0, result.stderr
    assert "and 1 starters" in result.stdout


def test_a_starter_that_needs_the_lesson_fails(book) -> None:
    starter = book.find("t-centre-code")
    starter["source"] = starter["source"].replace("width = ...", "width = raw.max()")
    result = run_lesson(book)
    assert result.returncode == 1
    assert "the starter of Try-it t-centre fails: NameError" in result.stderr


def test_a_lesson_that_needs_a_starter_fails(book) -> None:
    book.find("a4")["source"] = "print(prices)"
    result = run_lesson(book)
    assert result.returncode == 1 and "the lesson fails: NameError" in result.stderr


def test_running_a_lesson_writes_nothing(book) -> None:
    path = book.write().unit / "lessons/01-first.ipynb"
    before = path.read_bytes()
    assert run_lesson(book).returncode == 0
    assert path.read_bytes() == before


def test_the_documented_entries_have_the_right_shape() -> None:
    text = ti.__doc__.split("try-its-complete: true", 1)[1].split("- `minutes`", 1)[0]
    entries = yaml.safe_load("\n".join(line[4:] for line in text.splitlines()[1:]
                                       if line.strip() != "- ..."))["try-its"]
    program, short = entries.values()
    assert set(program) <= ti.PROGRAM_KEYS and set(short) == ti.ANSWER_KEYS - {"discloses"}
    assert set(short["answer_format"]) == set(SPREAD["entry"]["answer_format"])
