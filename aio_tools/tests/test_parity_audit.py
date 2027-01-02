"""The parity audit (plan aio-004 Phase A): the computed fields, the check, and the leak rule."""

from __future__ import annotations

import copy
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml
from conftest import ROOT
from site_fixture import write_notebook, write_yaml

from aio_tools import parity_audit as pa
from aio_tools.cli import SUBCOMMANDS
from tools.guard import aio_tracked_path_failures

MD, CODE = "markdown", "code"

# --- the fixture book ---------------------------------------------------------------------------

PROGRAM = {  # a Set B program item: data in the first slot's own cell, two parts, one count
    "type": "constrained-coding", "set": "B", "concepts": ["alpha-idea"],
    "statement": [
        (MD, ("# p01\n\nCompute **`gaps`** and `share` from the readings, and `verdict`.\n"
              "Then `close` counts the small gaps.")),
        (CODE, "import numpy as np"),
        (CODE, ("a = np.array([2.0, 9.0])\nb = np.array([4.0, 8.0])\n\n# YOUR CODE HERE\n"
                "gaps = ...\nshare = 0")),
        (CODE, "limit = 3.5\n# YOUR CODE HERE"),
    ],
    "solution": [
        (MD, "# p01 — Solution\n\nThe share comes to 0.8125 exactly."),
        (CODE, "import numpy as np"),
        (CODE, ("a = np.array([2.0, 9.0])\nb = np.array([4.0, 8.0])\n"
                "scaled_rows = np.exp(-a) * 47\ngaps = np.abs(a - b)\nshare = gaps.sum() / 29")),
        (CODE, "limit = 3.5\nclose = int((gaps < limit).sum())\nverdict = 'diverges'"),
        (CODE, ("residual = gaps - np.abs(b - a)\nassert abs(gaps - np.abs(b - a)).max() < 1e-9\n"
                "assert np.isclose(share, 0.10345, atol=1e-5, rtol=0)")),
    ],
}
EXPRESSION = {  # a Set C expression item
    "type": "challenge", "set": "C", "concepts": ["alpha-idea"],
    "statement": [
        (MD, "# p02\n\nWrite `rescale(v, top)`, which divides `v` by its largest entry."),
        (CODE, "import numpy as np\n\ndef rescale(v, top):\n    # YOUR CODE HERE\n    ..."),
    ],
    "solution": [
        (CODE, ("import numpy as np\n\ndef rescale(v, top):\n    if top <= 0:\n"
                "        raise ArithmeticError('top')\n    return v / v.max() * top")),
        (CODE, "assert rescale(np.array([1.0, 53.0]), 1)[0] < 0.6"),
    ],
}
SELF = {
    "type": "scenario", "set": "A", "concepts": ["beta-idea"],
    "statement": [(MD, "# p03\n\nExplain which plan is safer."), (CODE, "# YOUR CODE HERE")],
    "solution": [(CODE, "plan = 'B'\nassert plan == 'B'")],
}
MC = {
    "type": "mc", "set": "A", "concepts": ["beta-idea"],
    "statement": [(MD, "# p04\n\nWhich?"), (CODE, 'answer_p04 = "?"')],
    "solution": [(CODE, 'answer_p04 = "B"')],
}
TORCH = {
    "type": "integrative", "set": "C", "concepts": ["gamma-idea"],
    "statement": [(MD, "# p05\n\nTrain it."), (CODE, "import torch\n# YOUR CODE HERE")],
    "solution": [(CODE, "import torch\nloss_value = 3")],
}
ITEMS = {"F1-p01": PROGRAM, "F1-p02": EXPRESSION, "F1-p03": SELF, "F1-p04": MC, "F1-p05": TORCH}
LESSON = {
    "lesson.ipynb": [(MD, "# Overview")],
    "lessons/01-first.ipynb": [
        (MD, "# Session 1"),
        (MD, "<!-- api-teach -->\n## 1. Alpha\n\nText."),
        (MD, "## 2. Beta and gamma\n\nText."),
        (MD, "A paragraph.\n\n## Late heading"),
    ],
    "lessons/02-second.ipynb": [(MD, "## 3. Other")],
}


def make_book(tmp_path: Path, items: dict | None = None, files: dict[str, str] | None = None,
              manifest: dict | None = None, untracked: tuple[str, ...] = ()) -> Path:
    """A one-unit git repository; `files` are book-relative and tracked unless in `untracked`."""
    book = tmp_path / "repo" / "aio-ml"
    unit = book / "units" / "01-F1-alpha"
    rows = []
    for item_id, item in (ITEMS if items is None else items).items():
        number = item_id.rsplit("-", 1)[-1]
        write_notebook(unit / "practice" / f"{number}.ipynb", number, item["statement"])
        write_notebook(unit / "practice" / f"{number}_solution.ipynb", f"{number}s", item["solution"])
        rows.append({"id": item_id, "type": item["type"], "set": item["set"],
                     "concepts": item.get("concepts", ["alpha-idea"]),
                     "path": f"practice/{number}.ipynb",
                     "solution_path": f"practice/{number}_solution.ipynb"})
    write_yaml(unit / "manifest.yaml", {
        "unit": "F1-alpha", "concepts_taught": ["alpha-idea", "beta-idea", "gamma-idea"],
        "practice": rows, **(manifest or {})})
    for name, cells in LESSON.items():
        write_notebook(unit / name, Path(name).stem, cells)
    for name, text in (files or {}).items():
        (book / name).parent.mkdir(parents=True, exist_ok=True)
        (book / name).write_text(text, encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(book.parent)], check=True)
    subprocess.run(["git", "-C", str(book.parent), "add", "-A"], check=True)
    for name in untracked:
        subprocess.run(["git", "-C", str(book), "rm", "-q", "--cached", name], check=True)
    return book


def one(tmp_path: Path, statement: list, solution: list, *, type_: str = "drill", set_: str = "A",
        files: dict[str, str] | None = None, untracked: tuple[str, ...] = ()) -> dict:
    """The computed row of a single item."""
    item = {"type": type_, "set": set_, "statement": statement, "solution": solution}
    audit = pa.compute(make_book(tmp_path, {"F1-p01": item}, files, untracked=untracked))
    return audit.items["F1-p01"].row


def code_row(tmp_path: Path, statement: str, solution: str, prose: str = "# p01") -> dict:
    return one(tmp_path, [(MD, prose), (CODE, statement)], [(CODE, solution)])


REVIEWS = {
    "F1-p01": {
        "form": "program", "vary": ["a", "limit"], "sets": 5,
        "answers": [
            {"what": "gaps", "place": "part", "observe": "gaps", "under": "substituted"},
            {"what": "share", "place": "part", "observe": "share", "under": "substituted",
             "scalar": True},
            {"what": "close", "place": "checklist"}, {"what": "verdict", "place": "checklist"}],
        "forbid": [{"banned": ["for", "comprehension", "np.histogram"], "scope": "editor"}]},
    "F1-p02": {
        "form": "expression", "sets": 10,
        "answers": [{"what": "rescale", "place": "part", "observe": "rescale(data, 1)",
                     "under": "substituted"}]},
    "F1-p03": {"form": "self", "fallback": "an explanation",
               "answers": [{"what": "which plan is safer", "place": "self"}]},
}
CONCEPTS = {
    "alpha-idea": {"notebook": "lessons/01-first.ipynb", "cell": "01-first-1", "heading": "1. Alpha",
                   "tryit": "program", "task": "Centre a table."},
    "beta-idea": {"notebook": "lessons/01-first.ipynb", "cell": "01-first-2",
                  "heading": "2. Beta and gamma", "shares_cell_with": "gamma-idea",
                  "tryit": "answer", "task": "Name the safer plan."},
    "gamma-idea": {"notebook": "lessons/01-first.ipynb", "cell": "01-first-2",
                   "heading": "2. Beta and gamma", "shares_cell_with": ["beta-idea"],
                   "tryit": "answer", "task": "Say when it stops."},
}


class Table:
    """A computed book with a complete, accepted review that tests then break."""

    def __init__(self, book: Path):
        self.audit = pa.compute(book)
        self.table, _notes = pa.merged(self.audit, None)
        for name, review in REVIEWS.items():
            self.item(name).update(copy.deepcopy(review))
        for name, review in CONCEPTS.items():
            self.concept(name).update(copy.deepcopy(review))
        for name in REVIEWS:
            assert pa.accept(self.audit, self.table, name) == []

    def item(self, name: str) -> dict:
        return next(row for row in self.table["units"][0]["items"] if row["id"] == name)

    def concept(self, name: str) -> dict:
        return next(row for row in self.table["units"][0]["concepts"] if row["concept"] == name)

    def errors(self) -> list[str]:
        return pa.audit_errors(self.audit, self.table)

    def broken(self, name: str, *, answer: int | None = None, drop: tuple[str, ...] = (),
               **changes) -> list[str]:
        """The errors of one item after a change to its row (or to one of its answers), accepted."""
        row = self.item(name)
        target = row if answer is None else row["answers"][answer]
        for key in drop:
            del target[key]
        target.update(changes)
        if row.get("answers"):
            row["review_digest"] = pa.review_digest(row)
        return self.errors()


@pytest.fixture
def table(tmp_path: Path) -> Table:
    return Table(make_book(tmp_path))


def only(errors: list[str], *fragments: str) -> None:
    """Exactly one error, which has every fragment."""
    assert len(errors) == 1, errors
    for fragment in fragments:
        assert fragment in errors[0], errors


# --- kinds and their precedence -----------------------------------------------------------------


def test_kinds(tmp_path: Path) -> None:
    rows = pa.compute(make_book(tmp_path)).items
    assert {name: item.row["kind"] for name, item in rows.items()} == {
        "F1-p01": "code", "F1-p02": "code", "F1-p03": "code", "F1-p04": "mc",
        "F1-p05": "package-bound"}
    assert rows["F1-p05"].row["unsupported"] == ["torch"]
    assert rows["F1-p04"].row["answer"] is True


@pytest.mark.parametrize(("type_", "set_", "solution", "answer"), [
    ("mc", "A", 'answer_p01 = "C"', True), ("mc-multipart", "A", 'ANSWER = "C"', True),
    ("mc", "B", 'answer_p01 = "C"', None), ("mc", "C", 'answer_p01 = "C"', None),
    ("mc-normal-form", "A", "answer_p01 = 17", None),
])
def test_mc_answer_is_the_exporters_decision(tmp_path, type_, set_, solution, answer) -> None:
    row = one(tmp_path, [(CODE, "answer_p01 = None")], [(CODE, solution)], type_=type_, set_=set_)
    assert (row["kind"], row.get("answer")) == ("mc", answer)


TORCH_AND_PROCESS = "import subprocess\nimport torch\nx = open('nowhere.txt')"


@pytest.mark.parametrize(("type_", "cells", "solution", "kind"), [
    ("mc", [(MD, "x")], TORCH_AND_PROCESS, "mc"),
    ("proof", [(MD, "x")], TORCH_AND_PROCESS, "proof"),
    ("drill", [(MD, "x")], TORCH_AND_PROCESS, "package-bound"),
    ("drill", [(MD, "x")], "import subprocess", "not-runnable"),
    ("drill", [(MD, "x")], "x = 1", "prose"),
    ("drill", [(MD, "x"), (CODE, "x = ...")], "x = 1", "code"),
])
def test_kind_precedence(tmp_path, type_, cells, solution, kind) -> None:
    assert one(tmp_path, cells, [(CODE, solution)], type_=type_)["kind"] == kind


@pytest.mark.parametrize("line", [
    "import gensim", "from seaborn import histplot", "import importlib\nimportlib.import_module('torch')",
    "def f():\n    import networkx",
])
def test_an_unsupported_package_in_either_notebook_binds_the_item(tmp_path, line) -> None:
    assert code_row(tmp_path / "s", f"{line}\nx = ...", "x = 1")["kind"] == "package-bound"
    assert code_row(tmp_path / "t", "x = ...", f"{line}\nx = 1")["kind"] == "package-bound"


def test_the_five_packages_the_standard_library_and_own_modules_are_supported(tmp_path) -> None:
    source = ("import math, json\nimport numpy as np\nimport pandas\nfrom scipy import linalg\n"
              "import sklearn.svm\nimport matplotlib.pyplot as plt\nimport helper\nx = {}")
    row = one(tmp_path, [(CODE, source.format("..."))], [(CODE, source.format("1"))],
              files={"units/01-F1-alpha/data/helper.py": "import numpy\n"})
    assert row["kind"] == "code"
    assert row["packages"] == ["matplotlib", "numpy", "pandas", "scipy", "sklearn"]
    assert row["files"] == ["units/01-F1-alpha/data/helper.py"]


def test_an_own_modules_imports_count(tmp_path) -> None:
    row = one(tmp_path, [(CODE, "import helper\nx = ...")], [(CODE, "import helper\nx = 1")],
              files={"units/01-F1-alpha/data/helper.py": "import torch\n"})
    assert (row["kind"], row["unsupported"]) == ("package-bound", ["torch"])


@pytest.mark.parametrize("line", [
    "import subprocess", "import multiprocessing as mp", "import os\nos.system('ls')", "!ls",
    "from concurrent.futures import ProcessPoolExecutor\nProcessPoolExecutor()",
])
def test_launching_a_process_is_not_runnable(tmp_path, line) -> None:
    row = code_row(tmp_path, "x = ...", f"{line}\nx = 1")
    assert row["kind"] == "not-runnable" and "launches" in row["not_runnable"][0]


# --- files and the shipping inventory -----------------------------------------------------------

CSV = "units/01-F1-alpha/data/train.csv"


@pytest.mark.parametrize("read", [
    "import pandas as pd\nd = pd.read_csv('../data/train.csv')",
    "from pandas import read_csv\nd = read_csv('../data/train.csv')",
    "d = open('../data/train.csv').read()",
    "from pathlib import Path\nd = (Path('..') / 'data' / 'train.csv').read_text()",
    "from pathlib import Path\nHERE = Path('../data')\nd = HERE.joinpath('train.csv').read_text()",
    "import os\nd = open(os.path.join('..', 'data', 'train.csv'))",
    "import numpy as np\ndef load(path):\n    return np.loadtxt(path)\nd = load('../data/train.csv')",
    ("from pathlib import Path\np = next(q for q in (Path('data/train.csv'), "
     "Path('../data/train.csv')) if q.exists())\nd = p.read_text()"),
    # The mock tests' search for their data folder: the folder is unknown, the file name is not.
    ("from pathlib import Path\ndef find():\n    for p in Path.cwd().parents:\n        return p\n"
     "DATA_DIR = find()\nd = (DATA_DIR / 'train.csv').read_text()"),
])
def test_a_shipped_file_is_found_however_its_path_is_built(tmp_path, read) -> None:
    row = one(tmp_path, [(CODE, f"{read}\nx = ...")], [(CODE, f"{read}\nx = 1")], files={CSV: "a\n1\n"})
    assert (row["kind"], row["files"]) == ("code", [CSV])


@pytest.mark.parametrize("read", [
    "from pathlib import Path\nd = (Path(input()) / 'missing.csv').read_text()",
    "d = open('missing.csv')", "d = open(input())", "d = open('/etc/hosts')",
    "from sklearn.datasets import fetch_openml\nd = fetch_openml('mnist')",
])
def test_a_file_that_does_not_ship_is_not_runnable(tmp_path, read) -> None:
    assert code_row(tmp_path, f"{read}\nx = ...", f"{read}\nx = 1")["kind"] == "not-runnable"


def test_writing_and_in_memory_text_are_not_file_reads(tmp_path) -> None:
    source = ("import io\nimport pandas as pd\nt = pd.read_csv(io.StringIO('a'))\n"
              "open('out.txt', 'w').write('x')\nx = {}")
    assert code_row(tmp_path, source.format("..."), source.format("1"))["kind"] == "code"


WRITES = {
    "to_csv": "import pandas as pd\npd.DataFrame({'a': [1]}).to_csv('out.csv', index=False)",
    "open": "with open('out.csv', 'w') as handle:\n    handle.write('a')",
    "path": "from pathlib import Path\nPath('out.csv').write_text('a')",
    "numpy": "import numpy as np\nnp.savetxt('out.csv', np.ones(2))",
}


@pytest.mark.parametrize("write", WRITES.values(), ids=WRITES)
def test_a_file_the_program_writes_first_is_runnable(tmp_path, write) -> None:
    """C11 p15: the student's code writes the file that the given code then reads."""
    read = "import pandas as pd\nsaved = pd.read_csv('out.csv')"
    row = one(tmp_path, [(CODE, "# YOUR CODE HERE"), (CODE, read)], [(CODE, write), (CODE, read)])
    assert row["kind"] == "code" and "not_runnable" not in row and "files" not in row
    # What the given code reads back is the student's output, not an input to vary.
    assert row["derived"] == ["saved"] and "inputs" not in row


@pytest.mark.parametrize("cells", [
    ["d = open('out.csv').read()", WRITES["open"]],  # read first
    ["def save():\n    " + WRITES["open"].replace("\n", "\n    "), "d = open('out.csv').read()"],
    [WRITES["open"].replace("out", "other"), "d = open('out.csv').read()"],
])
def test_a_write_that_does_not_come_first_does_not_count(tmp_path, cells) -> None:
    row = one(tmp_path, [(CODE, "x = ...")], [(CODE, cell) for cell in cells])
    assert row["kind"] == "not-runnable"


def test_a_file_a_program_writes_never_ships(tmp_path) -> None:
    write = "open('../data/train.csv', 'w').write('a')\n"
    read = "d = open('../data/train.csv').read()\n"
    item = {"type": "drill", "set": "A", "statement": [(CODE, "# YOUR CODE HERE\n" + read)],
            "solution": [(CODE, write + read)]}
    audit = pa.compute(make_book(tmp_path, {"F1-p01": item}, {CSV: "a\n"}))
    assert audit.inventory == []
    assert audit.items["F1-p01"].row["kind"] == "code"
    assert "files" not in audit.items["F1-p01"].row


DATA = "units/01-F1-alpha/data"


@pytest.mark.parametrize("entry", ["one", "two", "three"])
def test_facts_are_complete_whichever_module_of_a_cycle_is_read_first(tmp_path, entry) -> None:
    files = {f"{DATA}/one.py": "import two\nimport numpy\nopen(__file__)\n",
             f"{DATA}/two.py": "import three\nimport pandas\n",
             f"{DATA}/three.py": "import one\nimport torch\nimport subprocess\n"}
    tree = pa.Tree(make_book(tmp_path, {}, files))
    tree.facts(f"{DATA}/{entry}.py")  # fills the cache from inside the cycle
    for name in ("one", "two", "three"):
        facts = tree.facts(f"{DATA}/{name}.py")
        assert facts.packages == {"numpy", "pandas", "torch"}, name
        assert facts.launches == {"subprocess"} and facts.files == set(files), name


READ_CSV = "d = open('../data/train.csv').read()"
SAVE = "def save(path):\n    with open(path, 'w') as handle:\n        handle.write('a')\n"
SAVER = "from pathlib import Path\ndef save(path):\n    _put(path)\ndef _put(name):\n    Path(name).write_text('a')\n"
CALLED = {
    "direct": SAVE + "save('../data/train.csv')",
    "nested": SAVE + "def main():\n    save(path='../data/train.csv')\nmain()",
    "two files": SAVE + "save('other.csv')\nsave('../data/train.csv')",
    "method": ("class Log:\n    def put(self, name):\n        open(name, 'w').write('a')\n"
               "log = Log()\nlog.put('../data/train.csv')"),
    "constructor": ("class Log:\n    def __init__(self, name):\n        open(name, 'w').write('a')\n"
                    "Log('../data/train.csv')"),
    "module": "import helper\nhelper.save('../data/train.csv')",
    "from module": "from helper import save as put\nput('../data/train.csv')",
    "loaded module": ("import importlib.util\n"
                      "spec = importlib.util.spec_from_file_location('h', '../data/helper.py')\n"
                      "h = importlib.util.module_from_spec(spec)\nspec.loader.exec_module(h)\n"
                      "h.save('../data/train.csv')"),
}
NOT_CALLED = {
    "never": SAVE + "x = 1",
    "in a function that is never called": SAVE + "def main():\n    save('../data/train.csv')",
    "after the read": SAVE + READ_CSV + "\nsave('../data/train.csv')",
    "a read of itself first": ("def bump(p):\n    old = open(p).read()\n    open(p, 'w').write(old)\n"
                               "bump('../data/train.csv')"),
    "another file": SAVE + "save('../data/other.csv')",
    "module, never": "import helper",
    "main guard of a module": "import guarded",
}


def _written(tmp_path: Path, solution: str) -> pa.Audit:
    item = {"type": "drill", "set": "A", "statement": [
                (CODE, "import guarded\nimport helper"), (CODE, "# YOUR CODE HERE\n" + READ_CSV)],
            "solution": [(CODE, solution), (CODE, READ_CSV)]}
    return pa.compute(make_book(tmp_path, {"F1-p01": item}, {
        CSV: "a\n", f"{DATA}/helper.py": SAVER, f"{DATA}/guarded.py": (
            SAVE + "if __name__ == '__main__':\n    save('../data/train.csv')\n")}))


@pytest.mark.parametrize("solution", CALLED.values(), ids=CALLED)
def test_a_write_in_a_function_that_is_called_counts(tmp_path, solution) -> None:
    audit = _written(tmp_path, solution)
    assert CSV not in audit.inventory
    assert audit.items["F1-p01"].row["kind"] == "code"


@pytest.mark.parametrize("solution", NOT_CALLED.values(), ids=NOT_CALLED)
def test_a_write_that_does_not_happen_first_does_not_count(tmp_path, solution) -> None:
    assert CSV in _written(tmp_path, solution).inventory


@pytest.mark.parametrize("line", [
    "getattr(os, 'system')('ls')", "run = getattr(os, 'popen')", "run = os.system",
    "getattr(os, name)('ls')", "tool = os\ntool.system('ls')", "os.__dict__['system']('ls')",
    "importlib.import_module('subprocess').run(['ls'])", "importlib.import_module('os').system('ls')",
    "__import__('subprocess')", "__import__('os').system('ls')", "m = __import__('os')\nm.system('ls')",
    "importlib.import_module(name)", "__import__(name)", "getattr(importlib, name)",
    "getattr(importlib, 'import_module')('subprocess')", "from importlib import import_module as load\nload(name)",
    "from os import system", "vars(os)", "from os import *", "import sys\nsys.modules['subprocess']",
    "exec('import subprocess')", "eval(name)", "files = !ls", "%%bash\nfor f in *; do echo $f; done", "%%python3\nimport torch",
    "%%sh\nls", "get_ipython().system('ls')", "get_ipython().run_line_magic('sx', 'ls')",
])
def test_a_dynamic_or_unresolved_launch_is_not_runnable(tmp_path, line) -> None:
    imports = "import importlib\nimport os\nname = input()\n"
    cells = [line] if line.startswith("%%") else [imports + line]
    row = one(tmp_path, [(CODE, "x = ...")], [(CODE, cell) for cell in [*cells, "x = 1"]])
    assert row["kind"] == "not-runnable", row
    assert row["not_runnable"][0].startswith("launches ")


@pytest.mark.parametrize("line", [
    "import os\np = os.path.join('a', 'b')\ne = os.environ.get('HOME')\ngetattr(os, 'getcwd')()",
    "import importlib\nm = importlib.import_module('math')\nm.sqrt(4)", "getattr(x, name)",
    "import importlib.util\nimportlib.util.find_spec('math')", 'text = """\n!ls\n%%bash\n"""',
    "%matplotlib inline\nimport numpy", "%%time\nx = 2",
])
def test_ordinary_dynamic_code_stays_runnable(tmp_path, line) -> None:
    row = code_row(tmp_path, "x = ...", f"{line}\nx = 1" if line[0] != "%" else line)
    assert row["kind"] == "code", row


GENERATOR = "units/01-F1-alpha/data/make_train.py"
HELD_OUT = "import sys\nif '--with-test' in sys.argv:\n    open('heldout.csv', 'w').write('1')\n"


def test_a_generator_ships_only_when_student_code_imports_or_runs_it(tmp_path) -> None:
    def audit(name: str, statement: str, prose: str = "Data.", solution: str = "x = 1") -> pa.Audit:
        item = {"type": "drill", "set": "A", "statement": [(MD, prose), (CODE, statement)],
                "solution": [(CODE, solution)]}
        return pa.compute(make_book(tmp_path / name, {"F1-p01": item}, {
            GENERATOR: "ROWS = 3\n", CSV: "a\n",
            "units/01-F1-alpha/data/helper.py": "import make_train\n"}))

    load = ("import importlib.util\n"
            "s = importlib.util.spec_from_file_location('m', '../data/make_train.py')\n")
    for name, statement in (("import", "import make_train\nx = ..."), ("load", load + "x = ..."),
                            ("run", "%run ../data/make_train.py\nx = ..."),
                            ("helper", "import helper\nx = ...")):
        assert GENERATOR in audit(name, statement).inventory, name
    unused = {"file": GENERATOR, "reason": pa.UNUSED}
    for name, found in (("named", audit("named", "x = ...", "`make_train.py` wrote the data.")),
                        ("solved", audit("solved", "x = ...", solution="import make_train\nx = 1"))):
        assert found.inventory == [CSV], name
        assert unused in found.excluded, name


WRITES_SPLIT = ("def main(path):\n    rows = {'heldout': [1]}\n    path.write_text(str(rows))\n")
READS_SPLIT = "HELDOUT_IDS = (1, 2)  # the stored held-out rows\n"


@pytest.mark.parametrize(("text", "never"), [
    (HELD_OUT, True), (WRITES_SPLIT, True), (READS_SPLIT, False),
    ("open('../data/x.csv', 'w').write('1')\n", False),
    ("rows = open('x.json').read()  # the held-out rows\n", False),
])
def test_what_can_regenerate_a_hidden_set(tmp_path, text, never) -> None:
    path = tmp_path / "make.py"
    path.write_text(text, encoding="utf-8")
    assert pa.regenerates_hidden_set(tmp_path, "make.py") is never


def test_no_mock_test_data_ships() -> None:
    for book in ("aio-ml", "aio-dl"):
        assert not [path for path in pa.compute(ROOT / book).inventory if "mocktests" in path]


@pytest.mark.parametrize("script", ["aio-ml/mocktests/r1-001/data/gen_p09.py",
                                    "aio-dl/mocktests/r2-001/data/gen_r2_001.py"])
def test_mock_test_generators_are_recognised(script) -> None:
    assert pa.regenerates_hidden_set(ROOT, script)


def test_the_books_grading_generators_are_listed_as_never_shipped() -> None:
    held = {row["file"].rsplit("/", 1)[-1] for book in ("aio-ml", "aio-dl")
            for row in pa.compute(ROOT / book).excluded if row["reason"] == pa.HELD_OUT}
    assert held == {"make_dataset.py"}


@pytest.mark.parametrize("text", [HELD_OUT, WRITES_SPLIT])
def test_a_generator_of_a_hidden_set_never_ships(tmp_path, text) -> None:
    item = {**SELF, "statement": [(CODE, "import make_train\n# YOUR CODE HERE")]}
    book = make_book(tmp_path, {**ITEMS, "F1-p03": item}, {GENERATOR: text})
    audit = pa.compute(book)
    assert audit.inventory == []
    assert audit.excluded == [{"file": GENERATOR, "reason": pa.HELD_OUT}]
    assert audit.items["F1-p03"].row["kind"] == "not-runnable"


def test_the_check_fails_when_a_generator_of_a_hidden_set_is_listed(tmp_path) -> None:
    table = Table(make_book(tmp_path, files={GENERATOR: HELD_OUT}))
    assert table.errors() == []
    table.table["shipping_inventory"] = [GENERATOR]
    assert any("must never ship" in error for error in table.errors())
    # Even if the computed inventory agreed with it.
    table.audit.inventory = [GENERATOR]
    only(table.errors(), f"shipping_inventory lists {GENERATOR}, which must never ship")


def test_a_tracked_permitted_csv_that_only_a_solution_reads_does_not_ship(tmp_path) -> None:
    assert aio_tracked_path_failures([f"aio-ml/{CSV}"], ["aio-ml"]) == []  # the guard permits it
    read = "import pandas as pd\nd = pd.read_csv('../data/train.csv')\nx = 1"
    item = {"type": "drill", "set": "A", "statement": [(MD, "Set x."), (CODE, "x = ...")],
            "solution": [(CODE, read)]}
    audit = pa.compute(make_book(tmp_path, {"F1-p01": item}, {CSV: "a\n1\n"}))
    assert audit.inventory == []
    row = audit.items["F1-p01"].row
    assert row["kind"] == "not-runnable"
    # The statement never prints the file's name, so the public table does not either.
    assert row["not_runnable"] == ["the solution reads a file that does not ship"]
    assert "train.csv" not in pa.render(pa.merged(audit, None)[0])


def test_a_file_the_statement_names_in_its_text_ships(tmp_path) -> None:
    read = "import pandas as pd\nd = pd.read_csv('../data/train.csv')\nx = 1"
    row = one(tmp_path, [(MD, "Load `../data/train.csv`."), (CODE, "x = ...")], [(CODE, read)],
              files={CSV: "a\n1\n"})
    assert (row["kind"], row["files"]) == ("code", [CSV])


def test_the_inventory_leaves_out_hidden_untracked_and_other_files(tmp_path) -> None:
    hidden = "mocktests/r1-001/data/p09_heldout.csv"
    files = {hidden: "1\n", "mocktests/r1-001/data/p09_train.csv": "1\n",
             "units/01-F1-alpha/data/local.csv": "1\n", "units/01-F1-alpha/scripts/make.py": "",
             "units/01-F1-alpha/practice/data/beans.csv": "1\n", "reference/data/x.csv": "1\n"}
    book = make_book(tmp_path, {}, files, untracked=("units/01-F1-alpha/data/local.csv",))
    assert pa.compute(book).inventory == ["units/01-F1-alpha/practice/data/beans.csv"]


def test_a_shipped_module_ships_the_data_it_reads(tmp_path) -> None:
    loader = ("from pathlib import Path\nTEXT = Path(__file__).resolve().with_name('set.json')"
              ".read_text()\n")
    row = one(tmp_path, [(CODE, "import loader\nx = ...")], [(CODE, "import loader\nx = 1")],
              files={"units/01-F1-alpha/data/loader.py": loader,
                     "units/01-F1-alpha/data/set.json": "{}"})
    assert row["files"] == ["units/01-F1-alpha/data/loader.py", "units/01-F1-alpha/data/set.json"]


# --- slots --------------------------------------------------------------------------------------


@pytest.mark.parametrize(("statement", "solution", "style", "name"), [
    ("# YOUR CODE HERE", "x = 1", "marker", None),
    ("# (a) your code here", "x = 1", "marker", None),
    ("# Write your implementation here.", "x = 1", "marker", None),
    ("# Write the required implementation and checks here.", "x = 1", "marker", None),
    ("x = ...", "x = 1", "ellipsis", "x"),
    ("x, y = ..., ...", "x, y = 1, 2", "ellipsis", "x, y"),
    ("def f():\n    ...", "def f():\n    return 1", "ellipsis", "f"),
    ('def f():\n    """Doc."""\n    ...', "def f():\n    return 1", "ellipsis", "f"),
    ("class M:\n    def fit(self):\n        ...", "class M:\n    def fit(self):\n        pass",
     "ellipsis", "M.fit"),
    ("def f():\n    raise NotImplementedError", "def f():\n    return 1", "not-implemented", "f"),
    ("def f():\n    raise NotImplementedError('todo')", "def f():\n    return 1",
     "not-implemented", "f"),
    ("x = 0", "x = 5", "differs", "x"), ('x = ""', "x = 'a'", "differs", "x"),
    ('x = "?"', "x = 'B'", "differs", "x"), ("x = None", "x = 5", "differs", "x"),
])
def test_each_slot_style(tmp_path, statement, solution, style, name) -> None:
    expected = {"cell": 1, "style": style, **({"name": name} if name else {})}
    assert code_row(tmp_path, statement, solution)["slots"] == [expected]


@pytest.mark.parametrize("statement", [
    'x = "YOUR CODE HERE"', "x = 3  # the size", "y = x[..., 0]",
    "def f():\n    raise ValueError('no')",
])
def test_what_is_not_a_slot(tmp_path, statement) -> None:
    assert "slots" not in code_row(tmp_path, statement, statement)


def test_a_slot_inside_a_cell_with_data_splits_the_cell_by_statement(tmp_path) -> None:
    row = code_row(tmp_path, "a = [1, 2]\n# YOUR CODE HERE\nx = ...\nb = [3, 4]",
                   "a = [1, 2]\nx = sum(a)\nb = [3, 4]")
    assert row["inputs"] == {"a": "given", "b": "later"}
    assert [slot["style"] for slot in row["slots"]] == ["marker", "ellipsis"]


# --- inputs, names and functions ----------------------------------------------------------------


def test_tuple_targets_are_one_input(tmp_path) -> None:
    given = "from sklearn.datasets import make_moons\nX, y = make_moons(20)\n"
    row = code_row(tmp_path, given + "s = ...", given + "s = X.sum()")
    assert row["inputs"] == {"X, y": "given"}


def test_a_line_that_reads_the_students_code_is_derived(tmp_path) -> None:
    after = "\ndef twice():\n    return f(1) * 2\nr = twice()\nq = r + 1\nfree = 7"
    row = code_row(tmp_path, "def f(v):\n    ..." + after, "def f(v):\n    return v" + after)
    assert row["derived"] == ["r", "q"]
    assert row["inputs"] == {"free": "later"}


@pytest.mark.parametrize(("statement", "solution"), [
    ("a = 1\na = 2\nx = ...", "a = 1\na = 2\nx = 1"),  # made twice
    ("a = 1\nx = ...", "a = 1\nx = 1\na = 3"),  # again in the solution
    ("a = 1\nfor a in (1,):\n    pass\nx = ...", "a = 1\nfor a in (1,):\n    pass\nx = 1"),
    ("a = 1\nx = ...", "x = 1"),  # absent from the solution
])
def test_what_is_not_an_input(tmp_path, statement, solution) -> None:
    assert "inputs" not in code_row(tmp_path, statement, solution)


def test_an_equal_tree_is_an_input_whatever_its_layout(tmp_path) -> None:
    row = code_row(tmp_path, "a = [1,\n     2]  # data\nx = ...", "a = [1, 2]\nx = 1")
    assert row["inputs"] == {"a": "given"}


def test_names_are_what_the_statement_prints_and_leaves_open(tmp_path) -> None:
    row = code_row(tmp_path, "a = 1\nx = ...",
                   "a = 1\nx = 2\nshown = 3\nbold = 4\nb1, b2 = 5, 6\nhidden_helper = 7",
                   prose="Set `shown`, **bold** and **`b1, b2`** from `a`. The hidden helper is yours.")
    assert row["names"] == ["shown", "b1", "b2", "bold", "x"]
    assert "hidden_helper" not in str(row)


def test_given_code_that_the_solution_writes_differently_is_noted(tmp_path) -> None:
    given = "import numpy as np\nM = np.array([1.0, 2.0])\ndef helper(v):\n    return v\n"
    solved = ("import numpy as np\nM = np.array([1.0, 2.0], dtype=float)\n"
              "def helper(v):\n    return v + 0\n")
    row = code_row(tmp_path / "a", given + "x = ...\nk = {1: '?'}", solved + "x = 1\nk = {1: 'a'}")
    assert len(row["notes"]) == 2
    assert "`M` is given" in row["notes"][0] and "`helper` is given" in row["notes"][1]
    assert "dtype" not in str(row["notes"])
    assert "notes" not in code_row(tmp_path / "b", given + "x = ...", given + "x = 1")


def test_a_name_in_a_code_span_that_crosses_a_line(tmp_path) -> None:
    row = code_row(tmp_path, "# YOUR CODE HERE", "left, right = 1, 2\nstray = 3",
                   prose="Take `left, right = split(X,\n   size=2)`.\n\nA lone ` mark.\n\nstray `x`.")
    assert row["names"] == ["left", "right"]


def test_a_solution_only_function_is_found_by_its_call_form(tmp_path) -> None:
    row = code_row(tmp_path, "# Write your implementation here.",
                   "def table(length, width):\n    return _inner(length)\ndef _inner(n):\n    return n",
                   prose="Implement `table(length, width)`.\n\n```python\nother(1)\n```")
    assert row["functions"] == ["table"]
    assert "_inner" not in str(row)


# --- the fingerprint ----------------------------------------------------------------------------


def test_the_fingerprint_follows_both_notebooks_sources_only(tmp_path) -> None:
    base = code_row(tmp_path / "a", "x = ...", "x = 1")["fingerprint"]
    assert code_row(tmp_path / "b", "x = ...", "x = 1")["fingerprint"] == base
    assert code_row(tmp_path / "c", "x = ... ", "x = 1")["fingerprint"] != base
    assert code_row(tmp_path / "d", "x = ...", "x = 2")["fingerprint"] != base


def test_a_stale_fingerprint_fails_until_the_item_is_accepted_again(tmp_path) -> None:
    book = make_book(tmp_path)
    old = Table(book)
    path = book / "units/01-F1-alpha/practice/p03.ipynb"
    path.write_text(path.read_text(encoding="utf-8").replace("safer", "cheaper"), encoding="utf-8")
    audit = pa.compute(book)
    differs, stale = pa.audit_errors(audit, old.table)
    assert differs == "F1-p03: computed fields differ (fingerprint): run --write"
    assert stale.startswith("F1-p03: the notebooks changed after the review")
    fresh, _notes = pa.merged(audit, old.table)
    only(pa.audit_errors(audit, fresh), "F1-p03: the notebooks changed after the review", "--accept")
    assert pa.accept(audit, fresh, "F1-p03") == []
    assert pa.audit_errors(audit, fresh) == []


# --- the check ----------------------------------------------------------------------------------


def test_a_complete_table_passes(table: Table) -> None:
    assert table.errors() == []
    assert pa.case_count(table.item("F1-p01")) == 10


def test_an_unreviewed_table_has_one_error_for_each_code_item_and_concept(tmp_path) -> None:
    audit = pa.compute(make_book(tmp_path))
    errors = pa.audit_errors(audit, pa.merged(audit, None)[0])
    assert [error.split(":")[0] for error in errors] == [
        "concept alpha-idea (F1-alpha)", "concept beta-idea (F1-alpha)",
        "concept gamma-idea (F1-alpha)", "F1-p01", "F1-p02", "F1-p03"]
    assert all("not reviewed" in error for error in errors)
    only(pa.audit_errors(audit, None), "is missing: run --write")


def test_unknown_keys_of_the_table_fail(table: Table) -> None:
    table.table["reviewer"] = "someone"
    only(table.errors(), "unknown top-level key 'reviewer'")
    del table.table["reviewer"]
    table.table["units"][0]["answer_key"] = {"F1-p04": "B"}
    only(table.errors(), "unknown key 'answer_key' in unit F1-alpha")
    del table.table["units"][0]["answer_key"]
    table.table["units"].append({"unit": "F9-none", "concepts": [], "items": []})
    only(table.errors(), "units differ")


@pytest.mark.parametrize(("old", "new", "key"), [
    ("book: aio-ml\n", "book: aio-ml\nbook: aio-ml\n", "book"),
    ("- unit: F1-alpha\n", "- unit: F1-alpha\n  unit: F1-alpha\n", "unit"),
    ("  - id: F1-p01\n", "  - id: F1-p01\n    kind: mc\n", "kind"),
])
def test_a_repeated_key_in_the_table_fails(tmp_path, old, new, key) -> None:
    book = make_book(tmp_path)
    pa.check_parity_audit(book, write=True)
    path = book / pa.AUDIT_PATH
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1
    path.write_text(text.replace(old, new), encoding="utf-8")
    only(pa.check_parity_audit(book).errors, f"repeated key '{key}'")
    only(pa.check_parity_audit(book, write=True).errors, f"repeated key '{key}'")


def test_missing_extra_and_repeated_rows(table: Table) -> None:
    unit = table.table["units"][0]
    items, concepts = unit["items"], unit["concepts"]
    unit["items"] = [*items[1:]]
    only(table.errors(), "F1-p01: missing from F1-alpha")
    unit["items"] = [*items, {"id": "F1-p99"}]
    only(table.errors(), "F1-p99: extra row in F1-alpha")
    unit["items"] = [*items, items[0]]
    only(table.errors(), "F1-p01: 2 rows")
    unit["items"] = items
    unit["concepts"] = concepts[1:]
    only(table.errors(), "alpha-idea: missing from F1-alpha")
    unit["concepts"] = [*concepts, {"concept": "delta-idea"}]
    only(table.errors(), "delta-idea: extra row in F1-alpha")


@pytest.mark.parametrize("field", ["kind", "packages", "slots", "inputs", "names"])
def test_a_computed_field_that_differs(table: Table, field: str) -> None:
    del table.item("F1-p01")[field]
    only(table.errors(), f"F1-p01: computed fields differ ({field})")


def test_the_head_is_checked(table: Table) -> None:
    table.table["shipping_inventory"] = ["units/01-F1-alpha/data/extra.csv"]
    only(table.errors(), "shipping_inventory differs")


SECOND = {"what": "share", "place": "part", "observe": "share", "under": "substituted"}


@pytest.mark.parametrize(("name", "change", "fragment"), [
    ("F1-p01", {"drop": ("form",)}, "no form"),
    ("F1-p01", {"form": "other"}, "no form"),
    ("F1-p01", {"answers": []}, "no `answers`"),
    ("F1-p01", {"drop": ("answers",)}, "no `answers`"),
    ("F1-p01", {"answer": 2, "drop": ("place",)}, "no place"),
    ("F1-p01", {"answer": 0, "drop": ("observe",)}, "needs `observe`"),
    ("F1-p01", {"answer": 0, "observe": "gaps ="}, "not a Python expression"),
    ("F1-p01", {"answer": 0, "under": "both"}, "`under` must be"),
    ("F1-p01", {"answer": 0, "predicate": False}, "`predicate` must be true or absent"),
    ("F1-p01", {"answer": 2, "under": "printed"}, "only belong(s) to a `part`"),
    ("F1-p01", {"answer": 2, "place": "self"}, "only for an item whose form is `self`"),
    ("F1-p03", {"answers": [{**SECOND, "observe": "plan"}]}, "a `self` item has no scored part"),
    ("F1-p01", {"sets": 4}, "8 cases, fewer than 10, without `single_set`"),
    ("F1-p02", {"sets": 9}, "9 cases, fewer than 10"),
    ("F1-p01", {"sets": True}, "`sets` must be a positive whole number"),
    ("F1-p01", {"vary": ["a", "limt"]}, "`vary` names 'limt', which is not an input"),
    ("F1-p01", {"vary": ["gaps"]}, "`vary` names 'gaps', which is not an input"),
    ("F1-p01", {"drop": ("vary",)}, "`vary` must list"),
    ("F1-p02", {"vary": ["a"]}, "an `expression` item has no `vary`"),
    ("F1-p02", {"single_set": "why"}, "an `expression` item has no `single_set`"),
    ("F1-p01", {"single_set": "why", "drop": ("vary",)}, "`single_set` and `sets` exclude"),
    ("F1-p03", {"drop": ("fallback",)}, "needs `fallback"),
    ("F1-p01", {"fallback": "why"}, "`fallback` is only for `form: self`"),
    ("F1-p01", {"forbid": ["for"]}, "`forbid`"),
    ("F1-p01", {"forbid": [{"banned": ["for loops"], "scope": "editor"}]}, "does not know the word 'for loops'"),
    ("F1-p01", {"forbid": [{"banned": ["np.if"], "scope": "editor"}]}, "does not know the word"),
    ("F1-p01", {"forbid": [{"banned": ["np.linalg"], "scope": "editor", "allow": ["np.dot"]}]},
     "not under a banned package"),
    ("F1-p01", {"forbid": [{"banned": ["for"], "scope": "all"}]}, "`forbid` scope"),
    ("F1-p01", {"varry": ["a"]}, "unknown field 'varry'"),
    ("F1-p01", {"answer": 0, "obseve": "gaps"}, "unknown field 'obseve'"),
    ("F1-p01", {"answer": 0, "strict": "decimal"}, "`strict` does not know the type 'decimal'"),
    ("F1-p01", {"answer": 0, "container": "list"}, "`container` is `array` or absent"),
    ("F1-p01", {"answer": 0, "combinations": "1e9"}, "`combinations` must be a number"),
    ("F1-p01", {"answer": 0, "survives": {"gaps.twos": "why"}}, "`survives` maps"),
    ("F1-p01", {"answer": 0, "survives": {"zeros": "why"}}, "`survives` maps"),
    ("F1-p01", {"answer": 0, "survives": {"gaps.zeros": ""}}, "`survives` maps"),
    ("F1-p01", {"answer": 0, "presence": {"name": "gaps", "kind": "array"}}, "only for a `checklist`"),
    ("F1-p01", {"answer": 2, "presence": {"name": "close", "kind": "float"}}, "`presence` is {name, kind}"),
    ("F1-p01", {"answer": 2, "presence": {"name": "near", "kind": "number"}},
     "`presence` names 'near', which the student's code does not bind"),
    ("F1-p01", {"answer": 0, "survives": {"gaps.zeros": "Because scaled_rows is zero."}},
     "leak in answers.survives: name `scaled_rows`"),
    ("F1-p04", {"form": "self"}, "a `mc` item has no reviewed fields"),
])
def test_each_reviewed_field_failure(table: Table, name, change, fragment) -> None:
    errors = table.broken(name, **change)
    assert any(error.startswith(f"{name}: ") and fragment in error for error in errors), errors
    assert all(error.startswith(f"{name}: ") for error in errors), errors


def test_the_fields_of_plan_006_are_accepted(table: Table) -> None:
    assert table.broken("F1-p01", answer=0, container="array", combinations=1000000000,
                        survives={"gaps.zeros": "Any gap may be nothing."}) == []
    assert table.broken("F1-p01", answer=2, presence={"name": "close", "kind": "number"}) == []
    assert table.broken("F1-p01", forbid=[
        {"banned": ["matmul", "transpose", "method:sort", "np.linalg"], "scope": "editor",
         "allow": ["np.linalg.eigh"]}]) == []
    accepted = table.item("F1-p01")["review_digest"]
    del table.item("F1-p01")["answers"][2]["presence"]
    assert pa.review_digest(table.item("F1-p01")) != accepted


def test_single_set_counts_its_printed_parts(table: Table) -> None:
    row = table.item("F1-p01")
    del row["vary"], row["sets"]
    row["single_set"] = "the readings are fixed in prose"
    for answer in row["answers"][:2]:
        answer["under"] = "printed"
    del row["answers"][1]["scalar"]
    assert table.broken("F1-p01") == []
    assert pa.case_count(row) == 2
    only(table.broken("F1-p01", answer=0, under="substituted"),
         "a `single_set` item has only `printed` parts")


def test_printed_parts_count_once(table: Table) -> None:
    row = table.item("F1-p01")
    row["answers"][0]["under"] = "printed"
    assert pa.case_count(row) == 1 + 5
    only(table.broken("F1-p01"), "6 cases")


def test_a_code_item_without_a_slot_needs_a_note(tmp_path) -> None:
    item = {**SELF, "statement": [(MD, "Set `plan`."), (CODE, "n = 1")],
            "solution": [(CODE, "n = 1\nplan = [n]")]}
    audit = pa.compute(make_book(tmp_path, {"F1-p03": item}))
    row = {"form": "program", "single_set": "fixed", "answers": [
        {"what": "plan", "place": "part", "observe": "plan", "under": "printed"}]}
    only(pa.item_errors(audit.items["F1-p03"], row), "`note` must say why")
    assert pa.item_errors(audit.items["F1-p03"], {**row, "note": "the answer is a named list"}) == []


def test_a_deleted_or_edited_answer_is_noticed(table: Table) -> None:
    removed = table.item("F1-p01")["answers"].pop()
    only(table.errors(), "F1-p01: a reviewed field changed after the review was accepted")
    table.item("F1-p01")["answers"].append({**removed, "what": "the verdict"})
    only(table.errors(), "F1-p01: a reviewed field changed after the review was accepted")
    table.item("F1-p01")["answers"][-1] = removed
    assert table.errors() == []


@pytest.mark.parametrize(("name", "change"), [
    ("F1-p01", {"form": "expression"}), ("F1-p01", {"vary": ["a"]}), ("F1-p01", {"sets": 6}),
    ("F1-p01", {"note": "added"}), ("F1-p01", {"forbid": [{"banned": ["for"], "scope": "editor"}]}),
    ("F1-p01", {"single_set": "added"}), ("F1-p01", {"answers": []}),
    ("F1-p03", {"fallback": "another reason"}),
])
def test_the_acceptance_covers_every_reviewed_field(table: Table, name, change) -> None:
    item, row = table.audit.items[name], table.item(name)
    before = row["review_digest"]
    row.update(change)
    assert pa.review_digest(row) != before
    if row["answers"]:
        only(pa._acceptance_errors(item, row), "a reviewed field changed after the review")


def test_the_acceptance_ignores_key_order_and_notices_a_deleted_field(table: Table) -> None:
    row = table.item("F1-p01")
    row["vary"] = row.pop("vary")
    assert table.errors() == []
    del row["forbid"]
    only(table.errors(), "F1-p01: a reviewed field changed after the review was accepted")


def test_a_scored_form_needs_a_scored_part(table: Table) -> None:
    ticked = [{"what": "gaps", "place": "checklist"}]
    only(table.broken("F1-p02", answers=ticked), "F1-p02: no scored part")
    assert table.broken("F1-p02", answers=copy.deepcopy(REVIEWS["F1-p02"]["answers"])) == []
    only(table.broken("F1-p01", drop=("vary", "sets"), single_set="fixed", answers=ticked),
         "F1-p01: no scored part")


@pytest.mark.parametrize(("functions", "ok"), [
    (["rescale"], True), (["shown"], True), (["hidden"], False), (["absent"], False),
])
def test_forbid_scope_names_a_function_of_the_item(tmp_path, functions, ok) -> None:
    extra = "\n\ndef shown(v):\n    return v\n\ndef hidden(v):\n    return v"
    item = {**EXPRESSION, "set": "A", "solution": [(CODE, EXPRESSION["solution"][0][1] + extra)],
            "statement": [*EXPRESSION["statement"], (MD, "You may write a helper named shown.")]}
    found = pa.compute(make_book(tmp_path, {"F1-p02": item})).items["F1-p02"]
    assert found.row["functions"] == ["rescale"]
    row = {**REVIEWS["F1-p02"], "forbid": [{"banned": ["for"], "scope": {"functions": functions}}]}
    errors = pa.item_errors(found, row)
    if ok:
        assert errors == []
    else:
        only(errors, f"`forbid.scope` names {functions[0]!r}, which is not a function of the item")


def test_identical_parts_count_once(table: Table) -> None:
    row = table.item("F1-p01")
    row["answers"][1].update(observe="( gaps )")
    del row["answers"][1]["scalar"]
    assert pa.case_count(row) == 5
    only(table.broken("F1-p01"), "5 cases, fewer than 10")
    row["answers"][1]["under"] = "printed"  # the same expression on other data is another case
    assert pa.case_count(row) == 6


def test_vary_may_not_repeat_a_name(table: Table) -> None:
    only(table.broken("F1-p01", vary=["a", "limit", "a"]), "`vary` repeats 'a'")


@pytest.mark.parametrize("observe", ["limit", "a + b", "np.ones(3)", "[gaps for gaps in a]"])
def test_an_observe_that_reads_nothing_of_the_students_fails(table: Table, observe) -> None:
    only(table.broken("F1-p01", answer=0, observe=observe),
         "answer 'gaps': `observe` reads no name that the student's code binds")


STUDENT = {  # one item with a method, a slot in a tuple, a derived line and a list changed in place
    "type": "drill", "set": "A",
    "statement": [(MD, "Set `total`."), (CODE, (
        "trace = ['a']\nfixed = ['b']\nclass Model:\n    def fit(self):\n        ...\n"
        "low, high = ..., ...\n# YOUR CODE HERE\nafter = low + 1\nfixed.append('c')"))],
    "solution": [(CODE, (
        "trace = ['a']\nfixed = ['b']\nclass Model:\n    def fit(self):\n        return self\n"
        "low, high = 1, 2\ntotal = 3\ntrace.append('d')\nafter = low + 1\nfixed.append('c')"))],
}


@pytest.mark.parametrize(("observe", "ok"), [
    ("total", True), ("Model().fit()", True), ("high", True), ("after", True), ("trace", True),
    ("fixed", False),  # only given lines change it
])
def test_what_counts_as_the_students_name(tmp_path, observe, ok) -> None:
    item = pa.compute(make_book(tmp_path, {"F1-p01": STUDENT})).items["F1-p01"]
    row = {"form": "program", "single_set": "fixed", "answers": [
        {"what": "it", "place": "part", "observe": observe, "under": "printed"}]}
    assert (pa.item_errors(item, row) == []) is ok


def test_a_self_item_has_no_forbid(table: Table) -> None:
    only(table.broken("F1-p03", forbid=[{"banned": ["for"], "scope": "editor"}]),
         "a `self` item has no `forbid`")


def test_unflagged_parts_are_listed_but_do_not_fail(tmp_path) -> None:
    book = make_book(tmp_path)
    paths = [fragment(tmp_path / "1.yaml", tuple(REVIEWS), tuple(CONCEPTS))]
    quiet = pa.check_parity_audit(book, import_files=paths)
    assert quiet.ok and len(pa.check_parity_audit(book).notes) == 1
    raw = yaml.safe_load(paths[0].read_text(encoding="utf-8"))
    raw["items"][0]["answers"].append({"what": "why `gaps` is small", "place": "checklist"})
    write_yaml(paths[0], raw)
    assert pa.check_parity_audit(book, import_files=paths).ok
    report = pa.check_parity_audit(book)
    assert report.ok
    assert report.notes[1].endswith("also has: F1-p01 (gaps)")
    # A flagged part has been looked at.
    row = {"names": ["gaps"], "answers": [
        {"what": "gaps", "place": "part", "observe": "gaps", "enumerable": True},
        {"what": "gaps again", "place": "checklist"}]}
    assert pa.unflagged_parts(row) == []
    # A predicate shows only True.
    row["answers"][0] = {"what": "gaps", "place": "part", "observe": "min(gaps) > 0", "predicate": True}
    assert pa.unflagged_parts(row) == []
    del row["answers"][0]["predicate"]
    assert pa.unflagged_parts(row) == ["gaps"]


@pytest.mark.parametrize(("item", "observed", "warned"), [
    ("F1-p01", ["np.isclose(share, share)", "min(gaps) > 0"], True),
    ("F1-p01", ["share > 0.1", "all(x > 0 for x in gaps)"], True),
    ("F1-p01", ["share > 0", "max(gaps) <= max(a) + max(b)"], False),  # given data
    ("F1-p01", ["share > 0", None], False),  # one part is a value
    ("F1-p02", ["rescale(data, 1).max() == 1"], False),  # a call on the case's arguments
])
def test_items_that_check_only_themselves_are_a_warning(tmp_path, item, observed, warned) -> None:
    book = make_book(tmp_path)
    path = fragment(tmp_path / "1.yaml", tuple(REVIEWS), tuple(CONCEPTS))
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    row = next(row for row in raw["items"] if row["id"] == item)
    for part, text in zip(row["answers"], observed, strict=False):
        if text is not None:
            part.update(observe=text, predicate=True)
    write_yaml(path, raw)
    assert pa.check_parity_audit(book, import_files=[path]).ok
    report = pa.check_parity_audit(book)
    assert report.ok
    text = f"every part is a predicate over the student's own names, tied to no data: {item}"
    assert report.warnings == ([text] if warned else [])


def test_given_code_that_the_solution_writes_differently_is_still_given(tmp_path) -> None:
    item = {"type": "drill", "set": "A",
            "statement": [(MD, "# p01"), (CODE, "v = [1, 2]\n# YOUR CODE HERE\nkept = ...")],
            "solution": [(CODE, "v = [1.0, 2.0]\nkept = v[0]")]}
    audit = pa.compute(make_book(tmp_path, {"F1-p01": item}))
    part = {"what": "kept", "place": "part", "under": "printed", "predicate": True}
    tied, loose = ({"answers": [{**part, "observe": text}]} for text in ("kept in v", "kept > 0"))
    assert not pa.only_self_consistent(audit.items["F1-p01"], tied)
    assert pa.only_self_consistent(audit.items["F1-p01"], loose)


def test_an_item_that_was_never_accepted(table: Table) -> None:
    del table.item("F1-p02")["review_digest"]
    only(table.errors(), "F1-p02: not accepted yet: run --accept F1-p02")


# --- the Set B and C rules ----------------------------------------------------------------------


def test_enumerable_parts_in_hidden_sets(table: Table) -> None:
    only(table.broken("F1-p01", answer=0, enumerable=True), "Set B", "make it a `checklist` line")
    del table.item("F1-p01")["answers"][0]["enumerable"]
    table.broken("F1-p01")
    # A function's label on other data may be observed; on the statement's own data it may not.
    assert table.broken("F1-p02", answer=0, enumerable=True) == []
    table.item("F1-p02")["answers"].append(
        {"what": "rescale", "place": "part", "observe": "rescale(v, top)", "under": "substituted"})
    only(table.broken("F1-p02", answer=0, under="printed"), "Set C", "under the printed data")


def test_a_printed_scalar_in_hidden_sets_must_be_a_predicate(table: Table) -> None:
    row = table.item("F1-p01")
    row["sets"] = 10
    only(table.broken("F1-p01", answer=1, under="printed"), "a `scalar` part under the printed data")
    assert table.broken("F1-p01", answer=1, predicate=True, observe="share > 0") == []


def test_set_a_has_neither_rule_nor_a_leak_check(tmp_path) -> None:
    audit = pa.compute(make_book(tmp_path, {"F1-p01": {**PROGRAM, "set": "A"}}))
    row = {**copy.deepcopy(REVIEWS["F1-p01"]), "note": "0.10345"}
    row["answers"][0].update(enumerable=True, observe="gaps.sum() / 29")
    row["answers"][1].update(scalar=True, under="printed")
    row["sets"] = 9
    assert pa.item_errors(audit.items["F1-p01"], row) == []


# --- leaks --------------------------------------------------------------------------------------

LEAKS = {"F1-p01": ("0.10345", "gaps.sum() / 29", "np.abs(a - b)", "diverges", "scaled_rows"),
         "F1-p02": ("53", "v / v.max()", "ArithmeticError")}


@pytest.mark.parametrize("name", ["F1-p01", "F1-p02"])  # a Set B and a Set C item
@pytest.mark.parametrize("field", ["note", "fallback", "single_set"])
def test_a_planted_leak_in_each_reason(table: Table, name, field) -> None:
    for text in LEAKS[name]:
        for planted in (f"Because `{text}` is what comes out", f"It is {text} in the end"):
            errors = table.broken(name, **{field: planted})
            if text == "ArithmeticError" and "`" not in planted:
                continue  # a plain word of prose, not code
            assert any(f"leak in {field}" in error for error in errors), (planted, errors)


@pytest.mark.parametrize(("name", "field", "text"), [
    ("F1-p01", "what", "gaps, which is `np.abs(a - b)`"), ("F1-p01", "what", "share (0.8125)"),
    ("F1-p01", "observe", "gaps - np.abs(a - b)"), ("F1-p01", "observe", "gaps * 47"),
    ("F1-p01", "observe", "scaled_rows"), ("F1-p01", "strict", "diverges"),
    ("F1-p02", "what", "rescale: v / v.max() * top"),
    ("F1-p02", "observe", "rescale(np.array([1.0, 53.0]), 1)"),
    ("F1-p02", "raises", "ArithmeticError"), ("F1-p02", "strict", "`v / v.max()`"),
])
def test_a_planted_leak_in_each_answer_field(table: Table, name, field, text) -> None:
    errors = table.broken(name, answer=0, **{field: text})
    assert any(f"leak in answers.{field}" in error for error in errors), errors


def test_a_planted_leak_in_forbid_and_vary(table: Table) -> None:
    banned = [{"banned": ["scaled_rows"], "scope": "editor"}]
    only(table.broken("F1-p01", forbid=banned), "leak in forbid.banned: name `scaled_rows`")
    scoped = [{"banned": ["for"], "scope": {"functions": ["scaled_rows"]}}]
    errors = table.broken("F1-p01", forbid=scoped)
    assert any("leak in forbid.scope: name `scaled_rows`" in error for error in errors), errors
    errors = table.broken("F1-p01", drop=("forbid",), vary=["a", "scaled_rows"])
    assert any("leak in vary: name `scaled_rows`" in error for error in errors), errors


@pytest.mark.parametrize(("text", "source"), [
    ("Show that it diverges.", "F1-p01"), ("Compute `gaps.sum() / 29`.", "F1-p01"),
    ("Divide by 29.", "F1-p01"), ("Scale by v / v.max() first.", "F1-p02"),
    ("Try 53 rows.", "F1-p02"),
])
def test_a_planted_leak_in_a_concept_task(table: Table, text, source) -> None:
    table.concept("beta-idea")["task"] = text
    errors = table.errors()
    assert errors and all("concept beta-idea" in error and "leak in task" in error
                          and f"the solution of {source} " in error for error in errors), errors


def test_the_literal_parts_of_an_f_string_are_evidence() -> None:
    evidence = pa.Evidence([pa.Cell(CODE, "x = ...")], [pa.Cell(CODE, (
        "x = 2\nverdict = f'overfits after {x} epochs: {x:.4f}'\nprint(f'gap widens {x}')\n"
        "bare = f' - {x}, {x}'"))])
    assert set(evidence.strings) == {"overfits after", "epochs:", "gap widens"}
    assert pa.find_leaks("The model overfits after a while.", evidence)
    assert pa.find_leaks("It prints `'gap widens'`.", evidence)
    assert pa.find_leaks("x == 1", evidence) == []


def test_the_stem_of_a_built_name_is_no_word_of_prose() -> None:
    evidence = pa.Evidence([pa.Cell(CODE, "x = ...")],
                           [pa.Cell(CODE, "x = [f'layer{i}' for i in 'ab']\ny = f'layer norm {x}'")])
    assert pa.find_leaks("Trace one layer.", evidence) == []
    assert pa.find_leaks("It is `'layer'`.", evidence) == ["literal 'layer'"]
    assert pa.find_leaks("Use layer norm here.", evidence)


def test_a_leak_ignores_layout_quotes_and_number_format(table: Table) -> None:
    evidence = table.audit.items["F1-p01"].evidence
    for text in ("gaps.sum()/29.0", "(gaps.sum()) / 29", '"diverges"', "x = 'diverges'", "1.0345e-1"):
        assert pa.find_leaks(text, evidence), text


@pytest.mark.parametrize(("name", "text", "test"), [
    ("F1-p01", "gaps", False), ("F1-p01", "share", False), ("F1-p01", "verdict", False),  # names
    ("F1-p02", "rescale", False), ("F1-p02", "rescale(data, 1)", False),  # functions; the literal 1
    ("F1-p01", "gaps * 1 + 0", False),
    ("F1-p01", "abs(gaps).min() < 1e-9", False), ("F1-p01", "gaps.max() <= 1e-5", False),
    ("F1-p01", "np.allclose(gaps, gaps, atol=1e-5, rtol=1e-9)", False),  # tolerances
    ("F1-p01", "abs(gaps - np.abs(b - a)).max() < 1e-9", True),  # a solution assert, as a test
    ("F1-p01", "np.linalg.norm(gaps)", False),  # a library's own name
    ("F1-p01", "The readings `a` and `b` differ by 3.5 at most", False),  # the statement's own words
    ("F1-p01", "[row for row in gaps]", False),
])
def test_each_exemption_passes(table: Table, name, text, test) -> None:
    assert pa.find_leaks(text, table.audit.items[name].evidence, test=test) == []


@pytest.mark.parametrize(("text", "test"), [
    ("abs(gaps - np.abs(b - a)).max() < 1e-9", False),  # the same assert, not as a test
    ("np.isclose(share, 0.10345, atol=1e-5, rtol=0)", True),  # it holds a solution-only literal
    ("share < 0.10345", True),  # a comparison bound that is no tolerance
    ("abs(gaps - np.abs(a - b)).max() < 1e-9", True),  # an expression no assert holds
    ("gaps + 1e-9", False),  # a tolerance that is not used as one
    ("np.isclose(share, 1, atol=0.10345)", False),
])
def test_the_edge_of_each_exemption_fails(table: Table, text, test) -> None:
    assert pa.find_leaks(text, table.audit.items["F1-p01"].evidence, test=test)


def test_a_predicate_may_match_an_assert_through_the_table(table: Table) -> None:
    observe = "abs(gaps - np.abs(b - a)).max() < 1e-9"
    table.item("F1-p01")["sets"] = 10
    only(table.broken("F1-p01", answer=0, observe=observe), "leak in answers.observe")
    assert table.broken("F1-p01", answer=0, predicate=True, under="printed") == []
    assert table.broken("F1-p01", answer=0, drop=("predicate",), invariant=True) == []


# --- concepts -----------------------------------------------------------------------------------


@pytest.mark.parametrize(("change", "fragment"), [
    ({"notebook": "review.ipynb"}, "not in the unit's ordered lesson"),
    ({"notebook": "lessons/03-none.ipynb"}, "not in the unit's ordered lesson"),
    ({"cell": "nope"}, "is missing"),
    ({"heading": "Alpha"}, "does not open with the heading"),
    ({"cell": "01-first-3", "heading": "Late heading"}, "does not open with the heading"),
    ({"tryit": "both"}, "`tryit` must be"),
    ({"task": "one\ntwo"}, "one line"),
    ({"task": ""}, "missing or not text: task"),
    ({"shares_cell_with": "beta-idea"}, "`shares_cell_with` is ['beta-idea']"),
    ({"extra": "x"}, "unknown field 'extra'"),
])
def test_each_concept_failure(table: Table, change, fragment) -> None:
    table.concept("alpha-idea").update(change)
    only(table.errors(), "concept alpha-idea (F1-alpha)", fragment)


def test_two_concepts_at_one_cell_must_say_so(table: Table) -> None:
    del table.concept("beta-idea")["shares_cell_with"]
    only(table.errors(), "concept beta-idea", "['gamma-idea']")


def test_a_cell_id_that_is_not_unique(tmp_path) -> None:
    book = make_book(tmp_path)
    table = Table(book)
    path = book / "units/01-F1-alpha/lessons/01-first.ipynb"
    path.write_text(path.read_text(encoding="utf-8").replace("01-first-3", "01-first-1"),
                    encoding="utf-8")
    only(table.errors(), "concept alpha-idea", "is not unique")


def test_concept_sessions_must_agree(tmp_path) -> None:
    sessions = {"alpha-idea": 2, "beta-idea": 1, "gamma-idea": 1}
    table = Table(make_book(tmp_path, manifest={"concept_sessions": sessions}))
    only(table.errors(), "concept alpha-idea", "concept_sessions", "lessons/02-second.ipynb")


def test_a_bridge_notebook_does_not_shift_the_sessions(tmp_path) -> None:
    sessions = {"alpha-idea": 1, "beta-idea": 1, "gamma-idea": 1}
    book = make_book(tmp_path, manifest={"concept_sessions": sessions})
    write_notebook(book / "units/01-F1-alpha/lessons/00-bridge.ipynb", "bridge", [(MD, "# Bridge")])
    assert not Table(book).errors()


def test_a_program_tryit_needs_portable_code(table: Table) -> None:
    table.concept("gamma-idea")["tryit"] = "program"
    only(table.errors(), "concept gamma-idea", "package-bound", "`note`")


def test_a_program_tryit_beside_package_bound_practice_needs_a_reason(table: Table) -> None:
    """The practice needs torch, and the idea itself is plain Python (python-inheritance)."""
    row = table.concept("gamma-idea")
    row.update(tryit="program", note="Classes are plain Python; only the practice uses torch.")
    assert table.errors() == []
    for empty in ("", "  ", 3):
        row["note"] = empty
        assert any("concept gamma-idea" in error and "`note`" in error for error in table.errors()), empty
    row["note"] = "Divide by 29."
    only(table.errors(), "concept gamma-idea", "leak in note")


def test_a_concept_note_is_only_for_that_case(table: Table) -> None:
    table.concept("alpha-idea")["note"] = "Plain Python."  # its practice is portable already
    only(table.errors(), "concept alpha-idea", "`note` is only for")


# --- the file and the command line --------------------------------------------------------------


def test_write_keeps_reviewed_fields_and_accept_finishes_a_review(tmp_path) -> None:
    book = make_book(tmp_path)
    assert pa.check_parity_audit(book, write=True).ok
    path = book / pa.AUDIT_PATH
    table = yaml.safe_load(path.read_text(encoding="utf-8"))
    row = next(row for row in table["units"][0]["items"] if row["id"] == "F1-p03")
    row.update(REVIEWS["F1-p03"], kind="stale")
    path.write_text(yaml.safe_dump(table, sort_keys=False), encoding="utf-8")

    only(pa.check_parity_audit(book, accept_item="F1-p03").errors, "run --write first")
    assert pa.check_parity_audit(book, write=True).ok
    assert pa.check_parity_audit(book, accept_item="F1-p03").ok
    text = path.read_text(encoding="utf-8")
    assert not [e for e in pa.check_parity_audit(book).errors if e.startswith("F1-p03")]
    assert pa.check_parity_audit(book, write=True).ok
    assert path.read_text(encoding="utf-8") == text  # a second write changes nothing


def test_accept_refuses_unfinished_unknown_and_unreviewed_kinds(table: Table) -> None:
    table.item("F1-p01")["sets"] = 1
    only(pa.accept(table.audit, table.table, "F1-p01"), "F1-p01: 2 cases")
    only(pa.accept(table.audit, table.table, "F1-p77"), "no such item")
    only(pa.accept(table.audit, table.table, "F1-p04"), "needs no review")


def test_a_dropped_row_is_reported(table: Table) -> None:
    table.table["units"][0]["items"].append({"id": "F1-p99", "form": "self"})
    fresh, notes = pa.merged(table.audit, table.table)
    assert notes == ["dropped F1-p99: no manifest has it"]
    assert "F1-p99" not in pa.render(fresh)


# --- fragments ----------------------------------------------------------------------------------


def fragment(path: Path, items: tuple[str, ...] = (), concepts: tuple[str, ...] = (), **extra) -> Path:
    write_yaml(path, {"items": [{"id": name, **copy.deepcopy(REVIEWS[name])} for name in items],
                      "concepts": [{"concept": name, **CONCEPTS[name]} for name in concepts], **extra})
    return path


def edit(path: Path, section: str, row: int, **changes) -> Path:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    raw[section][row].update(changes)
    write_yaml(path, raw)
    return path


def test_fragments_are_checked_alone_then_merged_and_accepted(tmp_path) -> None:
    book = make_book(tmp_path)
    pa.check_parity_audit(book, write=True)
    before = (book / pa.AUDIT_PATH).read_bytes()
    one_ = fragment(tmp_path / "1.yaml", ("F1-p01",), ("alpha-idea",))
    two = fragment(tmp_path / "2.yaml", ("F1-p02", "F1-p03"), ("beta-idea", "gamma-idea"))
    for path in (one_, two):
        report = pa.check_parity_audit(book, fragment=path)
        assert report.ok, report.errors
    assert (book / pa.AUDIT_PATH).read_bytes() == before  # a check writes nothing

    report = pa.check_parity_audit(book, import_files=[one_, two])
    assert report.ok, report.errors
    assert report.notes == ["imported and accepted 3 items, imported 3 concepts"]
    assert pa.check_parity_audit(book).ok


@pytest.mark.parametrize(("section", "row", "change", "error"), [
    ("items", 0, {"note": "it is 0.10345"}, "leak in note"), ("items", 0, {"sets": 1}, "2 cases"),
    ("concepts", 0, {"cell": "nope"}, "is missing"),
    ("concepts", 0, {"task": "Divide by 29."}, "leak in task"),
])
def test_an_import_with_any_erroneous_row_writes_nothing(tmp_path, section, row, change, error) -> None:
    book = make_book(tmp_path)
    pa.check_parity_audit(book, write=True)
    before = (book / pa.AUDIT_PATH).read_bytes()
    good = fragment(tmp_path / "1.yaml", ("F1-p02",))
    bad = edit(fragment(tmp_path / "2.yaml", ("F1-p01",), ("alpha-idea",)), section, row, **change)
    only(pa.check_parity_audit(book, fragment=bad).errors, error)
    report = pa.check_parity_audit(book, import_files=[good, bad])
    assert not report.ok and report.notes == ["nothing was imported"]
    only(report.errors, error)
    assert (book / pa.AUDIT_PATH).read_bytes() == before


def test_an_import_replaces_a_row_and_keeps_the_others(tmp_path) -> None:
    book = make_book(tmp_path)
    pa.check_parity_audit(book, import_files=[fragment(tmp_path / "1.yaml", ("F1-p01", "F1-p02"))])
    path = edit(fragment(tmp_path / "2.yaml", ("F1-p01",)), "items", 0, sets=7)
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    del raw["items"][0]["forbid"]
    write_yaml(path, raw)
    assert pa.check_parity_audit(book, import_files=[path]).ok
    rows = {row["id"]: row for row in pa.load_table(book)["units"][0]["items"]}
    assert rows["F1-p01"]["sets"] == 7 and "forbid" not in rows["F1-p01"]
    assert rows["F1-p02"]["sets"] == 10 and "review_digest" in rows["F1-p02"]


@pytest.mark.parametrize(("text", "expected"), [
    ("items: [{id: F1-p99, form: self}]", "unknown id 'F1-p99'"),
    ("concepts: [{concept: delta, tryit: answer}]", "unknown concept 'delta'"),
    ("items: [{form: self}]", "unknown id None"),
    ("items: [{id: F1-p03, form: self}, {id: F1-p03, form: self}]", "duplicate id 'F1-p03'"),
    ("concepts: [{concept: beta-idea}, {concept: beta-idea}]", "duplicate concept 'beta-idea'"),
    ("items: [{id: F1-p03, form: self, form: program}]", "repeated key 'form'"),
    ("items: [{id: F1-p04, form: self}]", "a `mc` item takes no review"),
    ("items: [{id: F1-p03, kind: code}]", "not a reviewed field: kind"),
    ("items: [{id: F1-p03, review_digest: x, reviewed: y}]",
     "not a reviewed field: review_digest, reviewed"),
    ("rows: []", "`items` and `concepts`, and nothing else"),
    ("items: {F1-p03: {form: self}}", "`items` must be a list of rows"),
    ("items: [", "cannot read fragment"),
])
def test_an_unusable_fragment_imports_nothing(tmp_path, text, expected) -> None:
    book = make_book(tmp_path)
    good = fragment(tmp_path / "good.yaml", ("F1-p01",))
    bad = tmp_path / "bad.yaml"
    bad.write_text(text, encoding="utf-8")
    only(pa.check_parity_audit(book, fragment=bad).errors, expected)
    only(pa.check_parity_audit(book, import_files=[good, bad]).errors, expected)
    assert not (book / pa.AUDIT_PATH).exists()


def test_one_id_in_two_fragments_fails(tmp_path) -> None:
    book = make_book(tmp_path)
    paths = [fragment(tmp_path / f"{n}.yaml", ("F1-p01",), ("alpha-idea",)) for n in (1, 2)]
    errors = pa.check_parity_audit(book, import_files=paths).errors
    assert len(errors) == 2 and all("duplicate" in error and "2.yaml" in error for error in errors)
    assert not (book / pa.AUDIT_PATH).exists()


def test_a_leak_in_a_fragment_is_found(tmp_path) -> None:
    path = edit(fragment(tmp_path / "1.yaml", ("F1-p01",)), "items", 0, note="it is 0.10345")
    only(pa.check_parity_audit(make_book(tmp_path), fragment=path).errors, "leak in note")


def test_the_documented_fragment_has_the_right_shape(tmp_path) -> None:
    lines = pa.__doc__.split("\n    items:\n", 1)[1].split("\n\n", 1)[0].splitlines()
    raw = yaml.safe_load("items:\n" + "\n".join(line[4:] for line in lines))
    assert set(raw) == {"items", "concepts"}
    for row in raw["items"]:
        assert set(row) <= {"id", *pa.REVIEWED_ITEM}
        for number, answer in enumerate(row["answers"]):
            assert pa._answer_errors(number, answer, row["form"]) == []
    assert all(set(row) <= {"concept", *pa.REVIEWED_CONCEPT} for row in raw["concepts"])


def _registered(book: Path) -> Path:
    """The structure `py4kids-tools aio` requires of a registered book."""
    write_yaml(book.parent / "books.yaml", {"books_version": 2, "books": [
        {"id": "aio-ml", "number": 4, "root": "aio-ml", "depends_on": [], "content_model": "aio",
         "aio_round": 1}]})
    for name in ("syllabus.md", "curriculum/course-schedule.yaml", "curriculum/coverage-map.yaml",
                 "curriculum/material-inventory.yaml", "curriculum/official-topics.yaml",
                 "curriculum/source-manifest.yaml", "mocktests/blueprint.yaml",
                 "docs/course-structure.md", "reference/.gitkeep"):
        (book / name).parent.mkdir(parents=True, exist_ok=True)
        (book / name).write_text("", encoding="utf-8")
    return book.parent


def test_the_real_command_line(tmp_path) -> None:
    repo = _registered(make_book(tmp_path))

    def run(*arguments: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "tools.cli", "aio", "--root", str(repo), "--book", "aio-ml",
             "parity-audit", *arguments], cwd=ROOT, capture_output=True, text=True, check=False)

    missing = run()
    assert missing.returncode == 1 and "parity-audit.yaml is missing: run --write" in missing.stderr
    written = run("--write")
    assert written.returncode == 0, written.stderr
    assert "5 items (3 code, 1 mc, 1 package-bound), 3 concepts" in written.stdout
    checked = run()
    assert checked.returncode == 1
    assert checked.stderr.count("not reviewed") == 6 and "FAIL parity-audit" in checked.stderr
    assert run("--accept", "F1-p01").returncode == 1
    assert run("--write", "--observe").returncode == 2  # one action at a time
    path = str(fragment(tmp_path / "1.yaml", tuple(REVIEWS), tuple(CONCEPTS)))
    assert run("--check-fragment", path).returncode == 0
    imported = run("--import", path)
    assert imported.returncode == 0, imported.stderr
    assert run().returncode == 0
    assert "parity-audit" in SUBCOMMANDS


def _reviewed(tmp_path: Path, *solution: str) -> Path:
    """A book whose table passes, with the given code as the solution of the self-checked item."""
    cells = [(CODE, "plan = 'B'"), *((CODE, source) for source in solution)]
    book = make_book(tmp_path, {**ITEMS, "F1-p03": {**SELF, "solution": cells}})
    path = fragment(tmp_path / "all.yaml", tuple(REVIEWS), tuple(CONCEPTS))
    report = pa.check_parity_audit(book, import_files=[path])
    assert report.ok, report.errors
    return book


def _report(book: Path) -> dict:
    return yaml.safe_load((book.parent / "build/parity-audit/aio-ml.yaml").read_text(encoding="utf-8"))


def test_observe_writes_a_private_report_without_values(tmp_path) -> None:
    book = _reviewed(tmp_path, "import inspect\n\ndef f():\n    return 7135\n\ns = inspect.getsource(f)",
                     "raise LookupError('7135')")
    public = (book / pa.AUDIT_PATH).read_bytes()
    report = pa.check_parity_audit(book, observe=True)
    assert report.ok, report.errors
    found = _report(book)
    assert found["F1-p01"]["outcome"] == "ran"
    assert found["F1-p01"]["observed"]["gaps"]["shape"] == [2]
    assert found["F1-p03"] == {"outcome": "raised LookupError"}  # past inspect.getsource
    assert "7135" not in str(found)
    assert (book / pa.AUDIT_PATH).read_bytes() == public


def test_observe_refuses_a_table_that_does_not_pass(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(pa, "observe_item", lambda *_args, **_kwargs: pytest.fail("a solution ran"))
    book = make_book(tmp_path)
    for prepare in (lambda: None, lambda: pa.check_parity_audit(book, write=True)):
        prepare()
        report = pa.check_parity_audit(book, observe=True)
        assert not report.ok and "--observe needs a table that passes" in report.errors[0]
    assert not (book.parent / "build").exists()


def test_observe_runs_in_a_disposable_copy(tmp_path) -> None:
    book = _reviewed(tmp_path, "import os, pathlib\npathlib.Path('scratch.txt').write_text('x')",
                     "pathlib.Path('p03.ipynb').unlink()\nhere = os.getcwd()\n"
                     "assert here.endswith('units/01-F1-alpha/practice')\n"
                     f"assert not here.startswith({str(tmp_path / 'repo')!r})\n"
                     f"assert not os.environ['AIO_BOOK_ROOT'].startswith({str(tmp_path / 'repo')!r})")
    before = {path: path.read_bytes() for path in book.rglob("*") if path.is_file()}
    assert pa.check_parity_audit(book, observe=True).ok
    assert _report(book)["F1-p03"]["outcome"] == "ran"
    assert {path: path.read_bytes() for path in book.rglob("*") if path.is_file()} == before


@pytest.mark.parametrize(("end", "outcome"), [
    ("time.sleep(300)", "timeout after 5 s"), ("os._exit(1)", "the kernel died"),
])
def test_no_process_of_a_run_survives_it(tmp_path, end, outcome) -> None:
    """The child ignores a polite stop, and a kernel that dies by itself leaves it behind."""
    mark = tmp_path / "child.pid"
    book = make_book(tmp_path, {**ITEMS, "F1-p03": {**SELF, "solution": [(CODE, (
        "import os, signal, subprocess, time\nchild = subprocess.Popen(['sleep', '300'], preexec_fn="
        "lambda: signal.signal(signal.SIGTERM, signal.SIG_IGN))\n"
        f"with open({str(mark)!r}, 'w') as handle:\n    handle.write(str(child.pid))\n{end}"))]}})
    item = pa.compute(book).items["F1-p03"]
    assert pa.observe_item(book, item, ["plan"], timeout=5) == {"outcome": outcome}
    child = int(mark.read_text(encoding="utf-8"))
    stat = Path(f"/proc/{child}/stat")
    for _ in range(50):
        # A killed child that nobody has reaped yet is a zombie.
        if not stat.exists() or stat.read_text(encoding="utf-8").rsplit(")", 1)[1].split()[0] == "Z":
            return
        time.sleep(0.1)
    os.kill(child, signal.SIGKILL)
    pytest.fail("the child process survived the run")


def test_the_private_report_is_git_ignored() -> None:
    probe = subprocess.run(["git", "check-ignore", "-q", "build/parity-audit/aio-ml.yaml"], cwd=ROOT,
                           check=False)
    assert probe.returncode == 0


# --- the real books -----------------------------------------------------------------------------


@pytest.mark.parametrize("book", ["aio-ml", "aio-dl"])
def test_the_committed_table_is_current(book: str) -> None:
    """Rows, computed fields and the inventory match the notebooks; reviews are the check's job."""
    audit = pa.compute(ROOT / book)
    table = pa.load_table(ROOT / book)
    assert table is not None
    fresh, notes = pa.merged(audit, table)
    assert notes == [] and fresh == table, f"run: py4kids-tools aio --book {book} parity-audit --write"


def test_the_first_lines_of_the_tables_are_the_ones_in_both_repositories() -> None:
    """The books are the same in py4aio, so `--write` may not change a line that names the tools' place."""
    for book in ("aio-ml", "aio-dl"):
        assert (ROOT / book / pa.AUDIT_PATH).read_text(encoding="utf-8").startswith(pa.HEADER), book
