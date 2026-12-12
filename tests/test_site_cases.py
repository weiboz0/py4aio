"""The case exporter, cases-check and the answer model's case checks (plan cases-001 Phase B).

The fixture book (`tests/fixtures/site/cases_book.py`) is the site demo book with the
`test_cases` flag, `unit-03-cases` (every case form; `complete: true`) and, for the rule tests,
`unit-04-bad` (one exercise per CI rule). Its cases are temporary fixtures: the real unit-3
`cases.yaml` is Phase E content.
"""

from __future__ import annotations

import ast
import copy
import importlib.util
import json
import shutil
from pathlib import Path

import pytest
import yaml

from tools.cases import (
    FLAG,
    cases_findings,
    decode_given,
    entry_rule_findings,
    load_case_norm,
    parse_cases,
)
from tools.export import answers
from tools.export.answer_model import AnswerModel, load_bundle, tie_of
from tools.export.bundle import dumps, export_book, schema_findings
from tools.export.items import entry_items, export_item
from tools.export.normalise import case_hash

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "site_cases_book", Path(__file__).parent / "fixtures" / "site" / "cases_book.py")
cases_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cases_book)
case_norm = load_case_norm()

UNIT = "unit-03-cases"


class Book:
    def __init__(self, root: Path, bundle: Path):
        self.root, self.bundle = root, bundle

    def items(self, unit: str = UNIT) -> dict[int, object]:
        entry_dir = self.root / "demo" / "units" / unit
        return {item.number: item for item in entry_items(self.root, "demo", entry_dir, "unit")
                if item.mode == "exercise"}

    def entry(self, number: int, unit: str = UNIT):
        return answers.case_entry(self.root, "demo", self.items(unit)[number])

    def exported(self, number: int) -> dict:
        document = json.loads((self.bundle / "entries" / f"{UNIT}.json").read_text())
        return next(item for item in document["items"] if item["number"] == number
                    and item["kind"] == "unit")


@pytest.fixture(scope="module")
def book(tmp_path_factory):
    answers.clear_caches()
    base = tmp_path_factory.mktemp("cases")
    root = cases_book.build_cases_root(base / "root")
    export_book(root, "demo", base / "bundle")
    return Book(root, base / "bundle")


@pytest.fixture(scope="module")
def bad(tmp_path_factory):
    answers.clear_caches()
    root = cases_book.build_cases_root(tmp_path_factory.mktemp("bad") / "root", bad=True)
    findings = cases_findings(root, "demo", "unit-04-bad")
    return Book(root, root / "unused"), findings


def observation(book: Book, number: int) -> list[answers.CaseRun]:
    item = book.items()[number]
    return answers.case_runs(item, book.entry(number))


# --- case_runs: every form ----------------------------------------------------------------------


def test_medal_ladder_four_medals_exact_texts(book):
    """Medal Ladder: the given replaced per case; the reference prints exactly one of the four
    medals, and each medal appears among the cases."""
    runs = observation(book, 1)
    assert [r.status for r in runs] == ["ok"] * 10
    printed = [r.stdout for r in runs]
    want = {95: "Gold", 85: "Silver", 75: "Bronze", 65: "Merit", 100: "Gold", 90: "Gold",
            80: "Silver", 70: "Bronze", 0: "Merit", 89: "Silver"}
    assert printed == [want[s] + "\n" for s in cases_book.SCORES]
    assert {r.stdout.strip() for r in runs} == set(cases_book.MEDALS)
    assert not any(r.observed for r in runs)


def test_medal_ladder_export_given_and_hashes(book):
    item = book.exported(1)
    assert item["given"] == {"names": ["score"], "block": "score = 95\n",
                             "body": "# Print the medal."}
    assert [c["given"] for c in item["cases"]] == [{"score": str(s)} for s in cases_book.SCORES]
    assert [c["n"] for c in item["cases"]] == list(range(1, 11))
    fmt = item["check"]["answer_format"]
    for case, medal in zip(item["cases"], ["Gold", "Silver", "Bronze", "Merit"], strict=False):
        framed = case_norm.frame_observation(medal, False, None)
        assert fmt["case"] == "sensitive"
        assert case["hash"] == case_hash(item["key"], case["n"], framed)
    # The item's own check is unchanged: the verbatim solution's sample hash (case 1).
    assert item["check"]["kind"] == "expected-output"
    assert item["check"]["hash"] == answers.format_hash(item["key"], "Gold\n", fmt)


def test_garden_border_calls_and_own_sample_print(book):
    """An expression case: the definitions run, then the expr; the solution's own sample print
    (`print(border(8, 5))`) is captured apart and never observed."""
    runs = observation(book, 2)
    assert [r.canonical for r in runs] == [str(2 * (a + b)) for a, b in
                                          [(8, 5), (1, 1), (0, 0), (10, 2), (3, 7), (6, 6),
                                           (2, 9), (4, 1), (12, 3), (5, 0)]]
    assert all(r.observed and r.stdout == "" for r in runs)
    # definitions_only drops the sample print, so the reference's own output is empty too; the
    # browser shows a student's own prints under "Your own output", never hashed.
    assert all(r.own_stdout == "" for r in runs)
    item = book.exported(2)
    assert "given" not in item and item["cases"][0]["expr"] == "border(8, 5)"
    framed = case_norm.frame_observation("", True, "26")
    assert item["cases"][0]["hash"] == case_hash(item["key"], 1, framed)


def test_expression_output_from_setup_and_expr_is_observed(book, tmp_path):
    """Only setup and expr's stdout is observed (plus the value); a solution that prints its
    sample calls at top level keeps the same hashes."""
    item = book.items()[2]
    entry = copy.deepcopy(book.entry(2))
    entry.cases = [{"setup": "print('setup says hi')", "expr": "border(1, 2)"}]
    run = answers.case_runs(item, entry)[0]
    assert run.stdout == "setup says hi\n" and run.canonical == "6"


def test_class_method_identity_and_global_state(book):
    rect = observation(book, 3)
    assert [r.canonical for r in rect][:3] == ["12", "1", "0"]
    closest = observation(book, 4)
    assert {r.canonical for r in closest} == {"True", "False"}
    assert closest[0].canonical == "True"  # (0, 0) is pts[1] itself: an identity predicate
    total = observation(book, 5)
    assert [r.canonical for r in total] == [str(2 * k + 1) for k in range(10)]


def test_file_written_then_read_in_isolation(book):
    """Each case starts from the entry's `files:` only: appending to start.txt gives 3 every
    time (never 4, 5, ...), and a new file gives 1."""
    runs = observation(book, 6)
    assert [r.canonical for r in runs] == ["3"] * 9 + ["1"]
    item = book.exported(6)
    assert item["cases"][0]["files"] == {"start.txt": "a\nb\n"}


def test_stdin_case_drops_the_prompt(book):
    runs = observation(book, 7)
    assert [r.stdout for r in runs] == [f"Hello, {name}!\n" for name in cases_book.NAMES]
    assert book.exported(7)["cases"][1]["stdin"] == ["Ada"]


def test_observe_joins_stdout(book):
    runs = observation(book, 8)
    first = runs[0]
    assert (first.stdout, first.observed, first.canonical) == ("[0, 1, 2]\n", True, "3")
    assert runs[1].stdout == "[]\n" and runs[1].canonical == "0"
    item = book.exported(8)
    assert item["cases"][0]["observe"] == "i"
    framed = case_norm.frame_observation("[0, 1, 2]", True, "3")
    assert item["cases"][0]["hash"] == case_hash(item["key"], 1, framed)


def test_turtle_case_observes_segments_from_the_solution_asset(book):
    runs = observation(book, 9)
    first = ast.literal_eval(runs[0].canonical)
    assert len(first) == 4 and first[0][:4] == (0.0, 0.0, 50.0, 0.0)
    assert ast.literal_eval(runs[1].canonical)[0][2] == 10.0
    assert "turtle.forward(size)" in runs[0].program  # the asset, not the run_path cell


def test_timed_out_case_then_passing_one(book):
    """An error or timeout fails that case only; the next case still runs."""
    item = book.items()[1]
    entry = copy.deepcopy(book.entry(1))
    loop = "score = 95\nwhile score != 0:\n    score = score - 2\nprint(score)\n"
    original = answers.case_solution
    try:
        answers.case_solution = lambda _item: loop
        entry.cases = [{"score": 3}, {"score": 4}]
        runs = answers.case_runs(item, entry, timeout_s=2)
    finally:
        answers.case_solution = original
    assert [r.status for r in runs] == ["timeout", "ok"]
    assert runs[1].stdout == "0\n"


def test_runs_are_isolated_from_the_entry_tree(book):
    """Only the item's files and the case's files are present: the entry's notebooks are not."""
    item = book.items()[2]
    entry = copy.deepcopy(book.entry(2))
    entry.cases = [{"setup": "import os", "expr": "sorted(os.listdir('.'))"}]
    assert answers.case_runs(item, entry)[0].canonical == "[]"


def test_py_literal_given_values():
    assert decode_given("py: (1, 2)") == (1, 2)
    assert decode_given("plain") == "plain" and decode_given([1, 2]) == [1, 2]
    with pytest.raises(ValueError):
        decode_given("py: not a literal(")
    data = {"complete": True, "exercises": {1: {"given": ["pt"], "cases": [
        {"pt": f"py: ({k}, {k + 1})"} for k in range(10)]}}, "try-its": {}}
    assert parse_cases(data, "x")[1] == []


# --- cases-check -------------------------------------------------------------------------------


def test_clean_unit_passes_cases_check(book):
    assert cases_findings(book.root, "demo", UNIT) == []
    assert cases_findings(book.root, "demo") == []


@pytest.mark.parametrize("number, rule", [
    (1, "rule 2: case 10"), (2, "rule 3:"), (3, "rule 4:"), (4, "rule 5:"), (5, "rule 6:"),
    (6, "rule 7:"), (7, "rule 8:"), (8, "rule 6: case 1 is not the starter's worked sample"),
])
def test_each_rule_fails_on_its_fixture(bad, number, rule):
    _book, findings = bad
    mine = [f for f in findings if f" exercise {number}: " in f]
    assert any(rule in f for f in mine), mine


def test_rule_fixtures_fail_only_their_rule(bad):
    _book, findings = bad
    by_exercise = {}
    for f in findings:
        number = int(f.split(" exercise ")[1].split(":")[0])
        by_exercise.setdefault(number, set()).add(f.split(": ")[2].split(":")[0])
    # Ignoring a given (2) and a redefined given (6) also make every result the same (rule 4).
    assert by_exercise == {1: {"rule 2"}, 2: {"rule 3", "rule 4"}, 3: {"rule 4"},
                           4: {"rule 5"}, 5: {"rule 6"}, 6: {"rule 7", "rule 4"},
                           7: {"rule 8"}, 8: {"rule 6"}}


def test_rule_1_and_unreachable_excuses(book):
    item, entry = book.items()[1], book.entry(1)
    nine = copy.deepcopy(entry)
    nine.cases = nine.cases[:9]
    data = {"complete": True, "exercises": {1: {"given": ["score"], "cases": nine.cases}},
            "try-its": {}}
    assert any("needs exactly 10" in f for f in parse_cases(data, "x")[1])
    short = copy.deepcopy(entry)
    short.cases = [{"score": s} for s in (95, 85, 90, 91, 92, 93, 94, 96, 81, 82)]
    missed = entry_rule_findings(item, short)
    assert any("rule 5" in f for f in missed)
    short.unreachable = [{"line": 'print("Bronze")', "reason": "r"},
                         {"line": 'print("Merit")', "reason": "r"},
                         {"line": "elif score >= 70:", "reason": "r"}]
    assert entry_rule_findings(item, short) == []
    short.unreachable.append({"line": "no such line", "reason": "r"})
    assert any("is not in the solution" in f for f in entry_rule_findings(item, short))
    # An excuse that matches more than one line of the solution is refused (content review).
    twice = copy.deepcopy(entry)
    twice.unreachable = [{"line": "else:", "reason": "r"}]
    found = entry_rule_findings(item, twice)
    assert not any("matches" in f for f in found)  # MEDAL_SOLUTION has one `else:`
    item.solution_group = copy.deepcopy(item.solution_group)
    cell = next(c for c in item.solution_group["cells"] if c.cell_type == "code")
    cell.source = cell.source + "if score < 0:\n    print(\"Merit\")\nelse:\n    pass\n"
    found = entry_rule_findings(item, twice)
    assert any("unreachable line 'else:' matches 2 lines of the solution" in f for f in found), found


def test_completeness_both_modes(book, tmp_path):
    root = tmp_path / "root"
    shutil.copytree(book.root, root)
    path = root / "demo" / "units" / UNIT / "cases.yaml"
    data = yaml.safe_load(path.read_text())
    del data["exercises"][2]
    path.write_text(yaml.safe_dump(data))
    answers.clear_caches()
    found = cases_findings(root, "demo", UNIT)
    assert any("complete: true but exercise 2 (asserts) has no cases" in f for f in found)
    data["complete"] = False
    path.write_text(yaml.safe_dump(data))
    answers.clear_caches()
    assert cases_findings(root, "demo", UNIT) == []
    data["exercises"][10] = data["exercises"][1]  # a predict item takes no cases
    path.write_text(yaml.safe_dump(data))
    assert any("exercise 10 is a predict item" in f for f in cases_findings(root, "demo", UNIT))


def test_cases_file_needs_the_flag(book, tmp_path):
    root = tmp_path / "root"
    shutil.copytree(book.root, root)
    books = root / "books.yaml"
    books.write_text(books.read_text().replace("  test_cases: true\n", ""))
    assert cases_findings(root, "demo") == [f"FAIL: {UNIT}: cases.yaml needs the {FLAG!r} book flag"]


# --- the bundle: schema 2.2.0 ---------------------------------------------------------------------


def test_bundle_validates_and_the_unconverted_items_are_unchanged(book):
    document = json.loads((book.bundle / "entries" / f"{UNIT}.json").read_text())
    assert schema_findings("e", document, "entry_file") == []
    predict = next(i for i in document["items"] if i["number"] == 10)
    assert "cases" not in predict and "given" not in predict
    other = json.loads((book.bundle / "entries" / "unit-01-demo.json").read_text())
    assert not any("cases" in item or "given" in item for item in other["items"])


@pytest.mark.parametrize("mutate, message", [
    (lambda c: c.update(expected="Gold"), "Additional properties"),
    (lambda c: c.update(stdin=["x"]), "valid under"),
    (lambda c: c.pop("hash"), "'hash' is a required property"),
])
def test_schema_rejects_a_bad_case(book, mutate, message):
    document = json.loads((book.bundle / "entries" / f"{UNIT}.json").read_text())
    mutate(document["items"][0]["cases"][2])
    found = schema_findings("e", document, "entry_file")
    assert found and any(message in f for f in found), found


def test_export_item_without_flag_ships_no_cases(book, tmp_path):
    root = tmp_path / "root"
    shutil.copytree(book.root, root)
    books = root / "books.yaml"
    books.write_text(books.read_text().replace("  test_cases: true\n", ""))
    item = entry_items(root, "demo", root / "demo" / "units" / UNIT, "unit")[0]
    data = export_item(root, "demo", item).data
    assert "cases" not in data and "given" not in data


# --- the answer model: re-derivation, the typed projection, the scoped leak check ------------------


@pytest.fixture
def copy_bundle(book, tmp_path):
    target = tmp_path / "bundle"
    shutil.copytree(book.bundle, target)
    return target


def _edit(bundle: Path, number: int, edit) -> None:
    path = bundle / "entries" / f"{UNIT}.json"
    document = json.loads(path.read_text())
    edit(next(item for item in document["items"] if item["number"] == number
              and item["kind"] == "unit"))
    path.write_text(dumps(document))


def _fails(book: Book, bundle: Path) -> list[str]:
    return [f for f in AnswerModel(book.root, "demo").findings(bundle) if f.startswith("FAIL:")]


def test_clean_cases_bundle_passes_the_answer_model(book):
    """Medal Ladder's statement names every medal (and its released answer prints them): the
    provenance-scoped leak check passes it."""
    assert _fails(book, book.bundle) == []


def test_wrong_case_hash_fails(book, copy_bundle):
    _edit(copy_bundle, 2, lambda item: item["cases"][4].update(hash="sha256:" + "0" * 64))
    found = _fails(book, copy_bundle)
    assert any("case 5's hash does not match its re-derived observation" in f for f in found)


def test_extra_expected_key_fails(book, copy_bundle):
    _edit(copy_bundle, 1, lambda item: item["cases"][2].update(expected="Bronze"))
    found = _fails(book, copy_bundle)
    assert any("case 3 carries expected" in f for f in found), found


def test_changed_case_input_fails(book, copy_bundle):
    _edit(copy_bundle, 1, lambda item: item["cases"][1]["given"].update(score="84"))
    assert any("case 2's inputs are not its cases.yaml entry's" in f
               for f in _fails(book, copy_bundle))


def test_leaked_case_3_answer_in_a_hint_fails(book, copy_bundle):
    """Exercise 8's case 3 (`n = 1`) prints `[0]` and leaves `i` at 1: its stdout is a multi-token
    text found in neither the statement nor the starter, so a hint holding it fails."""
    run = observation(book, 8)[2]
    assert run.stdout == "[0]\n"

    def leak(item):
        item["check"]["answer_format"]["hint"] = "for example [0]"
    _edit(copy_bundle, 8, leak)
    found = _fails(book, copy_bundle)
    assert any("case 3's expected result leaked into" in f and "answer_format/hint" in f
               for f in found), found


def test_case_texts_in_statement_are_allowed(book, copy_bundle):
    """The same text in the item's own statement is its provenance: no leak."""
    _edit(copy_bundle, 8, lambda item: item.update(
        statement_md=item["statement_md"] + "\nFor `n = 1` it prints `[0]`.\n"))
    path = copy_bundle / "entries" / f"{UNIT}.json"
    assert "[0]" in path.read_text()
    found = [f for f in _fails(book, copy_bundle) if "expected result leaked" in f]
    assert found == []


def test_cases_without_an_entry_and_entry_without_cases_fail(book, copy_bundle):
    def move(item):
        item.pop("cases")
        item.pop("given")
    _edit(copy_bundle, 1, move)
    assert any("its cases.yaml entry ships no cases" in f for f in _fails(book, copy_bundle))


def test_case_strings_are_tied_not_counted(book):
    bundle = load_bundle(book.bundle)
    def in_cases(string) -> bool:
        pointer = string.where.split(":", 1)[1].split("/")
        return pointer[0] == "items" and len(pointer) > 2 and pointer[2] in ("cases", "given")
    ties = {tie_of(s) for s in bundle.strings if in_cases(s)}
    assert ties == {"case inputs", "given split", "schema"}
