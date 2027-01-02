"""`teaching-check` (plan aio-007 Phases A and B): each rule on a small book, kept and broken."""

from __future__ import annotations

import json
import subprocess
import sys

import pytest
from conftest import ROOT
from tryit_fixture import CODE, MD, TryItBook, cell, tryit

from aio_tools import teaching as tc
from aio_tools.books import load_book_catalog
from aio_tools.cli import SUBCOMMANDS

FIRST, SECOND = "lessons/01-first.ipynb", "lessons/02-second.ipynb"


@pytest.fixture
def book(tmp_path) -> TryItBook:
    return TryItBook(tmp_path)


def only(errors: list[str], *fragments: str) -> None:
    assert len(errors) == 1, errors
    for fragment in fragments:
        assert fragment in errors[0], errors


def some(errors: list[str], *fragments: str) -> None:
    assert any(all(fragment in error for fragment in fragments) for error in errors), errors


# --- markers -------------------------------------------------------------------------------------------


def test_a_missing_marker(book) -> None:
    book.find("b1")["metadata"] = {}
    only(book.teaching().errors, "concept ranking has no marker: run --write-markers")


def test_a_doubled_marker(book) -> None:
    book.find("a5")["metadata"] = {"teaches": ["ranking"]}
    some(book.teaching().errors, "concept ranking is marked 2 times", f"{FIRST} a5, {SECOND} b1")


def test_a_marker_in_the_wrong_part(book) -> None:
    book.find("b1")["metadata"] = {}
    book.find("a5")["metadata"] = {"teaches": ["ranking"]}
    some(book.teaching().errors, "ranking is marked at lessons/01-first.ipynb a5",
         "the audit table says lessons/02-second.ipynb b1")


def test_what_a_marker_may_say_and_where_it_sits(book) -> None:
    book.find("b0")["metadata"] = {"teaches": ["gamma"]}
    only(book.teaching().errors, "it teaches gamma, which is not in the unit's concepts_taught")
    book.find("b0")["metadata"] = {"teaches": "ranking"}
    only(book.teaching().errors, "`teaches` is a list of concept ids")
    book.find("b0")["metadata"] = {}
    book.find("b1")["source"] = "Best first.\n\n## 4. Ranking"
    only(book.teaching().errors, "cell b1", "opens with a heading")
    book.find("b1")["source"] = "\n\n## 4. Ranking"
    assert book.teaching().ok


def test_a_code_cell_and_a_tryit_are_no_teaching_cells(book) -> None:
    book.find("b1")["metadata"] = {}
    book.find("b2")["metadata"] = {"teaches": ["ranking"]}
    some(book.teaching().errors, "cell b2", "a markdown cell that opens with a heading")
    book.find("b2")["metadata"] = {}
    book.find("t-rank")["metadata"]["teaches"] = ["ranking"]
    some(book.teaching().errors, "cell t-rank", "a Try-it teaches nothing")


def test_shared_concepts_are_in_the_tables_order(book) -> None:
    book.find("a3")["metadata"]["teaches"] = ["scale", "spread"]
    only(book.teaching().errors, "cell a3: the concepts are not in the table's order (spread, scale)")


def test_a_marker_outside_the_ordered_lesson(book) -> None:
    book.solutions[0]["metadata"] = {"teaches": ["ranking"]}
    only(book.teaching().errors, "lesson-solutions.ipynb: a marker outside the ordered lesson")


def test_a_concept_without_a_row(book) -> None:
    book.write()
    del book.rows["ranking"]
    table = tc.audit.load_table(book.root)
    table["units"][1]["concepts"].pop()
    tc.audit.save_table(book.root, table)
    some(tc.check_teaching(book.root).errors, "concept ranking has no row in the audit table")


@pytest.mark.parametrize("style", [{"indent": 1, "ensure_ascii": False}, {"indent": 1}, {"indent": 2}, {}])
def test_write_markers_changes_only_the_metadata(book, style) -> None:
    for item in (*book.lessons[FIRST], *book.lessons[SECOND]):
        item["metadata"].pop("teaches", None)
    book.find("a1")["metadata"] = {"tags": ["keep"]}
    book.find("a5")["metadata"] = {"teaches": ["ranking"]}  # a stale one
    book.find("a1")["source"] += "\n\nCafé, \\u0041 and \"teaches\": []."
    book.write()
    path = book.unit / FIRST
    path.write_text(json.dumps(json.loads(path.read_text(encoding="utf-8")), **style), encoding="utf-8")
    before = path.read_text(encoding="utf-8")
    report = tc.check_teaching(book.root, write=True)
    assert report.notes == [f"wrote 02-F2-beta/{FIRST}", f"wrote 02-F2-beta/{SECOND}"]
    after = path.read_text(encoding="utf-8")
    raw = json.loads(after)
    assert after == json.dumps(raw, **style)  # the style of the file is kept
    found = {item["id"]: item["metadata"].pop("teaches") for item in raw["cells"]
             if "teaches" in item["metadata"]}
    assert found == {"a1": ["centring"], "a3": ["spread", "scale"]}
    expected = json.loads(before)
    del expected["cells"][-2]["metadata"]["teaches"]
    assert raw == expected
    assert tc.check_teaching(book.root).ok
    assert tc.check_teaching(book.root, write=True).notes == [
        "the markers already agree with the audit table"]
    assert path.read_text(encoding="utf-8") == after


def test_write_markers_needs_the_tables_cell(book) -> None:
    book.rows["ranking"]["cell"] = "b9"
    only(book.teaching(write=True).errors, "the audit table names the cell b9, which is not there")


# --- placement ----------------------------------------------------------------------------------------------


CENTRE = ["t-centre", "t-centre-code"]


def test_before_its_marker(book) -> None:
    book.move(CENTRE, before="a1")
    some(book.teaching().errors, "Try-it t-centre (centring): it stands before the concept's marker")


def test_after_the_next_marker(book) -> None:
    book.move(CENTRE, before="a4")
    book.move(["a4"], before="a5")  # a code cell may not follow a starter
    some(book.teaching().errors, "Try-it t-centre (centring): it stands after the next marker, cell a3")


def test_in_another_part(book) -> None:
    book.move(CENTRE, before="b1", part=SECOND)
    some(book.teaching().errors, "it stands in lessons/02-second.ipynb, but the concept is taught in "
                                 "lessons/01-first.ipynb")


@pytest.mark.parametrize("closing", [
    "## 3. Common Pitfalls", "## Exam connections and going deeper", "## Going Deeper",
    "## Checkpoint answers", "Well.\n\n**Collected answers.** Seven.", "Some prose.\n\n## 9. Exam Connections",
])
def test_after_the_closing_part(book, closing) -> None:
    """Pitfalls, exam notes, and answers in their heading and their inline form."""
    book.find("a5")["source"] = closing + "\n\nText."
    assert book.teaching().ok
    names = ["t-spread", "t-spread-answer", "t-scale", "t-scale-answer"]
    book.move(names, before="a6")
    some(book.teaching().errors, "Try-it t-spread (spread): it stands after the closing part of the lesson",
         "cell a5")


def test_answers_before_the_marker_do_not_close_the_lesson(book) -> None:
    """A warm-up at the top of a part has its answers inline, before anything is taught."""
    assert "**Collected answers.**" in book.find("b0")["source"]
    assert book.teaching().ok


def test_a_tryit_about_pitfalls_closes_nothing(book) -> None:
    for name in ("t-spread", "s3"):
        source = book.find(name)["source"]
        book.find(name)["source"] = source.replace("a range by hand", "a common pitfall")
    assert book.teaching().ok, book.teaching().errors


def test_the_tryits_of_a_shared_cell(book) -> None:
    book.move(["t-spread", "t-spread-answer"], before="a5")
    book.solutions[3:7] = [*book.solutions[5:7], *book.solutions[3:5]]
    only(book.teaching().errors, "the Try-its of cell a3 are not in the table's order (spread, scale)")
    book.move(["t-scale", "t-scale-answer"], before="a5")
    book.solutions[3:7] = [*book.solutions[5:7], *book.solutions[3:5]]
    assert book.teaching().ok
    book.lessons[FIRST].insert(-4, cell("x", MD, "Some more prose."))
    only(book.teaching().errors, "Try-its t-spread and t-scale belong to one cell")


def test_a_concept_of_another_unit(book) -> None:
    book.entries["t-centre"]["concept"] = "gamma"
    some(book.teaching().errors, "Try-it t-centre (gamma): the unit does not teach this concept")


# --- ordered closure ------------------------------------------------------------------------------------------


def use(book: TryItBook, call: str, *where: str) -> None:
    """Let the starter (and) or the solution of the first Try-it make a call."""
    for name in where:
        found = book.find(name)
        found["source"] = found["source"].replace("centred =", f"extra = {call}\ncentred =", 1)


def test_a_call_taught_later_in_the_same_part(book) -> None:
    book.lessons[FIRST].insert(-2, cell("x", CODE, "print(np.sqrt(raw))"))
    use(book, "np.sqrt(prices)", "s2")
    only(book.teaching().errors, "Try-it t-centre: its solution calls `np.sqrt`, which the lesson has not "
                                 "shown before it")
    book.lessons[FIRST].insert(3, book.lessons[FIRST].pop(-3))  # now above it
    assert book.teaching().ok, book.teaching().errors


def test_a_call_that_only_the_starter_shows(book) -> None:
    use(book, "np.sqrt(prices)", "t-centre-code", "s2")
    found = book.teaching().errors
    assert len(found) == 2
    some(found, "its starter calls `np.sqrt`")
    some(found, "its solution calls `np.sqrt`")


def test_another_tryit_teaches_nothing(book) -> None:
    """`np.argsort` stands in the last Try-it, above a new one, and in the unit's API card."""
    book.lessons[SECOND].remove(book.find("b2"))
    found = book.teaching().errors
    only(found, "Try-it t-rank: its solution calls `np.argsort`")


def test_an_earlier_starter_teaches_nothing(book) -> None:
    use(book, "np.sqrt(prices)", "t-centre-code")
    rank = book.find("s8")
    rank["source"] = rank["source"].replace("    return", "    np.sqrt(values)\n    return")
    some(book.teaching().errors, "Try-it t-rank: its solution calls `np.sqrt`")


@pytest.mark.parametrize("prose", ["Use `np.sqrt(a)`.", "```python\nnp.sqrt(raw)\n```"])
def test_a_call_named_in_the_lessons_text_is_taught(book, prose) -> None:
    use(book, "np.sqrt(prices)", "s2")
    assert not book.teaching().ok
    book.find("a1")["source"] += f"\n\n{prose}"
    assert book.teaching().ok, book.teaching().errors


def test_an_earlier_unit_and_an_earlier_part_teach(book) -> None:
    use(book, "prices.reshape(3, 1)", "s2")  # shown in unit F1
    assert book.teaching().ok, book.teaching().errors
    rank = book.find("s8")
    rank["source"] = rank["source"].replace("    return", "    values.min()\n    return")  # in part 01
    assert book.teaching().ok, book.teaching().errors


def test_a_later_unit_teaches_nothing(book) -> None:
    use(book, "np.sqrt(prices)", "s2")
    book.write()
    later = book.root / "units" / "03-F3-gamma"
    later.mkdir()
    for name in ("manifest.yaml", "lesson.ipynb"):
        text = (book.root / "units" / "01-F1-alpha" / name).read_text(encoding="utf-8")
        (later / name).write_text(text.replace("F1-alpha", "F3-gamma").replace("np.ones", "np.sqrt"),
                                  encoding="utf-8")
    some(tc.check_teaching(book.root).errors, "calls `np.sqrt`")


def test_the_statements_code_is_checked_too(book) -> None:
    book.find("t-spread")["source"] += "\n\n```python\nimport numpy as np\nnp.median(np.array([2, 9, 4]))\n```"
    only(book.teaching().errors, "Try-it t-spread: its statement calls `np.median`")


# --- the lesson's names --------------------------------------------------------------------------------------------


def bind(book: TryItBook, line: str) -> None:
    starter = book.find("t-centre-code")
    starter["source"] = starter["source"].replace("# YOUR", f"{line}\n# YOUR")


@pytest.mark.parametrize("line", [
    "raw = np.array([0.0])", "for raw in (1, 2):\n    pass", "def raw():\n    return 1",
    "import math as np", "raw, other = 1, 2",
])
def test_a_starter_that_rebinds_a_name_the_lesson_reads(book, line) -> None:
    book.lessons[FIRST].insert(-2, cell("x", CODE, "print(np.array(raw))"))
    bind(book, line)
    some(book.teaching().errors, "Try-it t-centre: its starter binds",
         "`np`" if "math" in line else "`raw`", "reads later")


@pytest.mark.parametrize("line", ["import numpy as np", "low = 3", "mine = 3", "print(1)"])
def test_names_that_are_safe(book, line) -> None:
    """The lesson's own import; a name that the lesson assigns before it reads it; a new name."""
    book.lessons[FIRST].insert(-2, cell("x", CODE, "print(np.array(raw))"))
    bind(book, line)
    assert book.teaching().ok, book.teaching().errors


READER = "def low_end():\n    return raw.min()"


@pytest.mark.parametrize(("above", "later"), [
    (READER, "print(low_end())"),
    (READER + "\ndef twice():\n    return low_end() * 2", "print(twice())"),
    ("class Low:\n    def end(self):\n        return raw.min()\nlow_one = Low()", "print(low_one.end())"),
])
def test_a_global_that_a_lesson_function_reads(book, above, later) -> None:
    """The function stands above the box, and only its call comes after it."""
    book.find("a2")["source"] += "\n" + above
    book.find("a4")["source"] = later
    assert book.teaching().ok, book.teaching().errors
    bind(book, "raw = np.array([0.0])")
    only(book.teaching().errors, "Try-it t-centre: its starter binds `raw`", "cell a4 reads later")
    book.find("a4")["source"] = f"raw = np.array([3.0])\n{later}"  # the lesson sets it again first
    assert book.teaching().ok, book.teaching().errors
    book.find("a4")["source"] = "print(1)"  # never called
    assert book.teaching().ok, book.teaching().errors


def test_an_augmented_assignment_reads_its_name(book) -> None:
    book.find("a4")["source"] = "raw += 1"
    bind(book, "raw = np.array([0.0])")
    only(book.teaching().errors, "its starter binds `raw`, which the lesson's cell a4 reads later")


def test_a_name_read_only_above_or_in_another_part_is_safe(book) -> None:
    bind(book, "order = 3")
    assert book.teaching().ok
    book.find("a2")["source"] += "\norder = 1\nprint(order)"
    assert book.teaching().ok


# --- practice solutions ------------------------------------------------------------------------------------------------


def test_a_solution_that_holds_a_set_b_solution(book) -> None:
    """The same code under other names and numbers, which no text comparison would find."""
    book.practice["solution"] = ("import numpy as np\n\nv = np.array([5.0, 1.0])\n"
                                 "around = v - v.mean()\nbig = around.max() - around.min()\nassert big > 0")
    only(book.teaching().errors, "Try-it t-centre: its solution holds 100% of the solution of F2-p01")
    book.practice["set"] = "A"
    assert book.teaching().ok


@pytest.mark.parametrize(("own_work", "part"), [(1, "64%"), (3, None)])
def test_how_much_of_a_practice_solution_is_too_much(book, own_work, part) -> None:
    """Most of it is, though it has a line of its own; less than 60% of it is not."""
    extra = "".join(f"extra_{n} = [one * 3 for one in v]\n" for n in range(own_work))
    book.practice["solution"] = ("import numpy as np\n\nv = np.array([5.0, 1.0])\naround = v - v.mean()\n"
                                 f"big = around.max() - around.min()\n{extra}assert big > 0")
    if part is None:
        assert book.teaching().ok, book.teaching().errors
    else:
        only(book.teaching().errors, f"its solution holds {part} of the solution of F2-p01")


def test_a_shared_piece_is_for_a_reviewer(book) -> None:
    long = "({0}.max() - {0}.min()) * ({0}.max() + {0}.min()) / {0}.max()"
    mine = book.find("s2")
    mine["source"] = mine["source"].replace("centred.max() - centred.min()", long.format("centred"))
    book.practice["solution"] = (
        "import numpy as np\n\nv = np.array([5.0, 1.0])\nheld = np.sqrt((v * v).sum() + v.sum() ** 3) / len(v)\n"
        "more = [np.exp(one) * 2 - held for one in v if one > held]\naround = v - v.mean()\n"
        f"big = {long.format('around')}\nassert big > 0")
    report = book.teaching()
    assert report.ok, report.errors
    only(report.warnings, "Try-it t-centre: its solution has code of the solution of F2-p01",
         "big = (around.max() - around.min())")


# --- completeness --------------------------------------------------------------------------------------------------------


def test_deleting_a_whole_tryit(book) -> None:
    book.drop("t-spread", "t-spread-answer", "s3", "s4")
    del book.entries["t-spread"]
    only(book.teaching().errors, "the unit's Try-its are complete, but spread has none")
    del book.head["try-its-complete"]
    assert book.teaching().ok
    book.flags["try_its_complete"] = True  # book-wide: every unit, whatever its file says
    only(book.teaching().errors, "the unit's Try-its are complete, but spread has none")


def test_an_entry_of_the_wrong_kind(book) -> None:
    book.rows["spread"]["tryit"] = "program"
    some(book.teaching().errors, "Try-it t-spread (spread) is of the kind answer, but the audit table says "
                                 "program")


def test_a_concept_may_have_two(book) -> None:
    extra = [tryit("t-more", "another range", "What is the range of 1 and 5?"),
             cell("t-more-answer", MD, book.find("t-spread-answer")["source"])]
    at = next(number for number, item in enumerate(book.lessons[FIRST]) if item["id"] == "t-scale")
    book.lessons[FIRST][at:at] = extra
    book.solutions[5:5] = [
        cell("s9", MD, "#### Try it: another range\n\nFive less one.\n\n**Answer:** `4`", tryit="t-more"),
        cell("s10", CODE, "assert str(5 - 1) == '4'", tags=["verify"])]
    book.entries["t-more"] = dict(book.entries["t-spread"])
    assert book.teaching().ok, book.teaching().errors


# --- the flags and the command line ------------------------------------------------------------------------------------------


def test_without_the_flag_only_units_in_use_are_checked(book) -> None:
    book.flags = {}
    report = book.teaching()
    assert report.ok and report.notes[0].startswith("1 units checked")
    assert report.warnings == ["the book has markers or Try-its, but no `teaching_markers: true` in books.yaml"]
    for cells in book.lessons.values():
        cells[:] = [{**item, "metadata": {}} for item in cells if not item["id"].startswith("t-")]
    book.write()
    for name in ("lesson-solutions.ipynb", "cases.yaml"):
        (book.unit / name).unlink()
    report = tc.check_teaching(book.root)
    assert report.ok and report.notes[0].startswith("0 units checked") and not report.warnings


@pytest.mark.parametrize(("flags", "error"), [
    ({"teaching_markers": "yes"}, "teaching_markers must be a boolean"),
    ({"try_its_complete": 1}, "try_its_complete must be a boolean"),
    ({"try_its_complete": True, "test_cases": True}, "requires teaching_markers and test_cases"),
])
def test_the_registry(book, flags, error) -> None:
    book.write()
    assert len(load_book_catalog(book.root.parent).books) == 1
    book.flags = flags
    with pytest.raises(ValueError, match=error):
        load_book_catalog(book.write().root.parent)


def test_the_real_books_have_no_markers_yet_or_pass() -> None:
    for name in ("aio-ml", "aio-dl"):
        report = tc.check_teaching(ROOT / name)
        assert report.ok, report.errors


def test_every_concept_of_the_books_has_room_for_a_tryit() -> None:
    """From the audit table alone: a gap after each marker and before what must follow it."""
    for name in ("aio-ml", "aio-dl"):
        for unit in tc.load_units(ROOT / name, tc.audit.load_table(ROOT / name)):
            for (part, wanted), concepts in tc.table_markers(unit).items():
                for item in unit.cells[part]:
                    if item.get("id") == wanted:
                        item.metadata["teaches"] = concepts
            assert tc.marker_errors(unit) == []
            for (part, index), concepts in tc.markers(unit).items():
                first, last = tc.window(unit, part, index)
                assert first <= last, (unit.id, part, concepts)


def test_the_command_line(book) -> None:
    assert "teaching-check" in SUBCOMMANDS
    book.find("b1")["metadata"] = {}
    root = book.write().root
    for name in ("syllabus.md", "curriculum/course-schedule.yaml", "curriculum/coverage-map.yaml",
                 "curriculum/material-inventory.yaml", "curriculum/official-topics.yaml",
                 "curriculum/source-manifest.yaml", "mocktests/blueprint.yaml", "docs/course-structure.md",
                 "reference/.gitkeep"):
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("", encoding="utf-8")

    def run(*options: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run([sys.executable, "-m", "tools.cli", "aio", "--root", str(root.parent), "--book",
                               "aio-ml", "teaching-check", *options], cwd=ROOT, capture_output=True, text=True,
                              check=False)

    assert run().returncode == 1
    assert run("--unit", "F1").returncode == 0
    assert run("--write-markers", "--unit", "F2").returncode == 0
    assert run().returncode == 0
    assert run("--unit", "F9").returncode == 1
