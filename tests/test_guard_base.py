"""The command that counts once a repository takes its guard from the shared base (plan sep-002 B).

`main` is first a repository with its own guard ("main"), then one with a pin of the dummy base,
whose versions mark themselves. Every case asserts which guard ran.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from guard_repos import (
    AIO,
    GUARD,
    MODULES,
    NEW_LIST,
    OLD_LIST,
    PLAIN,
    READER,
    REPO,
    SCRIPT,
    WRAPPER,
    Base,
    Link,
    Repos,
    main_files,
    marked_guard,
    reader_of,
    text,
)

pytestmark = pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH")

LIST = "recsys\nroar\n"
NO_TOOLS = {GUARD: None, READER: None}


class Shared(Repos):
    """A repository whose list stands at the top, and the base with its version v1.0.0."""

    def __init__(self, tmp_path, changes=None):
        files = {**main_files(), OLD_LIST: None, NEW_LIST: LIST, **(changes or {})}
        super().__init__(tmp_path, {name: text for name, text in files.items() if text is not None})
        self.base = Base(self)
        self.v1 = self.base.version("v1.0.0")

    def pin(self, commit: str, files=None, modules: str | None = MODULES, at: str | None = None):
        """Propose a pin of the base at `commit`, and judge it."""
        self.start(at)
        self.change({**({".gitmodules": modules} if modules is not None else {}), **(files or {})})
        self.submodule("base", commit)
        return self.judge()

    def adopt(self, commit: str | None = None):
        """Put the adoption of the base on main, as design 020's step 4 does."""
        self.pin(commit or self.v1, NO_TOOLS).passes("v1.0.0", "main")
        self.merge()


@pytest.fixture
def repos(tmp_path):
    return Shared(tmp_path)


@pytest.fixture
def pinned(repos):
    repos.adopt()
    return repos


# --- adoption and pin moves -------------------------------------------------------------------


def test_step_4_as_a_whole(repos):
    # tools/ gone and the pin added, judged by main's own guard; from then on the base's guard runs.
    # Before that, the base's guard is tried on the merged tree.
    repos.pin(repos.v1, NO_TOOLS).passes("v1.0.0", "main")
    repos.merge()
    repos.propose({"n.md": "x\n"}).passes("v1.0.0")
    repos.propose({"recsys/a": "x\n"}).refuses("path under retired root: recsys/a", "v1.0.0")
    repos.propose({"aio-x/reference/p.txt": "x\n"}).refuses("aio reference file", "v1.0.0")


def test_tools_gone_without_a_pin(repos):
    repos.propose(NO_TOOLS).refuses("the merged tree has no ordinary file tools/guard.py", "main")


def test_only_a_final_version_can_be_pinned(repos):
    base = repos.base
    candidate = base.version("v1.1.0-rc1")
    untagged = base.version("nothing", tag=False)
    release = base.version("v1.0.1", branch="release/1.0")
    stray = base.version("v9.9.9", branch="feature/x")
    refused = [
        (candidate, "is a release candidate (v1.1.0-rc1)"),
        (untagged, "carries no tag vX.Y.Z"),
        (stray, "is not on main or a release/ branch"),
        ("1" * 40, "is not in the base repository"),
    ]
    for commit, reason in refused:
        result = repos.pin(commit, NO_TOOLS)
        assert result.guards == [] and result.code == 1, result
        assert f"{commit} {reason}" in result.err, result
    repos.pin(release, NO_TOOLS).passes("v1.0.1", "main")


def refused_by_script(result, reason):
    """Refused by the trusted script itself, before any guard ran."""
    assert (result.code, result.guards, result.out) == (1, [], ""), result
    assert reason in result.err and "FAIL: " in result.err, result


@pytest.mark.parametrize(
    "modules",
    [
        MODULES + '[submodule "more"]\n\tpath = more\n\turl = ../more.git\n',
        MODULES + '[submodule "more"]\n',
        MODULES + "\turl = ../other.git\n",
        MODULES + "\turl = ../py4base.git\n",
        MODULES + "\tupdate = !true\n",
        MODULES.replace("../py4base.git", "https://example.invalid/py4base.git"),
        MODULES.replace("path = base", "path = other"),
        MODULES.replace('"base"', '"other"'),
        '[submodule "base"]\n\tpath = "base\\nsubmodule.base.url=../py4base.git"\n',
        "[submodule\n",
    ],
    ids=[
        "second section",
        "empty second section",
        "second url",
        "url twice",
        "another key",
        "another address",
        "another path",
        "another name",
        "a value with a line break",
        "unreadable",
    ],
)
def test_gitmodules_says_exactly_one_thing(repos, modules):
    refused_by_script(repos.pin(repos.v1, NO_TOOLS, modules), "must hold exactly the section")
    repos.pin(repos.v1, NO_TOOLS, "# the shared base\n" + MODULES).passes("v1.0.0", "main")


def test_pin_and_gitmodules_go_together(repos):
    refused_by_script(repos.pin(repos.v1, NO_TOOLS, None), "no ordinary file .gitmodules")
    refused_by_script(repos.propose({".gitmodules": MODULES}), ".gitmodules without a pin")
    # git itself does not take a link of that name into its index, so the tree is made by hand.
    repos.start()
    repos.change(NO_TOOLS)
    repos.submodule("base", repos.v1)
    target = repos.git("rev-parse", "HEAD:retired_roots.txt")
    entries = repos.git("ls-tree", "HEAD") + f"\n120000 blob {target}\t.gitmodules\n"
    tree = repos.git("mktree", stdin=entries)
    repos.git("update-ref", "HEAD", repos.git("commit-tree", tree, "-p", "HEAD", "-m", "a link"))
    refused_by_script(repos.judge(), "no ordinary file .gitmodules")


def test_no_second_submodule(repos):
    repos.start()
    repos.change({**NO_TOOLS, ".gitmodules": MODULES})
    repos.submodule("base", repos.v1)
    repos.submodule("plain/more", repos.v1)
    refused_by_script(repos.judge(), "a submodule other than base")


@pytest.mark.parametrize("files", [{"base": "x\n"}, {"base/x": "x\n"}, {"base": Link("plain")}])
def test_base_is_a_submodule_or_nothing(repos, files):
    refused_by_script(repos.propose(files), "base is not a submodule")
    repos.propose({"basement/x": "x\n"}).passes("main")


def test_a_pin_taken_over_by_a_folder(pinned):
    pinned.start()
    pinned.git("rm", "-q", "--cached", "base")
    pinned.change({"base/x": "x\n", ".gitmodules": None})
    refused_by_script(pinned.judge(), "base is not a submodule")


def test_a_pin_moves_forward_and_backward(pinned):
    v2 = pinned.base.version("v1.1.0")
    forward = pinned.pin(v2)
    forward.passes("v1.1.0", "v1.0.0")
    assert "backward" not in forward.err
    pinned.merge()
    pinned.propose({"n.md": "x\n"}).passes("v1.1.0")
    backward = pinned.pin(pinned.v1)
    backward.passes("v1.0.0", "v1.1.0")
    assert "the pin moves backward" in backward.err and "two reviewers" in backward.err


def test_a_pin_moves_to_a_candidate(pinned):
    refused_by_script(pinned.pin(pinned.base.version("v1.1.0-rc1")), "is a release candidate")


STOPS = {
    "crashes": marked_guard("v1.0.1").replace("\n\nfrom tools import", "\nraise SystemExit(3)\n\nfrom tools import", 1),
    "does not know --pins": marked_guard("v1.0.1").replace("not in (7, 9)", "!= 7"),
    "refuses": marked_guard("v1.0.1").replace('"scripts/pre-merge-guard-from-main.sh"', '"scripts/else.sh"'),
}


@pytest.mark.parametrize("how", STOPS)
def test_a_new_pins_guard_is_tried_before_it_is_in_force(pinned, how):
    # Final, tagged, on main, and its guard stops in this repository: nothing could be merged later.
    assert STOPS[how] != marked_guard("v1.0.1")
    bad = pinned.base.version("v1.0.1", files={GUARD: STOPS[how]})
    result = pinned.pin(bad)
    assert result.code == 1 and "pre-merge-guard: OK" not in result.out, result
    assert f"the guard of {bad} refuses the merged tree" in result.err, result
    pinned.pin(pinned.base.version("v1.0.2")).passes("v1.0.2", "v1.0.0")


def test_a_pinned_version_without_a_guard(repos):
    (repos.base.work / GUARD).unlink()
    repos.base.git("commit", "-qam", "no guard")
    repos.base.git("tag", "v1.0.1")
    repos.base.git("push", "-q", "--tags", "origin", "HEAD:main")
    commit = repos.base.git("rev-parse", "HEAD")
    refused_by_script(repos.pin(commit, NO_TOOLS), f"{commit} has no tools/guard.py")


def test_a_pinned_version_whose_reader_looks_elsewhere(repos):
    # Its own guard lets everything through; the one in force reads the reader at the pin.
    lax = 'import sys\n\nsys.stderr.write("GUARD-RAN lax\\n")\nprint("pre-merge-guard: OK")\n'
    elsewhere = repos.base.version("v1.0.1", files={GUARD: lax, READER: reader_of(OLD_LIST)})
    repos.pin(elsewhere, NO_TOOLS).refuses(
        "no retired-root list where its tools/retired_roots.py looks", "lax", "main"
    )
    right = repos.base.version("v1.0.2", files={GUARD: lax})
    repos.pin(right, NO_TOOLS).passes("lax", "main")


# --- the base's side --------------------------------------------------------------------------


@pytest.mark.parametrize("how", ["moved", "deleted", "gone from every branch"])
def test_the_tag_of_mains_pin_does_not_stop_the_repository(pinned, how):
    base = pinned.base
    if how == "moved":
        base.version("later", tag=False)
        base.git("tag", "-f", "v1.0.0")
        base.git("push", "-q", "-f", "origin", "v1.0.0")
    else:
        base.git("push", "-q", "origin", ":refs/tags/v1.0.0")
    if how == "gone from every branch":
        base.git("commit", "-q", "--amend", "-m", "written anew")
        base.git("push", "-q", "-f", "origin", "HEAD:main")
    pinned.propose({"n.md": "x\n"}).passes("v1.0.0")
    pinned.propose({"roar/a": "x\n"}).refuses("path under retired root: roar/a", "v1.0.0")


def test_a_base_that_cannot_be_reached(repos):
    away = repos.path / "away.git"
    repos.base.origin.rename(away)
    repos.propose({"n.md": "x\n"}).passes("main")  # no pin anywhere: nobody asks the base
    refused_by_script(repos.pin(repos.v1, NO_TOOLS), "cannot read the base repository")
    away.rename(repos.base.origin)
    repos.adopt()
    repos.base.origin.rename(away)
    refused_by_script(repos.propose({"n.md": "x\n"}), "cannot read the base repository")


# --- branches that are older than main ----------------------------------------------------------


def test_a_branch_cut_before_the_adoption(repos):
    old = repos.main()
    repos.adopt()
    repos.propose({"n.md": "x\n"}, at=old).passes("v1.0.0")
    repos.propose({"recsys/a": "x\n"}, at=old).refuses("path under retired root: recsys/a", "v1.0.0")


def test_a_branch_cut_before_a_pin_move(pinned):
    old = pinned.main()
    pinned.pin(pinned.base.version("v1.1.0")).passes("v1.1.0", "v1.0.0")
    pinned.merge()
    result = pinned.propose({"n.md": "x\n"}, at=old)
    result.passes("v1.1.0")
    assert "backward" not in result.err


def test_step_9_as_a_whole(tmp_path):
    books = "books:\n" + PLAIN + AIO + AIO.replace("aio-x", "aio-y")
    repos = Shared(tmp_path, {"books.yaml": books, "aio-y/a.md": "x\n", "aio_tools/a.py": "x\n"})
    repos.adopt()
    gone = {"books.yaml": "books:\n" + PLAIN, "aio-x": None, "aio-y": None, "aio_tools": None}
    repos.propose({**gone, NEW_LIST: LIST + "aio-x\naio_tools\n"}).refuses(
        "registered book aio-y (root aio-y, model aio) is gone or changed", "v1.0.0"
    )
    repos.propose({**gone, NEW_LIST: LIST + "aio-x\naio-y\naio_tools\n"}).passes("v1.0.0")
    repos.merge()
    repos.propose({"aio_tools/b.py": "x\n"}).refuses("path under retired root: aio_tools/b.py", "v1.0.0")


# --- the way back -------------------------------------------------------------------------------


def go_back(repos, files=None):
    """Propose main without its pin, with the guard's files as `files` has them."""
    repos.start()
    repos.git("rm", "-rqf", "base", ".gitmodules")
    repos.change({GUARD: marked_guard("main"), READER: text(READER), **(files or {})})
    return repos.judge()


def test_the_way_back(pinned):
    go_back(pinned).passes("main", "v1.0.0")  # the restored guard on trial, then the base's
    pinned.merge()
    pinned.propose({"n.md": "x\n"}).passes("main")
    pinned.propose({"recsys/a": "x\n"}).refuses("path under retired root: recsys/a", "main")


def test_the_way_back_after_a_pin_move(pinned):
    pinned.pin(pinned.base.version("v1.1.0")).passes("v1.1.0", "v1.0.0")
    pinned.merge()
    pinned.pin(pinned.v1).passes("v1.0.0", "v1.1.0")  # the newest pin first
    pinned.merge()
    go_back(pinned).passes("main", "v1.0.0")
    pinned.merge()
    pinned.propose({"n.md": "x\n"}).passes("main")


def test_the_way_back_needs_the_newest_guard_before_the_pin(tmp_path):
    repos = Shared(tmp_path, {GUARD: marked_guard("older")})
    repos.land({GUARD: marked_guard("main")})
    repos.adopt()
    repos.git("fetch", "-q", "origin")
    reason = f"are not those of {repos.git('rev-parse', 'origin/main~1')}"
    for files in (
        {GUARD: marked_guard("older")},
        {GUARD: "print('pre-merge-guard: OK')\n"},
        {READER: text(READER) + "# x\n"},
        {SCRIPT: text(SCRIPT) + "# x\n"},
    ):
        refused_by_script(go_back(repos, files), reason)
    repos.start()
    repos.git("rm", "-rqf", "base", ".gitmodules")
    repos.change({"n.md": "x\n"})
    refused_by_script(repos.judge(), reason)
    go_back(repos).passes("main", "v1.0.0")


def test_the_way_back_when_git_does_not_answer(pinned):
    # Two answers that are both empty are not equal files.
    broken = pinned.path / "bin" / "git"
    broken.parent.mkdir()
    broken.write_text(
        f'#!/bin/sh\ncase "$*" in *ls-tree*tools/retired_roots.py*) exit 1;; esac\n'
        f'exec "{shutil.which("git")}" "$@"\n',
        encoding="utf-8",
    )
    broken.chmod(0o755)
    go_back(pinned, {READER: text(READER) + "# x\n"})
    result = pinned.judge(path=str(broken.parent))
    assert result.code != 0 and result.out == "", result
    go_back(pinned).passes("main", "v1.0.0")


def test_the_way_back_with_the_list_where_the_old_guard_does_not_look(tmp_path):
    old = reader_of(OLD_LIST)
    repos = Shared(tmp_path, {READER: old, NEW_LIST: None, OLD_LIST: LIST})
    repos.pin(repos.v1, {**NO_TOOLS, NEW_LIST: LIST}).passes("v1.0.0", "main")
    repos.merge()
    repos.propose({OLD_LIST: None}).passes("v1.0.0")
    repos.merge()
    result = go_back(repos, {READER: old})
    result.refuses("origin/main has no retired-root list", "main")
    result.refuses("refuses the merged tree as the next main", "main")
    go_back(repos, {READER: old, NEW_LIST: None, OLD_LIST: LIST}).passes("main", "v1.0.0")


# --- no other way in ----------------------------------------------------------------------------


def test_a_merge_with_conflicts(pinned):
    old = pinned.main()
    pinned.pin(pinned.base.version("v1.1.0")).passes("v1.1.0", "v1.0.0")
    pinned.merge()
    other = pinned.base.version("v1.2.0")
    refused_by_script(pinned.pin(other, at=old), "proposed merge with origin/main has conflicts")


def test_the_wrapper_follows_mains_pin(pinned):
    pinned.start()
    pinned.change({"n.md": "x\n"})
    pinned.judge(f"bash {WRAPPER} --pr").passes("v1.0.0")


def guard_in_force() -> Path:
    """The guard that judges this repository's pull requests: the base's at its pin, or its own."""
    pinned = REPO / "base" / GUARD
    return pinned if pinned.is_file() else REPO / GUARD


@pytest.mark.parametrize("pins", [False, True], ids=["without --pins", "with --pins"])
def test_this_repositorys_script_fits_the_guard_in_force(pins):
    # Script and guard come from two repositories once the base is pinned. The arguments are the
    # script's, word for word; the guard must understand them and answer.
    options = set(re.findall(r" (--(?:pr|repo|base|head|pins))\b", text(SCRIPT)))
    assert options == {"--pr", "--repo", "--base", "--head", "--pins"}
    head = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=REPO, capture_output=True, text=True, check=True
    ).stdout.strip()
    arguments = ["--pr", "--repo", str(REPO)] + ["--pins", str(REPO)] * pins
    guard = guard_in_force().parents[1]
    result = subprocess.run(
        [sys.executable, "-m", "tools.guard", *arguments, "--base", head, "--head", head],
        cwd=guard, env=os.environ | {"PYTHONPATH": str(guard)}, capture_output=True, text=True, check=False,
    )
    assert (result.returncode, result.stdout) == (0, "pre-merge-guard: OK\n"), result
