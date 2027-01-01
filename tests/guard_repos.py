"""Throwaway repositories for the merge guard's tests (plan sep-002).

A bare `origin` with a `main`, and a clone in which branches are proposed. A proposal is judged by
the real command on the real scripts; only git itself is pointed elsewhere (`GIT_CONFIG_GLOBAL`).
Each guard is marked with a line of its own, so that a test sees which copy ran.
"""

import os
import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = "scripts/pre-merge-guard-from-main.sh"
WRAPPER = "scripts/pre-merge-guard.sh"
GUARD = "tools/guard.py"
READER = "tools/retired_roots.py"
NEW_LIST, OLD_LIST = "retired_roots.txt", "tools/retired_roots.txt"
MARK = "GUARD-RAN "
OK = "pre-merge-guard: OK"

# The one command that is the gate: the trusted script's header names it, word for word.
COMMAND = (
    "(unset $(git rev-parse --local-env-vars); export GIT_NO_REPLACE_OBJECTS=1;"
    " git fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main"
    " && base=$(git rev-parse refs/remotes/origin/main)"
    f' && s=$(git show "$base:{SCRIPT}")'
    ' && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main "$base")'
)

PLAIN = "- {id: plain, root: plain}\n"
AIO = "- {id: aio-x, root: aio-x, content_model: aio}\n"
BOOKS = "books:\n" + PLAIN + AIO


def text(name: str) -> str:
    return (REPO / name).read_text(encoding="utf-8")


def marked_guard(mark: str, source: str | None = None) -> str:
    source = text(GUARD) if source is None else source
    assert source.count("\nimport yaml\n") == 1
    return source.replace("\nimport yaml\n", f'\nimport yaml\nsys.stderr.write("{MARK}{mark}\\n")\n')


def reader_of(*places: str) -> str:
    """`retired_roots.py` as a version that looks only at `places`."""
    source, start = text(READER), "LIST_PATHS = "
    line = next(line for line in source.splitlines() if line.startswith(start))
    return source.replace(line, f"{start}{places!r}")


def main_files() -> dict[str, str]:
    return {
        SCRIPT: text(SCRIPT),
        WRAPPER: text(WRAPPER),
        GUARD: marked_guard("main"),
        READER: text(READER),
        OLD_LIST: "recsys\nroar\n",
        "books.yaml": BOOKS,
        "plain/units/unit-01-a/x.md": "x\n",
        "aio-x/reference/.gitkeep": "",
        "aio-x/units/01-F1-a/x.md": "x\n",
    }


class Link(str):
    """The content of a symbolic link, where a file's text is expected."""


class Result:
    def __init__(self, process):
        self.code, self.out, self.err = process.returncode, process.stdout, process.stderr
        self.guards = [
            line.removeprefix(MARK) for line in self.err.splitlines() if line.startswith(MARK)
        ]

    def __repr__(self):
        return f"exit {self.code}\n{self.out}{self.err}"

    def passes(self, *guards: str):
        assert (self.code, self.out.splitlines()) == (0, [OK]), self
        assert self.guards == list(guards or ["main"]), self

    def refuses(self, reason: str, *guards: str):
        """Refused with `reason` in a FAIL line; `guards` are the copies that ran, by default main's."""
        assert self.code == 1, self
        failures = [line for line in (self.out + self.err).splitlines() if line.startswith("FAIL: ")]
        assert any(reason in line for line in failures), self
        assert self.guards == list(guards or ["main"]), self


class Repos:
    def __init__(self, tmp_path: Path, files: dict[str, str]):
        self.path = tmp_path
        self.config = tmp_path / "gitconfig"
        self.config.write_text(
            "[user]\n\tname = Test\n\temail = test@example.invalid\n[init]\n\tdefaultBranch = main\n"
            "[commit]\n\tgpgsign = false\n",
            encoding="utf-8",
        )
        (tmp_path / "tmp").mkdir()
        self.env = os.environ | {
            "GIT_CONFIG_GLOBAL": str(self.config),
            "GIT_CONFIG_NOSYSTEM": "1",
            "TMPDIR": str(tmp_path / "tmp"),
        }
        self.origin, self.work = tmp_path / "origin.git", tmp_path / "work"
        self.git("init", "-q", "--bare", str(self.origin), cwd=tmp_path)
        self.git("clone", "-q", str(self.origin), str(self.work), cwd=tmp_path)
        self.count = 0
        self.change(files)
        self.git("push", "-q", "origin", "HEAD:main")

    def git(self, *args: str, cwd: Path | None = None, stdin: str | None = None) -> str:
        return subprocess.run(
            ["git", *args], cwd=cwd or self.work, env=self.env, input=stdin, capture_output=True,
            text=True, check=True,
        ).stdout.strip()

    def main(self) -> str:
        return self.git("ls-remote", "origin", "refs/heads/main").split()[0]

    def change(self, files: dict[str, str | None] | None = None, message: str = "change"):
        """Commit `files` on the current branch: a text, a `Link`, or None to take a path away."""
        for name, content in (files or {}).items():
            path = self.work / name
            if content is None:
                self.git("rm", "-rq", "--cached", name)
                subprocess.run(["rm", "-r", "--", name], cwd=self.work, check=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, Link):
                path.symlink_to(content)
            else:
                path.write_text(content, encoding="utf-8")
        self.git("add", "-A", "-f")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def submodule(self, path: str, commit: str):
        self.git("update-index", "--add", "--cacheinfo", f"160000,{commit},{path}")
        (self.work / path).mkdir(parents=True, exist_ok=True)
        self.git("commit", "-q", "-m", f"submodule {path}")

    def start(self, at: str | None = None) -> str:
        """A new branch from main, or from `at`."""
        self.count += 1
        self.git("fetch", "-q", "--no-recurse-submodules", "origin")
        self.git("checkout", "-q", "-f", "-b", f"feature-{self.count}", at or "origin/main")
        return f"feature-{self.count}"

    def judge(self, command: str = COMMAND, path: str = "") -> Result:
        """Push the current branch and run the command that counts on it."""
        self.git("push", "-q", "-f", "--no-recurse-submodules", "origin", "HEAD")
        env = self.env | ({"PATH": f"{path}:{self.env['PATH']}"} if path else {})
        process = subprocess.run(
            ["bash", "-c", command], cwd=self.work, env=env, capture_output=True, text=True, check=False
        )
        assert list((self.path / "tmp").iterdir()) == [], "the script left something behind"
        return Result(process)

    def propose(self, files: dict[str, str | None] | None = None, at: str | None = None) -> Result:
        self.start(at)
        self.change(files)
        return self.judge()

    def merge(self):
        """Squash-merge the current branch into main."""
        tree = self.git("merge-tree", "--write-tree", "origin/main", "HEAD").splitlines()[0]
        commit = self.git("commit-tree", tree, "-p", "origin/main", "-m", "merged")
        self.git("push", "-q", "--no-recurse-submodules", "origin", f"{commit}:refs/heads/main")

    def land(self, files: dict[str, str | None] | None = None):
        """Put a change on main, unjudged."""
        self.start()
        self.change(files)
        self.git("push", "-q", "--no-recurse-submodules", "origin", "HEAD:main")


MODULES = '[submodule "base"]\n\tpath = base\n\turl = ../py4base.git\n'


class Base:
    """A dummy of the shared base: each version's guard leaves a mark of its own. Git is told to go
    here when the trusted script asks for the base's real address: by `file://`, because a clone of a
    plain path copies what no branch or tag holds any more."""

    def __init__(self, repos: Repos):
        self.repos = repos
        self.origin, self.work = repos.path / "base.git", repos.path / "base"
        address = re.search(r"^base_url=(\S+)$", text(SCRIPT), re.MULTILINE)
        address = address[1] if address else "git@github-weiboz0:weiboz0/py4base.git"
        with repos.config.open("a", encoding="utf-8") as config:
            config.write(f'[url "file://{self.origin}"]\n\tinsteadOf = {address}\n')
        repos.git("init", "-q", "--bare", str(self.origin), cwd=repos.path)
        repos.git("clone", "-q", str(self.origin), str(self.work), cwd=repos.path)

    def git(self, *args: str) -> str:
        return self.repos.git(*args, cwd=self.work)

    def version(self, name: str, *, branch: str = "main", tag: bool = True, files=None) -> str:
        """Commit a version on top of `branch`, tag it with its name, publish both."""
        contents = {GUARD: marked_guard(name), READER: text(READER), **(files or {})}
        for path, content in contents.items():
            (self.work / path).parent.mkdir(parents=True, exist_ok=True)
            (self.work / path).write_text(content, encoding="utf-8")
        self.git("checkout", "-q", "-B", branch)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", name)
        if tag:
            self.git("tag", name)
        self.git("push", "-q", "--tags", "origin", f"HEAD:refs/heads/{branch}")
        return self.git("rev-parse", "HEAD")
