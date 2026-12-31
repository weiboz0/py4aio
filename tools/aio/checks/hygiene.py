from __future__ import annotations

import ast
from pathlib import Path

import nbformat
from jsonschema.exceptions import ValidationError

from tools.aio import case_program as cp
from tools.aio import tryits
from tools.aio.model import Report
from tools.aio.parity_audit import AuditError

LEAK_MARKERS = ("# SOLUTION", "answer_key")


def _student_notebooks(root: Path) -> list[Path]:
    candidates = [
        *root.glob("mocktests/*/problems/*.ipynb"),
        *root.glob("units/*/practice/*.ipynb"),
    ]
    return sorted(path for path in candidates if "solution" not in path.name)


def _solution_notebooks(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.ipynb")
        if "solution" in path.name or "solutions" in path.parts
    )


def _has_executable_assert(notebook: nbformat.NotebookNode) -> bool:
    for cell in notebook.get("cells", []):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(source)
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        if any(isinstance(node, ast.Assert) for node in ast.walk(tree)):
            return True
    return False


def _tryit_errors(folder: Path) -> list[str]:
    """What a unit's lesson may not show of its Try-its (plan aio-007), and no stored outputs."""
    errors: list[str] = []
    found, _match = tryits.unit_tryits(folder)
    parts = tryits.unit_cells(folder)
    for part, cells in parts.items():
        starters = tryits.lesson_starters(cells)
        for index, cell in enumerate(cells):
            where = f"{folder / part}: cell {index + 1}"
            tags = cell.metadata.get("tags", [])
            if "tryit" in cell.metadata or tryits.VERIFY_TAG in tags:
                errors.append(f"{where} belongs in {tryits.LESSON_SOLUTIONS}")
            if cell.cell_type == "markdown" and any(map(tryits.ANSWER_LINE.match, cell.source.split("\n"))):
                errors.append(f"{where} has an `**Answer:**` line")
            if index in starters and (cell.get("outputs") or cell.get("execution_count") is not None):
                errors.append(f"{where} is a Try-it starter with outputs")
    for item in found:
        if item.starter is None or item.solution is None:
            continue
        try:
            lines = set(tryits.student_lines(item))
        except cp.CaseError:
            continue  # cases-check says that it does not parse
        errors += [f"{folder / part}: cell {index + 1} holds the solution of Try-it {item.id}"
                   for part, cells in parts.items() for index, cell in enumerate(cells)
                   if lines and cell.cell_type == "code"
                   and lines <= {line.strip() for line in cell.source.split("\n")}]
    solutions = folder / tryits.LESSON_SOLUTIONS
    if solutions.is_file():
        errors += [f"{solutions}: cell {index} has stored outputs"
                   for index, cell in enumerate(tryits.read_notebook(solutions).cells, start=1)
                   if cell.get("outputs") or cell.get("execution_count") is not None]
    return errors


def check_hygiene(root: str | Path) -> Report:
    root = Path(root)
    errors: list[str] = []
    for path in _student_notebooks(root):
        try:
            notebook = nbformat.reads(path.read_text(), as_version=4)
        except ValueError as exc:  # NotJSONError and validation errors subclass ValueError
            errors.append(f"{path}: invalid notebook: {exc}")
            continue
        for index, cell in enumerate(notebook.get("cells", []), start=1):
            if cell.get("outputs") not in (None, []):
                errors.append(f"{path}: cell {index} has executed outputs")
            if cell.get("execution_count") is not None:
                errors.append(f"{path}: cell {index} has execution_count")
            source = cell.get("source", "")
            if isinstance(source, list):
                source = "".join(source)
            tags = set(cell.get("metadata", {}).get("tags", []))
            if any(marker in source for marker in LEAK_MARKERS) or "solution" in tags:
                errors.append(f"{path}: cell {index} contains solution marker")
    for path in _solution_notebooks(root):
        try:
            notebook = nbformat.reads(path.read_text(), as_version=4)
        except (ValidationError, ValueError) as exc:
            errors.append(f"{path}: invalid notebook: {exc}")
            continue
        if not _has_executable_assert(notebook):
            errors.append(f"{path}: solution notebook has no executable assert")
    for folder in sorted(path.parent for path in root.glob("units/*/manifest.yaml")):
        try:
            errors += _tryit_errors(folder)
        except AuditError as exc:
            if not any(str(folder) in error for error in errors):  # reported above when a solution
                errors.append(str(exc))
    return Report(name="hygiene-check", ok=not errors, errors=errors)
