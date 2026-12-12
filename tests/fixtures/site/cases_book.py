"""A `test_cases` demo book for plan cases-001 Phase B (the case exporter, cases-check, schema
2.2.0 and the answer model's case checks).

`build_cases_root(path)` is the plan-101 whole-bundle demo book (`demo_book.build_site_root`) with
the `test_cases` flag (and, like python-concepts, without `judge`) and two more units:

- `unit-03-cases` (`complete: true`): every case form the design names.
  1 *Medal Ladder* (given-values; its statement names every medal), 2 *Garden Border*
  (expression; the solution also prints its sample call), 3 a class method, 4 an identity
  predicate, 5 a module global, 6 a file written then read (`files:`), 7 stdin, 8 `observe:`,
  9 a turtle square (solution asset `assets/solutions_ex9.py`), 10 a predict item (no cases).
- `unit-04-bad` (`complete: false`): one exercise per CI rule, each written to break that rule.

These cases are temporary fixtures; the real unit-3 `cases.yaml` is Phase E content.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import yaml

_spec = importlib.util.spec_from_file_location("site_demo_book_for_cases",
                                               Path(__file__).parent / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb

MEDALS = ("Gold", "Silver", "Bronze", "Merit")
SCORES = [95, 85, 75, 65, 100, 90, 80, 70, 0, 89]
MEDAL_STATEMENT = (
    "## Exercise 1\n\n### Medal Ladder\n\n"
    "A score of 90 or more wins `Gold`, 80 or more `Silver`, 70 or more `Bronze`; anything "
    "lower gets `Merit`. Print the medal for `score`.\n\n"
    "For `score = 95` the program prints `Gold`.")
MEDAL_SOLUTION = (
    "score = 95\n"
    "if score >= 90:\n    print(\"Gold\")\n"
    "elif score >= 80:\n    print(\"Silver\")\n"
    "elif score >= 70:\n    print(\"Bronze\")\n"
    "else:\n    print(\"Merit\")\n")

BORDER_SOLUTION = (
    "def border(length, width):\n"
    "    return 2 * (length + width)\n\n\n"
    "print(border(8, 5))\n"
    "assert border(8, 5) == 26\n")
RECT_SOLUTION = (
    "class Rect:\n"
    "    def __init__(self, width, height):\n"
    "        self.width = width\n"
    "        self.height = height\n\n"
    "    def area(self):\n"
    "        return self.width * self.height\n\n\n"
    "assert Rect(3, 4).area() == 12\n")
CLOSEST_SOLUTION = (
    "def closest(points, target):\n"
    "    best = points[0]\n"
    "    for point in points:\n"
    "        if abs(point[0] - target[0]) + abs(point[1] - target[1]) < "
    "abs(best[0] - target[0]) + abs(best[1] - target[1]):\n"
    "            best = point\n"
    "    return best\n\n\n"
    "pts = [(1, 2), (0, 1)]\n"
    "assert closest(pts, (0, 0)) is pts[1]\n")
TOTAL_SOLUTION = (
    "total = 0\n\n\n"
    "def add(n):\n"
    "    global total\n"
    "    total = total + n\n\n\n"
    "add(4)\n"
    "assert total == 4\n")
FILE_SOLUTION = (
    "def append_line(name, text):\n"
    "    with open(name, \"a\") as handle:\n"
    "        handle.write(text + \"\\n\")\n"
    "    with open(name) as handle:\n"
    "        return len(handle.read().splitlines())\n\n\n"
    "assert append_line(\"fresh.txt\", \"c\") == 1\n")
GREET_SOLUTION = "name = input(\"Name? \")\nprint(f\"Hello, {name}!\")\n"
COUNT_SOLUTION = (
    "n = 3\n"
    "printed = []\n"
    "i = 0\n"
    "while i < n:\n"
    "    printed.append(i)\n"
    "    i = i + 1\n"
    "print(printed)\n")
SQUARE_ASSET = (
    "size = 50\n\n"
    "import turtle\n\n"
    "for _ in range(4):\n"
    "    turtle.forward(size)\n"
    "    turtle.left(90)\n"
    "turtle.done()\n")
# The run_path call is what marks a turtle exercise's solution as its asset (`case_solution`).
SQUARE_CELL = ('import runpy\n\nrunpy.run_path("assets/solutions_ex9.py")\n')

NAMES = ["Sam", "Ada", "Lin", "Bo", "Kai", "Mo", "Zoe", "Ivy", "Raj", "Eli"]


def _cases_yaml() -> dict:
    files_cases = [{"expr": f"append_line(\"start.txt\", \"{word}\")"}
                   for word in ("c", "d", "e", "f", "g", "h", "i", "j", "k")]
    files_cases.append({"expr": "append_line(\"new.txt\", \"x\")"})
    return {
        "complete": True,
        "exercises": {
            1: {"given": ["score"], "cases": [{"score": s} for s in SCORES]},
            2: {"cases": [{"expr": f"border({a}, {b})"}
                          for a, b in [(8, 5), (1, 1), (0, 0), (10, 2), (3, 7), (6, 6), (2, 9),
                                       (4, 1), (12, 3), (5, 0)]]},
            3: {"cases": [{"expr": f"Rect({w}, {h}).area()"}
                          for w, h in [(3, 4), (1, 1), (0, 5), (2, 8), (7, 7), (10, 3), (6, 1),
                                       (4, 9), (5, 5), (11, 2)]]},
            4: {"cases": [{"setup": f"pts = [(1, 2), (0, {k}), (5, 5)]",
                           "expr": f"closest(pts, ({k}, 0)) is pts[{1 if k < 3 else 2}]"}
                          for k in range(10)]},
            5: {"cases": [{"setup": f"total = {k}\nadd({k + 1})", "expr": "total"}
                          for k in range(10)]},
            6: {"files": {"start.txt": "a\nb\n"}, "cases": files_cases},
            7: {"stdin": True, "cases": [[name] for name in NAMES]},
            8: {"given": ["n"], "observe": "i", "cases": [{"n": k} for k in (3, 0, 1, 2, 4, 5, 6, 7,
                                                                              8, 9)]},
            9: {"given": ["size"], "observe": "turtle_segments()",
                "cases": [{"size": s} for s in (50, 10, 20, 30, 40, 60, 70, 80, 90, 100)]},
        },
        "try-its": {},
    }


def unit_03_cases(base: Path) -> None:
    entry = base / "units" / "unit-03-cases"
    write(entry / "manifest.yaml", "id: unit-03-cases\nkind: unit\nconcepts:\n"
          "  introduces: []\n  requires: [print, input, variable, for-loop, def-function]\n"
          "  practices: []\n")
    expected = ["check-expected-output"]
    asserts = ["check-asserts"]
    write_nb(entry / "exercises.ipynb", [
        md("u4e00", "# Case Exercises"),
        md("u4e01", MEDAL_STATEMENT, tags=expected),
        code("u4e02", "score = 95\n\n# Print the medal.\n"),
        md("u4e03", "## Exercise 2\n\n### Garden Border\n\nWrite `border(length, width)` so it "
           "returns the fence length around a garden. `border(8, 5)` is `26`.", tags=asserts),
        code("u4e04", "def border(length, width):\n    pass\n"),
        md("u4e05", "## Exercise 3\n\n### Rectangles\n\nGive `Rect` an `area()` method.",
           tags=asserts),
        code("u4e06", "class Rect:\n    def __init__(self, width, height):\n        pass\n"),
        md("u4e07", "## Exercise 4\n\n### Closest Point\n\nWrite `closest(points, target)`; it "
           "returns the point itself, not a copy.", tags=asserts),
        code("u4e08", "def closest(points, target):\n    pass\n\n\npts = [(1, 2), (0, 1)]\n"),
        md("u4e09", "## Exercise 5\n\n### Running Total\n\nWrite `add(n)`, which adds `n` to the "
           "global `total`.", tags=asserts),
        code("u4e10", "total = 0\n\n\ndef add(n):\n    pass\n"),
        md("u4e11", "## Exercise 6\n\n### Line Counter\n\nWrite `append_line(name, text)`: "
           "append `text` as a line, then return how many lines the file has.", tags=asserts),
        code("u4e12", "def append_line(name, text):\n    pass\n"),
        md("u4e13", "## Exercise 7\n\n### Greeter\n\nAsk for a name and greet the person with "
           "`Hello, <name>!`."),
        code("u4e14", ""),
        md("u4e15", "## Exercise 8\n\n### Counting Up\n\nCollect `0` up to `n - 1` in `printed` "
           "and print the list; leave `i` at `n`.", tags=expected),
        code("u4e16", "n = 3\n"),
        md("u4e17", "## Exercise 9\n\n### Square\n\nDraw a square with sides of `size`.",
           tags=["check-self"]),
        code("u4e18", "size = 50\n\nimport turtle\n"),
        md("u4e19", "## Exercise 10\n\n### Trace\n\nWhat does this code print?"),
        code("u4e20", "print(2 + 3)"),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u4s00", "# Case Solutions"),
        md("u4s01", "## Exercise 1"), code("u4s02", MEDAL_SOLUTION),
        md("u4s03", "## Exercise 2"), code("u4s04", BORDER_SOLUTION),
        md("u4s05", "## Exercise 3"), code("u4s06", RECT_SOLUTION),
        md("u4s07", "## Exercise 4"), code("u4s08", CLOSEST_SOLUTION),
        md("u4s09", "## Exercise 5"), code("u4s10", TOTAL_SOLUTION),
        md("u4s11", "## Exercise 6"), code("u4s12", FILE_SOLUTION),
        md("u4s13", "## Exercise 7"), code("u4s14", GREET_SOLUTION),
        md("u4s15", "## Exercise 8"), code("u4s16", COUNT_SOLUTION),
        md("u4s17", "## Exercise 9"), code("u4s18", SQUARE_CELL),
        md("u4s19", "## Exercise 10"), code("u4s20", "print(2 + 3)"),
    ])
    write(entry / "assets" / "solutions_ex9.py", SQUARE_ASSET)
    write(entry / "cases.yaml", yaml.safe_dump(_cases_yaml(), sort_keys=False))


# --- unit-04-bad: one exercise per CI rule ----------------------------------------------------------

BAD = {
    # number: (starter, solution, entry)
    1: ("n = 2\n", "n = 2\nprint(10 // n)\n",  # rule 2: case n = 0 divides by zero
        {"given": ["n"], "cases": [{"n": k} for k in (2, 1, 3, 4, 5, 6, 7, 8, 9, 0)]}),
    2: ("score = 95\n", "score = 95\nprint(\"Gold\")\n",  # rule 3 (and 4): score never read
        {"given": ["score"], "cases": [{"score": s} for s in SCORES]}),
    3: ("score = 95\n", "score = 95\nprint(score > -1)\n",  # rule 4: always True
        {"given": ["score"], "cases": [{"score": s} for s in SCORES]}),
    4: ("score = 95\n", MEDAL_SOLUTION,  # rule 5: no case reaches Bronze or Merit
        {"given": ["score"], "cases": [{"score": s} for s in (95, 85, 90, 91, 92, 93, 94, 96,
                                                              81, 82)]}),
    5: ("score = 95\n", "total = 0\nscore = 95\nprint(score + total)\n",  # rule 6: not first
        {"given": ["score"], "cases": [{"score": s} for s in SCORES]}),
    6: ("n = 5\n", "n = 5\nn = 3\nprint(n)\n",  # rule 7: the reference redefines n
        {"given": ["n"], "cases": [{"n": k} for k in (5, 1, 2, 3, 4, 6, 7, 8, 9, 10)]}),
    7: ("total = 0\n\n\ndef add(n):\n    pass\n", TOTAL_SOLUTION,  # rule 8: setup misses total
        {"cases": [{"setup": f"add({k})", "expr": "total"} for k in range(10)]}),
    8: ("score = 95\n", MEDAL_SOLUTION,  # case 1 is not the worked sample (rule 6)
        {"given": ["score"], "cases": [{"score": s} for s in (85, 95, 75, 65, 100, 90, 80, 70, 0,
                                                              89)]}),
}


def unit_04_bad(base: Path) -> None:
    entry = base / "units" / "unit-04-bad"
    write(entry / "manifest.yaml", "id: unit-04-bad\nkind: unit\nconcepts:\n"
          "  introduces: []\n  requires: [print, variable, def-function]\n  practices: []\n")
    statements, solutions = [md("u5e00", "# Bad Exercises")], [md("u5s00", "# Bad Solutions")]
    for number, (starter, solution, _entry) in BAD.items():
        tag = ["check-asserts"] if "def " in starter else ["check-self"]
        statements += [md(f"u5e{number:02d}", f"## Exercise {number}\n\n### Bad {number}\n\n"
                          "Do the task.", tags=tag), code(f"u5c{number:02d}", starter)]
        solutions += [md(f"u5s{number:02d}", f"## Exercise {number}"),
                      code(f"u5d{number:02d}", solution)]
    write_nb(entry / "exercises.ipynb", statements)
    write_nb(entry / "solutions.ipynb", solutions)
    write(entry / "cases.yaml", yaml.safe_dump(
        {"complete": False, "exercises": {n: e for n, (_s, _sol, e) in BAD.items()},
         "try-its": {}}, sort_keys=False))


def build_cases_root(root: Path, bad: bool = False) -> Path:
    """The site demo book with `test_cases: true` and `unit-03-cases` (plus `unit-04-bad` when
    `bad`, which no export can pass)."""
    root = demo_book.build_site_root(root)
    books = root / "books.yaml"
    # Like python-concepts: `test_cases` without `judge` (plan acsl-cases-001 fixture rule 7: a
    # judge book's cases are its fixtures, and a `cases.yaml` there fails).
    text = books.read_text(encoding="utf-8").replace("  judge: true\n", "")
    books.write_text(text + "  test_cases: true\n", encoding="utf-8")
    base = root / demo_book.BOOK
    unit_03_cases(base)
    syllabus = demo_book.SYLLABUS + "| 6 | `unit-03-cases` | Cases |\n"
    if bad:
        unit_04_bad(base)
        syllabus += "| 7 | `unit-04-bad` | Bad |\n"
    (base / "syllabus.md").write_text(syllabus, encoding="utf-8")
    demo_book.git_add(root)
    return root
