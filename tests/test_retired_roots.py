"""Retired book roots (design 016 D6; plan split-002): the matcher and the standing check."""

import subprocess
from pathlib import Path

import pytest

from tools import retired_roots

REPO = Path(__file__).resolve().parents[1]
ROOTS = ["recsys", "roar"]


@pytest.mark.parametrize(
    "path",
    ["recsys", "recsys/x.md", "recsys/units/unit-01/lesson.ipynb", "roar/a/b.py"],
)
def test_paths_under_a_retired_root_match(path):
    assert retired_roots.is_retired(path, ROOTS)


@pytest.mark.parametrize(
    "path",
    [
        "recsys-notes.md",
        "recsysx/a.md",
        "roarer/x",
        "docs/plans/recsys/MOVED.md",
        "docs/designs/011-recsys-book.md",
        "tools/recsys/x.py",
        "python-projects/units/unit-01/lesson.ipynb",
    ],
)
def test_other_paths_do_not_match(path):
    assert not retired_roots.is_retired(path, ROOTS)


def test_retired_paths_is_sorted_and_filtered():
    paths = ["roar/b", "a.md", "recsys/a", "recsys-notes.md"]
    assert retired_roots.retired_paths(paths, ROOTS) == ["recsys/a", "roar/b"]


def test_empty_list_matches_nothing():
    assert retired_roots.retired_paths(["recsys/a"], []) == []


def test_parse_skips_comments_and_blanks():
    assert retired_roots.parse("# header\n\nrecsys  # moved to py4rec\n  roar\n") == ROOTS


@pytest.mark.parametrize("entry", ["recsys/", "a/b", "/recsys", ".", "..", "a b", "a\\b"])
def test_parse_refuses_a_malformed_entry(entry):
    with pytest.raises(ValueError):
        retired_roots.parse(f"recsys\n{entry}\n")


def test_capitals_make_no_difference():
    assert retired_roots.is_retired("Recsys/x.md", ROOTS)
    assert retired_roots.is_retired("roar/x.md", ["ROAR"])


def test_load_unites_both_places(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "retired_roots.txt").write_text("recsys\n", encoding="utf-8")
    (tmp_path / "tools" / "retired_roots.txt").write_text("roar\n", encoding="utf-8")
    assert retired_roots.load(tmp_path) == ROOTS


def test_load_without_the_file_has_no_roots(tmp_path):
    assert retired_roots.load(tmp_path) == []


def test_the_repository_has_its_list_and_no_book_has_left():
    # Change this when a book is retired here. Without the file no merge could be judged.
    assert (REPO / "retired_roots.txt").is_file()
    assert retired_roots.load(REPO) == []


def test_no_tracked_path_is_under_a_retired_root():
    tracked = subprocess.run(
        ["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.split("\0")
    assert retired_roots.retired_paths(filter(None, tracked), retired_roots.load(REPO)) == []


def test_trusted_merge_step_script_is_tracked():
    # Without this script on main no merge can be judged; the guard itself refuses a merge that drops it.
    tracked = subprocess.run(
        ["git", "ls-files", "--error-unmatch", "scripts/pre-merge-guard-from-main.sh"],
        cwd=REPO,
        capture_output=True,
        check=False,
    )
    assert tracked.returncode == 0
