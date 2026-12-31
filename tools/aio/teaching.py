"""`teaching-check`: the teaching markers of an AI Olympiad book, and where its Try-its stand.

Plan aio-007 Phases A and B; design 019 D7 and D8. The form and the grading of a Try-it are in
`tools/aio/tryits.py`.

    py4kids-tools aio --book aio-ml teaching-check                         check
    py4kids-tools aio --book aio-ml teaching-check --unit F1               one unit
    py4kids-tools aio --book aio-ml teaching-check --write-markers [--unit F1]

**Markers.** The cell that opens a concept's teaching section has the metadata `teaches: [concept, …]`.
The audit table names that cell (`notebook`, `cell`, `shares_cell_with`), and `--write-markers` puts the
markers there: only the metadata of these cells changes, byte for byte. Every id of `concepts_taught` is
marked exactly once, in the table's cell, on a markdown cell whose first non-blank line is a heading.
Concepts that share a cell are listed in the table's order.

**Placement.** The lesson is read in one order: the overview, then `lessons/NN-…`. A Try-it stands

- in the same part as its concept's marker, after it, and before the part's next marker;
- before the first *closing* cell after the marker: one with a heading about pitfalls, exam connections or
  going deeper, or one where an answer region starts (an "Answers" section or a `**Collected answers.**`
  paragraph). A few parts open with an answered warm-up; answers before the marker do not count;
- when concepts share a cell: one straight after the other, in the table's order.

**Ordered closure.** A Try-it calls only what the lesson has called or named in code before it: in an
earlier unit's overview, sessions and review (for `aio-dl` also Book 1's), or above it in the ordered
lesson, a bridge notebook included. Try-its and API cards teach nothing. The starter, the solution and
the Python blocks of the statement are checked; the baseline is that of `api-comments-check`. That a
Try-it needs no untaught *idea* is for a reviewer: the books declare prerequisites for each unit only.

**Names.** A starter binds no name that a later cell of its part reads before assigning it, itself or
through a function or class of the lesson, wherever that is defined. An import
that binds the same name to the same thing as the lesson does is fine.

**Practice.** A program solution may not cover most of a Set B or Set C solution of its unit. Both are
compared as syntax trees whose own names and constants are blanked. Covering 60% or more fails; a shared
piece of some size is a WARNING, for a reviewer to judge.

**Completeness.** With `try-its-complete: true` in `cases.yaml`, or `try_its_complete: true` in
`books.yaml`, every taught concept has a Try-it, and every entry is of the kind (`program` or `answer`)
that the table gives.

With `teaching_markers: true` in `books.yaml` every unit is checked. Without it, only units that hold a
marker or a Try-it are, and a WARNING says that the flag is off.
"""

from __future__ import annotations

import ast
import builtins
import itertools
import json
import re
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from tools.aio import case_program as cp
from tools.aio import parity_audit as audit
from tools.aio import tryits as ti
from tools.aio.audit_curriculum import _headings
from tools.aio.books import unit_id_of
from tools.aio.checks import api_comments as api
from tools.aio.checks.tolerance import _import_aliases
from tools.aio.model import Report
from tools.aio.publish import answer_regions
from tools.books import book_flag

NAME = "teaching-check"
MARKER = "teaches"
MARKERS_FLAG = "teaching_markers"
COMPLETE_FLAG = "try_its_complete"
CLOSING = re.compile(r"\bpitfalls?\b|\bexam[ -]connections?\b|\bgoing deeper\b", re.IGNORECASE)
_PYTHON_FENCE = re.compile(r"^```python[ \t]*\n(.*?)^```", re.DOTALL | re.MULTILINE)
COVERED = 0.6  # the part of a practice solution that a Try-it may not hold
SMALLEST = 6  # nodes of a piece that counts as shared
CORE = 12  # nodes of a core that is worth protecting
LISTED = 16  # nodes of a shared piece that a reviewer sees


# --- the units -----------------------------------------------------------------------------------------


@dataclass
class Unit:
    """One unit's lesson, its rows in the audit table and its Try-its."""

    id: str
    folder: Path
    concepts: list[str]  # `concepts_taught`
    rows: dict[str, dict[str, Any]]
    hidden: list[tuple[str, Path, Path]]  # Set B and C: (id, statement, solution)
    cells: dict[str, list] = field(default_factory=dict)  # part -> cells
    tryits: list[ti.TryIt] = field(default_factory=list)

    @property
    def order(self) -> list[str]:
        """The taught concepts in the table's order."""
        return [*self.rows, *(name for name in self.concepts if name not in self.rows)]


def load_units(book: Path, table: dict[str, Any] | None, only: str | None = None) -> list[Unit]:
    units = []
    for path in sorted(book.glob("units/*/manifest.yaml")):
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        name = str(raw["unit"])
        if only is not None and not (name == only or name.startswith(f"{only}-")):
            continue
        rows = {concept: row for unit, concept, row in audit._rows(table, "concepts", "concept")
                if unit == name}
        hidden = [(str(row["id"]), path.parent / row["path"], path.parent / row["solution_path"])
                  for row in raw.get("practice") or [] if row.get("set") in ("B", "C")]
        units.append(Unit(name, path.parent, [str(item) for item in raw.get("concepts_taught") or []],
                          rows, hidden, ti.unit_cells(path.parent)))
    return units


# --- markers --------------------------------------------------------------------------------------------


def markers(unit: Unit) -> dict[tuple[str, int], list[str]]:
    """(part, cell index) -> the concepts marked there, for each well-formed marker, in reading order."""
    return {(part, index): list(cell.metadata[MARKER]) for part, cells in unit.cells.items()
            for index, cell in enumerate(cells) if _is_marker(cell.metadata.get(MARKER))}


def _is_marker(value: object) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(item, str) for item in value)


def table_markers(unit: Unit) -> dict[tuple[str, str], list[str]]:
    """(part, cell id) -> the concepts that the audit table says are taught there."""
    wanted: dict[tuple[str, str], list[str]] = {}
    for concept, row in unit.rows.items():
        if row.get("notebook") and row.get("cell"):
            wanted.setdefault((str(row["notebook"]), str(row["cell"])), []).append(concept)
    return wanted


def marker_errors(unit: Unit) -> list[str]:
    errors = [f"concept {name} has no row in the audit table" for name in unit.concepts
              if name not in unit.rows]
    places: dict[str, list[tuple[str, str]]] = {}
    for part, cells in unit.cells.items():
        for cell in cells:
            if MARKER not in cell.metadata:
                continue
            where, value = f"{part}: cell {cell.get('id')}", cell.metadata[MARKER]
            if not _is_marker(value):
                errors.append(f"{where}: `{MARKER}` is a list of concept ids")
                continue
            first = next((line for line in cell.source.splitlines() if line.strip()), "")
            if cell.cell_type != "markdown" or not _headings(first):
                errors.append(f"{where}: a marker sits on a markdown cell that opens with a heading")
            if ti.is_tryit_cell(cell):
                errors.append(f"{where}: a Try-it teaches nothing, so it has no marker")
            errors += [f"{where}: it teaches {name}, which is not in the unit's concepts_taught"
                       for name in value if name not in unit.concepts]
            wanted = table_markers(unit).get((part, str(cell.get("id"))), [])
            if sorted(value) == sorted(wanted) and value != wanted:
                errors.append(f"{where}: the concepts are not in the table's order ({', '.join(wanted)})")
            for name in value:
                places.setdefault(name, []).append((part, str(cell.get("id"))))
    for other in sorted(unit.folder.rglob("*.ipynb")):
        relative = other.relative_to(unit.folder).as_posix()
        if relative not in unit.cells and ".ipynb_checkpoints" not in relative and any(
                MARKER in cell.metadata for cell in ti.read_notebook(other).cells):
            errors.append(f"{relative}: a marker outside the ordered lesson")
    for name in unit.concepts:
        found = places.get(name, [])
        row = unit.rows.get(name, {})
        if not found:
            errors.append(f"concept {name} has no marker: run --write-markers")
        elif len(found) > 1:
            errors.append(f"concept {name} is marked {len(found)} times "
                          f"({', '.join(f'{part} {cell}' for part, cell in found)})")
        elif row and found[0] != (row.get("notebook"), row.get("cell")):
            errors.append(f"concept {name} is marked at {found[0][0]} {found[0][1]}, but the audit table "
                          f"says {row.get('notebook')} {row.get('cell')}")
    return errors


def write_markers(unit: Unit) -> list[str]:
    """Make the markers of a unit's lesson those of the audit table; the parts that changed."""
    wanted, changed = table_markers(unit), []
    for part, cells in unit.cells.items():
        new = {str(cell.get("id")): wanted.get((part, str(cell.get("id")))) for cell in cells}
        missing = [cell for name, cell in wanted if name == part and cell not in new]
        if missing:
            raise audit.AuditError(f"{unit.id}/{part}: the audit table names the cell {missing[0]}, "
                                   "which is not there")
        path = unit.folder / part
        before = path.read_bytes().decode("utf-8")
        after = with_markers(before, new)
        if after != before:
            path.write_bytes(after.encode("utf-8"))
            changed.append(part)
    return changed


def with_markers(text: str, wanted: dict[str, list[str] | None]) -> str:
    """A notebook file's text with the `teaches` metadata of its cells replaced and all else kept."""
    decode = json.JSONDecoder().raw_decode
    for start, stop in reversed(list(_elements(text, _member(text, _skip(text, 0), "cells")[0]))):
        cell = decode(text, start)[0]
        metadata = dict(cell.get("metadata", {}))
        value = wanted.get(str(cell.get("id")))
        if metadata.get(MARKER) == value:
            continue
        metadata.pop(MARKER, None)
        if value:
            metadata[MARKER] = value
        at, end = _member(text, start, "metadata")
        text = text[:at] + _written(metadata, text, at, "\n" in text[start:stop]) + text[end:]
    return text


def _written(value: dict, text: str, at: int, lined: bool) -> str:
    """A mapping as JSON in the style of the file, at the depth of the line that holds it."""
    if not value or not lined:
        return json.dumps(value, ensure_ascii=False)
    line = text[text.rfind("\n", 0, at) + 1:at]
    margin = line[:len(line) - len(line.lstrip(" "))]
    # A cell's members are three levels deep in a notebook.
    unit = max(1, len(margin) // 3)
    ascii_only = "\\u" in text
    return json.dumps(value, ensure_ascii=ascii_only, indent=unit).replace("\n", "\n" + margin)


def _skip(text: str, at: int) -> int:
    while text[at] in " \t\r\n,:":
        at += 1
    return at


def _member(text: str, at: int, name: str) -> tuple[int, int]:
    """Where the value of a member stands in the JSON object at `at`."""
    decode = json.JSONDecoder().raw_decode
    at = _skip(text, at + 1)
    while text[at] != "}":
        key, at = decode(text, at)
        start = _skip(text, at)
        _value, at = decode(text, start)
        if key == name:
            return start, at
        at = _skip(text, at)
    raise audit.AuditError(f"the notebook has no `{name}`")


def _elements(text: str, at: int) -> Iterator[tuple[int, int]]:
    decode = json.JSONDecoder().raw_decode
    at = _skip(text, at + 1)
    while text[at] != "]":
        _value, stop = decode(text, at)
        yield at, stop
        at = _skip(text, stop)


# --- placement --------------------------------------------------------------------------------------------


def closing_cell(cells: list, start: int) -> int:
    """The first cell after `start` that closes the teaching: pitfalls, exam notes or answers."""
    plain = [{"cell_type": cell.cell_type, "source": cell.source} for cell in cells]
    answers = [region.start[0] for region in answer_regions(plain) if region.start[0] > start]
    own = ti.tryit_indices(cells)
    closing = [index for index, cell in enumerate(cells) if index > start and index not in own
               and cell.cell_type == "markdown" and any(CLOSING.search(title) for _level, title in _headings(cell.source))]
    return min([*answers, *closing, len(cells)])


def window(unit: Unit, part: str, marker: int) -> tuple[int, int]:
    """The gaps where a Try-it of a marker may be inserted: before cell `first`, up to before `last`."""
    following = [index for (other, index) in markers(unit) if other == part and index > marker]
    return marker + 1, min([*following, closing_cell(unit.cells[part], marker)])


def placement_errors(unit: Unit) -> list[str]:
    errors = []
    marked = {name: place for place, names in markers(unit).items() for name in names}
    for tryit in unit.tryits:
        name = tryit.concept
        if name is None:
            continue
        where = f"Try-it {tryit.id} ({name})"
        if name not in unit.concepts:
            errors.append(f"{where}: the unit does not teach this concept")
            continue
        if name not in marked:
            continue  # `marker_errors` says so
        part, index = marked[name]
        if tryit.part != part:
            errors.append(f"{where}: it stands in {tryit.part}, but the concept is taught in {part}")
            continue
        first, last = window(unit, part, index)
        if tryit.index < first:
            errors.append(f"{where}: it stands before the concept's marker")
        elif tryit.index > last:
            stop = unit.cells[part][last]
            why = "the next marker" if MARKER in stop.metadata else "the closing part of the lesson"
            errors.append(f"{where}: it stands after {why}, cell {stop.get('id')}")
    for (part, index), names in markers(unit).items():
        here = [tryit for tryit in unit.tryits if tryit.part == part and tryit.concept in names]
        ranks = [unit.order.index(tryit.concept) for tryit in here]
        if ranks != sorted(ranks):
            errors.append(f"{part}: the Try-its of cell {unit.cells[part][index].get('id')} are not in the "
                          f"table's order ({', '.join(names)})")
        elif len(set(ranks)) > 1:
            errors += [f"{part}: Try-its {one.id} and {two.id} belong to one cell, so nothing may stand "
                       "between them" for one, two in itertools.pairwise(here)
                       if two.index != one.last + 1]
    return errors


# --- ordered closure ----------------------------------------------------------------------------------------


@dataclass
class _Taught:
    """The library calls that some cells show: called in code, or named in a code span."""

    calls: set[str] = field(default_factory=set)
    spans: list[str] = field(default_factory=list)

    def add(self, other: _Taught) -> None:
        self.calls |= other.calls
        self.spans += other.spans

    def has(self, callee: str, written: str) -> bool:
        return bool({callee, written} & self.calls) or api.spans_name(self.spans, callee, written)


class TeachingIndex:
    """What library calls the ordered lesson has taught before a given cell."""

    def __init__(self, book: Path) -> None:
        self.book = book.resolve()
        repo, books, selected = api._scan_plan(self.book)
        self.scanner = api._Scanner(api.load_config(), [], repo,
                                    api._local_modules([path for _name, path in books]))
        self.sequence = [(name == selected, ref) for name, path in books
                         for ref in api.book_sequence(path, name, repo, name == selected)
                         if ref.kind in api.LESSON_KINDS]
        self.whole: dict[Path, _Taught] = {}

    def calls(self, sources: Iterable[str]) -> list[tuple[str, str]]:
        """(callee, written form) of each library call of some code cells, read in order."""
        trees = [cp.parse_code(source) for source in sources]
        defined = self.scanner.definitions(trees)
        aliases: dict[str, str] = {}
        kinds: dict[str, str] = {}
        found = []
        for tree in trees:
            aliases.update(_import_aliases(tree, self.scanner.config.module_aliases, passthrough=True))
            found += [(callee, written) for _node, callee, written in
                      self.scanner.library_calls(tree, aliases, kinds, defined)]
        return found

    def taught(self, cells: list, stop: int | None = None) -> _Taught:
        """What the teaching cells before `stop` show; Try-its and API cards teach nothing."""
        skipped = ti.tryit_indices(cells)
        kept = [cell for index, cell in enumerate(cells[:stop]) if index not in skipped
                and not cell.source.lstrip().startswith(api.CARD_MARKER)]
        calls = self.calls(cell.source for cell in kept if cell.cell_type == "code")
        return _Taught({name for pair in calls for name in pair},
                       [span for cell in kept if cell.cell_type == "markdown"
                        for span in api.markdown_code_spans(cell.source)])

    def before(self, unit: Unit) -> _Taught:
        """What the units before this one taught."""
        found = _Taught()
        for selected, ref in self.sequence:
            if selected and ref.unit == unit_id_of(unit.folder.name):
                break
            if ref.path not in self.whole:
                self.whole[ref.path] = self.taught(ti.read_notebook(ref.path).cells)
            found.add(self.whole[ref.path])
        return found


def closure_errors(unit: Unit, index: TeachingIndex) -> list[str]:
    if not unit.tryits:
        return []
    errors = []
    earlier = index.before(unit)
    for part, cells in unit.cells.items():
        for tryit in (item for item in unit.tryits if item.part == part):
            known = index.taught(cells, tryit.index)
            known.add(earlier)
            for what, source in _task_sources(tryit):
                try:
                    calls = index.calls([source])
                except cp.CaseError:
                    continue  # cases-check says that it does not parse; a statement may show a fragment
                missing = dict.fromkeys(written for callee, written in calls if not known.has(callee, written))
                errors += [f"Try-it {tryit.id}: its {what} calls `{name}`, which the lesson has not shown "
                           "before it" for name in missing]
        earlier.add(index.taught(cells))
    return errors


def _task_sources(tryit: ti.TryIt) -> Iterator[tuple[str, str]]:
    """The code a student meets or must write; a verify cell is neither."""
    for block in _PYTHON_FENCE.findall(tryit.statement.source):
        yield "statement", block
    if tryit.starter is not None:
        yield "starter", tryit.starter.source
        if tryit.solution is not None:
            yield "solution", tryit.solution.source


# --- the lesson's names ---------------------------------------------------------------------------------------


def _imported(node: ast.stmt) -> dict[str, str]:
    """name -> what an import statement binds it to."""
    if isinstance(node, ast.Import):
        return {alias.asname or alias.name.split(".")[0]: alias.name if alias.asname else
                alias.name.split(".")[0] for alias in node.names}
    if isinstance(node, ast.ImportFrom):
        return {alias.asname or alias.name: f"{'.' * node.level}{node.module or ''}.{alias.name}"
                for alias in node.names}
    return {}


def name_errors(unit: Unit) -> list[str]:
    """A starter may not change what a later cell of the lesson reads."""
    errors = []
    for tryit in unit.tryits:
        if tryit.starter is None:
            continue
        cells = unit.cells[tryit.part]
        skipped = ti.lesson_starters(cells)
        try:
            starter = cp.parse_code(tryit.starter.source).body
            lesson = [(index, node) for index, cell in enumerate(cells) if cell.cell_type == "code"
                      and index not in skipped for node in cp.parse_code(cell.source).body]
        except cp.CaseError:
            continue
        brought = {name: what for node in starter for name, what in _imported(node).items()}
        shared = {(name, what) for _index, node in lesson for name, what in _imported(node).items()}
        bound = {name for node in starter for name in cp.bindings(node)} - {
            name for name, what in brought.items() if (name, what) in shared}
        classes = {node.name for _index, node in lesson if isinstance(node, ast.ClassDef)}
        assigned: set[str] = set()
        behind: dict[str, set[str]] = {}  # a function, a class or its instance -> the globals its code reads
        for index, node in lesson:
            # A statement reads before it binds; `x += 1` also reads.
            reads = set(cp.free_names(node))
            own = isinstance(node, cp.DEFINITIONS)
            pending = list(reads)
            while pending:  # what the functions it uses read, and the functions that those use
                more = behind.get(pending.pop(), set()) - reads
                reads |= more
                pending += more
            made = {name for name in reads if name in classes and name in behind}
            for name in cp.bindings(node):
                behind.pop(name, None)
                if own or made:
                    behind[name] = set(reads) if own else set().union(*(behind.get(one, set()) for one in made))
            if index < tryit.index:
                continue
            if isinstance(node, ast.AugAssign) and isinstance(node.target, ast.Name):
                reads.add(node.target.id)
            for name in sorted(reads & bound - assigned):
                errors.append(f"Try-it {tryit.id}: its starter binds `{name}`, which the lesson's cell "
                              f"{cells[index].get('id')} reads later; use another name")
                assigned.add(name)
            assigned |= set(cp.bindings(node))
    return errors


# --- practice solutions ------------------------------------------------------------------------------------------


class _Blank(ast.NodeTransformer):
    """Blanks a program's own names and all constants, so that only the shape of its code is left."""

    def __init__(self, own: set[str]) -> None:
        self.own = own

    def visit_Name(self, node: ast.Name) -> ast.AST:
        return ast.Name("_" if node.id in self.own else node.id, ast.Load())

    def visit_arg(self, node: ast.arg) -> ast.AST:
        return ast.arg("_", None)

    def visit_Constant(self, node: ast.Constant) -> ast.AST:
        return ast.Constant(None if node.value is None else type(node.value).__name__)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.AST:
        node.name, node.returns = "_", None
        if ast.get_docstring(node) is not None and len(node.body) > 1:
            node.body = node.body[1:]
        return self.generic_visit(node)


def _shape(source: str, library: set[str]) -> ast.Module:
    """A program without its imports, its own names and the statement's all blanked."""
    tree = cp.parse_code(source)
    named = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    tree.body = [node for node in tree.body if not _imported(node)]
    return _Blank(named - library - set(dir(builtins))).visit(tree)


def _size(node: ast.AST) -> int:
    return sum(not isinstance(part, (ast.expr_context, ast.operator, ast.cmpop, ast.unaryop, ast.boolop))
               for part in ast.walk(node))


def _pieces(tree: ast.AST) -> set[str]:
    return {ast.dump(node) for node in ast.walk(tree)
            if isinstance(node, (ast.stmt, ast.expr)) and _size(node) >= SMALLEST}


def shared_code(tryit: str, practice: str, library: set[str]) -> tuple[float, int, list[str]]:
    """(the part of `practice` that `tryit` holds, its size in nodes, the shared pieces worth a look).

    `library` are the names that imports bind: only these keep their meaning.
    """
    pieces, tree = _pieces(_shape(tryit, library)), _shape(practice, library)
    original = cp.parse_code(practice)
    original.body = [node for node in original.body if not _imported(node)]
    total = sum(map(_size, tree.body))
    covered, listed = 0, []

    def visit(node: ast.AST, real: ast.AST) -> None:
        nonlocal covered
        if isinstance(node, (ast.stmt, ast.expr)) and (size := _size(node)) >= SMALLEST and (
                ast.dump(node) in pieces):
            covered += size
            if size >= LISTED:
                listed.append(ast.unparse(real).split("\n")[0])
            return
        for one, two in zip(ast.iter_child_nodes(node), ast.iter_child_nodes(real), strict=False):
            visit(one, two)

    for one, two in zip(tree.body, original.body, strict=True):
        visit(one, two)
    return (covered / total if total else 0.0), total, listed


def practice_findings(unit: Unit) -> tuple[list[str], list[str]]:
    """Errors and warnings of the comparison with the unit's Set B and C solutions."""
    errors: list[str] = []
    warnings: list[str] = []
    programs = [tryit for tryit in unit.tryits if tryit.starter is not None and tryit.solution is not None]
    if not programs:
        return errors, warnings
    hidden = []
    for name, statement, solution in unit.hidden:
        try:
            given, solved = (audit._code(audit.read_cells(path)) for path in (statement, solution))
            hidden.append((name, cp.reference_editor(cp.split_statement(given, solved).given, solved),
                           audit._library_names(map(cp.parse_code, solved))))
        except (cp.CaseError, audit.AuditError) as exc:
            errors.append(f"{name}: cannot compare its solution: {exc}")
    for tryit in programs:
        try:
            mine = cp.reference_editor(ti.split(tryit).given, [tryit.solution.source])
        except cp.CaseError:
            continue
        library = audit._library_names([cp.parse_code(tryit.solution.source)])
        for name, theirs, their_library in hidden:
            part, size, listed = shared_code(mine, theirs, library | their_library)
            if part >= COVERED and size >= CORE:
                errors.append(f"Try-it {tryit.id}: its solution holds {part:.0%} of the solution of {name}")
            elif listed:
                warnings.append(f"Try-it {tryit.id}: its solution has code of the solution of {name}: "
                                f"{'; '.join(listed)}")
    return errors, warnings


# --- completeness and the report -------------------------------------------------------------------------------------


def kind_errors(unit: Unit, complete: bool) -> list[str]:
    errors = []
    have = set()
    for tryit in unit.tryits:
        row = unit.rows.get(tryit.concept or "")
        if tryit.entry is None or row is None:
            continue
        kind = ti.SHORT if "check" in tryit.entry else ti.PROGRAM
        if kind != row.get("tryit"):
            errors.append(f"Try-it {tryit.id} ({tryit.concept}) is of the kind {kind}, but the audit table "
                          f"says {row.get('tryit')}")
        elif tryit.kind == kind and tryit.solution is not None:
            have.add(tryit.concept)
    if complete:
        errors += [f"the unit's Try-its are complete, but {name} has none of the audited kind"
                   for name in unit.concepts if name not in have]
    return errors


def check_unit(unit: Unit, index: TeachingIndex, complete: bool) -> tuple[list[str], list[str]]:
    unit.tryits, errors = ti.unit_tryits(unit.folder)
    errors += marker_errors(unit) + placement_errors(unit) + closure_errors(unit, index)
    errors += name_errors(unit) + kind_errors(unit, complete or ti.is_complete(unit.folder))
    more, warnings = practice_findings(unit)
    return errors + more, warnings


def check_teaching(root: str | Path, *, unit: str | None = None, write: bool = False) -> Report:
    """`teaching-check`: every rule of the module's docstring; or `--write-markers`."""
    book = Path(root).resolve()
    report = Report(NAME, ok=True)
    try:
        table = audit.load_table(book)
        if table is None:
            raise audit.AuditError(f"{audit.AUDIT_PATH} is missing")
        units = load_units(book, table, unit)
        if not units:
            raise audit.AuditError(f"no unit {unit}")
        if write:
            for item in units:
                report.notes += [f"wrote {item.folder.name}/{part}" for part in write_markers(item)]
            report.notes = report.notes or ["the markers already agree with the audit table"]
            return report
        flag = book_flag(book.parent, book.name, MARKERS_FLAG)
        complete = book_flag(book.parent, book.name, COMPLETE_FLAG)
        chosen = [item for item in units if flag or unit is not None or _in_use(item)]
        index = TeachingIndex(book)
        for item in chosen:
            errors, warnings = check_unit(item, index, complete)
            report.errors += [f"{item.id}: {error}" for error in errors]
            report.warnings += [f"{item.id}: {warning}" for warning in warnings]
    except (audit.AuditError, cp.CaseError, OSError, yaml.YAMLError) as exc:
        report.errors.append(str(exc))
        report.ok = False
        return report
    if chosen and not flag:
        report.warnings.append(f"the book has markers or Try-its, but no `{MARKERS_FLAG}: true` in books.yaml")
    count = sum(len(item.tryits) for item in chosen)
    report.notes.append(f"{len(chosen)} units checked: {sum(len(markers(item)) for item in chosen)} marked "
                        f"cells, {count} Try-its")
    report.ok = not report.errors
    return report


def _in_use(unit: Unit) -> bool:
    """Whether a unit holds anything of this plan."""
    return ((unit.folder / ti.LESSON_SOLUTIONS).is_file() or bool(ti.read_entries(unit.folder))
            or ti.is_complete(unit.folder) or any(
                MARKER in cell.metadata or ti.is_tryit_cell(cell)
                for cells in unit.cells.values() for cell in cells))
