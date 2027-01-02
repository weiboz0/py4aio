"""Program cases (plan aio-006 Phase A): the shared module `case_program`."""

from __future__ import annotations

import ast
import importlib
import json
import os
import subprocess
import sys
from fractions import Fraction
from pathlib import Path
from typing import Any

import case_program_items as pilot
import numpy as np
import pandas as pd
import pytest
from conftest import ROOT

from tools.aio import case_program as cp
from tools.aio import parity_audit as pa
from tools.aio.cases import PRELOAD

VECTORS = json.loads(
    (ROOT / "runner/test/fixtures/case_program_vectors.json").read_text(encoding="utf-8"))
VALUES = {"np": np, "pd": pd, "Fraction": Fraction}


def value_of(source: str) -> Any:
    return eval(source, dict(VALUES))


def submission(editor: str, given: str = "", starter: dict[str, str] | None = None) -> cp.Submission:
    return cp.Submission(given, editor, tuple(
        cp.Placeholder(name, source) for name, source in (starter or {}).items()))


def grade(sub: cp.Submission, *cases: dict[str, Any], hooks: cp.Hooks | None = None
          ) -> dict[tuple[int, int], cp.Outcome]:
    return {(number, outcome.index): outcome
            for number, outcome in cp.evaluate(sub, cases, hooks)}


def printed(*observe: str, **flags: Any) -> dict[str, Any]:
    return {"set": 1, "parts": [{"index": index, "observe": text, **flags}
                                for index, text in enumerate(observe)]}


def one(editor: str, observe: str, *, given: str = "", starter: dict[str, str] | None = None,
        **flags: Any) -> cp.Outcome:
    return grade(submission(editor, given, starter), printed(observe, **flags))[1, 0]


# --- the module stands alone ---------------------------------------------------------------------


def test_the_module_needs_the_standard_library_only(tmp_path: Path) -> None:
    source = Path(cp.__file__).read_text(encoding="utf-8")
    imported = {alias.name.split(".")[0] for node in ast.walk(ast.parse(source))
                if isinstance(node, ast.Import) for alias in node.names}
    imported |= {node.module.split(".")[0] for node in ast.walk(ast.parse(source))
                 if isinstance(node, ast.ImportFrom)}
    assert imported <= sys.stdlib_module_names
    (tmp_path / "case_program.py").write_text(source, encoding="utf-8")
    script = (
        "import sys\n"
        "sys.modules['numpy'] = sys.modules['pandas'] = None\n"  # neither can be imported
        "import case_program as cp\n"
        "case = {'set': 1, 'parts': [{'index': 0, 'observe': 'x'}]}\n"
        "print(list(cp.evaluate(cp.Submission('', 'x = [1, 2.0]'), [case]))[0][1].text)\n")
    done = subprocess.run([sys.executable, "-c", script], cwd=tmp_path, capture_output=True,
                          text=True, check=True, env={"PATH": os.environ["PATH"]})
    assert done.stdout.strip() == "number[2] [1, 2]"


def test_it_lies_in_the_runner_and_has_two_names() -> None:
    """tools/aio/case_program.py only loads it (plan sep-003); whichever module is asked for first."""
    assert Path(cp.__file__) == ROOT / "runner/py/case_program.py"
    script = ("import sys\nimport {first}\nfrom tools.aio import case_program as cp, parity_audit\nimport case_program\n"
              "assert case_program is cp is parity_audit.case_program is sys.modules['tools.aio.case_program']\n"
              "assert cp.Submission.__module__ == cp.__name__ == 'tools.aio.case_program'\n")
    for first in ("tools.aio.case_program", "tools.aio.cases"):
        subprocess.run([sys.executable, "-c", script.format(first=first)], cwd=ROOT, check=True)


@pytest.mark.parametrize("first, second", [
    ("import case_program as a", "from tools.aio import case_program as b"),
    ("from tools.aio import case_program as b", "import case_program as a")], ids=["plain first", "package first"])
def test_it_is_one_module_in_either_order_with_the_runner_on_the_path(first: str, second: str) -> None:
    script = (f"import sys\nsys.path.insert(0, {str(ROOT / 'runner/py')!r})\n{first}\n{second}\n"
              "assert a is b and a.Case is b.Case and sys.modules['case_program'] is sys.modules['tools.aio.case_program']\n"
              "from tools.aio import cases, parity_audit\nassert cases.cp is parity_audit.case_program is a\n")
    subprocess.run([sys.executable, "-c", script], cwd=ROOT, check=True)


@pytest.mark.parametrize("broken", [None, "HALF = 1\nraise RuntimeError('half')\n"], ids=["missing", "failing"])
@pytest.mark.parametrize("other", [False, True], ids=["no other", "another of that name"])
def test_a_failed_load_leaves_nothing_and_can_be_tried_again(tmp_path: Path, broken: str | None, other: bool) -> None:
    for name in ("tools/__init__.py", "tools/aio/__init__.py"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("")
    (tmp_path / "tools/aio/case_program.py").write_text((ROOT / "tools/aio/case_program.py").read_text())
    grader = tmp_path / "runner/py/case_program.py"
    grader.parent.mkdir(parents=True)
    if broken:
        grader.write_text(broken)
    script = f"""
import sys, types
sys.path.insert(0, {str(tmp_path)!r})
before = sys.modules["case_program"] = types.ModuleType("case_program") if {other} else None
if before is None:
    del sys.modules["case_program"]
for _ in range(2):  # the second try fails as the first did
    try:
        from tools.aio import case_program
    except (FileNotFoundError, RuntimeError):
        pass
    else:
        raise SystemExit("a half module was given")
    assert sys.modules.get("case_program") is before and "tools.aio.case_program" not in sys.modules
open({str(grader)!r}, "w").write("WHOLE = True  # now it is right\\n")
from tools.aio import case_program
assert case_program.WHOLE and sys.modules["case_program"] is case_program
"""
    subprocess.run([sys.executable, "-I", "-c", script], cwd=tmp_path, check=True)


def test_a_worker_process_has_it_from_the_preloaded_module() -> None:
    """As `cases.supervise` starts one, with its list. A failed preload is silent in Python, and `exec` imports nothing
    itself, so what the worker finds here came with the preload."""
    work = ("import sys\ncp = sys.modules['case_program']\nassert cp is sys.modules['tools.aio.case_program']\n"
            "case = {'set': 1, 'parts': [{'index': 0, 'observe': 'x'}]}\n"
            "print(list(cp.evaluate(cp.Submission('', 'x = [1, 2.0]'), [case]))[0][1].text, flush=True)\n")
    script = ("import multiprocessing, sys\ncontext = multiprocessing.get_context('forkserver')\n"
              f"context.set_forkserver_preload({list(PRELOAD)!r})\n"
              "worker = context.Process(target=exec, args=(sys.argv[1],))\nworker.start()\nworker.join()\n"
              "sys.exit(worker.exitcode)\n")
    done = subprocess.run([sys.executable, "-c", script, work], cwd=ROOT, capture_output=True, text=True, check=True)
    assert done.stdout.strip() == "number[2] [1, 2]"


def test_the_audit_uses_this_definition_of_a_slot() -> None:
    assert pa.slots_of is cp.slots_of
    assert pa.Slot is cp.Slot
    with pytest.raises(pa.AuditError, match="code cell does not parse"):
        pa.parse_code("x = (")


# --- Given and editor ----------------------------------------------------------------------------


def test_a_slot_inside_a_cell_with_data_splits_that_cell() -> None:
    split = cp.split_statement(
        ["import numpy as np", "a = np.arange(3)  # data\nb = [\n    1,\n]\n\n# (a)\ngaps = ...",
         "limit = 3.5\n# YOUR CODE HERE"],
        ["import numpy as np\na = np.arange(3)\nb = [1]\ngaps = a", "limit = 3.5"])
    assert split.given == "import numpy as np\n\na = np.arange(3)  # data\nb = [\n    1,\n]\n"
    assert split.editor == "# (a)\ngaps = ...\n\nlimit = 3.5\n# YOUR CODE HERE\n"
    assert split.placeholders == (cp.Placeholder("gaps", "..."),)


@pytest.mark.parametrize(("cell", "editor"), [
    ("x = 1\n# YOUR CODE HERE", "# YOUR CODE HERE\n"),
    ("x = 1\n# write your implementation here", "# write your implementation here\n"),
    ("x = 1\ny = ...", "y = ...\n"),
    ("x = 1\ny, z = ..., ...", "y, z = ..., ...\n"),
    ("x = 1\ndef f(v):\n    '''Doc.'''\n    ...", "def f(v):\n    '''Doc.'''\n    ...\n"),
    ("x = 1\n@staticmethod\ndef f(v):\n    raise NotImplementedError",
     "@staticmethod\ndef f(v):\n    raise NotImplementedError\n"),
    ("x = 1\nshare = 0", "share = 0\n"),  # the solution writes it differently
])
def test_each_slot_style_starts_the_editor(cell: str, editor: str) -> None:
    split = cp.split_statement([cell], ["x = 1\ny = z = 2\nshare = 0.5"])
    assert (split.given, split.editor) == ("x = 1\n", editor)


def test_a_statement_without_a_slot_is_all_given() -> None:
    split = cp.split_statement(["%matplotlib inline\nx = 1", "print(x)"], ["x = 1"])
    assert (split.given, split.editor, split.placeholders) == ("x = 1\n\nprint(x)\n", "", ())


@pytest.mark.parametrize("line", ["x = 1; y = ...", "x = [\n1]; y = ..."])
def test_a_statement_on_a_slots_line_goes_to_the_editor(line: str) -> None:
    split = cp.split_statement([f"w = 0\n{line}"], ["w = 0; x = 1; y = 2"])
    assert (split.given, split.editor) == ("w = 0\n", f"{line}\n")


def test_placeholders_are_what_the_starter_holds() -> None:
    split = cp.split_statement(
        ["n = 0\nX_tr, y_tr = ..., ...\nrate = compute(3)\n\nclass Model:\n    def fit(self):\n        ..."],
        ["n = 7\nX_tr, y_tr = 1, 2\nrate = 2 * compute(4)\nclass Model:\n    def fit(self):\n        pass"])
    assert [(item.target, item.source) for item in split.placeholders] == [
        ("n", "0"), ("X_tr, y_tr", "..., ..."),  # `rate` is a value, not a blank
        ("Model", "class Model:\n    def fit(self):\n        ...")]


# --- inputs --------------------------------------------------------------------------------------

GIVEN = "import numpy as np\nSEED = 7  # fixed\nX, y = load(\n    3,\n), 4\n"
SEED = cp.Replace("SEED", "7", "11")


def test_an_input_is_replaced_in_place() -> None:
    given, editor = cp.replace_inputs(
        GIVEN, "z = SEED", [SEED, cp.Replace("X, y", "load(3), 4", "np.eye(2), [1,\n 2]")])
    assert given == "import numpy as np\nSEED = (11)  # fixed\nX, y = ((np.eye(2), [1, 2])\n\n)\n"
    assert given.count("\n") == GIVEN.count("\n")
    assert editor == "z = SEED"


def test_a_replacement_keeps_what_follows_on_its_line() -> None:
    given, _editor = cp.replace_inputs("é = 'é'; n = 'ü'; m = 2\n", "", [cp.Replace("n", "'ü'", "5")])
    assert given == "é = 'é'; n = (5); m = 2\n"


def test_an_input_in_later_code_is_found_below_new_lines() -> None:
    editor = "a = 1\nfor k in range(3):\n    a += k\n\nlimit = (3 +\n         0.5)\nout = a < limit"
    _given, changed = cp.replace_inputs("", editor, [cp.Replace("limit", "3 + 0.5", "9")])
    assert changed.split("\n")[4:] == ["limit = ((9", "))", "out = a < limit"]
    assert one(changed, "out").text == "True"


@pytest.mark.parametrize(("editor", "line"), [
    ("SEED = 7", 1), ("SEED = 8", 1), ("a = 1\nSEED += 1", 2), ("for SEED in range(3):\n    pass", 1),
    ("import SEED", 1), ("def SEED():\n    pass", 1), ("SEED, b = 1, 2", 1),
    ("def f():\n    global SEED\n    SEED = 3", 3), ("if True:\n    SEED = 1", 1),
    ("b = [SEED := 3 for _ in 'a']", 1),
])
def test_a_given_input_assigned_again_is_reported(editor: str, line: int) -> None:
    problem, = cp.input_problems(GIVEN, editor, [SEED])
    assert (problem.kind, problem.name, problem.line) == ("input-reassigned", "SEED", line)
    assert "sets `SEED` again" in problem.message
    with pytest.raises(cp.InputError):
        cp.replace_inputs(GIVEN, editor, [SEED])


@pytest.mark.parametrize("editor", [
    "def f(SEED):\n    SEED = 2\n    return SEED", "b = [SEED for SEED in 'ab']", "b = SEED + 1",
    "def f():\n    return [SEED := 3 for _ in 'a']",
])
def test_a_local_name_is_no_new_assignment(editor: str) -> None:
    assert cp.input_problems(GIVEN, editor, [SEED]) == []


@pytest.mark.parametrize(("editor", "words"), [
    ("a = 1\nlimit = 4.5", "Line 2: the line that sets `limit` was changed"),
    ("a = 1", "The line that sets `limit` is missing"),
    ("limit = 3.5\nlimit = 3.5", "Line 2: your code sets `limit` again"),
    ("limit = 3.5\nlimit = 9", "Line 2: your code sets `limit` again"),
])
def test_a_changed_later_input_is_reported(editor: str, words: str) -> None:
    problem, = cp.input_problems("", editor, [cp.Replace("limit", "3.5", "9")] * 2)
    assert problem.message.startswith(words)


def test_an_equal_line_may_be_written_differently() -> None:
    assert cp.input_problems("", "limit   =  (3.50) # mine", [cp.Replace("limit", "3.5", "9")]) == []


def test_an_editor_that_does_not_parse_is_run_not_reported() -> None:
    sub = submission("gaps = (", GIVEN.replace("load(\n    3,\n), 4", "3, 4"))
    case = {"set": 2, "parts": [{"index": 0, "observe": "gaps"}],
            "replace": [{"target": "SEED", "expected": "7", "source": "8"}]}
    outcome = grade(sub, case)[2, 0]
    assert outcome.status == "not-reached"
    assert "SyntaxError" in outcome.detail and "line 1" in outcome.detail


def test_input_sources_are_the_printed_right_hand_sides() -> None:
    assert cp.input_sources("a = 1", "X, y = f(\n 2), 3", ["a", "X, y"]) == {
        "a": "1", "X, y": "f(\n 2), 3"}
    with pytest.raises(cp.CaseError, match="2 times"):
        cp.input_sources("a = 1", "a = 1", ["a"])


# --- the reference program -----------------------------------------------------------------------


def test_the_reference_has_no_checks_and_keeps_its_lines() -> None:
    cells = ["import numpy as np\nfrom numpy.testing import assert_allclose as close\nx = 1; assert x\n",
             ("assert (x ==\n        1)\nnp.testing.assert_equal(x, 1)\nclose(x, 1)\n"
              "def f():\n    assert x\ny = np.testing")]
    assert cp.reference_program(cells) == (
        "import numpy as np\nfrom numpy.testing import assert_allclose as close\nx = 1; pass\n\n"
        "\n\n\n\ndef f():\n    assert x\ny = np.testing\n")


def test_the_reference_editor_leaves_out_the_given_statements() -> None:
    given = "import numpy as np\nt = [i for i in 'ab']  # data\n"
    cells = ["import numpy as np\nt = [i for i in 'ab']", "u = t\nt2 = [i for i in 'ab']"]
    assert cp.reference_editor(given, cells) == "\n\n\nu = t\nt2 = [i for i in 'ab']\n"


# --- values --------------------------------------------------------------------------------------


@pytest.mark.parametrize("row", VECTORS["n1"], ids=lambda row: row["value"][:60])
def test_golden_n1(row: dict[str, Any]) -> None:
    assert cp.n1(value_of(row["value"]), row.get("rounding")) == row["text"]


@pytest.mark.parametrize("source", VECTORS["refused"])
def test_n1_refuses(source: str) -> None:
    with pytest.raises(cp.Unreadable) as caught:
        cp.n1(value_of(source))
    assert str(caught.value).endswith(".")


@pytest.mark.parametrize("row", VECTORS["risks"], ids=lambda row: row["value"])
def test_golden_risks(row: dict[str, Any]) -> None:
    risks = cp.rounding_risks(value_of(row["value"]), row.get("rounding"))
    assert [risk.kind for risk in risks] == row["kinds"]


@pytest.mark.parametrize("row", VECTORS["types"], ids=lambda row: f"{row['value']}-{row.get('strict')}")
def test_golden_types(row: dict[str, Any]) -> None:
    found = cp.type_problem(value_of(row["value"]), row.get("strict"), row.get("container"))
    assert (found is None) == row["passes"]


def test_a_list_that_holds_itself_is_refused() -> None:
    loop: list[Any] = [1]
    loop.append(loop)
    with pytest.raises(cp.Unreadable, match="nested too deeply"):
        cp.n1(loop)


def test_a_value_of_the_wrong_type_never_has_the_right_text() -> None:
    right, wrong = one("n = 3", "n", strict="int"), one("import numpy as np\nn = np.int64(3)", "n",
                                                        strict="int")
    assert right == cp.Outcome(0, "value", "3")
    assert (wrong.status, wrong.text) == ("value", "!numpy.int64 3")
    assert wrong.detail == ("This answer must be a plain Python `int`. Yours is `numpy.int64`.")
    listed = one("v = [1, 2]", "v", container="array")
    assert listed.text == "!list number[2] [1, 2]" and "NumPy array" in listed.detail


@pytest.mark.parametrize("raw", [
    {"decimals": 13}, {"digits": 0}, {"decimals": True}, {"places": 2}, {"decimals": 2, "digits": 2}, 6])
def test_an_unknown_rounding_is_refused(raw: object) -> None:
    with pytest.raises(cp.CaseError):
        cp.Rounding.read(raw)


@pytest.mark.parametrize("word", ["number", "Float", "float6x", 3])
def test_an_unknown_strict_word_is_refused(word: object) -> None:
    with pytest.raises(cp.CaseError):
        cp.check_strict(word)


# --- `forbid` ------------------------------------------------------------------------------------

NP = "import numpy as np\n"


def banned(editor: str, *words: str, scope: Any = "editor", given: str = NP, **more: Any) -> list[str]:
    return [problem.name for problem in cp.forbidden(
        given, editor, [{"banned": list(words), "scope": scope, **more}])]


@pytest.mark.parametrize(("word", "bad", "good"), [
    ("for", "for i in 'a':\n    pass", "a = 'for i in b'"),
    ("while", "while False:\n    pass", "a = [i for i in 'a']"),
    ("comprehension", "a = sum(i for i in 'a')", "for i in 'a':\n    pass"),
    ("comprehension", "a = {i: 1 for i in 'a'}", "a = {}"),
    ("matmul", "a = b @ c", "a = b * c"),
    ("matmul", "a @= b", "@decorate\ndef f():\n    pass"),
    ("transpose", "a = b.T", "a = b.t"),
    ("transpose", "a = (b + c).mT", "T = 1\na = T"),
    ("method:sort", "a.sort()", "a = np.sort(b)"),
    ("method:score", "f = model.fit(X).score", "score = 3"),
    ("keyword:probability=True", "m = SVC(probability=True)", "m = SVC(probability=False)"),
    ("keyword:probability=True", "m = SVC(**{'probability': True})", "probability = True"),
    ("sorted", "a = sorted(b)", "def sorted(v):\n    return v\na = sorted(b)"),
    ("open", "with open('f') as f:\n    pass", "a = door.open()"),
    ("rng.choice", "a = rng.choice(b)", "a = rng.random(3)"),
    ("np.dot", "a = np.dot(b, c)", "a = np.dott(b, c)"),
    ("np.dot", "f = np.dot", "a = b.dot(c)"),
    ("np.dot", "from numpy import dot", "a = [np.dot for np in b]"),  # another `np`
    ("np.dot", "import numpy as other\na = other.dot(b, c)", "import numpy as other\na = other.add(b, c)"),
    ("np.dot", "from numpy import dot as d\na = d(b, c)", "from numpy import add as d\na = d(b, c)"),
    ("np.dot", "from numpy import *\na = dot(b, c)", "from numpy import *\na = add(b, c)"),
    ("np.dot", "mine = np\na = mine.dot(b, c)", "mine = np\na = mine.add(b, c)"),
    ("np.dot", "a = getattr(np, 'dot')(b, c)", "a = getattr(np, 'add')(b, c)"),
    ("np.linalg", "a = np.linalg.norm(b)", "a = np.linal"),
    ("np.linalg", "from numpy import linalg as L", "from numpy import random as L"),
    ("np.linalg", "import numpy.linalg as nla\na = nla.svd(b)", "a = model.linalg"),
    ("np.linalg.norm", "from numpy import linalg as L\na = L.norm(b)", "from numpy import linalg as L\na = L.svd(b)"),
    ("sklearn", "from sklearn.svm import SVC", "sklearn_like = 1"),
    ("scipy", "import scipy.stats as st", "import statistics"),
    ("scipy", "import importlib\nimportlib.import_module('scipy.stats')", "import importlib"),
    ("csv", "import csv", "a = 'x.csv'"),
])
def test_each_banned_word(word: str, bad: str, good: str) -> None:
    assert banned(bad, word) == [word]
    assert banned(good, word) == []


def test_the_given_panel_is_never_scanned() -> None:
    assert banned("a = 1", "for", "np.linalg", given=NP + "for i in 'a':\n    np.linalg.norm(1)") == []


def test_a_functions_scope_covers_the_function_and_its_helpers() -> None:
    editor = ("def helper(v):\n    return deeper(v)\n\n"
              "deeper = lambda v: sum(x for x in v)\n\n"
              "def gram(X):\n    return helper(X)\n\n"
              "table = [i for i in 'ab']\nfor i in table:\n    pass\n")
    scope = {"functions": ["gram"]}
    problem, = cp.forbidden(NP, editor, [{"banned": ["for", "comprehension"], "scope": scope}])
    assert (problem.name, problem.line) == ("comprehension", 4)
    assert problem.message == ("Line 4: `gram` uses `deeper`, so `deeper` may not use a comprehension "
                               "(a loop inside brackets) either.")
    assert banned(editor.replace("helper(X)", "X"), "for", "comprehension", scope=scope) == []
    assert banned("def gram(helper):\n    return helper(1)\n\ndef helper(v):\n    return v @ v", "matmul",
                  scope=scope) == []  # the argument, not the function


def test_a_functions_scope_reads_methods_and_local_imports() -> None:
    editor = ("class Model:\n    def fit(self, X):\n        return self.step(X)\n"
              "    def step(self, X):\n        from numpy import linalg as L\n        return L.inv(X)\n"
              "    def show(self):\n        return self.a @ self.b\n")
    assert banned(editor, "np.linalg", "matmul", scope={"functions": ["Model"]}) == ["np.linalg", "matmul"]
    assert banned(editor, "np.linalg", "matmul", scope={"functions": ["Model.fit"]}) == ["np.linalg"]
    assert banned(editor, "np.linalg", scope={"functions": ["Model.show"]}) == []
    assert banned("dot = np.dot\ndef f(a):\n    return dot(a, a)", "np.dot",
                  scope={"functions": ["f"]}) == ["np.dot"]


def test_allow_permits_only_the_named_calls() -> None:
    allow = {"allow": ["np.linalg.eigh"]}
    assert banned("from numpy import linalg as L\na = L.eigh(b)", "np.linalg", **allow) == []
    assert banned("from numpy.linalg import eigh\nla = np.linalg\na = la.eigh(b)", "np.linalg", **allow) == []
    assert banned("from numpy.linalg import eigvalsh", "np.linalg", **allow) == ["np.linalg"]
    problem, = cp.forbidden(NP, "la = np.linalg\na = la.inv(b)",
                            [{"banned": ["np.linalg"], "scope": "editor", **allow}])
    assert problem.message == ("Line 2: this problem does not allow `la.inv`, which is part of "
                               "`np.linalg`. Only `np.linalg.eigh` may be used.")


@pytest.mark.parametrize("entry", [
    {"banned": ["for"]}, {"banned": [], "scope": "editor"}, {"banned": ["for loop"], "scope": "editor"},
    {"banned": ["method:"], "scope": "editor"}, {"banned": ["keyword:a"], "scope": "editor"},
    {"banned": ["keyword:a=b c"], "scope": "editor"}, {"banned": ["style:x"], "scope": "editor"},
    {"banned": ["for"], "scope": "cell"}, {"banned": ["for"], "scope": {"functions": []}},
    {"banned": ["np.linalg"], "scope": "editor", "allow": ["np.dot"]}, "for",
])
def test_a_bad_forbid_entry_is_refused(entry: Any) -> None:
    assert cp.forbid_errors([entry])
    with pytest.raises(cp.CaseError):
        cp.forbidden("", "", [entry])


def test_the_tables_own_bans_are_understood() -> None:
    for book in ("aio-ml", "aio-dl"):
        for unit in pa.load_table(ROOT / book)["units"]:
            for item in unit["items"]:
                assert cp.forbid_errors(item.get("forbid", [])) == [], item["id"]


def test_bans_are_told_in_words() -> None:
    assert cp.describe_forbid([
        {"banned": ["for", "matmul", "np.dot"], "scope": "editor"},
        {"banned": ["np.linalg"], "scope": {"functions": ["f", "g"]}, "allow": ["np.linalg.eigh"]},
        {"banned": ["method:sort", "keyword:a=True"], "scope": "editor"},
    ]) == ["Your code may not use a `for` loop, the `@` operator or `np.dot`.",
           "In `f` and `g`, from `np.linalg` you may use only `eigh`.",
           "Your code may not use the method `.sort` or the setting `a=True`."]


# --- a run ---------------------------------------------------------------------------------------


def test_parts_computed_before_an_error_are_graded() -> None:
    found = grade(submission("a = 1\nb = 1 / 0\nc = 3"), printed("a", "b", "c"))
    assert found[1, 0] == cp.Outcome(0, "value", "1")
    assert found[1, 1].status == found[1, 2].status == "not-reached"
    assert found[1, 2].detail == ("Your program stopped before this part. "
                                  "ZeroDivisionError: division by zero (line 2)")


def test_an_error_in_one_part_leaves_the_others() -> None:
    found = grade(submission("def f(x):\n    return x.shape\na = 2"), printed("f(3)", "a"))
    assert found[1, 0].status == "error"
    assert found[1, 0].detail == "AttributeError: 'int' object has no attribute 'shape' (line 2)"
    assert found[1, 1].text == "2"


@pytest.mark.parametrize(("editor", "starter", "observe"), [
    ("", {}, "gaps"),  # a comment-only slot
    ("gaps = ...", {"gaps": "..."}, "gaps"),
    ("gaps = [..., ...]", {}, "gaps"),
    ("n = 0", {"n": "0"}, "n"),
    ("n =  0  # mine", {"n": "0"}, "n + 1"),
    ("def f(x):\n    # nothing\n    return None", {"f": "def f(x):\n    return None"}, "f(2)"),
    ("def f(x):\n    ...", {"f": "def f(x):\n    ..."}, "f(2) is None"),
    ("def f(x):\n    return ...", {}, "f(2)"),
    ("def f(x):\n    raise NotImplementedError", {}, "f(2)"),
    ("lam, Q = ...", {"lam, Q": "..."}, "Q"),
    ("lam, Q = ...\ntop = ...", {"lam, Q": "...", "top": "..."}, "top"),
    ("def f(x):\n    ...\nout = f(2)\nmore = 1 + out", {"f": "def f(x):\n    ..."}, "more"),
])
def test_unfinished_work_says_so(editor: str, starter: dict[str, str], observe: str) -> None:
    outcome = one(editor, observe, starter=starter)
    assert outcome.status == "not-set"
    assert outcome.text == "" and outcome.detail


@pytest.mark.parametrize(("editor", "starter", "observe", "text"), [
    ("n = 0\nn += 0", {"n": "0"}, "n", "0"),  # bound again
    ("n = 1 - 1", {"n": "0"}, "n", "0"),  # an answer that equals the blank
    ("n = 0", {}, "n", "0"),  # no placeholder
    ("v = []\nv.append(2)", {"v": "[]"}, "v", "number[1] [2]"),  # filled in place
    ("v = [None]\nv[0] = 2", {"v": "[None]"}, "v", "number[1] [2]"),
    ("def f(x):\n    return None", {}, "f(2)", "None"),
])
def test_finished_work_is_no_placeholder(editor: str, starter: dict[str, str], observe: str,
                                         text: str) -> None:
    assert one(editor, observe, starter=starter) == cp.Outcome(0, "value", text)


def test_a_program_stopped_by_an_open_line_names_it() -> None:
    editor = "S = 4\nlam, Q = ...\nlast = 5"
    found = grade(submission(editor, "", {"lam, Q": "..."}), printed("S", "Q", "last"))
    assert [found[1, index].status for index in range(3)] == ["value", "not-set", "not-reached"]
    assert found[1, 2].detail == "Your program stopped at line 2: `lam` and `Q` are not set yet."
    later = one("gap = ...\nassert gap < 1\nlast = 5", "last", starter={"gap": "..."})
    assert later.detail == "Your program stopped at line 2: `gap` is not set yet."


def test_raises_observes_the_class_name() -> None:
    editor = ("class Odd(ValueError):\n    pass\ndef f(x):\n    if x < 0:\n        raise ValueError('x')\n"
              "    if x == 0:\n        raise Odd\n    if x == 1:\n        raise TypeError\n    return x")
    found = grade(submission(editor), printed("f(-1)", "f(0)", "f(1)", "f(2)", raises="ValueError"))
    assert [found[1, index].text for index in range(4)] == [
        "ValueError", "ValueError", "TypeError", "no exception"]
    assert "ValueError" not in found[1, 2].detail + found[1, 3].detail
    stub = one("def f(x):\n    raise NotImplementedError", "f(1)", raises="ValueError")
    assert stub.status == "not-set"
    case = {"set": 2, "arguments": [{"target": "v", "source": "int('x')"}],
            "parts": [{"index": 0, "observe": "f(v)", "raises": "ValueError"}]}
    unbuilt = grade(submission("def f(x):\n    raise ValueError"), case)[2, 0]
    assert unbuilt.status == "error" and "could not prepare" in unbuilt.detail


@pytest.mark.parametrize(("ending", "status"), [("raise SystemExit", "not-set"), ("exit()", "not-set"),
                                                ("raise SystemExit(3)", "not-reached")])
def test_a_program_may_end_itself(ending: str, status: str) -> None:
    found = grade(submission(f"import sys\nfrom sys import exit\na = 1\n{ending}\nb = 2"), printed("a", "b"))
    assert found[1, 0].text == "1" and found[1, 1].status == status


def test_a_value_that_cannot_be_read_is_an_error() -> None:
    outcome = one("import numpy as np\nX = np.zeros((90, 24))", "X")
    assert outcome == cp.Outcome(0, "error", "", (
        "This answer holds 2,160 values, in the shape (90, 24). That is more than this part asks for: "
        "check its shape."))


def test_tracebacks_name_the_editors_lines() -> None:
    case = {"set": 2, "replace": [{"target": "a", "expected": "[1, 2]", "source": "[0]"}],
            "parts": [{"index": 0, "observe": "b"}]}
    outcome = grade(submission("\n\nb = a[1]", "a = [\n 1,\n 2]\n"), case)[2, 0]
    assert outcome.detail.endswith("IndexError: list index out of range (line 3)")
    outcome = grade(submission("b = 1", "a = [1,\n 2]\nc = a[1]\n"), {
        **case, "replace": [{"target": "a", "expected": "[1, 2]", "source": "[0]"}]})[2, 0]
    assert outcome.detail.endswith("(line 3 of the given code)")


# --- argument sets, shared calls, seeds ------------------------------------------------------------


def arguments(number: int, sources: dict[str, str], *observe: str, setup: str = "", **flags: Any
              ) -> dict[str, Any]:
    return {**printed(*observe, **flags), "set": number, "setup": setup,
            "arguments": [{"target": name, "source": source} for name, source in sources.items()]}


class Counting(cp.Hooks):
    """Counts program runs and keeps the last module."""

    def __init__(self) -> None:
        self.runs: list[int] = []

    def ran(self, case_set: int, namespace: dict[str, Any]) -> None:
        self.runs.append(case_set)
        self.namespace = namespace


class Noting(cp.Hooks):
    """Gives programs a `note` function that writes outside their own globals."""

    def __init__(self) -> None:
        self.notes: list[Any] = []

    def module(self) -> Any:
        module = super().module()
        module.__dict__["note"] = self.notes.append
        return module


def test_an_argument_never_reaches_the_students_globals() -> None:
    editor = "labels = [1, 2]\ndef f(v):\n    return len(labels) + len(v)\nassert f([]) == 99"
    hooks = Counting()
    found = grade(submission(editor), printed("labels"),
                  arguments(2, {"labels": "[7, 8, 9]", "w": "labels + [1]"}, "f(labels)", "f(w)", "labels"),
                  arguments(3, {"a, b": "[1], [2, 3]"}, "f(a)", "f(more)", setup="more = a + b"),
                  hooks=hooks)
    assert [outcome.text for outcome in found.values()] == [
        "number[2] [1, 2]", "5", "6", "number[3] [7, 8, 9]", "3", "5"]
    assert hooks.runs == [1]  # one run for the printed parts and every argument set
    assert hooks.namespace["labels"] == [1, 2]


def test_an_authored_assert_after_the_function_loses_nothing() -> None:
    assert one("def f(v):\n    return v\nassert f(1) == 2", "f(3)").text == "3"


def test_arguments_are_built_again_for_each_part() -> None:
    editor = "def f(v):\n    v.append(0)\n    return len(v)\ndata = [1]"
    found = grade(submission(editor), printed("f(data)", "(f(data), data)[1]", "data"),
                  arguments(2, {"v": "[1, 2]"}, "f(v)", "(f(v), v)[1]", "f(v) + 0"))
    assert found[1, 0].text == "2"
    assert found[1, 1].text == "number[2] [1, 0]"  # the part sees its own damage
    assert found[1, 2].text == "number[1] [1]"  # and the next part does not
    assert [found[2, index].text for index in range(3)] == ["3", "number[3] [1, 2, 0]", "3"]


def test_identical_calls_are_made_once_a_set() -> None:
    editor = "def f(v):\n    note(v)\n    return {'a': [v], 'b': v * 3}"
    hooks = Noting()
    case = arguments(2, {"v": "5"}, "f(v)['a']", "f(v)['b']", "f(v)", "f( v )['b'] + 1")
    found = grade(submission(editor), case, {**case, "set": 3}, hooks=hooks)
    assert len(hooks.notes) == 2
    assert found[2, 1].text == found[3, 1].text == "15"


@pytest.mark.parametrize(("observe", "calls"), [
    ("f(v)['a']", 1), ("f(v)['a'] + f(v)['a']", 5), ("(f(v), v)[1]", 3),
    ("(lambda w: f(w))(v)['a']", 3), ("[f(v)['a'] for _ in 'ab']", 1), ("[f(k)['a'] for k in 'ab']", 5),
])
def test_a_part_calls_for_itself_when_sharing_would_hide_something(observe: str, calls: int) -> None:
    editor = "def f(v):\n    note(v)\n    return {'a': [v]}"
    hooks = Noting()
    grade(submission(editor), arguments(2, {"v": "5"}, "f(v)", observe, observe), hooks=hooks)
    assert len(hooks.notes) == calls


def test_fresh_and_failed_calls() -> None:
    editor = "def f(v):\n    note(v)\n    return 1 / v"
    hooks = Noting()
    grade(submission(editor), arguments(2, {"v": "5"}, "f(v)", "f(v)", fresh=True), hooks=hooks)
    assert len(hooks.notes) == 2
    hooks = Noting()
    found = grade(submission(editor), arguments(2, {"v": "0"}, "f(v)", "f(v) + 1"), hooks=hooks)
    assert len(hooks.notes) == 1
    assert found[2, 0].detail == found[2, 1].detail == "ZeroDivisionError: division by zero (line 3)"


def test_a_shared_result_cannot_be_spoiled_by_a_part() -> None:
    editor = "class Model:\n    def fit(self, v):\n        self.w = [v]\n        return self\n"
    found = grade(submission(editor), arguments(
        2, {"v": "5"}, "(lambda m: (m.w.append(1), m.w)[1])(Model().fit(v))", "Model().fit(v).w"))
    assert [outcome.text for outcome in found.values()] == ["number[2] [5, 1]", "number[1] [5]"]


def test_seeds_go_by_the_set_and_not_by_the_order_of_parts() -> None:
    editor = ("import random\nimport numpy as np\na = random.random() + np.random.rand()\n"
              "def draw():\n    return random.random() + np.random.rand()\n"
              "def broken():\n    draw()\n    raise ValueError\n")
    sub = submission(editor, "SEED = 0\n")
    replaced = {"set": 2, "replace": [{"target": "SEED", "expected": "0", "source": "1"}],
                "parts": printed("a", "draw()")["parts"]}
    both = grade(sub, printed("a", "broken()", "draw()"), replaced)
    alone = grade(sub, replaced)
    assert both[2, 0] == alone[2, 0] and both[2, 1] == alone[2, 1]
    assert both[1, 0] != both[2, 0]
    assert both[1, 2] == grade(sub, printed("a", "a", "draw()"))[1, 2]
    three = arguments(3, {"v": "1"}, "draw() * v", "a * v")
    assert grade(sub, printed("a"), three)[3, 1].text == grade(sub, three)[3, 1].text == both[1, 0].text


def test_sets_agree_in_any_order_and_alone() -> None:
    editor = "def f(v):\n    return v * 2"
    sets = [arguments(number, {"v": str(number)}, "f(v)") for number in (2, 3, 4)]
    forward = grade(submission(editor), *sets)
    assert forward == grade(submission(editor), *reversed(sets))
    assert forward == {key: value for case in sets for key, value in grade(submission(editor), case).items()}


def test_an_unchanged_input_stops_nothing_and_a_changed_one_stops_before_any_run() -> None:
    hooks = Counting()
    case = {"set": 2, "replace": [{"target": "n", "expected": "3", "source": "4"}],
            "parts": [{"index": 0, "observe": "m"}]}
    assert grade(submission("m = n", "n = 3"), case, hooks=hooks)[2, 0].text == "4"
    with pytest.raises(cp.InputError) as caught:
        grade(submission("n = 3\nm = n", "n = 3"), printed("m"), case, hooks=hooks)
    assert caught.value.problems[0].kind == "input-reassigned"
    assert hooks.runs == [2]
    session = cp.Session(submission("for m in [n]:\n    pass", "n = 3"))
    problem, = session.problems([cp.Case.read(case)], [{"banned": ["for"], "scope": "editor"}])
    assert problem.message == "Line 1: this problem does not allow a `for` loop."


@pytest.mark.parametrize("change", [
    {"set": 0}, {"set": 2}, {"set": 1, "arguments": [{"target": "v", "source": "1"}]}, {"budget": 3},
    {"parts": [{"index": 0, "observe": "a b"}]}, {"parts": [{"index": 0, "observe": "a", "expected": 3}]},
    {"parts": [{"index": 0, "observe": "a", "container": "list"}]},
    {"set": 2, "arguments": [{"target": "v", "source": "1"}],
     "replace": [{"target": "n", "expected": "3", "source": "4"}]},
    {"set": 2, "setup": "x ="},
])
def test_a_bad_case_is_refused(change: dict[str, Any]) -> None:
    with pytest.raises(cp.CaseError):
        cp.Case.read({**printed("a"), **change})


# --- presence checks and hooks ---------------------------------------------------------------------


@pytest.mark.parametrize(("kind", "good", "bad"), [
    ("array", "np.zeros(3)", "[0]"), ("number", "np.float64('nan')", "True"), ("number", "3", "'3'"),
    ("bool", "np.bool_(True)", "1"), ("text", "''", "3"), ("list", "[]", "()"), ("tuple", "()", "[]"),
    ("dict", "{}", "[]"),
])
def test_presence_checks(kind: str, good: str, bad: str) -> None:
    check = [{"name": "ans", "kind": kind}]
    assert cp.Session(submission(f"ans = {good}", NP)).presence(check) == [cp.Outcome(0, "value", "set")]
    wrong, = cp.Session(submission(f"ans = {bad}", NP)).presence(check)
    assert wrong.status == "error" and wrong.detail.startswith("`ans` must be ")


def test_presence_of_unfinished_answers() -> None:
    sub = submission("preds = ...\nacc = 0\nraw = 1 / 0\nend = 1", "", {"preds": "...", "acc": "0"})
    checks = [{"name": name, "kind": "number"} for name in ("preds", "acc", "end")]
    assert [outcome.status for outcome in cp.Session(sub).presence(checks)] == [
        "not-set", "not-set", "not-reached"]
    with pytest.raises(cp.CaseError):
        cp.Session(sub).presence([{"name": "acc", "kind": "float"}])


class Timeout(BaseException):
    pass


class Stopping(cp.Hooks):
    stops = (KeyboardInterrupt, Timeout)

    def __init__(self, stage: str, at: int) -> None:
        self.stage, self.at, self.stages = stage, at, []

    def guard(self, stage: str, module: Any, action: Any) -> Any:
        self.stages.append(stage)
        if stage == self.stage and self.stages.count(stage) == self.at:
            raise Timeout
        return super().guard(stage, module, action)


@pytest.mark.parametrize(("stage", "at", "kept"), [("part", 2, 1), ("run", 2, 2), ("run", 1, 0)])
def test_a_stop_ends_the_check_and_keeps_what_was_yielded(stage: str, at: int, kept: int) -> None:
    second = {"set": 2, "replace": [{"target": "n", "expected": "3", "source": "4"}],
              "parts": printed("n")["parts"]}
    seen = []
    with pytest.raises(Timeout):
        seen.extend(cp.evaluate(submission("a = n", "n = 3"), [printed("a", "n"), second],
                                Stopping(stage, at)))
    assert len(seen) == kept


def test_a_stop_inside_a_shared_call_is_not_kept_as_an_error() -> None:
    editor = "def f(v):\n    raise KeyboardInterrupt"
    with pytest.raises(KeyboardInterrupt):
        one(editor, "f(1)")
    with pytest.raises(KeyboardInterrupt):
        one(editor, "f(1)", raises="ValueError")


def test_hooks_see_the_globals_and_the_values() -> None:
    class Watching(cp.Hooks):
        def ran(self, case_set: int, namespace: dict[str, Any]) -> None:
            namespace["a"] = [namespace["a"]]

        def observed(self, case_set: int, part: cp.Part, value: object) -> None:
            seen.append((case_set, part.index, value))

    seen: list[tuple[int, int, object]] = []
    assert grade(submission("print('hidden')\na = 1"), printed("a"), hooks=Watching())[1, 0].text == (
        "number[1] [1]")
    assert seen == [(1, 0, [1])]


def test_the_students_source_can_be_inspected() -> None:
    editor = "import inspect\ndef f():\n    return 1\ntext = inspect.getsource(f)"
    assert one(editor, "text").text == '"def f():\\n    return 1\\n"'


# --- ten and more real pilot items -----------------------------------------------------------------

BOOK = ROOT / "aio-ml"


@pytest.fixture(scope="module")
def rows() -> dict[str, dict[str, Any]]:
    """The rows that `case_program_items` was written for: the table's own rows go on changing."""
    return json.loads((Path(__file__).parent / "fixtures/case_program_rows.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("name", pilot.ITEMS)
def test_a_real_item(name: str, rows: dict[str, dict[str, Any]], monkeypatch: pytest.MonkeyPatch) -> None:
    item, row = pilot.ITEMS[name], rows[name]
    path = BOOK / item.path
    monkeypatch.chdir(path.parent)
    solution = pilot.code_cells(path.with_name(f"{path.stem}_solution.ipynb"))
    split = cp.split_statement(pilot.code_cells(path), solution)
    cases = pilot.cases(cp, item, row, split)

    reference = grade(cp.Submission("", cp.reference_program(solution)), *cases)
    assert all(outcome.status == "value" and not outcome.detail for outcome in reference.values())
    predicates = {index for index, part in enumerate(
        [answer for answer in row["answers"] if answer["place"] == "part"]) if part.get("predicate")}
    assert all(outcome.text == "True" for (_set, index), outcome in reference.items()
               if index in predicates)

    editor = cp.reference_editor(split.given, solution)
    broken = [problem.name for problem in cp.forbidden(split.given, editor, row.get("forbid", []))]
    assert broken == (["for"] if name == "F1-p13" else [])  # its check cell loops (plan aio-006)
    assert grade(cp.Submission(split.given, editor, split.placeholders), *cases) == reference

    for what, old, new, failing in item.wrong:
        assert editor.count(old) == 1, what
        wrong = grade(cp.Submission(split.given, editor.replace(old, new), split.placeholders), *cases)
        assert {index for (number, index) in reference
                if wrong[number, index] != reference[number, index]} == failing, what

    starter = grade(cp.Submission(split.given, split.editor, split.placeholders), *cases)
    assert {outcome.status for outcome in starter.values()} == {"not-set"}
    unfinished = split.editor
    for old, new in item.filled:
        assert old in unfinished
        unfinished = unfinished.replace(old, new, 1)
    partly = grade(cp.Submission(split.given, unfinished, split.placeholders), *cases)
    for key, outcome in partly.items():
        if key[1] in item.done:
            assert outcome == reference[key]
        else:
            assert outcome.status == "not-set"

    class Lists(cp.Hooks):
        def ran(self, case_set: int, namespace: dict[str, Any]) -> None:
            for answer in item.as_lists:
                namespace[answer] = namespace[answer].tolist()

    if item.as_lists:
        sub = cp.Submission(split.given, editor, split.placeholders)
        assert grade(sub, *cases, hooks=Lists()) == reference


# --- the first code review (codex, gate 7) ---------------------------------------------------------


@pytest.mark.parametrize("change", [
    "X.append(9)", "X[0] = 9", "globals()['X'] = [9]", "kept.append(9)", "f.memo.append(9)", "Box.items.append(9)",
    "arr[0] = 9", "model.w.append(9)"])
def test_a_parts_call_leaves_no_trace_for_later_parts(change: str) -> None:
    editor = ("import numpy as np\nX = [1, 2]\narr = np.arange(3)\nview = arr[:2]\n"
              "class Box:\n    items = [1]\n    def __init__(self):\n        self.w = [1]\n"
              "    def touch(self):\n        self.w.append(9)\n        X.append(9)\n        return len(self.w)\n"
              "model = Box()\n"
              f"def f(kept=[1]):\n    {change}\n    return 5\nf.memo = [1]\n"
              "def defaults():\n    return len(f.__defaults__[0])\n")
    parts = ("X", "arr", "view", "Box.items", "model.w", "f.memo", "defaults()")
    alone = grade(submission(editor), printed(*parts))
    found = grade(submission(editor), printed("f()", "model.touch()", "f() + 1", *parts))
    assert [found[1, index + 3] for index in range(len(parts))] == [
        cp.Outcome(index + 3, alone[1, index].status, alone[1, index].text) for index in range(len(parts))]


def test_a_view_still_shares_its_array_during_a_call() -> None:
    editor = ("import numpy as np\ngrid = np.zeros((4, 4))\ninner = grid[1:-1, 1:-1]\nother = grid\n"
              "def f():\n    grid[1:3, 1:3] = 7\n    other[0, 0] = 2\n    return inner.sum() + grid[0, 0]\n")
    found = grade(submission(editor), printed("f()", "np.shares_memory(inner, grid) and other is grid",
                                              "grid.sum()"))
    assert [outcome.text for outcome in found.values()] == ["30", "True", "0"]


def test_no_detail_holds_anything_but_the_students_own_and_the_shown_case() -> None:
    """A Session is never given a reference, a table row or an expected value: it cannot tell one."""
    for key in ("what", "note", "expected", "reference", "hash", "value"):
        with pytest.raises(cp.CaseError):
            cp.Case.read({"set": 1, "parts": [{"index": 0, "observe": "a", key: "73331"}]})
    solution = ["def f(x):\n    secret_factor = 73331\n    return x * secret_factor"]
    split = cp.split_statement(["def f(x):\n    # YOUR CODE HERE\n    ..."], solution)
    case = arguments(2, {"v": "[1, 2]"}, "f(v)", "f(v)['a']", "f(missing)", "f(v).shape",
                     setup="w = v")
    broken = [split.editor, "def f(x):\n    return x", "def f(x):\n    raise ValueError(x)", "def f(:",
              "def f(x):\n    return 1 / 0", "1 / 0", "def f(x):\n    return object()", "f = 3"]
    right = grade(cp.Submission("", cp.reference_program(solution)), arguments(2, {"v": "2"}, "f(v)"))
    for editor in broken:
        for outcome in grade(cp.Submission(split.given, editor, split.placeholders), case).values():
            for word in ("73331", "secret", right[2, 0].text):
                assert word not in outcome.detail + outcome.text
    shown = grade(submission(broken[2]), arguments(2, {"v": "41"}, "f(v)"))[2, 0]
    assert shown.detail == "ValueError: 41 (line 2)"  # a case's inputs are shown to the student anyway


@pytest.mark.parametrize(("editor", "word", "hit"), [
    ("import numpy as np\nnp = other\nnp.dot(a, b)", "np.dot", False),
    ("np.dot(a, b)\nnp = other", "np.dot", True),
    ("np = other\nimport numpy as np\nnp.dot(a, b)", "np.dot", True),
    ("if a:\n    np = other\nnp.dot(a, b)", "np.dot", True),
    ("for i in a:\n    np.dot(a, b)\n    np = other", "np.dot", True),
    ("np = other\nfor i in a:\n    np.dot(a, b)\n    import numpy as np", "np.dot", True),
    ("def f():\n    return np.dot(a, b)\nnp = other", "np.dot", True),
    ("np = other\ndef f():\n    return np.dot(a, b)", "np.dot", False),
    ("def f(np):\n    return np.dot(a, b)", "np.dot", False),
    ("dot = np.dot\ndot = other\ndot(a, b)", "np.linalg", False),
    ("L = np.linalg\nL = other\nL.norm(a)", "np.linalg.norm", False),
    ("L = other\nL = np.linalg\nL.norm(a)", "np.linalg.norm", True),
    ("sorted(a)\nsorted = 3", "sorted", True), ("sorted = 3\nsorted(a)", "sorted", False),
    ("getattr(np, 'linalg').norm(a)", "np.linalg", True),
    ("getattr(np, 'linalg').norm(a)", "np.linalg.norm", True),
    ("getattr(np.linalg, 'norm')(a)", "np.linalg", True),
    ("getattr(getattr(np, 'linalg'), 'norm')(a)", "np.linalg.norm", True),
    ("f(np.linalg).norm(a)", "np.linalg", True), ("getattr(np, 'random').norm(a)", "np.linalg", False),
])
def test_a_ban_follows_what_a_name_means_where_it_is_used(editor: str, word: str, hit: bool) -> None:
    assert bool(banned(editor, word)) == hit


def test_a_shared_call_is_bound_to_its_arguments_and_setup() -> None:
    sub = submission("def f(x):\n    note(x)\n    return x * 2")
    hooks = Noting()
    session, shared = cp.Session(sub, hooks), {}
    first = cp.Case.read(arguments(2, {"x": "1"}, "f(x)", "f(x) + 0"))
    other = cp.Case.read(arguments(3, {"x": "5"}, "f(x)"))
    third = cp.Case.read(arguments(3, {"x": "5"}, "f(x)", setup="x = x + 1"))
    run = session.start(first)
    texts = [outcome.text for case in (first, other, third) for outcome in session.grade(run, case, shared)]
    assert texts == ["2", "2", "10", "12"]
    assert hooks.notes == [1, 5, 6]


@pytest.mark.parametrize(("editor", "starter", "observe", "text"), [
    ("x = []\nx.append(3)\nresult = len(x)", {"x": "[]"}, "result", "1"),
    ("S = ...\nif True:\n    print(S)\n    T = 3", {"S": "..."}, "T", "3"),
    ("S = ...\nT = 0\nfor i in range(3):\n    S\n    U = i", {"S": "..."}, "U", "2"),
])
def test_only_a_value_computed_from_an_open_name_waits_for_it(
        editor: str, starter: dict[str, str], observe: str, text: str) -> None:
    assert one(editor, observe, starter=starter) == cp.Outcome(0, "value", text)


@pytest.mark.parametrize("source", ["np.ma.array(3, mask=True)", "np.ma.array(3)", "np.ma.masked",
                                    "[np.ma.array(3, mask=True)]"])
def test_a_masked_scalar_is_refused(source: str) -> None:
    with pytest.raises(cp.Unreadable, match="masked"):
        cp.n1(value_of(source))


@pytest.mark.parametrize(("source", "strict", "passes"), [
    ("pd.Series([1, 2], dtype=object)", "int", True), ("pd.Series([1, np.int64(2)], dtype=object)", "int", False),
    ("pd.Series([1, 2])", "int", False), ("pd.Series([1.5, 2], dtype=object)", "float", False),
    ("pd.Series([1.5, 2.5], dtype=object)", "float", True), ("np.array([1, 2], dtype=object)", "int", True),
    ("pd.DataFrame({'a': pd.Series([1], dtype=object), 'b': [2]})", "integer", True),
    ("pd.DataFrame({'a': pd.Series([1], dtype=object), 'b': [2]})", "int", False),
    ("np.array(['a'])", "int", False), ("np.datetime64('2024-01-01')", "int", False),
])
def test_strict_reads_the_entries_of_object_values(source: str, strict: str, passes: bool) -> None:
    assert (cp.type_problem(value_of(source), strict) is None) == passes


@pytest.mark.parametrize(("source", "text"), [
    ("np.zeros((2, 0))", "empty[2, 0] []"), ("[[], []]", "empty[2, 0] []"),
    ("np.zeros((2, 0, 3))", "empty[2, 0, 3] []"), ("[np.zeros((0, 3)), np.zeros((0, 3))]", "empty[2, 0, 3] []"),
    ("[[np.zeros((0, 3))]]", "empty[1, 1, 0, 3] []"), ("np.zeros((0, 2))", "empty[0, 2] []"),
])
def test_an_empty_array_is_its_shape(source: str, text: str) -> None:
    assert cp.n1(value_of(source)) == text


@pytest.mark.parametrize(("editor", "problem"), [
    ("def change():\n    global SEED\n    del SEED", True), ("del SEED", True),
    ("if True:\n    del SEED", True), ("def f(SEED):\n    del SEED", False),
    ("SEED[0] = 9", False), ("SEED.sort()", False), ("del SEED[0]", False),
])
def test_deleting_an_input_is_reported_and_changing_it_in_place_is_not(editor: str, problem: bool) -> None:
    assert bool(cp.input_problems(GIVEN, editor, [SEED])) == problem


@pytest.mark.parametrize(("text", "names"), [
    ("(x, [x for x in values])", {"x", "values"}), ("[x for x in x]", {"x"}),
    ("[y for x in a for y in x]", {"a"}), ("(lambda x: x + z)(x)", {"x", "z"}), ("(lambda x: x)(3)", set()),
    ("lambda a=b: a", {"b"}), ("(n := len(v)) + n", {"len", "v"}), ("{k: v for k, v in d.items() if k in s}", {"d", "s"}),
])
def test_free_names_are_lexical(text: str, names: set[str]) -> None:
    assert cp.free_names(ast.parse(text, mode="eval").body) == names


def test_the_first_open_name_of_the_expression_is_told_in_every_process() -> None:
    script = ("import sys\nsys.path.insert(0, sys.argv[1])\nimport case_program as cp\n"
              "case = {'set': 1, 'parts': [{'index': 0, 'observe': 'max(S_long, S, b, a)'}]}\n"
              "print(list(cp.evaluate(cp.Submission('', ''), [case]))[0][1].detail)\n")
    told = {subprocess.run([sys.executable, "-c", script, str(Path(cp.__file__).parent)], text=True,
                           capture_output=True, check=True, env={"PYTHONHASHSEED": str(seed)}).stdout
            for seed in range(6)}
    assert told == {"`S_long` is not set yet.\n"}


def test_a_missing_name_beside_a_comprehension_is_not_set() -> None:
    assert one("values = [1]", "(x, [x for x in values])").status == "not-set"
    assert one("values = [1]\n1 / 0\nx = 1", "(x, [x for x in values])").status == "not-reached"


@pytest.mark.parametrize("array", [
    "np.asfortranarray(np.arange(12.0).reshape(3, 4))", "np.arange(12).reshape(3, 4)",
    "np.arange(12).astype('datetime64[D]').reshape(3, 4)", "np.arange(12).reshape(3, 4) > 5"])
def test_views_of_any_array_keep_their_place(array: str) -> None:
    given = (f"import numpy as np\ngrid = {array}\nback = grid[::-1, 1:]\ncolumn = grid[:, 2]\n"
             "wide = np.broadcast_to(grid[0], (2, 4))\n"
             "def f():\n    grid[0, 2] = grid[2, 3]\n    return bool(back[2, 1] == column[0] == wide[1, 2] == grid[2, 3])")
    found = grade(submission(given), printed("f()", "bool(grid[0, 2] == grid[2, 3])"))
    assert found[1, 0].text == "True", found


def test_a_class_that_guards_its_attributes_can_be_isolated() -> None:
    editor = ("from enum import Enum\nclass Color(Enum):\n    RED = [1]\n"
              "def f():\n    return Color.RED.value[0]\ndef g():\n    return Color.RED is Color['RED']")
    assert [outcome.text for outcome in grade(submission(editor), printed("f()", "g()")).values()] == ["1", "True"]


@pytest.mark.parametrize(("editor", "hit"), [
    ("np, b = np.dot(a, a), 1", True), ("np = np.dot(a, a)\nnp.dot(b)", True),
    ("np = 3; np.dot(b)", False), ("try:\n    a\nexcept E as np:\n    np.dot(b)", True),
    ("with a as np:\n    np.dot(b)", False), ("match a:\n    case [np, *b]:\n        np.dot(b)", True),
])
def test_where_a_binding_begins(editor: str, hit: bool) -> None:
    assert bool(banned(editor, "np.dot")) == hit


# --- the second code review ------------------------------------------------------------------------


def test_a_hooks_own_wrapper_keeps_its_state_and_the_student_does_not() -> None:
    class Wrapping(cp.Hooks):
        def ran(self, case_set: int, namespace: dict[str, Any]) -> None:
            function, count = namespace["f"], 0

            def wrapper() -> Any:
                nonlocal count
                count += 1
                seen.append(count)
                return function()

            wrapper.__wrapped__ = function
            namespace["f"] = wrapper

    seen: list[int] = []
    editor = "def make():\n    kept = []\n    def f():\n        kept.append(1)\n        return len(kept)\n    return f\nf = make()"
    found = grade(submission(editor), printed("f()", "f() + 0", fresh=True), hooks=Wrapping())
    assert [outcome.text for outcome in found.values()] == ["1", "1"]
    assert seen == [1, 2]


def test_what_a_closure_holds_is_isolated() -> None:
    editor = ("X = [1]\ndef make(log, start):\n    count = start\n    def step(more=[1]):\n        nonlocal count\n"
              "        count += 1\n        log.append(count)\n        more.append(count)\n"
              "        return count + len(log) + len(more)\n    return step\n"
              "step = make(X, 0)\n"
              "def logged(function):\n    def inner():\n        return function()\n    return inner\n"
              "twice = logged(make([], 5))\n"
              "class Box:\n    def push(self, kept=[1]):\n        kept.append(1)\n        return len(kept)\n"
              "def alias():\n    step()\n    return len(X)\n")
    alone = {text: one(editor, text).text for text in ("step()", "twice()", "Box().push()", "alias()", "X")}
    assert alone == {"step()": "5", "twice()": "9", "Box().push()": "2", "alias()": "2", "X": "number[1] [1]"}
    parts = [*alone, *(f"{text} + 0" for text in alone if text != "X"), *alone]
    found = grade(submission(editor), printed(*parts))
    assert [found[1, index].text for index in range(len(parts))] == [
        alone[text.removesuffix(" + 0")] for text in parts]


@pytest.mark.parametrize(("first", "second", "text", "calls"), [
    ("(g(), f())", "f()", "1", 2), ("f()", "(g(), f())[1]", "2", 2), ("f()", "f() + 0", "1", 1),
    ("f()", "(box.set(), f())[1]", "7", 2), ("f()", "np.asarray(f()) + 0", "1", 1),
    ("f()", "sum(map(f, ()))", "0", 1), ("f()", "(lambda call: f())(g)", "1", 2),
])
def test_only_a_parts_single_student_call_is_shared(first: str, second: str, text: str, calls: int) -> None:
    """`g` and `box.set` change what `f` reads, so `f()` after them is another call."""
    editor = ("state = [1]\ndef g():\n    state[0] = 2\ndef f():\n    note(state[0])\n    return state[0]\n"
              "class Box:\n    def set(self):\n        state[0] = 7\nbox = Box()\n")
    hooks = Noting()
    found = grade(submission(editor, NP), printed(first, second), hooks=hooks)
    assert found[1, 1].text == text
    assert len(hooks.notes) == calls


# --- the third code review: what an author may write -----------------------------------------------


@pytest.mark.parametrize("text", [
    "(globals()['x'].append(1), f(v))", "locals()", "vars()", "eval('f(v)')", "exec('x = 1')",
    "setattr(f, 'a', 1)", "delattr(f, 'a')", "__import__('os')", "f.__globals__", "(lambda: globals)()()",
])
@pytest.mark.parametrize("where", ["observe", "setup", "arguments"])
def test_an_author_may_not_reach_around_the_scope(text: str, where: str) -> None:
    case = arguments(2, {"v": "1"}, "f(v)")
    if where == "observe":
        case["parts"][0]["observe"] = text
    elif where == "setup":
        case["setup"] = f"w = {text}"
    else:
        case["arguments"][0]["source"] = text
    with pytest.raises(cp.CaseError, match="may not use"):
        cp.Case.read(case)


def test_the_tables_own_observations_reach_around_nothing() -> None:
    for book in ("aio-ml", "aio-dl"):
        for unit in pa.load_table(ROOT / book)["units"]:
            for item in unit["items"]:
                for part in pa._parts(item):
                    assert cp.refused_names(part["observe"]) == [], item["id"]


@pytest.mark.parametrize(("second", "calls"), [
    ("(x.append(9), f())[1]", 2), ("(x.sort(), f())[1]", 2), ("(np.put(arr, 0, 5), f())[1]", 2),
    ("(np.add(arr, 1, out=arr), f())[1]", 2), ("(plt_like(), f())[1]", 2), ("(it.__next__(), f())[1]", 2),
    ("(next(it), f())[1]", 2), ("x.pop.__call__() + f()", 2),
    ("np.sum(f()) + 0", 1), ("round(float(f()), 3)", 1), ("np.asarray(f()).sum()", 1),
    ("(lambda r: r + 1)(f())", 1), ("[f() for name in 'a,b'.split(',')]", 1), ("pd.Series([f()]).mean()", 1),
])
def test_a_part_that_may_change_something_first_calls_for_itself(second: str, calls: int) -> None:
    editor = ("from textwrap import dedent\nimport pandas as pd\nx = [3, 1]\narr = np.arange(3)\nit = iter(x)\n"
              "plt_like = dedent.__class__\nplt_like = lambda: None\n"
              "def f():\n    note(1)\n    return x[0] + len(x) + int(arr[0])\n")
    hooks = Noting()
    grade(submission(editor, NP), printed("f()", second), hooks=hooks)
    assert len(hooks.notes) == calls


@pytest.mark.parametrize(("editor", "observe", "text"), [
    ("x = [1, 2]\nsum = 0\n", "sum(x)", "3"),
    ("x = [1, 2]\ndef max(v):\n    return 0\n", "max(x)", "2"),
    ("x = [1, 2]\nlen = 5\ndef f(v):\n    return len\n", "(f(x), len(x))", "number[2] [5, 2]"),
    ("import builtins\nbuiltins.sorted = lambda v: [0]\nx = [3, 1]\n", "sorted(x)", "number[2] [1, 3]")])
def test_a_part_keeps_the_real_builtins(editor: str, observe: str, text: str) -> None:
    assert one(editor, observe) == cp.Outcome(0, "value", text)
    assert sorted([2, 1]) == [1, 2]


def test_arguments_and_setup_keep_the_real_builtins() -> None:
    case = {"set": 2, "parts": [{"index": 0, "observe": "f(v, w)"}], "setup": "w = sum(v)",
            "arguments": [{"target": "v", "source": "list(range(4))"}]}
    sub = submission("list = sum = range = 7\ndef f(v, w):\n    return (len(v), w, sum)\n")
    assert grade(sub, case)[2, 0].text == "number[3] [4, 6, 7]"


def test_a_builtin_name_that_is_the_answer_is_the_students() -> None:
    assert one("hash = 12\n", "hash", starter={"hash": "..."}).text == "12"
    assert one("hash = ...\n", "hash", starter={"hash": "..."}).status == "not-set"


@pytest.mark.parametrize("terms", [250, 600, 1500, 20000])
def test_a_line_too_deep_to_read_is_a_problem_and_no_crash(terms: int) -> None:
    editor = f"y = 1\nx = {'+'.join(['1'] * terms)}\nfor i in range(2):\n    pass\n"
    given, replace = "a = 1\n", [cp.Replace("a", "1", "2")]
    for found in (cp.input_problems(given, editor, []), cp.input_problems(given, editor, replace),
                  cp.forbidden(given, editor, [{"banned": ["for"], "scope": "editor"}])):
        assert [(problem.kind, problem.line) for problem in found] in ([("unreadable", 2)], [("unreadable", None)])
        assert "too long or too deeply nested" in found[0].message
    with pytest.raises(cp.InputError):
        list(cp.evaluate(submission(editor, given), [printed("x")]))
    with pytest.raises(cp.InputError):  # nor when the question is not asked first
        list(cp.Session(submission(editor, given)).case(cp.Case.read(printed("y"))))


def test_ordinary_long_code_is_read() -> None:
    chain = "x = 5\nif x == 0:\n    y = 0\n" + "".join(f"elif x == {n}:\n    y = {n}\n" for n in range(1, 60))
    flat = f"z = [{', '.join(['1'] * 3000)}]\ns = {' + '.join(['x'] * 90)}\n"
    assert cp.input_problems("", chain + flat, []) == []
    assert one(chain + flat, "(y, s)").text == "number[2] [5, 450]"


def test_a_part_that_recurses_too_deeply_has_an_outcome() -> None:
    found = one("def f(n):\n    return f(n + 1)\nclass Q:\n    def __deepcopy__(self, memo):\n        return f(1)\nq = Q()\n",
                "f(q and 1)")
    assert found.status == "error" and "RecursionError" in found.detail


@pytest.mark.parametrize("kind", sorted(cp.KINDS))
@pytest.mark.parametrize("value", [
    "np.ma.array([1, 2], mask=[0, 1])", "np.ma.masked", "type('Q', (), {'__getattr__': lambda s, n: 1 / 0})()"])
def test_presence_of_a_value_that_cannot_be_read(value: str, kind: str) -> None:
    session = cp.Session(submission(f"import numpy as np\np = {value}\n"))
    outcome, = session.presence([{"name": "p", "kind": kind}])
    assert outcome.status in ("value", "error") and (outcome.status == "value" or outcome.detail)


@pytest.mark.parametrize("depth", [9, 10, 11, 12, 30])
def test_an_array_and_a_list_have_the_same_depth_limit(depth: int) -> None:
    array = np.ones((1,) * depth)
    for value in (array, array.tolist(), array.astype(object)):
        if depth <= 10:
            assert cp.n1(value) == cp.n1(array)
        else:
            with pytest.raises(cp.Unreadable, match="nested too deeply"):
                cp.n1(value)


_POINTS = {"target": "X", "expected": "np.array([1.0, 2.0])", "source": "np.array([5.0, 6.0])"}


@pytest.mark.parametrize(("change", "put_back"), [
    ("X[:] = [1.0, 2.0]\n", True), ("np.copyto(X, [1.0, 2.0])\n", True),
    ("def f(v):\n    v[...] = np.array([1.0, 2.0])\nf(X)\n", True),
    ("Z = X\nfor i in range(2):\n    Z[i] = i + 1.0\n", True),
    ("X[:] = X - X.mean()\n", False), ("X[0] = 1.0\n", False), ("X *= 2\n", None), ("X.sort()\n", False)])
def test_printed_values_put_back_into_an_input(change: str, put_back: bool | None) -> None:
    given = "import numpy as np\nX = np.array([1.0, 2.0])\n"
    sub = submission(f"{change}y = X * 2\n", given)
    case = {"set": 2, "replace": [_POINTS], "parts": [{"index": 0, "observe": "y"}]}
    if put_back is False:
        assert grade(sub, case)[2, 0].status == "value"
        return
    with pytest.raises(cp.InputError) as caught:
        grade(sub, case)
    problem, = caught.value.problems
    assert (problem.kind, problem.name) == ("input-reassigned", "X")
    if put_back:
        assert "puts the printed values back into `X`" in problem.message
    # On the printed data the same program is right.
    assert put_back is None or grade(sub, printed("y"))[1, 0].text == "number[2] [2, 4]"


def test_values_put_back_are_seen_in_tables_and_pairs_and_not_guessed_at() -> None:
    given = "import pandas as pd\nt, k = pd.DataFrame({'a': [1, 2]}), [3, 4]\n"
    pair = {"target": "t, k", "expected": "pd.DataFrame({'a': [1, 2]}), [3, 4]",
            "source": "pd.DataFrame({'a': [7, 8]}), [3, 5]"}
    case = {"set": 2, "replace": [pair], "parts": [{"index": 0, "observe": "x"}]}
    for change in ("t['a'] = [1, 2]", "k[1] = 4"):
        with pytest.raises(cp.InputError):
            grade(submission(f"{change}\nx = 1\n", given), case)
    # A set may leave one of a pair as it was printed, and an input made from other data is not known.
    same = {**pair, "source": "pd.DataFrame({'a': [1, 2]}), [3, 5]"}
    assert grade(submission("x = 1\n", given), {**case, "replace": [same]})[2, 0].text == "1"
    made = {"target": "v", "expected": "[n, 2]", "source": "[n, 9]"}
    assert grade(submission("v[1] = 2\nx = 1\n", "n = 1\nv = [n, 2]\n"), {**case, "replace": [made]})[2, 0].text == "1"


_STATE = {
    "np.seterr(divide='raise')": ("np.divide(1.0, np.zeros(2))", "number[2] [inf, inf]"),
    "np.mean = None": ("np.mean([1.0, 2.0])", "1.5"),
    "np.linalg.norm = None": ("np.linalg.norm([3.0, 4.0])", "5"),
    "np.set_printoptions(precision=1)": ("str(np.array([1.23456]))", '"[1.23456]"'),
    "pd.set_option('display.precision', 1)": ("pd.get_option('display.precision')", "6"),
    "builtins.sorted = None": ("sorted([2, 1])", "number[2] [1, 2]"),
    "warnings.simplefilter('error')": ("len([f for f in warnings.filters if f[0] == 'error' and f[2] is Warning])", "0"),
    "os.environ['AIO_TEST'] = 'x'": ("os.environ.get('AIO_TEST', 'none')", '"none"'),
    "sys.setrecursionlimit(500)": ("sys.getrecursionlimit() == 500", "False"),
}


@pytest.mark.parametrize("change", _STATE)
@pytest.mark.filterwarnings("ignore")
def test_what_a_part_does_to_the_process_does_not_reach_the_next(change: str) -> None:
    observe, right = _STATE[change]
    head = "import builtins, os, sys, warnings\nimport numpy as np\nimport pandas as pd\n"
    sub = submission(f"{head}def f(x):\n    {change}\n    return x\ndef g():\n    return {observe}\n")
    parts = [{"index": 0, "observe": "f(1)"}, {"index": 1, "observe": "g()"}]
    for order in (parts, parts[::-1], parts[1:]):
        found = {outcome.index: outcome for _set, outcome in cp.evaluate(sub, [{"set": 1, "parts": order}])}
        assert found[1] == cp.Outcome(1, "value", right)


@pytest.mark.filterwarnings("ignore")
def test_what_the_program_does_stays_for_its_parts_and_ends_with_its_check() -> None:
    sub = submission("import numpy as np\nnp.seterr(divide='raise')\ndef g():\n    return np.divide(1.0, np.zeros(1))\n")
    outcomes = grade(sub, printed("g()", "g()"))
    assert [outcome.status for outcome in outcomes.values()] == ["error", "error"]
    assert np.geterr()["divide"] != "raise"


@pytest.mark.parametrize(("value", "passes"), [
    ("np.array(['a', 'b'])", True), ("np.arange(4)", True), ("pd.Series(['a', 'b'])", True), ("[1, 2, 3]", True),
    ("('a', 'b')", True), ("[np.float64(1), 2]", True), ("pd.DataFrame({'a': [1]})", False), ("3", False),
    ("'ab'", False), ("[]", False), ("np.array(3)", False), ("[[1, 2], [3, 4]]", False), ("{'a': 1}", False),
    ("None", False)])
def test_values_are_present_in_any_container(value: str, passes: bool) -> None:
    session = cp.Session(submission(f"import numpy as np\nimport pandas as pd\ny = {value}\n"))
    outcome, = session.presence([{"name": "y", "kind": "values"}])
    assert (outcome.status == "value") is passes
    assert passes or "`y` must be an array, a Series or a list of values." in outcome.detail


def test_a_run_keeps_what_its_hooks_prepared_for_it(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AIO_RUN", "none")

    class Numbered(cp.Hooks):
        runs = 0

        def module(self) -> Any:
            self.runs += 1
            os.environ["AIO_RUN"] = str(self.runs)
            return super().module()

    sub = submission("import os\nrun = os.environ['AIO_RUN']\nos.environ['AIO_RUN'] += 'x'\n", "n = 1\n")
    parts = [{"index": 0, "observe": "run"}, {"index": 1, "observe": "os.environ['AIO_RUN']"}]
    cases = [{"set": number, "parts": parts, "replace": [{"target": "n", "expected": "1", "source": str(number)}]}
             for number in (2, 3)]
    assert [outcome.text for outcome in grade(sub, *cases, hooks=Numbered()).values()] == ['"1"', '"1x"', '"2"', '"2x"']


def test_a_stop_during_a_run_leaves_the_process_as_it_was() -> None:
    before = np.geterr()
    with pytest.raises(KeyboardInterrupt):
        one("import numpy as np\nnp.seterr(all='raise')\nraise KeyboardInterrupt\n", "1")
    assert np.geterr() == before
    assert one("import numpy as np\nx = np.divide(1.0, np.zeros(1))\n", "x").text == "number[1] [inf]"


def test_a_cached_import_works_in_every_set() -> None:
    importlib.import_module("sklearn.model_selection")  # loaded before the first run, as in a worker
    code = ("from sklearn.experimental import enable_halving_search_cv\n"
            "from sklearn.model_selection import HalvingGridSearchCV\nx = n + 1\n")
    cases = [{"set": number, "replace": [{"target": "n", "expected": "1", "source": str(number)}],
              "parts": [{"index": 0, "observe": "x"}]} for number in (2, 3, 4)]
    assert [outcome.text for outcome in grade(submission(code, "n = 1\n"), *cases).values()] == ["3", "4", "5"]


def test_a_builtin_that_the_runner_replaced_is_kept(monkeypatch: pytest.MonkeyPatch) -> None:
    class Asks(cp.Hooks):
        def module(self) -> Any:
            monkeypatch.setattr("builtins.input", lambda prompt="": "typed")
            return super().module()

    sub = submission("import builtins\nx = input()\nbuiltins.input = None\ndef f():\n    return input()\n")
    assert [outcome.text for outcome in grade(sub, printed("x", "input()", "f()"), hooks=Asks()).values()] == [
        '"typed"'] * 3


def test_a_long_chain_of_branches_is_refused_in_true_words() -> None:
    chain = "x = 5\nif x == 0:\n    y = 0\n" + "".join(f"elif x == {n}:\n    y = {n}\n" for n in range(1, 131))
    problem, = cp.input_problems("", chain, [])
    assert problem.kind == "unreadable" and "too long or too deeply nested" in problem.message


def test_a_name_added_to_the_builtins_does_not_reach_the_next_run() -> None:
    code = "import builtins\nseen = hasattr(builtins, 'mine')\nbuiltins.mine = n\n"
    cases = [{"set": number, "replace": [{"target": "n", "expected": "1", "source": str(number)}],
              "parts": [{"index": 0, "observe": "seen"}]} for number in (2, 3)]
    assert [outcome.text for outcome in grade(submission(code, "n = 1\n"), *cases).values()] == ["False", "False"]


@pytest.mark.parametrize("value", ["1", "lambda: 1", "math", "[1]", "type('T', (), {})"])
@pytest.mark.parametrize("owner", ["np", "np.linalg", "builtins"])
def test_a_name_added_to_a_library_does_not_reach_the_next_part_or_set(owner: str, value: str) -> None:
    code = (f"import builtins, math\nimport numpy as np\nseen = hasattr({owner}, 'marker')\n"
            f"def f():\n    {owner}.marker = {value}\n    return n\ndef g():\n    return hasattr({owner}, 'marker')\n")
    parts = [{"index": 0, "observe": "f()"}, {"index": 1, "observe": "g()"}, {"index": 2, "observe": "seen"}]
    cases = [{"set": number, "parts": parts, "replace": [{"target": "n", "expected": "1", "source": str(number)}]}
             for number in (2, 3)]
    found = grade(submission(code, "n = 1\n"), *cases)
    assert [found[number, index].text for number in (2, 3) for index in (0, 1, 2)] == [
        "2", "False", "False", "3", "False", "False"]
    kept = grade(submission(f"{code}{owner}.marker = {value}\n", "n = 1\n"), *cases)  # by the program itself
    assert [kept[number, index].text for number in (2, 3) for index in (1, 2)] == ["True", "False"] * 2


@pytest.mark.parametrize("value", ["np.linalg", "np.mean", "np.linalg.norm", "np.random.default_rng(1)"])
def test_a_librarys_own_object_under_a_new_name_goes(value: str) -> None:
    code = (f"import numpy as np\nseen = hasattr(np, 'marker')\nif n == 2:\n    np.marker = {value}\n"
            f"def f():\n    np.marker = {value}\n    return n\ndef g():\n    return hasattr(np, 'marker')\n"
            "names = len(dir(np))\n")
    parts = [{"index": at, "observe": text} for at, text in enumerate(("seen", "f()", "g()", "names"))]
    cases = [{"set": number, "parts": parts, "replace": [{"target": "n", "expected": "1", "source": str(number)}]}
             for number in (2, 3, 4)]
    size = len(dir(np))
    for _session in range(2):
        found = grade(submission(code, "n = 1\n"), *cases)
        assert [[found[number, index].text for index in range(4)] for number in (2, 3, 4)] == [
            ["False", "2", "True", str(size + 1)], ["False", "3", "False", str(size)],
            ["False", "4", "False", str(size)]]
        assert not hasattr(np, "marker")


_IMPORTS = """
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
from tools.aio import case_program as cp
module = "scipy" if sys.argv[2] == "scipy" else "sklearn.model_selection"
for name in ("numpy", module):
    importlib.import_module(name)
NEW = ("sklearn.model_selection._search_successive_halving", "scipy.optimize")
print(json.dumps([name in sys.modules for name in NEW]))
HEAD = f"import numpy as np, {module}\\n"
LOAD = {"halving": "from sklearn.experimental import enable_halving_search_cv\\n"
                   "from sklearn.model_selection import HalvingGridSearchCV as made\\n",
        "scipy": "import scipy.optimize\\nmade = scipy.optimize.minimize\\n"}[sys.argv[2]]
USE = {"halving": "sklearn.model_selection.HalvingGridSearchCV.__name__",
       "scipy": "scipy.optimize.minimize.__name__"}[sys.argv[2]]
PARTS = [{"index": 0, "observe": "made.__name__"}, {"index": 1, "observe": "g()"}]
def run(code, sets):
    cases = [{"set": s, "parts": PARTS, "replace": [{"target": "n", "expected": "1", "source": str(s)}]} for s in sets]
    return [o.text or o.detail for _s, o in cp.evaluate(cp.Submission("n = 1\\n", HEAD + code), cases)]
indent = "".join("    " + line + "\\n" for line in LOAD.splitlines())
use = f"def g():\\n    return {USE}\\n"
one = run(f"if n == 2:\\n{indent}else:\\n    made = {USE.removesuffix('.__name__')}\\n{use}", (2, 3, 4))
every = run(LOAD + use, (2, 3, 4))
late = run(f"def made():\\n    pass\\ndef g():\\n{indent}    return made.__name__\\n", (2, 3))
print(json.dumps([one, every, late, sys.argv[2] == "scipy" or hasattr(sys.modules["sklearn.model_selection"], "HalvingGridSearchCV")]))
# What came with the import is part of the clean state: under another name it is a student's marker.
mark = f"seen = hasattr({module}, 'marker')\\nmade = str\\n{module}.marker = {USE.removesuffix('.__name__')}\\ndef g():\\n    return seen\\n"
print(json.dumps(run(mark, (2, 3))))
"""


@pytest.mark.parametrize(("which", "made"), [("halving", "HalvingGridSearchCV"), ("scipy", "minimize")])
def test_what_a_late_import_adds_stays_for_parts_sets_and_sessions(which: str, made: str) -> None:
    found = subprocess.run([sys.executable, "-W", "ignore", "-c", _IMPORTS, str(ROOT), which], check=True,
                           capture_output=True, text=True, cwd=ROOT).stdout.splitlines()
    loaded, runs, marks = map(json.loads, found)
    assert loaded[0 if which == "halving" else 1] is False  # so that the first set really loads it
    name = f'"{made}"'
    assert runs == [[name] * 6, [name] * 6, ['"made"', name] * 2, True]
    assert marks == ['"str"', "False"] * 2


def test_a_package_of_which_a_part_is_allowed_reads_short() -> None:
    entry = {"banned": ["np.linalg"], "allow": ["np.linalg.svd", "np.linalg.eigh"], "scope": "editor"}
    assert cp.describe_forbid([entry]) == ["From `np.linalg` you may use only `svd` and `eigh`."]
    mixed = {"banned": ["for", "np.linalg", "matmul"], "allow": ["np.linalg.norm"], "scope": {"functions": ["f", "g"]}}
    assert cp.describe_forbid([mixed]) == [
        f"`f` and `g` may not use {cp._WORDS['for']} or {cp._WORDS['matmul']}.",
        "In `f` and `g`, from `np.linalg` you may use only `norm`."]


@pytest.mark.parametrize(("editor", "hit"), [
    ("np.linalg.eigh(S)", False), ("la = np.linalg\nla.eigh(S)", False), ("from numpy.linalg import eigh\neigh(S)", False),
    ("import numpy.linalg as la\nla.eigh(S)", False), ("print(np.linalg)", False),
    ("try:\n    np.linalg.eigh(S)\nexcept np.linalg.LinAlgError:\n    pass", False),
    ("from numpy.linalg import LinAlgError, eigh", False), ("np.linalg.svd(S)", True), ("la = np.linalg\nla.svd(S)", True),
    ("from numpy.linalg import svd", True), ("f = np.linalg.norm", True)])
def test_what_a_package_ban_with_an_exception_hits(editor: str, hit: bool) -> None:
    forbid = [{"banned": ["np.linalg"], "allow": ["np.linalg.eigh"], "scope": "editor"}]
    assert bool(cp.forbidden("import numpy as np\nS = np.eye(2)\n", editor, forbid)) is hit
