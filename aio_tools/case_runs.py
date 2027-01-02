"""What the browser's Python must agree on for the aio items with test cases (plan aio-006 Phase E).

    scripts/browser-runs.sh --check | --write

which has this module write, for each item, its request as the page sends it, its case hashes, and programs
with the verdict that each case gets in CPython. `runner/scripts/case-runs.ts` then runs them all in the runner's own Pyodide and
harness, and passes an item only when every verdict is the same there:

- **the reference program**, whose every value has the exported hash: all sets in order, in reverse and
  each alone (design 019 D11: no set may depend on what ran before it);
- **independent solutions**, `aio_tools/tests/independent/<unit>.py`: `SOLUTIONS`, from an item to a list
  of `(whose, code)`. The code is what a student types: it runs below the item's own Given code, with its
  bans and its required answers, and must pass everything;
- **lists**: the reference with every array among its answers as a nested list, at the end of the
  program and in what its functions return;
- **numbers**: the reference with every plain number and truth value as NumPy's own, which is what a student
  who forgets `int(...)` hands in: where a type is asked for, the words of the complaint are compared;
- **value mutants** (`parity_audit.MUTANTS`): the reference with every answer replaced by that wrong
  value. One program holds all of an item's answers, so a mutant is tried on every answer, and not on
  one answer at a time as `cases-check` does;
- **authored mistakes**, `aio_tools/tests/mistakes/<unit>.py`.

Whether a list ought to pass and a mutant to fail is `cases-check`'s to say. Here a program is right when
both runtimes say the same of each of its cases. An item's row in `browser_runs.json` is `<key>#cases`,
and says `ok` or `failed`, never why: the job file and the report hold solutions and stay in `build/`.
"""

from __future__ import annotations

import argparse
import hashlib
import inspect
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from aio_tools import case_program as cp
from aio_tools import cases as cc
from aio_tools import parity_audit as audit
from aio_tools import site_cases, site_runnable
from aio_tools.books import load_book_catalog, unit_dir

_LIBRARY = re.compile(r"^    import (?:numpy as np|pandas as pd)\n", re.MULTILINE)
# Part of the program text that the browser records are of, so it stays byte for byte, with the package's
# old name in it (plan sep-003): that name is not read, because `aio_tools.case_program` always answers to
# the plain one.
_CHANGE = '''

def __aio_module__():
    import contextlib, copy, math, sys, types
    from collections.abc import Callable, Iterable, Mapping
    from typing import Any
    cp = sys.modules.get("case_program") or sys.modules["tools.aio.case_program"]
    class pd:  # an item without pandas has a Python without it: nothing is a table there
        Series = DataFrame = Index = type("NoTable", (), {{}})
    with contextlib.suppress(ImportError):
        import pandas as pd
    class np:  # and one in plain Python has no arrays
        ndarray = bool_ = number = floating = type("NoArray", (), {{}})
        class random:
            Generator = RandomState = type("NoGenerator", (), {{}})
        def asarray(value):
            raise TypeError
    with contextlib.suppress(ImportError):
        import numpy as np
{helpers}
    return locals()

__aio__ = __aio_module__()
'''


def as_numpy(value: Any) -> Any:
    """`value` with every plain number and truth value in it as NumPy's own."""
    import numpy as np

    if type(value) in (int, float, bool):
        return np.asarray(value)[()]
    if type(value) in (list, tuple):
        return type(value)(as_numpy(item) for item in value)
    if type(value) is dict:
        return {key: as_numpy(item) for key, item in value.items()}
    return value


def _helpers() -> str:
    """The wrong values and the lists of `cases.py`, as source that a program can carry."""
    source = "\n\n".join(_LIBRARY.sub("", inspect.getsource(item)) for item in (
        cc.same_value, cc._as_array, cc._kind, cc._signature, cc.same_type, cc.as_lists, cc._NoMutant,
        cc.mutate, cc._tried, cc._Outermost, cc._wrong, as_numpy))
    return _CHANGE.format(helpers="\n".join(f"    {line}" if line else "" for line in source.split("\n")))


def changed_program(reference: str, results: list[str], functions: list[str], change: str) -> str:
    """`reference` with every result and function result changed at its end: `lists`, `numbers`, or a mutant's
    name."""
    value = {"lists": "__aio__['as_lists'](value)", "numbers": "__aio__['as_numpy'](value)"}.get(
        change, f"__aio__['_wrong'](value, {change!r}, first)")
    lines = [f"{reference}\n{_helpers()}", "def __aio_change__(_name, value, first=()):",
             f"    return {value}", ""]
    if change != "first-argument":  # only a function has one
        lines += [f"if {name!r} in globals():\n    {name} = __aio_change__({name!r}, {name})" for name in results]
    lines += [f"globals().update(__aio__['_Outermost'](globals(), {functions!r}, __aio_change__).wrapped)"]
    return "\n".join(lines) + "\n"


@dataclass
class RunsTask(site_cases.DigestTask):
    """`DigestTask` with the hashes that the exporter made and the packages of the item's Python."""

    hashes: list[str] = field(default_factory=list)
    packages: list[str] = field(default_factory=list)


def _verdicts(cased: site_cases.Cased, submission: cp.Submission, right: dict[tuple[int, int], str],
              finishes: bool = True) -> list[list[str]]:
    """Per case: its status, whether its value is the right one, and what the student is told, in CPython."""
    hooks = cc._Watch()
    session = cp.Session(submission, hooks)
    found = {}
    for case in cased.cases:
        for outcome in session.case(case):
            same = outcome.status == "value" and outcome.text == right[case.set, outcome.index]
            found[case.set, outcome.index] = [outcome.status, "right" if same else "wrong", outcome.detail]
    if finishes and hooks.failed:  # a change that did not happen would agree everywhere
        raise RuntimeError("the program does not finish")
    return [found[set_, part] for _number, set_, part in cased.numbered]


def _programs(task: RunsTask, folder: str) -> dict[str, Any] | str:
    """The item's programs and their verdicts in CPython, or what is wrong with them."""
    with cc.disposable_process(task, folder):
        cased = site_cases.Cased(task.item, task.set_, task.row, task.entry, Path(task.statement),
                                 Path(task.solution), Path(task.book), task.cells)
        check = cc.ItemCheck(task)
        code = audit._code(check.solution)
        check.split, check.cases = cased.split, cased.cases
        check.reference, check.editor = cp.reference_program(code), cp.reference_editor(cased.split.given, code)
        check.forward()
        if check.result.errors:
            return f"{task.item}: run cases-check: its reference does not pass"
        right = {key: outcome.text for key, outcome in check.outcomes.items()}
        functions = check.functions(check.runs[cased.cases[0].set])
        sources = [("reference", check.reference)]
        sources += [(change, changed_program(check.reference, check.results(), functions, change))
                    for change in ("lists", "numbers", *audit.MUTANTS)
                    if change != "numbers" or task.packages]  # each of the packages brings numpy
        for number, (what, old, new) in enumerate(task.mistakes, 1):
            if check.reference.count(old) != 1:
                return f"{task.item}: run cases-check: the mistake {what!r} does not apply"
            sources.append((f"mistake {number}: {what}", check.reference.replace(old, new)))
        programs = [{"name": name, "own": False, "code": source,
                     "verdicts": _verdicts(cased, cp.Submission("", source), right,
                                           not name.startswith("mistake"))} for name, source in sources]
        everything = [["value", "right", ""]] * len(cased.numbered)
        if programs[0]["verdicts"] != everything:
            return f"{task.item}: its reference gives another value when it runs again"
        for number, (whose, source) in enumerate(task.independent, 1):
            submission = cp.Submission(cased.split.given, source, tuple(cased.split.placeholders))
            if _verdicts(cased, submission, right) != everything:
                return f"{task.item}: the independent solution {number} does not pass in CPython"
            programs.append({"name": f"independent {number}: {whose}", "own": True, "code": source,
                             "verdicts": everything})
    return {"programs": programs}


def _work(task: RunsTask, folder: str) -> dict[str, Any] | str:
    try:
        return _programs(task, folder)
    except Exception as exc:  # noqa: BLE001 - one item must not hide the others; for a local report
        return f"{task.item}: {type(exc).__name__}"


def write_jobs(repo_root: Path, book: str, out: Path, *, jobs: int | None = None,
               tests: Path | None = None, runs: Path | None = None) -> tuple[int, int, list[str]]:
    """The items with cases that run on the site: how many, how many programs, and what is wrong."""
    from aio_tools.site_export import AioSiteExporter

    exporter = AioSiteExporter(repo_root, book, runs, jobs)
    tests = repo_root if tests is None else tests
    tasks, items, errors = [], [], []
    for cased, raw, unit in exporter._cased_rows():
        facts = exporter.solution_facts(raw, unit)
        if "cases" not in facts:
            errors.append(f"{cased.id}: it has cases, and does not run in the browser")
            continue
        file = unit.replace("-", "_") + ".py"
        key = exporter._item_key(raw, unit)
        tasks.append(RunsTask(
            cased.id, cased.set_, cased.row, cased.entry, str(cased.statement), str(cased.solution),
            str(cased.book), cc.read_mistakes(tests / cc.MISTAKES / file).get(cased.id, []),
            cc.read_independent(tests / cc.INDEPENDENT / file).get(cased.id, []), cased.cells, key=key,
            hashes=facts["cases"], packages=facts["packages"]))
        folder_name = cased.statement.parent.relative_to(exporter.root).as_posix()
        names = exporter.runnable.files(exporter.rel(unit_dir(exporter.root, unit)))
        items.append({"key": key + site_runnable.CASES, "salt": key, "packages": facts["packages"], "cwd": folder_name,
                      "files": site_runnable._mounted(exporter.root, names), "program": cased.program(),
                      "cases": cased.fields(facts["cases"])["cases"]})
    found = cc.supervise(tasks, _work, cc.default_jobs() if jobs is None else jobs, timeout=300)
    ready = []
    for task, item, made in zip(tasks, items, found, strict=True):
        if isinstance(made, str):
            errors.append(f"{task.item}: {made}" if isinstance(made, cc.Failed) else made)
            continue
        item |= made
        item["digest"] = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
        ready.append(item)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"book": book, "rows": str(runs or site_runnable.RUNS), "items": ready},
                              ensure_ascii=False, indent=1), encoding="utf-8")
    return len(ready), sum(len(item["programs"]) for item in ready), errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The jobs of the two-runtime run of the test cases")
    parser.add_argument("command", choices=["jobs"])
    parser.add_argument("--book", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[1]
    out = args.out.resolve()
    if not out.is_relative_to(load_book_catalog(repo_root).by_id(args.book).root / "build"):
        parser.error("the job file holds solutions: write it under the book's build/")
    items, programs, errors = write_jobs(repo_root, args.book, out)
    print(f"{args.book}: {items} items with cases, {programs} programs -> {out}")
    for error in errors:
        print(f"FAIL: {error}")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
