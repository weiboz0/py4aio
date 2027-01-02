"""A small book with markers and Try-its (plan aio-007), which a test then breaks.

`TryItBook(tmp_path)` has two units. `01-F1-alpha` comes earlier and shows `np.ones` and `.mean`.
`02-F2-beta` teaches four concepts in two session notebooks: `centring` (a program Try-it), `spread` and
`scale`, which share a cell (a short answer each), and `ranking` (a function to write) in the second.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path
from typing import Any

from site_fixture import write_yaml

from aio_tools import cases as cc
from aio_tools import parity_audit as pa

MD, CODE = "markdown", "code"
ANSWER = "**Your answer:** _(write your answer here)_"
HIDDEN = "SENTINELSOLUTION"  # stands in every hidden source of a Try-it


def cell(name: str, kind: str, source: str, **metadata: Any) -> dict[str, Any]:
    found = {"cell_type": kind, "id": name, "metadata": metadata, "source": source}
    return found if kind == MD else {**found, "execution_count": None, "outputs": []}


def write_cells(path: Path, cells: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": cells, "metadata": {}, "nbformat": 4, "nbformat_minor": 5},
                               indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def tryit(name: str, title: str, text: str) -> dict[str, Any]:
    return cell(name, MD, f"#### Try it: {title}\n\n{text}", tags=["try-it"])


CENTRE = {
    "starter": ("import numpy as np\n\nprices = np.array([4.0, 7.0, 10.0])\n\n"
                "# YOUR CODE HERE\ncentred = ...\nwidth = ..."),
    "solution": ("import numpy as np\n\nprices = np.array([4.0, 7.0, 10.0])\n\n"
                 f"# {HIDDEN}: take the mean away\ncentred = prices - prices.mean()\n"
                 "width = centred.max() - centred.min()\n\nassert centred.shape == (3,)"),
    "entry": {
        "concept": "centring", "minutes": 4, "form": "program",
        "answers": [{"what": "centred", "place": "part", "observe": "centred", "under": "substituted"},
                    {"what": "width", "place": "part", "observe": "width", "under": "substituted"}],
        "sets": [{"prices": f"np.array([{one}, 2.5, {one} * 11, 0.25])"} for one in (1.5, 3.25, 6.5, 0.75, 9.5)],
    },
    "mistakes": [("not centred", " - prices.mean()", " - prices.min()")],
}
RANK = {
    "starter": ("import numpy as np\n\n\ndef top(values, count):\n    # YOUR CODE HERE\n    ..."),
    "solution": (f"import numpy as np\n\n\ndef top(values, count):\n    # {HIDDEN}: best first\n"
                 "    return np.argsort(-values)[:count]\n\nassert top(np.array([1.0, 3.0]), 1)[0] == 1"),
    "entry": {
        "concept": "ranking", "minutes": 5, "form": "expression",
        "answers": [{"what": "top", "place": "part", "observe": "top(scores, 2)", "under": "substituted"}],
        "sets": [{"scores": f"np.array({row})"} for row in (
            [0.1, 0.4, 0.3], [0.9, 0.4, 0.3], [0.1, 0.2, 0.3], [0.5, 0.4, 0.8], [0.6, 0.7, 0.2],
            [0.1, 0.4, 0.3, 0.9], [0.9, 0.4, 0.3, 0.1], [0.1, 0.2, 0.3, 0.4], [0.5, 0.9, 0.8, 0.1],
            [0.6, 0.2, 0.7, 0.3])],
    },
    "mistakes": [("worst first", "-values", "values")],
}
SPREAD = {
    "heading": (f"The largest is 9 and the smallest is 2 ({HIDDEN}).\n\n**Answer:** `7`"),
    "verify": f"import numpy as np\n\n# {HIDDEN}\ndata = np.array([2, 9, 4])\n"
              "assert str(data.max() - data.min()) == \"7\"",
    "entry": {"concept": "spread", "minutes": 3, "check": "answer",
              "answer_format": {"case": "insensitive", "hint": "A whole number"}},
}
SCALE = {
    "heading": f"Two rows of three stay two rows ({HIDDEN}).\n\n**Answer:** `(2, 3)`",
    "verify": f"import numpy as np\n\n# {HIDDEN}\ntable = np.ones(6).reshape(2, -1) / 5\n"
              "assert str(table.shape) == \"(2, 3)\"",
    "entry": {"concept": "scale", "minutes": 3, "check": "answer",
              "answer_format": {"case": "insensitive", "hint": "A shape, written (a, b)"}},
}


class TryItBook:
    """The parts of the book; change them, then `write()`."""

    def __init__(self, tmp_path: Path, folder: str = "repo") -> None:
        self.root = tmp_path / folder / "aio-ml"
        self.unit = self.root / "units" / "02-F2-beta"
        self.mistakes_folder = tmp_path / "mistakes"
        self.flags: dict[str, Any] = {"teaching_markers": True, "test_cases": True}
        self.head: dict[str, Any] = {"cases_version": 1, "unit": "F2-beta", "items": {},
                                     "try-its-complete": True}
        centre, rank = copy.deepcopy(CENTRE), copy.deepcopy(RANK)
        spread, scale = copy.deepcopy(SPREAD), copy.deepcopy(SCALE)
        self.entries = {"t-centre": centre["entry"], "t-spread": spread["entry"],
                        "t-scale": scale["entry"], "t-rank": rank["entry"]}
        self.mistakes = {"t-centre": centre["mistakes"], "t-rank": rank["mistakes"]}
        self.lessons: dict[str, list[dict[str, Any]]] = {
            "lesson.ipynb": [cell("o0", MD, "# F2-beta — Beta (Unit Overview)"),
                             cell("o1", MD, "<!-- api-card -->\n## Code in this unit\n\n- `np.argsort(a)`")],
            "lessons/01-first.ipynb": [
                cell("a0", MD, "# F2-beta — Session 01"),
                cell("a1", MD, "## 1. Centring\n\nTake the mean away.", teaches=["centring"]),
                cell("a2", CODE, ("import numpy as np\n\nraw = np.array([1.0, 2.0])\nprint(raw - raw.mean())\n"
                                  "print(raw.max(), raw.min())")),
                tryit("t-centre", "centre the prices", "Set `centred`, and `width`, its range."),
                cell("t-centre-code", CODE, centre["starter"]),
                cell("a3", MD, "\n## 2. Spread and scale\n\nThe range, as in `np.ptp(raw)`.",
                     teaches=["spread", "scale"]),
                cell("a4", CODE, "low = raw.min()\nprint(low)"),
                tryit("t-spread", "a range by hand", "What is the range of 2, 9 and 4?"),
                cell("t-spread-answer", MD, ANSWER),
                tryit("t-scale", "a scaled table", "A table has two rows of three. Every entry is divided by "
                                                   "5. What is its shape?"),
                cell("t-scale-answer", MD, ANSWER),
                cell("a5", MD, "## 3. Common Pitfalls\n\nMind the axis."),
                cell("a6", MD, "## Checkpoint answers\n\nThe answer is seven."),
            ],
            "lessons/02-second.ipynb": [
                cell("b0", MD, "# F2-beta — Session 02\n\n**Warm-up.** What is a rank?\n\n"
                               "**Collected answers.** A place in an order."),
                cell("b1", MD, "## 4. Ranking\n\nBest first.", teaches=["ranking"]),
                cell("b2", CODE, "import numpy as np\n\norder = np.argsort(np.array([3.0, 1.0]))\nprint(order)"),
                tryit("t-rank", "the best few", "Write `top(values, count)`: where the largest `count` stand, "
                                                "best first."),
                cell("t-rank-code", CODE, rank["starter"]),
                cell("b3", MD, "## Exam Connections\n\nOften asked."),
            ],
        }
        self.solutions = [
            cell("s0", MD, "# F2-beta — Lesson solutions"),
            cell("s1", MD, "#### Try it: centre the prices", tryit="t-centre"),
            cell("s2", CODE, centre["solution"]),
            cell("s3", MD, f"#### Try it: a range by hand\n\n{spread['heading']}", tryit="t-spread"),
            cell("s4", CODE, spread["verify"], tags=["verify"]),
            cell("s5", MD, f"#### Try it: a scaled table\n\n{scale['heading']}", tryit="t-scale"),
            cell("s6", CODE, scale["verify"], tags=["verify"]),
            cell("s7", MD, "#### Try it: the best few", tryit="t-rank"),
            cell("s8", CODE, rank["solution"]),
        ]
        self.rows = {
            "centring": {"notebook": "lessons/01-first.ipynb", "cell": "a1", "heading": "1. Centring",
                         "tryit": "program", "task": "Centre."},
            "spread": {"notebook": "lessons/01-first.ipynb", "cell": "a3", "heading": "2. Spread and scale",
                       "shares_cell_with": "scale", "tryit": "answer", "task": "Range."},
            "scale": {"notebook": "lessons/01-first.ipynb", "cell": "a3", "heading": "2. Spread and scale",
                      "shares_cell_with": "spread", "tryit": "answer", "task": "Scale."},
            "ranking": {"notebook": "lessons/02-second.ipynb", "cell": "b1", "heading": "4. Ranking",
                        "tryit": "program", "task": "Rank."},
        }
        self.practice = {"set": "B", "statement": "import numpy as np\n\nv = np.array([5.0, 1.0])\nbig = ...",
                         "solution": ("import numpy as np\n\nv = np.array([5.0, 1.0])\n"
                                      "big = np.sqrt((v * v).sum()) * 2 + len(v)\nassert big > 0")}

    def find(self, name: str) -> dict[str, Any]:
        """A cell of the lesson or of the solutions, by its id."""
        return next(item for cells in (*self.lessons.values(), self.solutions) for item in cells
                    if item["id"] == name)

    def move(self, names: list[str], before: str, part: str = "lessons/01-first.ipynb") -> None:
        """Take cells out of their notebook and put them before another cell of `part`."""
        moved = [self.find(name) for name in names]
        for cells in self.lessons.values():
            cells[:] = [item for item in cells if item["id"] not in names]
        at = next((number for number, item in enumerate(self.lessons[part]) if item["id"] == before),
                  len(self.lessons[part]))
        self.lessons[part][at:at] = moved

    def drop(self, *names: str) -> None:
        for cells in (*self.lessons.values(), self.solutions):
            cells[:] = [item for item in cells if item["id"] not in names]

    def write(self) -> TryItBook:
        write_yaml(self.root.parent / "books.yaml", {"books_version": 2, "books": [{
            "id": "aio-ml", "number": 4, "root": "aio-ml", "depends_on": [], "content_model": "aio",
            "aio_round": 1, "title": "Fixture", "subtitle": "Round 1", **self.flags}]})
        earlier = self.root / "units" / "01-F1-alpha"
        write_yaml(earlier / "manifest.yaml", {"unit": "F1-alpha", "concepts_taught": [], "practice": []})
        write_cells(earlier / "lesson.ipynb", [
            cell("e0", MD, "# F1-alpha — Alpha (Unit Overview)\n\nBuild with `np.array(…)`."),
            cell("e1", CODE, "import numpy as np\n\nprint(np.ones(3).mean(), np.zeros(2).reshape(2, 1))")])
        write_yaml(self.unit / "manifest.yaml", {
            "unit": "F2-beta", "concepts_taught": list(self.rows), "practice": [
                {"id": "F2-p01", "type": "drill", "set": self.practice["set"], "concepts": ["centring"],
                 "path": "practice/p01.ipynb", "solution_path": "practice/p01_solution.ipynb"}]})
        for suffix, name in (("", "statement"), ("_solution", "solution")):
            write_cells(self.unit / "practice" / f"p01{suffix}.ipynb", [
                cell("p0", MD, "# F2-beta — Practice p01\n\nSet `big`."), cell("p1", CODE, self.practice[name])])
        for part, cells in self.lessons.items():
            write_cells(self.unit / part, cells)
        write_cells(self.unit / "lesson-solutions.ipynb", self.solutions)
        write_yaml(self.unit / cc.FILE, {**self.head, "try-its": self.entries})
        pa.save_table(self.root, {"parity_audit_version": 1, "book": "aio-ml", "units": [
            {"unit": "F1-alpha", "concepts": [], "items": []},
            {"unit": "F2-beta", "concepts": [{"concept": name, **row} for name, row in self.rows.items()],
             "items": []}]})
        self.mistakes_folder.mkdir(exist_ok=True)
        (self.mistakes_folder / "F2_beta.py").write_text(f"MISTAKES = {self.mistakes!r}\n", encoding="utf-8")
        return self

    def teaching(self, **options: Any) -> Any:
        from aio_tools.teaching import check_teaching

        return check_teaching(self.write().root, **options)

    def cases(self, **options: Any) -> Any:
        return cc.check_cases(self.write().root, **{"jobs": 0, "mistakes": self.mistakes_folder, **options})
