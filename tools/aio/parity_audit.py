"""The parity audit: how each practice item will be checked, and where each concept is taught.

Plan aio-004, design 019 (feature parity). `<book>/curriculum/parity-audit.yaml` has one row per
practice item and one per taught concept. Some fields are computed from the notebooks' text; the
rest are a reviewer's judgment. Later plans read the table instead of deciding again.

**The table is public.** Nothing in it comes from running a solution. Private run output goes to the
git-ignored `build/parity-audit/<book>.yaml`. Reading a solution's text contributes exactly this:

- `fingerprint`: a digest of both notebooks' cells.
- `kind`, `packages`, `unsupported`, `not_runnable` and `files`: what it imports, whether it launches a
  process, and which files it reads. A file that does not ship is named only if the statement names it.
- `answer`: that a Set A multiple-choice solution holds a letter key, not which letter.
- `slots` of style `differs`, and `notes`: which assignments or functions of the statement the
  solution writes differently, by their name in the statement, never how.
- `inputs` and `derived`: which assignments of the statement the solution repeats unchanged, once, and
  which of those depend on the student's code (a name that only the solution binds counts as such).
- `names` and `functions`: which names that the statement prints the solution binds or defines.
- The shipping lists: which data files only solutions read, or notebooks write. They are left out.

Reviewed text is a person's, and in Sets B and C the leak rule compares it with the solution.

    py4kids-tools aio --book aio-ml parity-audit                 check (the default; ci-local runs it)
    py4kids-tools aio --book aio-ml parity-audit --write         recompute; reviewed fields are kept
    py4kids-tools aio --book aio-ml parity-audit --accept F1-p03 finish the review of an item
    py4kids-tools aio --book aio-ml parity-audit --observe       run the `code` solutions; private report

    py4kids-tools aio --book aio-ml parity-audit --check-fragment FILE    check one batch's rows
    py4kids-tools aio --book aio-ml parity-audit --import FILE [FILE...]  merge and accept batches

`--write`, `--accept` and `--import` rewrite the whole file, so YAML comments are lost and two
sessions must not edit one working copy at the same time. Reviews done in parallel use fragments.

`--observe` refuses a table that does not pass its check. It runs each notebook in a disposable copy of
its unit's folder, never in the working tree, and kills the run's whole process group at the end. It is
not a sandbox, and needs none: the solutions are this repository's own reviewed code, which
`ci-local.sh` already executes.

Reviewer's guide
================

Only `code` items and concepts have reviewed fields. An item's set (A, B or C) is in its unit's
`manifest.yaml`. Write the reviewed fields in a fragment, or in the table below the computed fields
and then run `--accept <item>`.

**A fragment** is a YAML file of one batch's rows: `items` and `concepts`, either of which may be
absent. A row has the item's `id` or the concept's id under `concept`, and reviewed fields only: no
computed field, `reviewed` or `review_digest`. Keep it in the git-ignored `build/parity-audit/`.
Quote a cell id that looks like a number (`"66348183"`).

    items:
    - id: F1-p03
      form: program
      vary: [a, b]
      sets: 10
      answers:
      - {what: gaps, place: part, observe: gaps, under: substituted}
      - {what: close_count, place: checklist}
    - id: C1-p21
      form: self
      fallback: The answers are labels.
      answers:
      - {what: project_types, place: self}
    concepts:
    - concept: broadcasting
      notebook: lessons/02-broadcasting-and-vectorization.ipynb
      cell: "3f0c11d2"
      heading: 1. Broadcasting
      tryit: program
      task: Centre each column of a table with one subtraction.

`--check-fragment` applies the table's rules to those rows alone and writes nothing. `--import` applies
the same rules to every row of every file first. If any row fails (a leak, an unknown or repeated row,
a kind that takes no review, or any other rule), it lists the errors, writes nothing and exits 1: a bad
row never reaches the public table. Otherwise each row replaces the reviewed fields of the table's row,
and every item is accepted.

The computed `notes` of a row warn about given code that the solution writes differently.

**Item fields**

- `form`: `expression` (the student writes functions; a case calls them), `program` (the answers are
  top-level names; the whole program is run) or `self` (nothing is checked by the machine).
- `fallback`: why the item cannot be checked. Required for `self`, and only there.
- `note`: why the item is still checkable. Required when a checked item has no `slots`.
- `vary`: `program` only. The inputs that change between cases: a list of keys of `inputs`, spelled
  the same (`"X, y"` for a tuple target).
- `sets`: how many substituted input sets (`program`) or argument sets (`expression`) there will be.
- `single_set`: `program` only, instead of `vary` and `sets`: why the data cannot vary.
- `answers`: one row per answer that the statement asks for, written work included.
  - `what`: the answer, in the statement's own words or by its name.
  - `place`: `part` (scored), `checklist` (the student ticks it) or `self` (only when `form: self`).
  - A `part` also has `observe`, a Python expression evaluated after the student's code, and `under`:
    `printed` (the statement's own data) or `substituted` (other data).
  - Flags, each `true` or absent: `predicate` (`observe` is a test whose reference value is True),
    `enumerable` (few plausible values: a choice, label, verdict, name or count, alone or in an
    array), `invariant` (observes a property because the answer is not unique), `scalar` (one number).
  - `strict`: the type that the statement demands. `float`: `isinstance(x, float)`, so `np.float64`
    passes, or a floating dtype for an array. `integer`: any Python or NumPy integer. `int`: a
    Python `int` only. `float64`, `int64` and the like: that exact dtype. `list`, `tuple`, `bool`:
    the container or truth type, its entries still compared by value. Demand a plain Python `float`
    only where the statement says so, with a predicate.
  - `raises`: the exception class that the statement demands, for example `ValueError`.
- `forbid`: a list of `{banned: [...], scope: ...}`, where each banned entry is `for`, `while`,
  `comprehension` or a dotted call (`np.histogram`), and `scope` is `editor` or
  `{functions: [names]}`.
  `functions` lists the row's functions, or others that the statement names and the solution defines.
  A `self` item has no `forbid`.
- `reviewed` and `review_digest` are written by `--accept`, and cover every field above. Never write
  them by hand: a later edit or deletion of any field fails until the item is accepted again.

A checked item (`expression` or `program`) needs a scored part, and each `observe` reads a name that
the student's code binds: one of the row's `names`, `functions`, `derived` or slot names, or an
input that the solution's own code changes in place. An expression over untouched `inputs` alone would
score the statement's own data.

Cases are the printed parts once, plus the substituted parts times `sets`. Parts with the same
`observe` and `under` count once. There must be ten, unless the item has a `single_set` reason.

Two lines ask for a second look and never fail the check. INFO lists a part with neither `enumerable`
nor `predicate` whose name an `enumerable` or `checklist` answer of the same item also has. WARNING lists
an item whose parts are all predicates over the student's own names: with no given data and no call of the
student's function, wrong values that agree with each other may pass. Such an item is sound only when the
tests hold the statement's own numbers; otherwise tie a part to the data or make the item `self`.

**In Sets B and C** an `enumerable` answer is a `checklist` line in a `program` item, and is never
observed under the printed data; a `scalar` part is observed only under substituted data unless it is
a `predicate`. No text may contain a literal, statement or expression that is in the solution and not
in the statement. In practice: observe a bare name, or call the function on names or numbers of your
own that the solution does not use; `U.shape` or `model.coef_` fails when only the solution writes it.
A concept's `task` is compared with every Set B and C solution of its unit, where most small numbers
occur, so write it without digits. The check says which text it refuses.

**Concept fields**

- `notebook`: `lesson.ipynb` or `lessons/NN-....ipynb`, relative to the unit's folder.
- `cell`: the id of the cell that opens the section that teaches the concept.
- `heading`: that cell's first heading, without its `#` marks.
- `shares_cell_with`: the other concept or list of concepts, when one section teaches several.
- `tryit`: `program` (a coding Try-it in portable code) or `answer` (a short answer that needs the
  concept).
- `task`: one line that says what the Try-it asks.

**An `expression` item**

    form: expression
    sets: 10
    answers:
    - {what: my_variance, place: part, observe: 'my_variance(vals, weights)', under: substituted}

**A `program` item** (two scored parts times five sets, and one ticked line)

    form: program
    vary: [a, b]
    sets: 5
    answers:
    - {what: gaps, place: part, observe: gaps, under: substituted}
    - {what: cheap_fraction, place: part, observe: cheap_fraction, under: substituted, scalar: true}
    - {what: close_count, place: checklist}
    forbid:
    - {banned: [for, while], scope: editor}

**A concept row**

    concept: broadcasting
    notebook: lessons/02-broadcasting-and-vectorization.ipynb
    cell: 3f0c11d2
    heading: 1. Broadcasting
    tryit: program
    task: Centre each column of a table with one subtraction.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import io
import json
import keyword
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import tokenize
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

import yaml

from tools.aio.audit_curriculum import (
    InventoryError,
    _canonical_json,
    _headings,
    _load_yaml,
    _normalized_text,
    _sha256,
    notebook_record,
)
from tools.aio.model import Report
from tools.aio.site_export import COMMENT_LINE, MC_TYPES, mc_key
from tools.guard import _AIO_IGNORED_FILES, aio_tracked_path_failures

NAME = "parity-audit"
AUDIT_PATH = Path("curriculum/parity-audit.yaml")
PRIVATE_DIR = Path("build/parity-audit")
VERSION = 1
# Design 019 D1: the packages the runner provides.
SUPPORTED = frozenset({"numpy", "pandas", "scipy", "sklearn", "matplotlib"})
MINIMUM_CASES = 10
FORMS = ("expression", "program", "self")
PLACES = ("part", "checklist", "self")
UNDER = ("printed", "substituted")
TRYITS = ("program", "answer")
CONSTRUCTS = frozenset({"for", "while", "comprehension"})
PART_FLAGS = ("predicate", "enumerable", "invariant", "scalar")

COMPUTED_ITEM = ("id", "fingerprint", "kind", "answer", "unsupported", "not_runnable", "packages",
                 "files", "slots", "inputs", "derived", "names", "functions", "notes")
REVIEWED_ITEM = ("reviewed", "form", "fallback", "note", "vary", "sets", "single_set", "answers",
                 "forbid", "review_digest")
TABLE_KEYS = ("parity_audit_version", "book", "shipping_inventory", "shipping_excluded", "units")
UNIT_KEYS = ("unit", "concepts", "items")
ACCEPTANCE = ("reviewed", "review_digest")  # what `--accept` writes
REVIEWED_CONCEPT = ("notebook", "cell", "heading", "shares_cell_with", "tryit", "task")
ANSWER_KEYS = ("what", "place", "observe", "under", *PART_FLAGS, "strict", "raises")
HEADER = """\
# The parity audit (plan aio-004, design 019). Reviewer's guide: tools/aio/parity_audit.py.
# Computed fields are rewritten by `py4kids-tools aio --book <id> parity-audit --write`.
# This file is public: nothing in it may come from running a solution.
"""


class AuditError(ValueError):
    """An input the audit cannot read."""


# --- notebooks ----------------------------------------------------------------------------------


@dataclass(frozen=True)
class Cell:
    kind: str
    source: str
    id: str | None = None


def read_cells(path: Path) -> list[Cell]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [Cell(cell["cell_type"], _normalized_text(cell.get("source", "")), cell.get("id"))
                for cell in raw["cells"]]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise AuditError(f"{path}: cannot read notebook: {exc}") from exc


_MAGIC = re.compile(r"^\s*[%!]")
_CAPTURE = re.compile(r"^(\s*[\w, ]+=\s*)([!%].*)$")  # `files = !ls`
_RUN = re.compile(r"^\s*(?:%run|!\s*python3?)\s+(\S+\.py)\b")
_SHELL = re.compile(r"^\s*(?:!|%%?(?:bash|sh|script|system|sx|python\d?|pypy|perl|ruby|writefile)\b)")
_SHELL_CELL = re.compile(r"^\s*%%(?!time\b|timeit\b|capture\b|prun\b)")


def _without_magics(source: str) -> tuple[str, list[str]]:
    """A cell's Python with its IPython magics blanked, and the magic lines."""
    try:
        ast.parse(source)
        return source, []  # `!ls` inside a string is no magic
    except SyntaxError:
        pass
    lines = source.splitlines()
    first = next((line for line in lines if line.strip()), "")
    if _SHELL_CELL.match(first):
        return "", [first]  # the rest of the cell is not Python
    magics = []
    for number, line in enumerate(lines):
        if _MAGIC.match(line):
            magics.append(line)
            lines[number] = ""
        elif captured := _CAPTURE.match(line):
            magics.append(captured[2])
            lines[number] = captured[1] + "None"
    return "\n".join(lines), magics


def parse_code(source: str) -> ast.Module:
    """A code cell's tree; IPython magic lines read as blank."""
    try:
        return ast.parse(_without_magics(source)[0])
    except SyntaxError as exc:
        raise AuditError(f"code cell does not parse: {exc}") from exc


def _code(cells: Iterable[Cell]) -> list[str]:
    return [cell.source for cell in cells if cell.kind == "code"]


def ordered_lesson(folder: Path) -> list[str]:
    """A unit's ordered lesson: the overview, then `lessons/NN-*.ipynb` (design 019 D7)."""
    return ["lesson.ipynb", *(f"lessons/{path.name}"
                              for path in sorted((folder / "lessons").glob("*.ipynb")))]


# --- what a program imports, reads and launches -------------------------------------------------


@dataclass
class Facts:
    packages: set[str] = field(default_factory=set)
    files: set[str] = field(default_factory=set)  # tracked files, relative to the book
    missing: set[str] = field(default_factory=set)  # reads that name no tracked file
    launches: set[str] = field(default_factory=set)
    written: set[str] = field(default_factory=set)  # files this program itself writes before any read

    def merge(self, other: Facts) -> None:
        for name in ("packages", "files", "missing", "launches"):
            getattr(self, name).update(getattr(other, name))


_PROCESS_MODULES = frozenset({"subprocess", "multiprocessing", "pty"})
_PROCESS_NAME = re.compile(
    r"^(?:os\.(?:system|popen|fork|forkpty|exec\w+|spawn\w+|posix_spawnp?)"
    r"|asyncio\.create_subprocess_\w+|concurrent\.futures\.(?:process\.)?ProcessPoolExecutor"
    r"|(?:get_ipython|IPython\.get_ipython)\(\)\.(?:system|getoutput)\w*)$")
_IMPORTERS = frozenset({"importlib.import_module", "__import__", "builtins.__import__"})
_GETATTR = frozenset({"getattr", "builtins.getattr"})
_EVALUATORS = frozenset({"eval", "exec", "builtins.eval", "builtins.exec"})
_MAGIC_CALL = re.compile(r"^(?:get_ipython|IPython\.get_ipython)\(\)\.run_(?:line|cell)_magic$")
_SHELL_MAGICS = frozenset({"bash", "sh", "script", "system", "sx", "!", "!!"})
# Modules whose use the audit must be able to name, and the parts of `importlib` it understands.
_GUARDED = ("os", "importlib", *sorted(_PROCESS_MODULES))
_IMPORTLIB_PART = re.compile(
    r"^importlib\.(?:import_module|reload|invalidate_caches|metadata\b.*|resources\b.*"
    r"|util(?:\.(?:spec_from_file_location|module_from_spec|find_spec))?)$")
_FILE_ARGUMENT = re.compile(  # calls whose first argument is a file to read
    r"^(?:pandas\.read_\w+|numpy\.(?:load|loadtxt|genfromtxt|fromfile|memmap)|joblib\.load"
    r"|matplotlib\.(?:pyplot|image)\.imread|runpy\.run_path|os\.(?:listdir|scandir|walk|open)"
    r"|zipfile\.ZipFile|tarfile\.open|sqlite3\.connect|linecache\.getlines?|fileinput\.input"
    r"|scipy\.io\.(?:loadmat|wavfile\.read)|sklearn\.datasets\.load_(?:files|svmlight_files?))$")
_OPENERS = frozenset({"open", "io.open", "gzip.open", "bz2.open", "lzma.open", "codecs.open"})
_READ_METHODS = frozenset({"read_text", "read_bytes", "iterdir", "glob", "rglob"})
_DOWNLOAD = re.compile(
    r"^(?:sklearn\.datasets\.fetch_\w+|urllib\.request\.\w+|requests\.\w+|http\.client\.\w+"
    r"|socket\.\w+)$")
_LOCATION = "importlib.util.spec_from_file_location"
_SOMEWHERE = "<unresolved>"  # a folder the audit cannot resolve, before a name that it can
_UNNAMED = "a file whose path the audit cannot resolve"


_WRITE_ARGUMENT = re.compile(r"^numpy\.(?:save|savetxt|savez|savez_compressed)$")
_WRITE_METHOD = re.compile(r"^to_(?:csv|json|parquet|pickle|excel|feather|hdf|html|latex|markdown"
                           r"|orc|stata|xml|string)$")


class _Program:
    """The static facts of one program: a notebook's code cells, or one tracked module."""

    def __init__(self, trees: list[ast.Module], base: Path, file: Path | None = None):
        self.base = base
        self.file = file
        self.nodes = [node for tree in trees for node in ast.walk(tree)]
        self.trees = trees
        self.frames: list[dict[str, set[str]]] = []  # the paths of a traced call's arguments
        self.functions: dict[str, ast.AST] = {}  # top-level functions and classes
        self.methods: dict[str, list[ast.AST]] = {}
        for tree in trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    for child in node.body:
                        if isinstance(child, _FUNCTIONS):
                            self.methods.setdefault(child.name, []).append(child)
        methods = {id(node) for found in self.methods.values() for node in found}
        for node in self.nodes:
            if isinstance(node, _DEFS) and id(node) not in methods:
                self.functions[node.name] = node
        self.aliases: dict[str, str] = {}
        self.imports: set[str] = set()
        self.values: dict[str, list[ast.expr]] = {}
        self.parameters: dict[str, list[tuple[str, int]]] = {}
        self.calls: dict[str, list[ast.Call]] = {}
        for node in self.nodes:
            self._collect(node)

    def _bind(self, target: ast.expr, value: ast.expr | None) -> None:
        if value is None:
            return
        if isinstance(target, ast.Name):
            self.values.setdefault(target.id, []).append(value)
        elif isinstance(target, (ast.Tuple, ast.List)):
            paired = isinstance(value, (ast.Tuple, ast.List)) and len(value.elts) == len(target.elts)
            for number, element in enumerate(target.elts):
                self._bind(element, value.elts[number] if paired else value)

    def _collect(self, node: ast.AST) -> None:
        if isinstance(node, ast.Import):
            for alias in node.names:
                self.imports.add(alias.name)
                self.aliases[alias.asname or alias.name.split(".")[0]] = (
                    alias.name if alias.asname else alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            self.imports.add(node.module)
            for alias in node.names:
                self.aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                self._bind(target, node.value)
        elif isinstance(node, (ast.AnnAssign, ast.NamedExpr)):
            self._bind(node.target, node.value)
        elif isinstance(node, (ast.For, ast.comprehension)):
            self._bind(node.target, node.iter)
        elif isinstance(node, ast.withitem) and node.optional_vars is not None:
            self._bind(node.optional_vars, node.context_expr)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            arguments = [*node.args.posonlyargs, *node.args.args]
            for number, argument in enumerate(arguments):
                self.parameters.setdefault(argument.arg, []).append((node.name, number))
            defaults = node.args.defaults
            for argument, default in zip(arguments[len(arguments) - len(defaults):], defaults,
                                         strict=True):
                self._bind(ast.Name(argument.arg), default)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            self.calls.setdefault(node.func.id, []).append(node)

    def callee(self, node: ast.expr, seen: frozenset[str] = frozenset()) -> str:
        """The dotted name of an expression, aliases and constant dynamic access resolved.

        `?` starts the name of an object the audit does not know.
        """
        parts: list[str] = []
        while isinstance(node, ast.Attribute):
            parts.append(node.attr)
            node = node.value
        if isinstance(node, ast.Call):
            root = self._dynamic(node, seen)
        elif not isinstance(node, ast.Name):
            root = "?"
        elif node.id in self.aliases:
            root = self.aliases[node.id]
        else:
            root = f"?{node.id}" if parts else node.id
            values = self.values.get(node.id, [])
            if len(values) == 1 and node.id not in seen and node.id not in self.functions and (
                    isinstance(values[0], (ast.Call, ast.Attribute, ast.Name))):
                known = self.callee(values[0], seen | {node.id})
                if known.split(".")[0] in (*_GUARDED, "sys", "get_ipython()"):
                    root = known
        return ".".join([root, *reversed(parts)])

    def _dynamic(self, node: ast.Call, seen: frozenset[str] = frozenset()) -> str:
        """What a call gives, when it is a constant import or attribute access; else `?`."""
        name = self.callee(node.func, seen)
        constants = [part.value if isinstance(part, ast.Constant) else None for part in node.args]
        if name in _IMPORTERS and node.args and isinstance(constants[0], str):
            # `__import__("os.path")` gives `os`.
            return constants[0] if name.startswith("importlib") else constants[0].split(".")[0]
        if name in _GETATTR and len(node.args) > 1 and isinstance(constants[1], str):
            return f"{self.callee(node.args[0], seen)}.{constants[1]}"
        if name in ("get_ipython", "IPython.get_ipython"):
            return "get_ipython()"
        return "?"

    def paths(self, node: ast.expr | None, seen: frozenset[str] = frozenset()) -> set[str]:
        """Every path string `node` may be; empty when the audit cannot tell."""
        def each(*nodes: ast.expr) -> set[str]:
            return {path for item in nodes for path in self.paths(item, seen)}

        if isinstance(node, ast.Constant):
            return {node.value} if isinstance(node.value, str) else set()
        if isinstance(node, ast.Name):
            if node.id == "__file__" and self.file is not None:
                return {str(self.file)}
            if node.id in seen:
                return set()
            if self.frames and node.id in self.frames[-1]:
                return self.frames[-1][node.id]
            seen = seen | {node.id}
            found = each(*self.values.get(node.id, []))
            for function, number in self.parameters.get(node.id, []):
                for call in self.calls.get(function, []):
                    found |= each(*(kw.value for kw in call.keywords if kw.arg == node.id))
                    if number < len(call.args):
                        found |= each(call.args[number])
            return found
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            return each(*node.elts)
        if isinstance(node, ast.IfExp):
            return each(node.body, node.orelse)
        if isinstance(node, ast.BoolOp):
            return each(*node.values)
        if isinstance(node, (ast.GeneratorExp, ast.ListComp)):
            return each(node.elt)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
            return {os.path.join(a, b) for a in each(node.left) or {_SOMEWHERE}
                    for b in each(node.right)}
        if isinstance(node, ast.Attribute) and node.attr == "parent":
            return {os.path.dirname(path) for path in each(node.value)}
        if (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Attribute)
                and node.value.attr == "parents" and isinstance(node.slice, ast.Constant)):
            return {str(Path(path).parents[node.slice.value]) for path in each(node.value.value)
                    if len(Path(path).parents) > node.slice.value}
        if isinstance(node, ast.Call):
            return self._called_paths(node, each)
        return set()

    def _called_paths(self, node: ast.Call, each) -> set[str]:
        name = self.callee(node.func)
        if name in ("pathlib.Path", "pathlib.PurePath", "os.path.join"):
            found = {""}
            for argument in node.args:
                found = {os.path.join(a, b) for a in found
                         for b in each(argument) or {_SOMEWHERE}}
            if any(path.endswith(_SOMEWHERE) for path in found):
                return set()
            return found if node.args else {"."}
        if name == "os.path.dirname" and node.args:
            return {os.path.dirname(path) for path in each(node.args[0])}
        if name in ("str", "next", "iter", "list", "tuple", "sorted", "os.fspath",
                    "os.path.abspath", "os.path.realpath", "os.path.normpath"):
            return each(*node.args)
        if name in ("pathlib.Path.cwd", "os.getcwd"):
            return {"."}
        if isinstance(node.func, ast.Attribute):
            receiver = node.func.value
            if node.func.attr in ("resolve", "absolute", "expanduser", "as_posix"):
                return each(receiver)
            if node.func.attr == "joinpath":
                found = each(receiver)
                for argument in node.args:
                    found = {os.path.join(a, b) for a in found for b in each(argument)}
                return found
            if node.func.attr == "with_name" and node.args:
                return {os.path.join(os.path.dirname(a), b)
                        for a in each(receiver) for b in each(node.args[0])}
        return set()

    def _in_memory(self, node: ast.expr | None) -> bool:
        """Whether a reader's argument is a `StringIO`/`BytesIO`, not a file."""
        candidates = [node]
        if isinstance(node, ast.Name):
            candidates = self.values.get(node.id, [])
        return bool(candidates) and all(
            isinstance(item, ast.Call)
            and self.callee(item.func) in ("io.StringIO", "io.BytesIO") for item in candidates)

    def _arguments(self, node: ast.Call, *names: str) -> ast.expr | None:
        """A call's first argument, given by position or by one of these keywords."""
        if node.args:
            return node.args[0]
        return next((kw.value for name in names for kw in node.keywords if kw.arg == name), None)

    def write_target(self, node: ast.Call) -> ast.expr | None:
        """The path a call writes to, or None when it writes no file."""
        name = self.callee(node.func)
        method = node.func.attr if isinstance(node.func, ast.Attribute) else ""
        keywords = {kw.arg: kw.value for kw in node.keywords}
        first = self._arguments(node, "file", "path_or_buf", "path", "fname")
        if name in _OPENERS:
            return first if _writes(node.args[1:2], keywords) else None
        if _WRITE_ARGUMENT.match(name) or (name.startswith("?") and _WRITE_METHOD.match(method)):
            return first
        if method in ("write_text", "write_bytes") or (
                name.startswith("?") and method == "open" and _writes(node.args[:1], keywords)):
            return node.func.value
        return None

    def reads_of(self, node: ast.Call) -> set[str] | None:
        """The paths a call may read (empty: one the audit cannot resolve); None: it reads no file."""
        name = self.callee(node.func)
        method = node.func.attr if isinstance(node.func, ast.Attribute) else ""
        keywords = {kw.arg: kw.value for kw in node.keywords}
        first = self._arguments(node, "file", "filepath_or_buffer", "fname", "path", "io")
        if name in _OPENERS:
            return None if _writes(node.args[1:2], keywords) else self.paths(first)
        if _FILE_ARGUMENT.match(name):
            return None if self._in_memory(first) else self.paths(first)
        if name == _LOCATION:
            return self.paths(node.args[1] if len(node.args) > 1 else keywords.get("location"))
        if name.startswith("?") and (method in _READ_METHODS or (
                method == "open" and not _writes(node.args[:1], keywords))):
            return self.paths(node.func.value)
        if _DOWNLOAD.match(name):
            return {name}
        return None

    def reads(self) -> Iterator[set[str]]:
        """The possible paths of every file read in the text, called or not."""
        for node in self.nodes:
            if isinstance(node, ast.Call) and (found := self.reads_of(node)) is not None:
                yield found

    @cached_property
    def writes(self) -> bool:
        """Whether any call in the text, called or not, writes a file."""
        return any(isinstance(node, ast.Call) and self.write_target(node) is not None
                   for node in self.nodes)

    def loaded_file(self, name: str) -> set[str]:
        """The file behind `m = module_from_spec(spec_from_file_location(…, file))`."""
        for value in self.values.get(name, []):
            if isinstance(value, ast.Call) and value.args and (
                    self.callee(value.func) == "importlib.util.module_from_spec"):
                spec = value.args[0]
                calls = self.values.get(spec.id, []) if isinstance(spec, ast.Name) else [spec]
                return {path for call in calls if isinstance(call, ast.Call)
                        and self.callee(call.func) == _LOCATION for path in self.reads_of(call) or ()}
        return set()

    def _launches(self) -> Iterator[str]:
        """The ways the program starts a process, or may start one that the audit cannot see."""
        named: set[int] = set()  # module names whose use is spelled out: `os.path`, `getattr(os, "x")`
        for node in self.nodes:
            if isinstance(node, ast.Attribute):
                named.add(id(node.value))
            elif isinstance(node, ast.Call) and self.callee(node.func) in {*_GETATTR, "hasattr"} and (
                    len(node.args) > 1 and isinstance(node.args[1], ast.Constant)):
                named.add(id(node.args[0]))
        for module in sorted(self.imports):
            if module.split(".")[0] in _PROCESS_MODULES:
                yield module.split(".")[0]
        for name, target in sorted(self.aliases.items()):
            if _PROCESS_NAME.match(target):
                yield target
            elif name == "*" and target.split(".")[0] in _GUARDED:
                yield f"a process, perhaps: `from {target.removesuffix('.*')} import *`"
        for node in self.nodes:
            if isinstance(node, ast.Call):
                yield from self._called_launch(node)
            elif not isinstance(node, (ast.Attribute, ast.Name)) or not isinstance(node.ctx, ast.Load):
                if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Load) and (
                        self.callee(node.value) == "sys.modules"):
                    key = node.slice.value if isinstance(node.slice, ast.Constant) else None
                    if key is None or str(key).split(".")[0] in _GUARDED:
                        yield "a process, perhaps: a module taken from `sys.modules`"
                continue
            name = self.callee(node)
            if _PROCESS_NAME.match(name):
                yield name
            elif name in _GUARDED and id(node) not in named and not isinstance(node, ast.Call):
                yield f"a process, perhaps: `{name}` used in a way the audit cannot follow"
            elif name.startswith(tuple(f"{module}.__" for module in _GUARDED)) or (
                    name.startswith("importlib.") and not _IMPORTLIB_PART.match(name)
                    and id(node) not in named):
                yield f"a process, perhaps: `{name}`, which the audit cannot follow"

    def _called_launch(self, node: ast.Call) -> Iterator[str]:
        name = self.callee(node.func)
        first = self._arguments(node, "name", "source")
        constant = first.value if isinstance(first, ast.Constant) else None
        if name in _IMPORTERS:
            if not isinstance(constant, str):
                yield "a process, perhaps: an import whose module the audit cannot resolve"
            elif constant.split(".")[0] in _PROCESS_MODULES:
                yield constant.split(".")[0]
        elif name in _GETATTR and len(node.args) > 1 and not isinstance(node.args[1], ast.Constant):
            if (owner := self.callee(node.args[0])).split(".")[0] in _GUARDED:
                yield f"a process, perhaps: an attribute of `{owner}` the audit cannot resolve"
        elif name in _EVALUATORS:
            tree = _parsed(constant) if isinstance(constant, str) else None
            if tree is None:
                yield f"a process, perhaps: `{name}` of code the audit cannot read"
            else:
                yield from _Program([tree], self.base, self.file).facts().launches
        elif _MAGIC_CALL.match(name) and (constant is None or constant in _SHELL_MAGICS):
            yield "a shell command"

    def facts(self) -> Facts:
        """What the text imports and launches; `Tree` adds the files."""
        result = Facts(launches=set(self._launches()))
        modules = set(self.imports)
        for node in self.nodes:
            if isinstance(node, ast.Call):
                name = self.callee(node.func)
                target = self._arguments(node, "name", "source")
                if not isinstance(target, ast.Constant) or not isinstance(target.value, str):
                    continue
                if name in _IMPORTERS:
                    modules.add(target.value)
                elif name in _EVALUATORS and (tree := _parsed(target.value)) is not None:
                    result.packages |= _Program([tree], self.base, self.file).facts().packages
        for module in modules:
            root = module.split(".")[0]
            result.packages.add("matplotlib" if root == "mpl_toolkits" else root)
        return result


def _writes(position: list[ast.expr], keywords: dict[str | None, ast.expr]) -> bool:
    mode = position[0] if position else keywords.get("mode")
    return (isinstance(mode, ast.Constant) and isinstance(mode.value, str)
            and mode.value[:1] in ("w", "a", "x") and "+" not in mode.value)


class Tree:
    """A book's tracked files, and the static facts of its notebooks and helper modules."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        listing = subprocess.run(["git", "-C", str(self.root), "ls-files", "-z", "--", "."],
                                 capture_output=True, text=True, check=False)
        if listing.returncode != 0:
            raise AuditError(f"git ls-files failed in {self.root}: {listing.stderr.strip()}")
        self.tracked = {path for path in listing.stdout.split("\0") if path}
        self._facts: dict[str, Facts] = {}
        self._programs: dict[str, _Program] = {}
        self._own: dict[str, tuple[Facts, set[str]]] = {}

    def home(self, relative: str) -> str:
        """The unit or mock-test folder that owns a path: `units/01-F1-…`."""
        return "/".join(relative.split("/")[:2])

    def _module(self, name: str, home: str) -> str | None:
        """The unit's own tracked module called `name`."""
        return next((path for path in sorted(self.tracked)
                     if path.startswith(home + "/") and path.endswith((f"/{name}.py",
                                                                      f"/{name}/__init__.py"))),
                    None)

    def program(self, relative: str) -> _Program:
        if relative not in self._programs:
            path = self.root / relative
            try:
                sources = ([path.read_text(encoding="utf-8")] if path.suffix == ".py"
                           else _code(read_cells(path)))
                self._programs[relative] = _Program(
                    [parse_code(source) for source in sources], path.parent,
                    path if path.suffix == ".py" else None)
            except AuditError as exc:
                raise AuditError(f"{relative}: {exc}") from exc
        return self._programs[relative]

    def _own_facts(self, relative: str) -> tuple[Facts, set[str]]:
        """What one file's own text imports, reads and launches, and the unit's modules it uses."""
        if relative in self._own:
            return self._own[relative]
        path = self.root / relative
        program = self.program(relative)
        own = program.facts()
        modules: set[str] = set()
        for name in sorted(own.packages):
            if name in sys.stdlib_module_names:
                own.packages.discard(name)
            elif module := self._module(name, self.home(relative)):
                own.packages.discard(name)
                modules.add(module)
        for candidates in program.reads():
            located = {self._relative(path.parent, item) for item in candidates}
            known = located & self.tracked
            own.files |= known
            if not known:
                own.missing |= located or {_UNNAMED}
        if path.suffix != ".py":
            magics = [line for source in _code(read_cells(path)) for line in _without_magics(source)[1]]
            if any(_SHELL.match(line) for line in magics):
                own.launches.add("a shell command")
            ran = {self._relative(path.parent, name) for line in magics for name in _RUN.findall(line)}
            own.files |= ran & self.tracked
            own.missing |= ran - self.tracked
        modules |= {name for name in own.files if name.endswith(".py")}
        own.files |= modules
        self._own[relative] = own, modules
        return self._own[relative]

    def facts(self, relative: str) -> Facts:
        """What a notebook or module (book-relative) imports, reads and launches, transitively.

        The union over every module it can reach, so modules that import each other are complete.
        """
        if relative in self._facts:
            return self._facts[relative]
        reached, pending = {relative}, [relative]
        while pending:
            for module in self._own_facts(pending.pop())[1] - reached:
                reached.add(module)
                pending.append(module)
        result = Facts()
        for name in sorted(reached):
            result.merge(self._own_facts(name)[0])
        if any(self.program(name).writes for name in reached):
            result.written = _Trace(self, relative).written()
            result.files -= result.written
            result.missing -= result.written
        self._facts[relative] = result
        return result

    def _relative(self, base: Path, item: str) -> str:
        if _SOMEWHERE in item:
            # The name is known and the folder is not: the unit's one tracked file of that name.
            home = self.home(base.relative_to(self.root).as_posix() + "/")
            tail = "/" + item.rsplit(_SOMEWHERE + "/", 1)[-1]
            named = [path for path in self.tracked if path.startswith(home + "/")
                     and path.endswith(tail)]
            return named[0] if len(named) == 1 else _UNNAMED
        located = os.path.normpath(os.path.join(base, item))
        prefix = str(self.root) + os.sep
        return Path(located[len(prefix):]).as_posix() if located.startswith(prefix) else item


class _Trace:
    """The file reads and writes of a program that runs, in order.

    It follows each call of the program's own functions and methods, and of its unit's modules, with
    the paths given as arguments. A function that is only passed on may run at any time, so its reads
    count where it is named and its writes do not count.
    """

    def __init__(self, tree: Tree, relative: str):
        self.tree = tree
        self.relative = relative
        self.home = tree.home(relative)
        self.base = (tree.root / relative).parent
        self.events: list[tuple[str, set[str]]] = []
        self.running: list[int] = []
        self.imported: set[str] = {relative}

    def written(self) -> set[str]:
        """The files the program writes before it reads them."""
        program = self.tree.program(self.relative)
        for tree in program.trees:
            for statement in tree.body:
                self._visit(program, statement, writes=True)
        first: dict[str, int] = {}
        read: dict[str, int] = {}
        for number, (kind, paths) in enumerate(self.events):
            # A write whose path the audit cannot narrow to one is not known to happen.
            if kind == "read" or len(paths) == 1:
                for path in paths:
                    (read if kind == "read" else first).setdefault(path, number)
        return {path for path, number in first.items() if number < read.get(path, number + 1)}

    def _record(self, kind: str, paths: set[str]) -> None:
        self.events.append((kind, {self.tree._relative(self.base, path) for path in paths}))

    def _visit(self, program: _Program, node: ast.AST, *, writes: bool) -> None:
        """Follow one node in execution order: operands before the call that uses them."""
        if isinstance(node, _FUNCTIONS):
            for part in [*node.decorator_list, *node.args.defaults, *node.args.kw_defaults]:
                if part is not None:
                    self._visit(program, part, writes=writes)
            return
        if isinstance(node, ast.Lambda):
            self._visit(program, node.body, writes=False)
            return
        if isinstance(node, ast.If) and program.file is not None and any(
                isinstance(part, ast.Name) and part.id == "__name__" for part in ast.walk(node.test)):
            for part in node.orelse:  # an imported module is not `__main__`
                self._visit(program, part, writes=writes)
            return
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = ([alias.name for alias in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""])
            for name in names:
                if module := self.tree._module(name.split(".")[0], self.home):
                    self._import(module, writes=writes)
            return
        if isinstance(node, ast.Call):
            self._call(program, node, writes=writes)
            return
        for child in ast.iter_child_nodes(node):
            self._visit(program, child, writes=writes)
        if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, ast.Load):
            for owner, function in self._functions(program, node):
                self._run(owner, function, None, writes=False)

    def _call(self, program: _Program, node: ast.Call, *, writes: bool) -> None:
        if isinstance(node.func, ast.Attribute):
            self._visit(program, node.func.value, writes=writes)
        elif not isinstance(node.func, ast.Name):
            self._visit(program, node.func, writes=writes)
        for part in [*node.args, *(kw.value for kw in node.keywords)]:
            self._visit(program, part, writes=writes)
        if (found := program.reads_of(node)) is not None:
            self._record("read", found)
        if writes and (target := program.write_target(node)) is not None:
            self._record("write", program.paths(target))
        if isinstance(node.func, ast.Attribute) and node.func.attr == "exec_module" and node.args and (
                isinstance(node.args[0], ast.Name)):
            for path in program.loaded_file(node.args[0].id):
                if (module := self.tree._relative(self.base, path)) in self.tree.tracked:
                    self._import(module, writes=writes)
        found_functions = self._functions(program, node.func)
        for owner, function in found_functions:
            # A method name that several classes share is not known to be any one of them.
            self._run(owner, function, (program, node), writes=writes and len(found_functions) == 1)

    def _import(self, module: str, *, writes: bool) -> None:
        if module in self.imported:
            return
        self.imported.add(module)
        program = self.tree.program(module)
        program.frames.append({})
        for tree in program.trees:
            for statement in tree.body:
                self._visit(program, statement, writes=writes)
        program.frames.pop()

    def _functions(self, program: _Program, node: ast.expr) -> list[tuple[_Program, ast.AST]]:
        """The functions an expression names: the program's own, or those of its unit's modules."""
        name = program.callee(node)
        if isinstance(node, ast.Name) and node.id not in program.aliases:
            values = program.values.get(node.id, [])
            if node.id not in program.functions and len(values) == 1 and (
                    isinstance(values[0], ast.Name) and values[0].id in program.functions):
                name = values[0].id  # `put = save`
            return [(program, program.functions[name])] if name in program.functions else []
        root, _, rest = name.partition(".")
        module = self.tree._module(root, self.home) if not root.startswith("?") else None
        if module is None and root.startswith("?") and rest:
            located = {self.tree._relative(self.base, path) for path in program.loaded_file(root[1:])}
            module = next(iter(located & self.tree.tracked), None)
        if module is not None:
            other, last = self.tree.program(module), rest.rsplit(".", 1)[-1]
            return [(other, other.functions[last])] if last in other.functions else []
        if isinstance(node, ast.Attribute):
            return [(program, found) for found in program.methods.get(node.attr, [])]
        return []

    def _run(self, program: _Program, function: ast.AST, call: tuple[_Program, ast.Call] | None, *,
             writes: bool) -> None:
        offset = 0
        if isinstance(function, ast.ClassDef):
            if call is None:
                return
            offset = 1
            function = next((node for node in function.body if isinstance(node, _FUNCTIONS)
                             and node.name == "__init__"), None)
            if function is None:
                return
        elif any(function is node for node in program.methods.get(function.name, [])):
            static = any(isinstance(node, ast.Name) and node.id == "staticmethod"
                         for node in function.decorator_list)
            offset = 0 if static else 1
        if id(function) in self.running:
            return
        frame: dict[str, set[str]] = {}
        if call is not None:
            caller, node = call
            positional = [*function.args.posonlyargs, *function.args.args]
            defaults = dict(zip([part.arg for part in positional][::-1], function.args.defaults[::-1],
                                strict=False))
            defaults |= {part.arg: value for part, value in
                         zip(function.args.kwonlyargs, function.args.kw_defaults, strict=True) if value}
            frame = {part.arg: set() for part in [*positional, *function.args.kwonlyargs]}
            frame |= {name: program.paths(value) for name, value in defaults.items()}
            starred = any(isinstance(part, ast.Starred) for part in node.args)
            if not starred:
                frame |= {part.arg: caller.paths(value)
                          for part, value in zip(positional[offset:], node.args, strict=False)}
            frame |= {kw.arg: caller.paths(kw.value) for kw in node.keywords if kw.arg in frame}
        self.running.append(id(function))
        program.frames.append(frame)
        for statement in function.body:
            self._visit(program, statement, writes=writes)
        program.frames.pop()
        self.running.pop()


# --- the shipping inventory ---------------------------------------------------------------------


def _is_solution(relative: str) -> bool:
    name = relative.rsplit("/", 1)[-1]
    return "/solutions/" in relative or "solution" in name or name == "rubric.md"


_HIDDEN_DATA = tuple(sorted(name for name in _AIO_IGNORED_FILES if "data" in name.split("/")))
HELD_OUT = "it can regenerate a hidden or held-out set"
UNUSED = "no lesson, statement notebook or shipped helper module imports or runs it"


_HELD_OUT_WORDS = re.compile(r"held[-_ ]?(?:out|back)|hidden", re.IGNORECASE)


def regenerates_hidden_set(root: Path, relative: str) -> bool:
    """Whether a script can write a hidden or held-out set.

    It names a hidden data file of the guard's list, or it writes files and speaks of held-out rows.
    A helper that only reads its unit's stored split writes nothing, so it may ship.
    """
    path = root / relative
    if path.suffix != ".py" or not path.is_file():
        return False
    text = path.read_text(encoding="utf-8")
    if any(_names_file(text, name) for name in _HIDDEN_DATA):
        return True
    program = _Program([parse_code(text)], path.parent, path)
    return bool(_HELD_OUT_WORDS.search(text)) and program.writes


def shipping_inventory(tree: Tree) -> tuple[list[str], list[dict[str, str]]]:
    """The data files the site mounts (aio-005), relative to the book, and the scripts it does not.

    The tracked files under a unit's `data/`, less those the guard keeps local-only or hidden, those
    that only a solution reads, and those a notebook writes itself, in its own cells or in a function
    that it calls. A student notebook reads a file when its code does, or when its text names it. A Python file ships only
    when student code imports or runs it, and never when it can regenerate a hidden set. A mock
    test's data never ships: mock tests stay read-only on the site (design 019 D5), and some of
    it holds locked test rows.
    """
    book = tree.root.name
    data = {path for path in tree.tracked
            if path.startswith("units/") and "data" in path.split("/")[2:-1]
            and not aio_tracked_path_failures([f"{book}/{path}"], [book])}
    held_out = {path for path in data if regenerates_hidden_set(tree.root, path)}
    by_home: dict[str, list[str]] = {}
    for path in tree.tracked:
        by_home.setdefault(tree.home(path), []).append(path)
    solution_reads: set[str] = set()
    student_reads: set[str] = set()
    written: set[str] = set()
    for home in sorted({tree.home(path) for path in data}):
        for path in sorted(by_home[home]):
            if not path.endswith((".ipynb", ".md")) or path.endswith("/ERRATA.md"):
                continue
            if path.endswith(".ipynb"):
                written |= tree.facts(path).written
            if _is_solution(path):
                if path.endswith(".ipynb"):
                    solution_reads |= tree.facts(path).files
                continue
            if path.endswith(".ipynb"):
                student_reads |= tree.facts(path).files
                text = "\n".join(cell.source for cell in read_cells(tree.root / path))
            else:
                text = (tree.root / path).read_text(encoding="utf-8")
            student_reads |= {item for item in data if not item.endswith(".py")
                              and tree.home(item) == home and _names_file(text, item)}
    scripts = {path for path in data if path.endswith(".py")}
    excluded = [{"file": path, "reason": HELD_OUT if path in held_out else UNUSED}
                for path in sorted(scripts) if path in held_out or path not in student_reads]
    dropped = {row["file"] for row in excluded} | (solution_reads - student_reads) | written
    return sorted(data - dropped), excluded


def _names_file(text: str, relative: str) -> bool:
    return bool(re.search(rf"(?<![\w-]){re.escape(relative.rsplit('/', 1)[-1])}(?![\w-])", text))


# --- slots, inputs, names and functions ---------------------------------------------------------

_MARKER = re.compile(r"YOUR CODE|write (?:your|the required) implementation", re.IGNORECASE)
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_SPAN = re.compile(r"```.*?```|``.+?``|`[^`\n]+(?:\n(?!\s*\n)[^`\n]+)*`", re.DOTALL)
_BOLD = re.compile(r"\*\*([^*\n]+)\*\*")
_IDENTIFIER = re.compile(r"[^\W\d]\w*")
_CALL_FORM = re.compile(r"(?<![\w.])([^\W\d]\w*)\(")


@dataclass(frozen=True)
class Slot:
    cell: int
    line: int  # where the enclosing top-level statement starts
    style: str  # marker | ellipsis | not-implemented | differs
    name: str  # the slot's target names or function; "" for a comment alone


def _is_ellipsis(node: ast.expr | None) -> bool:
    if isinstance(node, (ast.Tuple, ast.List)):
        return bool(node.elts) and all(_is_ellipsis(item) for item in node.elts)
    return isinstance(node, ast.Constant) and node.value is ...


def _stub_style(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    if len(body) != 1:
        return None
    if isinstance(body[0], ast.Expr) and _is_ellipsis(body[0].value):
        return "ellipsis"
    if isinstance(body[0], ast.Raise) and body[0].exc is not None:
        raised = body[0].exc.func if isinstance(body[0].exc, ast.Call) else body[0].exc
        if isinstance(raised, ast.Name) and raised.id == "NotImplementedError":
            return "not-implemented"
    return None


def _targets(node: ast.stmt) -> list[str] | None:
    """The names a simple assignment binds (`X, y = …` binds two), or None."""
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        target = node.target
    else:
        return None
    parts = target.elts if isinstance(target, (ast.Tuple, ast.List)) else [target]
    return [part.id for part in parts] if all(isinstance(p, ast.Name) for p in parts) else None


def _start(node: ast.stmt) -> int:
    return min([node.lineno, *(item.lineno for item in getattr(node, "decorator_list", []))])


def _qualified(node: ast.stmt, line: int, prefix: str = "") -> str:
    """The innermost function (else class) of a definition that holds `line`: `Model.fit`."""
    name = prefix + node.name
    for child in node.body:
        if isinstance(child, _DEFS) and _start(child) <= line <= child.end_lineno:
            return _qualified(child, line, name + ".")
    return name


def _bindings(node: ast.AST) -> Counter[str]:
    """The names a statement binds in its own scope, with their counts."""
    found: Counter[str] = Counter()
    if isinstance(node, _DEFS):
        return Counter([node.name])
    if isinstance(node, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
        return found
    if isinstance(node, (ast.Import, ast.ImportFrom)):
        return Counter(alias.asname or alias.name.split(".")[0] for alias in node.names)
    if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
        found[node.id] += 1
    if isinstance(node, ast.ExceptHandler) and node.name:
        found[node.name] += 1
    for child in ast.iter_child_nodes(node):
        found += _bindings(child)
    return found


def _loads(node: ast.AST) -> set[str]:
    return {item.id for item in ast.walk(node)
            if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)}


@dataclass
class Shape:
    """What the statement gives and what it leaves open."""

    slots: list[Slot]
    inputs: dict[str, str]
    derived: list[str]
    names: list[str]
    functions: list[str]
    notes: list[str]


def _is_placeholder(node: ast.expr) -> bool:
    """A lone constant, or a value that holds a blank (`...`, `None`, `"?"`, `""`)."""
    return isinstance(node, ast.Constant) or any(
        isinstance(part, ast.Constant) and (part.value is None or part.value in (..., "?", ""))
        for part in ast.walk(node))


def _markers(source: str) -> Iterator[int]:
    try:
        for token in tokenize.generate_tokens(io.StringIO(source).readline):
            if token.type == tokenize.COMMENT and _MARKER.search(token.string):
                yield token.start[0]
    except (tokenize.TokenError, IndentationError, SyntaxError):
        for number, line in enumerate(source.splitlines(), 1):
            if "#" in line and _MARKER.search(line.split("#", 1)[1]):
                yield number


def _slots_of(index: int, source: str, body: list[ast.stmt],
              solution: dict[str, list[tuple[list[str], str]]]) -> list[Slot]:
    found: list[Slot] = []

    def add(line: int, style: str) -> None:
        owner = next((node for node in body if _start(node) <= line <= node.end_lineno), None)
        name = ""
        if isinstance(owner, _DEFS):
            name = _qualified(owner, line)
        elif owner is not None:
            name = ", ".join(_targets(owner) or [])
        found.append(Slot(index, _start(owner) if owner else line, style, name))

    for top in body:
        for node in ast.walk(top):
            if isinstance(node, _FUNCTIONS) and (style := _stub_style(node)):
                add(node.lineno, style)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and _is_ellipsis(node.value):
                add(node.lineno, "ellipsis")
        if isinstance(top, ast.Expr) and _is_ellipsis(top.value):
            add(top.lineno, "ellipsis")
        names = _targets(top)
        if names and not _is_ellipsis(top.value):
            entry = (names, ast.dump(top.value))
            bound = [item for name in names for item in solution.get(name, [])]
            if bound and entry not in bound:
                add(top.lineno, "differs")
    for line in _markers(source):
        add(line, "marker")
    unique: dict[tuple, Slot] = {}
    for slot in found:
        # A named slot counts once; comments alone are one slot per line.
        unique.setdefault((slot.name,) if slot.name else ("", slot.line), slot)
    return sorted(unique.values(), key=lambda slot: (slot.line, slot.name))


def shape(statement: list[Cell], solution: list[Cell], written: Iterable[str] = ()) -> Shape:
    """The computed `slots`, `inputs`, `derived`, `names`, `functions` and `notes` of an item.

    `written` are the files that the student's code writes: a line that reads one is derived from it.
    """
    outputs = {path.rsplit("/", 1)[-1] for path in written}
    blocks = [(index, cell.source, parse_code(cell.source).body)
              for index, cell in enumerate(statement) if cell.kind == "code"]
    given = [(index, node) for index, _source, body in blocks for node in body]
    solved = [node for source in _code(solution) for node in parse_code(source).body]

    assigned: dict[str, list[tuple[list[str], str]]] = {}
    for node in solved:
        names = _targets(node)
        for name in names or []:
            assigned.setdefault(name, []).append((names, ast.dump(node.value)))
    slots = [slot for index, source, body in blocks
             for slot in _slots_of(index, source, body, assigned)]
    first = min(((slot.cell, slot.line) for slot in slots), default=None)
    open_at = {(slot.cell, slot.line) for slot in slots}

    def is_open(index: int, node: ast.stmt) -> bool:
        return (index, _start(node)) in open_at

    in_statement: Counter[str] = Counter()
    fixed: set[str] = set()  # names the statement gives
    tainted: set[str] = set()  # names that depend on the student's code
    for index, node in given:
        bound = _bindings(node)
        in_statement += bound
        if is_open(index, node):
            tainted |= set(bound)
        else:
            fixed |= set(bound)
    in_solution: Counter[str] = Counter()
    imported: set[str] = set()
    for node in solved:
        bound = _bindings(node)
        in_solution += bound
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            imported |= set(bound)
    tainted |= {name for name in in_solution
                if name not in imported and name not in in_statement}
    tainted |= {name for _index, node in given if _targets(node) and _names_output(node.value, outputs)
                for name in _targets(node)}
    changed = True
    while changed:
        changed = False
        for _index, node in given:
            bound = set(_bindings(node))
            if not bound <= tainted and _loads(node) & tainted:
                tainted |= bound
                changed = True

    inputs: dict[str, str] = {}
    derived: list[str] = []
    for index, node in given:
        names = _targets(node)
        if not names or is_open(index, node):
            continue
        if any(in_statement[name] != 1 or in_solution[name] != 1 for name in names):
            continue
        if (names, ast.dump(node.value)) not in assigned.get(names[0], []):
            continue
        if _loads(node.value) & tainted or _names_output(node.value, outputs):
            derived.append(", ".join(names))
        else:
            before = first is None or (index, _start(node)) < first
            inputs[", ".join(names)] = "given" if before else "later"

    definitions = {node.name for node in solved if isinstance(node, _DEFS)}
    given_definitions = {node.name for _index, node in given if isinstance(node, _DEFS)}
    stubs = _stub_names([body for _index, _source, body in blocks])
    functions = [slot.name for slot in slots if slot.name in stubs]
    names_found: list[str] = []
    for cell in statement:
        if cell.kind == "code":
            candidates = [name for node in parse_code(cell.source).body for name in _bindings(node)]
        elif cell.kind == "markdown":
            functions += [name for name in _CALL_FORM.findall(cell.source)
                          if name in definitions - given_definitions]
            candidates = [name for span in _SPAN.findall(cell.source)
                          for name in _IDENTIFIER.findall(span)]
            candidates += [name for bold in _BOLD.findall(cell.source)
                           if re.fullmatch(r"\s*[^\W\d]\w*(?:\s*,\s*[^\W\d]\w*)*\s*", bold)
                           for name in _IDENTIFIER.findall(bold)]
        else:
            continue
        names_found += [name for name in candidates
                        if name in in_solution and name not in fixed | imported | definitions]
    differing = {(slot.cell, slot.name) for slot in slots if slot.style == "differs"}
    notes = [f"`{', '.join(names)}` is given, but the solution writes it differently: it counts as "
             "a slot, not an input" for index, node in given
             if (names := _targets(node)) and (index, ", ".join(names)) in differing
             and not _is_placeholder(node.value)]
    solved_definitions = {node.name: ast.dump(node) for node in solved if isinstance(node, _DEFS)}
    notes += [f"`{node.name}` is given, but the solution's copy of it differs"
              for index, node in given if isinstance(node, _DEFS) and not is_open(index, node)
              and solved_definitions.get(node.name, ast.dump(node)) != ast.dump(node)]
    return Shape(slots, inputs, derived, list(dict.fromkeys(names_found)),
                 list(dict.fromkeys(functions)), notes)


def _names_output(node: ast.AST, outputs: set[str]) -> bool:
    return any(isinstance(part, ast.Constant) and isinstance(part.value, str)
               and part.value.rsplit("/", 1)[-1] in outputs for part in ast.walk(node))


def _stub_names(bodies: list[list[ast.stmt]]) -> set[str]:
    """Every qualified function and class name the statement defines."""
    found: set[str] = set()

    def visit(node: ast.stmt, prefix: str) -> None:
        found.add(prefix + node.name)
        for child in node.body:
            if isinstance(child, _DEFS):
                visit(child, f"{prefix}{node.name}.")

    for body in bodies:
        for node in body:
            if isinstance(node, _DEFS):
                visit(node, "")
    return found


# --- the leak rule (design 019 D5; aio-006 reuses `find_leaks` for `cases.yaml`) -----------------

_TOKEN = re.compile(
    r"(?P<number>(?<![\w.])(?:\d[\d_]*(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?(?![A-Za-z_]))"
    r"|(?P<string>(?<!\w)\"[^\"\n]*\"|(?<!\w)'[^'\n]*'(?!\w))"
    r"|(?P<word>\w+)|(?P<op>[^\w\s])")
_DECIMAL = re.compile(r"(?<![\w.])\d*\.\d+(?:[eE][+-]?\d+)?(?![\w])")
_GROUPED = re.compile(r"(?<![\w.])\d{1,3}(?:(?:,|\{,\})\d{3})+(?![\w])")  # 100,000 in prose
_SEPARATOR = "\x1f"
_SCOPED = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp, ast.Lambda)


def _number(text: str | float) -> str:
    return f"#{float(text)!r}"


def _tokens(text: str) -> tuple[str, ...]:
    """A text's tokens: numbers by value, strings by content, so layout and quotes do not matter."""
    found = []
    for match in _TOKEN.finditer(text):
        if match["number"]:
            found.append(_number(match["number"]))
        elif match["string"]:
            found.append(f"'{match['string'][1:-1]}")
        else:
            found.append(match[0])
    return tuple(found)


def _joined(tokens: Iterable[str]) -> str:
    return _SEPARATOR + _SEPARATOR.join(tokens) + _SEPARATOR


def _parsed(text: str) -> ast.Module | None:
    try:
        return ast.parse(text.strip())
    except (SyntaxError, ValueError):
        return None


def _is_reference(node: ast.expr) -> bool:
    """A name, a constant, a signed constant, or a tuple or list of plain names."""
    if isinstance(node, (ast.Name, ast.Constant)):
        return True
    if isinstance(node, ast.UnaryOp):
        return isinstance(node.operand, ast.Constant)
    if isinstance(node, (ast.Tuple, ast.List)):
        return all(isinstance(item, ast.Name) for item in node.elts)
    return False


def _library_names(trees: Iterable[ast.AST]) -> set[str]:
    return {alias.asname or alias.name.split(".")[0] for tree in trees for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names}


def _fragments(tree: ast.AST, library: set[str]) -> Iterator[tuple[ast.AST, str]]:
    """The expressions and simple statements of a tree, as joined tokens.

    Names, literals and a library's own dotted names (`np.linalg.norm`) are not fragments.
    """
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Return)):
            if node.value is None or isinstance(node.value, ast.Constant):
                continue
        elif (not isinstance(node, ast.expr) or _is_reference(node)
              or isinstance(node, (ast.Starred, ast.JoinedStr, ast.FormattedValue, ast.Slice))):
            continue
        root = node
        while isinstance(root, ast.Attribute):
            root = root.value
        if root is not node and isinstance(root, ast.Name) and root.id in library:
            continue
        yield node, _joined(_tokens(ast.unparse(node)))


def _constants(tree: ast.AST) -> Iterator[ast.Constant]:
    """Every literal; of an f-string, the text between its fields but not their format codes."""
    skipped = {id(part) for node in ast.walk(tree) if isinstance(node, ast.FormattedValue)
               and node.format_spec is not None for part in ast.walk(node.format_spec)
               if isinstance(part, ast.Constant)}
    skipped |= {id(part) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
                for part in node.values if isinstance(part, ast.Constant)
                and not re.search(r"\w", str(part.value))}
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and id(node) not in skipped:
            yield node


def _word_stems(node: ast.JoinedStr) -> Iterator[ast.Constant]:
    """The one-word parts of an f-string that a field continues: `layer` in `f"layer{i}"`."""
    for number, part in enumerate(node.values):
        if isinstance(part, ast.Constant) and re.fullmatch(r"\w+", str(part.value)) and (
                len(node.values) > 1) and (number or isinstance(node.values[1], ast.FormattedValue)):
            yield part


def _is_tolerance(value: object) -> bool:
    """A small bound with one significant digit, such as `1e-9` or `0.005`."""
    return (isinstance(value, float) and 0 < value <= 1e-2
            and f"{value:e}".split("e")[0].rstrip("0").endswith("."))


def _tolerances(tree: ast.AST) -> set[int]:
    """The ids of the constants a text uses as a comparison bound, or as `atol`/`rtol`."""
    found: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and all(
                isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
            bounds = [node.left, *node.comparators]
        elif isinstance(node, ast.keyword) and node.arg in ("atol", "rtol"):
            bounds = [node.value]
        else:
            continue
        found |= {id(item) for item in bounds
                  if isinstance(item, ast.Constant) and _is_tolerance(item.value)}
    return found


class Evidence:
    """What one solution holds that its statement does not: the leak rule's reference."""

    def __init__(self, statement: list[Cell], solution: list[Cell],
                 names: Iterable[str] = (), functions: Iterable[str] = ()):
        self.allowed = {part for name in (*names, *functions) for part in name.split(".")}
        self.statement = statement
        self.solution = solution

    @cached_property
    def _shown(self) -> tuple[str, set[str], str]:
        """The statement as tokens, its code's fragments, and its lower-case text."""
        text = "\n".join(cell.source for cell in self.statement)
        trees = [parse_code(source) for source in _code(self.statement)]
        spans = [span.strip("`") for cell in self.statement if cell.kind == "markdown"
                 for span in _SPAN.findall(cell.source)]
        trees += [tree for span in spans if (tree := _parsed(span)) is not None]
        fragments = {tokens for tree in trees for _node, tokens in _fragments(tree, set())}
        return _joined(_tokens(text.replace("`", " "))), fragments, text.lower()

    @cached_property
    def _trees(self) -> list[ast.Module]:
        return [parse_code(source) for source in _code(self.solution)]

    @cached_property
    def library(self) -> set[str]:
        shown = [parse_code(source) for source in _code(self.statement)]
        return _library_names([*self._trees, *shown])

    def _hidden_fragment(self, tokens: str) -> bool:
        shown, fragments, _text = self._shown
        return tokens not in fragments and tokens not in shown

    @cached_property
    def named_functions(self) -> set[str]:
        """The functions the solution defines at top level and the statement names."""
        shown = set(self._shown[0].split(_SEPARATOR))
        return {node.name for tree in self._trees for node in tree.body
                if isinstance(node, _DEFS) and node.name in shown}

    @cached_property
    def changed_in_place(self) -> set[str]:
        """The names whose value a solution-only statement changes: `trace.append(…)`, `a[0] = …`."""
        shown = {ast.dump(node) for source in _code(self.statement) for node in parse_code(source).body}
        found: set[str] = set()
        for top in (node for tree in self._trees for node in tree.body):
            if ast.dump(top) in shown:
                continue
            for node in ast.walk(top):
                if isinstance(node, ast.Assign):
                    changed = [part for part in node.targets if not isinstance(part, ast.Name)]
                elif isinstance(node, ast.AugAssign):
                    changed = [node.target]
                elif (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                      and isinstance(node.value.func, ast.Attribute)):
                    changed = [node.value.func]
                else:
                    continue
                for part in changed:
                    while isinstance(part, (ast.Attribute, ast.Subscript)):
                        part = part.value
                    if isinstance(part, ast.Name):
                        found.add(part.id)
        return found - self.library

    @cached_property
    def fragments(self) -> dict[str, bool]:
        """Solution-only expressions and statements; True when an `assert` holds them."""
        found: dict[str, bool] = {}
        for tree in self._trees:
            for top in ast.walk(tree):
                if not isinstance(top, ast.stmt):
                    continue
                if isinstance(top, ast.Assert):
                    for _node, tokens in _fragments(top.test, self.library):
                        found[tokens] = True
            for _node, tokens in _fragments(tree, self.library):
                found.setdefault(tokens, False)
        return {tokens: asserted for tokens, asserted in found.items()
                if self._hidden_fragment(tokens)}

    @cached_property
    def numbers(self) -> set[str]:
        """Solution-only numbers but 0 and 1: every one in its code, and decimals in its prose."""
        found = {_number(node.value) for tree in self._trees for node in _constants(tree)
                 if isinstance(node.value, (int, float)) and not isinstance(node.value, bool)}
        for cell in self.solution:
            if cell.kind == "markdown":
                found |= {_number(value) for value in _DECIMAL.findall(cell.source)}
        shown = set(self._shown[0].split(_SEPARATOR))
        shown |= {_number(re.sub(r"\D", "", value)) for value in _GROUPED.findall(self._shown[2])}
        return found - shown - {_number(0), _number(1)}

    @cached_property
    def strings(self) -> dict[str, bool]:
        """Solution-only strings, lower case; True when one stands as a value.

        A dictionary key, an index, a keyword argument, an attribute's name or a printed label is often
        an ordinary word (`"loss"`, `reduction="mean"`), and so is the stem of a name that an f-string
        builds (`f"layer{i}"`). These count in code or quotes, but not as a word of prose.
        """
        text = self._shown[2]
        found: dict[str, bool] = {}
        for tree in self._trees:
            labels: set[int] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Dict):
                    labels |= {id(key) for key in node.keys}
                elif isinstance(node, ast.Subscript):
                    labels |= {id(part) for part in ast.walk(node.slice)}
                elif isinstance(node, ast.keyword):
                    labels.add(id(node.value))
                elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id == "print"):
                    labels |= {id(part) for part in node.args}
                elif (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                      and node.func.id in ("getattr", "hasattr", "setattr")):
                    labels |= {id(part) for part in node.args[1:2]}
            labels |= {id(part) for node in ast.walk(tree)
                       if isinstance(node, ast.JoinedStr) and id(node) in labels for part in node.values}
            labels |= {id(part) for node in ast.walk(tree) if isinstance(node, ast.JoinedStr)
                       for part in _word_stems(node)}
            for node in _constants(tree):
                if isinstance(node.value, str) and re.search(r"\w", node.value):
                    value = node.value.strip().lower()
                    found[value] = found.get(value, False) or id(node) not in labels
        return {value: plain for value, plain in found.items() if not _has_text(text, value)}

    @cached_property
    def truths(self) -> set[str]:
        shown = set(self._shown[0].split(_SEPARATOR))
        return {repr(node.value) for tree in self._trees for node in _constants(tree)
                if isinstance(node.value, bool)} - shown

    @cached_property
    def names(self) -> set[str]:
        """Names the solution introduces, and exceptions it raises, that the statement never shows."""
        found: set[str] = set()
        for tree in self._trees:
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                    found.add(node.id)
                elif isinstance(node, _DEFS):
                    found.add(node.name)
                elif isinstance(node, ast.arg):
                    found.add(node.arg)
                elif isinstance(node, ast.Raise) and node.exc is not None:
                    found |= {name for name in _loads(node.exc)
                              if name in dir(builtins) and name.endswith(("Error", "Exception"))}
        return found - set(self._shown[0].split(_SEPARATOR)) - self.allowed


def _has_text(text: str, value: str) -> bool:
    return bool(re.search(rf"(?<!\w){re.escape(value)}(?!\w)", text))


def find_leaks(text: str, evidence: Evidence, *, test: bool = False) -> list[str]:
    """What `text` holds that is in the solution (asserts included) and not in the statement.

    Literals, and normalised statements and expressions. Exempt: 0 and 1; a tolerance used as a
    comparison bound or as `atol`/`rtol`; and the item's bare `names` and `functions`. With `test`
    (a `predicate` or `invariant`), an expression that a solution `assert` holds is also exempt, but
    not its literals. The text may be code, or prose with code in backticks.
    """
    findings: list[str] = []
    whole = _parsed(text)
    prose = whole is None
    pieces = [text] if whole is not None else [span.strip("`") for span in _SPAN.findall(text)]
    trees = [tree for piece in pieces if (tree := _parsed(piece)) is not None]
    outside = "" if whole is not None else _SPAN.sub(
        lambda span: " " if _parsed(span[0].strip("`")) is not None else f" {span[0].strip('`')} ",
        text)

    def leaks(tokens: str) -> bool:
        asserted = evidence.fragments.get(tokens)
        return asserted is not None and not (test and asserted)

    for tree in trees:
        local = {name for node in ast.walk(tree) if isinstance(node, _SCOPED)
                 for item in ast.walk(node)
                 for name in ([item.arg] if isinstance(item, ast.arg) else
                              [item.id] if isinstance(item, ast.Name)
                              and isinstance(item.ctx, ast.Store) else [])}
        inside: set[int] = set()  # the parts of a reported expression are not reported again
        for node, tokens in _fragments(tree, evidence.library):
            if id(node) not in inside and leaks(tokens):
                findings.append(f"expression `{ast.unparse(node)}`")
                inside |= {id(part) for part in ast.walk(node)}
        exempt = _tolerances(tree)
        for node in _constants(tree):
            value = node.value
            if isinstance(value, bool):
                hidden = repr(value) in evidence.truths
            elif isinstance(value, (int, float)):
                hidden = id(node) not in exempt and _number(value) in evidence.numbers
            else:
                hidden = isinstance(value, str) and value.strip().lower() in evidence.strings
            if hidden:
                findings.append(f"literal {value!r}")
        words = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        words -= local | evidence.allowed
        findings += [f"name `{name}`" for name in sorted(words) if name in evidence.names]
        # A one-word text parses as a name, but may be an answer (`diverges`).
        findings += [f"literal {name!r}" for name in sorted(words) if evidence.strings.get(name.lower())]
    if prose:
        tokens = _tokens(outside)
        stream = _joined(tokens)
        reported: list[str] = []
        for fragment in sorted(evidence.fragments, key=len, reverse=True):
            # `train - test` in the solution is not the prose word `train-test`.
            words_only = all(re.fullmatch(r"[^\W\d]\w*|-", part)
                             for part in fragment.strip(_SEPARATOR).split(_SEPARATOR))
            if (fragment in stream and leaks(fragment) and not words_only
                    and not any(fragment in longer for longer in reported)):
                reported.append(fragment)
                findings.append(f"expression `{' '.join(fragment.split(_SEPARATOR)).strip()}`")
        findings += [f"literal {float(token[1:]):.17g}" for token in dict.fromkeys(tokens)
                     if token in evidence.numbers]
        findings += [f"literal {token}" for token in dict.fromkeys(tokens)
                     if token in evidence.truths]
        findings += [f"name `{token}`" for token in dict.fromkeys(tokens)
                     if token in evidence.names and re.search(r"[_\d]", token)]
        quoted = {token[1:].strip().lower() for token in tokens if token.startswith("'")}
        lowered = outside.lower()
        findings += [f"literal {value!r}" for value, plain in sorted(evidence.strings.items())
                     if value in quoted
                     or (plain and len(value) > 2 and _has_text(lowered, value))]
    return list(dict.fromkeys(findings))


# --- the computed table -------------------------------------------------------------------------


@dataclass
class Item:
    id: str
    set_: str
    concepts: list[str]
    statement: str  # book-relative
    solution: str
    row: dict[str, Any]
    evidence: Evidence


@dataclass
class Unit:
    id: str
    folder: str  # book-relative
    concepts: list[str]
    sessions: dict[str, int]
    items: list[Item]


@dataclass
class Audit:
    book: str
    root: Path
    inventory: list[str]
    excluded: list[dict[str, str]]
    units: list[Unit]

    @property
    def items(self) -> dict[str, Item]:
        return {item.id: item for unit in self.units for item in unit.items}


def _fingerprint(root: Path, statement: str, solution: str) -> str:
    records = [notebook_record(root / path, path)["semantic_sha256"]
               for path in (statement, solution)]
    return _sha256(_canonical_json(records))[:16]


def review_digest(row: dict[str, Any]) -> str:
    """A digest of every reviewed field of an item, so that no edit or deletion goes unnoticed."""
    fields = {key: row[key] for key in REVIEWED_ITEM if key in row and key not in ACCEPTANCE}
    return _sha256(_canonical_json(fields))[:16]


def _compute_item(tree: Tree, unit: str, raw: dict[str, Any], shipped: set[str]) -> Item:
    statement, solution = f"{unit}/{raw['path']}", f"{unit}/{raw['solution_path']}"
    cells, solved = read_cells(tree.root / statement), read_cells(tree.root / solution)
    facts = Facts()
    facts.merge(tree.facts(statement))
    facts.merge(tree.facts(solution))
    # The statement may read what the student's own code writes first, as the solution shows.
    facts.files -= tree.facts(solution).written
    facts.missing -= tree.facts(solution).written
    unsupported = sorted(facts.packages - SUPPORTED)
    reasons = [f"launches {name}" for name in sorted(facts.launches)]
    shown = "\n".join(cell.source for cell in cells)
    for name in sorted((facts.files - shipped) | facts.missing):
        # A file only the solution names stays unnamed: this table is public.
        printed = name == _UNNAMED or _names_file(shown, name)
        reasons.append(f"reads {name}, which does not ship" if printed and name != _UNNAMED
                       else f"reads {_UNNAMED}" if printed
                       else "the solution reads a file that does not ship")

    type_, set_ = str(raw.get("type", "")), str(raw.get("set", ""))
    row: dict[str, Any] = {"id": str(raw["id"]),
                           "fingerprint": _fingerprint(tree.root, statement, solution)}
    if type_ in MC_TYPES:
        row["kind"] = "mc"
        if set_ == "A" and mc_key(_code(solved)):
            row["answer"] = True
    elif type_ == "proof":
        row["kind"] = "proof"
    elif unsupported:
        row["kind"] = "package-bound"
    elif reasons:
        row["kind"] = "not-runnable"
    elif not any(cell.kind == "code" for cell in cells):
        row["kind"] = "prose"
    else:
        row["kind"] = "code"
    if unsupported:
        row["unsupported"] = unsupported
    if reasons:
        row["not_runnable"] = list(dict.fromkeys(reasons))
    try:
        found = shape(cells, solved, tree.facts(solution).written)
    except AuditError as exc:
        raise AuditError(f"{raw['id']}: {exc}") from exc
    computed = {
        "packages": sorted(facts.packages),
        "files": sorted(facts.files & shipped),
        "slots": [{"cell": slot.cell, "style": slot.style, **({"name": slot.name} if slot.name else {})}
                  for slot in found.slots],
        "inputs": found.inputs,
        "derived": found.derived,
        "names": found.names,
        "functions": found.functions,
        "notes": found.notes,
    }
    row.update({key: value for key, value in computed.items() if value})
    return Item(row["id"], set_, [str(name) for name in raw.get("concepts") or []], statement,
                solution, row, Evidence(cells, solved, found.names, found.functions))


def compute(root: Path) -> Audit:
    """The computed half of a book's table, from its tracked files alone."""
    tree = Tree(root)
    inventory, excluded = shipping_inventory(tree)
    units = []
    for path in sorted(tree.root.glob("units/*/manifest.yaml")):
        relative = path.relative_to(tree.root).as_posix()
        manifest = _load_yaml(path, relative)
        folder = relative.rsplit("/", 1)[0]
        items = [_compute_item(tree, folder, raw, set(inventory))
                 for raw in manifest.get("practice") or []]
        units.append(Unit(str(manifest["unit"]), folder,
                          [str(name) for name in manifest.get("concepts_taught") or []],
                          dict(manifest.get("concept_sessions") or {}), items))
    return Audit(tree.root.name, tree.root, inventory, excluded, units)


# --- the file -----------------------------------------------------------------------------------


class _Dumper(yaml.SafeDumper):
    def ignore_aliases(self, data: Any) -> bool:
        return True


class _Flow(dict):
    pass


class _FlowList(list):
    pass


_Dumper.add_representer(_Flow, lambda dumper, value: dumper.represent_mapping(
    "tag:yaml.org,2002:map", value.items(), flow_style=True))
_Dumper.add_representer(_FlowList, lambda dumper, value: dumper.represent_sequence(
    "tag:yaml.org,2002:seq", value, flow_style=True))


def _styled(row: dict[str, Any]) -> dict[str, Any]:
    """A row in block style, whose lists and mappings are one-line."""
    def style(value: Any) -> Any:
        if isinstance(value, dict):
            return _Flow(value)
        if isinstance(value, list):
            if any(isinstance(item, dict) for item in value):
                return [style(item) for item in value]
            return _FlowList(value)
        return value

    return {key: style(value) for key, value in row.items()}


def render(table: dict[str, Any]) -> str:
    styled = {**table, "units": [
        {**unit, "concepts": [_styled(row) for row in unit["concepts"]],
         "items": [_styled(row) for row in unit["items"]]} for unit in table["units"]]}
    return HEADER + yaml.dump(styled, Dumper=_Dumper, allow_unicode=True, sort_keys=False, width=110)


class _StrictLoader(yaml.SafeLoader):
    """A loader that refuses a repeated key instead of keeping the last one."""

    def construct_mapping(self, node: yaml.MappingNode, deep: bool = False) -> dict:
        keys = [self.construct_object(key, deep=True) for key, _value in node.value]
        if repeated := [key for key, count in Counter(map(str, keys)).items() if count > 1]:
            raise yaml.YAMLError(f"line {node.start_mark.line + 1}: repeated key {repeated[0]!r}")
        return super().construct_mapping(node, deep)


def save_table(root: Path, table: dict[str, Any]) -> None:
    (root / AUDIT_PATH).parent.mkdir(parents=True, exist_ok=True)
    (root / AUDIT_PATH).write_text(render(table), encoding="utf-8")


def load_table(root: Path) -> dict[str, Any] | None:
    path = root / AUDIT_PATH
    if not path.is_file():
        return None
    try:
        table = yaml.load(path.read_text(encoding="utf-8"), Loader=_StrictLoader)
    except yaml.YAMLError as exc:
        raise AuditError(f"{AUDIT_PATH}: invalid YAML: {exc}") from exc
    if (not isinstance(table, dict) or not isinstance(table.get("units"), list)
            or not all(isinstance(unit, dict) for unit in table["units"])
            or not all(isinstance(row, dict) for unit in table["units"]
                       for key in ("concepts", "items") for row in unit.get(key) or [])):
        raise AuditError(f"{AUDIT_PATH}: expected a mapping with a list of units, each with "
                         "`concepts` and `items` rows")
    return table


def _rows(table: dict[str, Any] | None, key: str, name: str) -> list[tuple[str, str, dict]]:
    """(unit, row id, row) of every concept or item in the file."""
    return [(str(unit.get("unit")), str(row.get(name)), row)
            for unit in (table or {}).get("units", []) for row in unit.get(key) or []]


def merged(audit: Audit, old: dict[str, Any] | None) -> tuple[dict[str, Any], list[str]]:
    """The computed table with the reviewed fields of `old`, and notes on dropped rows."""
    items = {name: row for _unit, name, row in _rows(old, "items", "id")}
    concepts = {name: row for _unit, name, row in _rows(old, "concepts", "concept")}
    table = {"parity_audit_version": VERSION, "book": audit.book,
             "shipping_inventory": audit.inventory, "shipping_excluded": audit.excluded, "units": []}
    for unit in audit.units:
        kept_concepts = [{"concept": name, **{key: value for key, value
                                              in concepts.pop(name, {}).items() if key != "concept"}}
                         for name in unit.concepts]
        kept_items = [{**item.row, **{key: value for key, value in items.pop(item.id, {}).items()
                                      if key not in COMPUTED_ITEM}} for item in unit.items]
        table["units"].append({"unit": unit.id, "concepts": kept_concepts, "items": kept_items})
    notes = [f"dropped {name}: no manifest has it" for name in [*items, *concepts]]
    return table, notes


# --- the check ----------------------------------------------------------------------------------


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def _answer_errors(number: int, answer: object, form: str) -> list[str]:
    if not isinstance(answer, dict):
        return [f"answers[{number}] must be a mapping"]
    label = f"answer {answer.get('what')!r}" if _text(answer.get("what")) else f"answers[{number}]"
    errors = [f"{label}: unknown field {key!r}" for key in answer if key not in ANSWER_KEYS]
    if not _text(answer.get("what")):
        errors.append(f"{label}: `what` is missing")
    place = answer.get("place")
    if place not in PLACES:
        return [*errors, f"{label}: no place (one of {', '.join(PLACES)})"]
    if place == "self" and form != "self":
        errors.append(f"{label}: `place: self` is only for an item whose form is `self`")
    if place == "part" and form == "self":
        errors.append(f"{label}: a `self` item has no scored part")
    if place != "part":
        extra = [key for key in ANSWER_KEYS[2:] if key in answer]
        if extra:
            errors.append(f"{label}: {', '.join(extra)} only belong(s) to a `part`")
        return errors
    observe = answer.get("observe")
    if not _text(observe):
        errors.append(f"{label}: a `part` needs `observe`")
    else:
        try:
            ast.parse(observe.strip(), mode="eval")
        except (SyntaxError, ValueError):
            errors.append(f"{label}: `observe` is not a Python expression")
    if answer.get("under") not in UNDER:
        errors.append(f"{label}: `under` must be {' or '.join(UNDER)}")
    errors += [f"{label}: `{flag}` must be true or absent" for flag in PART_FLAGS
               if flag in answer and answer[flag] is not True]
    errors += [f"{label}: `{key}` must be text" for key in ("strict", "raises")
               if key in answer and not _text(answer[key])]
    return errors


def _forbid_errors(item: Item, value: object) -> list[str]:
    if not isinstance(value, list) or not value:
        return ["`forbid` must be a list of {banned, scope}"]
    errors = []
    for entry in value:
        if not isinstance(entry, dict) or set(entry) != {"banned", "scope"}:
            errors.append("each `forbid` entry needs exactly `banned` and `scope`")
            continue
        banned, scope = entry["banned"], entry["scope"]
        if not isinstance(banned, list) or not banned or not all(
                isinstance(name, str) and (name in CONSTRUCTS or all(
                    part.isidentifier() and not keyword.iskeyword(part)
                    for part in name.split("."))) for name in banned):
            errors.append("`forbid.banned` must list `for`, `while`, `comprehension` or dotted names")
        functions = scope.get("functions") if isinstance(scope, dict) and len(scope) == 1 else None
        if scope != "editor" and not (isinstance(functions, list) and functions
                                      and all(_text(name) for name in functions)):
            errors.append("`forbid.scope` must be `editor` or `{functions: [names]}`")
        elif functions:
            known = {*item.row.get("functions", []), *item.evidence.named_functions}
            errors += [f"`forbid.scope` names {name!r}, which is not a function of the item"
                       for name in functions if name not in known]
    return errors


def _parts(row: dict[str, Any]) -> list[dict[str, Any]]:
    answers = row.get("answers")
    return [answer for answer in (answers if isinstance(answers, list) else [])
            if isinstance(answer, dict) and answer.get("place") == "part"]


def _expression(text: object) -> ast.expr | None:
    if not _text(text):
        return None
    try:
        return ast.parse(text.strip(), mode="eval").body
    except (SyntaxError, ValueError):
        return None


def case_count(row: dict[str, Any]) -> int:
    """Printed parts once, plus substituted parts times `sets`; identical parts count once."""
    distinct = set()
    for part in _parts(row):
        tree = _expression(part.get("observe"))
        distinct.add((ast.dump(tree) if tree else str(part.get("observe")), str(part.get("under"))))
    sets = row["sets"] if _count(row.get("sets")) else 0
    substituted = sum(under == "substituted" for _observe, under in distinct)
    return len(distinct) - substituted + substituted * sets


def _student_names(item: Item) -> set[str]:
    """The names that the student's code binds or changes, or that the statement computes from them."""
    row = item.row
    listed = [*row.get("names", []), *row.get("functions", []), *row.get("derived", []),
              *(slot.get("name", "") for slot in row.get("slots", []))]
    # `X, y` is two names, and `Model.fit` belongs to `Model`.
    bound = {name.split(".")[0] for entry in listed for name in entry.split(", ")} - {""}
    return bound | (item.evidence.changed_in_place & {
        name for entry in row.get("inputs", {}) for name in entry.split(", ")})


def _reads(node: ast.expr) -> set[str]:
    """The names an expression reads, less those its own comprehensions and lambdas bind."""
    local = {part.arg if isinstance(part, ast.arg) else part.id for part in ast.walk(node)
             if isinstance(part, ast.arg)
             or (isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store))}
    return _loads(node) - local


def _part_errors(item: Item, row: dict[str, Any]) -> list[str]:
    parts = _parts(row)
    if not parts:
        return ["no scored part: an item whose answers are all `checklist` lines is `form: self`"]
    known = _student_names(item)
    return [f"answer {part.get('what')!r}: `observe` reads no name that the student's code binds"
            for part in parts if (tree := _expression(part.get("observe"))) is not None
            and not _reads(tree) & known]


def unflagged_parts(row: dict[str, Any]) -> list[str]:
    """The parts whose name an `enumerable` or `checklist` answer also has.

    An `enumerable` part is flagged already, and a `predicate` shows only True. A part's name is each
    of the row's `names` that its `what` holds, else that its `observe` reads.
    """
    known = set(row.get("names", []))

    def words(text: object) -> set[str]:
        return set(_IDENTIFIER.findall(str(text or ""))) & known

    answers = [answer for answer in row.get("answers") or [] if isinstance(answer, dict)]
    found = []
    for part in _parts(row):
        own = words(part.get("what")) or words(part.get("observe"))
        if not part.get("enumerable") and not part.get("predicate") and any(
                own & words(other.get("what")) for other in answers if other is not part
                and (other.get("enumerable") or other.get("place") == "checklist")):
            found.append(str(part.get("what")))
    return list(dict.fromkeys(found))


def only_self_consistent(item: Item, row: dict[str, Any]) -> bool:
    """Whether every part is a predicate that reads nothing but the student's own names.

    A call of the student's function reads the arguments that a case gives it, and given code that the
    solution writes differently is still given.
    """
    functions = {name.split(".")[0] for name in item.row.get("functions", [])}
    # The notes name the given assignments that count as slots, without the placeholders.
    given = {name for note in item.row.get("notes", []) if note.endswith("not an input")
             for name in note.split("`")[1].split(", ")}
    own = (_student_names(item) - functions - given) | item.evidence.library | set(dir(builtins))
    parts = _parts(row)
    return bool(parts) and all(
        part.get("predicate") and (tree := _expression(part.get("observe"))) is not None
        and _reads(tree) <= own for part in parts)


def _form_errors(item: Item, row: dict[str, Any]) -> list[str]:
    form = row["form"]
    errors: list[str] = []
    if form == "self":
        if not _text(row.get("fallback")):
            errors.append("`form: self` needs `fallback: <reason>`")
        errors += [f"a `self` item has no `{key}`" for key in ("vary", "sets", "single_set", "forbid")
                   if key in row]
        return errors
    if "fallback" in row:
        errors.append("`fallback` is only for `form: self`")
    if row.get("answers"):
        errors += _part_errors(item, row)
    if not item.row.get("slots") and not _text(row.get("note")):
        errors.append("no slot was found: `note` must say why the item is still checkable")
    if form == "program" and "single_set" in row:
        if not _text(row["single_set"]):
            errors.append("`single_set` needs a reason")
        errors += [f"`single_set` and `{key}` exclude each other" for key in ("vary", "sets")
                   if key in row]
        errors += [f"answer {part.get('what')!r}: a `single_set` item has only `printed` parts"
                   for part in _parts(row) if part.get("under") == "substituted"]
        return errors
    if not _count(row.get("sets")):
        errors.append("`sets` must be a positive whole number"
                      + (" (or give a `single_set` reason)" if form == "program" else ""))
    if form == "expression":
        errors += [f"an `expression` item has no `{key}`" for key in ("vary", "single_set")
                   if key in row]
    else:
        vary = row.get("vary")
        if not isinstance(vary, list) or not vary:
            errors.append("`vary` must list at least one of the item's inputs")
        else:
            errors += [f"`vary` names {name!r}, which is not an input" for name in vary
                       if name not in item.row.get("inputs", {})]
            errors += [f"`vary` repeats {name!r}" for name, count in Counter(map(str, vary)).items()
                       if count > 1]
    cases = case_count(row)
    if _parts(row) and cases < MINIMUM_CASES:
        errors.append(f"{cases} cases, fewer than {MINIMUM_CASES}"
                      + (", without `single_set`" if form == "program" else ""))
    return errors


def _hidden_set_errors(item: Item, row: dict[str, Any]) -> list[str]:
    """Design 019 D5's rules for Sets B and C, as far as the table can show them."""
    errors = []
    for part in _parts(row):
        label, printed = f"answer {part.get('what')!r}", part.get("under") == "printed"
        if part.get("enumerable") and row.get("form") == "program":
            errors.append(f"{label}: Set {item.set_}: an `enumerable` part cannot be scored in a "
                          "`program` item; make it a `checklist` line")
        elif part.get("enumerable") and printed:
            errors.append(f"{label}: Set {item.set_}: an `enumerable` part cannot be observed "
                          "under the printed data")
        if part.get("scalar") and printed and not part.get("predicate"):
            errors.append(f"{label}: Set {item.set_}: a `scalar` part under the printed data must "
                          "be a `predicate`")
    return errors


def _item_texts(row: dict[str, Any]) -> Iterator[tuple[str, str, bool]]:
    """(field, text, whether it is a test) for every reviewed text of an item."""
    for key in ("fallback", "note", "single_set"):
        if _text(row.get(key)):
            yield key, row[key], False
    for name in row.get("vary") if isinstance(row.get("vary"), list) else []:
        yield "vary", str(name), False
    for answer in row.get("answers") if isinstance(row.get("answers"), list) else []:
        if isinstance(answer, dict):
            test = bool(answer.get("predicate") or answer.get("invariant"))
            for key in ("what", "observe", "strict", "raises"):
                if _text(answer.get(key)):
                    yield f"answers.{key}", answer[key], test and key == "observe"
    for entry in row.get("forbid") if isinstance(row.get("forbid"), list) else []:
        if isinstance(entry, dict):
            scope = entry.get("scope")
            functions = scope.get("functions") if isinstance(scope, dict) else None
            for key, names in (("banned", entry.get("banned")), ("scope", functions)):
                for name in names if isinstance(names, list) else []:
                    yield f"forbid.{key}", str(name), False


def item_errors(item: Item, row: dict[str, Any]) -> list[str]:
    """Everything wrong with an item's reviewed fields, apart from an unfinished acceptance."""
    reviewed = [key for key in REVIEWED_ITEM if key in row]
    errors = [f"unknown field {key!r}" for key in row
              if key not in COMPUTED_ITEM and key not in REVIEWED_ITEM]
    if item.row["kind"] != "code":
        if reviewed:
            errors.append(f"a `{item.row['kind']}` item has no reviewed fields; "
                          f"remove {', '.join(reviewed)}")
        return errors
    if not reviewed:
        return [*errors, f"not reviewed: add `form` and `answers`, then run --accept {item.id}"]
    form = row.get("form")
    if form not in FORMS:
        return [*errors, f"no form (one of {', '.join(FORMS)})"]
    errors += _form_errors(item, row)
    answers = row.get("answers")
    if not isinstance(answers, list) or not answers:
        errors.append("no `answers`: list every answer the statement asks for")
    else:
        for number, answer in enumerate(answers):
            errors += _answer_errors(number, answer, form)
    if "forbid" in row:
        errors += _forbid_errors(item, row["forbid"])
    if item.set_ in ("B", "C"):
        errors += _hidden_set_errors(item, row)
        for key, text, test in _item_texts(row):
            errors += [f"leak in {key}: {found} is in the solution and not in the statement"
                       for found in find_leaks(text, item.evidence, test=test)]
    return list(dict.fromkeys(errors))


def _acceptance_errors(item: Item, row: dict[str, Any]) -> list[str]:
    if item.row["kind"] != "code" or row.get("form") not in FORMS or not row.get("answers"):
        return []
    if any(key not in row for key in ACCEPTANCE):
        return [f"not accepted yet: run --accept {item.id}"]
    errors = []
    if row["reviewed"] != item.row["fingerprint"]:
        errors.append("the notebooks changed after the review: review the item again, "
                      f"then run --accept {item.id}")
    if row["review_digest"] != review_digest(row):
        errors.append("a reviewed field changed after the review was accepted: check that nothing was "
                      f"lost, then run --accept {item.id}")
    return errors


def _opening_heading(source: str) -> str | None:
    """The heading a cell opens with; whole-line HTML comments before it do not count."""
    text = COMMENT_LINE.sub("", source).lstrip()
    found = _headings("\n".join(text.splitlines()[:2]))
    first = text.splitlines()[0].strip() if text else ""
    return found[0][1] if found and found[0][1] in first else None


def _concept_errors(audit: Audit, unit: Unit, name: str, row: dict[str, Any],
                    rows: dict[str, dict[str, Any]]) -> list[str]:
    errors = [f"unknown field {key!r}" for key in row
              if key != "concept" and key not in REVIEWED_CONCEPT]
    required = [key for key in REVIEWED_CONCEPT if key != "shares_cell_with"]
    absent = [key for key in required if not _text(row.get(key))]
    if len(absent) == len(required):
        return [*errors, f"not reviewed: add {', '.join(required)}"]
    if absent:
        return [*errors, f"missing or not text: {', '.join(absent)}"
                + (" (quote a cell id that looks like a number)" if "cell" in absent else "")]

    lesson = ordered_lesson(audit.root / unit.folder)
    notebook = row["notebook"]
    if notebook not in lesson:
        errors.append(f"notebook {notebook!r} is not in the unit's ordered lesson")
    else:
        cells = [cell for cell in read_cells(audit.root / unit.folder / notebook)
                 if cell.id == row["cell"]]
        if len(cells) != 1:
            errors.append(f"cell {row['cell']!r} is {'not unique' if cells else 'missing'} "
                          f"in {notebook}")
        elif _opening_heading(cells[0].source) != row["heading"].lstrip("#").strip():
            errors.append(f"cell {row['cell']!r} does not open with the heading {row['heading']!r}")
        if name in unit.sessions:
            # Session N is the notebook numbered N; an unnumbered count would shift past a bridge (00-).
            prefix = f"lessons/{unit.sessions[name]:02d}-"
            expected = next((path for path in lesson if path.startswith(prefix)), None)
            if notebook != expected:
                errors.append(f"the manifest's concept_sessions puts it in session "
                              f"{unit.sessions[name]} ({expected}), not {notebook}")

    shares = row.get("shares_cell_with", [])
    shares = sorted([shares] if isinstance(shares, str) else shares
                    if isinstance(shares, list) else [])
    same = sorted(other for other, value in rows.items() if other != name
                  and (value.get("notebook"), value.get("cell")) == (notebook, row["cell"]))
    if shares != same:
        errors.append(f"`shares_cell_with` is {shares}, but the concepts recorded at that cell "
                      f"are {same}")

    if row["tryit"] not in TRYITS:
        errors.append(f"`tryit` must be {' or '.join(TRYITS)}")
    kinds = {item.row["kind"] for item in unit.items if name in item.concepts}
    if (row["tryit"] == "program" and "package-bound" in kinds
            and not kinds & {"code", "not-runnable"}):
        errors.append("`tryit: program`, but the unit's only code for it is package-bound")
    if "\n" in row["task"].strip():
        errors.append("`task` must be one line")
    for item in unit.items:
        if item.set_ in ("B", "C"):
            errors += [f"leak in task: {found} is in the solution of {item.id} and not in its "
                       "statement" for found in find_leaks(row["task"], item.evidence)]
    return errors


def audit_errors(audit: Audit, table: dict[str, Any] | None) -> list[str]:
    """Every failure of the committed table; one line for each item or concept not yet reviewed."""
    if table is None:
        return [f"{AUDIT_PATH} is missing: run --write"]
    errors = []
    if table.get("parity_audit_version") != VERSION or table.get("book") != audit.book:
        errors.append(f"the head must say parity_audit_version: {VERSION} and book: {audit.book}")
    if table.get("shipping_inventory") != audit.inventory:
        errors.append("shipping_inventory differs from the tracked data files: run --write")
    if table.get("shipping_excluded") != audit.excluded:
        errors.append("shipping_excluded differs from the tracked data files: run --write")
    errors += [f"unknown top-level key {key!r}" for key in table if key not in TABLE_KEYS]
    errors += [f"unknown key {key!r} in unit {unit.get('unit')}" for unit in table["units"]
               for key in unit if key not in UNIT_KEYS]
    if [unit.get("unit") for unit in table["units"]] != [unit.id for unit in audit.units]:
        errors.append("the units differ from the book's, in this order: run --write")
    listed = table.get("shipping_inventory")
    errors += [f"shipping_inventory lists {path}, which must never ship: {HELD_OUT}"
               for path in dict.fromkeys([*audit.inventory, *(listed if isinstance(listed, list) else [])])
               if regenerates_hidden_set(audit.root, str(path))]
    for key, name, expected in (
            ("items", "id", [(unit.id, item.id) for unit in audit.units for item in unit.items]),
            ("concepts", "concept",
             [(unit.id, concept) for unit in audit.units for concept in unit.concepts])):
        found = Counter((unit, row_name) for unit, row_name, _row in _rows(table, key, name))
        errors += [f"{row_name}: missing from {unit}: run --write" for unit, row_name in expected
                   if not found[unit, row_name]]
        errors += [f"{row_name}: extra row in {unit}: run --write" for unit, row_name in found
                   if (unit, row_name) not in set(expected)]
        errors += [f"{row_name}: {count} rows in {unit}" for (unit, row_name), count in found.items()
                   if count > 1]
    items = {(unit, name): row for unit, name, row in _rows(table, "items", "id")}
    concepts: dict[str, dict[str, dict[str, Any]]] = {}
    for unit_id, name, row in _rows(table, "concepts", "concept"):
        concepts.setdefault(unit_id, {})[name] = row
    for unit in audit.units:
        for name in unit.concepts:
            if row := concepts.get(unit.id, {}).get(name):
                errors += [f"concept {name} ({unit.id}): {error}" for error in
                           _concept_errors(audit, unit, name, row, concepts[unit.id])]
        for item in unit.items:
            row = items.get((unit.id, item.id))
            if row is None:
                continue
            stale = [key for key in COMPUTED_ITEM if row.get(key) != item.row.get(key)]
            if stale:
                errors.append(f"{item.id}: computed fields differ ({', '.join(stale)}): run --write")
            errors += [f"{item.id}: {error}" for error in
                       [*item_errors(item, row), *_acceptance_errors(item, row)]]
    return errors


def summary(audit: Audit) -> str:
    kinds = Counter(item.row["kind"] for item in audit.items.values())
    return (f"{len(audit.items)} items ("
            + ", ".join(f"{count} {kind}" for kind, count in kinds.most_common())
            + f"), {sum(len(unit.concepts) for unit in audit.units)} concepts, "
            f"{len(audit.inventory)} shipped files")


def unflagged_note(table: dict[str, Any] | None) -> list[str]:
    """One INFO line that lists the parts worth a second look; empty when there is none."""
    found = [f"{name} ({', '.join(parts)})" for _unit, name, row in _rows(table, "items", "id")
             if (parts := unflagged_parts(row))]
    text = ("parts without `enumerable` whose name an `enumerable` or `checklist` answer of the item "
            f"also has: {'; '.join(found)}")
    return [text] if found else []


def self_consistent_warning(audit: Audit, table: dict[str, Any] | None) -> list[str]:
    """One WARNING line that lists the items whose tests read only the student's own names."""
    found = [name for _unit, name, row in _rows(table, "items", "id")
             if name in audit.items and only_self_consistent(audit.items[name], row)]
    text = "every part is a predicate over the student's own names, tied to no data: "
    return [text + ", ".join(found)] if found else []


def accept(audit: Audit, table: dict[str, Any] | None, item_id: str) -> list[str]:
    """Record that an item's review is finished; its errors, and no change, when it is not."""
    item = audit.items.get(item_id)
    if item is None:
        return [f"{item_id}: no such item in {audit.book}"]
    row = next((row for _unit, name, row in _rows(table, "items", "id") if name == item_id), None)
    if row is None or any(row.get(key) != item.row.get(key) for key in COMPUTED_ITEM):
        return [f"{item_id}: its computed fields are missing or stale: run --write first"]
    if item.row["kind"] != "code":
        return [f"{item_id}: a `{item.row['kind']}` item needs no review"]
    if errors := item_errors(item, row):
        return [f"{item_id}: {error}" for error in errors]
    row["reviewed"] = item.row["fingerprint"]
    row["review_digest"] = review_digest(row)
    return []


# --- fragments: the reviewed fields of one batch ------------------------------------------------


def _fragment_rows(audit: Audit, paths: Iterable[str | Path]
                   ) -> tuple[dict[str, dict], dict[str, dict], list[str]]:
    """The item rows and concept rows of some fragments, and what makes them unusable."""
    items: dict[str, dict] = {}
    concepts: dict[str, dict] = {}
    errors: list[str] = []
    known_items = audit.items
    known_concepts = {name for unit in audit.units for name in unit.concepts}
    for path in paths:
        try:
            raw = yaml.load(Path(path).read_text(encoding="utf-8"), Loader=_StrictLoader)
        except (OSError, UnicodeError, yaml.YAMLError) as exc:
            errors.append(f"{path}: cannot read fragment: {exc}")
            continue
        if not isinstance(raw, dict) or not raw or not set(raw) <= {"items", "concepts"}:
            errors.append(f"{path}: a fragment has `items` and `concepts`, and nothing else")
            continue
        for section, key, found, known, allowed in (
                ("items", "id", items, set(known_items),
                 set(REVIEWED_ITEM) - set(ACCEPTANCE)),
                ("concepts", "concept", concepts, known_concepts, set(REVIEWED_CONCEPT))):
            rows = raw.get(section) or []
            if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                errors.append(f"{path}: `{section}` must be a list of rows")
                continue
            for row in rows:
                name = row.get(key)
                if not isinstance(name, str) or name not in known:
                    errors.append(f"{path}: unknown {key} {name!r} in `{section}`")
                    continue
                if name in found:
                    errors.append(f"{path}: duplicate {key} {name!r} in `{section}`")
                    continue
                fields = {field: value for field, value in row.items() if field != key}
                found[name] = fields
                if extra := sorted(str(field) for field in set(fields) - allowed):
                    errors.append(f"{path}: {name}: not a reviewed field: {', '.join(extra)}")
                if section == "items" and known_items[name].row["kind"] != "code":
                    errors.append(f"{path}: {name}: a `{known_items[name].row['kind']}` item takes "
                                  "no review")
    return items, concepts, errors


def _overlay(audit: Audit, table: dict[str, Any] | None, items: dict[str, dict],
             concepts: dict[str, dict]) -> dict[str, Any]:
    """The table with a fragment's rows in place of their reviewed fields."""
    result, _notes = merged(audit, table)
    for unit in result["units"]:
        unit["concepts"] = [{"concept": row["concept"], **concepts[row["concept"]]}
                            if row["concept"] in concepts else row for row in unit["concepts"]]
        unit["items"] = [{**audit.items[row["id"]].row, **items[row["id"]]}
                         if row["id"] in items else row for row in unit["items"]]
    return result


def _fragment_errors(audit: Audit, table: dict[str, Any], items: Iterable[str],
                     concepts: Iterable[str]) -> dict[str, list[str]]:
    """The errors of the named rows of an overlaid table, by row."""
    rows = {name: row for _unit, name, row in _rows(table, "items", "id")}
    found = {name: [f"{name}: {error}" for error in item_errors(audit.items[name], rows[name])]
             for name in items}
    wanted = set(concepts)
    for unit, written in zip(audit.units, table["units"], strict=True):
        taught = {row["concept"]: row for row in written["concepts"]}
        for name in unit.concepts:
            if name in wanted:
                found[f"concept {name}"] = [
                    f"concept {name} ({unit.id}): {error}"
                    for error in _concept_errors(audit, unit, name, taught[name], taught)]
    return found


def check_fragment(audit: Audit, table: dict[str, Any] | None, path: str | Path) -> Report:
    """`--check-fragment`: the table's rules for one fragment's rows; writes nothing."""
    items, concepts, errors = _fragment_rows(audit, [path])
    if not errors:
        found = _fragment_errors(audit, _overlay(audit, table, items, concepts), items, concepts)
        errors = [error for rows in found.values() for error in rows]
    return Report(NAME, not errors, errors,
                  notes=[f"{path}: {len(items)} items, {len(concepts)} concepts"])


def import_fragments(audit: Audit, table: dict[str, Any] | None, paths: list[str | Path]
                     ) -> tuple[dict[str, Any] | None, Report]:
    """`--import`: the merged table and the report; no table when any row has an error."""
    items, concepts, errors = _fragment_rows(audit, paths)
    if errors:
        return None, Report(NAME, False, errors, notes=["nothing was imported"])
    result = _overlay(audit, table, items, concepts)
    found = _fragment_errors(audit, result, items, concepts)
    if errors := [error for rows in found.values() for error in rows]:
        # The table is public: a row that leaks, or fails any other rule, is never written to it.
        return None, Report(NAME, False, errors, notes=["nothing was imported"])
    for name in items:
        accept(audit, result, name)
    return result, Report(NAME, True, notes=[
        f"imported and accepted {len(items)} items, imported {len(concepts)} concepts"])


def check_parity_audit(root: str | Path, *, write: bool = False, observe: bool = False,
                       accept_item: str | None = None, fragment: str | Path | None = None,
                       import_files: list[str | Path] | None = None) -> Report:
    """The command: check by default, or one of its options (see the module's docstring)."""
    root = Path(root).resolve()
    try:
        audit = compute(root)
        table = load_table(root)
        if write:
            table, notes = merged(audit, table)
            save_table(root, table)
            return Report(NAME, True, notes=[*notes, f"wrote {AUDIT_PATH}", summary(audit)])
        if fragment is not None:
            return check_fragment(audit, table, fragment)
        if import_files:
            table, report = import_fragments(audit, table, import_files)
            if table is not None:
                save_table(root, table)
            return report
        if accept_item is not None:
            errors = accept(audit, table, accept_item)
            if not errors:
                table, _notes = merged(audit, table)
                save_table(root, table)
            return Report(NAME, not errors, errors, notes=[] if errors else [f"accepted {accept_item}"])
        if observe:
            if errors := audit_errors(audit, table):
                text = (f"--observe needs a table that passes its check: {len(errors)} error(s), "
                        f"such as {errors[0]}")
                return Report(NAME, False, [text])
            path = write_observations(audit, table)
            return Report(NAME, True, notes=[f"wrote the private report {path}"])
        errors = audit_errors(audit, table)
    except (AuditError, InventoryError) as exc:
        return Report(NAME, False, [str(exc)])
    return Report(NAME, not errors, errors, self_consistent_warning(audit, table),
                  notes=[summary(audit), *unflagged_note(table)])


# --- the private run report ---------------------------------------------------------------------

OBSERVE_TIMEOUT = 180
OBSERVE_WORKERS = 2
_SENTINEL = "parity-audit-observation:"
# The report uses what is installed and provisioned; a solution that asks for the network fails.
_OFFLINE = """\
import socket as _parity_socket
def _parity_refuse(*_args, **_kwargs):
    raise OSError("parity-audit --observe never uses the network")
_parity_socket.getaddrinfo = _parity_socket.create_connection = _parity_refuse
"""
_PROBE = '''\
def _parity_describe(value):
    import numpy as np
    kind = type(value)
    found = {"type": f"{kind.__module__}.{kind.__qualname__}"}
    if isinstance(value, (bool, np.bool_)):
        found["true"] = bool(value)
        return found
    if hasattr(value, "shape") and hasattr(value, "dtype"):
        found.update(shape=list(value.shape), dtype=str(value.dtype))
    elif hasattr(value, "shape"):
        found["shape"] = list(value.shape)
    elif isinstance(value, (list, tuple, set, dict, str)):
        found["length"] = len(value)
    try:
        numbers = np.asarray(value, dtype=float).ravel()
    except Exception:
        return found
    finite = numbers[np.isfinite(numbers)]
    found.update(numbers=int(numbers.size), non_integer=int((finite != np.round(finite)).sum()),
                 not_finite=int(numbers.size - finite.size),
                 near_zero=int(((finite != 0) & (abs(finite) < 1e-9)).sum()))
    return found

def _parity_observe(expressions):
    import json
    found = {}
    for expression in expressions:
        try:
            found[expression] = _parity_describe(eval(expression, globals()))
        except Exception as error:
            found[expression] = {"error": type(error).__name__}
    print("%s" + json.dumps(found))

_parity_observe(%r)
'''


def _disposable_copy(root: Path, item: Item, target: Path) -> Path:
    """Copy the item's unit under `target/<book>`; the copy of the solution notebook.

    Files the guard keeps local-only or hidden stay behind.
    """
    unit = Path(*Path(item.solution).parts[:2])
    book = target / root.name

    def ignored(folder: str, names: list[str]) -> set[str]:
        inside = Path(folder).relative_to(root).as_posix()
        return {name for name in names if name in ("__pycache__", ".ipynb_checkpoints")
                or aio_tracked_path_failures([f"{root.name}/{inside}/{name}"], [root.name])}

    shutil.copytree(root / unit, book / unit, ignore=ignored)
    return book / item.solution


def observe_item(root: Path, item: Item, expressions: list[str],
                 timeout: int = OBSERVE_TIMEOUT) -> dict[str, Any]:
    """Run one solution in a disposable copy of its unit; each expression's type and size, no value."""
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError, CellTimeoutError, DeadKernelError

    with tempfile.TemporaryDirectory(prefix="parity-audit-", ignore_cleanup_errors=True) as folder:
        path = _disposable_copy(root, item, Path(folder).resolve())
        notebook = nbformat.read(path, as_version=4)
        notebook.cells.insert(0, nbformat.v4.new_code_cell(_OFFLINE))
        notebook.cells.append(nbformat.v4.new_code_cell(_PROBE % (_SENTINEL, expressions)))
        groups: list[int] = []
        client = NotebookClient(notebook, timeout=timeout, kernel_name="python3",
                                resources={"metadata": {"path": str(path.parent)}})
        # The kernel leads its own process group; the hook runs once it is up.
        client.on_notebook_start = lambda **_: groups.append(client.km.provisioner.pgid)
        environment = {**os.environ, "AIO_BOOK_ROOT": str(Path(folder).resolve() / root.name),
                       "MPLBACKEND": "Agg", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            client.execute(env=environment)
        except CellTimeoutError:
            return {"outcome": f"timeout after {timeout} s"}
        except CellExecutionError as error:
            return {"outcome": f"raised {error.ename}"}
        except DeadKernelError:
            return {"outcome": "the kernel died"}
        finally:
            for group in groups:
                # nbclient stops a live kernel, but not what a dead one left behind.
                if group and group != os.getpgrp():
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(group, signal.SIGKILL)
        text = "".join(output.get("text", "") for output in notebook.cells[-1].outputs)
        return {"outcome": "ran", "observed": json.loads(text.split(_SENTINEL, 1)[1])}


def write_observations(audit: Audit, table: dict[str, Any] | None) -> Path:
    """Run every `code` solution and write the git-ignored report; the public table is not touched."""
    rows = {name: row for _unit, name, row in _rows(table, "items", "id")}
    items = [item for item in audit.items.values() if item.row["kind"] == "code"]

    def run(item: Item) -> dict[str, Any]:
        parts = [part["observe"] for part in _parts(rows.get(item.id, {}))
                 if _text(part.get("observe"))]
        inputs = [name for target in item.row.get("inputs", {}) for name in target.split(", ")]
        wanted = [*item.row.get("names", []), *inputs, *parts]
        return observe_item(audit.root, item, list(dict.fromkeys(wanted)))

    with ThreadPoolExecutor(max_workers=OBSERVE_WORKERS) as pool:
        results = dict(zip([item.id for item in items], pool.map(run, items), strict=True))
    path = audit.root.parent / PRIVATE_DIR / f"{audit.book}.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# PRIVATE: from running the solutions. Never commit or quote this file.\n"
                    + yaml.safe_dump(results, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path
