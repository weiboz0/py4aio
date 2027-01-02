"""The wheel holds the grader where tools/aio/case_program.py looks for it, and no aio test (plan
sep-003). Built here, unpacked outside the checkout and used from there. `uv build` takes hatchling,
the build's own tool, from uv's cache or else from the network."""

import subprocess
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GRADE = """
import sys
sys.path.insert(0, sys.argv[1])
from tools.aio import case_program, parity_audit
assert parity_audit.case_program is case_program is sys.modules["case_program"]
case = {"set": 1, "parts": [{"index": 0, "observe": "x"}]}
found = list(case_program.evaluate(case_program.Submission("", "x = [1, 2.0]"), [case]))
print(parity_audit.__file__, case_program.__file__, found[0][1].text, sep="\\n")
"""


def test_a_wheel_outside_the_checkout_grades_a_program(tmp_path):
    subprocess.run(["uv", "build", "-q", "--wheel", "--out-dir", str(tmp_path), str(REPO)], check=True)
    wheel, = tmp_path.glob("*.whl")
    unpacked = tmp_path / "unpacked"
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        archive.extractall(unpacked)
    assert [name for name in names if "/tests/" in name] == []
    assert [name for name in names if name.startswith("runner/")] == ["runner/py/case_program.py"]
    done = subprocess.run([sys.executable, "-I", "-c", GRADE, str(unpacked)], cwd=tmp_path,
                          capture_output=True, text=True, check=True)
    assert done.stdout.splitlines() == [str(unpacked / "tools/aio/parity_audit.py"),
                                        str(unpacked / "runner/py/case_program.py"), "number[2] [1, 2]"]
