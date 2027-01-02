"""The wheel holds the grader where aio_tools/case_program.py looks for it, and no aio test (plan
sep-003). Built here, unpacked outside the checkout and used from there. `uv build` takes hatchling,
the build's own tool, from uv's cache or else from the network."""

import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
GRADE = """
import sys
sys.path.insert(0, sys.argv[1])
from aio_tools import case_program, parity_audit
assert parity_audit.case_program is case_program is sys.modules["case_program"]
case = {"set": 1, "parts": [{"index": 0, "observe": "x"}]}
found = list(case_program.evaluate(case_program.Submission("", "x = [1, 2.0]"), [case]))
print(parity_audit.__file__, case_program.__file__, found[0][1].text, sep="\\n")
"""

OUT = ', "/tools/aio/"]'  # the end of the wheel's `exclude`


def test_a_wheel_outside_the_checkout_grades_a_program(tmp_path):
    subprocess.run(["uv", "build", "-q", "--wheel", "--out-dir", str(tmp_path), str(REPO)], check=True)
    wheel, = tmp_path.glob("*.whl")
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        archive.extractall(unpacked)
    assert [name for name in names if "/tests/" in name] == []
    assert {name.split("/")[0] for name in names if ".dist-info/" not in name} == {"tools", "aio_tools", "runner"}
    assert [name for name in names if name.startswith("runner/")] == ["runner/py/case_program.py"]
    done = subprocess.run([sys.executable, "-I", "-c", GRADE, str(unpacked)], cwd=tmp_path,
                          capture_output=True, text=True, check=True)
    assert done.stdout.splitlines() == [str(unpacked / "aio_tools/parity_audit.py"),
                                        str(unpacked / "runner/py/case_program.py"), "number[2] [1, 2]"]


@pytest.mark.parametrize("excluded", [True, False], ids=["as it is", "without its line"])
def test_what_is_left_of_the_old_folder_is_not_packed(tmp_path, excluded):
    """In a copy, with two old files that no one tracks. The second case shows that the line is needed."""
    tree = tmp_path / "tree"
    for folder in ("tools", "aio_tools"):
        shutil.copytree(REPO / folder, tree / folder, ignore=shutil.ignore_patterns("aio", "tests", "__pycache__"))
    (tree / "runner/py").mkdir(parents=True)
    shutil.copy(REPO / "runner/py/case_program.py", tree / "runner/py")
    project = (REPO / "pyproject.toml").read_text(encoding="utf-8")
    assert project.count(OUT) == 1
    (tree / "pyproject.toml").write_text(project if excluded else project.replace(OUT, "]"), encoding="utf-8")
    old = tree / "tools/aio"
    old.mkdir()
    for name in ("__init__.py", "cases.py"):
        (old / name).write_text("", encoding="utf-8")
    subprocess.run(["uv", "build", "-q", "--wheel", "--out-dir", str(tmp_path), str(tree)], check=True)
    wheel, = tmp_path.glob("*.whl")
    with zipfile.ZipFile(wheel) as archive:
        names = set(archive.namelist())
    assert {"tools/cases.py", "aio_tools/cases.py"} <= names
    assert {name for name in names if name.startswith("tools/aio/")} == (
        set() if excluded else {"tools/aio/__init__.py", "tools/aio/cases.py"})
