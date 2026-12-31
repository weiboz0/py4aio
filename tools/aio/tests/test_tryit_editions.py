"""Try-its in the editions (plan aio-007 Phase D): the box everywhere, its solution for teachers only."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from publication_fixture import fixture_book
from test_publish_audit import _append_segment, _render_stub
from tryit_fixture import ANSWER, CENTRE, CODE, HIDDEN, MD, SPREAD, cell, tryit, write_cells

from tools.aio.publish import PublishError, build, build_all
from tools.aio.publish_audit import audit

EDITIONS = ("student-print", "student", "answer-key", "teacher")
REASONING = f"The largest entry is nine and the smallest entry is two, so {HIDDEN} they differ by seven."


def add_tryits(repo: Path) -> Path:
    """Put a program Try-it and a short answer into the first unit of the publication fixture."""
    unit = repo / "aio-ml" / "units" / "U1-alpha"
    path = unit / "lessons" / "01-first.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    for number, item in enumerate(cells):
        item["id"] = f"c{number}"
    centre = tryit("t-centre", "centre the prices", "Set `centred`, the prices less their mean, and `width`, "
                                                    "the range of `centred`.")
    spread = tryit("t-spread", "a range by hand", "What is the range of 2, 9 and 4?")
    cells[2:2] = [centre, cell("t-centre-code", CODE, CENTRE["starter"]),
                  spread, cell("t-spread-answer", MD, ANSWER)]
    write_cells(path, cells)
    write_cells(unit / "lesson-solutions.ipynb", [
        cell("s0", MD, "# U1-alpha — Lesson solutions"),
        cell("s1", MD, "#### Try it: centre the prices", tryit="t-centre"),
        cell("s2", CODE, CENTRE["solution"]),
        cell("s3", MD, f"#### Try it: a range by hand\n\n{REASONING}\n\n**Answer:** `7`", tryit="t-spread"),
        cell("s4", CODE, SPREAD["verify"], tags=["verify"])])
    return repo


@pytest.fixture
def repo(tmp_path) -> Path:
    return add_tryits(fixture_book(tmp_path))


def text_of(repo: Path, edition: str) -> str:
    build(repo, "aio-ml", edition)
    return "\n".join(path.read_text(encoding="utf-8") for path in sorted(
        (repo / "aio-ml/build/publish" / edition).glob("*.qmd")))


BOX = """\
::: {.tryitbox}

**Try it: a range by hand**

What is the range of 2, 9 and 4?

**Your answer:** _(write your answer here)_
"""


@pytest.mark.parametrize("edition", ["student-print", "student"])
def test_a_student_edition_prints_the_box_and_no_solution(repo, edition) -> None:
    text = text_of(repo, edition)
    assert text.count("::: {.tryitbox}") == 2 and ".tryitsolution" not in text
    assert BOX + "\n:::\n" in text
    assert "centred = ..." in text and "#### Try it" not in text
    assert HIDDEN not in text and "**Answer:**" not in text and "data.max()" not in text
    # It stands where the lesson has it.
    assert text.index("LESSONCODE") < text.index("Try it: centre") < text.index("Try it: a range") < (
        text.index("AFTERSECTION"))


def test_the_teachers_edition_adds_the_solution_inside_the_box(repo) -> None:
    text = text_of(repo, "teacher")
    assert BOX + f"\n::: {{.tryitsolution}}\n\n{REASONING}\n\n**Answer:** `7`\n\n:::\n\n:::\n" in text
    program = text[text.index("Try it: centre"):text.index("Try it: a range")]
    assert program.index("centred = ...") < program.index(".tryitsolution") < program.index(HIDDEN)
    assert "data.max()" not in text  # a verify cell prints nowhere


def test_the_answer_key_is_unchanged(repo, tmp_path) -> None:
    text = text_of(repo, "answer-key")
    assert "Try it" not in text and HIDDEN not in text
    assert text == text_of(fixture_book(tmp_path / "plain"), "answer-key")


def test_a_lesson_without_tryits_prints_as_before(repo, tmp_path) -> None:
    """The boxes are added; nothing else of the chapter moves."""
    plain = text_of(fixture_book(tmp_path / "plain"), "student")
    boxed = text_of(repo, "student")
    start, stop = boxed.index("::: {.tryitbox}"), boxed.rindex(":::\n") + 5
    assert boxed[:start] + boxed[stop:] == plain


def test_a_teachers_edition_needs_every_solution(repo) -> None:
    path = repo / "aio-ml/units/U1-alpha/lesson-solutions.ipynb"
    raw = json.loads(path.read_text(encoding="utf-8"))
    write_cells(path, raw["cells"][:3])
    with pytest.raises(PublishError, match="Try-it t-spread has no solution"):
        build(repo, "aio-ml", "teacher")
    build(repo, "aio-ml", "student")


# --- the audit ----------------------------------------------------------------------------------------------


@pytest.fixture
def built(repo) -> Path:
    _render_stub(build_all(repo, "aio-ml"))
    return repo


def project(repo: Path, edition: str) -> Path:
    return repo / "aio-ml/build/publish" / edition


def errors(repo: Path) -> list[str]:
    return audit(repo, "aio-ml").errors


def rewrite(repo: Path, edition: str, change) -> None:
    """Change the declared segments of the unit's chapter, and its text with them."""
    folder = project(repo, edition)
    sidecar = folder / "provenance" / "U1-alpha.json"
    raw = json.loads(sidecar.read_text())
    raw["segments"] = change(raw["segments"])
    sidecar.write_text(json.dumps(raw))
    text = "".join(item["sep"] + item["text"] for item in raw["segments"]).lstrip("\n") + "\n"
    (folder / "U1-alpha.qmd").write_text(text)


def test_the_audit_passes(built) -> None:
    assert errors(built) == []


@pytest.mark.parametrize("edition", ["student-print", "student"])
def test_a_planted_solution_in_a_student_edition(built, edition) -> None:
    source = "units/U1-alpha/lesson-solutions.ipynb"
    _append_segment(project(built, edition), "U1-alpha", {
        "kind": "tryit-solution", "sep": "\n\n", "source": source, "cell": 3, "span": [34, 90],
        "text": REASONING, "shift": 1})
    found = errors(built)
    assert any("tryit-solution block from" in error and f"not allowed in {edition}" in error for error in found)
    assert any("fingerprint of solution material" in error for error in found)


def test_a_missing_box(built) -> None:
    def without_the_first(segments):
        start = next(n for n, item in enumerate(segments) if item["text"] == "::: {.tryitbox}")
        stop = next(n for n, item in enumerate(segments) if n > start and item["text"] == ":::")
        return segments[:start] + segments[stop + 1:]

    rewrite(built, "student", without_the_first)
    assert any("has 1 Try-it boxes, and the lesson 2" in error for error in errors(built))


def test_a_box_without_its_solution(built) -> None:
    def without_the_last_solution(segments):
        start = max(n for n, item in enumerate(segments) if item["text"] == "::: {.tryitsolution}")
        stop = next(n for n, item in enumerate(segments) if n > start and item["text"] == ":::")
        return segments[:start] + segments[stop + 1:]

    rewrite(built, "teacher", without_the_last_solution)
    assert any("a Try-it box without its solution" in error for error in errors(built))


def test_a_box_with_the_solution_of_another(built) -> None:
    def swapped(segments):
        """The two solution panels change places; each box still has one."""
        starts = [n for n, item in enumerate(segments) if item["text"] == "::: {.tryitsolution}"]
        panels = [segments[at:next(n for n, item in enumerate(segments) if n > at and item["text"] == ":::") + 1]
                  for at in starts]
        for at, old, new in reversed(list(zip(starts, panels, reversed(panels), strict=True))):
            segments[at:at + len(old)] = new
        return segments

    rewrite(built, "teacher", swapped)
    assert any("the box of Try-it t-centre holds the solution of t-spread" in error for error in errors(built))


def test_a_title_outside_a_box(built) -> None:
    rewrite(built, "student", lambda segments: [
        {**item, "text": "::: {.answers}"} if item["text"] == "::: {.tryitbox}" else item for item in segments])
    assert any("is not in a box" in error for error in errors(built))


def test_a_printed_verify_cell(built) -> None:
    verify = SPREAD["verify"]
    _append_segment(project(built, "teacher"), "U1-alpha", {
        "kind": "tryit-solution-code", "sep": "\n\n", "source": "units/U1-alpha/lesson-solutions.ipynb",
        "cell": 4, "span": [0, len(verify)], "text": f"```python\n{verify}\n```", "transform": "fence"})
    assert any("never prints" in error for error in errors(built))
