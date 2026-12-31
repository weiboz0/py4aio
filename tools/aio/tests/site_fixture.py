"""A small synthetic aio site book for the site-export tests (plan aio-003 D, H.1, H.3).

`site_book(tmp_path)` writes a repo with one `content_model: aio`, `site: true` book `aio-ml`:
one unit `01-F1-alpha` (an overview, one session, a review, six practice rows) and one mock test
`r1-001` (a theory problem with two sub-parts, a notebook problem, hidden solutions and rubric).
The `HIDDEN_*` strings live only in hidden sources; the export must never ship them.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path

import yaml

PNG = base64.b64encode(b"\x89PNG\r\n\x1a\nfixture-image").decode("ascii")

HIDDEN_CODE = "def hidden_solver(x):\n    return x * 4141 + 17"
HIDDEN_PROSE = "The trick is to multiply by the secret constant and then add seventeen at the end."
HIDDEN_ASSIGN = 'answer_p03 = "C"'
SEED_CELL = "import numpy as np\n\nSEED = 20260804\nrng = np.random.default_rng(SEED)"
SET_A_SOLUTION = "def visible_solver(x):\n    return x + 1"
RUBRIC_LINE = "Award full credit only when the student shows the telescoping argument clearly."
MARKER_LINE = "- r1-001-p01-1: answer: C"
NUMERIC_KEY = "31415"
MOCK_HIDDEN_CODE = "def mock_hidden(v):\n    return v ** 2 - 271828"


def write_yaml(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(value, sort_keys=False, allow_unicode=True), encoding="utf-8")


def write_notebook(path: Path, name: str, cells: list[tuple]) -> None:
    """`cells`: (kind, source) or (kind, source, outputs); ids are `<name>-<n>`."""
    raw = []
    for number, cell in enumerate(cells):
        kind, source = cell[0], cell[1]
        data: dict = {"cell_type": kind, "id": f"{name}-{number}", "metadata": {}, "source": source}
        if kind == "code":
            data["execution_count"] = None
            data["outputs"] = list(cell[2]) if len(cell) > 2 else []
        raw.append(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"cells": raw, "metadata": {}, "nbformat": 4, "nbformat_minor": 5}),
                    encoding="utf-8")


def stream(text: str) -> dict:
    return {"output_type": "stream", "name": "stdout", "text": text}


def image() -> dict:
    return {"output_type": "display_data", "metadata": {},
            "data": {"image/png": PNG, "text/plain": "<Figure size 640x480 with 1 Axes>"}}


def _practice(unit: Path, number: str, statement: list[tuple], solution: list[tuple]) -> None:
    write_notebook(unit / "practice" / f"{number}.ipynb", f"{number}", statement)
    write_notebook(unit / "practice" / f"{number}_solution.ipynb", f"{number}s", solution)


def site_book(tmp_path: Path) -> Path:
    """Write the synthetic repo; return its root."""
    repo = tmp_path / "repo"
    book = repo / "aio-ml"
    write_yaml(repo / "books.yaml", {"books_version": 2, "books": [{
        "id": "aio-ml", "number": 4, "root": "aio-ml", "title": "Fixture ML",
        "subtitle": "Round 1: Fixtures", "depends_on": [], "content_model": "aio", "aio_round": 1,
        "dependency_group": "aio", "publication": True, "site": True}]})
    (book / "syllabus.md").parent.mkdir(parents=True, exist_ok=True)
    (book / "syllabus.md").write_text(
        "# Syllabus\n\n<!-- syllabus-canonical -->\n```yaml\n"
        + yaml.safe_dump({"syllabus_version": 1, "concepts": [
            {"id": "alpha-idea", "cluster": "basics"}, {"id": "beta-idea", "cluster": "basics"}]})
        + "```\n", encoding="utf-8")
    write_yaml(book / "publication.yaml", {
        "publication_version": 1, "student_answers": {"set": "A"},
        "chapters": [{"unit": "F1-alpha", "title": "Alpha Basics"}],
        "mocktests": ["r1-001"], "audit": {"page_warning": 1200}})
    (book / "site.yaml").write_text("classification: proposed\nfixture_budget_kb: 130\n",
                                    encoding="utf-8")

    unit = book / "units" / "01-F1-alpha"
    row = {"concepts": ["alpha-idea"], "difficulty": "intro"}
    write_yaml(unit / "manifest.yaml", {
        "unit": "F1-alpha", "concepts_taught": ["alpha-idea", "beta-idea"], "concepts_used": [],
        "practice": [
            {"id": "F1-p01", "type": "mc", "set": "A", **row, "path": "practice/p01.ipynb",
             "solution_path": "practice/p01_solution.ipynb"},
            {"id": "F1-p02", "type": "drill", "set": "A", **row, "path": "practice/p02.ipynb",
             "solution_path": "practice/p02_solution.ipynb"},
            {"id": "F1-p03", "type": "constrained-coding", "set": "B", **row,
             "path": "practice/p03.ipynb", "solution_path": "practice/p03_solution.ipynb"},
            {"id": "F1-p04", "type": "mc", "set": "B", **row, "path": "practice/p04.ipynb",
             "solution_path": "practice/p04_solution.ipynb"},
            {"id": "F1-p05", "type": "mc-normal-form", "set": "A", **row, "path": "practice/p05.ipynb",
             "solution_path": "practice/p05_solution.ipynb"},
            {"id": "F1-p06", "type": "mc", "set": "A", "concepts": ["beta-idea"],
             "difficulty": "core", "path": "practice/p06.ipynb",
             "solution_path": "practice/p06_solution.ipynb"},
        ]})
    write_notebook(unit / "lesson.ipynb", "ov", [
        ("markdown", "# F1-alpha — Alpha Basics (Unit Overview)\n\nOVERVIEW text.\n\n## Goals\n\n- learn"),
        ("code", "print('needs export-time output')"),
        ("markdown", "<!-- api-card -->\n## Code in this unit\n\n- `np.ones` — ones"),
    ])
    write_notebook(unit / "lessons" / "01-first.ipynb", "s1", [
        ("markdown", ("# F1-alpha — Session 1: First Steps\n\nLESSONPROSE about $x$.\n\n"
                      "**Checkpoint 1.** What is 2 + 2?\n\n"
                      "<details><summary><b>Checkpoint 1</b></summary>\n\nDETAILSBODY four\n\n"
                      "</details>\n")),
        ("code", "print('LESSONCODE')", [stream("LESSONCODE\n")]),
        ("code", "plt.plot([1, 2])", [image()]),
        ("markdown", "## Self-quiz answers\n\nOPENANSWER the answer is seven."),
        ("code", "ANSWERCODE = 7", [stream("")]),
        ("markdown", "## Next topic\n\nAFTERSECTION prose."),
    ])
    write_notebook(unit / "review.ipynb", "rv", [
        ("markdown", ("# F1-alpha — Unit Review\n\nREVIEWTEXT\n\n"
                      "<details><summary>Self-quiz answers</summary>\n\nREVIEWANSWER\n\n</details>")),
    ])
    meta = "**Type:** {type} · **Difficulty:** intro · **Concepts:** alpha-idea"
    mc_body = ("Which is right?\n\nA. one\n\nB. two\n\nC. three\n\nD. four\n\nE. five\n\n"
               "Record your choice as a single capital letter in the code cell below.")
    _practice(unit, "p01", [
        ("markdown", "# F1-alpha — Practice p01\n\n" + meta.format(type="multiple choice")),
        ("markdown", mc_body), ("code", 'answer_p01 = "?"')],
        [("markdown", "# F1-alpha — Practice p01 — Solution"), ("code", SEED_CELL),
         ("code", 'answer_p01 = "B"'), ("markdown", "**Why.** Option B is the only consistent one.")])
    _practice(unit, "p02", [
        ("markdown", "# F1-alpha — Practice p02\n\n" + meta.format(type="drill")),
        ("markdown", "**Task A — add.** Write `visible_solver(x)` returning x plus one. Then print it."),
        ("markdown", "**Task B — test.** Call it on 3."),
        ("code", "# YOUR CODE HERE")],
        [("markdown", "# F1-alpha — Practice p02 — Solution"), ("code", SEED_CELL),
         ("code", SET_A_SOLUTION), ("markdown", "**Answer.** visible_solver(3) is 4.")])
    _practice(unit, "p03", [
        ("markdown", "# F1-alpha — Practice p03\n\n" + meta.format(type="constrained coding")),
        ("markdown", "Your program must:\n\n- define `hidden_solver(x)`;\n- print its value at 2."),
        ("code", "# YOUR CODE HERE"), ("code", 'answer_p03 = "?"')],
        [("markdown", "# F1-alpha — Practice p03 — Solution"), ("code", SEED_CELL),
         ("code", HIDDEN_CODE), ("markdown", HIDDEN_PROSE), ("code", HIDDEN_ASSIGN)])
    _practice(unit, "p04", [
        ("markdown", "# F1-alpha — Practice p04\n\n" + meta.format(type="multiple choice")),
        ("markdown", mc_body), ("code", 'answer_p04 = "?"')],
        [("markdown", "# F1-alpha — Practice p04 — Solution"), ("code", 'answer_p04 = "D"')])
    _practice(unit, "p05", [
        ("markdown", "# F1-alpha — Practice p05\n\n" + meta.format(type="normal form")),
        ("markdown", "Give the integer normal form."), ("code", "answer_p05 = None")],
        [("markdown", "# F1-alpha — Practice p05 — Solution"),
         ("code", "from fractions import Fraction\nanswer_p05 = Fraction(1, 3)")])
    _practice(unit, "p06", [
        ("markdown", "# F1-alpha — Practice p06\n\n" + meta.format(type="multiple choice")),
        ("markdown", mc_body), ("code", 'answer_p06 = "?"')],
        [("markdown", "# F1-alpha — Practice p06 — Solution"),
         ("code", "choices = 'ABCDE'\nanswer_p06 = choices[4]"),
         ("code", 'valid = ["E"]\nassert valid == ["E"] and answer_p06 == "E"')])

    mock = book / "mocktests" / "r1-001"
    (mock / "test.md").parent.mkdir(parents=True, exist_ok=True)
    (mock / "test.md").write_text(
        "---\ntest: r1-001\nduration_minutes: 60\ntotal_points: 30\ninstructions:\n"
        "  - Answer every part.\npoints_by_section:\n  concept-block: 15\n---\n\n"
        "# Mock Test r1-001\n\n**Duration: 60 minutes · Total: 30 points**\n", encoding="utf-8")
    write_yaml(mock / "manifest.yaml", {"test": "r1-001", "problems": [
        {"id": "r1-001-p01-1", "section": "concept-block", "points": 10, "type": "theory",
         "difficulty": "intro", "concepts": ["alpha-idea"], "answer_key": "C",
         "spec": "SPECTEXT a secret item design", "files": ["theory/p01.md"]},
        {"id": "r1-001-p01-2", "section": "concept-block", "points": 5, "type": "theory",
         "difficulty": "core", "concepts": ["alpha-idea"], "answer_key": int(NUMERIC_KEY),
         "answer_tolerance": 0, "files": ["theory/p01.md"]},
        {"id": "r1-001-p02-1", "section": "engineering", "points": 15, "type": "programming",
         "difficulty": "core", "concepts": ["beta-idea"], "answer_key": "0.125",
         "files": ["problems/p02.ipynb"]},
    ]})
    (mock / "theory").mkdir(parents=True, exist_ok=True)
    (mock / "theory" / "p01.md").write_text(
        "# Problem 1.\n\n## Part 1.1 (10 points)\n\nWhich option?\n\n## Part 1.2 (5 points)\n\n"
        "Compute the value.\n", encoding="utf-8")
    write_notebook(mock / "problems" / "p02.ipynb", "mp2", [
        ("markdown", "# Problem 2.\n\nImplement `mock_hidden(v)`."), ("code", "# YOUR CODE HERE")])
    write_notebook(mock / "solutions" / "p02_solution.ipynb", "mp2s", [
        ("markdown", "# Problem 2 — Solution"), ("code", MOCK_HIDDEN_CODE)])
    (mock / "solutions" / "answers.md").write_text(
        f"# Answers\n\n{MARKER_LINE}\n\n  Option C names the only unsupervised task in the list.\n\n"
        f"- r1-001-p01-2: answer: {NUMERIC_KEY}\n", encoding="utf-8")
    (mock / "rubric.md").write_text(
        f"# Rubric\n\n| Part | Points |\n|---|---|\n\n- {RUBRIC_LINE}\n\n\\[\nx = y\n\\]\n",
        encoding="utf-8")
    (mock / "data").mkdir(parents=True, exist_ok=True)
    (mock / "data" / "train.csv").write_text("DATAROW,1\n", encoding="utf-8")

    (book / "back-matter").mkdir(parents=True, exist_ok=True)
    (book / "back-matter" / "glossary.md").write_text(
        "# Glossary\n\n**Alpha idea** — The first idea. *(F1)*\n<!-- concept: alpha-idea -->\n\n"
        "**Beta idea** — The second idea. *(F1)*\n<!-- concept: beta-idea -->\n", encoding="utf-8")
    (book / "back-matter" / "notation.md").write_text("# Notation\n\n$x$ is a vector.\n",
                                                      encoding="utf-8")
    return repo


def empty_outputs(repo_root, book, path):
    """A `site_outputs.notebook_outputs` stand-in: one empty output list per code cell."""
    cells = json.loads(Path(path).read_text(encoding="utf-8"))["cells"]
    return [[] for cell in cells if cell["cell_type"] == "code"]


def runner_files(repo: Path) -> None:
    """The runner's package list and pin, and a git index: what decides which code runs."""
    import shutil
    import subprocess

    root = Path(__file__).resolve().parents[3]
    (repo / "runner").mkdir(exist_ok=True)
    for name in ("packages.json", "package.json"):
        shutil.copy(root / "runner" / name, repo / "runner" / name)
    for command in (["init", "-q"], ["add", "-A"]):
        subprocess.run(["git", "-C", str(repo), *command], check=True)
