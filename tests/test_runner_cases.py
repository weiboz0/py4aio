"""The runner harness's test-case path under CPython (plan cases-001 Phase C.2).

``runner/py/harness.py`` runs a ``case`` check through ``runner/py/case_norm.py``: the case's
files, ``fake_turtle.reset()`` and its prelude (seed, Given block or ``input`` override, the
``turtle_segments`` binding), the redefinition detector, the student's code, an expression case's
``setup`` and ``expr`` with their stdout captured apart, and the raw observation. These tests run
the same harness that Pyodide runs, on the CPython twin, and prove that the observation a correct
program gives hashes (``tools/export/normalise.case_hash`` of ``frame_observation``) to what an
exporter-style run of the reference gives.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PY = ROOT / "runner" / "py"
sys.path.insert(0, str(RUNNER_PY))

import case_norm  # runner/py, as the harness imports it
import fake_turtle
import harness

from tools.export.normalise import case_hash, normalise

KEY = "python-concepts/unit-03-decisions/exercises/e5"

LADDER = """if score >= 90:
    print("Gold")
elif score >= 80:
    print("Silver")
elif score >= 70:
    print("Bronze")
else:
    print("Keep going")
"""


@pytest.fixture
def h(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "path", list(sys.path))
    saved_turtle = sys.modules.get("turtle")
    yield harness.Harness(str(tmp_path))
    if saved_turtle is None:
        sys.modules.pop("turtle", None)
    else:
        sys.modules["turtle"] = saved_turtle


_SESSIONS = iter(range(1, 10_000))


def case_run(h, code, case, *, files=(), check=None):
    """One case request, each in its own fresh session (as the site sends it)."""
    return h.run(
        {
            "code": code,
            "stdin": "",
            "session": f"check-{next(_SESSIONS)}",
            "check": check if check is not None else {"kind": "case"},
            "files": list(files),
            "case": case,
        }
    )


def given_block(names_values: dict[str, object]) -> str:
    return "".join(f"{name} = {value!r}\n" for name, value in names_values.items())


def client_hash(reply: dict, n: int, fmt: dict) -> str | None:
    """What the site computes: normalise stdout with the item's format, frame, hash."""
    obs = reply.get("observation")
    if reply["status"] != "ok" or obs is None:
        return None
    stdout = normalise(obs["stdout"], case=fmt["case"], whitespace=fmt.get("whitespace", "collapse"),
                       aliases=fmt.get("aliases"))
    framed = case_norm.frame_observation(stdout, obs["observed"], obs.get("canonical"))
    return case_hash(KEY, n, framed)


def reference_hash(solution: str, names: list[str], values: dict, n: int, fmt: dict) -> str:
    """An exporter-style run of the reference (design 015 D3): givens replaced, asserts stripped,
    the case prelude prepended, stdout captured, then normalised, framed and hashed."""
    import contextlib
    import io

    program = case_norm.case_prelude(n) + case_norm.strip_top_level_asserts(
        case_norm.replace_given(solution, names, values)
    )
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        exec(compile(program, "solution", "exec"), {"__name__": "__main__"})  # noqa: S102
    stdout = normalise(buffer.getvalue(), case=fmt["case"], whitespace=fmt.get("whitespace", "collapse"))
    return case_hash(KEY, n, case_norm.frame_observation(stdout, False, None))


FMT = {"case": "sensitive", "hint": "one line"}


# --- given-values -------------------------------------------------------------------------------


@pytest.mark.parametrize(("score", "medal"), [(95, "Gold"), (85, "Silver"), (72, "Bronze"), (10, "Keep going")])
def test_medal_ladder_observes_the_program_stdout(h, score, medal):
    reply = case_run(h, LADDER, {"n": 1, "given_names": ["score"], "given_block": f"score = {score}\n"})
    assert reply["status"] == "ok", reply["stderr"]
    assert reply["observation"] == {"stdout": f"{medal}\n", "observed": False}
    assert reply["stdout"] == f"{medal}\n"
    assert "redefines" not in reply and "student_stdout" not in reply


def test_a_correct_ladder_hashes_as_the_reference_on_all_cases(h):
    solution = "score = 95\n" + LADDER + 'assert True  # the sample assert\n'
    for n, score in enumerate([95, 85, 72, 10, 90, 80, 70, 89, 79, 0], start=1):
        reply = case_run(h, LADDER, {"n": n, "given_names": ["score"], "given_block": given_block({"score": score})})
        assert client_hash(reply, n, FMT) == reference_hash(solution, ["score"], {"score": score}, n, FMT)


def test_print_gold_passes_one_case_in_ten(h):
    solution = "score = 95\n" + LADDER
    passed = 0
    for n, score in enumerate([95, 85, 72, 10, 90, 80, 70, 89, 79, 0], start=1):
        reply = case_run(h, 'print("Gold")\n', {"n": n, "given_names": ["score"], "given_block": given_block({"score": score})})
        passed += client_hash(reply, n, FMT) == reference_hash(solution, ["score"], {"score": score}, n, FMT)
    assert passed == 2  # 95 and 90 are both Gold


def test_redefining_a_given_is_reported_and_nothing_runs(h, tmp_path):
    code = 'score = 95\nprint("ran")\n'
    reply = case_run(h, code, {"n": 2, "given_names": ["score"], "given_block": "score = 85\n"})
    assert reply["redefines"] == ["score"]
    assert reply["stdout"] == "" and reply["status"] == "ok"
    assert "observation" not in reply


def test_reading_before_writing_is_not_a_redefinition(h):
    reply = case_run(h, "n = n // 10\nprint(n)\n", {"n": 1, "given_names": ["n"], "given_block": "n = 123\n"})
    assert "redefines" not in reply
    assert reply["observation"] == {"stdout": "12\n", "observed": False}


def test_an_error_fails_the_case_with_editor_line_numbers_and_no_observation(h):
    reply = case_run(h, "print(score)\nprint(1 / 0)\n", {"n": 1, "given_names": ["score"], "given_block": "score = 7\n"})
    assert reply["status"] == "error"
    assert "observation" not in reply
    assert reply["stdout"] == "7\n"
    assert 'File "main.py", line 2' in reply["stderr"]
    assert "ZeroDivisionError" in reply["stderr"]


def test_the_case_seed_matches_the_export(h):
    import random

    code = "import random\nprint(random.randint(1, 10**9))\n"
    for n in (1, 2, 7):
        reply = case_run(h, code, {"n": n})
        random.seed(case_norm.case_seed(n))
        assert reply["observation"]["stdout"] == f"{random.randint(1, 10**9)}\n"


def test_observe_joins_the_program_stdout(h):
    code = "i = 0\nwhile i < limit:\n    i += 1\nprint('done')\n"
    reply = case_run(h, code, {"n": 3, "given_names": ["limit"], "given_block": "limit = 4\n", "observe": "i"})
    assert reply["observation"] == {"stdout": "done\n", "observed": True, "canonical": "4"}


def test_an_observed_none_differs_from_no_observation(h):
    reply = case_run(h, "x = None\n", {"n": 1, "observe": "x"})
    assert reply["observation"] == {"stdout": "", "observed": True, "canonical": "None"}
    plain = case_run(h, "x = None\n", {"n": 1})
    assert plain["observation"] == {"stdout": "", "observed": False}
    assert client_hash(reply, 1, FMT) != client_hash(plain, 1, FMT)


# --- expression ---------------------------------------------------------------------------------


GARDEN = """def border(width, length):
    return 2 * (width + length)

print(border(3, 4))
"""


def test_expression_observes_only_setup_and_expr_output(h):
    reply = case_run(h, GARDEN, {"n": 4, "setup": "w = 8\nprint('setting up')", "expr": "border(w, 5)"})
    assert reply["status"] == "ok", reply["stderr"]
    assert reply["student_stdout"] == "14\n"
    assert reply["observation"] == {"stdout": "setting up\n", "observed": True, "canonical": "26"}
    assert reply["stdout"] == "14\nsetting up\n"


def test_expression_identity_predicate_and_float_canonical(h):
    code = "def closest(pts):\n    return min(pts, key=lambda p: p[0] ** 2 + p[1] ** 2)\n"
    reply = case_run(h, code, {"n": 1, "setup": "pts = [(1, 2), (0, 1)]", "expr": "closest(pts) is pts[1]"})
    assert reply["observation"]["canonical"] == "True"
    reply = case_run(h, "def third(x):\n    return x / 3\n", {"n": 2, "expr": "third(1)"})
    assert reply["observation"]["canonical"] == case_norm.canonical(1 / 3)


def test_expression_class_method_and_global_state(h):
    code = "class Rect:\n    def __init__(self, w, h):\n        self.w, self.h = w, h\n    def area(self):\n        return self.w * self.h\n"
    assert case_run(h, code, {"n": 1, "expr": "Rect(3, 4).area()"})["observation"]["canonical"] == "12"
    code = "def add(inv, item):\n    inv[item] = inv.get(item, 0) + 1\n"
    reply = case_run(h, code, {"n": 1, "setup": "inv = {'pen': 1}\nadd(inv, 'pen')\nadd(inv, 'ink')", "expr": "inv"})
    assert reply["observation"]["canonical"] == "{'ink': 1, 'pen': 2}"


def test_a_value_without_a_value_repr_fails_the_case(h):
    reply = case_run(h, "class Box:\n    pass\n", {"n": 1, "expr": "Box()"})
    assert reply["status"] == "error"
    assert "observation" not in reply
    assert "CaseError" in reply["stderr"]


def test_a_missing_function_fails_the_case_with_its_name_error(h):
    reply = case_run(h, "print('hi')\n", {"n": 1, "expr": "border(1, 2)"})
    assert reply["status"] == "error"
    assert "NameError" in reply["stderr"] and "<expr>" in reply["stderr"]
    assert reply["student_stdout"] == "hi\n"


def test_an_expression_that_exits_has_no_value(h):
    reply = case_run(h, "import sys\ndef f():\n    sys.exit(0)\n", {"n": 1, "expr": "f()"})
    assert reply["status"] == "error"
    assert "observation" not in reply


# --- stdin --------------------------------------------------------------------------------------


def test_stdin_lines_feed_input_without_the_prompt(h):
    code = 'name = input("Name? ")\nage = int(input("Age? "))\nprint(f"{name} is {age}")\n'
    reply = case_run(h, code, {"n": 1, "stdin_lines": ["Sam", "12"]})
    assert reply["observation"] == {"stdout": "Sam is 12\n", "observed": False}


def test_stdin_past_the_last_line_is_eof(h):
    reply = case_run(h, "input()\ninput()\n", {"n": 1, "stdin_lines": ["one"]})
    assert reply["status"] == "error" and "EOFError" in reply["stderr"]


# --- isolation, files, turtle -------------------------------------------------------------------


def test_each_case_starts_with_only_its_files(h):
    code = "with open('log.txt', 'a') as f:\n    f.write('x')\nprint(open('log.txt').read(), open('scores.txt').read().split())\n"
    item_file = {"path": "scores.txt", "data": "3\n5\n", "encoding": "utf-8"}
    for _ in range(2):
        reply = case_run(h, code, {"n": 1, "files": [{"path": "log.txt", "data": "", "encoding": "utf-8"}]}, files=[item_file])
        assert reply["observation"]["stdout"] == "x ['3', '5']\n"


def test_a_case_file_written_then_read(h):
    code = "with open('out.txt', 'w') as f:\n    f.write(word * 2)\nprint(open('out.txt').read())\n"
    reply = case_run(h, code, {"n": 1, "given_names": ["word"], "given_block": "word = 'ab'\n"})
    assert reply["observation"]["stdout"] == "abab\n"


def test_a_fresh_namespace_per_case(h):
    case_run(h, "leak = 1\n", {"n": 1})
    reply = case_run(h, "print(leak)\n", {"n": 2})
    assert reply["status"] == "error" and "NameError" in reply["stderr"]


def test_a_failing_case_then_a_passing_one(h):
    bad = case_run(h, LADDER, {"n": 1, "given_names": ["score"], "given_block": "score = 'x'\n"})
    assert bad["status"] == "error"
    good = case_run(h, LADDER, {"n": 2, "given_names": ["score"], "given_block": "score = 85\n"})
    assert good["observation"] == {"stdout": "Silver\n", "observed": False}


def test_turtle_segments_are_bound_and_reset_per_case(h):
    code = "import turtle\nt = turtle.Turtle()\nfor _ in range(sides):\n    t.forward(10)\n    t.left(90)\n"
    first = case_run(h, code, {"n": 1, "given_names": ["sides"], "given_block": "sides = 2\n", "observe": "len(turtle_segments())"})
    assert first["observation"]["canonical"] == "2", first["stderr"]
    second = case_run(h, code, {"n": 2, "given_names": ["sides"], "given_block": "sides = 3\n", "observe": "len(turtle_segments())"})
    assert second["observation"]["canonical"] == "3"
    assert len(second["segments"]) == 3
    # The recorder is module-level: it holds the last case's drawing only.
    assert len(fake_turtle.segments()) == 3


# --- the Given panel's Run ----------------------------------------------------------------------


def test_given_panel_run_applies_the_block_as_a_prelude_and_keeps_run_semantics(h):
    reply = case_run(h, "print(score)\nprint(1 / 0)\n", {"given_block": "score = 95\n"}, check={"kind": "output", "turtle": False})
    assert reply["stdout"] == "95\n"
    assert reply["status"] == "error"
    assert 'File "main.py", line 2' in reply["stderr"]
    for key in ("observation", "student_stdout", "redefines"):
        assert key not in reply
    # A redefinition is just run on Run.
    reply = case_run(h, "score = 1\nprint(score)\n", {"given_block": "score = 95\n"}, check={"kind": "output", "turtle": False})
    assert reply["stdout"] == "1\n"


def test_harness_imports_case_norm_at_module_level():
    assert harness.case_norm is case_norm


# --- SystemExit parity, exporter vs browser harness (cases-001 content review [codex] R1) ---

def _export_run(program, *, setup=None, expr=None, observe=None):
    from tools.export import answers
    return answers._case_run_once(program, (), (), 1, None, setup, expr, observe, 0, 20)


@pytest.mark.parametrize(
    ("program", "case", "ok"),
    [
        # exit() / exit(0) in the program ends it normally; the observation still runs.
        ('x = 4\nprint("a")\nexit()\nprint("never")\n', {"observe": "x"}, True),
        ('x = 4\nprint("a")\nraise SystemExit(0)\n', {"observe": "x"}, True),
        # Any other exit code is the case's error.
        ('print("a")\nraise SystemExit(3)\n', {}, False),
        # An exit while the expression is evaluated never gave a value: an error on both sides.
        ('def f():\n    raise SystemExit(0)\n', {"expr": "f()"}, False),
        ('x = 1\n', {"observe": "exit()"}, False),
    ],
)
def test_system_exit_is_handled_alike_in_the_exporter_and_the_harness(h, program, case, ok):
    exported = _export_run(program, setup=case.get("setup"), expr=case.get("expr"), observe=case.get("observe"))
    reply = case_run(h, program, {"n": 1, **case})
    assert (exported["status"] == "ok") is ok
    assert (reply["status"] == "ok") is ok
    if ok:
        assert reply["observation"]["observed"] == exported["observed"]
        assert reply["observation"].get("canonical") == exported["canonical"]
        assert reply["observation"]["stdout"] == exported["stdout"]
    else:
        assert reply.get("observation") is None
