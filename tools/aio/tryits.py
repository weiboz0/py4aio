"""In-class Try-its of the AI Olympiad books: their form, their entries, and how they are checked.

Plan aio-007 Phase B; design 019 D7 and D8. A Try-it is a short exercise right after a concept is taught.
Where it may stand and what it may use is `tools/aio/teaching.py` (`teaching-check`). This module reads
the notebooks and `cases.yaml`, and gives `cases-check` the program Try-its to run.

The three places
================

**The lesson part** (`lesson.ipynb` or `lessons/NN-….ipynb`): a markdown cell tagged `try-it`, whose
first line is `#### Try it: <title>`. The next cell is one of

- the **starter**, a code cell, for a *program* Try-it. The cell after it may not be code;
- the markdown cell `**Your answer:** _(write your answer here)_`, exactly, for a *short answer*.

The Try-it's id is the id of its `try-it` cell.

**`lesson-solutions.ipynb`** beside `lesson.ipynb`: the unit's standard header, then for each Try-it, in
the lesson's order, a markdown cell with the same heading and the metadata `tryit: <id>`, and one code
cell. For a program it is the whole solution program, with its asserts. For a short answer the markdown
cell holds the worked reasoning and one line ``**Answer:** `…` ``, and the code cell is tagged `verify`.
The notebook stores no outputs. No bundle, page or student edition may hold anything of it.

**`cases.yaml`**, under `try-its:`, one entry for each id:

    try-its-complete: true        # every taught concept has a Try-it of the audited kind
    try-its:
      4f1c2a9b:                   # a program: the whole grading contract stands here
        concept: broadcasting
        minutes: 4
        form: program
        answers:
        - {what: centred, place: part, observe: centred, under: substituted}
        - {what: spread, place: part, observe: spread, under: substituted}
        sets:
        - {table: 'np.array([[1.0, 5.0], [3.0, 9.0]])'}
        - ...
        rounding: {decimals: 4}
      77d0be12:                   # a short answer
        concept: attention-mask
        minutes: 3
        check: answer
        answer_format: {case: insensitive, hint: 'A shape, written (a, b)'}

- `minutes`: three to six. They are supplementary: no schedule counts them.
- A **program** entry has `form`, `answers` and, when they apply, `forbid`, `note` and `single_set`, as an
  item's row of the audit table has them (`parity_audit.py`); and `sets`, `rounding`, `setup`, `require`
  and `unreachable`, as an item's entry in `cases.yaml` has them (`cases.py`). Two fields of the audit
  row are read from `sets`: how many there are, and `vary`, the names of the first. Every answer is a
  `part`: a Try-it is right or wrong, with nothing to tick. The same code checks both. In `unreachable`
  the solution's code cell is number 1. Its wrong answers stand in the unit's `mistakes` file, and
  solutions by other hands in its `independent` file, under the Try-it's id.
  What a program entry holds ships with the page, and its solution never does, so an `observe` or a set may
  hold nothing that is in the solution and not in the statement, as for a Set B item; and an `observe` may
  not compare with a literal that the statement does not show, since that literal is the answer. `discloses` is a
  mapping from such a finding, as `cases-check` words it, to the reason why it gives nothing away.
- A **short answer** has `check: answer` and `answer_format`: `case` (`sensitive` or `insensitive`) and a
  `hint` that gives the form and not the answer. The question has one accepted form; the site also takes a
  tuple without its spaces (`site_format`). Neither the hint nor the title may hold the answer. The statement
  may, as honest data (`7` among the numbers), when `discloses` has the reason under `the statement holds
  the answer`.

The rules here
==============

- **Program:** numpy, pandas, scipy, scikit-learn and matplotlib at most; it reads and writes no file and
  starts no process, so it runs the same on the page, in class and in the checks. Starter and solution
  each bring their own imports and data, so each reads only names that it binds. The student writes at
  most ten lines. The starter runs clean by itself and does not pass its own cases.
- **Short answer:** a number, a truth value, a tuple or list of these, or one code token such as
  `kde=True`; never a word in plain letters. A tuple is written `(a, b)`. The hint of an answer with a
  decimal point says how to round.
- **Verify cell:** one top-level `assert <computed> == "<answer>"` (or `str(…) == …`). The computed side,
  with every line it depends on, must calculate something and may not hold the answer itself. `x + 0`
  and `x * 1` calculate nothing. The check knows these forms only: a cell that hides its answer in other
  arithmetic (`6 + 1`) passes, so a reviewer reads that each one computes from the question's own data.

    python -m tools.aio.tryits run-lesson <notebook>    run a lesson as ci-local.sh does: without its
                                                        starters, and then each starter alone
"""

from __future__ import annotations

import argparse
import ast
import builtins
import os
import re
import sys
from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

import nbformat
import yaml

from tools.aio import case_program as cp
from tools.aio import parity_audit as audit
from tools.tryits import (
    HEADING,
    HEADING_START,
    LESSON_SOLUTIONS,
    TRYIT_TAG,
    is_tryit_cell,
    solution_groups,
)

if TYPE_CHECKING:
    from tools.aio.cases import Task, UnitCases

ANSWER_STARTER = "**Your answer:** _(write your answer here)_"
ANSWER_LINE = re.compile(r"^\*\*Answer:\*\*")
ANSWER = re.compile(r"\*\*Answer:\*\* `([^`\n]+)`[ \t]*")
VERIFY_TAG = "verify"
SKIPPED_TAGS = ("no-exec", "error-demo", "raises-exception", "skip-execution")
MINUTES = (3, 6)
STUDENT_LINES = 10
PROGRAM, SHORT = "program", "answer"  # the audit table's `tryit`
COMMON_KEYS = {"concept", "minutes"}
ANSWER_KEYS = COMMON_KEYS | {"check", "answer_format", "discloses"}
CONTRACT_KEYS = ("form", "answers", "forbid", "note", "single_set")  # as in an audit row
CASE_KEYS = ("sets", "rounding", "setup", "require", "unreachable")  # as in an item's cases
PROGRAM_KEYS = COMMON_KEYS | {*CONTRACT_KEYS, *CASE_KEYS, "discloses"}
# The labels of the header that every aio-dl notebook opens with.
STATEMENT_HOLDS = "the statement holds the answer"
HEADER_LABELS = ("**Program layer:**", "**Compute:**", "**Remediation")


# --- the notebooks ---------------------------------------------------------------------------------


@dataclass
class TryIt:
    """One Try-it, with whatever its three places hold of it."""

    id: str
    title: str
    folder: Path
    part: str  # the lesson notebook, relative to the unit's folder
    index: int  # the `try-it` cell in its part
    statement: nbformat.NotebookNode
    starter: nbformat.NotebookNode | None = None  # the code cell of a program
    answer_cell: nbformat.NotebookNode | None = None  # the "Your answer" cell of a short answer
    heading: nbformat.NotebookNode | None = None  # its cells in lesson-solutions.ipynb
    solution: nbformat.NotebookNode | None = None
    entry: dict[str, Any] | None = None

    @property
    def kind(self) -> str | None:
        return PROGRAM if self.starter is not None else SHORT if self.answer_cell is not None else None

    @property
    def concept(self) -> str | None:
        concept = (self.entry or {}).get("concept")
        return concept if isinstance(concept, str) else None

    @property
    def body(self) -> str:
        """The statement below its heading."""
        return self.statement.source.partition("\n")[2].strip()

    @property
    def last(self) -> int:
        """The index of its last cell in the part."""
        return self.index + (self.kind is not None)


def read_notebook(path: Path) -> nbformat.NotebookNode:
    try:
        return nbformat.reads(path.read_text(encoding="utf-8"), as_version=4)
    except (OSError, ValueError) as exc:
        raise audit.AuditError(f"{path}: cannot read notebook: {exc}") from exc


def _tags(cell: nbformat.NotebookNode) -> list[str]:
    return list(cell.metadata.get("tags", []))


def lesson_tryits(cells: list, folder: Path, part: str) -> tuple[list[TryIt], list[str]]:
    """The Try-its of one lesson part, in order, and what is wrong with their form."""
    found: list[TryIt] = []
    errors: list[str] = []
    for index, cell in enumerate(cells):
        first = cell.source.partition("\n")[0]
        where = f"{part}: cell {cell.get('id')}"
        if not is_tryit_cell(cell):
            if cell.cell_type == "markdown" and HEADING_START.match(cell.source.lstrip()):
                errors.append(f"{where}: a `#### Try it:` heading without the `{TRYIT_TAG}` tag")
            continue
        if cell.cell_type != "markdown":
            errors.append(f"{where}: the `{TRYIT_TAG}` tag belongs on a markdown cell")
            continue
        match = HEADING.fullmatch(first)
        if match is None:
            errors.append(f"{where}: a Try-it begins `#### Try it: <title>` on its first line")
        tryit = TryIt(str(cell.get("id")), match[1] if match else first, folder, part, index, cell)
        found.append(tryit)
        if not tryit.body:
            errors.append(f"{where}: the Try-it has no text")
        following = cells[index + 1] if index + 1 < len(cells) else None
        if following is not None and following.cell_type == "code":
            tryit.starter = following
            if index + 2 < len(cells) and cells[index + 2].cell_type == "code":
                errors.append(f"{where}: more than one code cell follows; a Try-it has one starter")
        elif following is not None and following.source.strip() == ANSWER_STARTER:
            tryit.answer_cell = following
        else:
            errors.append(f"{where}: the next cell is neither a starter code cell nor `{ANSWER_STARTER}`")
    return found, errors


def unit_cells(folder: Path) -> dict[str, list]:
    """The cells of each part of the ordered lesson that is there."""
    return {part: read_notebook(folder / part).cells for part in audit.ordered_lesson(folder)
            if (folder / part).is_file()}


def lesson_starters(cells: list) -> set[int]:
    """The indices of the starter cells of a lesson part."""
    return {tryit.last for tryit in lesson_tryits(cells, Path(), "")[0] if tryit.starter is not None}


def tryit_indices(cells: Iterable) -> set[int]:
    """The indices of every cell that belongs to a Try-it: those teach nothing."""
    found = lesson_tryits(list(cells), Path(), "")[0]
    return {index for tryit in found for index in range(tryit.index, tryit.last + 1)}


def _header_errors(folder: Path, cells: list) -> list[str]:
    """`lesson-solutions.ipynb` opens like the unit's other notebooks."""
    first = cells[0].source if cells and cells[0].cell_type == "markdown" else ""
    if not first.startswith("# "):
        return [f"{LESSON_SOLUTIONS}: the first cell is the unit's header, `# <unit> — Lesson solutions`"]
    lesson = folder / "lesson.ipynb"
    model = read_notebook(lesson).cells if lesson.is_file() else []
    shown = model[0].source if model else ""
    return [f"{LESSON_SOLUTIONS}: the header has no `{label}`, as the unit's lesson has"
            for label in HEADER_LABELS if label in shown and label not in first]


def unit_tryits(folder: Path, entries: dict[str, Any] | None = None) -> tuple[list[TryIt], list[str]]:
    """Every Try-it of a unit, matched one to one across its three places, and what does not match.

    `entries` are the unit's `try-its:`; None reads them from its `cases.yaml`, where a file that cannot
    be read counts as empty (`cases-check` reports it).
    """
    tryits: list[TryIt] = []
    errors: list[str] = []
    for part, cells in unit_cells(folder).items():
        found, wrong = lesson_tryits(cells, folder, part)
        tryits += found
        errors += wrong
    ids = [tryit.id for tryit in tryits]
    errors += [f"Try-it id {name} is used {count} times in the lesson"
               for name, count in Counter(ids).items() if count > 1]

    groups: list = []
    if (folder / LESSON_SOLUTIONS).is_file():
        cells = read_notebook(folder / LESSON_SOLUTIONS).cells
        groups, wrong = solution_groups(cells, LESSON_SOLUTIONS)
        errors += [text.removeprefix("FAIL: ") for text in wrong]
        errors += _header_errors(folder, cells)
        errors += [f"{LESSON_SOLUTIONS}: cell {cell.get('id')} stores outputs or an execution count"
                   for cell in cells if cell.cell_type == "code"
                   and (cell.get("outputs") or cell.get("execution_count") is not None)]
    solved = [group.id for group in groups if group.id is not None]
    errors += [f"{LESSON_SOLUTIONS} has Try-it {name} {count} times"
               for name, count in Counter(solved).items() if count > 1]
    errors += [f"{LESSON_SOLUTIONS}: Try-it {name} is not in the lesson"
               for name in dict.fromkeys(solved) if name not in ids]
    by_id = {group.id: group for group in groups}
    if [name for name in dict.fromkeys(solved) if name in ids] != [name for name in ids if name in by_id]:
        errors.append(f"{LESSON_SOLUTIONS}: the Try-its are not in the lesson's order")
    if entries is None:
        entries = read_entries(folder)
    for tryit in tryits:
        group = by_id.get(tryit.id)
        if group is None:
            errors.append(f"Try-it {tryit.id} has no solution in {LESSON_SOLUTIONS}")
        else:
            tryit.heading = group.heading
            tryit.solution = group.code[0] if len(group.code) == 1 else None
            if group.title is not None and group.title != tryit.title:
                errors.append(f"Try-it {tryit.id}: {LESSON_SOLUTIONS} calls it {group.title!r}, and the "
                              f"lesson {tryit.title!r}")
        tryit.entry = entries.get(tryit.id)
        if tryit.entry is None:
            errors.append(f"Try-it {tryit.id} has no entry under `try-its:` in cases.yaml")
    errors += [f"cases.yaml: `try-its:` has {name}, which is not in the lesson"
               for name in entries if name not in ids]
    return tryits, errors


def read_entries(folder: Path) -> dict[str, Any]:
    """A unit's `try-its:`; empty when there is no readable file."""
    from tools.aio.cases import FILE, CasesError, load_cases

    try:
        return load_cases(folder / FILE).try_its if (folder / FILE).is_file() else {}
    except CasesError:
        return {}


# --- the entries -----------------------------------------------------------------------------------


def entry_errors(tryit: TryIt) -> list[str]:
    """What is wrong with the shape of a Try-it's entry, before anything is run."""
    entry = tryit.entry or {}
    errors: list[str] = []
    if not audit._text(entry.get("concept")):
        errors.append("`concept` is missing")
    minutes = entry.get("minutes")
    if type(minutes) is not int or not MINUTES[0] <= minutes <= MINUTES[1]:
        errors.append(f"`minutes` is a whole number from {MINUTES[0]} to {MINUTES[1]}")
    if ("check" in entry) == ("form" in entry):
        return [*errors, "an entry has either `check: answer` or a `form`"]
    kind = SHORT if "check" in entry else PROGRAM
    if tryit.kind is not None and kind != tryit.kind:
        errors.append(f"the entry is for a {'short answer' if kind == SHORT else 'program'}, but the lesson "
                      f"has a {'short answer' if tryit.kind == SHORT else 'starter'}")
    allowed = ANSWER_KEYS if kind == SHORT else PROGRAM_KEYS
    errors += [f"unknown field {key!r}" for key in entry if key not in allowed]
    if kind == PROGRAM:
        if entry["form"] not in ("program", "expression"):
            errors.append("`form` is program or expression")
        errors += [f"answer {answer.get('what')!r}: a Try-it has only `part` answers"
                   for answer in entry.get("answers") or []
                   if isinstance(answer, dict) and answer.get("place") != "part"]
        return errors
    if entry["check"] != "answer":
        errors.append("`check` is answer")
    given = entry.get("answer_format")
    if (not isinstance(given, dict) or set(given) != {"case", "hint"} or not audit._text(given["hint"])
            or given["case"] not in ("sensitive", "insensitive")):
        errors.append("`answer_format` is {case: sensitive or insensitive, hint: text}")
    return errors


def split(tryit: TryIt) -> cp.Split:
    return cp.split_statement([tryit.starter.source], [tryit.solution.source])


def student_lines(tryit: TryIt) -> list[str]:
    """The lines a student writes: the solution's, less asserts, comments and what the starter has."""
    given = split(tryit)
    shown = Counter(line.strip() for line in given.editor.split("\n"))
    lines = []
    for line in cp.reference_editor(given.given, [tryit.solution.source]).split("\n"):
        text = line.strip()
        if not text or text.startswith("#"):
            continue
        if shown[text] > 0:
            shown[text] -= 1
        else:
            lines.append(text)
    return lines


def cells_of(tryit: TryIt) -> tuple[list[audit.Cell], list[audit.Cell]]:
    """The Try-it as an item has it: the cells of its statement and of its solution."""
    return ([audit.Cell("markdown", tryit.statement.source), audit.Cell("code", tryit.starter.source)],
            [audit.Cell("markdown", tryit.heading.source), audit.Cell("code", tryit.solution.source)])


def grading_row(tryit: TryIt) -> dict[str, Any]:
    """What a practice item's row in the audit table holds: the computed half and the contract."""
    statement, solution = cells_of(tryit)
    shape = audit.shape(statement, solution)
    computed = {
        "slots": [{"cell": slot.cell, "style": slot.style, **({"name": slot.name} if slot.name else {})}
                  for slot in shape.slots],
        "inputs": shape.inputs, "derived": shape.derived, "names": shape.names,
        "functions": shape.functions, "notes": shape.notes}
    entry = tryit.entry or {}
    row = {"id": tryit.id, "kind": "code", **{key: value for key, value in computed.items() if value},
           **{key: entry[key] for key in CONTRACT_KEYS if key in entry}}
    sets = entry.get("sets")
    if isinstance(sets, list) and sets and "single_set" not in entry:
        row["sets"] = len(sets)
        if entry.get("form") == "program" and isinstance(sets[0], dict):
            row["vary"] = [str(name) for name in sets[0]]
    return row


def contract_errors(tryit: TryIt) -> list[str]:
    """The audit table's own rules, on a program Try-it's contract."""
    row = grading_row(tryit)
    statement, solution = cells_of(tryit)
    evidence = audit.Evidence(statement, solution, row.get("names", []), row.get("functions", []))
    computed = {key: value for key, value in row.items() if key in audit.COMPUTED_ITEM}
    item = audit.Item(tryit.id, "", [str(tryit.concept)], "", "", computed, evidence)
    return audit.item_errors(item, row)


# --- what a program may be ---------------------------------------------------------------------------


def unbound_names(source: str) -> list[str]:
    """The names that a program reads and nowhere binds."""
    tree = cp.parse_code(source)
    bound = {name for node in tree.body for name in cp.bindings(node)} | set(dir(builtins))
    # A name bound inside a function or a comprehension is not free in the program.
    return sorted({name for node in tree.body for name in cp.free_names(node)} - bound)


def program_errors(tryit: TryIt) -> list[str]:
    """The static rules of a program Try-it's starter and solution."""
    errors: list[str] = []
    for what, cell in (("the starter", tryit.starter), ("the solution", tryit.solution)):
        try:
            program = audit._Program([cp.parse_code(cell.source)], tryit.folder)
        except cp.CaseError as exc:
            errors.append(f"{what} does not parse: {exc}")
            continue
        if cell.source != cp.without_magics(cell.source)[0]:
            errors.append(f"{what} has an IPython magic")
        errors += [f"{what} has the tag {tag}: a Try-it always runs" for tag in _tags(cell)
                   if tag in SKIPPED_TAGS]
        facts = program.facts()
        foreign = sorted(facts.packages - set(sys.stdlib_module_names) - audit.SUPPORTED)
        errors += [f"{what} imports {name}, which no browser Python has" for name in foreign]
        errors += [f"{what} launches {name}" for name in sorted(facts.launches)]
        if any(True for _ in program.reads()) or program.writes:
            errors.append(f"{what} reads or writes a file: a Try-it brings its own data")
        errors += [f"{what} reads `{name}`, which it never binds: it must run by itself"
                   for name in unbound_names(cell.source)]
    if not errors and len(lines := student_lines(tryit)) > STUDENT_LINES:
        errors.append(f"the student writes {len(lines)} lines; at most {STUDENT_LINES}")
    return errors


# --- short answers -----------------------------------------------------------------------------------


def worked_answer(tryit: TryIt) -> str | None:
    """The text of a short answer's `**Answer:**` line."""
    lines = [line for line in tryit.heading.source.split("\n") if ANSWER_LINE.match(line)]
    match = ANSWER.fullmatch(lines[0]) if len(lines) == 1 else None
    return match[1].strip() if match else None


def _literal(text: str) -> Any:
    """The number, truth value or nested tuple or list that a text writes; None for anything else."""
    def plain(value: object) -> bool:
        if isinstance(value, (tuple, list)):
            return bool(value) and all(map(plain, value))
        return isinstance(value, (bool, int, float))

    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return None
    return value if plain(value) else None


def answer_errors(tryit: TryIt) -> list[str]:
    """The rules of a short answer: one worked answer, one form, and a cell that computes it."""
    lines = tryit.heading.source.split("\n")[1:]
    answer = worked_answer(tryit)
    if answer is None:
        return ["the solution needs exactly one line ``**Answer:** `…` ``"]
    errors = []
    if not any(line.strip() and not ANSWER_LINE.match(line) for line in lines):
        errors.append("the solution has no worked reasoning")
    value = _literal(answer)
    if value is None and (re.search(r"\s", answer) or answer.isalpha()):
        errors.append(f"the answer {answer!r} is free text; ask for a number, a tuple or a code token")
    if answer[:1] in "([" and answer != re.sub(r"\s*,\s*(?=[^)\]])", ", ", answer.replace("( ", "(").replace(
            " )", ")")):
        errors.append(f"the answer {answer!r} is not written `(a, b)`")
    hint = str(((tryit.entry or {}).get("answer_format") or {}).get("hint", ""))
    truth = answer in ("True", "False") and {"true", "false"} <= set(re.findall(r"\w+", hint.lower()))
    if holds(hint, answer) and not truth:
        errors.append("the hint gives the answer away")
    if holds(tryit.title, answer):
        errors.append("the title gives the answer away")
    said = f"{STATEMENT_HOLDS}; change it, or give the reason under `discloses`"
    errors += _reasoned(tryit, [(STATEMENT_HOLDS, said)] if holds(tryit.body, answer) else [])
    if re.search(r"\d\.\d", answer) and not re.search(r"decimal|round|exact", hint, re.IGNORECASE):
        errors.append("the answer has a decimal point, but the hint does not say how to round")
    return errors + verify_errors(tryit, answer, value)


def holds(text: str, answer: str) -> int:
    """How often `answer` stands in `text` as a whole token, however either is spaced or capitalised."""
    wanted = r"\s*".join(re.escape(one) for one in "".join(answer.lower().split()))
    return len(re.findall(rf"(?<![\w.]){wanted}(?!\w|\.\d)", " ".join(text.lower().split())))


def site_format(answer: str, given: dict[str, Any]) -> dict[str, Any]:
    """The `answer_format` that ships: a tuple is right with or without the spaces after its commas."""
    return {**given, **({"aliases": {", ": ","}} if "," in answer else {})}


def _reasoned(tryit: TryIt, found: list[tuple[str, str]]) -> list[str]:
    """The errors of `found`, (finding, what to say of it), but for those that `discloses` has a reason for."""
    reasons = (tryit.entry or {}).get("discloses", {})
    if not isinstance(reasons, dict) or not all(audit._text(reason) for reason in reasons.values()):
        return ["`discloses` gives each finding a reason: `{<finding>: <reason>}`"]
    names = {what for what, _said in found}
    return [said for what, said in dict.fromkeys(found) if what not in reasons] + [
        f"`discloses` has {what!r}, which was not found" for what in reasons if what not in names]


_NO_WORK = frozenset({"str", "repr", "int", "float", "bool", "round", "tuple", "list", "format", "print"})


def verify_errors(tryit: TryIt, answer: str, value: Any) -> list[str]:
    """Whether the verify cell computes the answer rather than repeating it."""
    cell = tryit.solution
    errors = [] if VERIFY_TAG in _tags(cell) else [f"the code cell needs the tag `{VERIFY_TAG}`"]
    errors += [f"the verify cell has the tag {tag}, so it does not run" for tag in _tags(cell)
               if tag in SKIPPED_TAGS]
    try:
        body = cp.parse_code(cell.source).body
    except cp.CaseError as exc:
        return [*errors, f"the verify cell does not parse: {exc}"]
    errors += [f"the verify cell reads `{name}`, which it never binds" for name in
               unbound_names(cell.source)]
    sides = [side for node in body if isinstance(node, ast.Assert) and isinstance(node.test, ast.Compare)
             and len(node.test.ops) == 1 and isinstance(node.test.ops[0], ast.Eq)
             for side, other in ((node.test.left, node.test.comparators[0]),
                                 (node.test.comparators[0], node.test.left))
             if isinstance(other, ast.Constant) and other.value == answer]
    if len(sides) != 1:
        return [*errors, f"the verify cell needs one top-level `assert <computed> == {answer!r}`"]
    nodes = list(_depends_on(sides[0], body))
    parts = [part for node in nodes for part in ast.walk(node)]
    works = any(isinstance(part, ast.BinOp) and not _changes_nothing(part)
                or isinstance(part, (ast.Compare, ast.BoolOp, ast.ListComp, ast.GeneratorExp))
                or isinstance(part, ast.Call) and cp._last_name(part.func) not in _NO_WORK
                for part in parts)
    if not works:
        errors.append("the verify cell only repeats the answer: it must compute it")
    copied = any(isinstance(part, ast.Constant) and part.value == answer for part in parts)
    if isinstance(value, (tuple, list)):
        copied = copied or any(isinstance(part, (ast.Tuple, ast.List)) and _as_lists(
            _literal(ast.unparse(part))) == _as_lists(value) for part in parts)
    if copied:
        errors.append("the verify cell holds the answer that it should compute")
    return errors


def _changes_nothing(node: ast.BinOp) -> bool:
    """`x + 0`, `x * 1` and the like: no work."""
    def holds(side: ast.expr, number: int) -> bool:
        return isinstance(side, ast.Constant) and type(side.value) in (int, float) and side.value == number

    if isinstance(node.op, (ast.Add, ast.Sub)):
        return holds(node.right, 0) or isinstance(node.op, ast.Add) and holds(node.left, 0)
    if isinstance(node.op, (ast.Mult, ast.Div, ast.FloorDiv, ast.Pow)):
        return holds(node.right, 1) or isinstance(node.op, ast.Mult) and holds(node.left, 1)
    return False


def _as_lists(value: Any) -> Any:
    return [_as_lists(item) for item in value] if isinstance(value, (tuple, list)) else value


def _depends_on(side: ast.expr, body: list[ast.stmt]) -> Iterator[ast.AST]:
    """An expression, and every statement of the cell that its value depends on."""
    yield side
    wanted, used = set(cp.loaded_names(side)), set()
    while True:
        more = [node for node in body if id(node) not in used and not isinstance(
            node, (ast.Assert, ast.Import, ast.ImportFrom)) and set(cp.bindings(node)) & wanted]
        if not more:
            return
        for node in more:
            used.add(id(node))
            wanted |= cp.loaded_names(node)
            yield node


# --- `cases-check` ---------------------------------------------------------------------------------


def static_errors(tryit: TryIt) -> list[str]:
    """Everything wrong with a matched Try-it that shows without running it."""
    if tryit.entry is None or tryit.heading is None or tryit.solution is None or tryit.kind is None:
        return []  # `unit_tryits` says what is missing
    if errors := entry_errors(tryit):
        return errors
    if tryit.kind == SHORT:
        return answer_errors(tryit)
    return program_errors(tryit) or contract_errors(tryit) or disclosure_errors(tryit)


def disclosure_errors(tryit: TryIt) -> list[str]:
    """What the page would get that only the solution shows, unless `discloses` has a reason for it."""
    from tools.aio import site_cases  # it imports the cases, which import this module

    entry = tryit.entry or {}
    place = tryit.folder / tryit.part
    try:
        found = site_cases.Cased(tryit.id, "", grading_row(tryit), {key: entry[key] for key in CASE_KEYS if key in entry},
                                 place, place, tryit.folder, cells_of(tryit)).disclosed()
    except site_cases.CasesNotUsable:
        return []  # its entry is wrong in another way, which the cases' own check says
    advice = "change it, or give the reason under `discloses`"
    return _reasoned(tryit, [
        *((what, f"`{where}` holds {what}, which is in the solution and not in the statement; {advice}")
          for where, what in found),
        *((f"compares with {literal}", (
            f"answer {answer['what']!r}: its `observe` compares with {literal}, which the statement does not show; "
            f"observe the value itself, or {advice}"))
          for answer in entry.get("answers", []) for literal in _told_results(tryit, answer["observe"]))])


def _told_results(tryit: TryIt, observe: str) -> list[str]:
    """The literals that `observe` tests an answer for equality with, and that the statement does not show; a
    truth value always. That a comparison is only about the form (a length, a remainder) is for `discloses`."""
    def literals(node: ast.expr) -> list[ast.Constant] | None:
        if isinstance(node, ast.Constant):
            return [node]
        if isinstance(node, ast.UnaryOp):
            return literals(node.operand)
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)):
            inside = [literals(one) for one in node.elts]
            return None if None in inside else [one for each in inside for one in each]
        return None

    shown = "\n".join(cell.source for cell in cells_of(tryit)[0])
    numbers = {float(text) for text in re.findall(r"(?<![\w.])\d+(?:\.\d+)?", shown)}
    told = []
    for node in ast.walk(cp._expression(observe, "`observe`")):
        if not isinstance(node, ast.Compare):
            continue
        equal = any(isinstance(op, (ast.Eq, ast.In, ast.Is)) for op in node.ops)
        unequal = any(isinstance(op, (ast.NotEq, ast.NotIn, ast.IsNot)) for op in node.ops)
        for value in (one.value for side in (node.left, *node.comparators) for one in literals(side) or []):
            if isinstance(value, bool):  # not the one is the other; and a statement names both in passing
                tells = equal or unequal
            elif isinstance(value, (int, float)):
                tells = equal and value not in numbers
            else:
                tells = equal and not audit._has_text(shown, str(value))
            if tells:
                told.append(repr(value))
    return list(dict.fromkeys(told))


def tryit_tasks(book: Path, cases: UnitCases, written: dict[str, list], only: str | None = None,
                solved: dict[str, list] | None = None) -> tuple[list[Task], list[str]]:
    """The program Try-its of a unit for `cases-check` to run, and what is wrong before that.

    `written` are the unit's authored mistakes, and `solved` its independent solutions.
    """
    from tools.aio.cases import Task

    try:
        tryits, errors = unit_tryits(cases.folder, cases.try_its)
    except audit.AuditError as exc:
        return [], [str(exc)]
    tasks = []
    for tryit in tryits:
        if only not in (None, tryit.id):
            continue
        wrong = static_errors(tryit)
        errors += [f"Try-it {tryit.id}: {error}" for error in wrong]
        if wrong or tryit.kind != PROGRAM or tryit.entry is None or tryit.solution is None:
            continue
        place = str(cases.folder / tryit.part)  # it runs where the lesson part does
        tasks.append(Task(tryit.id, "", grading_row(tryit),
                          {key: tryit.entry[key] for key in CASE_KEYS if key in tryit.entry},
                          place, place, str(book), written.get(tryit.id, []),
                          (solved or {}).get(tryit.id, []), cells_of(tryit)))
    return tasks, errors


def starter_errors(check: Any) -> list[str]:
    """A Try-it's starter runs clean by itself, and does not already pass its cases."""
    given = check.split
    # Without the placeholders: the starter's own function is graded, not reported as untouched.
    session = cp.Session(cp.Submission(given.given, given.editor))
    printed = session.start(cp.Case(cp.PRINTED_SET, ()))
    if printed.error is not None:
        return [f"the starter does not run clean: {cp._describe(printed.error)}"]
    try:
        outcomes = [(case.set, outcome) for case in check.cases for outcome in session.case(case)]
    except cp.InputError as exc:
        return [f"the starter's inputs cannot be replaced: {exc}"]
    if all(outcome == check.outcomes[number, outcome.index] for number, outcome in outcomes):
        return ["the starter passes every case: it holds the solution"]
    return []


def is_complete(folder: Path) -> bool:
    from tools.aio.cases import FILE, CasesError, load_cases

    try:
        return (folder / FILE).is_file() and load_cases(folder / FILE).try_its_complete
    except CasesError:
        return False


def optional_minutes(book: Path) -> tuple[int, int]:
    """How many Try-its a book has, and the sum of their minutes."""
    entries = [entry for folder in sorted(book.glob("units/*")) for entry in read_entries(folder).values()]
    return len(entries), sum(entry.get("minutes", 0) for entry in entries
                             if type(entry.get("minutes")) is int)


# --- running a lesson --------------------------------------------------------------------------------


@dataclass
class LessonRun:
    """What happened to a lesson and to its starters."""

    errors: list[str] = field(default_factory=list)
    starters: int = 0


def run_lesson(path: Path) -> LessonRun:
    """Run a lesson without its starters, and then each starter alone in a kernel of its own."""
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError, DeadKernelError

    path = path.resolve()
    notebook = read_notebook(path)
    starters = lesson_starters(notebook.cells)
    lesson = [cell for index, cell in enumerate(notebook.cells) if index not in starters]
    runs = [("the lesson", lesson)] + [
        (f"the starter of Try-it {notebook.cells[index - 1].get('id')}", [notebook.cells[index]])
        for index in sorted(starters)]
    result = LessonRun(starters=len(starters))
    for what, cells in runs:
        copy = nbformat.v4.new_notebook(metadata=notebook.metadata, cells=cells)
        client = NotebookClient(copy, timeout=None, kernel_name="python3",
                                resources={"metadata": {"path": str(path.parent)}})
        try:
            client.execute(env=dict(os.environ))
        except (CellExecutionError, DeadKernelError) as exc:
            said = re.sub(r"\x1b\[[0-9;]*m", "", str(exc)).strip()  # the traceback is coloured
            result.errors.append(f"{what} fails: {said.splitlines()[-1]}")
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m tools.aio.tryits")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("run-lesson").add_argument("notebook", type=Path)
    path = parser.parse_args(argv).notebook
    try:
        result = run_lesson(path)
    except (audit.AuditError, yaml.YAMLError) as exc:
        print(f"ERROR run-lesson: {exc}", file=sys.stderr)
        return 1
    for error in result.errors:
        print(f"ERROR run-lesson: {path}: {error}", file=sys.stderr)
    print(f"{'FAIL' if result.errors else 'PASS'} run-lesson: {path} and {result.starters} starters")
    return int(bool(result.errors))


if __name__ == "__main__":
    raise SystemExit(main())
