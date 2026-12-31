"""The program cases of an aio item, as the site gets them (plan aio-006 Phase C; design 019 D3, D5).

The exporter ships an allow-listed projection of an item's audit row and its `cases.yaml` entry:
`program` (what is run and observed), `cases` (a number, a set, a part and a hash) and the checklist.
It never ships an expected value, or a field that says how the cases were chosen: `require`,
`unreachable`, `combinations`, `survives`, the flags `enumerable`, `scalar`, `predicate` and `invariant`,
`under`, and `note` stay behind.

Everything here comes from the statement, the table and `cases.yaml`, except the hashes and a Try-it's row,
which `tryits.grading_row` computes from its cells as `parity-audit` computes the table's. These are made by
`digests`, which runs the solution in a process of its own and returns nothing but them: a case's hash is
`case_hash(item key, n, …)` over the value's n1 text, framed as an observation with no printed output.
Only `AioSiteExporter.solution_facts` calls it.
"""

from __future__ import annotations

import io
import re
import tokenize
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tools.aio import case_program as cp
from tools.aio import cases as cc
from tools.aio import parity_audit as audit

RULES_LINE = ("I kept to this problem's rules: its allowed and banned tools, and the methods it asks for")
COMPLETION = "cases+checklist"
#: A checklist answer that is only a result's name; one in words keeps its words.
_NAME = re.compile(r"\A`?([^\W\d]\w*)`?\Z")
#: Words with which a statement sets a rule about the way an answer is found.
_RULE = re.compile(
    r"\b(?:ban(?:ned|s)?|forbidden|allowed|disallowed|must(?: not)?|may not|cannot|do not|don't|never|only|"
    r"without|avoid|no (?:\w+ )?(?:loops?|imports?|calls?)|not use|using|use|instead of|by hand)\b", re.IGNORECASE)


class CasesNotUsable(ValueError):
    """An item whose cases cannot be exported; the message quotes nothing of its solution."""


@dataclass
class Cased:
    """An item with cases: its row, its entry, and what the site gets.

    A Try-it has no notebook of its own: `cells` are its statement's and its solution's, `statement` and
    `solution` are the lesson part that it stands in, and its row is computed from its cells."""

    id: str
    set_: str
    row: dict[str, Any]
    entry: dict[str, Any]
    statement: Path
    solution: Path
    book: Path
    cells: tuple[list[audit.Cell], list[audit.Cell]] | None = None
    split: cp.Split = field(init=False)
    cases: list[cp.Case] = field(init=False)

    def __post_init__(self) -> None:
        if errors := cc.entry_errors(self.entry, self.row):
            raise CasesNotUsable(f"{self.id}: its cases.yaml entry is not valid ({errors[0]})")
        try:
            self.split = statement_split(audit._code(self.statement_cells), self.row)
            self.cases = cc.build_cases(self.row, self.entry, self.split)
        except (cp.CaseError, audit.AuditError) as exc:
            raise CasesNotUsable(f"{self.id}: its cases cannot be built: run cases-check") from exc

    @property
    def statement_cells(self) -> list[audit.Cell]:
        return audit.read_cells(self.statement) if self.cells is None else self.cells[0]

    @property
    def solution_cells(self) -> list[audit.Cell]:
        return audit.read_cells(self.solution) if self.cells is None else self.cells[1]

    @property
    def numbered(self) -> list[tuple[int, int, int]]:
        """(case number, set, part) of every case, in order."""
        pairs = [(case.set, part.index) for case in self.cases for part in case.parts]
        return [(number, *pair) for number, pair in enumerate(pairs, 1)]

    def checklist(self) -> list[str]:
        """The answers that the student ticks, and the standard line about the problem's rules. A Try-it has
        neither: it is right or wrong, and its rules are what its cases and its bans can see."""
        if self.cells is not None:
            return []
        lines = [_NAME.sub(r"`\1` is right", answer["what"]) for answer in self.row["answers"]
                 if answer["place"] == "checklist"]
        shown = "\n".join(cell.source for cell in self.statement_cells)
        return [*lines, RULES_LINE] if self.row.get("forbid") or _RULE.search(shown) else lines

    def program(self) -> dict[str, Any]:
        """The allow-listed projection. A field with nothing in it is absent."""
        answers = audit._parts(self.row)
        found = {part.index: part for case in self.cases for part in case.parts}
        entry_rounding = self.entry.get("rounding")
        by_part = isinstance(entry_rounding, dict) and not set(entry_rounding) & {"decimals", "digits"}
        parts = []
        for index in sorted(found):
            answer = answers[index]
            rounding = entry_rounding.get(answer["what"]) if by_part else entry_rounding
            parts.append({"index": index, "what": answer["what"], "observe": answer["observe"],
                          **({"rounding": dict(rounding)} if rounding else {}),
                          **{key: answer[key] for key in ("strict", "container", "raises") if key in answer}})
        sets = []
        for case in self.cases:
            one: dict[str, Any] = {"set": case.set}
            if case.replace:
                one["replace"] = [{"target": item.target, "expected": item.expected, "source": item.source}
                                  for item in case.replace]
            if case.arguments:
                one["arguments"] = [{"target": item.target, "source": item.source}
                                    for item in case.arguments]
            if case.setup:
                one["setup"] = case.setup
            sets.append(one)
        presence = [{"name": answer["presence"]["name"], "kind": answer["presence"]["kind"]}
                    for answer in self.row["answers"] if "presence" in answer]
        forbid = [{key: entry[key] for key in ("banned", "scope", "allow") if entry.get(key)}
                  for entry in self.row.get("forbid", [])]
        return {
            "given": self.split.given, "editor": self.split.editor,
            "placeholders": [{"target": item.target, "source": item.source}
                             for item in self.split.placeholders],
            "sets": sets, "parts": parts,
            **({"forbid": forbid, "bans": cp.describe_forbid(forbid)} if forbid else {}),
            **({"presence": presence} if presence else {}),
        }

    def fields(self, hashes: list[str]) -> dict[str, Any]:
        """What the item gains in the bundle."""
        checklist = self.checklist()
        return {
            "check": {"kind": "program-cases", "turtle": False, "confirmed": False},
            "cases": [{"n": number, "set": set_, "part": part, "hash": digest}
                      for (number, set_, part), digest in zip(self.numbered, hashes, strict=True)],
            "program": self.program(), "completion": COMPLETION,
            **({"also_check": checklist} if checklist else {}),
            **({"single_set": True} if "single_set" in self.row else {}),
        }

    def leaks(self) -> list[str]:
        """The fields that hold something of the solution which the statement does not show: Sets B and C.

        `parity-audit` and `cases-check` refuse the same in the sources; this reads what ships. It names
        the field and never what it found. Only the leak guard calls it."""
        return list(dict.fromkeys(where for where, _what in self.disclosed()))

    def disclosed(self) -> list[tuple[str, str]]:
        """(field, what it holds) of everything that ships and only the solution shows; `leaks` without the
        texts, and for a Try-it `tryits.disclosure_errors`, which may say them to an author."""
        statement, solution = self.statement_cells, self.solution_cells
        evidence = audit.Evidence(statement, solution, self.row.get("names", []),
                                  self.row.get("functions", []))
        shown = _flat("\n".join(cell.source for cell in statement))
        comments = [text for text in map(_flat, _comments(solution)) if len(text) >= 8 and text not in shown]
        tests = {answer["observe"] for answer in audit._parts(self.row)
                 if answer.get("predicate") or answer.get("invariant")}
        found = []
        for where, text in shipped_texts({"program": self.program(), "also_check": self.checklist()}):
            if text == RULES_LINE or where.startswith(("program/given", "program/editor", "program/placeholders",
                                                       "program/bans")):
                continue  # the statement's own code, and our own words
            leaks = [leak for leak in audit.find_leaks(text, evidence, test=text in tests)
                     # An item's own check asks about these (`cases.py`, `same_number`); a Try-it gives a reason.
                     if self.cells is not None or not (
                         where.startswith("program/sets") and cc._is_small_datum(leak))]
            if any(comment in _flat(text) for comment in comments):
                leaks.append("a comment of the solution")
            found += [(where, leak) for leak in leaks]
        return found


def _flat(text: str) -> str:
    return " ".join(text.split()).lower()


def _comments(cells: Iterable[audit.Cell]) -> Iterator[str]:
    for source in audit._code(cells):
        try:
            for token in tokenize.generate_tokens(io.StringIO(source).readline):
                if token.type == tokenize.COMMENT:
                    yield token.string.lstrip("# ")
        except (tokenize.TokenError, SyntaxError):
            continue


def shipped_texts(value: Any, where: str = "") -> Iterator[tuple[str, str]]:
    """(path, text) of every string in a part of the bundle, except enumerated words."""
    if isinstance(value, str):
        yield where, value
    elif isinstance(value, dict):
        for key, child in value.items():
            if key != "kind":
                yield from shipped_texts(child, f"{where}/{key}" if where else key)
    elif isinstance(value, list):
        for number, child in enumerate(value):
            yield from shipped_texts(child, f"{where}/{number}")


def statement_split(statement: list[str], row: dict[str, Any]) -> cp.Split:
    """`case_program.split_statement` without the solution: the audit's row already says which of the
    statement's assignments the solution writes differently."""
    differs = [f"{slot['name']} = __differs__" for slot in row.get("slots", [])
               if slot["style"] == "differs" and slot.get("name")]
    return cp.split_statement(statement, differs)


# --- a book's cases ------------------------------------------------------------------------------


def cased_items(book: Path, folder: Path, table: dict[str, Any] | None) -> dict[str, Cased]:
    """The items and the program Try-its of a unit's `cases.yaml`, by id; empty when it has none."""
    path = folder / cc.FILE
    if not path.is_file():
        return {}
    try:
        cases = cc.load_cases(path)
        tasks, errors = cc.unit_tasks(book, cases, table or {}, Path("/nowhere"))
    except (cc.CasesError, OSError) as exc:
        raise CasesNotUsable(f"{folder.name}/{cc.FILE}: {exc}") from exc
    if errors:
        # What is wrong with a Try-it may quote its answer; cases-check and teaching-check say it.
        first = errors[0].partition(":")[0] + ": run cases-check" if "Try-it" in errors[0] else errors[0]
        raise CasesNotUsable(f"{folder.name}/{cc.FILE}: {first}")
    return {task.item: Cased(task.item, task.set_, task.row, task.entry, Path(task.statement),
                             Path(task.solution), book, task.cells) for task in tasks}


# --- the hashes ----------------------------------------------------------------------------------


@dataclass
class DigestTask(cc.Task):
    """`cases.Task` with the item's key in the bundle, which salts its hashes."""

    key: str = ""


def _digest(task: DigestTask, folder: str) -> list[str] | None:
    """The hash of every case of one item, or None when its reference does not give them all.

    It runs in a process of its own, so nothing of the solution, its values or its errors comes back."""
    from tools.cases import load_case_norm
    from tools.export.normalise import case_hash

    try:
        frame = load_case_norm().frame_observation
        with cc.disposable_process(task, folder):
            cased = Cased(task.item, task.set_, task.row, task.entry, Path(task.statement),
                          Path(task.solution), Path(task.book), task.cells)
            hooks = cc._Watch()
            reference = cp.reference_program(audit._code(cased.solution_cells))
            session = cp.Session(cp.Submission("", reference), hooks)
            found = {}
            for case in cased.cases:
                for outcome in session.case(case):
                    if outcome.status != "value" or outcome.detail:
                        return None
                    found[case.set, outcome.index] = outcome.text
            if hooks.failed:
                return None
            return [case_hash(task.key, number, frame("", True, found[set_, part]))
                    for number, set_, part in cased.numbered]
    except Exception:  # noqa: BLE001 - whatever it is, it may quote the solution
        return None


def digests(items: Iterable[tuple[Cased, str]], jobs: int | None = None) -> dict[str, list[str] | None]:
    """Each item's case hashes, by its id; None for one whose cases do not all pass on its solution."""
    tasks = [DigestTask(item.id, item.set_, item.row, item.entry, str(item.statement), str(item.solution),
                        str(item.book), [], cells=item.cells, key=key) for item, key in items]
    found = cc.supervise(tasks, _digest, cc.default_jobs() if jobs is None else jobs)
    return {task.item: None if isinstance(hashes, cc.Failed) else hashes
            for task, hashes in zip(tasks, found, strict=True)}
