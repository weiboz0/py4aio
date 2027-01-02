"""Collision and public-repository safety checks for the pre-merge guard."""

from __future__ import annotations

import ast
import re
import subprocess
import sys
import unicodedata
from collections import Counter
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import NamedTuple

import yaml

from tools import retired_roots
from tools.retired_roots import fold

# One-release transition map (plan 091, design 008): branches cut before the book rename still
# carry the old root folders; normalise them so their unit/project/checkpoint ids collide-check
# against the new roots. Remove after one release.
TRANSITION = {"book1b": "python-concepts", "book1": "python-projects", "book2": "usaco-bronze"}  # plan-091-transition


def normalise(path: str) -> str:
    for old, new in TRANSITION.items():
        if path.startswith(old + "/"):
            return new + path[len(old) :]
    return path


def _merged_paths(path_sets: Mapping[str, Iterable[str]]) -> set[str]:
    """Return the union of all injected refs, each path as it is compared (`fold`)."""
    return {normalise(fold(path)) for paths in path_sets.values() for path in paths}


def _duplicate_failure(
    label: str, names: Iterable[str], pattern: str, show: Callable[[str], str] = str
) -> list[str]:
    numbers = [match.group(0) for name in names if (match := re.match(pattern, name))]
    duplicates = sorted(value for value, count in Counter(numbers).items() if count > 1)
    if not duplicates:
        return []
    return [f"duplicate {label} number(s): {show(' '.join(duplicates))}"]


def plan_collision_failures(path_sets: Mapping[str, Iterable[str]]) -> list[str]:
    """Find top-level and immediate namespaced plan-number collisions."""
    paths = _merged_paths(path_sets)
    failures = _duplicate_failure(
        "docs/plans",
        {
            path.rsplit("/", 1)[-1]
            for path in paths
            if path.startswith("docs/plans/") and path.count("/") == 2 and path.endswith(".md")
        },
        r"^[0-9]{3}(?=-)",
    )

    namespaces = sorted(
        parts[2]
        for path in paths
        if path.startswith("docs/plans/") and len(parts := path.split("/")) >= 4
    )
    for namespace in dict.fromkeys(namespaces):
        prefix = f"docs/plans/{namespace}/"
        names = {
            path[len(prefix) :]
            for path in paths
            if path.startswith(prefix)
            and path.count("/") == 3
            and path.endswith(".md")
        }
        failures.extend(
            _duplicate_failure(
                f"docs/plans/{namespace}",
                names,
                rf"^{re.escape(namespace)}-[0-9]{{3}}(?=-)",
            )
        )
    return failures


def collision_failures(
    path_sets: Mapping[str, Iterable[str]], book_roots: Iterable[str]
) -> list[str]:
    """Find all document and course-entry number collisions."""
    paths = _merged_paths(path_sets)
    failures: list[str] = []

    for directory in ("docs/proposals", "docs/designs", "docs/reviews"):
        names = {
            path.rsplit("/", 1)[-1]
            for path in paths
            if path.startswith(directory + "/")
            and path.count("/") == directory.count("/") + 1
            and path.endswith(".md")
        }
        failures.extend(_duplicate_failure(directory, names, r"^[0-9]{3}(?=-)"))

    failures.extend(plan_collision_failures({"union": paths}))

    for book_id in book_roots:
        for kind, pattern in (
            ("units", r"^unit-[0-9]{2}(?=-)"),
            ("projects", r"^project-[0-9]{2}(?=-)"),
            ("checkpoints", r"^checkpoint-[0-9]{2}(?=-)"),
        ):
            prefix = f"{fold(book_id)}/{kind}/"
            names = {
                path[len(prefix) :].split("/", 1)[0]
                for path in paths
                if path.startswith(prefix) and "/" in path[len(prefix) :]
            }
            failures.extend(_duplicate_failure(f"{book_id}/{kind}", names, pattern))
    return failures


# aio-model books (design 014; plan aio-001 Phase D). Their ids follow usaaio's layout, keyed on
# `content_model: aio`, never on a book id: `units/NN-<code>-<slug>` (teaching-order prefix NN and
# unit code such as `C5`), `units/B2-0NN-<slug>`, and `mocktests/rN-NNN`. Names are folded here.
_AIO_UNIT_ORDER = r"^[0-9]{2}(?=-)"
_AIO_UNIT_CODE = re.compile(r"^[0-9]{2}-(?P<code>[a-z]+[0-9]+)(?=-)")
_AIO_ROUND2_UNIT = r"^b2-[0-9]{3}(?=-)"
_AIO_MOCKTEST = r"^r[0-9]+-[0-9]{3}(?![0-9])"
# The D3 ignore rules as tracked-path refusals (design 014 D3; the repo is PUBLIC): under an aio
# root, `reference/*` other than `.gitkeep`/`analysis.md` (raw past papers, the download cache),
# the two hidden sets and the five C11 grading artifacts, all book-root-relative.
# Both lists stay in this file, where main's copy alone decides: a new allowed file needs two pull
# requests, first the permission here, then the file.
_AIO_REFERENCE_KEEP = frozenset({"reference/.gitkeep", "reference/analysis.md"})
_AIO_IGNORED_FILES = frozenset({
    "units/18-C11-competition-craft/data/heldout.csv",
    "mocktests/r1-001/data/p09_heldout.csv",
    "units/18-C11-competition-craft/practice/p15_contract.csv",
    "units/18-C11-competition-craft/practice/p17_log.csv",
    "units/18-C11-competition-craft/practice/p17_predictions.csv",
    "units/18-C11-competition-craft/practice/p18_audit.csv",
    "units/18-C11-competition-craft/practice/p18_predictions.csv",
})


def _child_names(paths: Iterable[str], prefix: str) -> set[str]:
    return {
        path[len(prefix) :].split("/", 1)[0]
        for path in paths
        if path.startswith(prefix) and "/" in path[len(prefix) :]
    }


def aio_collision_failures(
    path_sets: Mapping[str, Iterable[str]], aio_roots: Iterable[str]
) -> list[str]:
    """Find aio unit-id and mock-test-id collisions under each `content_model: aio` root."""
    paths = _merged_paths(path_sets)
    failures: list[str] = []
    for root in aio_roots:
        units = _child_names(paths, f"{fold(root)}/units/")
        failures.extend(_duplicate_failure(f"{root}/units order", units, _AIO_UNIT_ORDER))
        codes = [match["code"] for name in units if (match := _AIO_UNIT_CODE.match(name))]
        duplicates = sorted(code for code, count in Counter(codes).items() if count > 1)
        if duplicates:
            failures.append(f"duplicate {root}/units code(s): {' '.join(duplicates).upper()}")
        failures.extend(_duplicate_failure(f"{root}/units", units, _AIO_ROUND2_UNIT, str.upper))
        mocktests = _child_names(paths, f"{fold(root)}/mocktests/")
        failures.extend(_duplicate_failure(f"{root}/mocktests", mocktests, _AIO_MOCKTEST))
    return failures


def aio_tracked_path_failures(tracked: Iterable[str], aio_roots: Iterable[str]) -> list[str]:
    """Refuse tracked files the D3 ignore rules keep local-only under an aio root.

    Names are compared folded, except that the two allowed files have exactly their names.
    `reference` itself among the files is a link, a submodule or a file where only a folder may be.
    """
    failures: list[str] = []
    roots = list(aio_roots)
    ignored = {fold(name) for name in _AIO_IGNORED_FILES}
    for path in sorted(tracked):
        for root in roots:
            prefix = fold(root) + "/"
            if not fold(path).startswith(prefix):
                continue
            inside = fold(path)[len(prefix) :]
            allowed = path in {f"{root}/{name}" for name in _AIO_REFERENCE_KEEP}
            if inside.split("/")[0] == "reference" and not allowed:
                failures.append(f"tracked local-only aio reference file: {path}")
            elif inside in ignored:
                failures.append(f"tracked local-only aio grading file: {path}")
    return failures


CONTENT_MODELS = ("py4kids", "aio")
_PLAIN_NAME = re.compile(r"[A-Za-z0-9]([A-Za-z0-9._-]*[A-Za-z0-9_-])?")


class Book(NamedTuple):
    """What the guard's rules hang on; the rest of a registry entry is free to change."""

    id: str
    root: str
    model: str


class Unreadable(ValueError):
    """A `books.yaml` that is not plain."""


class _StrictLoader(yaml.SafeLoader):
    """Safe YAML that refuses the same key twice, of which PyYAML alone would keep the last, and the
    merge key `<<`, which brings a second value for a key without showing it."""

    def construct_mapping(self, node, deep=False):
        if any(key.tag == "tag:yaml.org,2002:merge" for key, _ in node.value):
            raise Unreadable(f"a merge (<<), line {node.start_mark.line + 1}")
        keys = [str(key.value) for key, _ in node.value]
        if len(keys) != len(set(keys)):
            raise Unreadable(f"the same key twice in one mapping, line {node.start_mark.line + 1}")
        return super().construct_mapping(node, deep)


def read_registry(text: str) -> list[Book]:
    """The books of a `books.yaml`; what is not plain is refused (Unreadable), never guessed."""
    try:
        registry = yaml.load(text, Loader=_StrictLoader)
    except yaml.YAMLError as error:
        raise Unreadable(f"not YAML: {' '.join(str(error).split())}") from error
    if not isinstance(registry, dict) or not isinstance(registry.get("books"), list):
        raise Unreadable("no list `books`")
    books = []
    for entry in registry["books"]:
        if not isinstance(entry, dict):
            raise Unreadable(f"not a book: {entry!r}")
        book_id = entry.get("id")
        book = Book(book_id, entry.get("root", book_id), entry.get("content_model", "py4kids"))
        for name in (book.id, book.root):
            if not isinstance(name, str) or not _PLAIN_NAME.fullmatch(name):
                raise Unreadable(f"id or root is not one plain folder name: {name!r}")
        if book.model not in CONTENT_MODELS:
            raise Unreadable(f"unknown content_model of {book.id}: {book.model!r}")
        books.append(book)
    for names in ([book.id for book in books], [book.root for book in books]):
        twice = [name for name, count in Counter(map(str.casefold, names)).items() if count > 1]
        if twice:
            raise Unreadable(f"id or root twice: {' '.join(twice)}")
    return books


def _git(root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args], cwd=root, capture_output=True, encoding="utf-8", errors="surrogateescape",
        check=False,
    )


def _git_names(root: Path, *args: str) -> list[str]:
    """What a git command lists, NUL-separated (`-z`), so that no name arrives quoted."""
    proc = _git(root, *args)
    if proc.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} failed: {proc.stderr.strip()}")
    return [name for name in proc.stdout.split("\0") if name]


def _paths(root: Path) -> set[str]:
    """The files of a checkout, tracked or not."""
    return {
        path.relative_to(root).as_posix()
        for path in root.rglob("*")
        if path.is_file()
        and ".git" not in path.relative_to(root).parts
        and ".venv" not in path.relative_to(root).parts
    }


def _tree(root: Path, ref: str) -> dict[str, str]:
    """Every path of a commit or tree with its git mode; a link or submodule is a path like a file."""
    listed = (line.split("\t", 1) for line in _git_names(root, "ls-tree", "-r", "-z", ref))
    return {path: meta.split()[0] for meta, path in listed}


def _show(root: Path, ref: str, path: str) -> str:
    shown = _git(root, "show", f"{ref}:{path}")
    if shown.returncode != 0:
        raise RuntimeError(f"git show {ref}:{path} failed: {shown.stderr.strip()}")
    return shown.stdout


_SURROGATE = re.compile("[\ud800-\udfff]")  # what `_git` makes of a byte that is not UTF-8


def _ambiguous(path: str) -> str:
    """Why some file system stores or reads a name in this path as another one; empty if none does."""
    reasons = [f"U+{ord(c):04X}" for c in path if unicodedata.category(c) in retired_roots.UNSEEN]
    if path != unicodedata.normalize("NFC", path):
        reasons.append("not in Unicode's form NFC")
    if any(name.endswith((".", " ")) for name in path.split("/")):
        reasons.append("a dot or space at the end")
    return ", ".join(reasons)


def _one_name_failures(files: Iterable[str]) -> list[str]:
    """Files or folders of one tree that some file systems take for one and the same. Of two such
    folders only the folders are named, not again all that is in them."""
    spellings: dict[str, set[str]] = {}
    for path in files:
        names = path.split("/")
        for end in range(1, len(names) + 1):
            spelling = "/".join(names[:end])
            spellings.setdefault(fold(spelling), set()).add(spelling)
    double = {folded: found for folded, found in spellings.items() if len(found) > 1}
    return [
        f"one name to some file systems: {', '.join(sorted(found))}"
        for folded, found in sorted(double.items())
        if folded.rpartition("/")[0] not in double
    ]


def _name_failures(
    path_sets: Mapping[str, Iterable[str]], tracked: Iterable[str], books: Sequence[Book]
) -> list[str]:
    """The rules on names: collisions between the path sets, names that two file systems read
    differently, and files that are never tracked."""
    # The unit-/project-/checkpoint-NN rules are py4kids layout (design 014 D1); aio roots get
    # their own id rules (aio_collision_failures, keyed on content_model: aio).
    book_roots = [book.root for book in books if book.model == "py4kids"]
    aio_roots = [book.root for book in books if book.model == "aio"]
    failures = collision_failures(path_sets, book_roots)
    failures.extend(aio_collision_failures(path_sets, aio_roots))

    tracked = sorted(tracked)
    failures.extend(aio_tracked_path_failures(tracked, aio_roots))
    failures.extend(f"file name is not UTF-8: {path}" for path in tracked if _SURROGATE.search(path))
    for path in retired_roots.retired_paths(tracked, [book.root for book in books]):
        if why := _ambiguous(path):
            failures.append(f"ambiguous name in a book: {path} ({why})")
    for path in tracked:
        folded = fold(path)
        name = folded.rsplit("/", 1)[-1]
        if name == ".gh-token" or name.startswith(".env") or name.endswith((".pem", ".key")):
            failures.append(f"tracked secret-like file: {path}")
        if any(segment in ("student-data", "rosters", "grades") for segment in folded.split("/")):
            failures.append(f"tracked student-data path: {path}")
    return failures


def _conflict_marker_failures(root: Path, *ref: str) -> list[str]:
    pattern = r"^(<{7}|={7}|>{7})( |$)"
    conflicts = _git(root, "grep", "-nE", pattern, *ref, "--", ":!scripts/pre-merge-guard.sh")
    if conflicts.returncode not in (0, 1):
        raise RuntimeError(f"git grep failed: {conflicts.stderr.strip()}")
    return ["conflict markers found"] if conflicts.returncode == 0 else []


def guard_failures(root: Path) -> list[str]:
    """The checkout by itself, untracked files included: the plain run, in ci-local."""
    try:
        books = read_registry((root / "books.yaml").read_text(encoding="utf-8"))
    except ValueError as error:
        return [f"books.yaml is unreadable: {error}"]
    failures = _name_failures({"WORKTREE": _paths(root)}, _git_names(root, "ls-files", "-z"), books)
    return failures + _conflict_marker_failures(root)


# --- the trusted run ----------------------------------------------------------------------------

SCRIPT = "scripts/pre-merge-guard-from-main.sh"
READER = "tools/retired_roots.py"
GUARD = "tools/guard.py"
NEXT_RUN = (SCRIPT, GUARD, READER)
_FILE_MODES, _SUBMODULE = ("100644", "100755"), "160000"


_PLACES = ("LIST_PATHS", "LIST_PATH")


# Where the reader beside this guard looks; it may say so in either way that `_places_read` accepts.
LIST_PLACES = tuple(vars(retired_roots).get("LIST_PATHS") or [vars(retired_roots)["LIST_PATH"]])


def _gives_the_places(node: ast.AST) -> bool:
    """Whether this piece of a program can give one of the names `_PLACES` a value: it has the name
    in any role but reading it (a variable, an import, an argument, a function, a `global`, ...)."""
    if isinstance(node, ast.Constant) or (isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)):
        return False
    values = [value for _, value in ast.iter_fields(node)]
    names = [name for value in values for name in (value if isinstance(value, list) else [value])]
    everything = isinstance(node, ast.alias) and node.name == "*"
    return everything or any(isinstance(name, str) and name in _PLACES for name in names)


def _places_read(source: str) -> list[str]:
    """Where a `retired_roots.py` looks for the list. It is only parsed, never run: it is the
    branch's text. It must say so in one assignment at its top level, of strings and nothing else:
    `LIST_PATHS = ("...", "...")` or, as before plan sep-002, `LIST_PATH = "..."`. Anything less
    plain, or a second word about it anywhere, counts as no place at all."""
    tree = ast.parse(source)
    said = [node for node in ast.walk(tree) if _gives_the_places(node)]
    for node in tree.body:
        if isinstance(node, ast.Assign) and node.targets == said:
            plain = node.targets[0].id == "LIST_PATH"  # one string; the other name has a tuple
            if isinstance(node.value, ast.Tuple) == plain:
                return []
            strings = [node.value] if plain else node.value.elts
            values = [string.value for string in strings if isinstance(string, ast.Constant)]
            if len(values) == len(strings):
                return [place for place in LIST_PLACES if place in values]
    return []


def _unfit(guard: str, reader: str) -> list[str]:
    """What this `guard.py` takes from `retired_roots` and this `retired_roots.py` does not have."""
    used: set[str] = set()
    for node in ast.walk(ast.parse(guard)):
        if isinstance(node, ast.Attribute) and ast.unparse(node.value) == "retired_roots":
            used.add(node.attr)
        if isinstance(node, ast.ImportFrom) and node.module == "tools.retired_roots":
            used.update(alias.name for alias in node.names)
    had: set[str] = set()
    for node in ast.parse(reader).body:
        if isinstance(node, ast.FunctionDef | ast.ClassDef):
            had.add(node.name)
        had.update(name.id for name in getattr(node, "targets", []) if isinstance(name, ast.Name))
    return sorted(used - had)


def _cannot_run(path: str, source: str) -> str | None:
    """Why the next run would stop at this file, as far as its text alone tells."""
    if not source.strip():
        return "it is empty"
    if path == SCRIPT:
        parsed = subprocess.run(
            ["bash", "-n"], input=source, capture_output=True, text=True, check=False, errors="replace"
        )
        return parsed.stderr.strip() or "bash -n" if parsed.returncode else None
    try:
        compile(source, path, "exec", dont_inherit=True)
    except (SyntaxError, ValueError) as error:
        return str(error)
    return None


class Snapshot(NamedTuple):
    """One commit or tree, as git has it."""

    name: str
    root: Path
    ref: str
    files: dict[str, str]  # path -> git mode

    @classmethod
    def of(cls, name: str, root: Path, ref: str) -> Snapshot:
        return cls(name, root, ref, _tree(root, ref))

    def is_file(self, path: str) -> bool:
        return self.files.get(path) in _FILE_MODES

    def text(self, path: str) -> str:
        """The text of an ordinary file; git would show a link's target in place of a text."""
        if not self.is_file(path):
            raise ValueError(f"{path} is not an ordinary file")
        return _show(self.root, self.ref, path)

    def code(self, pins: Path | None) -> Snapshot:
        """Where this tree has the guard's Python: in the base that it pins, or in itself."""
        if pins is None or self.files.get("base") != _SUBMODULE:
            return self
        pin = _git_names(self.root, "ls-tree", "-z", self.ref, "--", "base")[0].split()[2]
        return Snapshot.of(f"the base at the pin of {self.name}", pins, pin)

    def books(self, failures: list[str]) -> list[Book]:
        try:
            return read_registry(self.text("books.yaml"))
        except ValueError as error:
            failures.append(f"books.yaml of {self.name} is unreadable: {error}")
            return []

    def retired(self, places: Iterable[str], failures: list[str]) -> list[str]:
        """The retired roots that stand in the lists at `places`, united."""
        try:
            texts = [self.text(place) for place in places if place in self.files]
            return list(dict.fromkeys(name for text in texts for name in retired_roots.parse(text)))
        except ValueError as error:
            failures.append(f"retired-root list of {self.name} unreadable: {error}")
            return []


def merge_failures(root: Path, base: str, head: str, pins: Path | None = None) -> list[str]:
    """Judge the merge of `head` into main at `base`. Everything is read from these two commits and
    from the tree that the merge would write, never from the checkout.

    No branch can drop a rule that main has: books and retired roots are main's and the merged
    tree's together, and the merged tree must keep main's. `pins` is a repository that holds the
    commit of the shared base that the merged tree pins, when it pins one.
    """
    merge = _git(root, "merge-tree", "--write-tree", base, head)
    tree = merge.stdout.split("\n", 1)[0].strip()
    if merge.returncode not in (0, 1) or not _OID.fullmatch(tree):
        raise RuntimeError(f"git merge-tree --write-tree {base} {head} failed: {merge.stderr.strip()}")
    main = Snapshot.of("origin/main", root, base)
    branch = Snapshot.of("the branch", root, head)
    merged = Snapshot.of("the merged tree", root, tree)

    failures: list[str] = []
    main_books, merged_books = main.books(failures), merged.books(failures)
    books = list(dict.fromkeys(main_books + merged_books))
    # The branch's own tree as well as the merged one: its files are public before any merge.
    tracked = set(branch.files) | set(merged.files)
    failures += _name_failures({"head": branch.files, "main": main.files}, tracked, books)
    links = {path for side in (branch, merged) for path in side.files if not side.is_file(path)}
    aio_roots = [book.root for book in books if book.model == "aio"]
    failures += [
        f"link or submodule in an aio book: {path}"
        for path in retired_roots.retired_paths(links, aio_roots)
    ]
    failures += _conflict_marker_failures(root, head)
    failures += _one_name_failures(merged.files)
    if merge.returncode == 1:
        failures.append("proposed merge with origin/main has conflicts")

    # Retired roots (design 016 D6): nothing may land under one, and a retirement is permanent.
    if not any(place in main.files for place in LIST_PLACES):
        failures.append(f"origin/main has no retired-root list ({' or '.join(LIST_PLACES)})")
    main_retired = main.retired(LIST_PLACES, failures)
    merged_retired = merged.retired(LIST_PLACES, failures)
    under = retired_roots.retired_paths(merged.files, main_retired + merged_retired)
    failures += [f"path under retired root: {path}" for path in under]
    dropped = [name for name in main_retired if name not in merged_retired]
    failures += [f"retired root dropped from the list: {name}" for name in dropped]

    # The merged tree is the next main: its guard must run, and must see every retired root.
    # That guard is the merged tree's own or, with a pin, the one of the base at the merged pin.
    if merged.files.get("base") == _SUBMODULE and pins is None:
        return [*failures, "the merged tree pins a base, and its repository was not given"]
    sources: dict[str, str] = {}
    for path in NEXT_RUN:
        before, after = (side if path == SCRIPT else side.code(pins) for side in (main, merged))
        if not after.is_file(path):
            failures.append(
                f"{after.name} has no ordinary file {path}: no later pull request could be checked"
            )
            continue
        source = after.text(path)
        if reason := _cannot_run(path, source):
            failures.append(f"{path} of {after.name} cannot run: {reason}")
        else:
            sources[path] = source
        if not before.is_file(path) or before.text(path) != source:
            print(f"NOTE: this merge changes the guard itself: {path}; read it with care", file=sys.stderr)
    places = _places_read(sources[READER]) if READER in sources else []
    if GUARD in sources and READER in sources:
        failures += [
            f"the merged {GUARD} uses retired_roots.{name}, which the merged {READER} does not have"
            for name in _unfit(sources[GUARD], sources[READER])
        ]
    if not any(merged.is_file(place) for place in places):
        failures.append(f"the merged tree has no retired-root list where its {READER} looks")
    seen = merged.retired(places, [])  # an unreadable list is reported above
    failures += [
        f"retired root {name} stands where the merged {READER} does not look; list it at"
        f" {' or '.join(places)} (to undo both: take back the move of the list first, then the"
        " change of the guard)"
        for name in merged_retired
        if places and name not in seen
    ]

    # A registered book stays what it is. Only a retirement that the next guard sees excuses it, and
    # only a book that is gone: under another root the same id would leave its rules behind.
    ids = {fold(book.id) for book in merged_books}
    failures += [
        f"registered book {book.id} (root {book.root}, model {book.model}) is gone or changed in the"
        " merged tree: retire its root, or change the guard first"
        for book in main_books
        if book not in merged_books and (book.root not in seen or fold(book.id) in ids)
    ]
    return failures


_OID = re.compile(r"[0-9a-f]{40}([0-9a-f]{24})?")
USAGE = (
    "usage: python -m tools.guard   (judge a merge: bash scripts/pre-merge-guard.sh --pr, which runs"
    " main's guard with --pr --repo PATH --base SHA --head SHA [--pins PATH])"
)


def _trusted_args(args: list[str]) -> dict[str, str] | None:
    """Parse `--pr --repo PATH --base SHA --head SHA [--pins PATH]`, in any order after --pr."""
    if args[:1] != ["--pr"] or len(args) not in (7, 9):
        return None
    pairs = dict(zip(args[1::2], args[2::2], strict=True))
    if set(pairs) - {"--pins"} != {"--repo", "--base", "--head"} or len(pairs) != len(args) // 2:
        return None
    return {key[2:]: value for key, value in pairs.items()}


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    trusted = _trusted_args(args)
    if args and trusted is None:
        print(f"{USAGE}   (not understood: {' '.join(args)})", file=sys.stderr)
        return 2

    try:
        if trusted is None:
            failures = guard_failures(Path(__file__).resolve().parents[1])
        else:
            # Main's guard, run from a temporary folder that holds it and nothing else, judging a
            # pushed head (scripts/pre-merge-guard-from-main.sh). Both commits are fixed there, so
            # nothing is resolved or fetched again here.
            root = Path(trusted["repo"])
            if not root.is_dir():
                print(f"{USAGE}   (no such directory: {trusted['repo']})", file=sys.stderr)
                return 2
            root, base, head = root.resolve(), trusted["base"], trusted["head"]
            for sha in (base, head):
                if not _OID.fullmatch(sha) or _git(root, "cat-file", "-e", f"{sha}^{{commit}}").returncode:
                    print(f"{USAGE}   (not a commit id: {sha})", file=sys.stderr)
                    return 2
            pins = Path(trusted["pins"]) if "pins" in trusted else None
            failures = merge_failures(root, base, head, pins)
    except RuntimeError as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1

    sys.stdout.reconfigure(errors="backslashreplace")  # a name that is not UTF-8 is shown, too
    for failure in failures:
        print(f"FAIL: {failure}")
    if any("local-only aio reference file" in failure for failure in failures):
        print(
            "note: a new allowed file under reference/ needs two pull requests: first the permission"
            " in tools/guard.py, then the file"
        )
    if not failures:
        print("pre-merge-guard: OK")
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
