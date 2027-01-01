"""`guard.py --pr` merge-tree check and the trusted-base merge step (design 016 D6; plan split-002).

Every case builds real temporary git repositories: a bare `origin`, a `seed` clone that publishes
`main`, and a `work` clone holding the branch under test.
"""

import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = "scripts/pre-merge-guard-from-main.sh"
GUARD_FILES = ("tools/guard.py", "tools/retired_roots.py")
OLD_GUARD = 'print("pre-merge-guard: OK")\n'


@pytest.fixture
def env(tmp_path):
    config = tmp_path / "gitconfig"
    config.write_text(
        "[user]\n\tname = Test\n\temail = test@example.invalid\n"
        "[init]\n\tdefaultBranch = main\n[commit]\n\tgpgsign = false\n",
        encoding="utf-8",
    )
    tmp = tmp_path / "tmp"
    tmp.mkdir()
    return os.environ | {
        "GIT_CONFIG_GLOBAL": str(config),
        "GIT_CONFIG_NOSYSTEM": "1",
        "TMPDIR": str(tmp),
    }


def git(cwd, env, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True
    ).stdout


def write(root: Path, files: dict[str, str]):
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def commit(root, env, files, message="change"):
    write(root, files)
    git(root, env, "add", "-A")
    git(root, env, "commit", "-q", "-m", message)


def make_origin(tmp_path, env, files):
    """A bare origin whose main holds what every guard run needs and `files` (None: left out);
    return (origin, seed clone)."""
    needed = {name: (REPO / name).read_text(encoding="utf-8") for name in (SCRIPT, *GUARD_FILES)}
    origin = tmp_path / "origin.git"
    git(tmp_path, env, "init", "-q", "--bare", str(origin))
    seed = tmp_path / "seed"
    git(tmp_path, env, "clone", "-q", str(origin), str(seed))
    files = {"books.yaml": "books: []\n", **needed, **files}
    commit(seed, env, {name: text for name, text in files.items() if text is not None}, "main")
    git(seed, env, "push", "-q", "origin", "HEAD:main")
    return origin, seed


def branch(tmp_path, env, origin, files, start="origin/main"):
    work = tmp_path / "work"
    git(tmp_path, env, "clone", "-q", str(origin), str(work))
    git(work, env, "checkout", "-q", "-b", "feature", start)
    if files:
        commit(work, env, files, "feature")
    return work


def run_guard(work, env, head="HEAD"):
    """Run the repository's own guard (the code under test), trusted mode, on `work` pinned to
    `head` and the freshly fetched origin/main."""
    git(work, env, "fetch", "-q", "origin")
    base = git(work, env, "rev-parse", "origin/main").strip()
    head = git(work, env, "rev-parse", head).strip()
    return subprocess.run(
        [sys.executable, "-m", "tools.guard", "--pr", "--repo", str(work), "--base", base, "--head", head],
        cwd=REPO,
        env=env | {"PYTHONPATH": str(REPO)},
        capture_output=True,
        text=True,
        check=False,
    )


LIST = {"retired_roots.txt": "recsys\nroar\n"}


def test_branch_adding_a_file_under_a_retired_root_fails(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(tmp_path, env, origin, {"recsys/new-file.md": "x\n"})
    result = run_guard(work, env)
    assert result.returncode == 1
    assert "FAIL: path under retired root: recsys/new-file.md" in result.stdout.splitlines()


def test_quoted_path_under_a_retired_root_fails(tmp_path, env):
    # `git ls-tree` without -z would print this name quoted ("recsys/a\tb.md"), dodging the match.
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(tmp_path, env, origin, {"recsys/a\tb.md": "x\n"})
    assert "FAIL: path under retired root: recsys/a\tb.md" in run_guard(work, env).stdout


def test_guard_scans_the_pinned_head_not_the_current_checkout(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(tmp_path, env, origin, {"recsys/x.md": "x\n"})
    pinned = git(work, env, "rev-parse", "HEAD").strip()
    git(work, env, "checkout", "-q", "--detach", "origin/main")
    result = run_guard(work, env, head=pinned)
    assert "FAIL: path under retired root: recsys/x.md" in result.stdout.splitlines()


def test_trusted_checks_read_the_pinned_head_not_the_checkout(tmp_path, env):
    # A committed secret-like file, a conflict marker and a registry entry in the pinned head are
    # found even when the checkout's index and working tree no longer show them.
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(tmp_path, env, origin, {".env": "x\n", "notes.md": "<<<<<<< ours\n"})
    git(work, env, "rm", "-q", "--cached", ".env")
    write(work, {"notes.md": "resolved\n", "books.yaml": "not: [valid"})
    lines = run_guard(work, env).stdout.splitlines()
    assert "FAIL: tracked secret-like file: .env" in lines
    assert "FAIL: conflict markers found" in lines


def test_clean_branch_passes(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(
        tmp_path,
        env,
        origin,
        {"notes.md": "x\n", "recsys-notes.md": "x\n", "docs/plans/recsys/MOVED.md": "x\n"},
    )
    result = run_guard(work, env)
    assert (result.returncode, result.stdout) == (0, "pre-merge-guard: OK\n"), result.stderr


def test_branch_list_cannot_shrink_mains_list(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(
        tmp_path,
        env,
        origin,
        {"retired_roots.txt": "# emptied\n", "recsys/new-file.md": "x\n"},
    )
    result = run_guard(work, env)
    assert result.returncode == 1
    assert "FAIL: path under retired root: recsys/new-file.md" in result.stdout.splitlines()


@pytest.mark.parametrize("branch_list", ["recsys\nroar\n", None])
def test_branch_cannot_drop_a_retired_root_from_the_list(tmp_path, env, branch_list):
    origin, _ = make_origin(tmp_path, env, {"retired_roots.txt": "recsys\nroar\nlater\n"})
    work = branch(tmp_path, env, origin, {"notes.md": "x\n"})
    if branch_list is None:
        git(work, env, "rm", "-q", "retired_roots.txt")
    else:
        write(work, {"retired_roots.txt": branch_list})
    git(work, env, "commit", "-q", "-am", "drop")
    lines = run_guard(work, env).stdout.splitlines()
    assert "FAIL: retired root dropped from the list: later" in lines
    if branch_list is None:
        assert "FAIL: retired root dropped from the list: recsys" in lines


def test_branch_may_add_a_retired_root(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, LIST)
    work = branch(tmp_path, env, origin, {"retired_roots.txt": "recsys\nroar\nnewbook\n"})
    result = run_guard(work, env)
    assert (result.returncode, result.stdout) == (0, "pre-merge-guard: OK\n"), result.stderr


def test_file_already_on_main_under_a_retired_root_fails(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, {**LIST, "roar/left-behind.md": "x\n"})
    work = branch(tmp_path, env, origin, {"notes.md": "x\n"})
    result = run_guard(work, env)
    assert "FAIL: path under retired root: roar/left-behind.md" in result.stdout.splitlines()


def test_trusted_run_without_mains_list_fails(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, {"notes.md": "x\n"})
    work = branch(tmp_path, env, origin, {**LIST, "notes2.md": "x\n"})
    result = run_guard(work, env)
    assert result.returncode == 1
    assert "origin/main has no retired-root list" in result.stdout


def test_malformed_main_list_fails_closed(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, {"retired_roots.txt": "recsys/\n"})
    work = branch(tmp_path, env, origin, {"notes.md": "x\n"})
    result = run_guard(work, env)
    assert result.returncode == 1
    assert "FAIL: retired-root list of origin/main unreadable:" in result.stdout


def test_conflicting_merge_fails(tmp_path, env):
    origin, seed = make_origin(tmp_path, env, {**LIST, "shared.md": "base\n"})
    work = branch(tmp_path, env, origin, {"shared.md": "branch\n"})
    commit(seed, env, {"shared.md": "main\n"})
    git(seed, env, "push", "-q", "origin", "HEAD:main")
    result = run_guard(work, env)
    assert result.returncode == 1
    assert "FAIL: proposed merge with origin/main has conflicts" in result.stdout.splitlines()


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--repo", "."], "not understood: --repo ."),
        (["--pr"], "not understood: --pr"),
        (["--pr", "--repo", "."], "not understood: --pr --repo ."),
        (["--pr", "--repo", ".", "--repo", ".", "--base", "a", "--head", "b"], "not understood"),
        (
            ["--pr", "--repo", "/nonexistent/py4kids", "--base", "a" * 40, "--head", "b" * 40],
            "no such directory: /nonexistent/py4kids",
        ),
        (["--pr", "--repo", ".", "--base", "main", "--head", "b" * 40], "not a commit id: main"),
        (["--pr", "--repo", ".", "--base", "0" * 40, "--head", "0" * 40], "not a commit id: 0000"),
        (["--pr", "--other"], "not understood: --pr --other"),
        (["--pr", "--pr"], "not understood: --pr --pr"),
    ],
)
def test_bad_arguments_exit_2(args, message):
    result = subprocess.run(
        [sys.executable, "-m", "tools.guard", *args],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 2
    assert message in result.stderr


def test_stale_edit_of_a_file_main_deleted_reports_conflict_and_path(tmp_path, env):
    origin, seed = make_origin(tmp_path, env, {"recsys/a.md": "old\n"})
    work = branch(tmp_path, env, origin, {"recsys/a.md": "edited\n"})
    git(seed, env, "rm", "-q", "recsys/a.md")
    commit(seed, env, LIST, "retire recsys")
    git(seed, env, "push", "-q", "origin", "HEAD:main")
    lines = run_guard(work, env).stdout.splitlines()
    assert "FAIL: proposed merge with origin/main has conflicts" in lines
    assert "FAIL: path under retired root: recsys/a.md" in lines


# --- the trusted-base merge step ------------------------------------------------------------
# These run the production invocation (a throwaway `uv run --isolated --no-project` interpreter).

pytestmark_uv = pytest.mark.skipif(shutil.which("uv") is None, reason="uv not on PATH")

MARKER = "TOOLS-PACKAGE-FROM "


def trusted_main_files():
    files = {name: (REPO / name).read_text(encoding="utf-8") for name in GUARD_FILES}
    # Report which guard ran, to prove that it is main's copy.
    files["tools/guard.py"] = files["tools/guard.py"].replace(
        "\nimport yaml\n", f"\nimport yaml\nsys.stderr.write({MARKER!r} + __file__ + '\\n')\n"
    )
    for name in (SCRIPT, "scripts/pre-merge-guard.sh"):
        files[name] = (REPO / name).read_text(encoding="utf-8")
    return {**files, **LIST}


OLD_WRAPPER = '#!/usr/bin/env bash\ncd "$(dirname "$0")/.."\nexec python -m tools.guard "$@"\n'


def stale_origin(tmp_path, env):
    """Origin whose history has a pre-mechanism commit (old guard) and then main's mechanism."""
    origin, seed = make_origin(
        tmp_path,
        env,
        {
            "tools/__init__.py": "",
            "tools/guard.py": OLD_GUARD,
            "scripts/pre-merge-guard.sh": OLD_WRAPPER,
        },
    )
    old = git(seed, env, "rev-parse", "HEAD").strip()
    commit(seed, env, trusted_main_files(), "mechanism")
    git(seed, env, "push", "-q", "origin", "HEAD:main")
    return origin, old


def pushed_branch(tmp_path, env, origin, files, start):
    work = branch(tmp_path, env, origin, files, start=start)
    git(work, env, "push", "-q", "origin", "feature")
    return work


def run_trusted(work, env, command):
    """Run a merge-step command in the branch checkout, as the workflow does."""
    return subprocess.run(
        ["bash", "-c", command],
        cwd=work,
        env=env | {"PATH": f"{Path(sys.executable).parent}:{env['PATH']}"},
        capture_output=True,
        text=True,
        check=False,
    )


MAINS_SCRIPT = (
    f's=$(git show origin/main:{SCRIPT}) && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main'
)


def assert_cleaned_up(work, env):
    assert len(git(work, env, "worktree", "list", "--porcelain").strip().split("\n\n")) == 1
    assert list(Path(env["TMPDIR"]).iterdir()) == []


def assert_mains_tools_ran(result, env):
    sources = [line for line in result.stderr.splitlines() if line.startswith(MARKER)]
    assert sources and all(line[len(MARKER) :].startswith(env["TMPDIR"]) for line in sources)


@pytestmark_uv
def test_stale_branch_passes_its_own_old_guard_but_fails_mains(tmp_path, env):
    origin, old = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"recsys/x.md": "x\n"}, old)

    own = run_trusted(work, env, "bash scripts/pre-merge-guard.sh --pr")
    assert (own.returncode, own.stdout) == (0, "pre-merge-guard: OK\n")

    git(work, env, "fetch", "-q", "origin")
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert result.returncode == 1, result.stderr
    assert "FAIL: path under retired root: recsys/x.md" in result.stdout.splitlines()
    assert_mains_tools_ran(result, env)
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_clean_stale_branch_passes_through_mains_guard(tmp_path, env):
    origin, old = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"notes.md": "x\n"}, old)
    git(work, env, "fetch", "-q", "origin")
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert (result.returncode, result.stdout) == (0, "pre-merge-guard: OK\n"), result.stderr
    assert_mains_tools_ran(result, env)
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_new_wrapper_hands_pr_mode_to_mains_script(tmp_path, env):
    origin, _ = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"recsys/x.md": "x\n"}, "origin/main")
    result = run_trusted(work, env, "bash scripts/pre-merge-guard.sh --pr")
    assert result.returncode == 1, result.stderr
    assert "FAIL: path under retired root: recsys/x.md" in result.stdout.splitlines()
    assert_mains_tools_ran(result, env)
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_merge_step_fails_when_main_lacks_the_script(tmp_path, env):
    origin, _ = make_origin(tmp_path, env, {SCRIPT: None})
    work = pushed_branch(tmp_path, env, origin, {"notes2.md": "x\n"}, "origin/main")
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert result.returncode != 0
    assert "pre-merge-guard: OK" not in result.stdout
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_wrapper_never_falls_back_to_the_branch_guard(tmp_path, env):
    # Main has no trusted script: nothing else may judge the merge, the branch's guard least of all.
    origin, _ = make_origin(tmp_path, env, {SCRIPT: None, **LIST})
    wrapper = "scripts/pre-merge-guard.sh"
    files = {"tools/guard.py": OLD_GUARD, wrapper: (REPO / wrapper).read_text(encoding="utf-8")}
    work = pushed_branch(tmp_path, env, origin, files, "origin/main")
    result = run_trusted(work, env, f"bash {wrapper} --pr")
    assert (result.returncode, result.stdout) == (1, "")
    assert "nothing else can judge a merge" in result.stderr


@pytestmark_uv
def test_unpushed_head_fails_closed(tmp_path, env):
    origin, _ = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"notes.md": "x\n"}, "origin/main")
    commit(work, env, {"recsys/x.md": "x\n"}, "unpushed")
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert result.returncode == 1
    assert "is not the pushed origin/feature" in result.stderr
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_unpublished_branch_fails_closed(tmp_path, env):
    origin, _ = stale_origin(tmp_path, env)
    work = branch(tmp_path, env, origin, {"notes.md": "x\n"})
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert result.returncode == 1
    assert "push the branch first" in result.stderr


@pytestmark_uv
def test_trusted_run_requires_mains_list(tmp_path, env):
    origin, _ = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"notes.md": "x\n"}, "origin/main")
    git(work, env, "rm", "-q", "retired_roots.txt")
    git(work, env, "commit", "-q", "-m", "drop list")
    git(work, env, "push", "-q", "origin", "HEAD:main")
    git(work, env, "push", "-q", "origin", "HEAD:feature")
    result = run_trusted(work, env, MAINS_SCRIPT)
    assert result.returncode == 1
    assert "origin/main has no retired-root list" in result.stdout
    assert_cleaned_up(work, env)


@pytestmark_uv
def test_trusted_step_fails_closed_without_origin(tmp_path, env):
    origin, _ = stale_origin(tmp_path, env)
    work = pushed_branch(tmp_path, env, origin, {"notes.md": "x\n"}, "origin/main")
    script = git(work, env, "show", f"origin/main:{SCRIPT}")
    shutil.rmtree(origin)
    result = run_trusted(work, env, f"bash -c {shlex.quote(script)} x")
    assert result.returncode == 1
    assert "origin/main fetch unavailable" in result.stderr
    assert_cleaned_up(work, env)
