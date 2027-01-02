"""The AI tools are the package `aio_tools` beside `tools` (plan sep-003, phase B): where its commands find
the repository, and that what is left of the old folder `tools/aio` cannot take its place."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
# (module, what its `main` hands the root to, its arguments)
ROOTED = [
    ("publish", "build_all", ["--book", "x", "--all-editions"]),
    ("publish_output", "refresh_output", ["--book", "x", "--owner", "book"]),
    ("case_runs", "load_book_catalog", ["jobs", "--book", "x", "--out", "x.json"]),
    ("site_runnable", "load_book_catalog", ["jobs", "--book", "x", "--out", "x.json"]),
]
ASK = """
import importlib, sys
sys.path.insert(0, sys.argv[1])
module = importlib.import_module(f"aio_tools.{sys.argv[2]}")
def show(root, *_args, **_named):
    print(root)
    raise SystemExit(0)
setattr(module, sys.argv[3], show)
module.main(sys.argv[4:])
"""


def default_root(tree: Path, elsewhere: Path, module: str, receiver: str, arguments: list[str]) -> Path:
    """The root that a command takes when it is run from another folder and given none."""
    done = subprocess.run([sys.executable, "-c", ASK, str(tree), module, receiver, *arguments],
                          cwd=elsewhere, capture_output=True, text=True, check=True)
    return Path(done.stdout.strip())


@pytest.mark.parametrize("module, receiver, arguments", ROOTED, ids=[row[0] for row in ROOTED])
def test_a_command_run_from_another_folder_finds_the_repository(tmp_path, module, receiver, arguments):
    assert default_root(REPO, tmp_path, module, receiver, arguments) == REPO


@pytest.mark.parametrize("module, receiver, arguments", ROOTED, ids=[row[0] for row in ROOTED])
def test_the_old_number_of_folders_would_give_another_root(tmp_path, module, receiver, arguments):
    """The twin: with the count that was right under `tools/`, nothing fails, and the root is wrong."""
    tree = tmp_path / "tree"
    shutil.copytree(REPO / "aio_tools", tree / "aio_tools", ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (tree / "runner").symlink_to(REPO / "runner")
    source = tree / f"aio_tools/{module}.py"
    text = source.read_text(encoding="utf-8")
    assert text.count("Path(__file__).resolve().parents[1]") == 1
    source.write_text(text.replace("parents[1]", "parents[2]"), encoding="utf-8")
    assert default_root(tree, tmp_path, module, receiver, arguments) == tmp_path


def leave_old_files(aio: Path, kind: str) -> None:
    """What may be left of `tools/aio` in someone's worktree after the move."""
    (aio / "__pycache__").mkdir(parents=True)
    for name in ("__init__", "cases", "case_program"):
        (aio / "__pycache__" / f"{name}.{sys.implementation.cache_tag}.pyc").write_bytes(b"old")
        if kind == "the whole package":
            (aio / f"{name}.py").write_text("raise SystemExit('the old package was imported')\n")
    if kind == "a file of someone's":
        (aio / "cases.py").write_text("raise SystemExit('the old package was imported')\n")


@pytest.mark.parametrize("kind", ["only caches", "a file of someone's", "the whole package"])
def test_what_is_left_of_the_old_folder_is_never_imported(tmp_path, kind):
    """Every module of the package and its command line, with the old folder inside `tools`."""
    (tmp_path / "tools").mkdir()
    for path in (REPO / "tools").iterdir():
        if path.name not in ("aio", "__pycache__"):
            (tmp_path / "tools" / path.name).symlink_to(path)
    for name in ("aio_tools", "runner"):
        (tmp_path / name).symlink_to(REPO / name)
    leave_old_files(tmp_path / "tools/aio", kind)
    script = """
import importlib, pkgutil, sys
sys.path.insert(0, sys.argv[1])
import tools, aio_tools
assert list(tools.__path__) == [sys.argv[1] + "/tools"], tools.__path__
found = [module.name for module in pkgutil.walk_packages(aio_tools.__path__, "aio_tools.")
         if not module.name.startswith("aio_tools.tests")]
for name in found:
    importlib.import_module(name)
from tools import cli
try:
    cli.main(["aio", "--version"])
except SystemExit as done:
    assert not done.code, done.code
assert [name for name in sys.modules if name == "tools.aio" or name.startswith("tools.aio.")] == []
print(len(found))
"""
    done = subprocess.run([sys.executable, "-c", script, str(tmp_path)], cwd=tmp_path, capture_output=True,
                          text=True, check=False)
    assert done.returncode == 0, done.stderr
    assert int(done.stdout.splitlines()[-1]) > 30


def test_the_repository_holds_nothing_under_the_old_folder():
    """A merge of an older branch could bring a file back there, where no command would read it."""
    listed = subprocess.run(["git", "ls-files", "tools/aio"], cwd=REPO, capture_output=True, text=True, check=True)
    assert listed.stdout == ""
