"""The jobs of the two-runtime run of the aio test cases (plan aio-006 Phase E): which programs, and the
verdicts that they get in CPython. The run itself is runner/scripts/case-runs.ts."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest
from conftest import ROOT
from test_site_cases import Book

from aio_tools import case_runs, parity_audit, site_runnable
from aio_tools import cases as cc

pytestmark = pytest.mark.skipif(not (ROOT / "runner" / "packages.json").is_file(),
                                reason="this repository has no runner (py4aio)")
RIGHT = "gaps = a[1:] ** 2 - a[:-1] ** 2\nlimit = 3.5\nshare = float(np.mean(gaps)) / limit\nverdict = 'small'\n"
WRONG = ("the squares are forgotten", "np.diff(a ** 2)", "np.diff(a)")


@pytest.fixture
def book(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Book:
    made = Book(tmp_path, monkeypatch)
    made.write()
    return made


def _jobs(book: Book, independent: str = RIGHT, mistake: tuple[str, str, str] = WRONG
          ) -> tuple[dict[str, dict], list[str]]:
    for folder, name, rows in ((cc.INDEPENDENT, "SOLUTIONS", [("a tester", independent)]),
                               (cc.MISTAKES, "MISTAKES", [mistake])):
        path = book.tmp / "tests" / folder / "F1_alpha.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name} = {{'F1-p03': {rows!r}}}\n")
    out = book.tmp / "jobs.cases.json"
    _items, _programs, errors = case_runs.write_jobs(
        book.repo, "aio-ml", out, jobs=1, tests=book.tmp / "tests", runs=site_runnable.RUNS)
    return {item["key"].split("/")[2]: item for item in json.loads(out.read_text())["items"]}, errors


def _right(item: dict, name: str) -> int:
    program, = [one for one in item["programs"] if one["name"].startswith(name)]
    return sum(verdict == ["value", "right", ""] for verdict in program["verdicts"])


def test_every_kind_of_program_has_its_verdicts(book: Book) -> None:
    items, errors = _jobs(book)
    assert errors == [] and set(items) == {"p02", "p03"}
    item = items["p03"]
    total = len(item["cases"])
    assert [one["name"].partition(":")[0] for one in item["programs"]] == [
        "reference", "lists", "numbers", *parity_audit.MUTANTS, "mistake 1", "independent 1"]
    assert item["key"].endswith("#cases") and item["cwd"].endswith("/practice")
    assert _right(item, "reference") == _right(item, "independent") == total
    assert _right(item, "mistake") < total
    # `share` is demanded as a float: NumPy's own passes, and its integer or an array would not.
    assert _right(item, "numbers") == total
    # The wrong values really are in place, and the item that has no file of its own still has them.
    for mutant in ("zeros", "ones", "shifted"):
        assert _right(item, mutant) == 0, mutant
        assert _right(items["p02"], mutant) == 0, mutant


@pytest.mark.parametrize(("change", "total", "trips"), [
    ("lists", 7.5, (3, True)), ("zeros", 0.0, (0, False)), ("ones", 1.0, (1, True)), ("shifted", 8.5, (4, False)),
    ("reversed", 7.5, (True, 3))])
def test_a_program_without_numpy_can_be_changed(monkeypatch: pytest.MonkeyPatch, change: str, total: float,
                                                trips: tuple) -> None:
    """An item in plain Python runs in a Python that has no packages."""
    program = case_runs.changed_program("total = 7.5\ntrips = (3, True)\n", ["total", "trips"], [], change)
    for name in ("numpy", "pandas"):
        monkeypatch.setitem(sys.modules, name, None)
    space: dict = {}
    exec(program, space)  # noqa: S102
    assert (space["total"], space["trips"]) == (total, trips)
    assert [type(one) for one in space["trips"]] == [type(one) for one in trips]


def test_a_change_that_does_not_happen_is_an_error(book: Book, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(case_runs, "_helpers", lambda: "raise NameError('no helpers')\n")
    monkeypatch.setattr(cc, "supervise", lambda tasks, work, *_args, **_more: [
        work(task, str(book.tmp / f"work{at}")) for at, task in enumerate(tasks)])
    monkeypatch.setattr("aio_tools.site_cases.digests", lambda items, _jobs: {
        item.id: ["sha256:" + "0" * 64] * len(item.numbered) for item, _key in items})
    items, errors = _jobs(book)
    assert items == {} and sorted(errors) == ["F1-p02: RuntimeError", "F1-p03: RuntimeError"]


@pytest.mark.parametrize(("change", "said"), [
    ({"independent": RIGHT.replace("np.mean", "np.sum")}, "the independent solution 1 does not pass"),
    ({"mistake": ("nothing", "not in the solution", "x")}, "the mistake 'nothing' does not apply")])
def test_a_program_that_cannot_be_used_is_an_error(book: Book, change: dict, said: str) -> None:
    items, errors = _jobs(book, **change)
    assert "p03" not in items and len(errors) == 1 and said in errors[0]


def test_the_generated_text_is_the_one_that_the_browser_records_are_of() -> None:
    """Each item's row in browser_runs.json is of programs that carry this text, and no other check
    notices that it changed. After a change that is meant: `scripts/browser-runs.sh --write`."""
    assert hashlib.sha256(case_runs._helpers().encode()).hexdigest()[:16] == "65756242cc878d79"


def test_a_changed_program_changes_the_digest(book: Book) -> None:
    before = _jobs(book)[0]["p03"]["digest"]
    assert _jobs(book)[0]["p03"]["digest"] == before
    assert _jobs(book, independent=RIGHT + "# other\n")[0]["p03"]["digest"] != before


@pytest.mark.parametrize("text", ["SOLUTIONS = make()\n", "SOLUTIONS = {'a': [('x',)]}\n", "x = 1\n", "(\n"])
def test_the_solutions_file_is_read_as_a_literal(tmp_path: Path, text: str) -> None:
    assert cc.read_independent(tmp_path / "none.py") == {}
    path = tmp_path / "F1.py"
    path.write_text(text)
    with pytest.raises(cc.CasesError, match="must be a literal"):
        cc.read_independent(path)
