"""`cases.yaml`: the inputs that Check grades a student's program on, and the rules they must pass.

Plan aio-006 Phase B; design 019 D3 to D5 and D11. A unit's `cases.yaml` stands beside `practice/`. It
holds only what the audit table (`curriculum/parity-audit.yaml`) does not. Forms, parts, flags, bans,
checklists, presence checks and surviving mutants are read from the table, so nothing is written twice.
How a program is run and a value compared is in `case_program.py`.

Each item is checked in a process of its own, which leads its own process group. When it takes longer
than its deadline, or ends, the whole group is killed, so nothing that a program starts or catches can
hold up the check.

    py4kids-tools aio --book aio-ml cases-check                 every unit that has a cases.yaml
    py4kids-tools aio --book aio-ml cases-check --unit F1       one unit
    py4kids-tools aio --book aio-ml cases-check --item F1-p03   one item
    py4kids-tools aio --book aio-ml cases-check --every-unit    also what the other units' rows give away
    AIO_CASES_JOBS=1 py4kids-tools aio ...                      one item at a time (default: up to 4)

The file
========

    cases_version: 1
    unit: F1-scientific-python    # as in the unit's manifest.yaml
    complete: true                # every scored item of the unit is here; absent until it is so
    items:
      F1-p03:
        sets:
        - {a: 'np.array([1.0, 6.0])', b: 'np.array([0.5, 4.0])', weights: 'np.array([2.5])'}
        - ...
        rounding: {decimals: 4}
        require: ['abs(gap) > 0.05']
        unreachable:
        - {at: '7:3', reason: The branch guards against an input that the statement excludes.}

- `sets`: one mapping for each of the row's `sets`, from a target to the source of its new value. In a
  `program` item the targets are the row's `vary`. In an `expression` item they are the names that
  `observe` reads as arguments. The printed data is set 1 and is not written; these are sets 2, 3, ...
  A `single_set` item has no `sets`; its entry may be `{}`.
- `rounding`: `{decimals: 0 to 12}` or `{digits: 1 to 12}` for the item, or a mapping from a part's
  `what` to one of these. The default is six decimals.
- `setup`: `expression` items only. Statements run after the arguments of a set, for what one
  expression cannot build.
- `require`: the conditions that the row's `note` puts on the inputs, as expressions that must be true
  on the reference in every substituted set (and in the printed set of a `program` item). In Sets B
  and C they may not say which of two results is the larger: `abs(a - b) > 0.05`, not `a < b`, nor
  `a > 0` beside `b < 0`, nor `max(a, b) == a`. The check knows these forms only; a reviewer reads each.
- `observe`, `setup` and `require` may not reach around their scope: no `globals`, `locals`, `vars`,
  `exec`, `eval`, `setattr`, `delattr` or `__import__`.
- `unreachable`: statements of the solution that no case can run, `cell:line` or `cell:line-line` in
  the solution notebook (cells counted from 0, lines from 1), each with a reason. A range may hold no
  statement that runs.
- `same_number`: a reviewed reason why a small whole number in the sets may equal a named answer of the
  printed problem. Without it that is an error in Sets B and C: the page would show the answer.

`try-its:` and `try-its-complete:` hold the unit's in-class Try-its (plan aio-007). Their entries, and the
rules beyond those below, are described in `aio_tools/tryits.py`; `--item` takes a Try-it's id too.

`cases.yaml` is public like the table. Phase C keeps `require`, `unreachable`, `combinations` and
`survives` out of the bundle.

The checks
==========

Every item: the reference runs without an error; every part has a value, with no complaint about its
type and `True` for a predicate; no number at a rounding boundary, lost under half a unit, or too large
for its decimals; every set unlike every other; every varied input read; every part but a predicate or
a `raises` not the same in all its sets; every line run or listed as `unreachable`; the same outcomes
forwards, in reverse and each set alone.

- **Bans** may hit neither the reference's own editor region nor the untouched starter's.
- **Lists:** the parts are graded again with each array that the student makes, or a function returns,
  turned into nested lists, in every set. A part must still pass unless it has `container: array` (allowed only where
  the statement speaks of an array, a shape or a dtype) or demands a dtype such as `float64`.
- **Builtins:** each part is graded again with every builtin that it reads bound to 0 in the student's
  program (`sum = 0`).
- **Mutants:** each part is graded with a wrong value for each result and function it reads, one at a
  time: `zeros`, `ones`, `shifted` (one more), `reversed`, and for a function `first-argument`. A mutant
  that equals the right value or has another type is not tried. One that no set rejects must be in the
  row's `survives`, as `<name>.<mutant>`, and nothing else may be.
- **Mistakes:** `aio_tools/tests/mistakes/<unit>.py` holds `MISTAKES`, from an item to a list of
  `(what is wrong, text in the reference, its replacement)`. Each must change the value of some part.
  The file is read, never run, and the exporter never opens it.
- **Independent solutions:** `aio_tools/tests/independent/<unit>.py` holds `SOLUTIONS`, from an item to a
  list of `(whose, code)`. The code is what a student types below the item's Given code. Each must break
  no ban, pass every part and give every answer that has a `presence`. It runs in the practice folder.

Sets B and C also:

- under the printed data a part is a predicate, a `raises`, or an array of at least eight numbers, of
  which eight are not whole or whose row estimates `combinations` of 1e9 or more;
- under other data a single number is flagged `scalar`, and a label, a truth value or fewer than eight
  numbers `enumerable` when at most one of these is not whole, unless `combinations` says otherwise (a
  number that is not whole stands for about a million guesses, so two pass 1e9);
- in every set each varied input, name by name, differs from its printed value, and each argument from
  every array, table or list that the statement gives. Values are compared, so a copy counts. An item
  whose substituted parts are all predicates is exempt;
- no `observe` holds an expression over the statement's own names whose value is a named answer, unless
  the statement prints it; and no predicate reads an answer with few plausible values (a whole number, a
  label, a truth value, whole numbers under 100 in an array), under the printed data or, in a `program`
  item, under any, unless the part gives the reviewed reason in `property`;
- no field holds anything that is in the solution and not in the statement (`find_leaks`). A whole
  number under 100 in `sets` is data, or a seed, and is let through, unless it equals a named answer of
  the printed problem.

Four WARNINGs never fail: a printed input that is a ranking, 1 to n in some order, since ranking another
set in place gives the same numbers, which `case_program` takes for the printed values put back; two results of an item, or two entries of a returned tuple or dict, that are
equal in some set, because a program that swaps them would pass there; and a `checklist` answer that
opens with a result's name that no part reads and has no `presence`. The last says that the book's `test_cases` flag is off.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import itertools
import math
import multiprocessing
import os
import re
import shutil
import signal
import sys
import tempfile
import time
import types
import warnings
from collections import Counter
from collections.abc import Callable, Iterable, Iterator, Mapping
from dataclasses import dataclass, field
from multiprocessing.connection import Connection, wait
from pathlib import Path
from typing import Any

import yaml

from aio_tools import case_program as cp
from aio_tools import parity_audit as audit
from aio_tools.model import Report
from tools.books import book_flag

NAME = "cases-check"
FILE = "cases.yaml"
FOLDER_PREFIX = "aio-cases-"
VERSION = 1
MISTAKES = Path("aio_tools/tests/mistakes")
INDEPENDENT = Path("aio_tools/tests/independent")
FILE_KEYS = {"cases_version", "unit", "complete", "items", "try-its", "try-its-complete"}
ENTRY_KEYS = {"sets", "rounding", "setup", "require", "unreachable", "same_number"}
MINIMUM_NUMBERS = 8
MINIMUM_COMBINATIONS = 1e9
JOBS_VARIABLE = "AIO_CASES_JOBS"
MAXIMUM_JOBS = 4
TIMEOUT = 120  # seconds for one item, all its checks together
_ARRAY_WORDS = re.compile(r"\b(?:array|ndarray|shape|dtype)s?\b", re.IGNORECASE)


class CasesError(ValueError):
    """A `cases.yaml` that cannot be read."""


# --- the file --------------------------------------------------------------------------------------


@dataclass(frozen=True)
class UnitCases:
    unit: str
    folder: Path
    complete: bool
    items: dict[str, dict[str, Any]]
    try_its: dict[str, dict[str, Any]] = field(default_factory=dict)  # aio_tools/tryits.py
    try_its_complete: bool = False


def load_cases(path: Path) -> UnitCases:
    """A unit's `cases.yaml`, checked for its shape; raises `CasesError`."""
    try:
        raw = yaml.load(path.read_text(encoding="utf-8"), Loader=audit._StrictLoader)
    except (OSError, UnicodeDecodeError, yaml.YAMLError) as exc:
        raise CasesError(f"cannot read the file: {exc}") from exc
    if not isinstance(raw, dict) or not {"cases_version", "unit", "items"} <= set(raw) <= FILE_KEYS:
        raise CasesError(f"the file has exactly {', '.join(sorted(FILE_KEYS))} (`complete`, `try-its` and "
                         "`try-its-complete` are optional)")
    if type(raw["cases_version"]) is not int or raw["cases_version"] != VERSION:
        raise CasesError(f"cases_version must be {VERSION}")
    if raw.get("complete", True) is not True:
        raise CasesError("`complete` is true or absent")
    if raw.get("try-its-complete", True) is not True:
        raise CasesError("`try-its-complete` is true or absent")
    try_its = raw.get("try-its", {})
    if not isinstance(try_its, dict) or not all(isinstance(entry, dict) for entry in try_its.values()):
        raise CasesError("`try-its` maps a Try-it's id to its entry")
    if number := next((name for name in try_its if not isinstance(name, str)), None):
        raise CasesError(f"`try-its`: quote the id {number!r}, which YAML reads as a number")
    items = raw["items"]
    if not isinstance(items, dict) or not all(
            isinstance(entry, dict) or entry is None for entry in items.values()):
        raise CasesError("`items` maps an item's id to its cases")
    return UnitCases(str(raw["unit"]), path.parent, bool(raw.get("complete")),
                     {str(name): entry or {} for name, entry in items.items()},
                     try_its, bool(raw.get("try-its-complete")))


def entry_errors(entry: dict[str, Any], row: dict[str, Any]) -> list[str]:
    """What is wrong with the shape of one item's entry, compared with its audit row."""
    errors = [f"unknown field {key!r}" for key in entry if key not in ENTRY_KEYS]
    sets = entry.get("sets", [])
    wanted = 0 if "single_set" in row else row.get("sets", 0)
    if not isinstance(sets, list) or not all(isinstance(values, dict) and values and all(
            isinstance(name, str) and isinstance(source, str) and source.strip()
            for name, source in values.items()) for values in sets):
        return [*errors, "`sets` is a list of mappings from a name to Python source, both text"]
    if len(sets) != wanted:
        errors.append(f"{len(sets)} sets, but the audit table says {wanted}")
    targets = row.get("vary", []) if row["form"] == "program" else sorted(sets[0]) if sets else []
    for number, values in enumerate(sets, 2):
        if set(values) != set(targets):
            errors.append(f"set {number} gives {', '.join(sorted(values))}, not {', '.join(targets)}")
        for name, source in values.items():
            try:
                cp._names(name)
                cp._expression(source, f"set {number}: `{name}`")
            except cp.CaseError as exc:
                errors.append(str(exc))
    whats = {part["what"] for part in audit._parts(row)}
    rounding = entry.get("rounding")
    if isinstance(rounding, dict) and not set(rounding) & {"decimals", "digits"}:
        errors += [f"`rounding` names {name!r}, which is no part" for name in rounding
                   if name not in whats]
        roundings = list(rounding.values())
    else:
        roundings = [rounding]
    for value in roundings:
        try:
            cp.Rounding.read(value)
        except cp.CaseError as exc:
            errors.append(str(exc))
    if "setup" in entry:
        if row["form"] != "expression":
            errors.append("`setup` is only for an `expression` item")
        elif not isinstance(entry["setup"], str) or audit._parsed(entry["setup"]) is None:
            errors.append("`setup` is not Python")
    require = entry.get("require", [])
    if not isinstance(require, list) or any(audit._expression(text) is None for text in require):
        errors.append("`require` is a list of Python expressions")
    else:
        errors += [f"`require` may not use `{name}`: {text}" for text in require
                   for name in cp.refused_names(text)]
    errors += [f"`observe` may not use `{name}`: {part['observe']}" for part in audit._parts(row)
               for name in cp.refused_names(part["observe"])]
    if isinstance(entry.get("setup"), str) and audit._parsed(entry["setup"]) is not None:
        errors += [f"`setup` may not use `{name}`" for name in cp.refused_names(entry["setup"])]
    if "same_number" in entry and not audit._text(entry["same_number"]):
        errors.append("`same_number` is a reason in words")
    unreachable = entry.get("unreachable", [])
    if not isinstance(unreachable, list) or not all(
            isinstance(item, dict) and set(item) == {"at", "reason"} and audit._text(item["reason"])
            and re.fullmatch(r"\d+:\d+(?:-\d+)?", str(item["at"])) for item in unreachable):
        errors.append("`unreachable` is a list of {at: 'cell:line', reason: text}")
    return errors


def entry_texts(entry: dict[str, Any]) -> Iterator[tuple[str, str]]:
    """(field, text) for everything in an entry that a leak could stand in."""
    for number, values in enumerate(entry.get("sets", []), 2):
        for name, source in values.items():
            yield f"set {number}, {name}", source
            yield f"set {number}, a name", name
    if "setup" in entry:
        yield "setup", entry["setup"]
    for text in entry.get("require", []):
        yield "require", text
    for item in entry.get("unreachable", []):
        yield "unreachable", item["reason"]


_EVEN = frozenset({"abs", "absolute", "fabs", "ptp", "sort", "sorted", "len", "isclose", "allclose"})
_EXTREMES = frozenset({"max", "min", "amax", "amin", "nanmax", "nanmin", "maximum", "minimum",
                       "argmax", "argmin", "argsort"})
_ORDERED = (ast.Lt, ast.LtE, ast.Gt, ast.GtE)
_ORDER_CALLS = frozenset({"less", "less_equal", "greater", "greater_equal", "lt", "le", "gt", "ge"})


def direction_errors(entry: dict[str, Any], results: set[str]) -> list[str]:
    """Where `require` says which of two of the student's results is the larger.

    Flagged: two results in ordered comparisons, together or each with something else, anywhere in the
    list; and an extreme (`max`, `argmin`) of two results, or compared with another one. Results inside
    `abs`, `sort` and the like give no direction.
    """
    def bare(node: ast.AST) -> Iterator[str]:
        """The results that `node` reads outside the even functions."""
        if isinstance(node, ast.Call) and cp._last_name(node.func) in _EVEN:
            return
        root = node
        while isinstance(root, (ast.Attribute, ast.Subscript)):
            root = root.value
        if isinstance(root, ast.Name) and root.id in results:
            yield ast.unparse(node)
            return
        if isinstance(node, ast.Call) and cp._last_name(node.func) in _EXTREMES:
            inside = list(extreme(node))  # `gaps.max()` is one result, and `max(a, b)` two
            yield from {text.split(".")[0].split("[")[0] for text in inside} if len(inside) == 1 else inside
            return
        for child in ast.iter_child_nodes(node):
            yield from bare(child)

    def extreme(call: ast.Call) -> Iterator[str]:
        owner = [call.func.value] if isinstance(call.func, ast.Attribute) else []
        yield from dict.fromkeys(text for part in (*owner, *call.args) for text in bare(part))

    errors = []
    ordered: set[str] = set()
    for text in entry.get("require", []):
        for node in ast.walk(ast.parse(text.strip())):
            is_call = isinstance(node, ast.Call)
            if (isinstance(node, ast.Compare) and any(isinstance(op, _ORDERED) for op in node.ops)
                    or is_call and cp._last_name(node.func) in _ORDER_CALLS):
                ordered |= set(bare(node))
            two = is_call and cp._last_name(node.func) in _EXTREMES and len(set(extreme(node))) > 1
            if isinstance(node, ast.Compare) and any(isinstance(part, ast.Call) and cp._last_name(
                    part.func) in _EXTREMES for part in ast.walk(node)):
                two = len(set(bare(node))) > 1
            if two:
                errors.append(f"`require` may say which result is the larger: `{text}`; use "
                              "`abs(a - b) > …`")
    if len(ordered) > 1:
        errors.append("`require` orders more than one result ("
                      f"{', '.join(sorted(ordered))}), which may say which is the larger; use "
                      "`abs(a - b) > …`")
    return list(dict.fromkeys(errors))


# --- cases from an entry and its row -----------------------------------------------------------------


def identity_errors(observe: str, functions: set[str]) -> list[str]:
    """An `observe` that asks whether a value is the student's function itself. The checks with lists and
    wrong values put another function in its place, so its answer would say nothing of the program."""
    found = []
    for node in ast.walk(cp._expression(observe, "`observe`")):
        if not isinstance(node, ast.Compare):
            continue
        sides = [node.left, *node.comparators]
        for left, operator, right in zip(sides, node.ops, sides[1:], strict=False):
            pair = (left, right)
            if isinstance(operator, (ast.Is, ast.IsNot)) and not any(
                    isinstance(side, ast.Constant) for side in pair):
                found += [f"`observe` compares the function `{side.id}` with `is`; cases-check puts another "
                          "function in its place to try wrong values. Observe what it returns"
                          for side in pair if isinstance(side, ast.Name) and side.id in functions]
    return found


def build_cases(row: dict[str, Any], entry: dict[str, Any], split: cp.Split) -> list[cp.Case]:
    """An item's cases: the printed set if a part observes it, then each substituted set.

    A part's index is its place among the row's `part` answers.
    """
    rounding = entry.get("rounding")
    by_part = isinstance(rounding, dict) and not set(rounding) & {"decimals", "digits"}
    chosen: dict[str, list[dict[str, Any]]] = {under: [] for under in audit.UNDER}
    for index, part in enumerate(audit._parts(row)):
        chosen[part["under"]].append({
            "index": index, "observe": part["observe"],
            "rounding": rounding.get(part["what"]) if by_part else rounding,
            **{key: part[key] for key in ("strict", "container", "raises") if key in part}})
    raw: list[dict[str, Any]] = []
    if chosen["printed"]:
        raw.append({"set": cp.PRINTED_SET, "parts": chosen["printed"]})
    program = row["form"] == "program"
    printed = cp.input_sources(split.given, split.editor, row.get("vary", [])) if program else {}
    for number, values in enumerate(entry.get("sets", []), 2):
        given = ({"replace": [{"target": name, "expected": printed[name], "source": values[name]}
                              for name in row["vary"]]} if program else
                 {"arguments": [{"target": name, "source": source} for name, source in values.items()],
                  "setup": entry.get("setup", "")})
        raw.append({"set": number, "parts": chosen["substituted"], **given})
    return [cp.Case.read(case) for case in raw]


# --- comparing values --------------------------------------------------------------------------------


def same_value(one: Any, two: Any) -> bool:
    """Whether two values are equal in content, whatever object holds them and but for roundoff."""
    import numpy as np
    import pandas as pd

    if one is two:
        return True
    if isinstance(one, (pd.DataFrame, pd.Series, pd.Index)):
        return type(one) is type(two) and one.equals(two)
    if isinstance(one, np.random.Generator):
        return isinstance(two, np.random.Generator) and same_value(
            one.bit_generator.state, two.bit_generator.state)
    if isinstance(one, np.random.RandomState):
        return isinstance(two, np.random.RandomState) and same_value(one.get_state(), two.get_state())
    if isinstance(one, dict):
        return isinstance(two, dict) and one.keys() == two.keys() and all(
            same_value(one[key], two[key]) for key in one)
    listed = (np.ndarray, list, tuple, range)
    if isinstance(one, listed) and isinstance(two, listed):
        first, second = _as_array(one), _as_array(two)
        if first is not None and second is not None:
            numeric = first.dtype.kind in "iufc" and second.dtype.kind in "iufc"
            return first.shape == second.shape and bool(np.array_equal(first, second) or (
                numeric and "f" in first.dtype.kind + second.dtype.kind
                and np.allclose(first, second, rtol=1e-12, atol=1e-12, equal_nan=True)))
        return len(one) == len(two) and all(map(same_value, one, two))
    if isinstance(one, types.FunctionType) and isinstance(two, types.FunctionType):
        return (one.__code__.co_code, one.__code__.co_consts, one.__code__.co_names) == (
            two.__code__.co_code, two.__code__.co_consts, two.__code__.co_names)
    try:
        if isinstance(one, (float, np.floating)) and isinstance(two, (float, np.floating)):
            return math.isclose(one, two, rel_tol=1e-12) or (math.isnan(one) and math.isnan(two))
        return bool(one == two)
    except Exception:  # noqa: BLE001 - objects that do not compare are not the same
        return False


def _as_array(value: Any) -> Any:
    import numpy as np

    try:
        array = np.asarray(value)
    except (ValueError, TypeError):
        return None
    return None if array.dtype == object else array


def _kind(value: Any) -> str:
    """The type of a value, as far as a mutant must keep it."""
    import numpy as np

    # Never np.ndim of a list or tuple: numpy refuses one that holds arrays of unequal length.
    if isinstance(value, (list, tuple)) or isinstance(value, np.ndarray) and value.ndim:
        return "array"
    scalar = cp._scalar(value)
    return scalar[0] if scalar is not None and value is not None else type(value).__name__


def _signature(value: Any) -> Any:
    """The type of a value and of everything in it, without its size or its order."""
    import numpy as np
    import pandas as pd

    if isinstance(value, pd.DataFrame):
        return "frame", tuple(_signature(value.iloc[:, at]) for at in range(value.shape[1]))
    if isinstance(value, (np.ndarray, pd.Series, pd.Index)):
        inside = frozenset(map(_signature, value)) if value.dtype == object else None
        return type(value), str(value.dtype), inside
    if isinstance(value, dict):
        return type(value), frozenset((key, _signature(item)) for key, item in value.items())
    if isinstance(value, (list, tuple, set, frozenset)):
        return type(value), frozenset(map(_signature, value))
    return type(value)


def same_type(one: Any, two: Any) -> bool:
    return _signature(one) == _signature(two)


# --- the list variant and the mutants ----------------------------------------------------------------


def as_lists(value: Any) -> Any:
    """`value` with every array in it, but not a 0-d one, as a nested list."""
    import numpy as np

    if isinstance(value, np.ndarray) and value.ndim and value.dtype.names is None:
        return value.tolist()
    if type(value) in (list, tuple):
        return type(value)(as_lists(item) for item in value)
    if type(value) is dict:
        return {key: as_lists(item) for key, item in value.items()}
    return value


class _NoMutant(Exception):
    """This wrong value does not apply to the type."""


def mutate(value: Any, mutant: str) -> Any:
    """The wrong value `mutant` for a right one, of the same type; raises `_NoMutant`."""
    import numpy as np
    import pandas as pd

    if type(value) is dict and value:
        return {key: _tried(item, mutant) for key, item in value.items()}
    if isinstance(value, (pd.Series, pd.DataFrame)):
        if mutant == "reversed":
            changed = value.iloc[::-1].copy()
            changed.index = value.index
            return changed
        if mutant == "shifted":
            return value + 1
        return value * 0 + (mutant == "ones")
    if type(value) in (list, tuple) and value:
        if mutant == "reversed":
            return type(value)(value[::-1])
        return type(value)(_tried(item, mutant) for item in value)
    if isinstance(value, np.ndarray) and value.ndim:
        if mutant == "reversed":
            return value[::-1].copy()
        if value.dtype.kind not in "biufc":
            raise _NoMutant
        if mutant == "shifted":
            return ~value if value.dtype.kind == "b" else value + np.ones((), value.dtype)
        return np.zeros_like(value) if mutant == "zeros" else np.ones_like(value)
    if isinstance(value, (bool, np.bool_)) and mutant != "reversed":
        return type(value)({"zeros": False, "ones": True, "shifted": not value}[mutant])
    if isinstance(value, (int, float, complex, np.number)) and mutant != "reversed":
        return type(value)({"zeros": 0, "ones": 1}.get(mutant, value + 1))
    raise _NoMutant


def _tried(value: Any, mutant: str) -> Any:
    try:
        return mutate(value, mutant)
    except _NoMutant:
        return value


class _Outermost:
    """Replaces a student's functions, but only when a part calls them, not when they call each other."""

    def __init__(self, namespace: dict[str, Any], names: Iterable[str],
                 change: Callable[[str, Any, tuple], Any]) -> None:
        self.depth = 0
        self.wrapped = {name: self.wrap(name, namespace[name], change) for name in names}

    def wrap(self, name: str, function: Any, change: Callable[[str, Any, tuple], Any]) -> Any:
        def call(*args: Any, **kwargs: Any) -> Any:
            if self.depth:
                return function(*args, **kwargs)
            self.depth += 1
            first = ()
            with contextlib.suppress(Exception):  # an argument without a copy is no mutant
                first = copy.deepcopy(args[:1])
            try:
                return change(name, function(*args, **kwargs), first)
            finally:
                self.depth -= 1

        call.__wrapped__ = function  # so that a part's isolation still finds the student's code
        return call


@contextlib.contextmanager
def _changed(namespace: dict[str, Any], values: Mapping[str, Any]) -> Iterator[None]:
    before = {name: namespace[name] for name in values}
    namespace.update(values)
    try:
        yield
    finally:
        namespace.update(before)


# --- one item ----------------------------------------------------------------------------------------


@dataclass
class Task:
    """Everything a worker needs to check one item."""

    item: str
    set_: str
    row: dict[str, Any]
    entry: dict[str, Any]
    statement: str  # absolute paths
    solution: str
    book: str
    mistakes: list[tuple[str, str, str]]
    independent: list[tuple[str, str]] = field(default_factory=list)
    cells: tuple[list, list] | None = None  # a Try-it's statement and solution; it has no notebook


@dataclass
class Result:
    item: str
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    parts: int = 0
    seconds: float = 0.0


class _Watch(cp.Hooks):
    """The exporter's side of a run: errors, lines and values are kept."""

    def __init__(self) -> None:
        self.failed: list[str] = []
        self.values: dict[tuple[int, int], Any] = {}
        self.inputs: dict[str, Any] = {}

    def module(self) -> types.ModuleType:
        module = super().module()
        module.__dict__["__aio_input__"] = self.keep
        return module

    def keep(self, name: str, value: Any) -> Any:
        self.inputs[name] = copy.deepcopy(value)
        return value

    def guard(self, stage: str, module: types.ModuleType, action: Callable[[], Any]) -> Any:
        try:
            return super().guard(stage, module, action)
        except self.stops:
            raise
        except BaseException as exc:
            if stage == "run" and not (isinstance(exc, SystemExit) and exc.code in (None, 0)):
                self.failed.append(cp._describe(exc))
            raise
        finally:
            if "matplotlib.pyplot" in sys.modules:
                sys.modules["matplotlib.pyplot"].close("all")

    def observed(self, case_set: int, part: cp.Part, value: object) -> None:
        self.values.setdefault((case_set, part.index), value)


@contextlib.contextmanager
def _lines_run(found: set[int]) -> Iterator[None]:
    """Collects the lines of the editor's code that run."""
    watch = sys.monitoring
    tool = next(number for number in (watch.COVERAGE_ID, 3, 4) if watch.get_tool(number) is None)
    watch.use_tool_id(tool, NAME)

    def line(code: types.CodeType, number: int) -> Any:
        if code.co_filename == cp.EDITOR_FILE:
            found.add(number)
        return watch.DISABLE

    watch.register_callback(tool, watch.events.LINE, line)
    watch.set_events(tool, watch.events.LINE)
    try:
        yield
    finally:
        watch.set_events(tool, 0)
        watch.register_callback(tool, watch.events.LINE, None)
        watch.free_tool_id(tool)


_UNTRACED = (ast.Pass, ast.Break, ast.Continue, ast.Global, ast.Nonlocal)


def _statements(body: Iterable[ast.stmt]) -> Iterator[tuple[int, int]]:
    """The first and last line of what each statement itself runs, less its nested statements."""
    for node in body:
        nested = [child for child in ast.walk(node) if child is not node and isinstance(child, ast.stmt)]
        plain = isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
        bare = isinstance(node, ast.AnnAssign) and node.value is None
        if not (isinstance(node, _UNTRACED) or plain or bare or isinstance(node, (ast.Try, ast.TryStar))):
            last = min((cp.start_line(child) for child in nested), default=node.end_lineno + 1) - 1
            yield cp.start_line(node), max(last, node.lineno)
        for name in ("body", "orelse", "finalbody"):
            yield from _statements(getattr(node, name, None) or [])
        for part in (*getattr(node, "handlers", []), *getattr(node, "cases", [])):
            yield from _statements(part.body)


class ItemCheck:
    """All the checks of one item, on its reference program."""

    def __init__(self, task: Task) -> None:
        self.task, self.row, self.entry = task, task.row, task.entry
        self.hidden = task.set_ in ("B", "C")
        self.parts = audit._parts(task.row)
        self.statement, self.solution = task.cells or (
            audit.read_cells(Path(task.statement)), audit.read_cells(Path(task.solution)))
        self.result = Result(task.item, parts=len(self.parts))
        self.outcomes: dict[tuple[int, int], cp.Outcome] = {}
        self.small: list[tuple[str, float]] = []  # whole numbers in the sets that only the solution has

    def fail(self, text: str) -> None:
        if text not in self.result.errors:
            self.result.errors.append(text)

    def label(self, index: int) -> str:
        return f"part {self.parts[index]['what']!r}"

    def run(self) -> Result:
        for error in entry_errors(self.entry, self.row):
            self.fail(error)
        if self.result.errors:
            return self.result
        code = audit._code(self.solution)
        try:
            self.split = cp.split_statement(audit._code(self.statement), code)
            self.reference = cp.reference_program(code)
            self.editor = cp.reference_editor(self.split.given, code)
            self.cases = build_cases(self.row, self.entry, self.split)
            replace = [item for case in self.cases for item in case.replace]
            for where, given, editor in (("statement", self.split.given, self.split.editor),
                                         ("solution", "", self.reference)):
                for problem in cp.input_problems(given, editor, replace):
                    self.fail(f"the {where} does not assign an input exactly once: {problem.message}")
        except cp.CaseError as exc:
            self.fail(str(exc))
        if not self.result.errors:
            self.static()
            self.forward()
        if not self.result.errors:  # the rest needs a sound reference
            self.small_answers()
            for error in self.disclosures():
                self.fail(error)
            self.values()
            self.again()
            self.inputs()
            self.coverage()
            self.lists()
            self.builtins()
            self.mutants()
            self.mistakes()
            self.independent()
        if self.task.cells is not None and not self.result.errors:
            from aio_tools.tryits import starter_errors

            self.result.errors += starter_errors(self)
        return self.result

    # what the text shows

    def static(self) -> None:
        names, functions = self.row.get("names", []), self.row.get("functions", [])
        if self.hidden:
            evidence = audit.Evidence(self.statement, self.solution, names, functions)
            for where, text in entry_texts(self.entry):
                for found in audit.find_leaks(text, evidence):
                    if where.startswith("set ") and _is_small_datum(found):
                        self.small.append((where, float(found.partition(" ")[2])))
                        continue
                    self.fail(f"leak in {where}: {found} is in the solution and not in the statement")
            for error in direction_errors(self.entry, set(self.results())):
                self.fail(error)
        for who, editor in (("the reference solution", self.editor), ("the starter", self.split.editor)):
            for problem in cp.forbidden(self.split.given, editor, self.row.get("forbid", [])):
                self.fail(f"`forbid` hits {who}: {problem.message}")
        shown = "\n".join(cell.source for cell in self.statement)
        for index, part in enumerate(self.parts):
            if "container" in part and not _ARRAY_WORDS.search(shown):
                self.fail(f"{self.label(index)}: `container: array`, but the statement asks for no array, "
                          "shape or dtype")
        body = ast.parse(self.reference).body
        loads = {name for node in body for name in cp.loaded_names(node)}
        observed = {name for part in self.parts for name in cp.free_names(
            cp._expression(part["observe"], "`observe`"))}
        functions = {node.name for node in body if isinstance(node, cp.DEFINITIONS)}
        for index, part in enumerate(self.parts):
            for error in identity_errors(part["observe"], functions):
                self.fail(f"{self.label(index)}: {error}")
        if self.row["form"] == "program":
            unread = [name for name in self.row.get("vary", []) if not set(cp._names(name)) & (
                loads | observed)]
        else:
            sources = [ast.parse(self.entry.get("setup", "")), *(
                cp._expression(source, "a set") for values in self.entry.get("sets", [])
                for source in values.values())]
            observed |= {name for node in sources for name in cp.loaded_names(node)}
            unread = [name for name in (self.entry.get("sets") or [{}])[0]
                      if not set(cp._names(name)) <= observed]
        for name in unread:
            self.fail(f"nothing reads the input `{name}`")
        for answer in self.row["answers"]:
            named = re.match(r"`?([^\W\d]\w*)`?(?:$|[\s,(])", answer["what"])
            if (answer["place"] == "checklist" and named and named[1] in names
                    and named[1] not in observed and "presence" not in answer):
                self.result.warnings.append(f"the checklist answer `{named[1]}` has no `presence`")

    def results(self, *, derived: bool = True) -> list[str]:
        """The names that the student's code binds, less its functions; or those computed from them too."""
        slots = [slot.get("name", "") for slot in self.row.get("slots", [])]
        listed = [*self.row.get("names", []), *slots, *(self.row.get("derived", []) if derived else [])]
        functions = {name.split(".")[0] for name in self.row.get("functions", [])}
        return [name for name in dict.fromkeys(
            part for entry in listed for part in entry.split(", ")) if name.isidentifier()
            and name not in functions]

    # the reference, forwards

    def session(self) -> tuple[cp.Session, _Watch]:
        hooks = _Watch()
        return cp.Session(cp.Submission("", self.reference), hooks), hooks

    def forward(self) -> None:
        self.main, hooks = self.session()
        self.runs: dict[int, cp.Run] = {}
        self.shared: dict[int, dict[str, tuple[str, Any]]] = {}
        self.ran: set[int] = set()
        with _lines_run(self.ran):
            for case in self.cases:
                self.runs[case.set] = self.main.start(case)
                shared = self.shared.setdefault(case.set, {})
                for outcome in self.main.grade(self.runs[case.set], case, shared):
                    self.outcomes[case.set, outcome.index] = outcome
        for text in dict.fromkeys(hooks.failed):
            self.fail(f"the reference program stops: {text}")
        self.observed = hooks.values
        for (number, index), outcome in self.outcomes.items():
            where = f"{self.label(index)}, set {number}"
            if outcome.status != "value" or outcome.detail:
                self.fail(f"{where}: the reference gives no sound value: {outcome.status} "
                          f"{outcome.detail}".rstrip())
            elif self.parts[index].get("predicate") and outcome.text != "True":
                self.fail(f"{where}: a predicate must be True on the reference")
        conditions = self.entry.get("require", [])
        checked = [case for case in self.cases if case.set != cp.PRINTED_SET]
        if conditions and self.row["form"] == "program":
            checked.insert(0, cp.Case(cp.PRINTED_SET, ()))  # though nothing may be scored there
        for case in checked:
            for text in conditions:
                try:
                    holds = bool(eval(text.strip(), self.main.scope(self.main.start(case) if (
                        case.set == cp.PRINTED_SET) else self.runs[case.set], case)))
                except Exception as exc:  # noqa: BLE001 - an author's expression may raise anything
                    self.fail(f"set {case.set}: `require` raises {cp._plain_message(exc)}: {text}")
                    continue
                if not holds:
                    self.fail(f"set {case.set} breaks a `require`: {text}")

    def printed_answers(self) -> dict[str, Any]:
        """The named answers of the printed problem, by name."""
        space = self.main.start(cp.Case(cp.PRINTED_SET, ())).namespace
        return {name: space[name] for name in self.results() if name in space}

    def disclosures(self) -> list[str]:
        """Design 019 D5, for the printed problem of a Set B or C item: what its `observe` texts give away.

        They ship with the page. So none may hold an expression, over the statement's own names alone, that
        has the value of a named answer; and a predicate may not read an answer with few plausible values,
        since a student could try them all, unless the row says in `property` why it gives nothing away."""
        if not self.hidden:
            return []
        run = self.main.start(cp.Case(cp.PRINTED_SET, ()))
        space, trees = run.namespace, self.shown_trees()
        printed = {ast.dump(node) for tree in trees for node in ast.walk(tree)}
        body = ast.parse(self.reference).body  # `SEED = 7`, when the statement says just that, is no secret
        answers = {name: value for name, value in self.printed_answers().items() if not any(
            cp.target_names(node) == [name] and ast.dump(node) in printed for node in body)}
        given = {name for node in ast.parse(self.split.given).body for name in cp.bindings(node)}
        given |= {name for name, value in space.items() if isinstance(value, types.ModuleType)}
        given |= {name for item in self.row.get("vary", []) for name in cp._names(item)}
        given = (given | set(cp._BUILTINS)) - set(answers)
        told = [space[name] for name in given if name in space and not callable(space[name])]
        secret = {name: value for name, value in answers.items()
                  if (cp._scalar(value) or ("",))[0] not in ("bool", "missing")
                  and not any(same_value(value, other) for other in told)}
        own = set(self.functions(run))
        scope = self.main.scope(run, cp.Case(cp.PRINTED_SET, ()))
        found = []

        def value_of(node: ast.expr) -> Any:
            code = compile(ast.Expression(copy.deepcopy(node)), "<observe>", "eval")
            with cp._isolated(run), contextlib.suppress(Exception), warnings.catch_warnings():
                warnings.simplefilter("ignore")
                return self.main.hooks.guard("part", run.module, lambda: eval(code, dict(scope)))
            return ...

        for index, part in enumerate(self.parts):
            tree = cp._expression(part["observe"], "`observe`")
            nodes = [node for node in ast.walk(tree) if isinstance(node, ast.expr) and not isinstance(
                node, (ast.Constant, ast.Name, ast.Starred, ast.Lambda)) and not isinstance(
                    getattr(node, "ctx", None), ast.Store)]
            told_of: set[int] = set()  # what is inside an expression that is reported already
            for node in nodes:
                if id(node) not in told_of and cp.free_names(node) <= given and ast.dump(node) not in printed:
                    value = value_of(node)
                    names = [name for name, answer in secret.items()
                             if value is not ... and same_value(value, answer)]
                    if names:
                        told_of |= {id(inner) for inner in ast.walk(node)}
                        found.append(f"{self.label(index)}: `{ast.unparse(node)}` in its `observe` works out the "
                                     f"answer `{'`, `'.join(names)}` from the statement's own names")
            if not part.get("predicate") or "property" in part or (
                    part["under"] != "printed" and self.row["form"] != "program"):
                continue
            reads = self.reads(index)
            few = [f"`{name}`" for name, value in answers.items() if name in reads and _is_few(value)]
            if part["under"] == "printed":
                few += [f"`{ast.unparse(node)}`" for node in nodes if isinstance(node, ast.Call) and isinstance(
                    node.func, ast.Name) and node.func.id in own and cp.free_names(node) <= set(space) | given
                    and _is_few(value_of(node))]
            found += [f"{self.label(index)}: a predicate reads {name}, which has few plausible values; make the "
                      "answer a checklist line, or give the reason in `property`" for name in few]
        return list(dict.fromkeys(found))

    def shown_trees(self) -> list[ast.Module]:
        """What the statement prints, in its code and in backquotes, as syntax trees."""
        trees = [ast.parse(source) for source in (self.split.given, self.split.editor)]
        for cell in self.statement:
            if cell.kind != "code":
                trees += [tree for text in re.findall(r"`+([^`]+)`+", cell.source)
                          if (tree := audit._parsed(text.removeprefix("python").strip())) is not None]
        return trees

    def small_answers(self) -> None:
        found = [f"{where}: a number that is in the solution and not in the statement equals the answer "
                 f"`{name}`; choose another, or give the reason in `same_number`"
                 for where, number in self.small for name, value in self.printed_answers().items()
                 if (cp._scalar(value) or ("",))[0] == "number" and value == number]
        if "same_number" not in self.entry:
            for text in found:
                self.fail(text)
        elif not found:
            self.fail("`same_number` excuses nothing: no such number is in the sets")

    # values

    def values(self) -> None:
        for case in self.cases:
            for part in case.parts:
                if part.raises is not None:
                    continue
                value = self.observed[case.set, part.index]
                where = f"{self.label(part.index)}, set {case.set}"
                kinds = {risk.kind for risk in cp.rounding_risks(value, part.rounding)} - {"noise"}
                advice = {"boundary": "a number lies at a rounding boundary: choose another input",
                          "small": "a number is rounded to zero: use `digits`, or a predicate",
                          "precision": "a number is too large for its decimals: use `digits`"}
                for kind in sorted(kinds):
                    self.fail(f"{where}: {advice[kind]}")
                if self.hidden:
                    self.plausible(part.index, case.set, value)
        by_part: dict[int, list[str]] = {}
        for (_number, index), outcome in self.outcomes.items():
            by_part.setdefault(index, []).append(outcome.text)
        for index, texts in by_part.items():
            free = self.parts[index].get("predicate") or "raises" in self.parts[index]
            if len(texts) > 1 and len(set(texts)) == 1 and not free:
                self.fail(f"{self.label(index)}: the same value in every set")
        self.equal_results()

    def plausible(self, index: int, number: int, value: Any) -> None:
        """Design 019 D5: a value that few guesses would find must not be hashed as if many would."""
        part = self.parts[index]
        if part.get("predicate"):
            return
        rounding = next(item.rounding for case in self.cases for item in case.parts if item.index == index)
        writer = cp._Writer(rounding)
        numbers = _numbers(value)
        with contextlib.suppress(cp.Unreadable):
            writer.write(value)
        fractions = writer.fractions
        many = part.get("combinations", 0) >= MINIMUM_COMBINATIONS
        where = f"{self.label(index)}, set {number}"
        scalar = cp._scalar(value)
        if number == cp.PRINTED_SET:
            if numbers < MINIMUM_NUMBERS or not (fractions >= MINIMUM_NUMBERS or many):
                self.fail(f"{where}: Set {self.task.set_}: under the printed data only a predicate may be "
                          f"observed, or an array of {MINIMUM_NUMBERS} numbers that are not whole or have "
                          "`combinations` of at least 1e9")
        elif part.get("enumerable"):
            return
        elif scalar is not None and scalar[0] in ("number", "complex", "missing"):
            if not part.get("scalar"):
                self.fail(f"{where}: the value is one number, but the part is not flagged `scalar`")
        elif scalar is not None or not numbers or (numbers < MINIMUM_NUMBERS and fractions < 2
                                                   and not many):
            self.fail(f"{where}: the value is a label or a few whole numbers, but the part is not flagged "
                      "`enumerable`")

    def equal_results(self) -> None:
        pairs: dict[str, list[int]] = {}
        for case in self.cases:
            told = [(self.label(part.index), self.outcomes[case.set, part.index].text)
                    for part in case.parts if part.raises is None
                    and not self.parts[part.index].get("predicate")]
            for (one, text), (two, other) in itertools.combinations(told, 2):
                if text == other and one != two:
                    pairs.setdefault(f"{one} and {two}", []).append(case.set)
            for part in case.parts:
                value = self.observed.get((case.set, part.index))
                entries = (list(value.items()) if isinstance(value, dict) else
                           list(enumerate(value)) if isinstance(value, tuple) else [])
                texts = []
                for name, item in entries[:20]:
                    with contextlib.suppress(cp.Unreadable):
                        texts.append((name, cp.n1(item, part.rounding)))
                for (one, text), (two, other) in itertools.combinations(texts, 2):
                    if text == other:
                        pairs.setdefault(f"entries {one!r} and {two!r} of {self.label(part.index)}",
                                         []).append(case.set)
        for pair, sets in pairs.items():
            self.result.warnings.append(
                f"{pair} are equal in {'set' if len(sets) == 1 else 'sets'} "
                f"{', '.join(map(str, dict.fromkeys(sets)))}: a program that swaps them passes there")

    # the runs again: reverse, and each set alone with its inputs kept

    def again(self) -> None:
        backward, _hooks = self.session()
        for case in reversed(self.cases):
            self.agree("in reverse order", case, backward.case(case))
        self.given: dict[int, dict[str, Any]] = {}
        printed = {item.target: item.expected for case in self.cases for item in case.replace}
        cases = list(self.cases)
        if printed and cases[0].set != cp.PRINTED_SET:
            cases.insert(0, cp.Case(cp.PRINTED_SET, ()))
        for case in cases:
            alone, hooks = self.session()
            replace = case.replace or [cp.Replace(name, text, text) for name, text in printed.items()]
            kept = tuple(cp.Replace(item.target, item.expected,
                                    f"__aio_input__({item.target!r}, ({item.source}\n))")
                         for item in replace)
            self.agree("alone", case, alone.case(cp.Case(case.set, case.parts, kept, case.arguments,
                                                         case.setup)))
            self.given[case.set] = {}
            for target, value in hooks.inputs.items():
                names = cp._names(target)
                self.given[case.set] |= dict(zip(names, value, strict=True)) if len(names) > 1 else {
                    names[0]: value}
            if case.arguments:
                scope = self.main.scope(self.runs[case.set], cp.Case(case.set, (), (), case.arguments))
                self.given[case.set] = {name: scope[name] for item in case.arguments
                                        for name in cp._names(item.target)}

    def agree(self, how: str, case: cp.Case, outcomes: Iterable[cp.Outcome]) -> None:
        for outcome in outcomes:
            if outcome != self.outcomes[case.set, outcome.index]:
                self.fail(f"{self.label(outcome.index)}, set {case.set}: another value {how}; the runs "
                          "are not independent")

    def inputs(self) -> None:
        numbers = [case.set for case in self.cases if case.set != cp.PRINTED_SET]
        printed = self.given.get(cp.PRINTED_SET, {})
        self.result.warnings += [
            f"the printed `{name}` is a ranking (0 to n-1 or 1 to n in some order): a student who ranks the other "
            "sets' values in place may be told that the printed values were put back"
            for name, value in printed.items() if _is_ranking(value)]
        compared = [cp.PRINTED_SET, *numbers] if printed else numbers
        for one, two in itertools.combinations(compared, 2):
            if all(same_value(value, self.given[two][name]) for name, value in self.given[one].items()):
                self.fail(f"sets {one} and {two} have the same inputs")
        substituted = [part for part in self.parts if part["under"] == "substituted"]
        if not self.hidden or all(part.get("predicate") for part in substituted):
            return
        if printed:
            for number in numbers:
                for name, value in self.given[number].items():
                    if same_value(value, printed[name]):
                        self.fail(f"set {number}: `{name}` equals its printed value")
            return
        run = self.main.start(cp.Case(cp.PRINTED_SET, ()))
        holes = {name for item in self.split.placeholders for name in cp._names(item.target)}
        names = {name for source in (self.split.given, self.split.editor)
                 for node in ast.parse(source).body for name in cp.bindings(node)} - holes
        shown = {name: run.namespace[name] for name in sorted(names) if name in run.namespace}
        for number in numbers:
            for name, value in self.given[number].items():
                for other, data in shown.items():
                    single = cp._scalar(value) is not None or callable(value)
                    if (other == name or not single) and same_value(value, data):
                        self.fail(f"set {number}: `{name}` equals the statement's `{other}`")

    # lines

    def coverage(self) -> None:
        places = self.places()
        allowed: dict[str, set[int]] = {}
        for item in self.entry.get("unreachable", []):
            cell, _colon, lines = str(item["at"]).partition(":")
            first, _dash, last = lines.partition("-")
            allowed[item["at"]] = {number for number, place in places.items() if place[0] == int(cell)
                                   and int(first) <= place[1] <= int(last or first)}
        spans = {first: bool(self.ran & set(range(first, last + 1)))
                 for first, last in _statements(ast.parse(self.reference).body)}
        for first, ran in spans.items():
            if not ran and not any(first in lines for lines in allowed.values()):
                cell, line = places[first]
                self.fail(f"no case runs line {cell}:{line} of the solution: "
                          f"`{self.reference.splitlines()[first - 1].strip()}`")
        for at, lines in allowed.items():
            listed = [first for first in spans if first in lines]
            if not listed:
                self.fail(f"`unreachable`: {at} is no statement of the solution")
            for first in listed:
                if spans[first]:
                    cell, line = places[first]
                    self.fail(f"`unreachable` lists {at}, but a case runs line {cell}:{line}")

    def places(self) -> dict[int, tuple[int, int]]:
        """For each line of the reference program: (notebook cell, line in the cell)."""
        found, line = {}, 1
        for number, cell in enumerate(self.solution):
            if cell.kind != "code":
                continue
            text = cp._clean([cell.source])[0]
            if not text.strip():
                continue
            skipped = len(text) - len(text.lstrip("\n"))
            rows = text.strip("\n").rstrip().split("\n")
            for at in range(len(rows)):
                found[line + at] = (number, skipped + at + 1)
            line += len(rows) + 1
        return found

    # variants of the reference's values

    def reads(self, index: int) -> set[str]:
        return cp.free_names(cp._expression(self.parts[index]["observe"], "`observe`"))

    def functions(self, run: cp.Run) -> list[str]:
        """The student's functions that a part may call, less the ones the statement defines."""
        given = {node.name for node in ast.parse(self.split.given).body
                 if isinstance(node, cp.DEFINITIONS)}
        return sorted(name for name in run.own - given if isinstance(run.namespace.get(name),
                                                                    types.FunctionType))

    def lists(self) -> None:
        exact = {index for index, part in enumerate(self.parts)
                 if "container" in part or cp._DTYPE.fullmatch(part.get("strict", ""))}
        for case in self.cases:
            run = self.runs[case.set]
            space = run.namespace
            values = {name: as_lists(space[name]) for name in self.results(derived=False)
                      if name in space}
            functions = self.functions(run)
            values |= _Outermost(space, functions, lambda _name, value, _first: as_lists(value)).wrapped
            shared = self.changed_calls(case, functions, lambda _name, value: as_lists(value))
            parts = tuple(part for part in case.parts if part.index not in exact)
            with _changed(space, values):
                for outcome in self.main.grade(run, _with_parts(case, parts), shared):
                    right = self.outcomes[case.set, outcome.index]
                    if outcome != right:
                        self.fail(f"{self.label(outcome.index)}, set {case.set}: a list in place of an "
                                  "array does not pass; use `np.asarray` in `observe`, or `container: "
                                  f"array`. {outcome.detail}".rstrip())

    def builtins(self) -> None:
        """A student may call a value `sum`; the parts must not notice. A builtin that the reference's own
        functions call is left alone: a student who takes that one breaks their own function."""
        own = {name for node in ast.parse(self.reference).body for name in cp.free_names(node)}
        for case in self.cases:
            run = self.runs[case.set]
            built = ast.parse("\n".join([case.setup, *(item.source for item in case.arguments)]))
            for part in case.parts:
                reads = self.reads(part.index) | cp.free_names(built)
                taken = sorted(reads & set(cp._BUILTINS) - own - set(run.namespace))
                if not taken:
                    continue
                run.namespace.update(dict.fromkeys(taken, 0))
                try:
                    outcome, = self.main.grade(run, _with_parts(case, (part,)))
                finally:
                    for name in taken:
                        del run.namespace[name]
                if outcome != self.outcomes[case.set, part.index]:
                    self.fail(f"{self.label(part.index)}, set {case.set}: it does not pass beside a student's "
                              f"own `{'` or `'.join(taken)}`. {outcome.detail}".rstrip())

    def changed_calls(self, case: cp.Case, names: Iterable[str], change: Callable[[str, Any], Any]
                      ) -> dict[str, tuple[str, Any]]:
        """The calls already made for a set, with their results changed: no function runs again."""
        found = {}
        for name in names:
            start = ast.dump(ast.Call(ast.Name(name, ast.Load()), [], [])).partition(", args=")[0]
            found |= {key: (state, change(name, copy.deepcopy(value)))
                      for key, (state, value) in self.shared[case.set].items()
                      if state == "value" and key.startswith(start)}
        return found

    def mutants(self) -> None:
        for index, part in enumerate(self.parts):
            if "raises" in part:
                continue
            cases = [case for case in self.cases if any(item.index == index for item in case.parts)]
            survivors: list[str] = []
            for mutant in audit.MUTANTS:
                for name in self.own_reads(index, cases[0]):
                    tried = []
                    for case in cases:
                        if (passed := self.passes_mutant(index, name, mutant, case)) is not None:
                            tried.append(passed)
                            if not passed:
                                break
                    if tried and tried[-1]:
                        survivors.append(f"{name}.{mutant}")
            listed = part.get("survives", {})
            for mutant in survivors:
                if mutant not in listed:
                    self.fail(f"{self.label(index)}: the wrong value `{mutant}` passes; "
                              "observe more, or give the reason under `survives` in the audit table")
            for mutant in listed:
                if mutant not in survivors:
                    self.fail(f"{self.label(index)}: `survives` lists `{mutant}`, which the part rejects")

    def own_reads(self, index: int, case: cp.Case) -> list[str]:
        """The student's results and functions that a part reads."""
        return sorted(self.reads(index) & {*self.results(), *self.functions(self.runs[case.set])})

    def passes_mutant(self, index: int, name: str, mutant: str, case: cp.Case) -> bool | None:
        """Whether a set accepts the wrong value; None when it is no mutant there."""
        run = self.runs[case.set]
        space = run.namespace
        if name not in space:
            return None
        differs = False
        if name in self.functions(run):
            def change(_name: str, value: Any, first: tuple) -> Any:
                nonlocal differs
                wrong = _wrong(value, mutant, first)
                differs = differs or wrong is not value
                return wrong

            # A call that several parts share is already made: only its result is changed.
            shared = {} if mutant == "first-argument" else self.changed_calls(
                case, [name], lambda _name, value: change(_name, value, ()))
            changed = _Outermost(space, [name], change).wrapped
        else:
            if mutant == "first-argument":
                return None
            wrong = _wrong(space[name], mutant, ())
            differs, shared, changed = wrong is not space[name], {}, {name: wrong}
            if not differs:
                return None
        part = next(item for item in case.parts if item.index == index)
        with _changed(space, changed):
            outcome, = self.main.grade(run, _with_parts(case, (part,)), shared)
        return outcome == self.outcomes[case.set, index] if differs else None

    def mistakes(self) -> None:
        if not self.task.mistakes:
            self.fail(f"no authored mistake in {MISTAKES}/")
        for what, old, new in self.task.mistakes:
            if self.reference.count(old) != 1:
                self.fail(f"mistake {what!r}: its text is in the reference {self.reference.count(old)} "
                          "times, not once")
                continue
            wrong = cp.Session(cp.Submission("", self.reference.replace(old, new)), _Watch())
            caught = False
            try:
                for case in self.cases:
                    for outcome in wrong.case(case):
                        caught = caught or (outcome.status == "value" and not outcome.text.startswith("!")
                                            and outcome != self.outcomes[case.set, outcome.index])
                    if caught:
                        break
            except cp.InputError as exc:
                self.fail(f"mistake {what!r} changes an input: {exc}")
                continue
            if not caught:
                self.fail(f"mistake {what!r}: every part still has its right value")


    def independent(self) -> None:
        """Each independent solution, as a student's submission: no ban, every part, every presence."""
        checks = [answer["presence"] for answer in self.row["answers"] if "presence" in answer]
        for number, (whose, code) in enumerate(self.task.independent, 1):
            who = f"the independent solution {number} ({whose})"
            session = cp.Session(cp.Submission(self.split.given, code, tuple(self.split.placeholders)), _Watch())
            for problem in session.problems(self.cases, self.row.get("forbid", [])):
                self.fail(f"{who}: {problem.message}")
                break
            else:
                try:
                    for case in self.cases:
                        for outcome in session.case(case):
                            if outcome != self.outcomes[case.set, outcome.index]:
                                self.fail(f"{self.label(outcome.index)}, set {case.set}: not the reference's "
                                          f"value in {who}. {outcome.detail}".rstrip())
                    for outcome in session.presence(checks):
                        if outcome.status != "value":
                            self.fail(f"{who}: {outcome.detail}")
                except cp.InputError as exc:
                    self.fail(f"{who}: {exc}")


def _is_few(value: Any) -> bool:
    """Whether an answer has few plausible values: a whole number, a label, a truth value, or an array of
    labels, truth values or whole numbers under 100."""
    import numpy as np

    scalar = cp._scalar(value) if not callable(value) else None
    if scalar is not None:
        return scalar[0] in ("bool", "text") or scalar[0] == "number" and isinstance(scalar[1], int)
    array = _as_array(value.to_numpy() if hasattr(value, "to_numpy") else value)
    if array is None and hasattr(value, "to_numpy"):
        array = np.asarray([str(item) for item in value.to_numpy().ravel()])  # labels
    if array is None or not array.size or array.dtype.kind not in "biuUS":
        return False
    return array.dtype.kind in "bUS" or bool(np.abs(array.astype(float)).max() < 100)


def _is_ranking(value: Any) -> bool:
    """Whether a list, array or Series holds 0 to n-1, or 1 to n, in some order."""
    import numpy as np

    if type(value) is tuple or not hasattr(value, "__len__") or isinstance(value, (str, dict)):
        return False
    array = _as_array(value.to_numpy() if hasattr(value, "to_numpy") else value)
    if array is None or array.ndim != 1 or array.size < 2 or array.dtype.kind not in "iuf":
        return False
    return bool(any(np.array_equal(np.sort(array), np.arange(first, first + array.size)) for first in (0, 1)))


def _is_small_datum(found: str) -> bool:
    """Whether a leak finding is a whole number under 100: ordinary input data, which tells nothing."""
    number = re.fullmatch(r"literal (\d+)(?:\.0*)?", found)
    return number is not None and int(number[1]) < 100


def _numbers(value: Any) -> int:
    """How many numbers a value holds."""
    import numpy as np
    import pandas as pd

    if isinstance(value, pd.DataFrame):
        return sum(_numbers(value.iloc[:, at]) for at in range(value.shape[1]))
    if isinstance(value, np.ndarray) and value.dtype != object:
        return value.size if value.dtype.kind in "iufc" else 0
    if isinstance(value, Mapping):
        return sum(map(_numbers, value.values()))
    if isinstance(value, (list, tuple, pd.Series, pd.Index, set, frozenset)) or isinstance(
            value, np.ndarray) and value.ndim:
        return sum(map(_numbers, value))
    scalar = cp._scalar(value)
    return int(scalar is not None and scalar[0] in ("number", "complex"))


def _wrong(value: Any, mutant: str, first: tuple) -> Any:
    """The wrong value, or `value` itself when the mutant does not apply."""
    if mutant == "first-argument":
        fits = bool(first) and same_type(first[0], value) and not same_value(first[0], value)
        return first[0] if fits else value
    try:
        wrong = mutate(value, mutant)
    except (_NoMutant, TypeError, ValueError, OverflowError):
        return value
    return value if same_value(wrong, value) or not same_type(wrong, value) else wrong


def _with_parts(case: cp.Case, parts: tuple[cp.Part, ...]) -> cp.Case:
    return cp.Case(case.set, parts, case.replace, case.arguments, case.setup)


# --- running the items -------------------------------------------------------------------------------


@contextlib.contextmanager
def disposable_process(task: Task, folder: str | Path) -> Iterator[None]:
    """Work in a disposable copy of an item's unit under `folder`; the process is put back after it."""
    before, environment, filters = os.getcwd(), dict(os.environ), warnings.filters[:]
    book, target = Path(task.book), Path(folder).resolve()
    solution = audit.disposable_copy(book, Path(task.solution).relative_to(book).as_posix(), target)
    try:
        os.chdir(solution.parent)
        os.environ.update({"AIO_BOOK_ROOT": str(target / book.name), "MPLBACKEND": "Agg"})
        warnings.simplefilter("ignore")
        yield
    finally:
        os.chdir(before)
        os.environ.clear()
        os.environ.update(environment)
        warnings.filters[:] = filters


def check_item(task: Task, folder: str | Path) -> Result:
    """One item's checks, in a disposable copy of its unit under `folder`."""
    started = time.monotonic()
    try:
        with disposable_process(task, folder):
            result = ItemCheck(task).run()
    except (cp.CaseError, audit.AuditError, OSError) as exc:
        result = Result(task.item, [str(exc)])
    except Exception as exc:  # noqa: BLE001 - one item must not hide the others
        result = Result(task.item, [f"the check itself failed: {cp._plain_message(exc)}"])
    result.seconds = time.monotonic() - started
    return result


# Calls through which a literal is still itself, and those that compare their first two arguments.
_WRAPPERS = frozenset({"array", "asarray", "abs", "fabs", "absolute", "float", "int", "bool", "str", "round", "max",
                       "min", "sum", "all", "any", "norm", "list", "tuple", "set", "sorted"})
_CLOSE = frozenset({"array_equal", "array_equiv", "allclose", "isclose"})


def _literals(node: ast.AST, beside: bool = False) -> list[Any] | None:
    """The values of an expression that is made of literals alone, else None. With `beside`, those that stand
    in it next to something else, as 148 and 54 in `148 * p - 54`: no exponent, index or argument is one."""
    nothing = [] if beside else None
    if isinstance(node, ast.Constant):
        return [node.value]
    if isinstance(node, ast.UnaryOp):
        values = _literals(node.operand, beside)
        return values if values is None or not isinstance(node.op, ast.USub) else [
            -value if isinstance(value, (int, float)) and not isinstance(value, bool) else value for value in values]
    if isinstance(node, ast.BinOp):
        parts = [node.left] if beside and isinstance(node.op, ast.Pow) else [node.left, node.right]
    elif isinstance(node, (ast.Tuple, ast.List, ast.Set)):
        parts = node.elts
    elif isinstance(node, ast.Call) and cp._last_name(node.func) in _WRAPPERS:
        parts = [*node.args]
        if isinstance(node.func, ast.Attribute) and not isinstance(node.func.value, ast.Name):
            parts.append(node.func.value)  # `(148 * p - 54).max()`; a name there is a module, or the answer
    else:
        return nothing
    found = [_literals(part, beside) for part in parts]
    return None if None in found else [value for values in found for value in values]


def _numbers_in(text: str) -> set[float]:
    """Every number that a text shows; `500,000`, `500_000` and `500{,}000` are one, and `3,100` may be two.

    A minus right before a number is its sign, unless a name, a number or a bracket ends there (`3-5`)."""
    grouped = re.sub(r"(?<=\d)(?:,|_|\{,\})(?=\d{3}(?!\d))", "", text)
    return {float(("-" if sign else "") + found) for one in (text, grouped) for sign, found in re.findall(
        r"((?<![\w.)\]}])[-\u2212])?(?<![\w.])((?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", one)}


def _solvable(sides: list[ast.expr]) -> bool:
    """Whether a test is one unknown times, or over, a number, against numbers: it can be solved for it. So is a
    test against a number worked out in place (`54 / 148`)."""
    def scaled(node: ast.expr) -> bool:
        parts = [part for part in ast.walk(node) if isinstance(part, ast.BinOp)]
        return any(isinstance(part.op, (ast.Mult, ast.Div)) and (_literals(part.left) is None) != (
            _literals(part.right) is None) or isinstance(part.op, ast.Div) and _literals(part) for part in parts)

    unknown = {name for side in sides for name in cp.free_names(side)} - set(cp._BUILTINS) - {"np", "math"}
    return len(unknown) == 1 and any(map(scaled, sides)) and all(
        _literals(side, beside=True) or _literals(side) is None for side in sides)


def told_results(observe: str, statement: Iterable[audit.Cell], given: str, row: dict[str, Any]
                 ) -> list[tuple[str, str]]:
    """The literals that `observe` tests an answer against and that the statement does not show: they are, or give,
    the answer. A test is `==`, `is` or `in`, `np.allclose` and its like, or a difference under a tolerance.

    A literal counts when it is a whole side of the test, or stands beside the answer (`abs(148 * p - 54) < 1e-9`)
    with nothing of the given data there. A truth value always counts, `!=` included: not the one is the other,
    and a statement names both in passing. A test that can be solved for the answer (the 148 and 54 above) counts
    whatever numbers the statement shows, unless it shows the test itself. Each finding is (its name, what to say of it). That a test is only about the form (a length, a remainder) is for a
    reviewed reason to say."""
    shown = "\n".join(cell.source for cell in statement)
    numbers = _numbers_in(shown)
    names = {name for node in ast.parse(given).body for name in cp.bindings(node)
             if not isinstance(node, (ast.Import, ast.ImportFrom))}
    names |= {name for key in row.get("inputs", {}) for name in cp._names(key)}
    names -= {*row.get("names", []), *row.get("functions", [])}
    told = []
    for node in ast.walk(cp._expression(observe, "`observe`")):
        whole, only_truth = True, False
        if isinstance(node, ast.Call) and cp._last_name(node.func) in _CLOSE:
            sides = node.args[:2]
        elif not isinstance(node, ast.Compare):
            continue
        else:
            sides = [node.left, *node.comparators]
            if any(isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)) for op in node.ops):
                if not any(isinstance(side, ast.Constant) and audit._is_tolerance(side.value) for side in sides):
                    continue
                sides, whole = [side for side in sides if not isinstance(side, ast.Constant)], False
            only_truth = all(isinstance(op, (ast.NotEq, ast.NotIn, ast.IsNot)) for op in node.ops)
        alone = not any(cp.free_names(side) & names for side in sides)
        test = " ".join((ast.get_source_segment(observe.strip(), node) or ast.unparse(node)).split())
        if audit._has_text(" ".join(shown.split()), test):
            continue  # the statement gives this very test
        if alone and not only_truth and _solvable(sides):
            test = f"`{test}`"
            told.append((test, f"{test}, from which the answer follows"))
            continue
        for side in sides:
            values = (_literals(side) if whole else None) or (_literals(side, beside=True) if alone else [])
            for value in values or []:
                if isinstance(value, bool):
                    tells = True
                elif isinstance(value, (int, float)):
                    tells = not only_truth and value not in numbers
                else:
                    tells = not only_truth and not audit._has_text(shown, str(value))
                if tells:
                    told.append((repr(value), f"{value!r}, which the statement does not show"))
    return list(dict.fromkeys(told))


def check_disclosures(task: Task, folder: str | Path) -> Result:
    """`ItemCheck.disclosures` alone, for an item that has no cases yet."""
    result = Result(task.item)
    try:
        with disposable_process(task, folder):
            check = ItemCheck(task)
            code = audit._code(check.solution)
            check.split, check.cases = cp.split_statement(audit._code(check.statement), code), []
            check.reference = cp.reference_program(code)
            check.main, hooks = check.session()
            result.errors = check.disclosures()
            result.errors += [
                f"{check.label(index)}: its `observe` tests the answer against {said}"
                for index, part in enumerate(check.parts) for _name, said in told_results(
                    part["observe"], check.statement, check.split.given, task.row)]
            result.errors += [f"the reference program stops: {text}" for text in hooks.failed]
    except Exception as exc:  # noqa: BLE001 - one item must not hide the others
        result.errors = [f"it could not be read: {cp._plain_message(exc)}"]
    return result


class Failed(str):
    """Why a task's process gave no answer."""


Work = Callable[[Task, str], Any]


def _work(work: Work, task: Task, folder: str, answer: Connection) -> None:
    """A worker's whole life: it leads a process group, so that all it starts can be ended with it."""
    os.setsid()
    answer.send(work(task, folder))
    answer.close()


@dataclass
class _Worker:
    """One item in a process of its own, supervised from outside."""

    task: Task
    process: Any
    answer: Connection
    folder: str
    deadline: float

    def finish(self, late: bool) -> Any:
        """The work's answer, or a `Failed`; afterwards its process group and its folder are gone."""
        found: Any = Failed("")
        with contextlib.suppress(EOFError, OSError):
            found = found if late else self.answer.recv()
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(self.process.pid, signal.SIGKILL)  # whatever the item left running
        if late:
            self.process.kill()  # in case it had not yet become a group's leader
        self.process.join()
        self.answer.close()
        shutil.rmtree(self.folder, ignore_errors=True)
        if isinstance(found, Failed):
            return Failed(f"process died (exit status {self.process.exitcode})")
        return found


def read_mistakes(path: Path) -> dict[str, list[tuple[str, str, str]]]:
    """`MISTAKES` of a unit's file: item -> (what, old, new)."""
    return _read_literal(path, "MISTAKES", 3, "(what, old, new)")


def read_independent(path: Path) -> dict[str, list[tuple[str, str]]]:
    """`SOLUTIONS` of a unit's file: item -> (whose, code)."""
    return _read_literal(path, "SOLUTIONS", 2, "(whose, code)")


def _read_literal(path: Path, name: str, size: int, shape: str) -> dict[str, list[Any]]:
    """A dict of lists of tuples of texts, read as a literal: the file is never run."""
    if not path.is_file():
        return {}
    try:
        tree = ast.parse(path.read_text(encoding="utf-8"))
        value = next(node.value for node in tree.body if cp.target_names(node) == [name])
        found = ast.literal_eval(value)
        if not isinstance(found, dict) or not all(
                isinstance(rows, list) and all(isinstance(row, tuple) and len(row) == size and all(
                    isinstance(text, str) for text in row) for row in rows) for rows in found.values()):
            raise ValueError("another shape")
    except (SyntaxError, ValueError, StopIteration) as exc:
        raise CasesError(f"{path.name}: `{name}` must be a literal: {{item: [{shape}]}} ({exc})") from exc
    return found


def mistakes_file(folder: Path, unit: str) -> Path:
    return folder / f"{unit.replace('-', '_')}.py"


def unit_tasks(book: Path, cases: UnitCases, table: dict[str, Any], mistakes: Path,
               only: str | None = None, independent: Path | None = None) -> tuple[list[Task], list[str]]:
    """A unit's items to check, and what is wrong before any of them is run."""
    manifest = yaml.safe_load((cases.folder / "manifest.yaml").read_text(encoding="utf-8"))
    errors = []
    if manifest.get("unit") != cases.unit:
        errors.append(f"`unit` is {cases.unit!r}, but the manifest says {manifest.get('unit')!r}")
    rows = {name: row for unit, name, row in audit._rows(table, "items", "id")
            if unit == manifest.get("unit")}
    listed = Counter(str(raw["id"]) for raw in manifest.get("practice") or [])
    errors += [f"{name}: the manifest does not list it" for name in {**rows, **cases.items}
               if not listed[name]]
    errors += [f"{name}: the manifest lists it {count} times" for name, count in listed.items()
               if count > 1]
    scored = [name for name, row in rows.items() if row.get("form") in ("program", "expression")]
    written = read_mistakes(mistakes_file(mistakes, str(manifest.get("unit"))))
    solved = {} if independent is None else read_independent(mistakes_file(independent, str(manifest.get("unit"))))
    errors += [f"{name}: not a scored item of the unit" for name in cases.items if name not in scored]
    errors += [f"{name}: `{where}` has no such item with cases" for where, names in (
        ("mistakes", written), ("independent", solved)) for name in names
        if name not in cases.items and name not in cases.try_its]
    if cases.complete:
        errors += [f"{name}: `complete: true`, but the item has no cases" for name in scored
                   if name not in cases.items]
    tasks = []
    for raw in manifest.get("practice") or []:
        name = str(raw["id"])
        if listed[name] == 1 and name in cases.items and name in scored and only in (None, name):
            tasks.append(Task(name, str(raw.get("set", "")), rows[name], cases.items[name],
                              str(cases.folder / raw["path"]), str(cases.folder / raw["solution_path"]),
                              str(book), written.get(name, []), solved.get(name, [])))
    from aio_tools.tryits import tryit_tasks

    more, wrong = tryit_tasks(book, cases, written, only, solved)
    return tasks + more, errors + wrong


def default_jobs() -> int:
    try:
        return max(1, int(os.environ[JOBS_VARIABLE]))
    except (KeyError, ValueError):
        return min(MAXIMUM_JOBS, max(1, (os.cpu_count() or 2) // 2))


# What the forkserver imports once for every worker. Python is silent when one of these cannot be imported.
PRELOAD = ("numpy", "pandas", "aio_tools.cases")


def supervise(tasks: list[Task], work: Work, jobs: int, timeout: float = TIMEOUT) -> list[Any]:
    """`work` on each item in a process of its own, `jobs` at a time, each with `timeout` seconds; a
    `Failed` stands for an answer that never came. `work` is a module's own function.

    With `jobs` 0 they run in this process, one by one and without a deadline: for tests.
    """
    if not jobs:
        found = []
        for task in tasks:
            with tempfile.TemporaryDirectory(prefix=f"{FOLDER_PREFIX}{os.getpid()}-") as folder:
                found.append(work(task, folder))
        return found
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    context = multiprocessing.get_context("forkserver")
    context.set_forkserver_preload(list(PRELOAD))
    waiting, running, answers = list(enumerate(tasks)), {}, {}
    try:
        while waiting or running:
            while waiting and len(running) < jobs:
                number, task = waiting.pop(0)
                running[number] = _start(context, work, task, timeout)
            left = min(worker.deadline for worker in running.values()) - time.monotonic()
            ready = wait([worker.answer for worker in running.values()], max(0.0, left))
            for number, worker in list(running.items()):
                late = worker.deadline <= time.monotonic() and worker.answer not in ready
                if late or worker.answer in ready:
                    del running[number]
                    answer = worker.finish(late)
                    answers[number] = Failed(f"longer than {timeout:g} s") if late else answer
    finally:
        for worker in running.values():  # after an interrupt
            worker.finish(late=True)
    return [answers[number] for number in range(len(tasks))]


def run_tasks(tasks: list[Task], jobs: int, timeout: float = TIMEOUT, work: Work = check_item) -> list[Result]:
    """Every item's checks (`supervise`)."""
    results = []
    for task, found in zip(tasks, supervise(tasks, work, jobs, timeout), strict=True):
        if isinstance(found, Failed):
            late = found.startswith("longer")
            said = f"the checks take {found}" if late else f"the check's {found}"
            found = Result(task.item, [said], seconds=timeout if late else 0.0)
        results.append(found)
    return results


def _start(context: Any, work: Work, task: Task, timeout: float) -> _Worker:
    folder = tempfile.mkdtemp(prefix=f"{FOLDER_PREFIX}{os.getpid()}-")
    receive, send = context.Pipe(duplex=False)
    process = context.Process(target=_work, args=(work, task, folder, send), daemon=False)
    process.start()
    send.close()  # so that a dead worker ends the pipe
    return _Worker(task, process, receive, folder, time.monotonic() + timeout)


def _other_units(book: Path, table: dict[str, Any] | None, done: set[str], unit: str | None, only: str | None,
                 jobs: int, timeout: float) -> list[str]:
    tasks, units = [], []
    for path in sorted(book.glob("units/*/manifest.yaml")):
        manifest = yaml.safe_load(path.read_text(encoding="utf-8"))
        name = str(manifest.get("unit"))
        if path.parent.name in done or unit is not None and not (name == unit or name.startswith(f"{unit}-")):
            continue
        rows = {item: row for where, item, row in audit._rows(table, "items", "id") if where == name}
        for raw in manifest.get("practice") or []:
            row, set_ = rows.get(str(raw["id"]), {}), str(raw.get("set", ""))
            if row.get("form") in ("program", "expression") and set_ in ("B", "C") and only in (None, raw["id"]):
                tasks.append(Task(str(raw["id"]), set_, row, {}, str(path.parent / raw["path"]),
                                  str(path.parent / raw["solution_path"]), str(book), []))
                units.append(name)
    return [f"{name} (no cases.yaml): {result.item}: {error}" for name, result in zip(
        units, run_tasks(tasks, jobs, timeout, check_disclosures), strict=True) for error in result.errors]


def _small_numbers(task: Task) -> list[str]:
    """The whole numbers under 100 in an item's sets that its solution holds and its statement does not."""
    evidence = audit.Evidence(*(audit.read_cells(Path(path)) for path in (task.statement, task.solution)),
                              task.row.get("names", []), task.row.get("functions", []))
    return list(dict.fromkeys(
        found.partition(" ")[2] for where, text in entry_texts(task.entry) if where.startswith("set ")
        for found in audit.find_leaks(text, evidence) if _is_small_datum(found)))


def check_cases(root: str | Path, *, unit: str | None = None, item: str | None = None,
                jobs: int | None = None, mistakes: str | Path | None = None,
                independent: str | Path | None = None, every_unit: bool = False, timeout: float = TIMEOUT) -> Report:
    """`cases-check`: every rule of the module's docstring, for each unit with a `cases.yaml`. With
    `every_unit`, what the rows of the other units give away of Sets B and C, as warnings."""
    book = Path(root).resolve()
    report = Report(NAME, ok=True)
    folder = Path(mistakes) if mistakes is not None else book.parent / MISTAKES
    solved = Path(independent) if independent is not None else book.parent / INDEPENDENT
    paths = sorted(book.glob(f"units/*/{FILE}"))
    table = audit.load_table(book)
    if paths and table is None:
        report.errors.append(f"{audit.AUDIT_PATH} is missing")
        report.ok = False
        return report
    tasks: list[Task] = []
    complete = []
    chosen = 0
    for path in paths:
        where = f"{path.parent.name}/{FILE}"
        try:
            cases = load_cases(path)
            if (unit is not None and not (cases.unit == unit or cases.unit.startswith(f"{unit}-"))) or (
                    item is not None and item not in cases.items and item not in cases.try_its):
                continue
            chosen += 1
            found, errors = unit_tasks(book, cases, table, folder, item, solved)
        except (CasesError, OSError, yaml.YAMLError) as exc:
            report.errors.append(f"{where}: {exc}")
            continue
        tasks += found
        complete += [cases.unit] * cases.complete
        report.errors += [f"{where}: {error}" for error in errors]
    if (unit is not None or item is not None) and not chosen and not report.errors:
        report.errors.append(f"no {FILE} has {item or unit}")
    started = time.monotonic()
    results = run_tasks(tasks, default_jobs() if jobs is None else jobs, timeout)
    for result in results:
        report.errors += [f"{result.item}: {error}" for error in result.errors]
        report.warnings += [f"{result.item}: {warning}" for warning in result.warnings]
    if every_unit:
        report.warnings += _other_units(book, table, {path.parent.name for path in paths}, unit, item,
                                        default_jobs() if jobs is None else jobs, timeout)
    if paths and not book_flag(book.parent, book.name, "test_cases"):
        report.warnings.append("the book has cases, but no `test_cases: true` in books.yaml")
    units = len(list(book.glob("units/*/manifest.yaml")))
    note = (f"{len(paths)} of {units} units have cases ({len(complete)} complete); "
            f"{len(tasks)} items checked")
    if results:
        slowest = max(results, key=lambda result: result.seconds)
        note += (f" in {time.monotonic() - started:.0f} s, the slowest {slowest.item} in "
                 f"{math.ceil(slowest.seconds)} s")
    report.notes.append(note)
    small = [] if report.errors else [f"{task.item} ({', '.join(numbers)})" for task in tasks
             if task.cells is None and (numbers := _small_numbers(task))]
    if small:  # a Try-it gives a reason instead (`discloses`)
        report.notes.append("small numbers of the sets that the solution holds too, and the statement does not: "
                            + ", ".join(small))
    report.ok = not report.errors
    return report
