"""An aio item's program cases in the bundle (plan aio-006 Phase C): the projection, the hashes, the
opener that makes them, and what must never leave a Set B or C solution.
"""

from __future__ import annotations

import copy
import json
import traceback
from pathlib import Path

import pytest
import yaml
from conftest import ROOT
from jsonschema import Draft202012Validator
from site_fixture import empty_outputs, site_book, write_notebook, write_yaml
from test_site_runnable import runner_files

from aio_tools import case_program as cp
from aio_tools import parity_audit as pa
from aio_tools import site_cases, site_outputs, site_runnable
from aio_tools.site_export import AioExportError, AioSiteExporter
from tools.cases import load_case_norm
from tools.export.bundle import ExportError, export_book
from tools.export.check import _compute
from tools.export.normalise import case_hash

pytestmark = pytest.mark.skipif(not (ROOT / "runner" / "packages.json").is_file(),
                                reason="this repository has no runner (py4aio)")

BOOK, UNIT = "aio-ml", "units/01-F1-alpha"
STATEMENT = ["import numpy as np\na = np.linspace(0.15, 2.3, 9)\n\n# (a)\ngaps = ...  # YOUR CODE HERE",
             "limit = 3.5\nshare = 0  # YOUR CODE HERE\nverdict = ...  # YOUR CODE HERE"]
SOLUTION = ["import numpy as np\na = np.linspace(0.15, 2.3, 9)\ngaps = np.diff(a ** 2)",
            ("limit = 3.5\nprint('printed output')\nshare = gaps.mean() / limit\n"
             "verdict = 'small' if share < 1 else 'large'"), "assert gaps.shape == (8,)"]
ROW = {
    "id": "F1-p03", "kind": "code", "slots": [
        {"cell": 1, "style": "ellipsis", "name": "gaps"}, {"cell": 2, "style": "differs", "name": "share"},
        {"cell": 2, "style": "ellipsis", "name": "verdict"}],
    "inputs": {"a": "given", "limit": "later"}, "names": ["gaps", "share", "verdict"],
    "form": "program", "note": "NOTETEXT for reviewers.", "vary": ["a", "limit"], "sets": 5,
    "answers": [
        {"what": "gaps, an array", "place": "part", "observe": "np.asarray(gaps)", "under": "printed",
         "combinations": 2000000000, "survives": {"gaps.zeros": "SURVIVETEXT"}},
        {"what": "gaps, an array", "place": "part", "observe": "np.asarray(gaps)", "under": "substituted",
         "container": "array"},
        {"what": "share", "place": "part", "observe": "share", "under": "substituted", "scalar": True,
         "strict": "float"},
        {"what": "verdict", "place": "checklist", "presence": {"name": "verdict", "kind": "text"}},
        {"what": "one sentence on `share`", "place": "checklist"}],
    "forbid": [{"banned": ["for", "np.dot"], "scope": "editor"}]}
SETS = [{"a": f"np.linspace(0.{one}5, {one}.7, 6)", "limit": f"{one}.25"} for one in (2, 4, 5, 6, 7)]
ENTRY = {"sets": SETS, "rounding": {"share": {"digits": 5}}, "require": ["abs(share) > 1e-9"],
         "unreachable": []}
SINGLE = {
    "id": "F1-p02", "kind": "code", "slots": [{"cell": 3, "style": "marker"}], "names": ["marks"],
    "form": "program", "single_set": "SINGLETEXT", "answers": [
        {"what": "marks", "place": "part", "observe": "marks", "under": "printed"}]}


class Book:
    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
        monkeypatch.setattr(site_runnable, "RUNS", tmp_path / "runs.json")
        self.tmp = tmp_path
        self.repo = site_book(tmp_path)
        self.unit = self.repo / BOOK / UNIT
        self.statement, self.solution = list(STATEMENT), list(SOLUTION)
        self.prose = "**Task.** Work out the array `gaps`, `share` and `verdict`, a text."
        self.rows = [copy.deepcopy(ROW), copy.deepcopy(SINGLE)]
        self.items = {"F1-p03": copy.deepcopy(ENTRY), "F1-p02": {}}
        self.set_, self.flag, self.cases = "B", True, True
        self.failing: dict[str, str] = {}

    @property
    def row(self) -> dict:
        return self.rows[0]

    def item(self, name: str, prose: str, statement: list[str], solution: list[str]) -> None:
        write_notebook(self.unit / "practice" / f"{name}.ipynb", name, [
            ("markdown", f"# F1-alpha — Practice {name}\n\n{prose}"), *[("code", s) for s in statement]])
        write_notebook(self.unit / "practice" / f"{name}_solution.ipynb", f"{name}s",
                       [("code", s) for s in solution])

    def write(self) -> None:
        self.item("p03", self.prose, self.statement, self.solution)
        self.item("p02", "**Task.** Set `marks`.", ["# YOUR CODE HERE"], ["marks = [2, 4.5]"])
        manifest = self.unit / "manifest.yaml"
        data = yaml.safe_load(manifest.read_text())
        data["practice"][2]["set"] = self.set_
        write_yaml(manifest, data)
        write_yaml(self.repo / BOOK / pa.AUDIT_PATH, {
            "parity_audit_version": 1, "book": BOOK, "shipping_inventory": [], "shipping_excluded": [],
            "units": [{"unit": "F1-alpha", "concepts": [], "items": self.rows}]})
        cases = self.unit / "cases.yaml"
        cases.unlink(missing_ok=True)
        if self.cases:
            self.write_cases()
        books = yaml.safe_load((self.repo / "books.yaml").read_text())
        books["books"][0]["test_cases"] = self.flag
        write_yaml(self.repo / "books.yaml", books)
        runner_files(self.repo)
        parts, items = self.exporter().browser_jobs()
        jobs = [job for part in parts for job in part.blocks] + [row[0] for row in items]
        site_runnable.RUNS.write_text(json.dumps({"rows": {
            job.key: {"digest": job.digest, "result": next(
                (result for name, result in self.failing.items() if f"/{name}/" in job.key), "ok")}
            for job in jobs}}))

    def write_cases(self) -> None:
        write_yaml(self.unit / "cases.yaml", {"cases_version": 1, "unit": "F1-alpha", "items": self.items})

    def exporter(self) -> AioSiteExporter:
        return AioSiteExporter(self.repo, BOOK, site_runnable.RUNS, jobs=0)

    def export(self) -> tuple[AioSiteExporter, dict[str, dict]]:
        self.write()
        made = self.exporter()
        document = made.export().documents["entries/01-F1-alpha.json"]
        return made, {item["label"]: item for item in document["items"]}


@pytest.fixture
def book(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Book:
    return Book(tmp_path, monkeypatch)


# --- the projection ------------------------------------------------------------------------------


def test_a_scored_item_ships_its_program_its_cases_and_its_checklist(book: Book) -> None:
    made, items = book.export()
    item = items["F1-p03"]
    assert item["check"] == {"kind": "program-cases", "turtle": False, "confirmed": False}
    assert item["completion"] == "cases+checklist" and "single_set" not in item
    assert item["runnable"] and item["packages"] == ["numpy"] and item["cwd"] == f"{UNIT}/practice"
    assert item["also_check"] == ["`verdict` is right", "one sentence on `share`", site_cases.RULES_LINE]
    program = item["program"]
    assert program["given"] == "import numpy as np\na = np.linspace(0.15, 2.3, 9)\n"
    assert program["editor"].startswith("# (a)\ngaps = ...") and "limit = 3.5" in program["editor"]
    assert program["placeholders"] == [
        {"target": "gaps", "source": "..."}, {"target": "share", "source": "0"},
        {"target": "verdict", "source": "..."}]
    assert program["parts"] == [
        {"index": 0, "what": "gaps, an array", "observe": "np.asarray(gaps)"},
        {"index": 1, "what": "gaps, an array", "observe": "np.asarray(gaps)", "container": "array"},
        {"index": 2, "what": "share", "observe": "share", "rounding": {"digits": 5}, "strict": "float"}]
    assert program["sets"][0] == {"set": 1}
    assert program["sets"][1] == {"set": 2, "replace": [
        {"target": "a", "expected": "np.linspace(0.15, 2.3, 9)", "source": SETS[0]["a"]},
        {"target": "limit", "expected": "3.5", "source": "2.25"}]}
    assert program["forbid"] == [{"banned": ["for", "np.dot"], "scope": "editor"}]
    assert program["bans"] == ["Your code may not use a `for` loop or `np.dot`."]
    assert program["presence"] == [{"name": "verdict", "kind": "text"}]
    assert [(case["n"], case["set"], case["part"]) for case in item["cases"]] == [
        (1, 1, 0), *[(2 + 2 * k + j, k + 2, j + 1) for k in range(5) for j in range(2)]]
    assert made.report["cases"] == {"items": 2, "cases": 12}


def test_nothing_that_says_how_the_cases_were_chosen_ships(book: Book) -> None:
    _made, items = book.export()

    def keys(value: object) -> set[str]:
        if isinstance(value, dict):
            return set(value) | {key for child in value.values() for key in keys(child)}
        return {key for child in value for key in keys(child)} if isinstance(value, list) else set()

    assert keys(items["F1-p03"]["program"]) <= {
        "given", "editor", "placeholders", "sets", "parts", "forbid", "bans", "presence", "target", "source",
        "expected", "set", "replace", "arguments", "setup", "index", "what", "observe", "rounding", "digits",
        "decimals", "strict", "container", "raises", "banned", "scope", "allow", "functions", "name", "kind"}
    text = json.dumps([items["F1-p03"], items["F1-p02"]])
    for word in ("NOTETEXT", "SURVIVETEXT", "SINGLETEXT", "2000000000", "1e-9", "require"):
        assert word not in text


def test_an_expression_item_ships_its_arguments_and_setup(book: Book) -> None:
    book.statement = ["import numpy as np\ndef half(v):\n    # YOUR CODE HERE\n    ..."]
    book.solution = ["import numpy as np\ndef half(v):\n    return np.asarray(v) / 2"]
    book.rows[0] = {"id": "F1-p03", "kind": "code", "slots": [{"cell": 1, "style": "ellipsis", "name": "half"}],
                    "functions": ["half"], "form": "expression", "sets": 10, "answers": [
                        {"what": "half", "place": "part", "observe": "half(data)", "under": "substituted"}]}
    book.items["F1-p03"] = {"sets": [{"raw": f"[{n}.5, {n}.25]"} for n in range(10)], "setup": "data = raw"}
    _made, items = book.export()
    item = items["F1-p03"]
    assert item["program"]["sets"][0] == {"set": 2, "arguments": [{"target": "raw", "source": "[0.5, 0.25]"}],
                                          "setup": "data = raw"}
    assert len(item["cases"]) == 10 and "forbid" not in item["program"] and "bans" not in item["program"]
    assert "also_check" not in item  # nothing to tick, and the statement sets no rule


@pytest.mark.parametrize(("prose", "forbid", "line"), [
    ("Work out `gaps`.", True, True), ("Work out `gaps` without a loop.", False, True),
    ("Loops are banned.", False, True), ("Work out `gaps`.", False, False),
])
def test_the_rules_line_stands_unless_the_statement_has_no_rule(book: Book, prose: str, forbid: bool,
                                                                line: bool) -> None:
    book.prose = prose
    if not forbid:
        del book.row["forbid"]
    _made, items = book.export()
    assert (site_cases.RULES_LINE in items["F1-p03"]["also_check"]) == line


# --- the hashes ----------------------------------------------------------------------------------


def test_a_hash_is_the_values_text_with_no_printed_output(book: Book) -> None:
    _made, items = book.export()
    item = items["F1-p02"]
    framed = load_case_norm().frame_observation("", True, "number[2] [2, 4.5]")
    assert item["cases"] == [{"n": 1, "set": 1, "part": 0, "hash": case_hash(item["key"], 1, framed)}]
    assert item["single_set"] is True
    before = [case["hash"] for case in items["F1-p03"]["cases"]]
    assert len(set(before)) == len(before)
    book.solution[1] = book.solution[1].replace("print('printed output')", "print('something else')")
    assert [case["hash"] for case in book.export()[1]["F1-p03"]["cases"]] == before
    book.solution[1] = book.solution[1].replace("/ limit", "/ limit * 1.01")
    after = [case["hash"] for case in book.export()[1]["F1-p03"]["cases"]]
    assert [one == two for one, two in zip(before, after, strict=True)] == [True] + [True, False] * 5


def test_the_digests_come_from_processes_of_their_own(book: Book) -> None:
    _made, items = book.export()
    apart = AioSiteExporter(book.repo, BOOK, site_runnable.RUNS, jobs=1)
    document = apart.export().documents["entries/01-F1-alpha.json"]
    assert {item["label"]: item for item in document["items"]} == items


def test_an_item_without_cases_exports_as_before(book: Book) -> None:
    _made, scored = book.export()
    book.flag = False
    _made, plain = book.export()
    book.cases, book.flag = False, True
    assert book.export()[1] == plain
    assert plain["F1-p03"]["check"]["kind"] == "self-check"
    for label, item in plain.items():
        assert not {"cases", "program", "completion", "single_set"} & set(item)
        if label not in ("F1-p02", "F1-p03"):
            assert item == scored[label]


def test_an_item_with_cases_that_does_not_run_is_a_finding(book: Book) -> None:
    book.failing = {"p03": "failed"}
    made, items = book.export()
    assert items["F1-p03"]["check"]["kind"] == "self-check" and "cases" not in items["F1-p03"]
    found = [text for text in made.report["browser_runs"] if "p02" not in text]  # the other item has no run yet
    assert found == ["FAIL: F1-p03: it has cases, but it does not run in the browser"]


# --- the schema ----------------------------------------------------------------------------------

SCHEMA = json.loads((ROOT / "tools/export/schema/bundle.schema.json").read_text())


def valid(item: dict) -> bool:
    return Draft202012Validator({"$ref": "#/$defs/item", "$defs": SCHEMA["$defs"]}).is_valid(item)


def test_the_bundle_is_valid_and_the_schema_holds_each_rule(book: Book) -> None:
    _made, items = book.export()
    result = export_book(book.repo, BOOK, book.tmp / "bundle")
    assert result.report["cases"]["items"] == 2
    item, single = items["F1-p03"], items["F1-p02"]
    assert valid(item) and valid(single)

    def without(row: dict, *keys: str) -> dict:
        return {key: value for key, value in row.items() if key not in keys}

    plain = without(item, "program", "completion", "cases", "also_check") | {
        "check": {"kind": "self-check", "requirements": ["x"], "turtle": False, "confirmed": False}}
    assert valid(plain)
    for broken in (
        without(item, "program"), without(item, "completion"), without(item, "cases"), without(item, "cwd"),
        item | {"cases": item["cases"][:9]}, without(single, "single_set"), item | {"completion": "cases"},
        item | {"cases": [{**item["cases"][0], "expr": "x"}, *item["cases"][1:]]},
        item | {"cases": [without(item["cases"][0], "part"), *item["cases"][1:]]},
        item | {"program": item["program"] | {"note": "x"}},
        item | {"program": item["program"] | {"parts": [item["program"]["parts"][0] | {"value": "3"}]}},
        plain | {"completion": "cases+checklist"}, plain | {"program": item["program"]}, plain | {"single_set": True},
        plain | {"cases": item["cases"]},
    ):
        assert not valid(broken), broken


# --- what must not leave a solution --------------------------------------------------------------

SENTINELS = {  # a value, a statement, a comment and an f-string
    "value": "zq_total = 41907731\nshare = gaps.mean() / limit + 0 * zq_total",
    "statement": "share = np.divide(gaps.mean(), zq9divisor(limit))",
    "comment": "# zq9comment says why the mean is right\nshare = gaps.mean() / limit",
    "f-string": "zq_label = f'zq9label {limit} zq9end'\nshare = gaps.mean() / limit",
}
MARKS = ("zq9", "zq_", "41907731")


def _said(error: BaseException | None) -> str:
    text = ""
    while error is not None:
        text += "".join(traceback.format_exception(error)) + str(getattr(error, "findings", ""))
        error = error.__cause__ or error.__context__
    return text


def _plant(book: Book, kind: str) -> None:
    line = "share = gaps.mean() / limit"
    book.solution[1] = book.solution[1].replace(line, SENTINELS[kind])
    if kind == "statement":
        book.solution[0] += "\ndef zq9divisor(v):\n    return v"


@pytest.mark.parametrize("set_", ["B", "C"])
@pytest.mark.parametrize("kind", list(SENTINELS))
def test_a_sentinel_reaches_nothing(book: Book, set_: str, kind: str, capfd, caplog) -> None:
    book.set_ = set_
    _plant(book, kind)
    book.write()
    out = book.tmp / "bundle"
    result = export_book(book.repo, BOOK, out)
    assert result.report["cases"]["items"] == 2
    shipped = [path for path in out.rglob("*") if path.is_file()]
    said = capfd.readouterr()
    texts = [path.read_text(errors="replace") for path in shipped] + [
        json.dumps(result.report), site_runnable.RUNS.read_text(), said.out, said.err, caplog.text,
        "".join(_compute(book.repo, BOOK, book.tmp / "check"))]
    assert shipped and not [mark for mark in MARKS for text in texts if mark in text]


@pytest.mark.parametrize("set_", ["B", "C"])
@pytest.mark.parametrize("break_", ["raise ValueError(f'zq9 {41907731}')", "share = {}['zq9']", "share = None"])
def test_a_reference_that_fails_says_nothing_of_itself(book: Book, set_: str, break_: str, capfd) -> None:
    book.set_ = set_
    book.solution.append(f"if limit > 5:\n    {break_}  # zq9")
    book.write()
    with pytest.raises(ExportError) as raised:
        export_book(book.repo, BOOK, book.tmp / "bundle")
    command = "py4kids-tools aio --book aio-ml cases-check --item F1-p03"
    assert raised.value.findings == [f"FAIL: F1-p03: its cases do not pass on its solution: run `{command}`"]
    said = capfd.readouterr()
    for mark in MARKS:
        assert mark not in _said(raised.value) + said.out + said.err


@pytest.mark.parametrize(("where", "text"), [
    ("program/sets", "41907731 / 1e7"), ("program/parts", "share + 0 * 41907731"), ("also_check", "say zq9label"),
    ("also_check", "why: zq9comment says why the mean is right"), ("program/presence", "zq_total"),
    ("program/sets", "len('zq9label') / 3"),
])
def test_the_guard_reads_every_field_that_the_cases_ship(book: Book, where: str, text: str) -> None:
    for kind in ("value", "comment", "f-string"):
        book.solution[1] += "\n" + SENTINELS[kind]
    if where == "program/sets":
        book.items["F1-p03"]["sets"][1]["limit"] = text
    elif where == "program/parts":
        book.row["answers"][2]["observe"] = text
    elif where == "program/presence":
        book.row["answers"][3]["presence"]["name"] = text
    else:
        book.row["answers"][4]["what"] = text
    book.write()
    with pytest.raises(AioExportError) as raised:
        book.exporter().export()
    assert raised.value.findings and all(
        finding.startswith(f"FAIL: F1-p03: leak: `{where}") for finding in raised.value.findings)
    assert not [mark for mark in MARKS if mark in _said(raised.value)]
    book.set_ = "A"
    book.write()
    assert book.exporter().export()


def test_only_the_opener_and_the_guard_read_the_solution(book: Book, monkeypatch) -> None:
    book.write()
    opened: list[str] = []
    real = Path.read_text

    def spy(self, *args, **kwargs):
        if Path(self).name == "p03_solution.ipynb":
            opened.append("".join(frame.name + "\n" for frame in traceback.extract_stack()))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", spy)
    book.exporter().export()
    allowed = ("solution_facts\n", "_hide_sources\n", "_case_leaks\n")
    assert opened and all(any(name in stack for name in allowed) for stack in opened)


def test_solution_facts_gives_the_hashes_and_nothing_else(book: Book) -> None:
    book.write()
    made = book.exporter()
    row = next(row for row in made.publisher.practices("F1-alpha") if row["id"] == "F1-p03")
    facts = made.solution_facts(row, "F1-alpha")
    assert set(facts) == {"runnable", "packages", "cases"} and len(facts["cases"]) == 11
    assert all(text.startswith("sha256:") and len(text) == 71 for text in facts["cases"])


@pytest.mark.parametrize(("change", "said"), [
    ({"sets": SETS[:2]}, "its cases.yaml entry is not valid (2 sets, but the audit table says 5)"),
    ({"sets": [{"a": "1", "limit": "2 +"}] * 5}, "its cases.yaml entry is not valid"),
])
def test_a_bad_entry_stops_the_export(book: Book, change: dict, said: str) -> None:
    book.items["F1-p03"] |= change
    with pytest.raises(AioExportError) as raised:
        book.export()
    assert said in raised.value.findings[0]


# --- the real books ------------------------------------------------------------------------------


@pytest.mark.parametrize("name", ["aio-ml", "aio-dl"])
def test_the_split_needs_no_solution(name: str) -> None:
    """The audit's row says as much about the solution as the split needs."""
    root = ROOT / name
    rows = {item: row for _unit, item, row in pa._rows(pa.load_table(root), "items", "id")}
    checked = 0
    for manifest in root.glob("units/*/manifest.yaml"):
        for raw in yaml.safe_load(manifest.read_text()).get("practice") or []:
            row = rows[raw["id"]]
            if row.get("form") not in ("program", "expression"):
                continue
            statement, solution = (pa._code(pa.read_cells(manifest.parent / raw[key]))
                                   for key in ("path", "solution_path"))
            with_solution = cp.split_statement(statement, solution)
            without = site_cases.statement_split(statement, row)
            assert (without.given, without.editor, without.placeholders) == (
                with_solution.given, with_solution.editor, with_solution.placeholders), raw["id"]
            checked += 1
    assert checked == {"aio-ml": 215, "aio-dl": 7}[name]


# --- the bundle and the runner agree -------------------------------------------------------------


def _check_in_the_runner(item: dict, code: str, folder: Path) -> tuple[dict, list[str]]:
    """Check `code` as the site will: the request is made from the bundle's item alone."""
    import sys

    sys.path.insert(0, str(ROOT / "runner" / "py"))
    try:
        import harness
    finally:
        sys.path.remove(str(ROOT / "runner" / "py"))
    program = item["program"]
    keep = ("index", "observe", "rounding", "strict", "container", "raises")
    parts = {part["index"]: {key: part[key] for key in keep if key in part} for part in program["parts"]}
    cases = [{**one, "parts": [parts[case["part"]] for case in item["cases"] if case["set"] == one["set"]]}
             for one in program["sets"]]
    seen: list[dict] = []
    reply = harness.Harness(str(folder)).run({
        "code": code, "stdin": "", "session": "c", "check": {"kind": "cases"}, "files": [], "cwd": item["cwd"],
        "packages": item["packages"], "cases": cases,
        "program": {key: program[key] for key in ("given", "placeholders", "forbid", "presence")
                    if key in program}}, lambda text: seen.append(json.loads(text)))
    frame = load_case_norm().frame_observation
    texts = {(cases[one["index"]]["set"], outcome["index"]): outcome["text"]
             for one in seen if "out" in one for outcome in one["out"]["outcomes"]}
    return reply, [case_hash(item["key"], case["n"], frame("", True, texts[case["set"], case["part"]]))
                   for case in item["cases"] if texts]


def test_the_runner_gives_the_exported_hashes(book: Book) -> None:
    _made, items = book.export()
    item = items["F1-p03"]
    wanted = [case["hash"] for case in item["cases"]]
    right = ("# my own lines above\nextra = 1\ngaps = a[1:] ** 2 - a[:-1] ** 2\n\nlimit = 3.5\n"
             "share = float(np.sum(gaps) / 8) / limit if len(gaps) == 8 else float(np.mean(gaps)) / limit\n"
             "verdict = 'small'\n")
    reply, hashes = _check_in_the_runner(item, right, book.tmp / "one")
    assert hashes == wanted and [one["status"] for one in reply["presence"]] == ["value"]
    _reply, hashes = _check_in_the_runner(item, right.replace("/ limit", "* limit"), book.tmp / "two")
    assert [one == two for one, two in zip(hashes, wanted, strict=True)] == [True] + [True, False] * 5
    starter, hashes = _check_in_the_runner(item, item["program"]["editor"], book.tmp / "three")
    assert not set(hashes) & set(wanted) and [one["status"] for one in starter["presence"]] == ["not-set"]
    banned, hashes = _check_in_the_runner(item, right + "for k in a:\n    pass\n", book.tmp / "four")
    assert hashes == [] and [problem["kind"] for problem in banned["problems"]] == ["forbidden"]


def test_test_cases_need_a_passed_run_in_the_browsers_python(book: Book) -> None:
    made, items = book.export()
    key = items["F1-p03"]["key"]
    findings = made.export().report["browser_runs"]
    assert any(key in text and "no row for its test cases" in text for text in findings)
    rows = json.loads(site_runnable.RUNS.read_text())
    cased = [item["key"] for item in items.values() if "program" in item]
    rows["rows"] |= {f"{name}#cases": {"digest": "d", "result": "ok"} for name in cased}
    site_runnable.RUNS.write_text(json.dumps(rows))
    assert book.exporter().export().report["browser_runs"] == []
    rows["rows"][f"{key}#cases"]["result"] = "failed"
    rows["rows"]["aio-ml/01-F1-alpha/p09/x#cases"] = {"digest": "d", "result": "ok"}
    site_runnable.RUNS.write_text(json.dumps(rows))
    findings = book.exporter().export().report["browser_runs"]
    assert len(findings) == 2 and "a failed run of its test cases" in findings[0] and "p09" in findings[1]
