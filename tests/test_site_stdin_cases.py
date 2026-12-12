"""Converted judge fixtures as design 015 ten-case items (plan acsl-cases-001 Phases B, C, E).

The fixture book (`tests/fixtures/site/stdin_cases_book.py`) is the demo judge book with the
`test_cases` flag and a `fixture-cases.yaml` opt-in list: `unit-05-stdin` is listed (two program
exercises and a short answer), `unit-01-demo` is not (a 2-pair fixtures item), the checkpoint
gains a 2-pair fixtures question, and `unit-06-bad` (listed, `bad=True`) breaks one fixture case
rule per exercise. Every test keys on the flags and the list, never on a book id.
"""

from __future__ import annotations

import hashlib
import importlib.util
import inspect
import json
import shutil
import sys
from pathlib import Path

import nbformat
import pytest
import yaml

from tools import cases as cases_mod
from tools.cases import (
    cases_findings,
    converted_units,
    entry_rule_findings,
    fixture_entry,
    load_case_norm,
    load_fixture_cases,
    read_stdin_fixture,
    write_fixture_outputs,
)
from tools.export import answers
from tools.export.answer_model import AnswerModel
from tools.export.bundle import dumps, export_book, schema_findings
from tools.export.classify import item_kind, propose_kind
from tools.export.items import entry_items, export_item
from tools.export.normalise import case_hash, normalise
from tools.export.timing import CACHE_DIR, cache_path
from tools.judge import _output_lines, judge_findings

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures" / "site"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(f"site_{name}_for_stdin", FIXTURES / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


stdin_book = _load("stdin_cases_book")
case_norm = load_case_norm()
BOOK = "demo"
UNIT = "unit-05-stdin"
SUM = f"{BOOK}/{UNIT}/exercises/u6e01"
ECHO = f"{BOOK}/{UNIT}/exercises/u6e03"
SHORT = f"{BOOK}/{UNIT}/exercises/u6e05"
LINES_FORMAT = {"case": "sensitive", "whitespace": "lines",
                "hint": "Print exactly the lines the statement asks for."}


class Book:
    def __init__(self, root: Path, bundle: Path):
        self.root, self.bundle = root, bundle

    def items(self, unit: str = UNIT) -> dict[int, object]:
        entry_dir = self.root / BOOK / "units" / unit
        return {item.number: item for item in entry_items(self.root, BOOK, entry_dir, "unit")
                if item.mode == "exercise"}

    def document(self, entry: str = UNIT) -> dict:
        return json.loads((self.bundle / "entries" / f"{entry}.json").read_text())

    def exported(self, key: str, entry: str = UNIT) -> dict:
        return next(item for item in self.document(entry)["items"] if item["key"] == key)


@pytest.fixture(scope="module")
def book(tmp_path_factory):
    answers.clear_caches()
    base = tmp_path_factory.mktemp("stdin")
    root = stdin_book.build_stdin_cases_root(base / "root")
    export_book(root, BOOK, base / "bundle")
    return Book(root, base / "bundle")


@pytest.fixture(scope="module")
def bad(tmp_path_factory):
    answers.clear_caches()
    root = stdin_book.build_stdin_cases_root(tmp_path_factory.mktemp("bad") / "root", bad=True)
    return root, cases_findings(root, BOOK, "unit-06-bad")


def _copy(book: Book, tmp_path: Path) -> Path:
    root = tmp_path / "root"
    shutil.copytree(book.root, root)
    answers.clear_caches()
    return root


def _tag(root: Path, notebook: Path, cell_id: str, tags: list[str]) -> None:
    nb = nbformat.read(notebook, as_version=4)
    for cell in nb.cells:
        if cell.get("id") == cell_id:
            cell.metadata["tags"] = tags
    nbformat.write(nb, notebook)


# --- the opt-in list (Phase B.1) ---------------------------------------------------------------


def test_opt_in_list_loads(book):
    parsed, findings = load_fixture_cases(book.root, BOOK)
    assert findings == []
    assert parsed.converted == [UNIT] and parsed.complete is False
    assert converted_units(book.root, BOOK) == frozenset({UNIT})


def test_no_opt_in_file_converts_nothing(book, tmp_path):
    root = _copy(book, tmp_path)
    (root / BOOK / "curriculum" / "fixture-cases.yaml").unlink()
    assert load_fixture_cases(root, BOOK) == (None, [])
    assert converted_units(root, BOOK) == frozenset()
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]
    assert propose_kind(root, BOOK, item)[0] == "fixtures"


@pytest.mark.parametrize(("flag", "missing"), [("  judge: true\n", "judge"),
                                              ("  test_cases: true\n", "test_cases")])
def test_opt_in_list_needs_both_flags(book, tmp_path, flag, missing):
    root = _copy(book, tmp_path)
    books = root / "books.yaml"
    books.write_text(books.read_text().replace(flag, ""))
    findings = load_fixture_cases(root, BOOK)[1]
    assert any(f"(missing: {missing})" in f for f in findings), findings
    with pytest.raises(ValueError, match="valid only in a book with both"):
        converted_units(root, BOOK)
    # The export refuses a list it cannot trust.
    item = entry_items(root, BOOK, root / BOOK / "units" / "unit-01-demo", "unit")[0]
    with pytest.raises(ValueError, match="valid only in a book with both"):
        export_item(root, BOOK, item)


@pytest.mark.parametrize(("data", "message"), [
    ({"converted": ["unit-99-none"], "complete": False}, "unit-99-none is not a unit of the book"),
    ({"converted": [UNIT, UNIT], "complete": False}, f"{UNIT} is listed twice"),
    ({"converted": [UNIT], "complete": True}, "complete: true but unit-01-demo is not listed"),
    ({"converted": UNIT, "complete": False}, "`converted` must be a list of unit ids"),
    ({"converted": [UNIT]}, "`complete` must be true or false"),
    ({"converted": [UNIT], "complete": False, "extra": 1}, "unknown keys ['extra']"),
    (["unit"], "must be a mapping"),
])
def test_opt_in_list_validity(book, tmp_path, data, message):
    root = _copy(book, tmp_path)
    stdin_book.write(root / BOOK / "curriculum" / "fixture-cases.yaml", yaml.safe_dump(data))
    findings = load_fixture_cases(root, BOOK)[1]
    assert any(message in f for f in findings), findings
    assert any(message in f for f in cases_findings(root, BOOK)), "cases-check reports it"


def test_complete_list_needs_every_unit(book, tmp_path):
    root = _copy(book, tmp_path)
    units = sorted(p.name for p in (root / BOOK / "units").glob("unit-*"))
    stdin_book.write_opt_in(root, units, complete=True)
    assert load_fixture_cases(root, BOOK)[1] == []


# --- the .in -> lines rule (fixture rule 8) -----------------------------------------------------


@pytest.mark.parametrize(("text", "lines"), [
    ("", []),                      # empty input: EOF at once
    ("\n", [""]),                  # a single blank line: one empty read, then EOF
    ("3\n4\n", ["3", "4"]),
    ("a\n\nb\n", ["a", "", "b"]),  # an inner blank line
    ("a\n\n", ["a", ""]),          # a blank last input line round-trips
    ("  x\n", ["  x"]),            # leading spaces kept
])
def test_stdin_lines_round_trip_byte_for_byte(text, lines):
    assert case_norm.stdin_lines(text) == lines
    assert case_norm.stdin_text(lines) == text


@pytest.mark.parametrize(("data", "problem"), [
    (b"3\n4", "does not end with a newline"),   # an unterminated last line
    (b"3\r\n4\r\n", "carriage return"),         # CRLF
    (b"3\r4\r", "carriage return"),
    (b"\xff\n", "is not UTF-8"),
])
def test_non_canonical_fixture_text_is_rejected_from_its_bytes(tmp_path, data, problem):
    path = tmp_path / "1.in"
    path.write_bytes(data)
    lines, found = read_stdin_fixture(path)
    assert lines is None and problem in found
    if b"\r\n" in data:
        # read_text's universal newlines would have hidden it.
        assert "\r" not in path.read_text(encoding="utf-8")


def test_canonical_fixture_text_reads_as_its_lines(tmp_path):
    path = tmp_path / "1.in"
    path.write_bytes(b"10\n20\n\n")
    assert read_stdin_fixture(path) == (["10", "20", ""], None)


# --- stdin semantics end to end, in the exporter (Phase B.4) ------------------------------------

STDIN_PROGRAM = """import sys

first = input("first? ")
second = sys.stdin.readline()
rest = sys.stdin.read()
print(repr(first), repr(second), repr(rest))
print(repr(sys.stdin.readline()))
try:
    input()
except EOFError:
    print("EOF")
"""


def _export_stdin(program: str, lines: list[str]) -> dict:
    return answers._case_run_once(program, (), (), 1, tuple(lines), None, None, None, 0, 20)


def test_exporter_shares_one_stdin_stream_between_input_and_sys_stdin():
    result = _export_stdin(STDIN_PROGRAM, ["a", "", "c", "d"])
    assert result["status"] == "ok", result
    # input() drops its prompt; readline keeps the newline; read() takes the rest; then EOF.
    assert result["stdout"] == "'a' '\\n' 'c\\nd\\n'\n''\nEOF\n"


def test_exporter_empty_input_is_eof_at_once_and_a_blank_line_is_one_read():
    empty = _export_stdin("print(repr(open(0).read()))\ninput()\n", [])
    assert empty["status"] == "error" and "EOFError" in empty["error"]
    assert empty["stdout"] == "''\n"
    blank = _export_stdin("print(repr(input()))\ninput()\n", [""])
    assert blank["stdout"] == "''\n" and "EOFError" in blank["error"]


def test_exporter_open_0_reads_the_case_stream_and_leaves_it_open():
    program = "with open(0) as f:\n    print(f.readline().strip())\nprint(input())\n"
    assert _export_stdin(program, ["x", "y"])["stdout"] == "x\ny\n"
    assert _export_stdin("print(open(0).read().split())\n", ["1 2", "3"])["stdout"] == "['1', '2', '3']\n"


def test_exporter_non_stdin_case_reads_nothing():
    result = answers._case_run_once("import sys\nprint(repr(sys.stdin.read()))\n", (), (), 1, None,
                                    None, None, None, 0, 20)
    assert result["stdout"] == "''\n"


# --- stdin semantics in the browser runner (the harness under CPython) -------------------------


@pytest.fixture
def harness(tmp_path, monkeypatch):
    runner = str(ROOT / "runner" / "py")
    monkeypatch.setattr(sys, "path", [runner, *sys.path])
    spec = importlib.util.spec_from_file_location("harness_for_stdin", Path(runner) / "harness.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.Harness(str(tmp_path))


def _browser(h, code: str, lines: list[str], check=None, n: int | None = 1) -> dict:
    case = {"stdin_lines": lines} if n is None else {"n": n, "stdin_lines": lines}
    return h.run({"code": code, "stdin": "", "session": f"s-{hashlib.sha1(code.encode()).hexdigest()}"
                  f"-{len(lines)}-{n}", "check": check or {"kind": "case"}, "files": [],
                  "case": case})


def test_browser_case_matches_the_exporter_on_mixed_reads(harness):
    lines = ["a", "", "c", "d"]
    reply = _browser(harness, STDIN_PROGRAM, lines)
    assert reply["status"] == "ok", reply["stderr"]
    assert reply["observation"]["stdout"] == _export_stdin(STDIN_PROGRAM, lines)["stdout"]


def test_browser_open_0_and_eof(harness):
    reply = _browser(harness, "print(open(0).read().split())\n", ["1 2", "3"])
    assert reply["observation"]["stdout"] == "['1', '2', '3']\n"
    reply = _browser(harness, "print(repr(input()))\ninput()\n", [""])
    assert reply["status"] == "error" and "EOFError" in reply["stderr"]
    assert reply["stdout"] == "''\n"


def test_browser_run_on_the_sample_binds_the_same_stream(harness):
    """The Run button's prelude path (`runPrelude`: a case with only `stdin_lines`, an output
    check) reads the sample through sys.stdin too."""
    reply = _browser(harness, "import sys\nprint(input())\nprint(sys.stdin.read().strip())\n",
                     ["3", "4"], check={"kind": "output", "turtle": False}, n=None)
    assert reply["status"] == "ok", reply["stderr"]
    assert reply["stdout"] == "3\n4\n"


def test_browser_rejects_a_multi_line_stdin_entry(harness):
    reply = _browser(harness, "print(input())\n", ["a\nb"])
    assert reply["status"] == "error"


# Binary stdin (content review, [codex] MUST 3): sys.stdin has a working `.buffer` and open(0,
# "rb") is binary, in both runtimes, and every program reads as a real CPython child does when the
# judge pipes it the fixture (`subprocess.run(..., input=text, text=True)`).
BINARY_PROGRAMS = [
    "import sys\nprint(sys.stdin.buffer.read())\n",
    "import sys\nprint(sys.stdin.buffer.readline())\nprint(sys.stdin.buffer.readline())\n",
    "print(open(0, 'rb').read())\n",
    "with open(0, mode='rb') as f:\n    print(f.readline(), f.read())\n",
    "import sys\ndata = sys.stdin.buffer.read().decode()\nprint(data.split())\n",
    # Mixed text and binary reads: the text layer reads ahead, as CPython's stdin does.
    "import sys\nprint(repr(input()))\nprint(sys.stdin.buffer.read())\n",
    "import sys\nprint(sys.stdin.buffer.readline())\nprint(repr(sys.stdin.read()))\n",
    "import sys\nprint(type(sys.stdin.buffer.read(2)).__name__)\nprint(repr(input()))\n",
]
BINARY_LINES = ["3 4", "", "héllo", "  last"]


def _cpython(program: str, text: str) -> str:
    import subprocess

    result = subprocess.run([sys.executable, "-c", program], input=text, text=True,
                            capture_output=True, check=False)
    return result.stdout


@pytest.mark.parametrize("program", BINARY_PROGRAMS)
def test_binary_stdin_matches_cpython_in_the_exporter_and_the_harness(harness, program):
    text = case_norm.stdin_text(BINARY_LINES)
    expected = _cpython(program, text)
    exported = _export_stdin(program, BINARY_LINES)
    assert exported["status"] == "ok", exported
    assert exported["stdout"] == expected
    reply = _browser(harness, program, BINARY_LINES)
    assert reply["status"] == "ok", reply["stderr"]
    assert reply["observation"]["stdout"] == expected


def test_binary_buffer_reads_the_case_bytes(harness):
    program = "import sys\nprint(sys.stdin.buffer.read() == 'a\\n\\nb\\n'.encode())\n"
    assert _export_stdin(program, ["a", "", "b"])["stdout"] == "True\n"
    assert _browser(harness, program, ["a", "", "b"])["observation"]["stdout"] == "True\n"


def test_case_norm_lines_is_the_judge_rule_verbatim():
    """`case_norm.output_lines` is `tools/judge.py`'s `_output_lines`, copied (the source agrees
    after the name)."""
    def body(func) -> str:
        return inspect.getsource(func).split("\n", 1)[1]
    assert body(case_norm.output_lines) == body(_output_lines)


# --- fixture entries and the fixture case rules (Phase B.2) -------------------------------------


def test_clean_listed_unit_passes_cases_check(book):
    assert cases_findings(book.root, BOOK, UNIT) == []
    assert cases_findings(book.root, BOOK) == []


def test_fixture_entry_is_the_solver_verbatim_under_its_own_filename(book):
    item = book.items()[1]
    entry, findings = fixture_entry(item)
    assert findings == []
    assert entry.form == "stdin" and len(entry.cases) == 10
    assert entry.cases[4] == ["10", "20", ""]
    assert entry.fixture.filename == f"{UNIT}/assets/ex1.py"
    solver = (book.root / BOOK / "units" / UNIT / "assets" / "ex1.py").read_text()
    assert answers.case_solution(item, entry) == solver
    assert answers.case_program(item, entry, entry.cases[0]) == solver  # nothing stripped
    assert answers.case_entry(book.root, BOOK, item).fixture == entry.fixture


def test_verbatim_program_keeps_its_top_level_asserts(book, tmp_path):
    """A fixture entry's program is never transformed: a top-level assert stays and runs."""
    root = _copy(book, tmp_path)
    solver = root / BOOK / "units" / UNIT / "assets" / "ex2.py"
    solver.write_text(solver.read_text() + "assert count < 0\n")
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[1]
    entry, _ = fixture_entry(item)
    runs = answers.case_runs(item, entry)
    assert all(run.status == "error" and "AssertionError" in run.detail for run in runs)


def test_coverage_traces_the_solver_filename_and_counts_every_line(book, tmp_path):
    item = book.items()[1]
    entry, _ = fixture_entry(item)
    runs = answers.case_runs(item, entry)
    every, _bodies = cases_mod._executable_lines(runs[0].program, entry.fixture.filename)
    # The denominator is the verbatim solver's, and the ten runs cover all of it.
    assert every == cases_mod._executable_lines(
        (book.root / BOOK / "units" / UNIT / "assets" / "ex1.py").read_text(), "x")[0]
    assert every <= set().union(*(run.lines for run in runs))
    # The runs compile the solver under its own filename (and trace that file only).
    root = _copy(book, tmp_path)
    solver = root / BOOK / "units" / UNIT / "assets" / "ex2.py"
    solver.write_text("import sys\n\nprint(sys._getframe().f_code.co_filename)\n")
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[1]
    entry, _ = fixture_entry(item)
    run = answers.case_runs(item, entry)[0]
    assert run.stdout == f"{UNIT}/assets/ex2.py\n"
    assert run.lines == {1, 3}


BAD_RULES = {number: rule for number, (rule, *_rest) in stdin_book.BAD.items()}


@pytest.mark.parametrize(("number", "rule"), sorted(BAD_RULES.items()))
def test_each_fixture_rule_fails_on_its_fixture(bad, number, rule):
    _root, findings = bad
    mine = [f for f in findings if f"unit-06-bad exercise {number}: " in f]
    assert any(rule in f for f in mine), (number, findings)


def test_fixture_rule_fixtures_fail_only_their_rule(bad):
    _root, findings = bad
    by_exercise: dict[int, set[str]] = {}
    for f in findings:
        if "unit-06-bad exercise " not in f:
            continue
        number = int(f.split("unit-06-bad exercise ")[1].split(":")[0])
        by_exercise.setdefault(number, set()).add(f.split(": ")[2].split(":")[0])
    assert by_exercise == {n: {rule} for n, rule in BAD_RULES.items()}, findings


def test_rule_1_repeat_and_rule_8_messages(bad):
    _root, findings = bad
    assert any("exercise 2: fixture rule 1: 10.in repeats 4.in" in f for f in findings)
    assert any("exercise 3: fixture rule 8: assets/ex3/10.in holds a carriage return" in f
               for f in findings)
    assert any("exercise 4: fixture rule 8: assets/ex4/10.in does not end with a newline" in f
               for f in findings)


def test_rule_4_unreachable_excuses_a_line(bad, tmp_path):
    root, _ = bad
    copy = tmp_path / "root"
    shutil.copytree(root, copy)
    answers.clear_caches()
    folder = copy / BOOK / "units" / "unit-06-bad" / "assets" / "ex7"
    (folder / "unreachable.yaml").write_text(yaml.safe_dump(
        {"unreachable": [{"line": "print(\"negative\")", "reason": "the statement forbids it"},
                         {"line": "if n < 0:", "reason": "never false"}]}))
    item = entry_items(copy, BOOK, copy / BOOK / "units" / "unit-06-bad", "unit")[6]
    entry, shape = fixture_entry(item)
    assert shape == []
    assert entry_rule_findings(item, entry, root=copy) == []
    (folder / "unreachable.yaml").write_text(yaml.safe_dump(
        {"unreachable": [{"line": "no such line", "reason": "r"}]}))
    entry, _ = fixture_entry(item)
    found = entry_rule_findings(item, entry, root=copy)
    assert any("unreachable line 'no such line' is not in the solver" in f for f in found)
    # An excuse must name exactly one line: `print(n * 2)`-like duplicates are refused.
    solver = folder.parent / "ex7.py"
    solver.write_text(solver.read_text() + "if n == -99:\n    print(\"negative\")\n")
    (folder / "unreachable.yaml").write_text(yaml.safe_dump(
        {"unreachable": [{"line": "print(\"negative\")", "reason": "r"}]}))
    answers.clear_caches()
    entry, _ = fixture_entry(item)
    found = entry_rule_findings(item, entry, root=copy)
    assert any("unreachable line 'print(\"negative\")' matches 2 lines of the solver" in f
               for f in found), found
    (folder / "unreachable.yaml").write_text(yaml.safe_dump({"unreachable": [{"line": "x"}]}))
    assert any("each `unreachable` item is {line, reason}" in f for f in fixture_entry(item)[1])


def test_rule_6_time_fails_over_the_case_budget(book, monkeypatch):
    item = book.items()[1]
    entry, _ = fixture_entry(item)
    monkeypatch.setattr(cases_mod, "_solver_seconds", lambda root, item, entry: (20_000.0, 2000))
    found = entry_rule_findings(item, entry, root=book.root)
    assert found == [(f"FAIL: {UNIT} exercise 1: fixture rule 6: the solver takes 20000 ms on a "
                      "case, over its 10000 ms case budget")]


def test_rule_6_time_reads_the_current_timing_entry(book):
    item = book.items()[1]
    entry, _ = fixture_entry(item)
    assert cases_mod._solver_seconds(book.root, item, entry) == (20.0, 100)


def test_rule_7_cases_yaml_fails_in_a_judge_book(book, tmp_path):
    root = _copy(book, tmp_path)
    (root / BOOK / "units" / UNIT / "cases.yaml").write_text(
        "complete: false\nexercises: {}\ntry-its: {}\n")
    found = cases_findings(root, BOOK)
    assert f"FAIL: {UNIT}: fixture rule 7: a judge book's cases are its fixtures; remove cases.yaml" \
        in found
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]
    with pytest.raises(ValueError, match="fixture rule 7"):
        answers.case_entry(root, BOOK, item)


def test_rule_9_the_list_is_authoritative(book, tmp_path):
    root = _copy(book, tmp_path)
    units = root / BOOK / "units"
    # A stale check-fixtures tag in a listed unit.
    _tag(root, units / UNIT / "exercises.ipynb", "u6e01", ["check-fixtures"])
    # check-stdin-cases in an unlisted unit, on a short answer, and on a checkpoint.
    _tag(root, units / "unit-01-demo" / "exercises.ipynb", "u1e01", ["check-stdin-cases"])
    _tag(root, units / UNIT / "exercises.ipynb", "u6e05", ["check-stdin-cases"])
    _tag(root, root / BOOK / "checkpoints" / "checkpoint-01-demo" / "checkpoint.ipynb", "c1c04",
         ["check-stdin-cases"])
    found = [f for f in cases_findings(root, BOOK) if "fixture rule 9" in f]
    assert any(f"{UNIT}: Exercise 1: fixture rule 9: a program exercise of a unit in "
               "fixture-cases.yaml is classified fixtures" in f for f in found), found
    assert any("unit-01-demo: Exercise 1: fixture rule 9: check-stdin-cases, but its unit is "
               "not in fixture-cases.yaml" in f for f in found), found
    assert any(f"{UNIT}: Exercise 3: fixture rule 9: check-stdin-cases, but it is not a program "
               "exercise" in f for f in found), found
    assert any("checkpoint-01-demo: Question 3: fixture rule 9: check-stdin-cases, but a "
               "checkpoint keeps check-fixtures" in f for f in found), found
    assert len(found) == 4
    # The export refuses both directions too.
    item = entry_items(root, BOOK, units / UNIT, "unit")[0]
    with pytest.raises(ValueError, match="not check-fixtures"):
        export_item(root, BOOK, item)
    item = entry_items(root, BOOK, units / "unit-01-demo", "unit")[0]
    with pytest.raises(ValueError, match="check-stdin-cases needs a program exercise"):
        export_item(root, BOOK, item)


def test_classification_follows_the_list(book):
    items = book.items()
    assert item_kind(book.root, BOOK, items[1]) == ("stdin-cases", "confirmed by check-stdin-cases")
    kind, reason = propose_kind(book.root, BOOK, items[2])  # untagged
    assert kind == "stdin-cases" and "fixture-cases.yaml" in reason
    assert item_kind(book.root, BOOK, items[3])[0] == "answer"
    unlisted = entry_items(book.root, BOOK, book.root / BOOK / "units" / "unit-01-demo", "unit")[0]
    assert propose_kind(book.root, BOOK, unlisted)[0] == "fixtures"


def test_input_concept_exemption_is_for_fixture_entries_only(book):
    item = book.items()[1]
    assert "input" not in item.concepts
    fixture, _ = fixture_entry(item)
    assert not any("concepts include `input`" in f
                   for f in entry_rule_findings(item, fixture, root=book.root))
    # The same cases as a cases.yaml stdin entry keep D3's rule.
    plain = cases_mod.CaseEntry(key="x", form="stdin", cases=fixture.cases)
    plain_findings = entry_rule_findings(item, plain, root=book.root)
    assert any("a stdin entry needs an exercise whose concepts include `input`" in f
               for f in plain_findings)


def test_unlisted_units_and_checkpoints_keep_the_judge_contract(book, tmp_path):
    root = _copy(book, tmp_path)
    (root / BOOK / "units" / "unit-01-demo" / "assets" / "ex1" / "2.in").unlink()
    (root / BOOK / "units" / "unit-01-demo" / "assets" / "ex1" / "2.out").unlink()
    found = judge_findings(root, BOOK, "unit-01-demo")
    assert any("ex1.py needs >=2 fixture pairs (has 1)" in f for f in found), found
    # Nothing of the fixture case rules applies to the unlisted unit.
    assert cases_findings(root, BOOK, "unit-01-demo") == []


# --- the .out writer (Phase B.3) ----------------------------------------------------------------


def test_out_writer_writes_missing_outputs_and_refuses_a_differing_one(book, tmp_path):
    root = _copy(book, tmp_path)
    folder = root / BOOK / "units" / UNIT / "assets" / "ex1"
    original = {n: (folder / f"{n}.out").read_bytes() for n in range(1, 11)}
    (folder / "3.out").unlink()
    (folder / "7.out").unlink()
    lines = write_fixture_outputs(root, BOOK, UNIT)
    assert lines == [f"wrote: {UNIT}/assets/ex1/3.out", f"wrote: {UNIT}/assets/ex1/7.out"]
    assert {n: (folder / f"{n}.out").read_bytes() for n in range(1, 11)} == original
    assert write_fixture_outputs(root, BOOK, UNIT) == []  # everything already agrees
    # Whitespace the judge ignores: left as it is, with a warning.
    (folder / "2.out").write_bytes(b"0  \ndone\n\n")
    assert write_fixture_outputs(root, BOOK, UNIT) == [
        (f"WARN: {UNIT}/assets/ex1/2.out: differs from the solver's output only in whitespace "
         "the judge ignores; left as it is")]
    # A real difference: refused, never overwritten.
    (folder / "4.out").write_bytes(b"11\ndone\n")
    found = write_fixture_outputs(root, BOOK, UNIT)
    assert f"FAIL: {UNIT} exercise 1: {UNIT}/assets/ex1/4.out differs from the solver's output; " \
        "refusing to overwrite it" in found
    assert (folder / "4.out").read_bytes() == b"11\ndone\n"


def test_out_writer_works_before_a_unit_is_listed_and_skips_non_canonical_input(book, tmp_path):
    root = _copy(book, tmp_path)
    stdin_book.write_opt_in(root, [])
    folder = root / BOOK / "units" / UNIT / "assets" / "ex2"
    (folder / "11.in").write_bytes(b"1\nnew\n")
    (folder / "12.in").write_bytes(b"1\r\nbad\r\n")
    lines = write_fixture_outputs(root, BOOK, UNIT)
    assert f"wrote: {UNIT}/assets/ex2/11.out" in lines
    assert (folder / "11.out").read_text() == "NEW\n1\n"
    assert any("12.in holds a carriage return" in line and line.startswith("FAIL:")
               for line in lines)
    assert not (folder / "12.out").exists()


def test_out_writer_cli(book, tmp_path, capsys):
    from tools.cli import main

    root = _copy(book, tmp_path)
    (root / BOOK / "units" / UNIT / "assets" / "ex1" / "5.out").unlink()
    assert main(["--root", str(root), "--book", BOOK, "--unit", UNIT, "fixture-outputs"]) == 0
    assert f"wrote: {UNIT}/assets/ex1/5.out" in capsys.readouterr().out
    (root / BOOK / "units" / UNIT / "assets" / "ex1" / "5.out").write_text("1\n")
    assert main(["--root", str(root), "--book", BOOK, "--unit", UNIT, "fixture-outputs"]) == 1


# --- the export (Phase C.2) ----------------------------------------------------------------------


def test_bundle_validates_against_schema_2_3_0(book):
    for path in [book.bundle / "book.json", *sorted((book.bundle / "entries").glob("*.json"))]:
        kind = "book_file" if path.name == "book.json" else "entry_file"
        assert schema_findings(path.name, json.loads(path.read_text()), kind) == []
    assert json.loads((book.bundle / "book.json").read_text())["schema_version"] == "3.1.0"


def test_converted_item_ships_the_stdin_cases_check_and_hashed_cases(book):
    item = book.exported(SUM)
    assert item["check"] == {"kind": "stdin-cases", "match": "line", "cpu_ms": 100,
                             "answer_format": LINES_FORMAT, "turtle": False, "confirmed": True}
    assert [case["n"] for case in item["cases"]] == list(range(1, 11))
    assert item["cases"][0] == {"n": 1, "stdin": ["3", "4"], "hash": item["cases"][0]["hash"]}
    assert item["cases"][4]["stdin"] == ["10", "20", ""]
    for case, text in zip(item["cases"], stdin_book.SUM_INPUTS, strict=True):
        assert set(case) == {"n", "stdin", "hash"}
        observed = normalise(stdin_book.sum_output(text), case="sensitive", whitespace="lines")
        framed = case_norm.frame_observation(observed, False, None)
        assert case["hash"] == case_hash(SUM, case["n"], framed)
    assert "given" not in item
    assert book.exported(ECHO)["check"]["confirmed"] is False  # classified by the list


def test_no_fixture_file_of_a_converted_item_ships(book):
    files = {p.relative_to(book.bundle).as_posix() for p in book.bundle.rglob("*") if p.is_file()}
    assert not any(path.startswith(f"files/{UNIT}/") for path in files)
    assert not any(path.startswith(f"files/{UNIT}/") for path in book.document()["files"])
    # The unlisted unit's and the checkpoint's fixtures still ship, as `fixtures` checks.
    assert {f"files/unit-01-demo/fixtures/ex1/{n}.{part}" for n in (1, 2) for part in ("in", "out")} <= files
    assert {f"files/checkpoint-01-demo/fixtures/q3/{n}.{part}" for n in (1, 2) for part in ("in", "out")} <= files
    unlisted = book.exported(f"{BOOK}/unit-01-demo/exercises/u1e01", "unit-01-demo")
    assert unlisted["check"]["kind"] == "fixtures" and "cases" not in unlisted
    question = book.exported(f"{BOOK}/checkpoint-01-demo/checkpoint/c1c04", "checkpoint-01-demo")
    assert question["check"]["kind"] == "fixtures" and len(question["check"]["cases"]) == 2


def test_classification_report_counts_stdin_cases(book, tmp_path):
    result = export_book(book.root, BOOK, tmp_path / "again")
    assert result.report["classification"]["by_kind"]["stdin-cases"] == 2
    assert ECHO in result.report["classification"]["unconfirmed"]
    assert SUM not in result.report["classification"]["unconfirmed"]


def test_timings_are_measured_and_kept_for_converted_items(book, tmp_path):
    root = _copy(book, tmp_path)
    export_book(root, BOOK, tmp_path / "bundle", measure=True)
    data = json.loads(cache_path(root, BOOK).read_text())
    assert {SUM, ECHO, f"{BOOK}/unit-01-demo/exercises/u1e01",
            f"{BOOK}/checkpoint-01-demo/checkpoint/c1c04"} == set(data["items"])
    assert data["items"][SUM]["cases"] == 10


def test_trailing_whitespace_out_edit_changes_nothing_and_an_input_edit_does(book, tmp_path):
    root = _copy(book, tmp_path)
    folder = root / BOOK / "units" / UNIT / "assets" / "ex1"
    stdin_book.demo_book.git_add(root)
    before = export_item(root, BOOK, entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]).data
    (folder / "2.out").write_text("0   \ndone\n\n")
    stdin_book.write_timings(root)
    answers.clear_caches()
    after = export_item(root, BOOK, entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]).data
    assert after["cases"] == before["cases"]
    (folder / "2.in").write_text("0\n1\n")
    (folder / "2.out").write_text("1\ndone\n")
    stdin_book.write_timings(root)
    answers.clear_caches()
    changed = export_item(root, BOOK, entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]).data
    assert changed["cases"][1]["stdin"] == ["0", "1"]
    assert changed["cases"][1]["hash"] != before["cases"][1]["hash"]
    assert changed["cases"][2:] == before["cases"][2:]


def test_a_solver_whose_output_changes_changes_the_hash(book, tmp_path):
    root = _copy(book, tmp_path)
    folder = root / BOOK / "units" / UNIT / "assets"
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[0]
    before = answers.case_export(item, answers.case_entry(root, BOOK, item), {"answer_format": LINES_FORMAT})
    (folder / "ex1.py").write_text((folder / "ex1.py").read_text().replace('print("done")', 'print("end")'))
    answers.clear_caches()
    after = answers.case_export(item, answers.case_entry(root, BOOK, item), {"answer_format": LINES_FORMAT})
    assert all(a["hash"] != b["hash"] for a, b in zip(after.cases, before.cases, strict=True))
    # Trailing spaces in what the solver prints are what the judge ignores: the same hashes.
    (folder / "ex1.py").write_text((folder / "ex1.py").read_text().replace('print("end")', 'print("end  ")\nprint()'))
    answers.clear_caches()
    spaced = answers.case_export(item, answers.case_entry(root, BOOK, item), {"answer_format": LINES_FORMAT})
    assert [c["hash"] for c in spaced.cases] == [c["hash"] for c in after.cases]


# --- schema 3.1.0 -------------------------------------------------------------------------------


ONE_OF = "is not valid under any of the given schemas"


@pytest.mark.parametrize(("mutate", "message", "reason"), [
    (lambda item: item["check"].update(expected="7"), ONE_OF, "Additional properties"),
    (lambda item: item["check"].update(cases=[]), ONE_OF, "Additional properties"),
    (lambda item: item["check"]["answer_format"].update(whitespace="collapse"), ONE_OF,
     "'lines' was expected"),
    (lambda item: item["check"]["answer_format"].update(hint="anything"), ONE_OF, "was expected"),
    (lambda item: item["check"].update(match="token"), ONE_OF, "'line' was expected"),
    (lambda item: item["check"].pop("cpu_ms"), ONE_OF, "'cpu_ms' is a required property"),
    (lambda item: item.pop("cases"), "'cases' is a required property", None),
    (lambda item: item["cases"][3].update(expected="30"), "Additional properties", None),
    (lambda item: item["cases"][3].update(given={"n": "3"}), "valid under", None),
])
def test_schema_rejects_a_bad_stdin_cases_item(book, mutate, message, reason):
    from jsonschema import Draft202012Validator

    from tools.export.bundle import _schema

    document = book.document()
    item = next(i for i in document["items"] if i["key"] == SUM)
    mutate(item)
    found = schema_findings("e", document, "entry_file")
    assert found and any(message in f for f in found), found
    if reason is not None:
        schema = _schema()
        validator = Draft202012Validator(schema).evolve(schema=schema["$defs"]["check_stdin_cases"])
        errors = [error.message for error in validator.iter_errors(item["check"])]
        assert any(reason in error for error in errors), errors


def test_schema_accepts_lines_on_an_authored_answer_format(book):
    document = book.document()
    item = next(i for i in document["items"] if i["key"] == SHORT)
    item["check"]["answer_format"]["whitespace"] = "lines"
    assert schema_findings("e", document, "entry_file") == []


# --- the independent verifier and the leak checks (Phase B.6) -----------------------------------


@pytest.fixture
def copy_bundle(book, tmp_path):
    target = tmp_path / "bundle"
    shutil.copytree(book.bundle, target)
    return target


def _edit(bundle: Path, key: str, edit, entry: str = UNIT) -> None:
    path = bundle / "entries" / f"{entry}.json"
    document = json.loads(path.read_text())
    edit(next(item for item in document["items"] if item["key"] == key))
    path.write_text(dumps(document))


def _fails(root: Path, bundle: Path) -> list[str]:
    return [f for f in AnswerModel(root, BOOK).findings(bundle) if f.startswith("FAIL:")]


def test_clean_bundle_passes_the_answer_model(book):
    assert _fails(book.root, book.bundle) == []


def test_changed_whitespace_mode_fails(book, copy_bundle):
    _edit(copy_bundle, SUM, lambda item: item["check"]["answer_format"].update(whitespace="collapse"))
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: its stdin-cases answer_format must be exactly" in f for f in found), found


def test_wrong_cpu_ms_fails(book, copy_bundle):
    _edit(copy_bundle, SUM, lambda item: item["check"].update(cpu_ms=900))
    assert f"FAIL: {SUM}: check.cpu_ms is not its entry in {CACHE_DIR}/{BOOK}.json" in _fails(
        book.root, copy_bundle)


def test_stale_timing_entry_fails(book, copy_bundle, tmp_path):
    root = _copy(book, tmp_path)
    path = cache_path(root, BOOK)
    data = json.loads(path.read_text())
    data["items"][SUM]["fingerprint"] = "sha256:" + "0" * 64
    path.write_text(json.dumps(data))
    assert _fails(root, copy_bundle) == [f"FAIL: {SUM}: stale timing in {CACHE_DIR}/{BOOK}.json"]


def test_the_timing_tie_takes_the_stem_from_the_repo_item(book, copy_bundle, tmp_path):
    """No fixture URL ships: a changed solver (the repo item's assets/ex1.py) makes it stale."""
    root = _copy(book, tmp_path)
    solver = root / BOOK / "units" / UNIT / "assets" / "ex1.py"
    solver.write_text(solver.read_text() + "\n")
    found = [f for f in _fails(root, copy_bundle) if "timing" in f]
    assert found == [f"FAIL: {SUM}: stale timing in {CACHE_DIR}/{BOOK}.json"]


def test_wrong_kind_and_match_fail(book, copy_bundle):
    _edit(copy_bundle, SUM, lambda item: item["check"].update(match="token"))
    assert any(f"{SUM}: its stdin-cases check must match line by line" in f
               for f in _fails(book.root, copy_bundle))


def test_a_planted_fixture_out_file_fails(book, copy_bundle):
    folder = copy_bundle / "files" / UNIT / "fixtures" / "ex1"
    folder.mkdir(parents=True)
    (folder / "2.out").write_text("0\ndone\n")
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: fixture file files/{UNIT}/fixtures/ex1/2.out of a converted item ships"
               in f for f in found), found


def test_an_expected_field_with_a_short_numeric_output_fails(book, copy_bundle):
    """Case 2's expected output is `0`: too short for a text scan, caught structurally."""
    _edit(copy_bundle, SUM, lambda item: item["check"].update(expected="0"))
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: its stdin-cases check carries expected" in f for f in found), found
    _edit(copy_bundle, SUM, lambda item: (item["check"].pop("expected"),
                                          item["cases"][1].update(expected="0")))
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: case 2 carries expected" in f for f in found), found


def test_a_changed_case_input_or_hash_fails(book, copy_bundle):
    _edit(copy_bundle, SUM, lambda item: item["cases"][2].update(stdin=["-5", "2"]))
    _edit(copy_bundle, ECHO, lambda item: item["cases"][3].update(hash="sha256:" + "0" * 64))
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: case 3's inputs are not its cases.yaml entry's" in f for f in found)
    assert any(f"{ECHO}: case 4's hash does not match its re-derived observation" in f for f in found)


def test_a_stdin_cases_check_outside_the_list_fails(book, tmp_path):
    root = _copy(book, tmp_path)
    stdin_book.write_opt_in(root, [])
    found = _fails(root, book.bundle)
    assert any(f"{SUM}: ships a stdin-cases check, but it is not a program exercise of a unit "
               "in fixture-cases.yaml" in f for f in found), found


def test_a_converted_item_shipping_fixtures_fails(book, copy_bundle):
    def to_fixtures(item):
        item.pop("cases")
        item["check"] = {"kind": "fixtures", "cases": [], "match": "line", "over_budget": [],
                         "cpu_ms": 100, "turtle": False, "confirmed": True}
    _edit(copy_bundle, SUM, to_fixtures)
    found = _fails(book.root, copy_bundle)
    assert any(f"{SUM}: a converted program exercise ships a fixtures check" in f for f in found)


# --- short-answer concepts (Global constraints; Phase A.4's rule) -------------------------------


def test_short_answer_defaults_to_the_unit_introduces(book):
    assert book.exported(SHORT)["concepts"] == ["print"]


def test_short_answer_without_introduces_takes_the_book_owned_practices(book, tmp_path):
    root = _copy(book, tmp_path)
    manifest = root / BOOK / "units" / UNIT / "manifest.yaml"
    manifest.write_text("id: unit-05-stdin\nkind: unit\nconcepts:\n  introduces: []\n"
                        "  requires: [variable]\n  practices: [for-loop, not-registered]\n")
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[2]
    assert item.concepts == ["for-loop"]


@pytest.mark.parametrize("authored", [[], ["variable"]])
def test_authored_short_answer_concepts_win(book, tmp_path, authored):
    root = _copy(book, tmp_path)
    path = root / BOOK / "units" / UNIT / "exercises.ipynb"
    nb = nbformat.read(path, as_version=4)
    next(c for c in nb.cells if c.get("id") == "u6e05").metadata["concepts"] = authored
    nbformat.write(nb, path)
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[2]
    assert item.concepts == authored


def test_short_answer_default_needs_the_test_cases_flag_and_a_unit(book, tmp_path):
    root = _copy(book, tmp_path)
    question = book.exported(f"{BOOK}/checkpoint-01-demo/checkpoint/c1c01", "checkpoint-01-demo")
    assert question["check"]["kind"] == "answer" and question["concepts"] == []  # checkpoints unchanged
    books = root / "books.yaml"
    books.write_text(books.read_text().replace("  test_cases: true\n", ""))
    stdin_book.write_opt_in(root, [])
    (root / BOOK / "curriculum" / "fixture-cases.yaml").unlink()
    item = entry_items(root, BOOK, root / BOOK / "units" / UNIT, "unit")[2]
    assert item.concepts == []


def test_python_concepts_has_no_short_answer_for_the_default_to_touch():
    for path in sorted((ROOT / "python-concepts" / "units").glob("*/exercises.ipynb")):
        for cell in nbformat.read(path, as_version=4).cells:
            tags = cell.metadata.get("tags", [])
            assert "short-answer" not in tags and "check-answer" not in tags, path


# --- the lines mode is the judge (the equivalence corpus) ---------------------------------------


# --- other books are unchanged (byte identity after normalising the schema step) ----------------

BASE_DIGESTS = ROOT / "tests" / "data" / "site-fixture-bundles-2.2.0.json"


def _normalised(path: Path) -> bytes:
    """A bundle file with the schema step normalised away: `schema_version` and the derived
    `release.content_hash`, and a unit short answer's `concepts` (the export rule this plan adds,
    which python-concepts, the one test_cases book with cases.yaml, never meets: it has no short
    answers)."""
    data = path.read_bytes()
    if path.suffix != ".json":
        return data
    doc = json.loads(data)
    if isinstance(doc, dict) and "schema_version" in doc:
        doc["schema_version"] = "<schema>"
        if isinstance(doc.get("release"), dict):
            doc["release"]["content_hash"] = "<content-hash>"
        for item in doc.get("items", []):
            if item["check"]["kind"] == "answer" and item["kind"] == "unit":
                item["concepts"] = "<short-answer concepts>"
    return json.dumps(doc, sort_keys=True, ensure_ascii=False, indent=1).encode()


def test_fixture_books_export_byte_identical_to_schema_2_2_0(tmp_path):
    """The judge demo book (no test_cases: usaco-bronze's shape) and the cases-001 book
    (test_cases without judge: python-concepts' shape), exported by this code, equal the 2.2.0
    exports (committed digests, made by the tools at 6443187e) file by file once the schema step
    is normalised. Every item, and so every item revision, is unchanged."""
    cases_book = _load("cases_book")
    demo_book = _load("demo_book")
    base = json.loads(BASE_DIGESTS.read_text())
    for label, build in (("demo", demo_book.build_site_root), ("cases", cases_book.build_cases_root)):
        answers.clear_caches()
        root = build(tmp_path / label / "root")
        bundle = tmp_path / label / "bundle"
        export_book(root, BOOK, bundle)
        digests = {p.relative_to(bundle).as_posix(): hashlib.sha256(_normalised(p)).hexdigest()
                   for p in sorted(bundle.rglob("*")) if p.is_file()}
        assert digests == base[label], label


