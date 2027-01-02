"""Nothing that runs names the AI tools' old place, `tools/aio` or `tools.aio` (plan sep-003, phase D), but
for the lines here. Records of the past keep the old words, and so do the two books, which py4kids has too:
docs/, the books' folders and this file are not read."""

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
NOT_READ = ("docs/", "aio-ml/", "aio-dl/", "tests/test_aio_tools_mentions.py")
# The old name as it is written, with an escaped point, and built from its two words.
OLD_NAME = re.compile(
    r"""\btools(?:[./]|\\+[./])aio\b(?!-)"""
    r"""|["']tools["']\s*(?:[,/+]|\)\s*/)\s*["']/?aio\b(?!-)""")

# file -> (why, the lines with the old name)
PERMITTED = {
    "AGENTS.md": ("the owner changes it; the plan's note says what the old name means", [
        "- **Shared:** `aio-ml/`, `aio-dl/`, `tools/aio/`, `scripts/aio/`, `docs/plans/aio/`, `docs/designs/014-aio-books.md`.",
        "`tools/aio/tests/ci_local_text.py`, `test_integration.py` and `test_r2_001_checks.py`.",
        "`tools/` (Python verification package; the aio checks, publisher and site export are in `tools/aio/`), `scripts/` (ci-local, pre-merge-guard),"]),
    "aio_tools/case_runs.py": ("part of the program text that the browser records are of", [
        'cp = sys.modules.get("case_program") or sys.modules["tools.aio.case_program"]']),
    "aio_tools/parity_audit.py": ("the first line of both books' tables, which are the same in py4kids", [
        "# The parity audit (plan aio-004, design 019). Reviewer's guide: tools/aio/parity_audit.py."]),
    "pyproject.toml": ("what is left of the old folder is not packed", [
        'exclude = ["aio_tools/tests", "/tools/aio/"]']),
    "tests/test_wheel.py": ("what is left of the old folder is not packed", [
        'OUT = \', "/tools/aio/"]\'  # the end of the wheel\'s `exclude`',
        'old = tree / "tools/aio"',
        'assert {name for name in names if name.startswith("tools/aio/")} == (',
        'set() if excluded else {"tools/aio/__init__.py", "tools/aio/cases.py"})']),
    "tests/test_aio_tools_package.py": ("what is left of the old folder", [
        "the repository, and that what is left of the old folder `tools/aio` cannot take its place.\"\"\"",
        '"""What may be left of `tools/aio` in someone\'s worktree after the move."""',
        'leave_old_files(tmp_path / "tools/aio", kind)',
        'assert [name for name in sys.modules if name == "tools.aio" or name.startswith("tools.aio.")] == []',
        'listed = subprocess.run(["git", "ls-files", "tools/aio"], cwd=REPO, capture_output=True, text=True, check=True)']),
}


def mentions(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if OLD_NAME.search(line)]


def test_only_the_listed_lines_name_the_old_place():
    listed = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], cwd=REPO,
                            capture_output=True, check=True).stdout.decode().split("\0")
    found = {}
    for name in listed:
        path = REPO / name
        if not name or name.startswith(NOT_READ) or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:  # a picture or the like
            continue
        if lines := mentions(text):
            found[name] = lines
    assert found == {name: lines for name, (_why, lines) in PERMITTED.items()}


@pytest.mark.parametrize("line", [
    "from tools.aio import cases", "python -m tools.aio.cli", "see tools/aio/cases.py", r're.compile(r"tools\.aio\b")',
    r'"tools\\.aio"', 'ROOT / "tools" / "aio" / "tests"', "join(root, 'tools', 'aio', 'browser_runs.json')",
    '(ROOT / "tools") / "aio"', '"tools" + "/aio"', "import tools.aio"])
def test_the_old_name_is_seen_however_it_is_written(line):
    assert mentions(f"first\n  {line}\n") == [line]


@pytest.mark.parametrize("line", [
    "from aio_tools import cases", "uv run python -m tools.aio_mirror", "aio_tools/cases.py", '"tools", "aio_tools"',
    "py4kids-tools aio --book x", 'ROOT / "scripts" / "aio"', "the tools/aio-like"])
def test_another_name_is_not_taken_for_it(line):
    assert mentions(line) == []
