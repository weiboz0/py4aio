"""Program cases of the AI Olympiad books: one module for the exporter and the browser.

Plan aio-006 Phase A; design 019 D3 (the `program` form), D4 (`n1` values), D5 and D11. The exporter
runs it under CPython and hashes a reference program's values; the runner bundles the same file into
its worker (Pyodide 0.27.8: Python 3.12, numpy 2.0.2, pandas 2.2.3) and hashes a student's. It imports
the standard library only, and uses numpy and pandas when they are there. It must stay one file with
no import from `tools`.

Nothing here knows an expected value, so no message can tell one. Every message is written for a
student who may never have seen a type name in an error before.

The statement
=============

**Slots** are what the statement leaves open. This is their one definition; `parity_audit.py` uses it:

- a comment that says `YOUR CODE` or "write your (or the required) implementation", in any case;
- an `...` assignment or statement; a function whose body is only `...` or `raise NotImplementedError`;
- a statement assignment whose right-hand side differs in the solution (`0`, `""`, `"?"`).

`split_statement(statement, solution)` cuts the code cells in two **by statement**. *Given* is every
top-level statement before the first slot, also inside the slot's own cell; it is the locked panel.
Everything after the last given statement, comments included, is the *editor*. Cells are joined by one
blank line, and IPython magics are blanked. A statement on a slot's own line goes to the editor with it.
`Split.placeholders` lists what the starter's open lines hold: `{target, source}`, where the source is
a right-hand side, or a whole definition when the target is a function or a class.

**An input** is one top-level assignment, named by its target: `"SEED"`, or `"X, y"` for a tuple.
`replace_inputs(given, editor, replace)` applies `[{target, expected, source}]`. All three are source
text: `expected` is the printed right-hand side and `source` the new one. The assignment is looked up
in both regions at the moment of the call, so lines typed above it do not matter. Its syntax tree must
equal `expected`. The new value goes into the old one's place, in parentheses and padded to as many
lines, so every line number stays. `input_problems` reports instead, for a student:

- `changed-input`: the line is missing or was changed;
- `input-reassigned`: the code binds the name again (an assignment, `+=`, a loop variable, an import, a
  `def`, or a `global` in a function) or deletes it, so the replaced value would be lost. Changing an
  input in place (`X[0] = 9`) is allowed: a statement may ask for it.

Such a program is **not scored**. An editor that does not parse has no problem here: it is run, and
its parts say so. `input_sources` gives the printed right-hand sides, for `expected`.

**The reference program** (`reference_program`) is the solution's code cells without top-level asserts
and top-level `np.testing.assert_*` calls, however numpy is imported. Lines are kept.
`reference_editor` also blanks the statements that the Given panel holds; `forbid` is tried on it.

Values: `n1`
============

`n1(value, rounding)` is the text that is hashed. Two answers are equal when their texts are.

- A number is written by value: `3`, `3.0` and `np.int32(3)` are `3`. A bool is `True` or `False` and
  never a number. Text is quoted as in JSON. `None` alone is `None`.
- Rounding is `{"decimals": n}` (absolute, the default, with n = 6) or `{"digits": n}` (significant).
  In both, `|x| < 1e-9` is first taken as zero. There is no `-0`. Halves go to the even digit of the
  number's exact binary value. Infinities are `inf` and `-inf`.
- NaN, NaT, `pd.NA`, and `None` inside an array, are one missing value: `nan`.
- An array is `class[shape] values`, for example `number[2, 2] [[1, 2], [3, 4]]`. The class is `bool`,
  `number`, `complex`, `text`, `mixed` or `empty`, decided by content and never by a bit width.
  A list or tuple of equal-shaped rows, a list of arrays, a `range` and a pandas Index are the array of
  the same values. A 0-d array is its scalar.
- Other lists and tuples are `[item, item]`. A dict is `{key: value}` sorted by its keys' texts; a set
  is `set(...)`, sorted.
- A Series is its name, index labels and values. A DataFrame is its index labels, its ordered columns,
  and the class and values of each. A categorical is its values, a datetime its ISO text to the
  microsecond.
- Refused with `Unreadable`: more than 200 values, more than 50 that are not whole numbers after
  rounding, a sparse or masked array, an estimator, any other object, a structure nested over ten
  deep, and a text over 20,000 characters.

`rounding_risks(value, rounding)` lists the numbers a reference value should not have:
`boundary` (within 0.1% of a unit of a rounding boundary, or, with `digits`, of the 1e-9 floor) and
`small` (not under the floor, but rounded to zero by `decimals`) fail a case (D4), and so does
`precision`: with `decimals`, a number so large that 1e-12 of it exceeds 0.1% of a unit, where two right
programs may round apart. It needs `digits`. Integer types are exact and never at risk of it.
`noise` (under the floor and not zero) is for the author's information.

**`strict`** is the type that the statement demands. It has one meaning (plan aio-004):

- `float`: `isinstance(x, float)`, so `np.float64` passes, or a floating dtype for an array;
- `integer`: any Python or NumPy integer, or an integer dtype; `int`: a Python `int` only, never a bool;
- `float64`, `int64`, `float32` and the like: exactly that dtype, so a Python number fails;
- `bool`: a Python or NumPy truth value, or a bool dtype; `list`, `tuple`: that container.

All but `list` and `tuple` reach into lists, tuples and dicts: every entry but text must pass, so a
list of `(label, count)` pairs can demand an `int`. (Text where a number belongs differs by its value.)
**`container: array`** demands a NumPy array; without it a list passes where an array would do.
A value of the wrong type keeps the status `value`, but its text starts with `!` and its type, which
no right text does, and `detail` says what is wrong. A *reference* whose outcome has a `detail` is
therefore an author's mistake.

`forbid`
========

`[{banned: [...], scope: ..., allow: [...]}]`, `allow` optional. `forbidden(given, editor, forbid)`
scans the editor and never the Given panel. A violation scores zero.

- `for`, `while` (async loops too); `comprehension` (generator expressions too);
- a dotted call or a package (`np.dot`, `np.linalg`, `sklearn`), with everything under it. Mentioning
  it is using it, called or not, and so is importing it. Import aliases are followed
  (`from numpy import linalg as L`, `import numpy.linalg as nla`, `from numpy import *`,
  `dot = np.dot`, `getattr(np, "dot")`), and a name that the student binds is not the builtin or
  module of that name. A name may be bound more than once: a use counts when a banned meaning can reach
  it, in the order the code runs, around a loop, or in a function that is called later;
- a dotted name on a variable (`rng.choice`), by its text;
- `matmul` (`@` and `@=`), `transpose` (`.T` and `.mT`), `method:<name>` (`x.sort`, on anything but a
  module) and `keyword:<name>=<value>` (`probability=True` in any call);
- `allow` lists the only names permitted under the banned packages. NumPy's `LinAlgError` is no tool, and
  may be named under any ban.

The scan helps students who forget a rule. It does not stop one who hides a call on purpose, through
`__import__`, `exec`, a dictionary of modules or a `global` rebinding: that is out of scope.

The scope is `editor`, or `{functions: [names]}`: functions, classes or `Class.method`. The scan then
follows the student's own functions, classes and lambdas that the named ones use, through any depth.
`describe_forbid` gives the bans in words, to show beside the editor. `forbid_errors` checks an entry.

A run
=====

`observe`, `arguments` and `setup` may not use `globals`, `locals`, `vars`, `exec`, `eval`, `setattr`,
`delattr`, `__import__` or attributes such as `__globals__`: `Case.read` refuses them (`refused_names`).

`Session(submission, hooks)` grades one submission. `case` yields one `Outcome` per part, in order.
It is `start`, which runs the program, and then `grade`; a caller may keep the `Run`, change its
globals and grade it again. `scope` gives the names that a part of a case sees. A case is

    {set, replace: [...], arguments: [{target, source}], setup, parts: [{index, observe, rounding,
     strict, container, raises, fresh}]}

- **Set 1 is the printed data.** A case that replaces inputs has its own run. A case that does not
  shares one run on the printed data: the printed parts, every argument set and the presence checks.
- A run is Given, then the editor, in one fresh module. If it raises, the parts already computed are
  still graded. `SystemExit` with no error status is a normal end.
- `random` and `numpy.random` are seeded with the case's set number before its run and again before
  each part, so no part depends on another. The shared run is always seeded with 1.
- Each part is evaluated in a scope of its own over the student's globals: `arguments` in order, then
  `setup`, then `observe`. A name bound there never reaches the student's code. Arguments are built
  again for each part. A part runs on copies of the program's data (globals, default arguments,
  closures, attributes of the student's functions and classes), and everything is put back after it, so code that
  changes its data cannot spoil a later part. Names for one object stay one object, and an array and
  its views stay one memory.
- **Shared calls.** The same call of a student's function in several parts of one set is made once,
  and each part gets a copy of the result. Calls are the same when their text, the values that they read
  and the case's arguments and `setup` are. Only a part whose expression uses the student's code
  once takes part: in `(g(), f())`, `g` may change what `f` reads. Beside that call it may use only
  numpy, pandas, builtins and the methods in `_PURE_METHODS`, none of which changes a value. A part also calls for itself when it
  is `fresh`, or when it reads one of the call's arguments again: it may be testing that the function
  left it alone.
- `raises: ValueError` observes the exception's class name; a subclass counts as the class.

**An outcome** is `{index, status, text, detail}`:

- `value`: `text` is the n1 text, or the class name for `raises`;
- `not-set`: a name that the part reads is unbound, is `...`, or is still the starter's (its
  placeholder is unchanged by syntax tree, bound once and never changed in place; a function still has
  its starter's body), or is computed at top level from a name that is still `...` or from such a
  function; or the call returned `...` or raised `NotImplementedError`;
- `not-reached`: the program stopped before the name was bound;
- `error`: the part raised, or its value is one that `n1` refuses.

A `detail` may show a case's own inputs, arguments and `setup`, which the page shows as well (design 015
D3). It cannot show anything of a reference, because a `Session` is given none.

`Session.presence([{name, kind}])` answers the same way for a required answer that is not scored:
`value` with the text `set` when the name is set and has the kind (`array`, `number`, `bool`, `text`,
`list`, `tuple`, `dict`, or `values`), `error` when the kind is wrong. `values` is for an answer whose
statement names no container: a NumPy array, a pandas Series or a flat list or tuple, not an empty one.

**Hooks.** `Hooks` holds what the exporter and the runner do differently: the module a program runs in,
the streams, folder and time budget around student code (`guard`), source registration for tracebacks,
seeding, and a look at the globals (`ran`) and values (`observed`). Exceptions in `Hooks.stops` (a
Stop or a timeout, `KeyboardInterrupt` by default) pass through every function here; outcomes already
yielded stand. Restoring the process between cases is the driver's work (`process_state.py`).

**Two limits.** They let a student cheat themselves, and no more: like a hash, these checks deter; they are
not a guard (design 019: "a hash deters casual reading; it is not secrecy").

- An input is compared with its printed value when the program ends. A program that puts the printed values
  in, computes with them and puts the others back is not found out, nor is one whose input is built from
  other data of the program.
- A part's changes to the libraries' modules are undone, but not a patch deep inside a library, or in a
  class that the parts share.
"""

from __future__ import annotations

import ast
import builtins
import contextlib
import copy
import datetime
import decimal
import hashlib
import importlib
import io
import json
import keyword
import linecache
import math
import numbers
import os
import pickle
import random
import re
import sys
import tokenize
import types
import warnings
from collections import Counter
from collections.abc import Callable, Container, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

PRINTED_SET = 1
GIVEN_FILE = "<given>"
#: Whose modules a run or a part may change, and get back (`_State`).
_LIBRARIES = frozenset({"builtins", "math", "random", "numpy", "pandas", "scipy", "sklearn", "matplotlib"})
#: How deeply code may be nested: the functions that walk a tree take up to five frames for a step.
MAXIMUM_NESTING = 120
#: The builtins, less the module's own names such as `__name__`.
_BUILTINS = {name: value for name, value in vars(builtins).items() if not name.startswith("_")}
EDITOR_FILE = "main.py"


class CaseError(ValueError):
    """An author's mistake: a cell, a case or a ban that cannot be used."""


# --- slots (also the parity audit's definition) --------------------------------------------------

_MAGIC = re.compile(r"^\s*[%!]")
_CAPTURE = re.compile(r"^(\s*[\w, ]+=\s*)([!%].*)$")  # `files = !ls`
_SHELL_CELL = re.compile(r"^\s*%%(?!time\b|timeit\b|capture\b|prun\b)")
_MARKER = re.compile(r"YOUR CODE|write (?:your|the required) implementation", re.IGNORECASE)
DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
_COMPREHENSIONS = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def without_magics(source: str) -> tuple[str, list[str]]:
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
        return ast.parse(without_magics(source)[0])
    except SyntaxError as exc:
        raise CaseError(f"code cell does not parse: {exc}") from exc


@dataclass(frozen=True)
class Slot:
    cell: int
    line: int  # where the enclosing top-level statement starts
    style: str  # marker | ellipsis | not-implemented | differs
    name: str  # the slot's target names or function; "" for a comment alone


def is_ellipsis(node: ast.expr | None) -> bool:
    if isinstance(node, (ast.Tuple, ast.List)):
        return bool(node.elts) and all(is_ellipsis(item) for item in node.elts)
    return isinstance(node, ast.Constant) and node.value is ...


def _stub_style(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str | None:
    body = node.body[1:] if ast.get_docstring(node) is not None else node.body
    if len(body) != 1:
        return None
    if isinstance(body[0], ast.Expr) and is_ellipsis(body[0].value):
        return "ellipsis"
    if isinstance(body[0], ast.Raise) and body[0].exc is not None:
        raised = body[0].exc.func if isinstance(body[0].exc, ast.Call) else body[0].exc
        if isinstance(raised, ast.Name) and raised.id == "NotImplementedError":
            return "not-implemented"
    return None


def target_names(node: ast.stmt) -> list[str] | None:
    """The names a simple assignment binds (`X, y = …` binds two), or None."""
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    elif isinstance(node, ast.AnnAssign) and node.value is not None:
        target = node.target
    else:
        return None
    parts = target.elts if isinstance(target, (ast.Tuple, ast.List)) else [target]
    return [part.id for part in parts] if all(isinstance(p, ast.Name) for p in parts) else None


def start_line(node: ast.stmt) -> int:
    return min([node.lineno, *(item.lineno for item in getattr(node, "decorator_list", []))])


def _qualified(node: ast.stmt, line: int, prefix: str = "") -> str:
    """The innermost function (else class) of a definition that holds `line`: `Model.fit`."""
    name = prefix + node.name
    for child in node.body:
        if isinstance(child, DEFINITIONS) and start_line(child) <= line <= child.end_lineno:
            return _qualified(child, line, name + ".")
    return name


def bindings(node: ast.AST) -> Counter[str]:
    """The names a statement binds in its own scope, with their counts."""
    found: Counter[str] = Counter()
    if isinstance(node, DEFINITIONS):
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
        found += bindings(child)
    return found


def loaded_names(node: ast.AST) -> set[str]:
    return {item.id for item in ast.walk(node)
            if isinstance(item, ast.Name) and isinstance(item.ctx, ast.Load)}


def is_placeholder(node: ast.expr) -> bool:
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


Assigned = dict[str, list[tuple[list[str], str]]]


def assigned_values(nodes: Iterable[ast.stmt]) -> Assigned:
    """For each name, the simple assignments that bind it: (their targets, their value's tree)."""
    found: Assigned = {}
    for node in nodes:
        names = target_names(node)
        for name in names or []:
            found.setdefault(name, []).append((names, ast.dump(node.value)))
    return found


def slots_of(index: int, source: str, body: list[ast.stmt], solution: Assigned) -> list[Slot]:
    """The slots of one statement cell, whose tree's body is `body`."""
    found: list[Slot] = []

    def add(line: int, style: str) -> None:
        owner = next((node for node in body if start_line(node) <= line <= node.end_lineno), None)
        name = ""
        if isinstance(owner, DEFINITIONS):
            name = _qualified(owner, line)
        elif owner is not None:
            name = ", ".join(target_names(owner) or [])
        found.append(Slot(index, start_line(owner) if owner else line, style, name))

    for top in body:
        for node in ast.walk(top):
            if isinstance(node, FUNCTIONS) and (style := _stub_style(node)):
                add(node.lineno, style)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and is_ellipsis(node.value):
                add(node.lineno, "ellipsis")
        if isinstance(top, ast.Expr) and is_ellipsis(top.value):
            add(top.lineno, "ellipsis")
        names = target_names(top)
        if names and not is_ellipsis(top.value):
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


# --- Given and editor ----------------------------------------------------------------------------


@dataclass(frozen=True)
class Placeholder:
    """What the starter holds where the student's answer goes."""

    target: str
    source: str


@dataclass(frozen=True)
class Split:
    given: str
    editor: str
    slots: tuple[Slot, ...]
    placeholders: tuple[Placeholder, ...]


def _clean(cells: Iterable[str]) -> list[str]:
    return [without_magics(cell.replace("\r\n", "\n"))[0] for cell in cells]


def _joined(cells: Iterable[str]) -> str:
    """Cells as one program, one blank line apart."""
    kept = [cell.strip("\n").rstrip() for cell in cells]
    text = "\n\n".join(cell for cell in kept if cell.strip())
    return text + "\n" if text else ""


def split_statement(statement: Iterable[str], solution: Iterable[str]) -> Split:
    """A statement's code cells as the locked Given panel and the editor.

    `solution` (its code cells) is read only to find the placeholders that look like values.
    """
    cells = _clean(statement)
    bodies = [parse_code(cell).body for cell in cells]
    assigned = assigned_values(node for cell in solution for node in parse_code(cell).body)
    slots = [slot for index, (cell, body) in enumerate(zip(cells, bodies, strict=True))
             for slot in slots_of(index, cell, body, assigned)]
    if not slots:
        return Split(_joined(cells), "", (), ())
    first = min(slots, key=lambda slot: (slot.cell, slot.line))
    given = [node for node in bodies[first.cell] if start_line(node) < first.line]
    cut = max((node.end_lineno for node in given), default=0)
    lines = cells[first.cell].split("\n")
    return Split(
        _joined([*cells[:first.cell], "\n".join(lines[:cut])]),
        _joined(["\n".join(lines[cut:]), *cells[first.cell + 1:]]),
        tuple(slots), tuple(_placeholders(cells, bodies, slots)))


def _placeholders(cells: list[str], bodies: list[list[ast.stmt]], slots: list[Slot]
                  ) -> Iterator[Placeholder]:
    seen = set()
    for slot in slots:
        node = next((node for node in bodies[slot.cell] if start_line(node) == slot.line), None)
        if node is None or (slot.cell, slot.line) in seen:
            continue
        seen.add((slot.cell, slot.line))
        if isinstance(node, DEFINITIONS):
            lines = cells[slot.cell].split("\n")[start_line(node) - 1:node.end_lineno]
            yield Placeholder(node.name, "\n".join(lines))
        elif (names := target_names(node)) and is_placeholder(node.value):
            yield Placeholder(", ".join(names), ast.get_source_segment(cells[slot.cell], node.value))


# --- inputs --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Replace:
    target: str  # "SEED", or "X, y"
    expected: str  # the printed right-hand side
    source: str  # the right-hand side to use instead


@dataclass(frozen=True)
class Problem:
    """Why a submission is not run (an input, or code that cannot be read), or scores zero (a ban)."""

    kind: str  # changed-input | input-reassigned | unreadable | forbidden
    name: str  # the input's target, or the banned word
    line: int | None  # in the editor
    message: str


class InputError(CaseError):
    """A submission whose inputs cannot be replaced; `problems` says why, for the student."""

    def __init__(self, problems: list[Problem]) -> None:
        super().__init__("; ".join(problem.message for problem in problems))
        self.problems = problems


def _names(target: str) -> list[str]:
    names = [name.strip() for name in target.strip().strip("()[]").split(",") if name.strip()]
    if not names or not all(name.isidentifier() for name in names):
        raise CaseError(f"{target!r} is not a name or a list of names")
    return names


def _expression(source: str, what: str) -> ast.expr:
    for text in (source.strip(), f"({source}\n)" if source.strip() else ""):  # `a +\n b`
        try:
            return ast.parse(text, mode="eval").body
        except (SyntaxError, ValueError):
            continue
    raise CaseError(f"{what} is not an expression: {source!r}")


def free_names(node: ast.AST, bound: frozenset[str] = frozenset()) -> set[str]:
    """The names that code reads from outside itself, by Python's own scopes."""
    if isinstance(node, ast.Name):
        return {node.id} - bound if isinstance(node.ctx, ast.Load) else set()
    if isinstance(node, ast.Lambda):
        inner = bound | {part.arg for part in ast.walk(node.args) if isinstance(part, ast.arg)}
        return free_names(node.args, bound) | free_names(node.body, inner)
    if isinstance(node, _COMPREHENSIONS):
        found, inner = set(), bound
        for number, part in enumerate(node.generators):
            found |= free_names(part.iter, inner if number else bound)
            inner |= frozenset(bindings(part.target))
            found |= free_names(part.target, inner)
            found |= {name for test in part.ifs for name in free_names(test, inner)}
        parts = (node.key, node.value) if isinstance(node, ast.DictComp) else (node.elt,)
        return found | {name for part in parts for name in free_names(part, inner)}
    if isinstance(node, FUNCTIONS):
        body = ast.Module(node.body, [])
        shared = {name for part in ast.walk(body) if isinstance(part, (ast.Global, ast.Nonlocal))
                  for name in part.names}
        local = {name for part in node.body for name in bindings(part)} - shared
        local |= {part.arg for part in ast.walk(node.args) if isinstance(part, ast.arg)}
        outer = {name for part in (node.args, *node.decorator_list) for name in free_names(part, bound)}
        return outer | {name for part in node.body for name in free_names(part, bound | local)}
    if isinstance(node, ast.Module):  # a name is bound for the statements after it
        found = set()
        for part in node.body:
            found |= free_names(part, bound)
            bound |= frozenset(bindings(part))
        return found
    if isinstance(node, (ast.Expression, ast.expr)):
        bound |= {part.target.id for part in _own_nodes(node) if isinstance(part, ast.NamedExpr)}
    return {name for child in ast.iter_child_nodes(node) for name in free_names(child, bound)}


def _parsed(source: str) -> tuple[ast.Module | None, Problem | None]:
    """A source's tree, or None; and the problem of code too deep for the functions that walk a tree."""
    line = None
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError):
        return None, None
    except (RecursionError, MemoryError):
        tree = None
    if tree is not None:
        waiting: list[tuple[ast.AST, int, int | None]] = [(tree, 0, None)]
        while waiting:
            node, depth, line = waiting.pop()
            line = node.lineno if isinstance(node, ast.stmt) else line
            if depth > MAXIMUM_NESTING:
                break
            waiting += [(child, depth + 1, line) for child in ast.iter_child_nodes(node)]
        else:
            return tree, None
    where = f"Line {line} is" if line else "A line of your code is"
    return None, Problem("unreadable", "code", line, (
        f"{where} too long or too deeply nested to read: over a hundred steps or branches inside one another. "
        "Split it into shorter parts, or use a loop, `sum` or a dict."))


def _tree(source: str) -> ast.Module | None:
    return _parsed(source)[0]


def _own_nodes(node: ast.AST) -> Iterator[ast.AST]:
    """A statement and what it holds, less the bodies of functions, lambdas and classes."""
    yield node
    if not isinstance(node, (*DEFINITIONS, ast.Lambda)):
        for child in ast.iter_child_nodes(node):
            yield from _own_nodes(child)


def _binding_lines(body: Iterable[ast.stmt], name: str) -> list[int]:
    """Where top-level code binds or deletes `name`, once for each; a `global` in a function counts."""
    lines = []
    for node in body:
        lines += [node.lineno] * bindings(node)[name]
        lines += [part.lineno for part in _own_nodes(node) if isinstance(part, ast.Name)
                  and part.id == name and isinstance(part.ctx, ast.Del)]
        for part in ast.walk(node):
            if isinstance(part, FUNCTIONS) and any(
                    isinstance(item, ast.Global) and name in item.names for item in ast.walk(part)):
                lines += [item.lineno for item in ast.walk(part) if isinstance(item, ast.Name)
                          and item.id == name and not isinstance(item.ctx, ast.Load)]
            elif isinstance(part, _COMPREHENSIONS) and not isinstance(node, DEFINITIONS):
                lines += [item.lineno for item in ast.walk(part) if isinstance(item, ast.NamedExpr)
                          and item.target.id == name]
    return lines


def input_problems(given: str, editor: str, replace: Iterable[Replace]) -> list[Problem]:
    """Why these inputs cannot be replaced; pass every set's `replace` at once, before a Check."""
    own, unreadable = _parsed(editor)
    regions = (_tree(given), own)
    if regions[0] is None:
        raise CaseError("the Given code does not parse")
    if regions[1] is None:
        return [unreadable] if unreadable else []  # a syntax error: the run says so
    problems: dict[tuple[str, str], Problem] = {}
    for item in replace:
        names = _names(item.target)
        shown = f"`{', '.join(names)}`"
        expected = ast.dump(_expression(item.expected, "`expected`"))
        found = [(region, node) for region, tree in enumerate(regions) for node in tree.body
                 if target_names(node) == names]
        same = [(region, node) for region, node in found if ast.dump(node.value) == expected]
        if same:
            region, own = same[0]
            others = []
            for name in names:
                lines = _binding_lines(regions[1].body, name)
                if region == 1:
                    lines.remove(own.lineno)
                others += lines
            if others:
                problems.setdefault(("input-reassigned", item.target), Problem(
                    "input-reassigned", item.target, min(others),
                    f"Line {min(others)}: your code sets {shown} again or deletes it. Check gives {shown} other "
                    "values, so only the line that came with the problem may set it."))
            continue
        line = next((node.lineno for region, node in found if region == 1), None)
        where = f"Line {line}: the" if line else "The"
        state = "was changed" if found else "is missing"
        printed = f"{', '.join(names)} = {item.expected.strip()}"
        restore = f": `{printed}`" if len(printed) <= 160 and "\n" not in printed else ""
        problems.setdefault(("changed-input", item.target), Problem(
            "changed-input", item.target, line,
            f"{where} line that sets {shown} {state}. Check needs it as it came with the "
            f"problem{restore}."))
    return list(problems.values())


def _spliced(source: str, node: ast.stmt, new: str) -> str:
    """`source` with the value of the assignment `node` replaced; line numbers stay."""
    lines = source.split("\n")
    value = node.value
    text = ast.unparse(_expression(new, "an input's `source`"))
    if "\n" in text:
        raise CaseError(f"an input's `source` must fit on one line: {new!r}")
    head = lines[value.lineno - 1].encode()[:value.col_offset].decode()
    tail = lines[value.end_lineno - 1].encode()[value.end_col_offset:].decode()
    padding = "\n" * (value.end_lineno - value.lineno)
    lines[value.lineno - 1:value.end_lineno] = [f"{head}({text}{padding}){tail}"]
    return "\n".join(lines)


def replace_inputs(given: str, editor: str, replace: Iterable[Replace]) -> tuple[str, str]:
    """Both regions with a set's inputs in place; raises `InputError` with the student's words."""
    replace = list(replace)
    if problems := input_problems(given, editor, replace):
        raise InputError(problems)
    regions = [given, editor]
    for item in replace:
        names = _names(item.target)
        for region, source in enumerate(regions):
            node = next((node for node in getattr(_tree(source), "body", [])
                         if target_names(node) == names), None)
            if node is not None:
                regions[region] = _spliced(source, node, item.source)
                break
    return regions[0], regions[1]


def input_sources(given: str, editor: str, targets: Iterable[str]) -> dict[str, str]:
    """The printed right-hand side of each input: what `expected` should hold."""
    found = {}
    for target in targets:
        values = [ast.get_source_segment(source, node.value) for source in (given, editor)
                  for node in getattr(_tree(source), "body", []) if target_names(node) == _names(target)]
        if len(values) != 1:
            raise CaseError(f"the input {target!r} is assigned {len(values)} times, not once")
        found[target] = values[0]
    return found


# --- the reference program -----------------------------------------------------------------------


def _without_statements(source: str, drop: list[ast.stmt], body: list[ast.stmt]) -> str:
    """`source` without the top-level statements `drop`; every line number stays."""
    lines = source.split("\n")
    spans = {id(node): (start_line(node), node.end_lineno) for node in body}

    def shares(node: ast.stmt) -> bool:
        start, end = spans[id(node)]
        return any(other is not node and spans[id(other)][0] <= end and start <= spans[id(other)][1]
                   for other in body)

    for node in reversed(drop):
        start, end = spans[id(node)]
        blank = [""] * (end - start + 1)
        if shares(node):  # `x = 1; assert x`
            head = lines[start - 1].encode()[:node.col_offset].decode()
            tail = lines[end - 1].encode()[node.end_col_offset:].decode()
            blank[0] = f"{head}pass{tail}"
        lines[start - 1:end] = blank
    return "\n".join(lines)


def reference_program(solution: Iterable[str]) -> str:
    """The solution's code cells without top-level asserts and `np.testing.assert_*` calls."""
    source = _joined(_clean(solution))
    body = parse_code(source).body
    names = _Scope.module(body)

    def checks(node: ast.stmt) -> bool:
        if isinstance(node, ast.Assert):
            return True
        if not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)):
            return False
        return any(used.text.startswith("numpy.testing.assert_")
                   for used in names.chains(node.value.func))

    return _without_statements(source, [node for node in body if checks(node)], body)


def reference_editor(given: str, solution: Iterable[str]) -> str:
    """The reference program less the statements that the Given panel holds: what `forbid` scans."""
    source = reference_program(solution)
    body = parse_code(source).body
    left = Counter(ast.dump(node) for node in parse_code(given).body)
    drop = []
    for node in body:
        if left[ast.dump(node)] > 0:
            left[ast.dump(node)] -= 1
            drop.append(node)
    return _without_statements(source, drop, body)


# --- `n1` values ---------------------------------------------------------------------------------

MAXIMUM_VALUES = 200
MAXIMUM_FRACTIONS = 50
MAXIMUM_TEXT = 20_000
MAXIMUM_DEPTH = 10
FLOOR = decimal.Decimal("1e-9")
_EXACT = decimal.Context(prec=1500, rounding=decimal.ROUND_HALF_EVEN)
_MARGIN = decimal.Decimal("0.001")
_ROUNDOFF = decimal.Decimal("1e-12")


class Unreadable(ValueError):
    """A value that `n1` refuses; the message is written for the student."""


@dataclass(frozen=True)
class Rounding:
    decimals: int = 6
    digits: int | None = None  # significant digits; replaces `decimals`

    @classmethod
    def read(cls, raw: object) -> Rounding:
        if raw is None:
            return cls()
        if isinstance(raw, Rounding):
            return raw
        if isinstance(raw, Mapping) and len(raw) == 1:
            (key, value), = raw.items()
            low = {"decimals": 0, "digits": 1}.get(key)
            if low is not None and type(value) is int and low <= value <= 12:
                return cls(**{key: value})
        raise CaseError(f"rounding is {{decimals: 0 to 12}} or {{digits: 1 to 12}}, not {raw!r}")


@dataclass(frozen=True)
class Risk:
    kind: str  # boundary | small | precision | noise
    value: float


def _module(name: str) -> Any:
    """numpy or pandas, when something has already imported it."""
    return sys.modules.get(name)


def _missing(value: object) -> bool:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return True
    pandas, numpy = _module("pandas"), _module("numpy")
    if pandas is not None and (value is pandas.NA or value is pandas.NaT):
        return True
    return numpy is not None and isinstance(value, (numpy.datetime64, numpy.timedelta64)) and bool(
        numpy.isnat(value))


def _scalar(value: object) -> tuple[str, object] | None:
    """(class, plain Python value) of a single value, or None when it is not one."""
    numpy = _module("numpy")
    if numpy is not None and isinstance(value, numpy.ma.MaskedArray):
        raise Unreadable("This is a masked array. Give a plain array instead.")
    if _missing(value):
        return "missing", None
    if numpy is not None:
        if isinstance(value, numpy.ndarray) and value.ndim == 0 and value.dtype.names is None:
            return _scalar(value[()])
        if isinstance(value, numpy.bool_):
            return "bool", bool(value)
        if isinstance(value, numpy.datetime64):
            value = value.astype("datetime64[us]").item()
        elif isinstance(value, numpy.timedelta64):
            value = value.astype("timedelta64[us]").item()
        elif isinstance(value, numpy.integer):
            return "number", int(value)
        elif isinstance(value, numpy.floating):
            value = float(value)  # a longdouble is no float
            return ("missing", None) if math.isnan(value) else ("number", value)
        elif isinstance(value, numpy.complexfloating):
            return "complex", complex(value)
    if isinstance(value, bool):
        return "bool", value
    if isinstance(value, int):
        return "number", int(value)
    if isinstance(value, float):
        return "number", float(value)
    if isinstance(value, complex):
        return "complex", complex(value)
    if isinstance(value, (decimal.Decimal, numbers.Rational)):
        return "number", float(value)
    if isinstance(value, str):
        return "text", str(value)
    if isinstance(value, bytes):
        return "text", repr(bytes(value))
    if isinstance(value, datetime.datetime):
        if hasattr(value, "to_pydatetime"):  # a pandas Timestamp
            value = value.to_pydatetime(warn=False)
        return "text", value.isoformat()
    if isinstance(value, datetime.date):
        return "text", value.isoformat()
    if isinstance(value, datetime.timedelta):
        return "text", f"{value.total_seconds():.6f}".rstrip("0").rstrip(".") + "s"
    return None


def _sequence(value: object) -> list | None:
    """The items of a list, tuple, range, 1-d or deeper array, or pandas index; else None."""
    if isinstance(value, (list, tuple, range)):
        if len(value) > MAXIMUM_VALUES:
            raise _too_many(len(value))
        return list(value)
    if isinstance(value, (type({}.keys()), type({}.values()))):
        return _sequence(list(value))
    numpy, pandas = _module("numpy"), _module("pandas")
    if numpy is not None and isinstance(value, numpy.ndarray) and value.ndim:
        if value.dtype.names is not None:
            raise Unreadable("This is a structured array. Give a plain array instead.")
        if value.size > MAXIMUM_VALUES:
            raise _too_many(value.size, value.shape)
        return list(value)
    if pandas is not None and isinstance(value, (pandas.Index, pandas.api.extensions.ExtensionArray)):
        if len(value) > MAXIMUM_VALUES:
            raise _too_many(len(value))
        return list(value)
    return None


def _too_many(count: int, shape: tuple[int, ...] | None = None) -> Unreadable:
    size = f", in the shape {shape}" if shape and len(shape) > 1 else ""
    return Unreadable(f"This answer holds {count:,} values{size}. That is more than this part asks "
                      "for: check its shape.")


@dataclass
class _Grid:
    shape: tuple[int, ...]
    leaves: list[tuple[str, object]]


class _Writer:
    """Writes one value's n1 text, counting its numbers and noting risky ones."""

    def __init__(self, rounding: Rounding) -> None:
        self.rounding = rounding
        self.values = 0
        self.fractions = 0
        self.nodes = 0
        self.risks: list[Risk] = []

    def write(self, value: object, depth: int = 0) -> str:
        self.nodes += 1
        if depth > MAXIMUM_DEPTH or self.nodes > 20 * MAXIMUM_VALUES:
            raise Unreadable("This answer is nested too deeply to be read.")
        if value is None:
            self.count(1)
            return "None"
        if (scalar := _scalar(value)) is not None:
            self.count(1)
            return self.leaf(*scalar)
        if (grid := self.grid(value)) is not None:
            return self.grid_text(grid)
        if (items := _sequence(value)) is not None:
            return "[" + ", ".join(self.write(item, depth + 1) for item in items) + "]"
        if isinstance(value, Mapping):
            if len(value) > MAXIMUM_VALUES:
                raise _too_many(len(value))
            pairs = sorted((self.label(key), self.write(item, depth + 1))
                           for key, item in value.items())
            return "{" + ", ".join(f"{key}: {text}" for key, text in pairs) + "}"
        if isinstance(value, (set, frozenset)):
            if len(value) > MAXIMUM_VALUES:
                raise _too_many(len(value))
            return "set(" + ", ".join(sorted(self.write(item, depth + 1) for item in value)) + ")"
        if self.is_pandas(value):
            return self.pandas(value, depth)
        raise Unreadable(f"This answer is a `{type(value).__name__}`, which cannot be compared. "
                         "Give the value that the problem asks for.")

    def count(self, more: int) -> None:
        self.values += more
        if self.values > MAXIMUM_VALUES:
            raise _too_many(self.values)

    # numbers

    def leaf(self, kind: str, value: Any) -> str:
        if kind == "missing":
            return "nan"
        if kind == "number":
            return self.number(value)
        if kind == "complex":
            real, imaginary = self.number(value.real), self.number(value.imag)
            return f"{real}{'' if imaginary.startswith('-') else '+'}{imaginary}j"
        if kind == "text":
            if len(value) > MAXIMUM_TEXT:
                raise Unreadable("This text is too long to be read.")
            return json.dumps(value, ensure_ascii=False)
        return str(value)

    def number(self, value: float) -> str:
        if isinstance(value, float) and not math.isfinite(value):
            return "nan" if math.isnan(value) else "inf" if value > 0 else "-inf"
        if isinstance(value, int) and value.bit_length() > 1100:
            raise Unreadable("This answer holds a number with hundreds of digits.")
        exact = decimal.Decimal(value)
        size = abs(exact)
        if size < FLOOR:
            if size:
                self.risks.append(Risk("noise", float(value)))
            return "0"
        digits = self.rounding.digits
        power = -self.rounding.decimals if digits is None else exact.adjusted() - digits + 1
        unit = decimal.Decimal(1).scaleb(power, _EXACT)
        rest = _EXACT.remainder(_EXACT.divide(size, unit), decimal.Decimal(1))
        if abs(rest - decimal.Decimal("0.5")) < _MARGIN or (
                digits is not None and size / FLOOR - 1 < _MARGIN):
            self.risks.append(Risk("boundary", float(value)))
        elif digits is None and size < unit / 2:
            self.risks.append(Risk("small", float(value)))
        if digits is None and isinstance(value, float) and size * _ROUNDOFF > unit * _MARGIN:
            self.risks.append(Risk("precision", value))
        rounded = exact.quantize(unit, context=_EXACT)
        if not rounded:
            return "0"
        if rounded != rounded.to_integral_value(context=_EXACT):
            self.fractions += 1
            if self.fractions > MAXIMUM_FRACTIONS:
                raise Unreadable(f"This answer holds more than {MAXIMUM_FRACTIONS} decimal numbers. "
                                 "That is more than this part asks for: check its shape.")
        return format(rounded.normalize(_EXACT), "f")

    # arrays

    def grid(self, value: object) -> _Grid | None:
        """A regular array of single values, whatever holds it; None for anything else."""
        if (items := _sequence(value)) is None:
            return None
        numpy = _module("numpy")
        if numpy is not None and isinstance(value, numpy.ndarray) and (
                value.dtype != object or not value.size):
            if value.ndim > MAXIMUM_DEPTH:
                raise Unreadable("This answer is nested too deeply to be read.")
            leaves = [_scalar(item) for item in value.ravel()]
            if None in leaves:
                raise Unreadable(f"This array holds `{value.dtype}` values, which cannot be compared.")
            return _Grid(tuple(value.shape), leaves)
        return self.regular(items, 0)

    def regular(self, items: list, depth: int) -> _Grid | None:
        leaves, inner = [], None
        for item in items:
            self.nodes += 1
            if depth >= MAXIMUM_DEPTH or self.nodes > 20 * MAXIMUM_VALUES:
                raise Unreadable("This answer is nested too deeply to be read.")
            if (scalar := _scalar(item)) is not None:
                shape, found = (), [scalar]
            else:
                nested = _sequence(item)
                grid = None if nested is None else self.regular(nested, depth + 1)
                if grid is None:
                    return None
                shape, found = grid.shape, grid.leaves
                if grid.shape and not grid.leaves:  # an empty array keeps its own shape
                    shape = tuple(getattr(item, "shape", grid.shape))
            if inner is not None and shape != inner:
                return None
            inner = shape
            leaves += found
            if len(leaves) > MAXIMUM_VALUES:
                raise _too_many(len(leaves))
        return _Grid((len(items), *(inner or ())), leaves)

    def grid_text(self, grid: _Grid) -> str:
        self.count(len(grid.leaves))
        kinds = {kind for kind, _value in grid.leaves} - {"missing"}
        if not grid.leaves:
            kind = "empty"
        elif kinds <= {"number"}:
            kind = "number"
        elif kinds <= {"number", "complex"}:
            kind = "complex"
        else:
            kind = kinds.pop() if len(kinds) == 1 else "mixed"
        texts = [self.leaf("complex", complex(value)) if kind == "complex" and found == "number"
                 else self.leaf(found, value) for found, value in grid.leaves]
        for size in reversed(grid.shape[1:]):
            if size:
                texts = ["[" + ", ".join(texts[at:at + size]) + "]"
                         for at in range(0, len(texts), size)]
        return f"{kind}[{', '.join(map(str, grid.shape))}] [{', '.join(texts)}]"

    # pandas

    @staticmethod
    def is_pandas(value: object) -> bool:
        pandas = _module("pandas")
        return pandas is not None and isinstance(value, (pandas.Series, pandas.DataFrame))

    def label(self, value: object) -> str:
        """An index label, a column's name or a dict's key: it does not count as a value."""
        writer = _Writer(self.rounding)
        text = writer.write(value)
        self.risks += writer.risks
        return text

    def pandas(self, value: Any, depth: int) -> str:
        if value.size > MAXIMUM_VALUES or len(value) > MAXIMUM_VALUES:
            raise _too_many(value.size, value.shape)
        index = self.label(value.index)
        if value.ndim == 1:
            return (f"series name={self.label(value.name)} index={index} "
                    f"values={self.write(list(value), depth + 1)}")
        columns = "; ".join(self.write(list(value.iloc[:, at]), depth + 1)
                            for at in range(value.shape[1]))
        return f"frame index={index} columns={self.label(value.columns)} {{{columns}}}"


def n1(value: object, rounding: object = None) -> str:
    """The canonical text of a value (see the module's docstring); raises `Unreadable`."""
    text = _Writer(Rounding.read(rounding)).write(value)
    if len(text) > MAXIMUM_TEXT:
        raise Unreadable("This answer is too long to be read.")
    return text


def rounding_risks(value: object, rounding: object = None) -> list[Risk]:
    """The numbers of a reference value that lie too near a rounding boundary or the noise floor."""
    writer = _Writer(Rounding.read(rounding))
    writer.write(value)
    return writer.risks


# --- demanded types ------------------------------------------------------------------------------

_DTYPE = re.compile(r"(?:float|u?int|complex)\d+")
STRICT_WORDS = frozenset({"float", "integer", "int", "bool", "list", "tuple"})
KINDS = ("array", "values", "number", "bool", "text", "list", "tuple", "dict")
_WANTED = {
    "float": "a decimal number (`float`)", "integer": "a whole number (an integer type)",
    "int": "a plain Python `int`", "bool": "a truth value (`bool`)", "list": "a `list`",
    "tuple": "a `tuple`",
}


def check_strict(word: object) -> str | None:
    if word is None or (isinstance(word, str) and (word in STRICT_WORDS or _DTYPE.fullmatch(word))):
        return word
    raise CaseError(f"`strict` does not know the type {word!r}")


def _type_name(value: object) -> str:
    numpy = _module("numpy")
    if numpy is not None and isinstance(value, numpy.ndarray):
        return f"array of {value.dtype}"
    if numpy is not None and isinstance(value, numpy.generic):
        return f"numpy.{type(value).__name__}"
    return type(value).__name__


def _dtype_passes(dtype: Any, word: str) -> bool:
    kind = {"float": "f", "integer": "iu", "bool": "b", "int": ""}.get(word)
    if kind is None:
        return str(dtype) == word
    return getattr(dtype, "kind", "") in tuple(kind)


def _wrong_type(value: object, word: str, entry: bool = False) -> object:
    """The first part of `value` that does not have the demanded type, or `_FINE`."""
    numpy = _module("numpy")
    if word in ("list", "tuple"):
        return _FINE if isinstance(value, {"list": list, "tuple": tuple}[word]) else value
    if isinstance(value, Mapping):
        return next((bad for item in value.values()
                     if (bad := _wrong_type(item, word, True)) is not _FINE), _FINE)
    if isinstance(value, (list, tuple)):
        return next((bad for item in value if (bad := _wrong_type(item, word, True)) is not _FINE), _FINE)
    if numpy is not None and isinstance(value, numpy.ndarray) and value.dtype == object:
        return next((bad for item in value.ravel()
                     if (bad := _wrong_type(item, word, True)) is not _FINE), _FINE)
    if _Writer.is_pandas(value) and (value.ndim == 2 or value.dtype == object):
        columns = [value.iloc[:, at] for at in range(value.shape[1])] if value.ndim == 2 else list(value)
        return next((bad for item in columns
                     if (bad := _wrong_type(item, word, True)) is not _FINE), _FINE)
    if word == "float" and isinstance(value, float) or entry and isinstance(value, str):
        return _FINE
    if word in ("int", "integer") and isinstance(value, int) and not isinstance(value, bool):
        return _FINE
    if word == "bool" and isinstance(value, bool):
        return _FINE
    dtype = getattr(value, "dtype", None)
    if word == "float" and numpy is not None and isinstance(value, numpy.generic):
        return value  # `np.float32` is no `float`; `np.float64` passed above
    return _FINE if dtype is not None and _dtype_passes(dtype, word) else value


_FINE = object()


def type_problem(value: object, strict: str | None = None, container: str | None = None
                 ) -> tuple[str, str] | None:
    """(the type found, what to say) when a value has not the type that the statement demands."""
    numpy = _module("numpy")
    if container == "array" and not (numpy is not None and isinstance(value, numpy.ndarray)):
        found = _type_name(value)
        return found, f"This answer must be a NumPy array. Yours is a `{found}`."
    if strict is not None and (bad := _wrong_type(value, strict)) is not _FINE:
        found = _type_name(bad)
        wanted = _WANTED.get(strict, f"of the exact NumPy type `{strict}`")
        holds = "Yours is" if bad is value else "One entry of yours is"
        return found, f"This answer must be {wanted}. {holds} `{found}`."
    return None


# --- `forbid` ------------------------------------------------------------------------------------

_USUAL = {"np": "numpy", "pd": "pandas", "plt": "matplotlib.pyplot"}
_IMPORTERS = frozenset({"__import__", "importlib.import_module"})
_WORDS = {
    "for": "a `for` loop", "while": "a `while` loop",
    "comprehension": "a comprehension (a loop inside brackets)",
    "matmul": "the `@` operator", "transpose": "`.T`",
}


@dataclass(frozen=True)
class _Chain:
    """What a dotted expression refers to."""

    kind: str  # module (reached through an import) | name (bound nowhere: a builtin) | variable
    text: str


@dataclass(frozen=True)
class _Meaning:
    """One binding of a name: from `end` on it may mean any of `values`."""

    end: tuple[int, int]
    values: tuple[str | None, ...]  # an imported dotted name, or None for a variable
    certain: bool  # not under a condition or in a loop
    loops: tuple[tuple[tuple[int, int], tuple[int, int]], ...] = ()


_REGION = 10_000_000  # lines of the Given panel count as before every line of the editor


class _Scope:
    """What the names of one scope may mean at each place in it."""

    def __init__(self, parent: _Scope | None = None, node: ast.AST | None = None, *,
                 later: bool = False) -> None:
        self.parent = parent
        self.base: int = parent.base if parent else 0
        self.at = self.place(node) if node is not None else (0, 0)  # in the parent
        self.later = later  # a function's body runs after its definition, at any time
        self.names: dict[str, list[_Meaning]] = {}
        self.stars: list[str] = []

    @classmethod
    def module(cls, *bodies: list[ast.stmt]) -> _Scope:
        """The scope of a program in regions; places in it are places in the last one."""
        scope = cls()
        for number, body in enumerate(bodies):
            scope.base = number * _REGION
            scope.read(body, True, ())
        return scope

    def place(self, node: ast.AST, *, end: bool = False) -> tuple[int, int]:
        if end:
            return self.base + node.end_lineno, node.end_col_offset
        return self.base + node.lineno, node.col_offset

    def variables(self, names: Iterable[str]) -> _Scope:
        for name in names:
            self.names[name] = [_Meaning((0, 0), (None,), True)]
        return self

    def function(self, node: ast.FunctionDef | ast.AsyncFunctionDef | ast.Lambda) -> _Scope:
        """The scope inside a function."""
        inner = _Scope(self, node, later=True)
        inner.variables(part.arg for part in ast.walk(node.args) if isinstance(part, ast.arg))
        if not isinstance(node, ast.Lambda):
            inner.read(node.body, True, ())
            for part in ast.walk(node):
                if isinstance(part, (ast.Global, ast.Nonlocal)):
                    for name in part.names:
                        inner.names.pop(name, None)
        return inner

    def add(self, name: str, node: ast.AST, values: Iterable[str | None], certain: bool,
            loops: tuple) -> None:
        self.names.setdefault(name, []).append(
            _Meaning(self.place(node, end=True), tuple(values), certain, loops))

    def read(self, body: Iterable[ast.stmt], certain: bool, loops: tuple) -> None:
        """Record every binding of a block, in order."""
        for node in body:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    self.add(alias.asname or top, node, [alias.name if alias.asname else top],
                             certain, loops)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    if alias.name == "*":
                        self.stars += [node.module] if node.module and not node.level else []
                    else:
                        known = node.module and not node.level
                        self.add(alias.asname or alias.name, node,
                                 [f"{node.module}.{alias.name}" if known else None], certain, loops)
            elif isinstance(node, DEFINITIONS):
                self.add(node.name, node, [None], certain, loops)
            elif (names := target_names(node)) and len(names) == 1:  # `dot = np.dot` is an alias too
                used = self.chains(node.value)
                self.add(names[0], node, dict.fromkeys(
                    None if chain.kind == "variable" else chain.text for chain in used) or [None],
                    certain, loops)
            else:
                self.block(node, certain, loops)

    def block(self, node: ast.stmt, certain: bool, loops: tuple) -> None:
        inside = [child for child in ast.iter_child_nodes(node)
                  if isinstance(child, (ast.stmt, ast.ExceptHandler, ast.match_case))]
        whole = isinstance(node, ast.With | ast.AsyncWith)
        for child in ast.iter_child_nodes(node):
            if child not in inside:
                # A plain statement binds at its end; a header where it stands.
                head = (node if not inside else child if hasattr(child, "lineno")
                        else node.items[0].context_expr)
                for name in bindings(child):
                    self.add(name, head, [None], certain and (whole or not inside), loops)
        if isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            loops = (*loops, (self.place(node), self.place(node, end=True)))
        for child in inside:
            if isinstance(child, ast.stmt):
                self.read([child], certain and whole, loops)
                continue
            if isinstance(child, ast.ExceptHandler):
                names, head = [child.name] if child.name else [], child.type
            else:
                head = child.pattern
                names = [name for part in ast.walk(head) for name in (
                    getattr(part, "name", None), getattr(part, "rest", None)) if name]
            for name in names:
                self.add(name, head, [None], False, loops)
            self.read(child.body, False, loops)

    def find(self, name: str, place: tuple[int, int]) -> tuple[_Scope | None, list[str | None], bool]:
        """(the scope that binds a name, what it may mean at a place, whether it may be unbound)."""
        scope: _Scope | None = self
        later = False
        while scope is not None:
            if name in scope.names:
                known = sorted(scope.names[name], key=lambda meaning: meaning.end)
                before = [meaning for meaning in known if meaning.end <= place]
                sure = max((at for at, meaning in enumerate(before) if meaning.certain), default=None)
                reached = before[sure or 0:]
                reached += [meaning for meaning in known if meaning.end > place and (
                    later or any(first <= place <= last for first, last in meaning.loops))]
                values = dict.fromkeys(value for meaning in reached for value in meaning.values)
                return scope, list(values), sure is None
            place, later, scope = scope.at, later or scope.later, scope.parent
        return None, [], True

    def all_stars(self) -> list[str]:
        return self.stars + (self.parent.all_stars() if self.parent else [])

    def chains(self, node: ast.expr) -> list[_Chain]:
        """Everything that a dotted expression may refer to; empty for any other expression."""
        if isinstance(node, ast.Name):
            scope, values, unbound = self.find(node.id, self.place(node))
            found = [_Chain("module", value) if value else _Chain("variable", node.id)
                     for value in values]
            if unbound and (scope is None or scope.parent is None):
                stars = [] if hasattr(builtins, node.id) else self.all_stars()
                found += [_Chain("module", f"{module}.{node.id}") for module in stars] or [
                    _Chain("name", node.id)]
            return found or [_Chain("variable", node.id)]
        if isinstance(node, ast.Attribute):
            return [_Chain(base.kind, f"{base.text}.{node.attr}") for base in self.chains(node.value)]
        if isinstance(node, ast.Call):
            texts = [item.value for item in node.args
                     if isinstance(item, ast.Constant) and isinstance(item.value, str)]
            called = self.chains(node.func) if texts else []
            if any(chain.text in _IMPORTERS and chain.kind != "variable" for chain in called):
                return [_Chain("module", texts[0])]
            if _Chain("name", "getattr") in called and len(node.args) >= 2 and isinstance(
                    node.args[1], ast.Constant):
                return [_Chain(base.kind, f"{base.text}.{texts[0]}")
                        for base in self.chains(node.args[0])]
        return []


#: What a banned package holds and no ban means: `except np.linalg.LinAlgError` calls nothing.
_NO_TOOLS = frozenset({"numpy.linalg.LinAlgError"})


def _under(text: str, prefix: str) -> bool:
    return text == prefix or text.startswith(prefix + ".")


@dataclass(frozen=True)
class _Ban:
    word: str
    dotted: str | None  # for a call or a package: its full name
    allow: tuple[tuple[str, str], ...]  # (as written, full name)

    def hits(self, used: _Chain) -> bool:
        if self.dotted is None:
            return False
        if used.kind == "variable":
            return "." in self.word and self.dotted == self.word and _under(used.text, self.word)
        if not _under(used.text, self.dotted) or used.text in _NO_TOOLS:
            return False
        return not any(_under(used.text, full) or _under(full, used.text) and full != self.dotted
                       for _word, full in self.allow)


def _full_name(word: str, scope: _Scope) -> str:
    first, dot, rest = word.partition(".")
    _found, values, _unbound = scope.find(first, (_REGION, 0))
    meaning = next(filter(None, values), None)
    return (meaning or _USUAL.get(first, first)) + dot + rest


def forbid_errors(forbid: object) -> list[str]:
    """What is wrong with an authored `forbid` list."""
    if not isinstance(forbid, (list, tuple)):
        return ["`forbid` must be a list of {banned, scope, allow}"]
    errors = []
    for entry in forbid:
        if not isinstance(entry, Mapping) or not {"banned", "scope"} <= set(entry) <= {
                "banned", "scope", "allow"}:
            errors.append("a `forbid` entry has `banned`, `scope` and perhaps `allow`")
            continue
        banned, scope, allow = entry["banned"], entry["scope"], entry.get("allow", [])
        for word in banned if isinstance(banned, (list, tuple)) and banned else [None]:
            if not isinstance(word, str) or not _known_word(word):
                errors.append(f"`forbid` does not know the word {word!r}")
        functions = scope.get("functions") if isinstance(scope, Mapping) and len(scope) == 1 else None
        if scope != "editor" and not (isinstance(functions, (list, tuple)) and functions and all(
                isinstance(name, str) and _dotted_name(name) for name in functions)):
            errors.append("a `forbid` scope is `editor` or `{functions: [names]}`")
        if not isinstance(allow, (list, tuple)):
            errors.append("`allow` is a list of names")
        elif isinstance(banned, (list, tuple)):
            errors += [f"`allow` names {name!r}, which is not under a banned package"
                       for name in allow if not isinstance(name, str) or not any(
                           isinstance(word, str) and _under(name, word) and name != word
                           for word in banned)]
    return errors


def _dotted_name(word: str) -> bool:
    return all(part.isidentifier() and not keyword.iskeyword(part) for part in word.split("."))


def _known_word(word: str) -> bool:
    kind, colon, rest = word.partition(":")
    if not colon:
        return word in _WORDS or _dotted_name(word)
    if kind == "method":
        return rest.isidentifier()
    name, equals, value = rest.partition("=")
    return kind == "keyword" and bool(equals) and name.isidentifier() and _tree(value) is not None \
        and len(_tree(value).body) == 1 and isinstance(_tree(value).body[0], ast.Expr)


def _in_words(word: str) -> str:
    kind, colon, rest = word.partition(":")
    if word in _WORDS:
        return _WORDS[word]
    if colon:
        return f"the method `.{rest}`" if kind == "method" else f"the setting `{rest}`"
    return f"`{word}`"


def _listed(parts: Sequence[str], last: str = "and") -> str:
    return parts[0] if len(parts) == 1 else f"{', '.join(parts[:-1])} {last} {parts[-1]}"


def describe_forbid(forbid: Iterable[Mapping[str, Any]]) -> list[str]:
    """The bans in words, to show beside the editor: a line for what an entry bans, and one for each
    package of which it allows a part."""
    lines = []
    for entry in forbid:
        scope = entry["scope"]
        owners = "" if scope == "editor" else _listed([f"`{name}`" for name in scope["functions"]])
        parts = {word: [name for name in entry.get("allow", ()) if _under(name, word)] for word in entry["banned"]}
        if whole := [_in_words(word) for word, allowed in parts.items() if not allowed]:
            lines.append(f"{owners or 'Your code'} may not use {_listed(whole, 'or')}.")
        for word, allowed in parts.items():
            if allowed:
                names = _listed([f"`{name.removeprefix(f'{word}.')}`" for name in allowed])
                start = f"In {owners}, from" if owners else "From"
                lines.append(f"{start} `{word}` you may use only {names}.")
    return lines


class _Scan:
    """One `forbid` entry over some of the student's code."""

    def __init__(self, bans: list[_Ban], followed: Mapping[str, Any], module: _Scope) -> None:
        self.bans = bans
        self.followed = followed  # the student's own top-level functions, classes and lambdas
        self.module = module
        self.hits: dict[str, tuple[int, str]] = {}  # word: (line, what was written)
        self.reached: list[str] = []

    def hit(self, word: str, node: ast.AST, used: str = "") -> None:
        if any(ban.word == word for ban in self.bans):
            line = node.lineno
            if word not in self.hits or line < self.hits[word][0]:
                self.hits[word] = (line, used)

    def use(self, chain: _Chain, node: ast.AST, written: str) -> None:
        for ban in self.bans:
            if ban.hits(chain):
                self.hit(ban.word, node, ban.word if chain.text == ban.dotted else written)

    def visit(self, node: ast.AST, scope: _Scope) -> None:
        if isinstance(node, (ast.For, ast.AsyncFor)):
            self.hit("for", node)
        elif isinstance(node, ast.While):
            self.hit("while", node)
        elif isinstance(node, (ast.BinOp, ast.AugAssign)) and isinstance(node.op, ast.MatMult):
            self.hit("matmul", node)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            self.imports(node)
        elif isinstance(node, ast.Call):
            self.call(node, scope)
        if isinstance(node, _COMPREHENSIONS):
            self.hit("comprehension", node)
            inner = _Scope(scope, node)
            self.children(node, inner.variables(
                name for generator in node.generators for name in bindings(generator.target)))
        elif isinstance(node, FUNCTIONS):
            for part in (*node.decorator_list, *node.args.defaults, *filter(None, node.args.kw_defaults)):
                self.visit(part, scope)
            inner = scope.function(node)
            for part in node.body:
                self.visit(part, inner)
        elif isinstance(node, ast.Lambda):
            self.children(node, scope.function(node))
        elif isinstance(node, ast.Attribute):
            self.attribute(node, scope)
        elif isinstance(node, ast.Name):
            if isinstance(node.ctx, ast.Load):
                self.name(node, scope)
        else:
            self.children(node, scope)

    def children(self, node: ast.AST, scope: _Scope) -> None:
        for child in ast.iter_child_nodes(node):
            self.visit(child, scope)

    def name(self, node: ast.Name, scope: _Scope) -> None:
        for chain in scope.chains(node):
            self.use(chain, node, node.id)
        if node.id in self.followed and scope.find(node.id, scope.place(node))[0] is self.module:
            self.reached.append(node.id)

    def attribute(self, node: ast.Attribute, scope: _Scope) -> None:
        chains = scope.chains(node)
        for chain in chains:
            self.use(chain, node, ast.unparse(node))
        if not chains or any(chain.kind != "module" for chain in chains):
            if isinstance(node.ctx, ast.Load):
                self.hit(f"method:{node.attr}", node)
                if node.attr in ("T", "mT"):
                    self.hit("transpose", node)
            self.visit(node.value, scope)

    def call(self, node: ast.Call, scope: _Scope) -> None:
        for chain in scope.chains(node):  # `getattr(np, "dot")`, `importlib.import_module("scipy")`
            self.use(chain, node, ast.unparse(node))
        given = [(item.arg, item.value) for item in node.keywords if item.arg]
        for item in node.keywords:
            if item.arg is None and isinstance(item.value, ast.Dict):  # `**{"probability": True}`
                given += [(key.value, value) for key, value in zip(
                    item.value.keys, item.value.values, strict=True) if isinstance(key, ast.Constant)]
        for ban in self.bans:
            if ban.word.startswith("keyword:"):
                name, _equals, value = ban.word.removeprefix("keyword:").partition("=")
                wanted = ast.dump(_expression(value, "a keyword's value"))
                if any(key == name and ast.dump(found) == wanted for key, found in given):
                    self.hit(ban.word, node)

    def imports(self, node: ast.Import | ast.ImportFrom) -> None:
        if isinstance(node, ast.Import):
            names = [alias.name for alias in node.names]
        elif node.module and not node.level:
            names = [node.module if alias.name == "*" else f"{node.module}.{alias.name}"
                     for alias in node.names]
        else:
            return
        for name in names:
            self.use(_Chain("module", name), node, f"import {name}")


def _followed(body: list[ast.stmt]) -> dict[str, list[ast.AST]]:
    """The student's own top-level functions, classes and lambdas, and names for them."""
    found: dict[str, list[ast.AST]] = {}
    for node in body:
        for part in _own_nodes(node):
            if isinstance(part, DEFINITIONS):
                found.setdefault(part.name, []).append(part)
            elif isinstance(part, (ast.Assign, ast.AnnAssign)) and len(target_names(part) or []) == 1:
                holds = part.value
                wraps = isinstance(holds, ast.Call) and _last_name(holds.func) in (
                    "partial", "vectorize", "frompyfunc")  # `partial(helper, 2)`
                if wraps or isinstance(holds, (ast.Lambda, ast.Name)):
                    found.setdefault(target_names(part)[0], []).append(holds)
    return found


def _last_name(node: ast.expr) -> str:
    return getattr(node, "attr", getattr(node, "id", ""))


def _member(nodes: list[ast.AST], name: str) -> list[ast.AST]:
    return [child for node in nodes if isinstance(node, ast.ClassDef) for child in node.body
            if isinstance(child, DEFINITIONS) and child.name == name]


def forbidden(given: str, editor: str, forbid: Iterable[Mapping[str, Any]]) -> list[Problem]:
    """The bans that a student's editor breaks, one problem for each banned word."""
    forbid = list(forbid)
    if errors := forbid_errors(forbid):
        raise CaseError("; ".join(errors))
    tree, unreadable = _parsed(editor)
    panel = _tree(given)
    if tree is None:
        return [unreadable] if unreadable else []  # a syntax error: the run says so
    given_body = panel.body if panel else []
    module = _Scope.module(given_body, tree.body)
    usual = _Scope.module(given_body)
    followed = _followed(tree.body)
    problems: dict[str, Problem] = {}
    for entry in forbid:
        allow = tuple((name, _full_name(name, usual)) for name in entry.get("allow", []))
        bans = [_Ban(word, None if word in _WORDS or ":" in word else _full_name(word, usual), allow)
                for word in entry["banned"]]
        if entry["scope"] == "editor":
            work = [("", "", tree.body)]
        else:
            work = []
            for name in entry["scope"]["functions"]:
                nodes = followed.get(name.split(".")[0], [])
                for part in name.split(".")[1:]:
                    nodes = _member(nodes, part)
                work.append((name, "", nodes))
        done = set()
        while work:
            owner, helper, nodes = work.pop(0)
            scan = _Scan(bans, followed, module)
            for node in nodes:
                scan.visit(node, module)
            for word, (line, used) in scan.hits.items():
                message = _ban_message(word, line, used, owner, helper, allow)
                old = problems.get(word)
                if old is None or line < old.line:
                    problems[word] = Problem("forbidden", word, line, message)
            if not owner:
                continue
            names = scan.reached
            if "." in owner:  # `self.other` inside `Model.fit`
                parent = followed.get(owner.split(".")[0], [])
                names = names + [f".{node.attr}" for item in nodes for node in ast.walk(item)
                                 if isinstance(node, ast.Attribute) and _member(parent, node.attr)]
            for name in dict.fromkeys(names):
                own = name == owner or name.startswith(".") and owner.endswith(name)
                if not own and (owner, name) not in done:
                    done.add((owner, name))
                    found = (_member(followed.get(owner.split(".")[0], []), name[1:])
                             if name.startswith(".") else followed[name])
                    work.append((owner, name.lstrip("."), found))
    return sorted(problems.values(), key=lambda problem: (problem.line, problem.name))


def _ban_message(word: str, line: int, used: str, owner: str, helper: str,
                 allow: tuple[tuple[str, str], ...]) -> str:
    what = _in_words(word)
    if used and used != word:
        what = f"`{used}`, which is part of {what}" if not used.startswith("import ") else f"`{used}`"
    if not owner:
        text = f"Line {line}: this problem does not allow {what}."
    elif helper:
        text = f"Line {line}: `{owner}` uses `{helper}`, so `{helper}` may not use {what} either."
    else:
        text = f"Line {line}: `{owner}` may not use {what}."
    near = [name for name, _full in allow if _under(name, word)]
    return text + (f" Only {_listed([f'`{name}`' for name in near])} may be used." if near else "")


# --- cases ---------------------------------------------------------------------------------------


_REACHING = frozenset({"globals", "locals", "vars", "exec", "eval", "setattr", "delattr", "__import__",
                       "__globals__", "__dict__", "__builtins__", "__setattr__", "__delattr__", "__closure__",
                       "__code__", "__defaults__"})


def refused_names(source: str) -> list[str]:
    """The names in an author's expression or `setup` that reach around a part's own scope."""
    tree = _tree(source)
    if tree is None:
        tree = _expression(source, "this")
    used = {part.id if isinstance(part, ast.Name) else part.attr for part in ast.walk(tree)
            if isinstance(part, (ast.Name, ast.Attribute))}
    return sorted(used & _REACHING)


def _refuse(source: str, what: str) -> None:
    if names := refused_names(source):
        raise CaseError(f"{what} may not use {', '.join(f'`{name}`' for name in names)}: {source!r}")


@dataclass(frozen=True)
class Argument:
    target: str
    source: str


@dataclass(frozen=True)
class Part:
    index: int
    observe: str
    rounding: Rounding = Rounding()
    strict: str | None = None
    container: str | None = None
    raises: str | None = None
    fresh: bool = False


@dataclass(frozen=True)
class Case:
    set: int
    parts: tuple[Part, ...]
    replace: tuple[Replace, ...] = ()
    arguments: tuple[Argument, ...] = ()
    setup: str = ""

    @classmethod
    def read(cls, raw: Mapping[str, Any]) -> Case:
        """A case from its JSON form; raises `CaseError` for anything unknown."""
        _known(raw, {"set", "parts", "replace", "arguments", "setup"}, "case")
        parts = []
        for item in raw.get("parts") or []:
            _known(item, {"index", "observe", "rounding", "strict", "container", "raises", "fresh"},
                   "part")
            _expression(item["observe"], "`observe`")
            _refuse(item["observe"], "`observe`")
            if item.get("container") not in (None, "array"):
                raise CaseError(f"`container` is `array` or absent, not {item['container']!r}")
            parts.append(Part(item["index"], item["observe"], Rounding.read(item.get("rounding")),
                              check_strict(item.get("strict")), item.get("container"),
                              item.get("raises"), bool(item.get("fresh"))))
        case = cls(raw["set"], tuple(parts),
                   tuple(Replace(item["target"], item["expected"], item["source"])
                         for item in raw.get("replace") or []),
                   tuple(Argument(item["target"], item["source"])
                         for item in raw.get("arguments") or []),
                   raw.get("setup") or "")
        if type(case.set) is not int or case.set < 1:
            raise CaseError(f"a set is numbered from 1, not {case.set!r}")
        if case.replace and case.arguments:
            raise CaseError("a case has `replace` or `arguments`, not both")
        if (case.set == PRINTED_SET) != (not case.replace and not case.arguments and not case.setup):
            raise CaseError("set 1, and only set 1, is the printed data")
        for item in case.arguments:
            _names(item.target)
            _expression(item.source, "an argument")
            _refuse(item.source, "an argument")
        if _tree(case.setup) is None:
            raise CaseError("`setup` does not parse")
        _refuse(case.setup, "`setup`")
        return case


def _known(raw: object, keys: set[str], what: str) -> None:
    if not isinstance(raw, Mapping) or not set(raw) <= keys:
        extra = sorted(set(raw) - keys) if isinstance(raw, Mapping) else raw
        raise CaseError(f"a {what} does not have {extra}")


@dataclass(frozen=True)
class Submission:
    given: str
    editor: str
    placeholders: tuple[Placeholder, ...] = ()


@dataclass(frozen=True)
class Outcome:
    index: int
    status: str  # value | not-set | not-reached | error
    text: str = ""
    detail: str = ""


class Hooks:
    """How a program is run. The exporter and the runner override what they do differently."""

    #: Exceptions that end a Check; they are never graded.
    stops: tuple[type[BaseException], ...] = (KeyboardInterrupt,)

    def module(self) -> types.ModuleType:
        """The module that a program runs in: fresh for each run."""
        return types.ModuleType("__main__")

    def guard(self, stage: str, module: types.ModuleType, action: Callable[[], Any]) -> Any:
        """Call `action`, which runs student code, with its streams, folder and time budget.

        `stage` is `run` (the program) or `part` (one observation). Exceptions pass through.
        """
        before = sys.modules.get("__main__")
        sys.modules["__main__"] = module
        try:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                return action()
        finally:
            if before is not None:
                sys.modules["__main__"] = before

    def register(self, filename: str, source: str) -> None:
        """Make a source visible to tracebacks and to `inspect.getsource`."""
        linecache.cache[filename] = (len(source), None, source.splitlines(keepends=True), filename)

    def seed(self, number: int) -> None:
        random.seed(number)
        with contextlib.suppress(ImportError):
            importlib.import_module("numpy").random.seed(number)

    def ran(self, case_set: int, namespace: dict[str, Any]) -> None:
        """Called once after each run, before anything is observed; may change the globals."""

    def observed(self, case_set: int, part: Part, value: object) -> None:
        """Called with each value that is about to be written as n1 text."""


class _State:
    """What code may change in the process: the attributes of the libraries' modules and of the builtins,
    numpy's error state and print options, pandas' options, the environment, the warning filters and the
    recursion limit. A module that is loaded later stays loaded, and so do the names that
    it added to others (`_from_library`). A patch inside a class stays."""

    def __init__(self) -> None:
        self.attributes = [
            (module, dict(vars(module))) for name, module in list(sys.modules.items())
            if name.partition(".")[0] in _LIBRARIES and name.count(".") <= 1 and isinstance(module, types.ModuleType)]
        self.loaded = set(sys.modules)
        self.environ, self.filters = dict(os.environ), list(warnings.filters)
        self.limit = sys.getrecursionlimit()
        numpy = _module("numpy")
        self.numpy = None if numpy is None else (
            numpy.geterr(), numpy.geterrcall(), numpy.get_printoptions())
        self.pandas = _pandas_options()

    def restore(self) -> None:
        for module, saved in self.attributes:
            now = vars(module)
            for name in [name for name in now if name not in saved]:
                if _from_library(module, now[name], self.loaded):
                    saved[name] = now[name]  # from now on part of the clean state, as its module is
                else:
                    del now[name]
            for name, value in saved.items():
                if name not in now or now[name] is not value:
                    now[name] = value
        self.loaded |= set(sys.modules)
        if dict(os.environ) != self.environ:
            os.environ.clear()
            os.environ.update(self.environ)
        if warnings.filters != self.filters:
            warnings.filters[:] = self.filters
            warnings._filters_mutated()
        if sys.getrecursionlimit() != self.limit:
            sys.setrecursionlimit(self.limit)
        if self.numpy is not None:
            numpy = _module("numpy")
            errors, call, options = self.numpy
            numpy.seterr(**errors)
            numpy.seterrcall(call)
            if numpy.get_printoptions() != options:
                numpy.set_printoptions(**options)
        for name, value in _pandas_options().items():
            kept = self.pandas.get(name, value)
            if kept is not value and kept != value:
                _module("pandas").set_option(name, kept)


def _from_library(module: types.ModuleType, value: object, loaded: Container[str]) -> bool:
    """Whether a new name of `module` came with a module of its library that is not among the `loaded` ones of
    a snapshot, and stays: that module itself, or what loading it adds to another (`sklearn.experimental`
    does), since a second import would not add it again."""
    home = value.__name__ if isinstance(value, types.ModuleType) else getattr(value, "__module__", None)
    package = module.__name__.partition(".")[0]
    return isinstance(home, str) and home.partition(".")[0] == package and (
        home in sys.modules and home not in loaded)


def _pandas_options() -> dict[str, Any]:
    config = _module("pandas._config.config")
    return {} if config is None else {
        name: config.get_option(name) for name in config._registered_options
        if name not in config._deprecated_options}


class _NotSet(Exception):
    """The student's code gave `...` where a value is needed."""


class _Unbuilt(Exception):
    """A part's arguments or `setup` raised, so the part itself was never evaluated."""


@dataclass
class Run:
    """One finished run of a program: its globals, and why it stopped early if it did."""

    module: types.ModuleType
    editor: str
    tree: ast.Module | None
    unset: dict[str, str]  # a name with no answer yet: the open name that it waits for
    error: BaseException | None = None
    detail: str = ""
    state: _State | None = None  # the process as the run left it: each part starts from it
    own: frozenset[str] = frozenset()  # the student's own functions and classes, when the run ended

    @property
    def namespace(self) -> dict[str, Any]:
        return self.module.__dict__


def _plain_message(exc: BaseException) -> str:
    try:
        text = " ".join(str(exc).split())
    except Exception:  # noqa: BLE001 - a student's exception class may break its own text
        text = ""
    if isinstance(exc, SyntaxError):
        text = exc.msg or "invalid syntax"
    text = text if len(text) <= 300 else text[:297] + "..."
    return f"{type(exc).__name__}: {text}" if text else type(exc).__name__


def _place(exc: BaseException, *, innermost: bool = True) -> tuple[str, int] | None:
    """(file, line) of an exception in the student's or the given code."""
    if isinstance(exc, SyntaxError) and exc.filename in (EDITOR_FILE, GIVEN_FILE) and exc.lineno:
        return exc.filename, exc.lineno
    found, trace = None, exc.__traceback__
    while trace is not None:
        if trace.tb_frame.f_code.co_filename in (EDITOR_FILE, GIVEN_FILE):
            found = trace.tb_frame.f_code.co_filename, trace.tb_lineno
            if not innermost:
                return found
        trace = trace.tb_next
    return found


def _describe(exc: BaseException) -> str:
    place = _place(exc)
    where = "" if place is None else (
        f" (line {place[1]})" if place[0] == EDITOR_FILE else f" (line {place[1]} of the given code)")
    return _plain_message(exc) + where


def _is_unset(value: object) -> bool:
    if isinstance(value, (tuple, list)):
        return 0 < len(value) <= MAXIMUM_VALUES and all(item is ... for item in value)
    return value is ...


def _untouched(tree: ast.Module | None, placeholders: Iterable[Placeholder]) -> dict[str, str]:
    """The names whose starter placeholder still stands, compared by syntax tree.

    A name computed at top level from an untouched `...` or function waits for it: name -> open name.
    """
    if tree is None:
        return {}
    counts = Counter(name for node in tree.body for name in bindings(node).elements())
    changed = _changed_in_place(tree)
    unset: dict[str, str] = {}
    waits: dict[str, str] = {}
    for item in placeholders:
        starter = _tree(item.source)
        if starter is not None and isinstance(starter.body[0], DEFINITIONS):
            stub = ast.dump(starter.body[0])
            if counts[item.target] == 1 and any(ast.dump(node) == stub for node in tree.body):
                waits[item.target] = item.target
            continue
        names, value = _names(item.target), _expression(item.source, "a placeholder")
        if any(target_names(node) == names and ast.dump(node.value) == ast.dump(value)
               for node in tree.body):
            for name in names:
                if counts[name] == 1 and is_ellipsis(value):
                    waits[name] = name
                elif counts[name] == 1 and name not in changed:
                    unset[name] = name
    for node in tree.body:
        open_name = next((waits[name] for name in sorted(loaded_names(node)) if name in waits), None)
        if open_name and isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            waits |= {name: open_name for name in bindings(node)
                      if counts[name] == 1 and name not in waits}
    return unset | waits


def _changed_in_place(tree: ast.Module) -> set[str]:
    """The names that code may change without binding them: `x[0] = 1`, `x.append(1)`."""
    changed = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Subscript, ast.Attribute)) and not isinstance(node.ctx, ast.Load):
            base = node.value
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            base = node.func.value
        else:
            continue
        while isinstance(base, (ast.Subscript, ast.Attribute)):
            base = base.value
        if isinstance(base, ast.Name):
            changed.add(base.id)
    return changed


# --- one part ------------------------------------------------------------------------------------


def _bound_within(node: ast.AST) -> set[str]:
    """The names that an expression binds itself: lambda arguments, comprehensions and `:=`."""
    found = {part.arg for part in ast.walk(node) if isinstance(part, ast.arg)}
    return found | {part.id for part in ast.walk(node)
                    if isinstance(part, ast.Name) and isinstance(part.ctx, ast.Store)}


_CHANGING_FUNCTIONS = frozenset({"put", "put_along_axis", "place", "putmask", "copyto", "fill_diagonal",
                                 "seterr", "set_printoptions", "set_option", "shuffle", "seed"})
_PURE_METHODS = frozenset({
    "all", "any", "argmax", "argmin", "argsort", "astype", "conj", "copy", "count", "cumprod", "cumsum",
    "diagonal", "dot", "flatten", "get", "index", "item", "items", "join", "keys", "lower", "max", "mean",
    "min", "nonzero", "prod", "ptp", "ravel", "repeat", "replace", "reshape", "round", "split", "squeeze",
    "startswith", "std", "strip", "sum", "swapaxes", "take", "to_dict", "to_list", "to_numpy", "tolist",
    "trace", "transpose", "upper", "values", "var"})


class _Calls(ast.NodeTransformer):
    """Finds the calls of the student's own code in an `observe` expression.

    Each becomes `__student_call__(key, lambda: call)`. The key is None when the part must make the
    call itself.
    """

    HOOK = "__student_call__"

    def __init__(self, root: ast.expr, namespace: Mapping[str, Any], own: set[str], fresh: bool,
                 context: str) -> None:
        self.context = context  # the case's arguments and `setup`
        self.root, self.namespace, self.own, self.fresh = root, namespace, own, fresh
        self.inner = _bound_within(root)
        self.loads = Counter(node.id for node in ast.walk(root) if isinstance(node, ast.Name))
        # Another use of the student's code, or of an object of its classes, may change what a call reads.
        classes = tuple(value for name in own if isinstance(value := namespace.get(name), type))
        self.others = sum(count for name, count in self.loads.items()
                          if name in own or isinstance(namespace.get(name), classes)) > 1
        self.others = self.others or not all(
            self.is_call(node) or self.is_pure(node) for node in ast.walk(root) if isinstance(node, ast.Call))

    def identity(self, call: str, names: list[str]) -> str | None:
        """A call with the values that it reads; None when they cannot be told apart."""
        values = [(name, self.namespace.get(name)) for name in names]
        plain = [(name, value) for name, value in values
                 if not callable(value) and not isinstance(value, types.ModuleType)]
        try:
            read = pickle.dumps(plain)
        except Exception:  # noqa: BLE001 - whatever cannot be written down is not shared
            return None
        return f"{call}|{hashlib.sha256(self.context.encode() + read).hexdigest()}"

    def is_pure(self, node: ast.Call) -> bool:
        """Whether a call beside the student's changes nothing: numpy, pandas, a builtin, a safe method."""
        if any(item.arg in ("out", "inplace", None) for item in node.keywords):
            return False
        function = node.func
        if isinstance(function, ast.Lambda):
            return True  # its body is looked at as well
        if isinstance(function, ast.Name):
            return (function.id not in self.namespace and function.id not in self.inner
                    and hasattr(builtins, function.id) and function.id not in ("next", "input", "open"))
        if not isinstance(function, ast.Attribute):
            return False
        root: ast.expr = function
        while isinstance(root, ast.Attribute):
            root = root.value
        module = self.namespace.get(root.id) if isinstance(root, ast.Name) else None
        if isinstance(module, types.ModuleType) and root.id not in self.inner:
            return (module.__name__.partition(".")[0] in ("numpy", "pandas") and ".random." not in (
                f"{ast.unparse(function)}.") and function.attr not in _CHANGING_FUNCTIONS)
        return function.attr in _PURE_METHODS

    def is_call(self, node: ast.Call) -> bool:
        if isinstance(node.func, ast.Name):
            return node.func.id in self.own
        root: ast.expr = node
        while isinstance(root, (ast.Call, ast.Attribute)):  # `Model(4).fit(X)`
            root = root.func if isinstance(root, ast.Call) else root.value
        return isinstance(root, ast.Name) and root.id in self.own and isinstance(
            self.namespace.get(root.id), type)

    def visit_Call(self, node: ast.Call) -> ast.AST:
        if not self.is_call(node):
            return self.generic_visit(node)
        key: str | None = ast.dump(node)
        used = Counter(item.id for item in ast.walk(node) if isinstance(item, ast.Name))
        read_again = any(self.loads[name] > count and not callable(self.namespace.get(name))
                         and not isinstance(self.namespace.get(name), types.ModuleType)
                         for name, count in used.items())
        if self.fresh or self.others or read_again or set(used) & self.inner:
            key = None
        else:
            key = self.identity(key, sorted(used))
        arguments = ast.arguments(posonlyargs=[], args=[], kwonlyargs=[], kw_defaults=[], defaults=[])
        return ast.Call(ast.Name(self.HOOK, ast.Load()),
                        [ast.Constant(key), ast.Lambda(arguments, node)], [])


class Session:
    """One submission's Check: its runs, and the outcomes of its cases."""

    def __init__(self, submission: Submission, hooks: Hooks | None = None) -> None:
        self.submission = submission
        self.hooks = hooks or Hooks()
        self._printed: Run | None = None
        self._clean: _State | None = None  # the process before the last run began
        self._answers = {name for item in submission.placeholders for name in _names(item.target)}

    def problems(self, cases: Iterable[Case], forbid: Iterable[Mapping[str, Any]] = ()) -> list[Problem]:
        """Why a Check does not start: every set's inputs first, then the bans."""
        given, editor = self.submission.given, self.submission.editor
        return input_problems(given, editor, [item for case in cases for item in case.replace]) or (
            forbidden(given, editor, forbid))

    def case(self, case: Case) -> Iterator[Outcome]:
        """The outcome of each part, in order; raises `InputError` when an input was changed, before the
        run, or after it when the program put the printed values back."""
        yield from self.grade(self.start(case), case)

    def start(self, case: Case) -> Run:
        """The case's run: its own when it replaces inputs, else the one on the printed data."""
        return self._run(case.set, case.replace) if case.replace else self._printed_run()

    def grade(self, run: Run, case: Case, shared: dict[str, tuple[str, Any]] | None = None
              ) -> Iterator[Outcome]:
        """The outcomes of a case on a finished run. `shared` holds the calls made for it so far."""
        shared = {} if shared is None else shared
        for part in case.parts:
            yield self._part(run, case, part, shared)

    def scope(self, run: Run, case: Case) -> dict[str, Any]:
        """The globals of a run with a case's arguments and `setup`: what `observe` sees.

        A builtin's name is the real builtin there, though a student may write `sum = 0`; the student's
        own functions still see their own. Only a name with a placeholder is the student's answer."""
        scope = {name: value for name, value in run.namespace.items() if not self._is_builtin(name)}
        build = "".join(f"{', '.join(_names(item.target))} = ({item.source.strip()}\n)\n"
                        for item in case.arguments)
        for name, source in (("<arguments>", build), ("<setup>", case.setup)):
            exec(compile(source, name, "exec", dont_inherit=True), scope)  # noqa: S102
        return scope

    def _is_builtin(self, name: str) -> bool:
        return name in _BUILTINS and name not in self._answers

    def presence(self, checks: Iterable[Mapping[str, str]]) -> list[Outcome]:
        """One outcome for each required answer that is not scored: is it set, and of its kind?"""
        run = self._printed_run()
        found = []
        for index, check in enumerate(checks):
            name, kind = check["name"], check["kind"]
            if kind not in KINDS:
                raise CaseError(f"a presence check does not know the kind {kind!r}")
            outcome = self._readiness(run, index, [name])
            if outcome is None:
                try:
                    value = run.namespace.get(name)
                    outcome = Outcome(index, "value", "set") if _has_kind(value, kind) else Outcome(
                        index, "error", "", f"`{name}` must be {_KIND_WORDS[kind]}. Yours is "
                        f"`{_type_name(value)}`.")
                except Unreadable as exc:
                    outcome = Outcome(index, "error", "", str(exc))
                except Exception as exc:  # noqa: BLE001 - an object of the student's own class
                    outcome = Outcome(index, "error", "", _describe(exc))
            found.append(outcome)
        return found

    # the program

    def _printed_run(self) -> Run:
        if self._printed is None:
            self._printed = self._run(PRINTED_SET, ())
        return self._printed

    def _run(self, case_set: int, replace: tuple[Replace, ...]) -> Run:
        given, editor = replace_inputs(self.submission.given, self.submission.editor, replace)
        if self._clean is not None:
            self._clean.restore()
        module = self.hooks.module()
        tree = _tree(editor)
        run = Run(module, editor, tree, _untouched(tree, self.submission.placeholders))
        self.hooks.register(GIVEN_FILE, given)
        self.hooks.register(EDITOR_FILE, editor)

        def program() -> None:
            for filename, source in ((GIVEN_FILE, given), (EDITOR_FILE, editor)):
                exec(compile(source, filename, "exec", dont_inherit=True),  # noqa: S102 - the point
                     run.namespace)

        self.hooks.seed(case_set)
        self._clean = _State()
        real = dict(vars(builtins))  # as the hooks may have changed them: a runner has its own `input`
        try:
            self.hooks.guard("run", module, program)
        except self.hooks.stops:
            self._clean.restore()
            raise
        except SystemExit as exc:
            if exc.code not in (None, 0):
                run.error = exc
        except BaseException as exc:  # noqa: BLE001 - whatever a program raises is graded
            run.error = exc
        vars(builtins).update(real)  # a program may have put its own in their place
        run.state = _State()
        self._clean.restore()
        self._refuse_restored(run, replace)
        if run.error is not None:
            run.detail = self._stopped(run)
        run.own = _own_names(run.namespace)
        self.hooks.ran(case_set, run.namespace)
        return run

    @staticmethod
    def _refuse_restored(run: Run, replace: tuple[Replace, ...]) -> None:
        """Raises `InputError` when a replaced input holds its printed value again after the run.

        Only a value that can be changed in place, and whose printed source stands on its own (it reads
        nothing but modules and builtins), can be compared. Work in place that ends elsewhere is fine."""
        modules = {name: value for name, value in run.namespace.items() if isinstance(value, types.ModuleType)}
        for item in replace:
            names = _names(item.target)
            sources = [_expression(text, "an input") for text in (item.expected, item.source)]
            if any(free_names(node) - {*modules, *_BUILTINS} for node in sources):
                continue
            pairs: list[tuple[str, Any, Any]] = []
            with contextlib.suppress(Exception):  # the run itself says what is wrong
                printed, other = (eval(compile(ast.Expression(node), "<input>", "eval"), dict(modules))
                                  for node in sources)
                pairs = [(names[0], printed, other)] if len(names) == 1 else list(
                    zip(names, printed, other, strict=True))
            for name, old, new in pairs:
                if name in run.namespace and _same_data(run.namespace[name], old) and not _same_data(new, old):
                    raise InputError([Problem("input-reassigned", item.target, None, (
                        f"Your code puts the printed values back into `{name}`. Check gives `{name}` other "
                        "values, so work with the ones that your code finds there."))])

    @staticmethod
    def _stopped(run: Run) -> str:
        """Why the program ended early; an open line is named instead of its error."""
        if isinstance(run.error, NotImplementedError) and (last := _place(run.error)):
            return f"Your program stopped at line {last[1]}: this function is not written yet."
        place = _place(run.error, innermost=False)
        if place is not None and place[0] == EDITOR_FILE and run.tree is not None:
            node = next((node for node in run.tree.body
                         if start_line(node) <= place[1] <= node.end_lineno), None)
            if node is not None:
                reads = [name for name in sorted(loaded_names(node))
                         if _is_unset(run.namespace.get(name))]
                open_names = [name for name in target_names(node) or [] if run.unset.get(name) == name]
                if names := open_names or reads:
                    verb = "is" if len(names) == 1 else "are"
                    return (f"Your program stopped at line {place[1]}: "
                            f"{_listed([f'`{name}`' for name in names])} {verb} not set yet.")
        return f"Your program stopped before this part. {_describe(run.error)}"

    # one part

    def _readiness(self, run: Run, index: int, names: Iterable[str], bound: Iterable[str] = ()
                   ) -> Outcome | None:
        """The outcome of a part that reads a name with no value yet, or None."""
        names = [name for name in names if name not in bound and not self._is_builtin(name)]
        for name in names:
            if name in run.unset or _is_unset(run.namespace.get(name)):
                return Outcome(index, "not-set", "", f"`{run.unset.get(name, name)}` is not set yet.")
        for name in names:
            if name not in run.namespace:
                if run.error is not None:
                    return Outcome(index, "not-reached", "", run.detail)
                return Outcome(index, "not-set", "", f"`{name}` is not set yet.")
        return None

    def _part(self, run: Run, case: Case, part: Part, shared: dict[str, tuple[str, Any]]) -> Outcome:
        tree = _expression(part.observe, "`observe`")
        bound = {name for item in case.arguments for name in _names(item.target)}
        setup = ast.parse(case.setup)
        bound |= {name for node in setup.body for name in bindings(node)}
        reads = free_names(tree)
        if reads & bound:  # what builds them may read the student's names as well
            sources = [_expression(item.source, "an argument") for item in case.arguments]
            reads |= {name for node in (*sources, setup) for name in free_names(node)}
        shown = [node.id for node in sorted(
            (node for node in ast.walk(tree) if isinstance(node, ast.Name)),
            key=lambda node: (node.lineno, node.col_offset)) if node.id in reads]
        ordered = list(dict.fromkeys([*shown, *sorted(reads)]))  # the same in every process
        if (early := self._readiness(run, part.index, ordered, bound)) is not None:
            return early

        def observe() -> object:
            try:
                scope = self.scope(run, case)
            except (*self.hooks.stops, NotImplementedError):
                raise
            except BaseException as exc:
                raise _Unbuilt from exc
            calls = _Calls(tree, scope, {name for name in run.own - bound if name in scope}, part.fresh,
                           f"{case.arguments!r}{case.setup!r}")
            body = calls.visit(copy.deepcopy(tree))
            scope[_Calls.HOOK] = _sharing(shared, self.hooks.stops)
            code = ast.fix_missing_locations(ast.Expression(body))
            return eval(compile(code, "<observe>", "eval", dont_inherit=True), scope)

        if run.state is not None:
            run.state.restore()
        self.hooks.seed(case.set)
        try:
            with _isolated(run):
                return self.hooks.guard("part", run.module, lambda: self._written(case, part, observe))
        except self.hooks.stops:
            raise
        except _NotSet:
            return Outcome(part.index, "not-set", "", "Your code gives `...` here: it is not finished yet.")
        except NotImplementedError:
            return Outcome(part.index, "not-set", "", "This function is not written yet.")
        except Unreadable as exc:
            return Outcome(part.index, "error", "", str(exc))
        except _Unbuilt as exc:
            return Outcome(part.index, "error", "",
                           f"Check could not prepare this part. {_describe(exc.__cause__)}")
        except BaseException as exc:  # noqa: BLE001 - whatever a part raises is its outcome
            return Outcome(part.index, "error", "", _describe(exc))
        finally:
            if self._clean is not None:
                self._clean.restore()

    def _written(self, case: Case, part: Part, observe: Callable[[], object]) -> Outcome:
        if part.raises is not None:
            try:
                value = observe()
            except (*self.hooks.stops, _NotSet, _Unbuilt):
                raise
            except BaseException as exc:
                names = [kind.__name__ for kind in type(exc).__mro__]
                if part.raises in names:
                    return Outcome(part.index, "value", part.raises)
                if isinstance(exc, NotImplementedError):
                    raise
                return Outcome(part.index, "value", names[0], _describe(exc))
            if _is_unset(value):
                raise _NotSet
            return Outcome(part.index, "value", "no exception", "Your code raised no exception here.")
        value = observe()
        if _is_unset(value):
            raise _NotSet
        self.hooks.observed(case.set, part, value)
        text = n1(value, part.rounding)
        if (wrong := type_problem(value, part.strict, part.container)) is not None:
            return Outcome(part.index, "value", f"!{wrong[0]} {text}", wrong[1])
        return Outcome(part.index, "value", text)


def _same_data(one: object, two: object) -> bool:
    """Whether two arrays, tables or containers hold the same; False when they cannot be compared."""
    numpy, pandas = _module("numpy"), _module("pandas")
    try:
        if pandas is not None and isinstance(one, (pandas.DataFrame, pandas.Series)):
            return type(one) is type(two) and bool(one.equals(two))
        if numpy is not None and (isinstance(one, numpy.ndarray) or isinstance(two, numpy.ndarray)):
            return bool(numpy.array_equal(one, two))
        return bool(one == two)
    except Exception:  # noqa: BLE001 - whatever does not compare is not the same
        return False


def _own_names(namespace: Mapping[str, Any]) -> frozenset[str]:
    """The student's own functions and classes, by name."""
    return frozenset(
        name for name, value in namespace.items()
        if (isinstance(value, types.FunctionType)
            and value.__code__.co_filename in (EDITOR_FILE, GIVEN_FILE))
        or (isinstance(value, type) and value.__module__ == namespace.get("__name__")))


def _copies(space: Mapping[str, Any], memo: dict[int, Any]) -> dict[str, Any]:
    """Copies of a program's data: one object under two names, and an array's views, stay so."""
    numpy = _module("numpy")
    if numpy is not None:
        for value in space.values():
            if type(value) is numpy.ndarray:
                with contextlib.suppress(TypeError, ValueError):  # then the view is copied alone
                    _copy_array(numpy, value, memo)
    return {name: _copied(value, memo) for name, value in space.items()
            if not name.startswith("__") and not isinstance(value, types.ModuleType)}


def _copy_array(numpy: Any, array: Any, memo: dict[int, Any]) -> None:
    """Put a copy of `array` in `memo`; a view becomes the same view of its base's copy."""
    base = array.base
    plain = type(base) is numpy.ndarray and not array.dtype.hasobject and not base.dtype.hasobject
    if id(array) in memo or not plain or not (base.flags.c_contiguous or base.flags.f_contiguous):
        return
    if not array.size:
        return
    if id(base) not in memo:
        memo[id(base)] = base.copy(order="K")
    copied = memo[id(base)]
    memory = (copied if copied.flags.c_contiguous else copied.T).reshape(-1).view("u1")
    offset = array.__array_interface__["data"][0] - base.__array_interface__["data"][0]
    view = numpy.ndarray(array.shape, array.dtype, memory, offset, array.strides)
    view.flags.writeable = array.flags.writeable
    memo[id(array)] = view


def _copied(value: object, memo: dict[int, Any]) -> object:
    try:
        return copy.deepcopy(value, memo)
    except Exception:  # noqa: BLE001 - an open file, a generator: the part reads the original
        return value


@contextlib.contextmanager
def _isolated(run: Run) -> Iterator[None]:
    """Let a part work on copies of the program's data, and put everything back after it."""
    space, memo = run.namespace, {}
    before = dict(space)
    kept: list[tuple[Any, str, Any]] = []

    def swap(owner: Any, key: str, value: Any) -> None:
        with contextlib.suppress(AttributeError, TypeError):  # a member of an Enum
            setattr(owner, key, _copied(value, memo))
            kept.append((owner, key, value))

    try:
        space.update(_copies(space, memo))
        waiting = [space[name] for name in run.own if name in space]
        seen: set[int] = set()
        while waiting:
            owner = waiting.pop()
            owner = getattr(owner, "__func__", owner)  # a static or class method
            if id(owner) in seen:
                continue
            seen.add(id(owner))
            if (isinstance(owner, types.FunctionType)
                    and owner.__code__.co_filename not in (EDITOR_FILE, GIVEN_FILE)):
                waiting.append(getattr(owner, "__wrapped__", None))  # a wrapper keeps its own state
            elif isinstance(owner, types.FunctionType):
                for key in ("__defaults__", "__kwdefaults__"):
                    swap(owner, key, getattr(owner, key))
                for key, value in list(owner.__dict__.items()):
                    swap(owner, key, value)
                for cell in owner.__closure__ or ():
                    with contextlib.suppress(ValueError):  # a cell that is still empty
                        waiting.append(cell.cell_contents)
                        swap(cell, "cell_contents", cell.cell_contents)
            elif isinstance(owner, type) and owner.__module__ == before.get("__name__"):
                for key, value in list(vars(owner).items()):
                    if callable(getattr(value, "__func__", value)):
                        waiting.append(value)
                    elif isinstance(value, property):
                        waiting += [value.fget, value.fset]
                    elif not key.startswith("__") and not hasattr(value, "__get__"):
                        swap(owner, key, value)
        yield
    finally:
        space.clear()
        space.update(before)
        for owner, key, value in kept:
            setattr(owner, key, value)


def _sharing(shared: dict[str, tuple[str, Any]], stops: tuple[type[BaseException], ...]
             ) -> Callable[[str | None, Callable[[], Any]], Any]:
    def call(key: str | None, action: Callable[[], Any]) -> Any:
        if key is not None and key in shared:
            state, kept = shared[key]
            if state == "raised":
                raise kept
            return copy.deepcopy(kept)
        try:
            value = action()
        except stops:
            raise
        except BaseException as exc:
            if key is not None:
                shared[key] = ("raised", exc)
            raise
        if value is ...:
            raise _NotSet
        if key is not None:
            with contextlib.suppress(Exception):  # a generator has no copy: each part calls
                shared[key] = ("value", copy.deepcopy(value))
        return value

    return call


_KIND_WORDS = {
    "array": "a NumPy array", "values": "an array, a Series or a list of values", "number": "a number", "bool": "`True` or `False`", "text": "text",
    "list": "a list", "tuple": "a tuple", "dict": "a dict",
}


def _has_kind(value: object, kind: str) -> bool:
    plain = {"list": list, "tuple": tuple, "dict": dict, "text": str}.get(kind)
    if plain is not None:
        return isinstance(value, plain)
    if kind == "array":
        numpy = _module("numpy")
        return numpy is not None and isinstance(value, numpy.ndarray)
    if kind == "values":  # in whatever holds them, one or more, but no nested ones in a list
        numpy, pandas = _module("numpy"), _module("pandas")
        if type(value) in (list, tuple):
            return 0 < len(value) <= 100 * MAXIMUM_VALUES and all(_scalar(item) is not None for item in value)
        return (numpy is not None and isinstance(value, numpy.ndarray) and value.ndim > 0 and value.size > 0) or (
            pandas is not None and isinstance(value, (pandas.Series, pandas.Index)) and len(value) > 0)
    scalar = _scalar(value)
    if kind == "number":
        return value is not None and scalar is not None and (
            scalar[0] == "number" or isinstance(value, float))
    return scalar is not None and scalar[0] == "bool"


def evaluate(submission: Submission, cases: Iterable[Case | Mapping[str, Any]],
             hooks: Hooks | None = None) -> Iterator[tuple[int, Outcome]]:
    """(set, outcome) for every part of every case; raises `InputError` as `Session.case` does."""
    session = Session(submission, hooks)
    read = [case if isinstance(case, Case) else Case.read(case) for case in cases]
    if problems := session.problems(read):
        raise InputError(problems)
    for case in read:
        for outcome in session.case(case):
            yield case.set, outcome
