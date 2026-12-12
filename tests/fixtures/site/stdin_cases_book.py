"""A `judge` + `test_cases` demo book for plan acsl-cases-001 (fixtures as the ten cases).

`build_stdin_cases_root(path)` is the plan-101 whole-bundle demo book (`demo_book.build_site_root`:
a judge book whose `unit-01-demo` Exercise 1 is a 2-pair fixtures item) with the `test_cases`
flag, a `curriculum/fixture-cases.yaml` opt-in list and these entries:

- `unit-05-stdin` (listed): Exercise 1 *Sum Lines* (tagged `check-stdin-cases`; its solver reads
  with `input()`, `sys.stdin.readline()` and `sys.stdin.read()` on one stream, and one case has a
  blank last input line), Exercise 2 *Echo Count* (untagged: classified `stdin-cases` by the list)
  and Exercise 3, a short answer (the unit introduces `print`, which the short answer defaults to).
- `checkpoint-01-demo` gains Question 3, a 2-pair fixtures program (`assets/q3.py`): a checkpoint
  keeps the judge contract and the `fixtures` export.
- with `bad=True`, `unit-06-bad` (listed too): one program exercise per fixture case rule, each
  written to break that rule only (`BAD`).

`unit-01-demo` stays unlisted, so it keeps the `fixtures` export. The timing cache holds every
fixtures and stdin-cases item (fingerprint-bound, `cpu_ms` 100).
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import yaml

_spec = importlib.util.spec_from_file_location("site_demo_book_for_stdin_cases",
                                               Path(__file__).parent / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)
md, code, write, write_nb = demo_book.md, demo_book.code, demo_book.write, demo_book.write_nb
BOOK = demo_book.BOOK

SUM_SOLVER = (
    "import sys\n"
    "\n"
    "first = int(input())\n"
    "second = int(sys.stdin.readline())\n"
    "rest = sys.stdin.read().split()\n"
    "total = first + second + sum(int(x) for x in rest)\n"
    "if total < 0:\n"
    "    print(\"negative\")\n"
    "else:\n"
    "    print(total)\n"
    "print(\"done\")\n"
)
SUM_INPUTS = ["3\n4\n", "0\n0\n", "-5\n1\n", "1\n2\n3 4\n", "10\n20\n\n", "7\n8\n1\n2\n",
              "-1\n-1\n", "100\n1\n", "  5\n6\n", "2\n2\n-10\n"]


def sum_output(text: str) -> str:
    numbers = [int(line) for line in text.split("\n")[:2]]
    rest = [int(x) for x in "\n".join(text.split("\n")[2:]).split()]
    total = sum(numbers) + sum(rest)
    return ("negative" if total < 0 else str(total)) + "\ndone\n"


ECHO_SOLVER = (
    "count = int(input())\n"
    "for _ in range(count):\n"
    "    word = input()\n"
    "    print(word.upper())\n"
    "print(count)\n"
)
ECHO_INPUTS = ["2\nab\ncd\n", "0\n", "1\nx\n", "3\na\nb\nc\n", "1\n\n", "2\nhi there\nok\n",
               "1\nZz\n", "4\n1\n2\n3\n4\n", "1\n  sp\n", "2\nq\nr\n"]


def echo_output(text: str) -> str:
    lines = text.split("\n")
    count = int(lines[0])
    return "".join(word.upper() + "\n" for word in lines[1:1 + count]) + f"{count}\n"


def statement(number: int, title: str, sample_in: str, sample_out: str, task: str) -> str:
    return (f"## Exercise {number}\n\n### {title}\n\n{task}\n\n### Sample Input\n\n```text\n"
            f"{sample_in}```\n\n### Sample Output\n\nThe program prints:\n\n```text\n"
            f"{sample_out}```")


SUM_TASK = ("Read two whole numbers, one per line, then any more numbers on the lines after. "
            "Print their total, or `negative` when it is below zero, then `done`.")
ECHO_TASK = "Read a count, then that many words; print each in capitals, then the count."


def write_program(entry: Path, number: int, solver: str, inputs: list[str], output_of,
                  outputs: dict[int, str] | None = None) -> None:
    """`assets/ex<N>.py` and its fixture pairs (`outputs` overrides some `.out` texts)."""
    write(entry / "assets" / f"ex{number}.py", solver)
    for n, text in enumerate(inputs, start=1):
        folder = entry / "assets" / f"ex{number}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{n}.in").write_bytes(text.encode("utf-8"))
        out = (outputs or {}).get(n, output_of(text))
        (folder / f"{n}.out").write_bytes(out.encode("utf-8"))


def unit_05_stdin(base: Path) -> None:
    entry = base / "units" / "unit-05-stdin"
    write(entry / "manifest.yaml", "id: unit-05-stdin\nkind: unit\nconcepts:\n"
          "  introduces: [print]\n  requires: [variable]\n  practices: [for-loop]\n")
    write_nb(entry / "exercises.ipynb", [
        md("u6e00", "# Stdin Exercises"),
        md("u6e01", statement(1, "Sum Lines", SUM_INPUTS[0], sum_output(SUM_INPUTS[0]), SUM_TASK),
           tags=["check-stdin-cases"]),
        code("u6e02", ""),
        md("u6e03", statement(2, "Echo Count", ECHO_INPUTS[0], echo_output(ECHO_INPUTS[0]),
                              ECHO_TASK)),
        code("u6e04", ""),
        md("u6e05", "## Exercise 3\n\n### Base Two\n\nWrite 6 in base two.",
           tags=["check-answer"], answer_format={"case": "sensitive", "hint": "a number"}),
        md("u6e06", "**Your answer:** _(write your answer here)_"),
    ])
    write_nb(entry / "solutions.ipynb", [
        md("u6s00", "# Stdin Solutions"),
        md("u6s01", "## Exercise 1"), code("u6s02", SUM_SOLVER),
        md("u6s03", "## Exercise 2"), code("u6s04", ECHO_SOLVER),
        md("u6s05", "## Exercise 3"), md("u6s06", "Six is four plus two.\n\n**Answer:** `110`"),
    ])
    write_program(entry, 1, SUM_SOLVER, SUM_INPUTS, sum_output)
    write_program(entry, 2, ECHO_SOLVER, ECHO_INPUTS, echo_output)


def checkpoint_question_3(base: Path) -> None:
    """A 2-pair fixtures question on the demo checkpoint (a checkpoint keeps `fixtures`)."""
    entry = base / "checkpoints" / "checkpoint-01-demo"
    for name, cells in (("checkpoint.ipynb", [
            md("c1c04", "## Question 3\n\n### Tripler\n\nRead a number; print three times it.\n\n"
                        "### Sample Input\n\n```text\n2\n```\n\n### Sample Output\n\n```text\n6\n```"),
            code("c1c05", "")]),
            ("solutions.ipynb", [md("c1s04", "## Question 3"),
                                 code("c1s05", "print(int(input()) * 3)\n")])):
        path = entry / name
        import nbformat

        notebook = nbformat.read(path, as_version=4)
        notebook.cells.extend(cells)
        nbformat.write(notebook, path)
    write(entry / "assets" / "q3.py", "print(int(input()) * 3)\n")
    write(entry / "assets" / "q3" / "1.in", "2\n")
    write(entry / "assets" / "q3" / "1.out", "6\n")
    write(entry / "assets" / "q3" / "2.in", "5\n")
    write(entry / "assets" / "q3" / "2.out", "15\n")


# --- unit-06-bad: one program exercise per fixture case rule ---------------------------------------

LINE_SOLVER = (
    "n = int(input())\n"
    "if n < 0:\n"
    "    print(\"negative\")\n"
    "else:\n"
    "    print(n * 2)\n"
)
LINE_INPUTS = ["3\n", "0\n", "-1\n", "5\n", "10\n", "7\n", "-8\n", "100\n", "42\n", "1\n"]


def line_output(text: str) -> str:
    n = int(text.split("\n")[0])
    return "negative\n" if n < 0 else f"{n * 2}\n"


# number: (rule, solver, inputs, .out overrides, sample input, sample output)
BAD = {
    1: ("fixture rule 1", LINE_SOLVER, LINE_INPUTS[:9], {}, None, None),  # nine pairs
    2: ("fixture rule 1", LINE_SOLVER, LINE_INPUTS[:9] + ["5\n"], {}, None, None),  # 10 repeats 4
    3: ("fixture rule 8", LINE_SOLVER, LINE_INPUTS[:9] + ["9\r\n"], {}, None, None),  # CRLF
    4: ("fixture rule 8", LINE_SOLVER, LINE_INPUTS[:9] + ["9"], {}, None, None),  # unterminated
    5: ("fixture rule 2", LINE_SOLVER, LINE_INPUTS, {6: "15\n"}, None, None),  # a wrong .out
    6: ("fixture rule 3", "input()\nprint(\"ok\")\n", LINE_INPUTS, {}, None, None),  # all "ok"
    7: ("fixture rule 4", LINE_SOLVER, [t for t in LINE_INPUTS if not t.startswith("-")]
        + ["11\n", "12\n"], {}, None, None),  # never negative
    8: ("fixture rule 5", LINE_SOLVER, LINE_INPUTS, {}, "4\n", "8\n"),  # case 1 is not the sample
    9: ("fixture rule 6", LINE_SOLVER, LINE_INPUTS[:9] + ["9\n" + "x" * 140_000 + "\n"], {},
        None, None),  # over the 130 KB budget
}


def unit_06_bad(base: Path) -> None:
    entry = base / "units" / "unit-06-bad"
    write(entry / "manifest.yaml", "id: unit-06-bad\nkind: unit\nconcepts:\n"
          "  introduces: []\n  requires: [variable]\n  practices: []\n")
    statements, solutions = [md("u7e00", "# Bad Stdin")], [md("u7s00", "# Bad Stdin Solutions")]
    for number, (_rule, solver, inputs, outs, sample_in, sample_out) in BAD.items():
        first = inputs[0]
        sample_in = sample_in or first
        output_of = line_output if solver == LINE_SOLVER else (lambda _text: "ok\n")
        sample_out = sample_out or output_of(first)
        statements += [md(f"u7e{number:02d}", statement(number, f"Bad {number}", sample_in,
                                                        sample_out, "Double a number."),
                          tags=["check-stdin-cases"]),
                       code(f"u7c{number:02d}", "")]
        solutions += [md(f"u7s{number:02d}", f"## Exercise {number}"),
                      code(f"u7d{number:02d}", solver)]

        def safe_output(text: str, output_of=output_of) -> str:
            try:
                return output_of(text)
            except ValueError:
                return "?\n"
        write_program(entry, number, solver, inputs, safe_output, outs)
    write_nb(entry / "exercises.ipynb", statements)
    write_nb(entry / "solutions.ipynb", solutions)


# --- the timing cache --------------------------------------------------------------------------------


def write_timings(root: Path, cpu_ms: int = 100) -> None:
    """The committed timing cache for every fixtures and stdin-cases item of the fixture book."""
    from tools.export.answers import solver_fingerprint
    from tools.export.timing import CACHE_VERSION, cache_path

    items = {}
    for folder, cell, stem in (("units/unit-01-demo", "u1e01", "ex1"),
                               ("units/unit-05-stdin", "u6e01", "ex1"),
                               ("units/unit-05-stdin", "u6e03", "ex2"),
                               ("checkpoints/checkpoint-01-demo", "c1c04", "q3")):
        entry = Path(root) / BOOK / folder
        assets = entry / "assets"
        kind = "exercises" if folder.startswith("units") else "checkpoint"
        pairs = sorted((int(inp.stem), inp, inp.with_suffix(".out"))
                       for inp in (assets / stem).glob("*.in"))
        items[f"{BOOK}/{entry.name}/{kind}/{cell}"] = {
            "cpu_ms": cpu_ms, "measured_ms": 20, "cases": len(pairs),
            "fingerprint": solver_fingerprint(assets / f"{stem}.py", pairs)}
    data = {"version": CACHE_VERSION, "book": BOOK, "items": items}
    write(cache_path(root, BOOK), json.dumps(data, sort_keys=True, indent=1) + "\n")


def write_opt_in(root: Path, converted: list[str], complete: bool = False) -> None:
    write(Path(root) / BOOK / "curriculum" / "fixture-cases.yaml",
          yaml.safe_dump({"converted": converted, "complete": complete}, sort_keys=False))


def build_stdin_cases_root(root: Path, bad: bool = False) -> Path:
    """The site demo book with `test_cases: true`, `unit-05-stdin` listed in the opt-in list (and
    `unit-06-bad`, listed too, when `bad`; no export can pass it)."""
    root = demo_book.build_site_root(root)
    books = root / "books.yaml"
    books.write_text(books.read_text(encoding="utf-8") + "  test_cases: true\n", encoding="utf-8")
    base = root / BOOK
    unit_05_stdin(base)
    checkpoint_question_3(base)
    syllabus = demo_book.SYLLABUS + "| 6 | `unit-05-stdin` | Stdin |\n"
    converted = ["unit-05-stdin"]
    if bad:
        unit_06_bad(base)
        syllabus += "| 7 | `unit-06-bad` | Bad |\n"
        converted.append("unit-06-bad")
    (base / "syllabus.md").write_text(syllabus, encoding="utf-8")
    write_opt_in(root, converted)
    write_timings(root)
    demo_book.git_add(root)
    return root
