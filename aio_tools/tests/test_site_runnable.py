"""What of an aio book runs in the browser (plan aio-005 Phase D): the rule, clause by clause, the
browser runs, the hash-only opener of solutions, and the export's maths, links and checklists.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import traceback
from pathlib import Path

import pytest
import yaml
from conftest import ROOT
from site_fixture import empty_outputs, site_book, write_notebook, write_yaml

from aio_tools import site_outputs, site_runnable
from aio_tools.site_export import (
    AioExportError,
    AioSiteExporter,
    LeakGuard,
    dollar_math,
    requirements,
    whole_program,
)
from aio_tools.site_runnable import Runnable, shipping_inventory
from tools.export.bundle import ExportError, export_book
from tools.export.check import _compute

pytestmark = pytest.mark.skipif(not (ROOT / "runner" / "packages.json").is_file(),
                                reason="this repository has no runner (py4aio)")

BOOK = "aio-ml"
UNIT = "units/01-F1-alpha"
LESSON = f"{UNIT}/lessons/01-first.ipynb"


def runner_files(repo: Path) -> None:
    """The runner's package list and pin, and a git index: what decides which code runs."""
    (repo / "runner").mkdir(exist_ok=True)
    for name in ("packages.json", "package.json"):
        shutil.copy(ROOT / "runner" / name, repo / "runner" / name)
    for command in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", "-C", str(repo), *command], check=True)


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    repo = site_book(tmp_path)
    unit = repo / BOOK / UNIT
    (unit / "data").mkdir()
    (unit / "data" / "rows.csv").write_text("a\n1\n", encoding="utf-8")
    (unit / "data" / "local.csv").write_text("SECRETROW\n", encoding="utf-8")
    write_yaml(repo / BOOK / "curriculum" / "parity-audit.yaml",
               {"parity_audit_version": 1, "book": BOOK,
                "shipping_inventory": [f"{UNIT}/data/rows.csv"], "shipping_excluded": [],
                "units": [{"unit": "F1-alpha"}]})
    runner_files(repo)
    monkeypatch.setattr(site_runnable, "RUNS", tmp_path / "runs.json")
    return repo


def lesson(repo: Path, *sources: str) -> None:
    write_notebook(repo / BOOK / LESSON, "s1", [
        ("markdown", "# F1-alpha — Session 1: First Steps\n\nText."),
        *[("code", source) for source in sources]])


def item(repo: Path, name: str, statement: list[str], solution: list[str]) -> None:
    folder = repo / BOOK / UNIT / "practice"
    write_notebook(folder / f"{name}.ipynb", name, [
        ("markdown", f"# F1-alpha — Practice {name}\n\n**Task.** Work it out."),
        *[("code", source) for source in statement]])
    write_notebook(folder / f"{name}_solution.ipynb", f"{name}s", [("code", s) for s in solution])


def exporter(repo: Path) -> AioSiteExporter:
    return AioSiteExporter(repo, BOOK, site_runnable.RUNS)


def verify(repo: Path, failing: dict[str, str] | None = None) -> None:
    """Write the rows a browser run would: every candidate `ok`, or `failing`'s result."""
    parts, items = exporter(repo).browser_jobs()
    jobs = [job for part in parts for job in part.blocks] + [row[0] for row in items]
    rows = {job.key: {"digest": job.digest, "result": (failing or {}).get(job.key, "ok")}
            for job in jobs}
    site_runnable.RUNS.write_text(json.dumps({"rows": rows}), encoding="utf-8")


def unit_entry(repo: Path) -> tuple[AioSiteExporter, dict]:
    made = exporter(repo)
    export = made.export()
    return made, export.documents["entries/01-F1-alpha.json"]


def part_blocks(entry: dict) -> list[dict]:
    return [block for block in entry["lesson"]["parts"][1]["blocks"] if block["type"] == "code"]


# --- the rule -----------------------------------------------------------------------------------


def test_a_block_takes_the_packages_up_to_it_and_replays_the_blocks_before_it(repo):
    lesson(repo, "import numpy as np\nx = np.ones(2)", "import pandas as pd", "print(x)")
    verify(repo)
    _made, entry = unit_entry(repo)
    one, two, three = part_blocks(entry)
    assert [b["runnable"] for b in (one, two, three)] == [True, True, True]
    assert (one["packages"], three["packages"]) == (["numpy"], ["numpy", "pandas"])
    assert (one["prelude"], one["needs_prelude"]) == ([], False)
    assert (three["prelude"], three["needs_prelude"]) == ([one["key"], two["key"]], True)
    part = entry["lesson"]["parts"][1]
    assert (part["cwd"], part["session"]) == (f"{UNIT}/lessons", "01-F1-alpha-p2")
    assert entry["packages"] == ["numpy", "pandas"]
    assert "needs" not in one


@pytest.mark.parametrize(("bad", "needs"), [
    ("import torch", ["torch"]),
    ("from torchvision import models\nimport seaborn as sns", ["seaborn", "torchvision"]),
    ("import subprocess\nsubprocess.run(['ls'])", None),
    ("open('../data/local.csv').read()", None),
    ("open('/etc/hostname').read()", None),
])
def test_each_clause_stops_the_block_and_all_after_it(repo, bad, needs):
    lesson(repo, "x = 1", bad, "print(x)")
    verify(repo)
    _made, entry = unit_entry(repo)
    one, two, three = part_blocks(entry)
    assert [b["runnable"] for b in (one, two, three)] == [True, False, False]
    assert two.get("needs") == three.get("needs") == needs
    for block in (two, three):
        assert (block["prelude"], block["files"]) == ([], []) and "packages" not in block


def test_a_block_that_reads_a_shipped_file_runs_and_mounts_the_units_inventory(repo):
    lesson(repo, "import pandas as pd\npd.read_csv('../data/rows.csv')")
    verify(repo)
    made, entry = unit_entry(repo)
    block = part_blocks(entry)[0]
    path = "files/01-F1-alpha/data/rows.csv"
    assert block["runnable"] and block["files"] == [path] and path in entry["files"]
    assert made.files[path] == b"a\n1\n"
    assert not any("local.csv" in name for name in made.files)


def test_a_block_that_looks_for_the_books_root_finds_the_shipped_file(repo):
    find = ("from pathlib import Path\nhere = Path.cwd().resolve()\n"
            "root = next(p for p in [here, *here.parents] if (p / 'syllabus.md').is_file())\n"
            "print(open(root / 'units' / '01-F1-alpha' / 'data' / '{name}').read())")
    lesson(repo, find.replace("{name}", "rows.csv"), find.replace("{name}", "local.csv"))
    verify(repo)
    _made, entry = unit_entry(repo)
    assert [b["runnable"] for b in part_blocks(entry)] == [True, False]


def test_the_review_and_mock_tests_stay_read_only(repo):
    write_notebook(repo / BOOK / UNIT / "review.ipynb", "rv", [
        ("markdown", "# F1-alpha — Unit Review\n\nText"), ("code", "print(1)")])
    verify(repo)
    made = exporter(repo).export()
    review = made.documents["entries/01-F1-alpha.json"]["review"]
    assert [b["runnable"] for b in review["blocks"] if b["type"] == "code"] == [False]
    assert all(not i["runnable"] and "needs" not in i
               for i in made.documents["entries/r1-001.json"]["items"])


def test_an_item_runs_only_when_its_solution_does_and_starts_with_its_whole_program(repo):
    item(repo, "p03", ["import numpy as np\nx = np.ones(3)", "# YOUR CODE HERE"], ["import numpy as np"])
    verify(repo)
    _made, entry = unit_entry(repo)
    found = next(i for i in entry["items"] if i["label"] == "F1-p03")
    assert (found["runnable"], found["packages"], found["cwd"]) == (True, ["numpy"], f"{UNIT}/practice")
    assert found["starter"] == "import numpy as np\nx = np.ones(3)\n\n\n# YOUR CODE HERE\n"
    assert found["files"] == ["files/01-F1-alpha/data/rows.csv"]
    assert found["check"]["kind"] == "self-check"
    # The solution needs torch, the statement does not say so: the page gets no reason.
    item(repo, "p03", ["x = 1", "# YOUR CODE HERE"], ["import torch"])
    verify(repo)
    _made, entry = unit_entry(repo)
    found = next(i for i in entry["items"] if i["label"] == "F1-p03")
    assert (found["runnable"], found["needs"]) == (False, []) and "packages" not in found
    # The statement itself needs it: that may be said.
    item(repo, "p03", ["import torch", "# YOUR CODE HERE"], ["import torch"])
    verify(repo)
    _made, entry = unit_entry(repo)
    assert next(i for i in entry["items"] if i["label"] == "F1-p03")["needs"] == ["torch"]


def test_multiple_choice_has_no_program(repo):
    verify(repo)
    _made, entry = unit_entry(repo)
    for label in ("F1-p01", "F1-p04", "F1-p05"):
        found = next(i for i in entry["items"] if i["label"] == label)
        assert found["runnable"] is False and "needs" not in found


# --- browser runs -------------------------------------------------------------------------------


def test_only_a_current_ok_row_is_runnable_and_site_check_names_the_rest(repo, tmp_path):
    lesson(repo, "x = 1", "y = 2", "print(x)")
    _made, entry = unit_entry(repo)
    assert not any(b["runnable"] for b in part_blocks(entry))
    findings = _compute(repo, BOOK, tmp_path / "check")
    assert any(re.search(r"FAIL: aio-ml/01-F1-alpha/01-first/s1-1: no row in", f) for f in findings)

    keys = [b["key"] for b in part_blocks(entry)]
    verify(repo, failing={keys[1]: "TypeError"})
    made, entry = unit_entry(repo)
    assert [b["runnable"] for b in part_blocks(entry)] == [True, False, True]
    # The page leaves a failing block out of the replay.
    assert part_blocks(entry)[2]["prelude"] == [keys[0]]
    assert made.report["browser_runs"] == []

    # An earlier block changes: it and all after it are stale.
    lesson(repo, "x = 1", "y = 3", "print(x)")
    made, entry = unit_entry(repo)
    assert [b["runnable"] for b in part_blocks(entry)] == [True, False, False]
    assert sum("a stale row" in f for f in made.report["browser_runs"]) == 2

    lesson(repo, "import torch")
    made, _entry = unit_entry(repo)
    assert sum("for nothing that could run" in f for f in made.report["browser_runs"]) == 3


def test_the_digest_covers_code_packages_files_and_folder(repo):
    runnable = Runnable(repo, repo / BOOK)
    names = [f"{UNIT}/data/rows.csv"]
    base = runnable.digest(["a"], ["numpy"], names, "units/x")
    assert base == runnable.digest(["a"], ["numpy"], names, "units/x")
    others = [runnable.digest(["b"], ["numpy"], names, "units/x"),
              runnable.digest(["a"], [], names, "units/x"),
              runnable.digest(["a"], ["numpy"], [], "units/x"),
              runnable.digest(["a"], ["numpy"], names, "units/y")]
    (repo / BOOK / names[0]).write_text("a\n2\n", encoding="utf-8")
    others.append(runnable.digest(["a"], ["numpy"], names, "units/x"))
    assert len({base, *others}) == 6


def test_the_job_file_with_solutions_stays_in_build(capsys):
    with pytest.raises(SystemExit):
        site_runnable.main(["jobs", "--book", BOOK, "--out", "/elsewhere/x.jobs.json"])
    assert "write it under the book's build/" in capsys.readouterr().err


# --- the opener of unselected solutions -----------------------------------------------------------

SENTINELS = {
    "import": "import zq9package\nx = 1",
    "path": "x = open('zq9folder/zq9file.csv').read()",
    "syntax": "zq9name = = 1",
    "comment": "# zq9comment explains it\nx = 1",
    "launch": "import subprocess\nsubprocess.run(['zq9command'])",
}


def _everything_an_error_says(error: BaseException) -> str:
    text = "".join(traceback.format_exception(error))
    while error is not None:
        text += repr(error) + str(getattr(error, "findings", ""))
        error = error.__cause__ or error.__context__
    return text


@pytest.mark.parametrize("set_", ["B", "C"])
@pytest.mark.parametrize("kind", list(SENTINELS))
def test_nothing_of_a_hidden_solution_leaves_the_opener(repo, tmp_path, set_, kind, capsys, caplog):
    manifest = repo / BOOK / UNIT / "manifest.yaml"
    data = yaml.safe_load(manifest.read_text())
    data["practice"][2]["set"] = set_
    write_yaml(manifest, data)
    item(repo, "p03", ["x = 0", "# YOUR CODE HERE"], [SENTINELS[kind]])
    out = tmp_path / "bundle"
    if kind == "syntax":
        with pytest.raises(ExportError) as raised:
            export_book(repo, BOOK, out)
        assert raised.value.findings == ["FAIL: F1-p03: solution not classifiable"]
        assert "zq9" not in _everything_an_error_says(raised.value)
    else:
        verify(repo)
        result = export_book(repo, BOOK, out)
        shipped = [p for p in out.rglob("*") if p.is_file()]
        assert shipped
        for path in shipped:
            assert b"zq9" not in path.read_bytes(), path
        assert "zq9" not in json.dumps(result.report)
        assert "zq9" not in site_runnable.RUNS.read_text()
        assert "zq9" not in "".join(_compute(repo, BOOK, tmp_path / "check"))
    said = capsys.readouterr()
    assert "zq9" not in said.out + said.err + caplog.text


def test_solution_facts_returns_two_facts(repo):
    made = exporter(repo)
    rows = {row["id"]: row for row in made.publisher.practices("F1-alpha")}
    item(repo, "p03", ["x = 0"], ["import numpy"])
    assert made.solution_facts(rows["F1-p03"], "F1-alpha") == {"runnable": False, "packages": []}
    verify(repo)
    assert exporter(repo).solution_facts(rows["F1-p03"], "F1-alpha") == {
        "runnable": True, "packages": ["numpy"]}
    gone = {**rows["F1-p03"], "solution_path": "practice/zq9.ipynb"}
    with pytest.raises(AioExportError) as raised:
        exporter(repo).solution_facts(gone, "F1-alpha")
    assert raised.value.__context__ is None and "zq9" not in _everything_an_error_says(raised.value)


def test_the_job_writer_says_nothing_of_a_solution_it_cannot_read(repo):
    item(repo, "p03", ["x = 0"], ["import numpy"])
    made = exporter(repo)

    def spoilt(*_args):
        raise SyntaxError("zq9name = = 1")

    made.runnable.item_job = spoilt
    with pytest.raises(AioExportError) as raised:
        made.browser_jobs()
    assert "solution not classifiable" in raised.value.findings[0]
    assert "zq9" not in _everything_an_error_says(raised.value)


def test_only_the_opener_and_the_guard_read_an_unselected_solution(repo, monkeypatch):
    opened: list[str] = []
    real = Path.read_text

    def spy(self, *args, **kwargs):
        if Path(self).name in ("p03_solution.ipynb", "p04_solution.ipynb"):
            opened.append("".join(frame.name + "\n" for frame in traceback.extract_stack()))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", spy)
    exporter(repo).export()
    assert opened and all("solution_facts\n" in stack or "_hide_sources\n" in stack for stack in opened)


def test_a_repository_without_the_runner_exports_everything_read_only(repo):
    (repo / "runner" / "packages.json").unlink()
    made, entry = unit_entry(repo)
    assert not any(b.get("runnable") for part in entry["lesson"]["parts"] for b in part["blocks"])
    assert made.report["browser_runs"] == [] and "packages" not in entry


# --- maths --------------------------------------------------------------------------------------


@pytest.mark.parametrize(("source", "shown"), [
    (r"a \(x + 1\) b", "a $x + 1$ b"),
    (r"\( x \), then \(y\).", "$x$, then $y$."),
    ("\\[\nx = \\frac{1}{2}\n\\]", "$$x = \\frac{1}{2}$$"),
    (r"\[\begin{aligned} a &= b \\[2pt] c &= d \end{aligned}\]",
     r"$$\begin{aligned} a &= b \\[2pt] c &= d \end{aligned}$$"),
    (r"$$\begin{pmatrix} 1 \\[2pt] 2 \end{pmatrix}$$", r"$$\begin{pmatrix} 1 \\[2pt] 2 \end{pmatrix}$$"),
    (r"`\(x\)` and ``a ` \[b\]``", r"`\(x\)` and ``a ` \[b\]``"),
    ("```python\nre.compile(r'\\(x\\)')\n```\n\n\\(y\\)", "```python\nre.compile(r'\\(x\\)')\n```\n\n$y$"),
    ("~~~\n\\(x\\)\n```\n\\(y\\)\n~~~\n\\(z\\)", "~~~\n\\(x\\)\n```\n\\(y\\)\n~~~\n$z$"),
    (r"\(f(x) = \{1\}\)", r"$f(x) = \{1\}$"),
    (r"costs $6 and \(x\)", "costs $6 and $x$"),
    (r"a lone \( here", r"a lone \( here"),
    ("open \\(x\n\nnext\\)", "open \\(x\n\nnext\\)"),
    (r"$\text{\(x\)}$", r"$\text{\(x\)}$"),
    (r"- one \(a\)" + "\n" + r"- two \[b\]", "- one $a$\n- two $$b$$"),
])
def test_dollar_math(source, shown):
    assert dollar_math(source) == shown
    assert dollar_math(shown) == shown


def test_the_guard_compares_maths_as_it_ships():
    guard = LeakGuard("b")
    guard.hide("solution", r"The secret trick is to set \(\lambda\) to exactly four")
    leaked = {"entries/x.json": json.dumps(
        {"statement_md": r"The secret trick is to set $\lambda$ to exactly four"}).encode()}
    with pytest.raises(AioExportError, match="leak"):
        guard.check(leaked)


# --- statements and links ------------------------------------------------------------------------


def test_whole_program_keeps_every_code_cell_in_order():
    cells = [{"cell_type": "code", "source": "a = 1\n"}, {"cell_type": "markdown", "source": "x"},
             {"cell_type": "code", "source": "  \n"}, {"cell_type": "code", "source": "b = ..."}]
    assert whole_program(cells) == "a = 1\n\n\nb = ...\n"


def test_links_within_the_book_and_the_provenance_paragraph(repo):
    unit = repo / BOOK / UNIT
    write_notebook(unit / "lessons" / "02-second.ipynb", "s2", [("markdown", "# Second\n\nText")])
    write_notebook(unit / "lesson.ipynb", "ov", [("markdown", (
        "# F1-alpha — Alpha Basics\n\n**Program layer:** Round 2 extension  \n"
        "**Compute:** `cpu`  \n"
        "**Remediation:** review [aio-ml:F1](../../../aio-ml/units/01-F1-alpha/lesson.ipynb).\n\n"
        "See [two](./lessons/02-second.ipynb), [review](./review.ipynb), [p](practice/p01.ipynb), "
        "[top](lesson.ipynb) and [gone](./lessons/09-none.ipynb)."))])
    _made, entry = unit_entry(repo)
    text = "\n\n".join(b["md"] for b in entry["lesson"]["parts"][0]["blocks"])
    assert text == ("**Before you start:** review [aio-ml:F1](/aio-ml/01-F1-alpha/).\n\n"
                    "See [two](/aio-ml/01-F1-alpha/#part-3), [review](/aio-ml/01-F1-alpha/review/), "
                    "[p](/aio-ml/01-F1-alpha/practice/), [top](/aio-ml/01-F1-alpha/) and gone.")


@pytest.mark.parametrize(("task", "route", "expected"), [
    ("Train it. Part A: record the loss. Part B: explain `a. B` briefly.", 4,
     ["Part A: record the loss.", "Part B: explain `a. B` briefly."]),
    ("Implement the loss.\n\n**Contract.** It returns one number. It raises.\n\n**Banned:** loops", 4,
     ["Implement the loss.", "Contract. It returns one number."]),
    ("A batch has 1.5 rows. Choose a policy. Explain two failure modes.", 4,
     ["Choose a policy.", "Explain two failure modes."]),
    ("Which is right?\n\nA. one\n\nB. two", 3, ["I worked the problem and can justify each step"]),
])
def test_task_route(task, route, expected):
    paragraphs = re.split(r"\n\s*\n", f"**Program layer:** x\n\n## Task\n\n{task}\n\n## Your response\n\nShow it.")
    assert requirements(paragraphs, "B") == (route, expected)


# --- the real books ------------------------------------------------------------------------------


@pytest.mark.parametrize("book", ["aio-ml", "aio-dl"])
def test_real_rule_agrees_with_the_audit_and_every_row_is_current(book, monkeypatch, tmp_path):
    """The practice items the rule passes are exactly the audit's `code` items, and `browser_runs.json` has a
    current row for each candidate and no other."""
    monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    made = AioSiteExporter(ROOT, book)
    export = made.export()
    assert export.report["browser_runs"] == []
    text = (made.root / "curriculum" / "parity-audit.yaml").read_text(encoding="utf-8")
    table = yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))
    code = {row["id"] for unit in table["units"] for row in unit["items"] if row["kind"] == "code"}
    items = {i["key"]: i for doc in export.documents.values() for i in doc["items"]}
    jobs = {job[0] for job in made._jobs}
    assert {items[key]["label"] for key in jobs if items[key]["kind"] != "try-it"} == code
    # The audit's table holds no Try-it: of those, the ones that the pages offer to run are run here.
    tryits = {key for key, item in items.items() if item["kind"] == "try-it"}
    assert tryits and jobs & tryits == {key for key in tryits if items[key]["runnable"]}
    assert shipping_inventory(made.root) == table["shipping_inventory"]
    # A row's digest is of a solution too: it stays in the repository.
    digests = {row["digest"] for row in json.loads(site_runnable.RUNS.read_text())["rows"].values()}
    assert not digests & set(re.findall(r"[0-9a-f]{64}", json.dumps(export.documents)))
    shown = [m for doc in export.documents.values() for field in _markdown(doc) for m in re.findall(
        r"(?<!\\)(?:\\\\)*\\[(\[][^`]{0,40}", re.sub(r"```[\s\S]*?```|`[^`]*`", "", field))]
    assert shown == []


def _markdown(value, key=""):
    if isinstance(value, dict):
        return [t for k, v in value.items() for t in _markdown(v, k)]
    if isinstance(value, list):
        return [t for v in value for t in _markdown(v, key)]
    return [value] if isinstance(value, str) and key in ("md", "statement_md", "answer_md", "requirements") else []
