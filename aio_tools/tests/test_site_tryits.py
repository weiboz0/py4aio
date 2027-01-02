"""In-class Try-its of an aio book in the site bundle (plan aio-007 Phase D): their panels and items, their
cases, the markers, and what must never leave `lesson-solutions.ipynb`.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest
from conftest import ROOT
from site_fixture import stream, write_yaml
from test_site_cases import BOOK, UNIT, Book, valid
from tryit_fixture import ANSWER, CENTRE, HIDDEN, RANK, SPREAD, cell, tryit, write_cells

from aio_tools import case_runs, site_cases, site_outputs, site_runnable, tryits
from aio_tools import cases as cc
from aio_tools.site_export import AioExportError, AioSiteExporter
from tools.export.bundle import ExportError, export_book, tryit_panel_findings
from tools.export.normalise import answer_hash

pytestmark = pytest.mark.skipif(not (ROOT / "runner" / "packages.json").is_file(),
                                reason="this repository has no runner (py4aio)")

ENTRY_ID = "01-F1-alpha"
PART = "lessons/01-first.ipynb"


def code(name: str, source: str, output: str) -> dict:
    return {**cell(name, "code", source), "outputs": [stream(output)]}


class TryItBook(Book):
    """`test_site_cases.Book` with three Try-its: a function in the overview, and a program and a short
    answer in the session, whose code cells have stored outputs."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        super().__init__(tmp_path, monkeypatch)
        centre, rank, spread = (copy.deepcopy(one) for one in (CENTRE, RANK, SPREAD))
        self.entries = {"t-rank": {**rank["entry"], "concept": "alpha-idea"},
                        "t-centre": {**centre["entry"], "concept": "alpha-idea"},
                        "t-spread": {**spread["entry"], "concept": "beta-idea"}}
        self.lessons = {
            "lesson.ipynb": [
                cell("o0", "markdown", "# F1-alpha — Alpha Basics (Unit Overview)\n\n## Ranks\n\nOVERVIEW."),
                tryit("t-rank", "the best few", "Write `top(values, count)`: where the largest stand."),
                cell("t-rank-code", "code", rank["starter"])],
            PART: [
                cell("a0", "markdown", "# F1-alpha — Session 1: First Steps"),
                cell("a1", "markdown", "## Centring\n\nTake the mean away.", teaches=["alpha-idea"]),
                code("a2", "import numpy as np\n\nraw = np.array([1.0, 2.0])\nprint(raw.mean())", "FIRST\n"),
                tryit("t-centre", "centre the prices", "Set `centred`, and `width`, its range."),
                cell("t-centre-code", "code", centre["starter"]),
                cell("a3", "markdown", "## Spread\n\nThe range.", teaches=["beta-idea"]),
                code("a4", "low = raw.min()\nprint(low)", "SECOND\n"),
                tryit("t-spread", "a range by hand", "What is the range of 2, 9 and 4?"),
                cell("t-spread-answer", "markdown", ANSWER),
                code("a5", "print(raw.max())", "THIRD\n")]}
        self.solutions = [
            cell("s0", "markdown", "# F1-alpha — Lesson solutions"),
            cell("s7", "markdown", "#### Try it: the best few", tryit="t-rank"),
            cell("s8", "code", rank["solution"]),
            cell("s1", "markdown", "#### Try it: centre the prices", tryit="t-centre"),
            cell("s2", "code", centre["solution"]),
            cell("s3", "markdown", f"#### Try it: a range by hand\n\n{spread['heading']}", tryit="t-spread"),
            cell("s4", "code", spread["verify"], tags=["verify"])]

    def find(self, name: str) -> dict:
        return next(one for cells in (*self.lessons.values(), self.solutions) for one in cells
                    if one["id"] == name)

    def write(self) -> None:
        for part, cells in self.lessons.items():
            write_cells(self.unit / part, cells)
        write_cells(self.unit / "lesson-solutions.ipynb", self.solutions)
        super().write()

    def write_cases(self) -> None:
        write_yaml(self.unit / "cases.yaml", {"cases_version": 1, "unit": "F1-alpha", "items": self.items,
                                              "try-its": self.entries})

    def document(self) -> dict:
        self.write()
        self.made = self.exporter()
        return self.made.export().documents[f"entries/{ENTRY_ID}.json"]


@pytest.fixture
def book(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TryItBook:
    return TryItBook(tmp_path, monkeypatch)


# --- its cases ---------------------------------------------------------------------------------------------


def test_a_tryits_cases_read_its_own_cells_and_not_the_lesson(book: TryItBook) -> None:
    book.write()
    cased = book.exporter().cased
    assert set(cased) == {"F1-p03", "F1-p02", "t-rank", "t-centre"}
    centre = cased["t-centre"]
    assert centre.split.given == "import numpy as np\n\nprices = np.array([4.0, 7.0, 10.0])\n"
    assert "raw" not in json.dumps(centre.program()) and HIDDEN not in json.dumps(centre.program())
    assert centre.checklist() == []


# --- panels and items --------------------------------------------------------------------------------------


def key(part: str, name: str) -> str:
    return f"{BOOK}/{ENTRY_ID}/{part}/{name}"


KEYS = {"t-rank": key("lesson", "t-rank"), "t-centre": key("01-first", "t-centre"),
        "t-spread": key("01-first", "t-spread")}


def by_key(rows: list[dict]) -> dict[str, dict]:
    return {row["key"].rsplit("/", 1)[1]: row for row in rows}


def test_each_tryit_is_a_panel_where_it_stands_and_an_item_after_the_practice(book: TryItBook) -> None:
    document = book.document()
    overview, session = document["lesson"]["parts"]
    assert [block["key"].rsplit("/", 1)[1] for block in session["blocks"]] == [
        "a1", "a2", "t-centre#panel", "a3", "a4", "t-spread#panel", "a5"]
    assert overview["blocks"][-1]["key"] == KEYS["t-rank"] + "#panel"
    panels = by_key([*overview["blocks"], *session["blocks"]])
    assert panels["t-centre#panel"]["type"] == "tryit-panel"
    assert panels["t-centre#panel"]["code"] == CENTRE["starter"] and panels["t-spread#panel"]["code"] == ""
    assert panels["t-centre#panel"]["md"].startswith("#### Try it: centre the prices\n\nSet `centred`")
    assert panels["t-centre#panel"]["concepts"] == ["alpha-idea"]

    items = document["items"][-3:]
    assert [item["kind"] for item in document["items"][:-3]] == ["practice"] * 6
    assert [item["key"] for item in items] == list(KEYS.values())
    for number, item in enumerate(items, 1):
        assert valid(item), item["key"]
        assert (item["kind"], item["number"], item["answer_visibility"]) == ("try-it", number, "none")
        panel = panels[item["key"].rsplit("/", 1)[1] + "#panel"]
        assert item["block"] == panel["key"] and item["starter"] == panel["code"]
        assert item["title"] == item["label"] == panel["md"].split("\n")[0].removeprefix("#### ")
        assert item["statement_md"] == panel["md"].partition("\n")[2].strip()
        assert not {"set", "type", "difficulty", "answer_md"} & set(item)
    assert items[0]["concepts"] == ["alpha-idea"] and items[2]["concepts"] == ["beta-idea"]
    assert tryit_panel_findings(ENTRY_ID, document) == []


def test_a_program_has_its_cases_and_a_short_answer_its_hash(book: TryItBook) -> None:
    items = by_key(book.document()["items"])
    centre, rank, spread = items["t-centre"], items["t-rank"], items["t-spread"]
    assert centre["check"] == rank["check"] == {"kind": "program-cases", "turtle": False, "confirmed": False}
    assert centre["runnable"] and centre["packages"] == ["numpy"] and centre["cwd"] == f"{UNIT}/lessons"
    assert rank["cwd"] == UNIT and len(centre["cases"]) == len(rank["cases"]) == 10
    assert "also_check" not in centre and centre["completion"] == "cases+checklist"
    assert spread["check"] == {
        "kind": "answer", "hash": answer_hash(KEYS["t-spread"], "7", case="insensitive"),
        "answer_format": {"case": "insensitive", "hint": "A whole number"}, "turtle": False, "confirmed": False}
    assert spread["runnable"] is False and "needs" not in spread
    report = book.made.report
    assert report["tryits"] == {KEYS["t-rank"]: "program-cases", KEYS["t-centre"]: "program-cases",
                                KEYS["t-spread"]: "answer"}
    assert report["classification"]["total"] == 6 + 2  # the practice and the mock test, as before
    assert report["cases"] == {"items": 4, "cases": 11 + 1 + 20}


def test_a_tryit_has_nothing_to_tick_whatever_words_its_statement_has(book: TryItBook) -> None:
    """A practice item with a rule gets the line `RULES_LINE`; a Try-it's rules are its cases and its bans."""
    book.find("t-centre")["source"] += " Do not round. You may not use a loop."
    book.entries["t-centre"]["forbid"] = [{"banned": ["for", "while"], "scope": "editor"}]
    centre = by_key(book.document()["items"])["t-centre"]
    assert centre["program"]["bans"] and "also_check" not in centre


@pytest.mark.parametrize(("written", "typed"), [
    ("(90, 5)", "(90,5)"), ("(90,5)", "(90, 5)"), ("((5, 9), (5, 2))", "((5,9),(5, 2))"),
    ("((5,9),(5,2))", "((5, 9), (5, 2))"), ("[1, 2]", "[1,2]")])
def test_either_way_to_write_a_tuple_is_the_same_answer(written: str, typed: str) -> None:
    """Whichever way the author wrote it (cases-check asks for one of them)."""
    given = tryits.site_format(written, {"case": "insensitive", "hint": "A shape"})
    rule = {"case": given["case"], "aliases": given["aliases"]}
    assert answer_hash("k", written, **rule) == answer_hash("k", typed, **rule)
    assert answer_hash("k", written, **rule) != answer_hash("k", typed.replace("5", "6").replace("2", "6"), **rule)
    assert "aliases" not in tryits.site_format("7", {"case": "insensitive", "hint": "A number"})


def test_the_spaces_in_a_tuple_do_not_count(book: TryItBook) -> None:
    book.find("s3")["source"] = f"#### Try it: a range by hand\n\nCount {HIDDEN}.\n\n**Answer:** `(90, 5)`"
    book.find("s4")["source"] = "import numpy as np\ntable = np.ones(450).reshape(90, -1)\nassert str(table.shape) == '(90, 5)'"
    check = by_key(book.document()["items"])["t-spread"]["check"]
    assert check["answer_format"]["aliases"] == {", ": ","}
    given = {"case": "insensitive", "aliases": {", ": ","}}
    assert check["hash"] == answer_hash(KEYS["t-spread"], "(90,5)", **given)
    assert check["hash"] != answer_hash(KEYS["t-spread"], "(5, 90)", **given)


def test_a_tryits_hashes_are_those_of_the_same_program_as_an_item(book: TryItBook) -> None:
    items = by_key(book.document()["items"])
    entry = book.entries["t-centre"]
    given = book.exporter().cased["t-centre"]
    alone = site_cases.Cased("t-centre", "", given.row, {"sets": entry["sets"]},
                             book.unit / "practice/p03.ipynb", book.unit / "practice/p03_solution.ipynb",
                             book.repo / BOOK, given.cells)
    assert site_cases.digests([(alone, KEYS["t-centre"])], 0)["t-centre"] == [
        case["hash"] for case in items["t-centre"]["cases"]]


def test_the_lesson_around_a_tryit_keeps_its_outputs_and_its_session(book: TryItBook, monkeypatch) -> None:
    """A starter has no output, is no block, and is in no prelude; what it imports is not the lesson's."""
    book.find("t-centre-code")["source"] = CENTRE["starter"].replace(
        "import numpy as np\n", "import numpy as np\nimport pandas as pd\n")
    book.write()
    monkeypatch.setattr(site_outputs, "notebook_outputs", lambda _repo, _book, path: (
        pytest.fail("its outputs are stored") if path.name == "01-first.ipynb"
        else [[] for one in json.loads(path.read_text())["cells"] if one["cell_type"] == "code"]))
    document = book.exporter().export().documents[f"entries/{ENTRY_ID}.json"]
    blocks = by_key(document["lesson"]["parts"][1]["blocks"])
    assert [blocks[name]["output"].strip() for name in ("a2", "a4", "a5")] == ["FIRST", "SECOND", "THIRD"]
    assert [blocks[name]["packages"] for name in ("a2", "a4", "a5")] == [["numpy"]] * 3
    assert [one.rsplit("/", 1)[1] for one in blocks["a5"]["prelude"]] == ["a2", "a4"]
    assert "runnable" not in blocks["t-centre#panel"]


def test_the_ledger_has_two_keys_for_a_tryit(book: TryItBook) -> None:
    book.write()
    keys = book.exporter().export().keys
    for name in KEYS.values():
        assert keys.count(name) == keys.count(name + "#panel") == 1
    assert not [one for one in keys if one.endswith(("-code", "-answer"))] and len(keys) == len(set(keys))


def test_a_marker_goes_to_the_first_block_of_its_cell(book: TryItBook) -> None:
    book.find("a1")["source"] += "\n\n<details><summary>Why</summary>\n\nBecause.\n\n</details>"
    blocks = book.document()["lesson"]["parts"][1]["blocks"]
    assert {block["key"].rsplit("/", 1)[1]: block["teaches"] for block in blocks if "teaches" in block} == {
        "a1": ["alpha-idea"], "a3": ["beta-idea"]}


# --- what stops the export ---------------------------------------------------------------------------------


def change(book: TryItBook, name: str) -> None:
    if name == "no solution":
        book.solutions = [one for one in book.solutions if one["id"] not in ("s1", "s2")]
    elif name == "no entry":
        del book.entries["t-centre"]
    elif name == "package":
        book.find("s2")["source"] += "\nimport torch"
    elif name == "no answer":
        book.find("s3")["source"] = f"#### Try it: a range by hand\n\n{HIDDEN}"
    elif name == "wrong kind":
        book.entries["t-spread"], book.entries["t-centre"] = book.entries["t-centre"], book.entries["t-spread"]
    elif name == "in the answers":
        book.lessons[PART].insert(3, cell("a9", "markdown", "## Checkpoint answers\n\nSeven."))
    elif name == "unknown concept":
        book.entries["t-spread"]["concept"] = "gamma"
    elif name == "unknown marker":
        book.find("a1")["metadata"]["teaches"] = ["gamma"]
    elif name == "marker on nothing":
        book.find("a1")["source"] = "<!-- nothing -->"


@pytest.mark.parametrize(("name", "said"), [
    ("no solution", "t-centre"), ("no entry", "t-centre"), ("no answer", "t-spread"),
    ("wrong kind", "Try-it t-"), ("in the answers", "t-centre"), ("unknown concept", "gamma"),
    ("package", "t-centre"), ("unknown marker", "gamma"), ("marker on nothing", "a1")])
def test_a_tryit_that_is_not_right_stops_the_export(book: TryItBook, name: str, said: str) -> None:
    change(book, name)
    with pytest.raises(AioExportError) as raised:
        book.document()
    assert said in str(raised.value) and HIDDEN not in str(raised.value)


def test_a_tryit_in_the_review_stops_the_export(book: TryItBook) -> None:
    write_cells(book.unit / "review.ipynb", [
        cell("r0", "markdown", "# F1-alpha — Unit Review"), tryit("r1", "again", "Once more."),
        cell("r2", "markdown", ANSWER)])
    with pytest.raises(AioExportError, match="review.ipynb.*only in a lesson"):
        book.document()


def test_a_program_needs_the_books_flag(book: TryItBook) -> None:
    book.flag = False
    with pytest.raises(AioExportError, match="t-rank.*test_cases"):
        book.document()


@pytest.mark.parametrize("why", ["failed", "stale"])
def test_a_program_that_does_not_run_in_the_browser_is_a_finding(book: TryItBook, why: str) -> None:
    if why == "failed":
        book.failing["01-first"] = "failed"
    book.write()
    if why == "stale":
        rows = json.loads(site_runnable.RUNS.read_text())
        rows["rows"][KEYS["t-centre"]]["digest"] = "0"
        site_runnable.RUNS.write_text(json.dumps(rows))
    made = book.exporter()
    items = by_key(made.export().documents[f"entries/{ENTRY_ID}.json"]["items"])
    assert items["t-centre"]["check"]["kind"] == "self-check" and valid(items["t-centre"])
    found = [line for line in made.report["browser_runs"] if "t-centre" in line]
    assert found and all(line.startswith("FAIL: ") for line in found)
    assert "FAIL: t-centre: this Try-it does not run in the browser" in found


def test_a_program_needs_the_browser_run_of_its_cases(book: TryItBook) -> None:
    book.document()
    asked = [line for line in book.made.report["browser_runs"] if "its test cases" in line]
    assert {line.split(":")[1].strip() for line in asked} >= {KEYS["t-rank"], KEYS["t-centre"]}
    assert not [line for line in asked if "t-spread" in line]


@pytest.mark.parametrize("break_", ["no item", "no panel", "two items", "wrong block"])
def test_a_panel_and_its_item_match_across_the_parts(book: TryItBook, break_: str) -> None:
    document = book.document()
    items = document["items"]
    if break_ == "no item":
        items.pop()
    elif break_ == "no panel":
        document["lesson"]["parts"][0]["blocks"].pop()
    elif break_ == "two items":
        items.append(copy.deepcopy(items[-1]))
    else:
        items[-1]["block"] = items[-2]["block"]
    assert tryit_panel_findings(ENTRY_ID, document)


def test_the_export_asks_for_the_match(book: TryItBook, monkeypatch) -> None:
    book.write()
    real = AioSiteExporter.unit_entry

    def lost(self, unit):
        entry_id, entry = real(self, unit)
        entry["items"].pop()
        return entry_id, entry

    monkeypatch.setattr(AioSiteExporter, "unit_entry", lost)
    with pytest.raises(AioExportError, match="t-spread#panel.*0 Try-it items"):
        book.exporter().export()


def test_a_tryit_has_no_set(book: TryItBook) -> None:
    item = by_key(book.document()["items"])["t-centre"]
    assert valid(item)
    for wrong in ({"set": "A"}, {"type": "drill"}, {"difficulty": "core"}, {"answer_visibility": "after-attempt"}):
        assert not valid(item | wrong), wrong
    assert not valid({name: value for name, value in item.items() if name != "block"})


# --- what must not leave the solutions ---------------------------------------------------------------------


def test_nothing_of_a_solution_is_in_the_bundle(book: TryItBook) -> None:
    """Every hidden source of a Try-it holds the sentinel: the program, the reasoning, the verify cell."""
    assert all(HIDDEN in json.dumps(book.find(name)) for name in ("s2", "s3", "s4", "s8"))
    book.write()
    out = book.tmp / "bundle"
    result = export_book(book.repo, BOOK, out)
    texts = [path.read_text(errors="replace") for path in out.rglob("*") if path.is_file()]
    assert texts and not [text for text in [*texts, json.dumps(result.report)] if HIDDEN in text]


def test_case_data_that_shows_the_solution_stops_the_export(book: TryItBook) -> None:
    book.entries["t-centre"]["answers"][0]["observe"] = "centred + 0 * prices.mean()"
    with pytest.raises(AioExportError) as raised:
        book.document()
    assert raised.value.findings == ["FAIL: F1-alpha: Try-it t-centre is not well formed: run cases-check"]
    reason = "REASONTEXT: the title says so"
    book.entries["t-centre"]["discloses"] = {"expression `prices.mean()`": reason}
    assert "REASONTEXT" not in json.dumps(book.document())


@pytest.mark.parametrize("answer", ["7", "(90, 5)"])
@pytest.mark.parametrize("where", ["statement_md", "title", "starter", "md", "code", "hint"])
def test_a_short_answer_in_its_own_item_or_panel_is_a_leak(book: TryItBook, monkeypatch, answer: str,
                                                           where: str) -> None:
    book.find("s3")["source"] = f"#### Try it: a range by hand\n\nCount {HIDDEN}.\n\n**Answer:** `{answer}`"
    book.find("s4")["source"] = f"value = {answer}\nprobe = abs(1)\nassert str(value) == {answer!r}"
    monkeypatch.setattr("aio_tools.tryits.verify_errors", lambda *_args: [])
    book.write()
    assert book.exporter().export()
    real = AioSiteExporter.unit_entry

    def planted(self, unit):
        entry_id, entry = real(self, unit)
        item = entry["items"][-1]
        panel = entry["lesson"]["parts"][1]["blocks"][5]
        assert panel["key"] == item["block"]
        row = panel if where in ("md", "code") else item["check"]["answer_format"] if where == "hint" else item
        row[where] = f"{row[where]} It is {answer.replace(' ', '')}."
        return entry_id, entry

    monkeypatch.setattr(AioSiteExporter, "unit_entry", planted)
    with pytest.raises(AioExportError) as raised:
        book.exporter().export()
    leaks = [line for line in raised.value.findings if "worked answer" in line]
    assert leaks and all("t-spread" in line and answer not in line for line in leaks)


def test_a_number_that_the_statement_gives_is_no_leak(book: TryItBook) -> None:
    book.find("t-spread")["source"] = "#### Try it: a range by hand\n\nWhat is the range of 2, 9, 4 and 7?"
    with pytest.raises(AioExportError, match="t-spread is not well formed"):
        book.document()
    book.entries["t-spread"]["discloses"] = {tryits.STATEMENT_HOLDS: "REASONTEXT: 7 is one of the data"}
    assert "REASONTEXT" not in json.dumps(book.document())


@pytest.mark.parametrize(("where", "text"), [("hint", "Enter 7"), ("title", "a range of 7")])
def test_a_hint_or_title_with_the_answer_stops_the_export_by_itself(book: TryItBook, monkeypatch, where: str,
                                                                    text: str) -> None:
    """The exporter's own look at what ships, were cases-check's rule not there."""
    if where == "hint":
        book.entries["t-spread"]["answer_format"]["hint"] = text
    else:
        for name in ("t-spread", "s3"):
            book.find(name)["source"] = book.find(name)["source"].replace("a range by hand", text)
    monkeypatch.setattr(tryits, "static_errors", lambda _tryit: [])
    with pytest.raises(AioExportError) as raised:
        book.document()
    assert any("t-spread: leak" in line for line in raised.value.findings)


def test_the_line_of_a_worked_answer_is_hidden_anywhere_in_the_book(book: TryItBook) -> None:
    book.write()
    made = book.exporter().export()
    document = json.dumps({"entry": {"md": "So:\n\n**Answer:** `7`"}}).encode()
    with pytest.raises(AioExportError, match="lesson-solutions.ipynb"):
        made.guard.check({"entries/x.json": document})


def test_a_solution_that_fails_says_nothing_of_itself(book: TryItBook) -> None:
    book.find("s2")["source"] += f"\nraise ValueError('{HIDDEN}')"
    book.write()
    with pytest.raises(ExportError) as raised:
        export_book(book.repo, BOOK, book.tmp / "bundle")
    assert "t-centre" in str(raised.value) and HIDDEN not in str(raised.value)


# --- the browser runs --------------------------------------------------------------------------------------


def test_the_two_runtime_run_has_the_tryits(book: TryItBook) -> None:
    book.write()
    for folder, name, rows in (
            (cc.INDEPENDENT, "SOLUTIONS", [("a tester", ("centred = prices - np.mean(prices)\n"
                                                        "width = float(np.ptp(centred))\n"))]),
            (cc.MISTAKES, "MISTAKES", [("not centred", " - prices.mean()", " - prices.min()")])):
        path = book.tmp / "tests" / folder / "F1_alpha.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name} = {{'t-centre': {rows!r}}}\n")
    out = book.tmp / "jobs.json"
    _items, _programs, errors = case_runs.write_jobs(
        book.repo, BOOK, out, jobs=1, tests=book.tmp / "tests", runs=site_runnable.RUNS)
    assert errors == []
    items = {item["key"]: item for item in json.loads(out.read_text())["items"]}
    assert {KEYS["t-rank"] + "#cases", KEYS["t-centre"] + "#cases"} <= set(items)
    centre = items[KEYS["t-centre"] + "#cases"]
    assert centre["cwd"] == f"{UNIT}/lessons" and items[KEYS["t-rank"] + "#cases"]["cwd"] == UNIT
    names = [program["name"] for program in centre["programs"]]
    assert "independent 1: a tester" in names and "mistake 1: not centred" in names


def test_plain_python_hands_in_no_numpy_number(book: TryItBook) -> None:
    """Without packages nothing can be a number of NumPy's, so that change is tried only where one can."""
    book.find("t-centre-code")["source"] = "price = 4.0\n\n# YOUR CODE HERE\ndouble = ..."
    book.find("s2")["source"] = "price = 4.0\n\ndouble = price * 2"
    book.entries["t-centre"] |= {
        "answers": [{"what": "double", "place": "part", "observe": "double", "under": "substituted"}],
        "sets": [{"price": f"{one}.5"} for one in range(1, 11)]}
    book.write()
    out = book.tmp / "jobs.json"
    _items, _programs, errors = case_runs.write_jobs(
        book.repo, BOOK, out, jobs=1, tests=book.tmp / "tests", runs=site_runnable.RUNS)
    assert errors == []
    tried = {item["key"]: {one["name"] for one in item["programs"]} for item in json.loads(out.read_text())["items"]}
    assert "numbers" not in tried[KEYS["t-centre"] + "#cases"] and "numbers" in tried[KEYS["t-rank"] + "#cases"]
