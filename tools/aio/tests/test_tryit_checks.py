"""The checks that learn Try-its (plan aio-007 Phase C): each with a fixture it passes and one it fails."""

from __future__ import annotations

import copy
import json
import shutil

import pytest
import test_prereq_coverage as pc
from conftest import ROOT
from test_overlap import write_reference
from test_site_outputs import repo, run, text  # noqa: F401 - `repo` is a fixture
from tryit_fixture import ANSWER, CODE, MD, TryItBook, cell, tryit, write_cells

from tools.aio.audit_curriculum import notebook_record
from tools.aio.checks.api_comments import analyze, book_sequence
from tools.aio.checks.coverage import check_coverage
from tools.aio.checks.hygiene import check_hygiene
from tools.aio.checks.overlap import check_overlap
from tools.aio.checks.prereq import check_prereq
from tools.aio.checks.tolerance import check_tolerance
from tools.aio.render_course_structure import render_document

FIRST = "lessons/01-first.ipynb"


@pytest.fixture
def book(tmp_path) -> TryItBook:
    return TryItBook(tmp_path)


def only(errors: list[str], *fragments: str) -> None:
    assert len(errors) == 1, errors
    for fragment in fragments:
        assert fragment in errors[0], errors


# --- hygiene -------------------------------------------------------------------------------------------


def hygiene(book: TryItBook) -> list[str]:
    book.practice["statement"] = "big = ..."
    return check_hygiene(book.write().root).errors


def test_a_sound_unit_is_clean(book) -> None:
    assert hygiene(book) == []


def test_a_solution_in_a_lesson(book) -> None:
    book.lessons[FIRST].append(cell("x", CODE, book.find("s2")["source"]))
    only(hygiene(book), FIRST, "holds the solution of Try-it t-centre")


@pytest.mark.parametrize("where", ["t-centre", "a5", "o0"])
@pytest.mark.parametrize("form", ["```python\n{0}\n```", "{1}", "~~~\n{2}\n~~~"])
def test_a_solution_in_the_lessons_text(book, where, form) -> None:
    """Fenced and whole, as two code spans, and fenced without the given lines and in other spacing."""
    lines = ["centred = prices - prices.mean()", "width = centred.max() - centred.min()"]
    book.find(where)["source"] += "\n\n" + form.format(
        book.find("s2")["source"], f"First `{lines[0]}`, then `{lines[1]}`.",
        "\n".join(lines).replace(" - ", "-"))
    only(hygiene(book), "holds the solution of Try-it t-centre")


@pytest.mark.parametrize("where", ["t-spread", "a5"])
def test_a_worked_answer_in_the_lessons_text(book, where) -> None:
    reasoning = "Take the smallest entry away from the largest one,\nand nothing else is needed at all."
    book.find("s3")["source"] = f"#### Try it: a range by hand\n\n{reasoning}\n\n**Answer:** `7`"
    assert hygiene(book) == []
    book.find(where)["source"] += "\n\nWell. " + reasoning.replace("\n", " ")
    only(hygiene(book), "holds the worked answer of Try-it t-spread")


def test_what_a_statement_may_share_with_its_solution(book) -> None:
    """The given lines, and one of the two lines that the student writes."""
    book.find("t-centre")["source"] += "\n\n```python\nprices = np.array([4.0, 7.0, 10.0])\n```"
    book.find("a5")["source"] += "\n\n`width = centred.max() - centred.min()`"
    assert hygiene(book) == []


@pytest.mark.parametrize("where", ["t-spread", "a5"])
def test_an_answer_line_in_a_lesson(book, where) -> None:
    book.find(where)["source"] += "\n\n**Answer:** `7`"
    only(hygiene(book), FIRST, "has an `**Answer:**` line")


def test_solution_cells_in_a_lesson(book) -> None:
    book.find("a4")["metadata"] = {"tags": ["verify"]}
    only(hygiene(book), "belongs in lesson-solutions.ipynb")
    book.find("a4")["metadata"] = {}
    book.find("a5")["metadata"] = {"tryit": "t-centre"}
    only(hygiene(book), "belongs in lesson-solutions.ipynb")


def test_stored_outputs(book) -> None:
    """A lesson may store outputs; a starter and a solution may not."""
    book.find("a2")["execution_count"] = 1
    assert hygiene(book) == []
    book.find("t-centre-code")["execution_count"] = 1
    only(hygiene(book), "is a Try-it starter with outputs")
    book.find("t-centre-code")["execution_count"] = None
    book.find("s4")["outputs"] = [{"output_type": "stream", "name": "stdout", "text": "7"}]
    only(hygiene(book), "lesson-solutions.ipynb: cell 5 has stored outputs")


# --- prereq and coverage ---------------------------------------------------------------------------------


def with_tryit(root, concept: str) -> None:
    """Give the one unit of the coverage fixture an entry for `concept`."""
    folder = next(root.glob("units/*/manifest.yaml")).parent
    (folder / "cases.yaml").write_text(
        "cases_version: 1\nunit: F1-a\nitems: {}\n"
        f"try-its:\n  t-one: {{concept: {concept}, minutes: 3, check: answer}}\n", encoding="utf-8")


def test_a_tryit_never_counts_toward_the_floor(tmp_path) -> None:
    pc.write_syllabus(tmp_path)
    pc.write_unit(tmp_path)
    before = check_coverage(tmp_path)
    with_tryit(tmp_path, "b")
    after = check_coverage(tmp_path)
    assert after.errors == before.errors
    assert after.notes == ["1 in-class Try-its, beside the practice problems"] and not before.notes
    manifest = next(tmp_path.glob("units/*/manifest.yaml"))
    raw = pc.yaml.safe_load(manifest.read_text(encoding="utf-8"))
    raw["practice"] = raw["practice"][:2]
    pc._write_yaml(manifest, raw)
    only(check_coverage(tmp_path).errors, "taught concept b has 2 tagged practice problems; requires at least 3")


def test_a_tryit_is_for_a_concept_of_its_unit(tmp_path) -> None:
    pc.write_syllabus(tmp_path)
    pc.write_unit(tmp_path)
    taught = pc.yaml.safe_load(next(tmp_path.glob("units/*/manifest.yaml")).read_text())["concepts_taught"][0]
    before = check_prereq(tmp_path).errors
    with_tryit(tmp_path, taught)
    assert check_prereq(tmp_path).errors == before
    with_tryit(tmp_path, "quantum-foam")
    only([error for error in check_prereq(tmp_path).errors if error not in before],
         "Try-it t-one is for quantum-foam")


# --- overlap, tolerance, api comments ----------------------------------------------------------------------


COPIED = ("a farmer weighs seven crates of apples and wants to know how far each crate lies from "
          "the average weight of all of them")


@pytest.mark.parametrize(("name", "where"), [
    ("t-centre", f"{FIRST}: Try-it t-centre"), ("t-rank", "lessons/02-second.ipynb: Try-it t-rank"),
    ("s3", "lesson-solutions.ipynb: Try-it t-spread"),
])
def test_overlap_reads_every_part(book, name, where) -> None:
    """A Try-it copied from a past paper, in the first part, a later one, and a solution."""
    book.write()
    write_reference(book.root, f"Problem 3. {COPIED.capitalize()}.")
    assert check_overlap(book.root).errors == []
    book.find(name)["source"] += f"\n\n{COPIED.capitalize()}."
    book.write()
    only(check_overlap(book.root).errors, where, "overlaps")


@pytest.mark.parametrize("name", ["t-centre-code", "s4"])
def test_tolerance_reads_starters_and_verify_cells(book, name) -> None:
    assert check_tolerance(book.write().root).ok
    book.find(name)["source"] += "\nassert np.isclose(1.0, 1.0)"
    only(check_tolerance(book.write().root).errors, "np.isclose must explicitly state atol and rtol")


def test_api_comments_reads_the_solutions(book) -> None:
    root = book.write().root
    kinds = {ref.path.name: ref.kind for ref in book_sequence(root, "aio-ml", root.parent, True)}
    assert kinds["lesson-solutions.ipynb"] == "solution" and kinds["01-first.ipynb"] == "lesson"


@pytest.mark.parametrize(("name", "read"), [("s2", True), ("s4", False), ("a2", True)])
def test_api_comments_leaves_out_only_verify_cells(book, name, read) -> None:
    """No student sees a verify cell. A solution is still read, and a `verify` tag anywhere else frees nothing."""
    book.find(name)["source"] += "\nnp.fft.fftshift(np.zeros(4))"
    if name == "a2":
        book.find(name)["metadata"]["tags"] = ["verify"]
    root = book.write().root
    assert any("fftshift" in site.callee for site in analyze(root).sites) == read


# --- the material inventory ----------------------------------------------------------------------------------


def test_a_tryit_moves_no_anchor(book) -> None:
    """The coverage map cites cells by heading and place: a Try-it may not shift them."""
    path = book.write().unit / FIRST
    cells = copy.deepcopy(book.lessons[FIRST])
    cells.insert(7, cell("more", MD, "### Deeper\n\nText."))
    cells.append(tryit("t-end", "at the end", "One?"))
    cells.append(cell("t-end-answer", MD, ANSWER))
    write_cells(path, cells)
    with_them = notebook_record(path, "x")["anchors"]
    plain = [item for item in cells if not item["id"].startswith("t-")]
    write_cells(path, plain)
    without = notebook_record(path, "x")["anchors"]
    kept = [anchor for item, anchor in zip(cells, with_them, strict=True) if not item["id"].startswith("t-")]
    assert kept == without
    own = [anchor["heading_path"][-1] for item, anchor in zip(cells, with_them, strict=True)
           if item["id"].startswith("t-")]
    assert own == [title for title in ("Try it: centre the prices", "Try it: a range by hand",
                                       "Try it: a scaled table", "Try it: at the end") for _ in range(2)]


# --- the course structure ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["aio-ml", "aio-dl"])
def test_the_optional_minutes_have_a_line_of_their_own(tmp_path, name) -> None:
    shutil.copytree(ROOT / name, tmp_path / name, ignore=shutil.ignore_patterns("build", "cache"))
    shutil.copy(ROOT / "books.yaml", tmp_path)
    root = tmp_path / name
    for path in root.glob("units/*/cases.yaml"):
        path.unlink()
    before = render_document(root)
    folder = min(root.glob("units/*/manifest.yaml")).parent
    (folder / "cases.yaml").write_text(
        "cases_version: 1\nunit: x\nitems: {}\ntry-its:\n  t-one: {concept: a, minutes: 3}\n"
        "  t-two: {concept: b, minutes: 5}\n", encoding="utf-8")
    after = render_document(root)
    added = [line for line in after.splitlines() if line not in before.splitlines()]
    text = ("The lessons also hold 2 in-class Try-its, 8 minutes in all: optional, and in no total or week of "
            "this schedule.")
    assert added == [text]
    assert after.replace(added[0] + "\n", "") == before


# --- lesson outputs for the site ----------------------------------------------------------------------------------------


def test_site_outputs_leave_the_starter_out(repo) -> None:  # noqa: F811
    unit = next(repo.glob("aio-*/units/*"), None) or repo / "aio-ml" / "units" / "01-F1-x"
    path = unit / "lessons" / "03-tryit.ipynb"
    write_cells(path, [
        cell("a", CODE, "x = 1\nprint(x)"), tryit("t", "it", "Do it."),
        cell("t-code", CODE, "x = 5\nprint('starter')"), cell("m", MD, "## Next"),
        cell("b", CODE, "print(x + 1)")])
    outputs, _record = run(repo, path)
    assert [text(found) for found in outputs] == ["1\n", "", "2\n"]
    assert json.loads(path.read_text(encoding="utf-8"))["cells"][2]["outputs"] == []
