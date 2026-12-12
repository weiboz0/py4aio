"""The answer model: the ONLY module of the site export that reads solution material (design 012 D5).

Everything a solution notebook, a solution asset, a judge solver or an `assets/verify/**` helper holds
is read here and nowhere else in `tools/export/`. What leaves this module is:

- check data (`check_data`): a salted hash of a canonical text, the top-level asserts
  (`ast.unparse`, never a function body), fixture paths, or a requirements checklist taken from the
  statement;
- `answer_fields`: `after-attempt` plus the Student Book appendix text for odd unit exercises only,
  read through `tools.publish.student_answer_text` (so through `student_answer_sources`);
- concept ids (`solution_concepts`), never code;
- for the answer-model checks (plan 101 Phase F) only, the hidden corpora as data
  (`solution_code_cells`, `solution_asset_files`, `solution_markdown_paragraphs`, `canonical_texts`,
  `released_answers`, `shipped_asserts`, `check_texts`), which are never written into a bundle.

Programs run in a temporary copy of the entry's git-tracked files, with stdin from `/dev/null`,
`PYTHONHASHSEED=0` (1 on the expected-output rule's second run) and a timeout, so a run never
touches the repo tree or reads untracked scratch.
"""

from __future__ import annotations

import ast
import builtins
import functools
import hashlib
import json
import re
import resource
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

import nbformat

from tools.books import book_flag, book_path, publication_config, site_config
from tools.fake_turtle import imports_turtle
from tools.judge import ANSWER_LINE, JUDGE_TIMEOUT_S, REPO_ROOT, _fixture_pairs, outputs_match
from tools.publish import (
    ITEM,
    SOLUTION_SOURCE,
    VERIFY_TAG,
    challenge_solution_assets,
    entries,
    fenced_paragraphs,
    is_solution_source,
    item_groups,
    project_sections,
    solution_assets,
    student_answer_sources,
    student_answer_text,
    unit_challenges,
)
from tools.turtle_figure import turtle_segments
from tools.turtle_real import real_programs

from .normalise import WHITESPACE_MODES, answer_hash, case_hash, normalise
from .probe import sandbox_env
from .timing import TimingCache

if TYPE_CHECKING:  # pragma: no cover
    from .items import Item

RUN_TIMEOUT_S = 20
SOLUTION_PREFIX = {"unit": "ex", "checkpoint": "q", "project": "p"}
BUILTINS = frozenset(dir(builtins))
SAMPLE_INPUT = re.compile(r"^#{2,6} Sample Input\b.*$", re.MULTILINE)
SAMPLE_OUTPUT = re.compile(r"^#{2,6} Sample Output\b.*$", re.MULTILINE)
ANY_HEADING = re.compile(r"^#{1,6} ", re.MULTILINE)
FENCE = re.compile(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```", re.MULTILINE | re.DOTALL)
INLINE_CODE = re.compile(r"(?<!`)`([^`\n]+)`(?!`)")
IDENTIFIER = re.compile(r"[A-Za-z_]\w*")
NUMBER = re.compile(r"[-+−]?\d+(?:\.\d+)?")
LETTER = re.compile(r"[^\W\d_]")


# --- running programs ------------------------------------------------------------------------


@dataclass(frozen=True)
class RunResult:
    """One sandboxed run: `status` is `ok`, `error` or `timeout`."""

    status: str
    stdout: str
    stderr: str


@functools.cache
def tracked_paths(directory: Path) -> tuple[str, ...]:
    """The git-tracked files under `directory`, relative to it, sorted (never untracked scratch)."""
    result = subprocess.run(["git", "-C", str(directory), "ls-files", "-z", "--", "."],
                            capture_output=True, check=False)
    if result.returncode != 0:
        return ()
    names = [name for name in result.stdout.decode("utf-8").split("\0") if name]
    return tuple(sorted(name for name in names if (Path(directory) / name).is_file()))


def _run_once(entry_dir: Path, source: str, timeout_s: float, hash_seed: int = 0) -> RunResult:
    env = sandbox_env()
    env["PYTHONHASHSEED"] = str(hash_seed)
    with tempfile.TemporaryDirectory(prefix="py4kids-site-run-") as tmp:
        work = Path(tmp) / Path(entry_dir).name
        work.mkdir()
        for name in tracked_paths(Path(entry_dir)):
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(Path(entry_dir) / name, target)
        script = Path(tmp) / "_site_run.py"
        script.write_text(source, encoding="utf-8")
        try:
            result = subprocess.run([sys.executable, str(script)], cwd=work, env=env,
                                    stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                    timeout=timeout_s, check=False)
        except subprocess.TimeoutExpired as error:
            stdout = error.stdout or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode("utf-8", "replace")
            return RunResult("timeout", stdout, "")
    return RunResult("ok" if result.returncode == 0 else "error", result.stdout, result.stderr)


@functools.cache
def run_python(entry_dir: Path, source: str, attempt: int = 0,
               timeout_s: float = RUN_TIMEOUT_S) -> RunResult:
    """Run `source` once in a fresh temporary copy of the entry's tracked files.

    stdin is `/dev/null`, no display, and `PYTHONHASHSEED=<attempt>`. `attempt` separates deliberate
    repeat runs (the expected-output rule runs a solution twice) in the per-process cache, and its
    distinct hash seed exposes output that depends on set or dict-of-str iteration order, which
    differs between browser (Pyodide) workers.
    """
    return _run_once(Path(entry_dir), source, timeout_s, attempt)


def clear_caches() -> None:
    """Forget cached `git ls-files` listings and runs (tests that edit a fixture tree call this)."""
    tracked_paths.cache_clear()
    run_python.cache_clear()


# --- solution groups ---------------------------------------------------------------------------


def _solutions(entry_dir: Path):
    path = Path(entry_dir) / "solutions.ipynb"
    return nbformat.read(path, as_version=4) if path.is_file() else None


def attach_solutions(items: list[Item], entry_dir: Path, entry_kind: str) -> None:
    """Set each item's `solution_group` (or None when it has no matching solution section).

    Units map `## Exercise N` groups and unnumbered `Challenge N` sections; checkpoints `## Question N`;
    projects `Problem N` groups (by `item_groups`), or, without Problem headings, the solution's
    `## Milestone N` sections (`project_sections`). A milestone whose solution uses named sections
    (`## Lucky Guess`) has no numbered section, so it stays None (a self-check item).
    """
    notebook = _solutions(entry_dir)
    if notebook is None:
        for item in items:
            item.solution_group = None
        return
    cells = notebook.cells
    exercises: dict = {}
    challenges: dict = {}
    questions: dict = {}
    problems: dict = {}
    milestones: dict = {}
    if entry_kind == "unit":
        exercises = {group["number"]: group for group in item_groups(cells, "Exercise")[1]}
        challenges = {group["number"]: group for group in unit_challenges(cells)[1]}
    elif entry_kind == "checkpoint":
        questions = {group["number"]: group for group in item_groups(cells, "Question")[1]}
    else:
        problems = {group["number"]: group for group in item_groups(cells, "Problem")[1]}
        milestones = {section["milestone"]: section for section in project_sections(cells)
                      if section["milestone"] is not None}
    table = {"exercise": exercises, "challenge": challenges, "question": questions,
             "problem": problems, "milestone": milestones}
    for item in items:
        item.solution_group = table[item.mode].get(item.number)


def _code_cells(group) -> list:
    return [cell for cell in (group or {}).get("cells", [])
            if cell.cell_type == "code" and VERIFY_TAG not in cell.metadata.get("tags", [])]


def _solution_code(item: Item) -> str:
    return "\n\n".join(cell.source.rstrip() for cell in _code_cells(item.solution_group)
                       if cell.source.strip())


def solution_concepts(item: Item, concepts_of) -> list[str]:
    """Concept ids of the item's solution code (`concepts_of(source) -> ids`); only ids leave here."""
    found: set[str] = set()
    for cell in _code_cells(item.solution_group):
        if cell.source.strip():
            found.update(concepts_of(cell.source))
    return sorted(found)


# --- asserts ---------------------------------------------------------------------------------


def _top_level_asserts(item: Item) -> list[ast.Assert]:
    nodes: list[ast.Assert] = []
    for cell in _code_cells(item.solution_group):
        try:
            tree = ast.parse(cell.source)
        except SyntaxError:
            continue
        nodes.extend(node for node in tree.body if isinstance(node, ast.Assert))
    return nodes


def _bound_inside(node: ast.AST) -> set[str]:
    """Names an assert binds itself (comprehension targets, lambda parameters, walrus targets)."""
    bound: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.comprehension):
            bound.update(n.id for n in ast.walk(sub.target) if isinstance(n, ast.Name))
        elif isinstance(sub, ast.Lambda):
            arguments = sub.args
            for arg in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]:
                bound.add(arg.arg)
            for arg in (arguments.vararg, arguments.kwarg):
                if arg is not None:
                    bound.add(arg.arg)
        elif isinstance(sub, ast.NamedExpr):
            bound.add(sub.target.id)
    return bound


def assert_free_names(nodes: list[ast.Assert]) -> set[str]:
    """Every name the asserts load, other than Python builtins and names they bind themselves."""
    names: set[str] = set()
    for node in nodes:
        inner = _bound_inside(node)
        names.update(sub.id for sub in ast.walk(node)
                     if isinstance(sub, ast.Name) and isinstance(sub.ctx, ast.Load)
                     and sub.id not in BUILTINS and sub.id not in inner)
    return names


def _called_names(nodes: list[ast.Assert]) -> list[str]:
    called: list[str] = []
    for node in nodes:
        for sub in ast.walk(node):
            if (isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
                    and sub.func.id not in BUILTINS and sub.func.id not in called):
                called.append(sub.func.id)
    return called


def starter_bindings(source: str) -> set[str]:
    """Names a Starter binds at top level: `def`, `class` and assignment targets."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()
    bound: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bound.add(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                bound.update(n.id for n in ast.walk(target) if isinstance(n, ast.Name))
    return bound


def statement_code_names(statement: str) -> set[str]:
    """Identifiers named in the statement's inline code spans (single backticks, not fences)."""
    without_fences = FENCE.sub("", statement)
    return {name for span in INLINE_CODE.findall(without_fences) for name in IDENTIFIER.findall(span)}


def asserts_portability(item: Item) -> tuple[bool, str]:
    """(portable, reason) for the asserts rule (plan 101 D, proposal step 4)."""
    nodes = _top_level_asserts(item)
    if not nodes:
        return False, "no top-level assert in the solution"
    if not any(assert_free_names([node]) for node in nodes):
        return False, "asserts test no name the student writes"
    free = assert_free_names(nodes)
    known = starter_bindings(item.starter) | statement_code_names(item.statement_source)
    missing = sorted(free - known)
    if missing:
        return False, "asserts test the solution's own choices (" + ", ".join(missing) + ")"
    return True, f"{len(nodes)} portable top-level assert(s)"


def asserts_check(item: Item) -> tuple[str, list[str]]:
    """(`source`, `functions`): only the top-level asserts, unparsed, and the non-builtin names called."""
    nodes = _top_level_asserts(item)
    return "\n".join(ast.unparse(node) for node in nodes), _called_names(nodes)


# --- canonical texts -------------------------------------------------------------------------


def _uses_input(source: str) -> bool:
    return re.search(r"\binput\s*\(", source) is not None


def _unseeded_random(source: str) -> bool:
    return (re.search(r"(?m)^\s*(?:import random\b|from random import\b)", source) is not None
            and "seed(" not in source)


def _has_statements(source: str) -> bool:
    """False for a comment-only (or blank) cell: its AST body is empty. A cell that does not parse
    (a fix-the-bug starter) still counts as a program."""
    try:
        return bool(ast.parse(source).body)
    except SyntaxError:
        return True


def statement_program(item: Item) -> str | None:
    """The code a trace item asks about: the item's first code cell with a statement in it (a
    comment-only starter is skipped), else the first Python fence in its statement Markdown."""
    for cell in item.cells:
        if (cell.cell_type == "code" and cell.source.strip() and _has_statements(cell.source)
                and VERIFY_TAG not in cell.metadata.get("tags", [])):
            return cell.source
    for match in FENCE.finditer(item.statement_source):
        opener = item.statement_source[match.start():match.start(1)]
        if "python" in opener:
            return match[1]
    return None


def predict_run(item: Item) -> RunResult | None:
    program = statement_program(item)
    return None if program is None else run_python(item.entry_dir, program)


def expected_output_runs(item: Item) -> tuple[bool, str]:
    """(qualifies, reason) for the expected-output rule; runs the solution twice."""
    code = _solution_code(item)
    if not code:
        return False, "the solution has no code"
    if _uses_input(code) or _uses_input(item.starter):
        return False, "the solution or starter calls input()"
    if _unseeded_random(code) or _unseeded_random(item.starter):
        return False, "the solution uses random without seed()"
    first = run_python(item.entry_dir, code, 0)
    if first.status != "ok":
        return False, f"the solution run gives {first.status}"
    if not first.stdout.strip():
        return False, "the solution prints nothing"
    second = run_python(item.entry_dir, code, 1)
    if second.status != "ok" or second.stdout != first.stdout:
        return False, "the solution's output differs between two runs"
    return True, "the solution prints the same output on two runs"


WORD = re.compile(r"\w+|[^\w\s]")


def _contains_tokens(haystack: list[str], needle: list[str]) -> bool:
    size = len(needle)
    first = needle[0]
    return any(haystack[i] == first and haystack[i:i + size] == needle
               for i in range(len(haystack) - size + 1))


def output_fixed_by_statement(item: Item) -> bool:
    """Whether every non-empty normalised line of the solution's stdout occurs, as a whole token
    sequence, in the statement or the starter (its code cells and the `.py` files it ships).

    A free-design item's solution prints its own sample choices (`random.seed(4)`, a made-up name),
    which no correct student program has to reproduce; a worked sample or a fix-the-bug starter
    fixes the output, so the item can be checked by `expected-output` (plan 101 content review)."""
    stdout = run_python(item.entry_dir, _solution_code(item), 0).stdout
    texts = [item.statement_source, item.starter]
    for path in item.files:
        relative = path.split("/", 2)[2] if path.count("/") >= 2 else ""
        if relative.endswith(".py") and (item.entry_dir / relative).is_file():
            texts.append((item.entry_dir / relative).read_text(encoding="utf-8", errors="replace"))
    haystack = WORD.findall("\n".join(texts))
    lines = [line for line in normalise(stdout, case="sensitive").split("\n") if line.strip()]
    return bool(lines) and all(_contains_tokens(haystack, WORD.findall(line)) for line in lines)


def answer_line(item: Item) -> str:
    """The text of the solution's one `**Answer:** `…`` line; FAIL unless there is exactly one."""
    found = [answer for cell in (item.solution_group or {}).get("cells", [])
             if cell.cell_type == "markdown" for answer in ANSWER_LINE.findall(cell.source)]
    if len(found) != 1:
        raise ValueError(f"FAIL: {item.key}: expected exactly one **Answer:** line in the solution, "
                         f"found {len(found)}")
    return found[0]


def canonical_text(item: Item, kind: str) -> str:
    """The hidden canonical text of an `answer`, `predict` or `expected-output` item."""
    if kind == "answer":
        return answer_line(item)
    if kind == "predict":
        run = predict_run(item)
        if run is None or run.status != "ok" or not run.stdout.strip():
            raise ValueError(f"FAIL: {item.key}: predict needs a statement program with output")
        return run.stdout
    if kind == "expected-output":
        ok, reason = expected_output_runs(item)
        if not ok:
            raise ValueError(f"FAIL: {item.key}: expected-output: {reason}")
        return run_python(item.entry_dir, _solution_code(item), 0).stdout
    raise ValueError(f"no canonical text for check kind {kind}")


def derive_answer_format(canonical: str) -> dict:
    text = normalise(canonical, case="sensitive")
    if NUMBER.fullmatch(text):
        hint = "a number"
    elif "\n" not in text:
        hint = "one line"
    else:
        hint = "several lines"
    return {"case": "sensitive", "hint": hint}


ANSWER_FORMAT_KEYS = frozenset({"case", "hint", "aliases", "whitespace"})


def _valid_answer_format(authored) -> bool:
    if not isinstance(authored, dict) or not {"case", "hint"} <= set(authored) <= ANSWER_FORMAT_KEYS:
        return False
    if authored["case"] not in ("sensitive", "insensitive"):
        return False
    if not isinstance(authored["hint"], str) or not authored["hint"].strip():
        return False
    if "whitespace" in authored and authored["whitespace"] not in WHITESPACE_MODES:
        return False
    aliases = authored.get("aliases", {"-": "-"})
    return (isinstance(aliases, dict) and bool(aliases)
            and all(isinstance(k, str) and k and isinstance(v, str) for k, v in aliases.items()))


def answer_format(item: Item, canonical: str) -> tuple[dict, list[str]]:
    """The heading cell's `metadata.answer_format` (`{case, hint, aliases?, whitespace?}`), else a
    derived format. `aliases` maps a typed form to the canonical one (`{"^": "↑"}`); `whitespace`
    is `collapse` (the default) or `exact` (plan 102 Phase 0). Only authored keys ship, so a format
    without them is unchanged.

    A derived format on a canonical text with letters is reported (content work, plan 101 D).
    """
    authored = item.heading_cell.metadata.get("answer_format")
    if authored is not None:
        if not _valid_answer_format(authored):
            raise ValueError(f"FAIL: {item.key}: metadata.answer_format must be {{case, hint}} "
                             "(plus optional aliases, whitespace) with case sensitive|insensitive, "
                             "a non-empty hint, whitespace collapse|exact|lines and aliases a "
                             "non-empty "
                             "map of non-empty typed text to canonical text")
        fmt = {"case": authored["case"], "hint": authored["hint"]}
        if "aliases" in authored:
            fmt["aliases"] = dict(authored["aliases"])
        if "whitespace" in authored:
            fmt["whitespace"] = authored["whitespace"]
        return fmt, []
    notes = ["answer_format: derived (letters)"] if LETTER.search(canonical) else []
    return derive_answer_format(canonical), notes


def format_hash(key: str, canonical: str, fmt: dict) -> str:
    """`answer_hash` of `canonical` under an `answer_format` (its case, whitespace and aliases)."""
    return answer_hash(key, canonical, case=fmt.get("case", ""),
                       whitespace=fmt.get("whitespace", "collapse"), aliases=fmt.get("aliases"))


# --- fixtures ----------------------------------------------------------------------------------


def solver_stem(item: Item) -> str | None:
    if item.mode not in ("exercise", "question", "problem") or item.number is None:
        return None
    return f"{SOLUTION_PREFIX[item.entry_kind]}{item.number}"


def fixture_pairs(root: Path, book: str, item: Item) -> list[tuple[int, Path, Path]]:
    """(n, input, output) of a judge book item with a solver `assets/<prefix>N.py`, sorted by n."""
    stem = solver_stem(item)
    if stem is None or not book_flag(root, book, "judge"):
        return []
    assets = Path(item.entry_dir) / "assets"
    if not (assets / f"{stem}.py").is_file():
        return []
    findings: list[str] = []
    pairs = _fixture_pairs(assets / stem, item.entry_dir.name, stem, findings)
    numbered = []
    for inp, outp in pairs:
        if not inp.stem.isdigit():
            raise ValueError(f"FAIL: {item.key}: fixture {inp.name} is not numbered")
        numbered.append((int(inp.stem), inp, outp))
    return sorted(numbered)


def fixture_files(root: Path, book: str, item: Item) -> list[tuple[str, Path]]:
    """(bundle path, source file) of every fixture file the item ships (each pair once)."""
    stem = solver_stem(item)
    out = []
    for n, inp, outp in fixture_pairs(root, book, item):
        base = f"files/{item.entry_dir.name}/fixtures/{stem}/{n}"
        out.extend([(base + ".in", inp), (base + ".out", outp)])
    return out


def _sample_fence(statement: str, heading_pattern: re.Pattern) -> str | None:
    heading = heading_pattern.search(statement)
    if heading is None:
        return None
    rest = statement[heading.end():]
    following = ANY_HEADING.search(rest)
    section = rest[:following.start()] if following else rest
    fence = FENCE.search(section)
    return fence[1] if fence else None


def sample_input(statement: str) -> str | None:
    """The first code fence anywhere in the statement's first `Sample Input` section, or None."""
    return _sample_fence(statement, SAMPLE_INPUT)


def sample_output(statement: str) -> str | None:
    """The first code fence anywhere in the statement's first `Sample Output` section, or None
    (prose before the fence is skipped; plan acsl-cases-001 fixture rule 5)."""
    return _sample_fence(statement, SAMPLE_OUTPUT)


def solver_fingerprint(solver: Path, pairs: list[tuple[int, Path, Path]]) -> str:
    """sha256 over the solver's bytes and every fixture pair's (the timing cache's staleness key)."""
    digest = hashlib.sha256()
    for name, data in [("solver", Path(solver).read_bytes()),
                       *((f"{n}.{part}", path.read_bytes()) for n, inp, outp in pairs
                         for part, path in (("in", inp), ("out", outp)))]:
        digest.update(name.encode("utf-8") + b"\0" + str(len(data)).encode("ascii") + b"\0")
        digest.update(data)
    return "sha256:" + digest.hexdigest()


def item_fingerprint(entry_dir: Path, stem: str) -> str | None:
    """The fingerprint of the solver `assets/<stem>.py` and its fixtures, or None without one (the
    answer model's timing tie)."""
    assets = Path(entry_dir) / "assets"
    if not (assets / f"{stem}.py").is_file():
        return None
    pairs = [(int(inp.stem), inp, outp)
             for inp, outp in _fixture_pairs(assets / stem, Path(entry_dir).name, stem, [])
             if inp.stem.isdigit()]
    return solver_fingerprint(assets / f"{stem}.py", sorted(pairs))


MEASURE_REPEATS = 3


def _case_cpu_ms(script: Path, inp: Path, outp: Path, line_exact: bool, label: str) -> float:
    """One case's child CPU time (user + system, ms), run exactly as `tools/judge.py`'s
    `_run_case` runs it; the output must be judged correct."""
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    try:
        result = subprocess.run([sys.executable, str(script)],
                                input=inp.read_text(encoding="utf-8"), text=True,
                                capture_output=True, timeout=JUDGE_TIMEOUT_S, cwd=REPO_ROOT,
                                check=False)
    except subprocess.TimeoutExpired as error:
        raise ValueError(f"FAIL: {label}: solver exceeded {JUDGE_TIMEOUT_S}s on {inp.name}") from error
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if (result.returncode != 0 or not result.stdout.strip()
            or not outputs_match(result.stdout, outp.read_text(encoding="utf-8"),
                                 line_exact=line_exact)):
        raise ValueError(f"FAIL: {label}: solver fails its fixture {inp.name}; cannot measure")
    return 1000 * ((after.ru_utime - before.ru_utime) + (after.ru_stime - before.ru_stime))


def measure_solver(solver: Path, pairs: list[tuple[int, Path, Path]], line_exact: bool,
                   label: str, repeats: int = MEASURE_REPEATS) -> tuple[float, int]:
    """(the reference solver's maximum CPU ms across the cases, the number of cases); each case
    is the minimum of `repeats` runs, which drops scheduler noise."""
    worst = 0.0
    for _n, inp, outp in pairs:
        worst = max(worst, min(_case_cpu_ms(solver, inp, outp, line_exact, label)
                               for _ in range(repeats)))
    return worst, len(pairs)


# The `stdin-cases` check (schema 3.1.0; plan acsl-cases-001): a converted unit's program
# exercise, judged on its ten fixture cases as design 015 hashed cases, line by line.
STDIN_CASES_HINT = "Print exactly the lines the statement asks for."
LINES_FORMAT = {"case": "sensitive", "whitespace": "lines", "hint": STDIN_CASES_HINT}


def stdin_cases_check(root: Path, book: str, item: Item,
                      timings: TimingCache | None = None) -> tuple[dict, list[str]]:
    """The `stdin-cases` check body: `match: line`, the solver's `cpu_ms` (the committed timing
    cache, keyed by the solver's and its fixtures' fingerprint, as a fixtures item's) and the
    `lines` answer format. Its `cases` are the item's top-level `cases` (`case_export`); no
    fixture file is copied for it."""
    from tools.cases import is_converted

    if not is_converted(root, book, item):
        raise ValueError(f"FAIL: {item.key}: check-stdin-cases needs a program exercise "
                         "(assets/ex<N>.py) of a unit listed in fixture-cases.yaml")
    pairs = fixture_pairs(root, book, item)
    if not pairs:
        raise ValueError(f"FAIL: {item.key}: check-stdin-cases needs fixture pairs")
    solver = Path(item.entry_dir) / "assets" / f"{solver_stem(item)}.py"
    timings = timings if timings is not None else TimingCache(root, book)
    cpu_ms = timings.cpu_ms(item.key, solver_fingerprint(solver, pairs),
                            lambda: measure_solver(solver, pairs, True, item.key))
    return {"match": "line", "cpu_ms": cpu_ms, "answer_format": dict(LINES_FORMAT)}, []


def fixtures_check(root: Path, book: str, item: Item,
                   timings: TimingCache | None = None) -> tuple[dict, list[str]]:
    from tools.cases import is_converted

    if is_converted(root, book, item):
        raise ValueError(f"FAIL: {item.key}: its unit is in fixture-cases.yaml, so the program "
                         "exercise is check-stdin-cases, not check-fixtures (fixture rule 9)")
    pairs = fixture_pairs(root, book, item)
    if not pairs:
        raise ValueError(f"FAIL: {item.key}: check-fixtures needs a solver and fixture pairs")
    stem = solver_stem(item)
    timings = timings if timings is not None else TimingCache(root, book)
    solver = Path(item.entry_dir) / "assets" / f"{stem}.py"
    line_exact = book_flag(root, book, "acsl")
    cpu_ms = timings.cpu_ms(item.key, solver_fingerprint(solver, pairs),
                            lambda: measure_solver(solver, pairs, line_exact, item.key))
    budget = site_config(root, book).fixture_budget_kb * 1024
    sample = sample_input(item.statement_source)
    wanted = None if sample is None else normalise(sample, case="sensitive")
    cases, over, sample_seen = [], [], False
    for n, inp, outp in pairs:
        base = f"files/{item.entry_dir.name}/fixtures/{stem}/{n}"
        is_sample = (not sample_seen and wanted is not None
                     and normalise(inp.read_text(encoding="utf-8"), case="sensitive") == wanted)
        sample_seen = sample_seen or is_sample
        cases.append({"n": n, "in_file": base + ".in", "out_file": base + ".out", "sample": is_sample})
        if inp.stat().st_size + outp.stat().st_size > budget:
            over.append(n)
    notes = [] if sample_seen else ["fixtures: no pair matches the statement's Sample Input"]
    notes.extend(f"fixtures: case {n} over the {budget // 1024} KB budget" for n in over)
    match = "line" if line_exact else "token"
    return {"cases": cases, "match": match, "over_budget": over, "cpu_ms": cpu_ms}, notes


# --- self-check ------------------------------------------------------------------------------

LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+(.*\S)\s*$")


CODE_SPAN = re.compile(r"(`+)(.+?)(?<!`)\1(?!`)", re.DOTALL)


def _plain_prose(text: str) -> str:
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*\*|__|\*|_|`)", "", text)
    return re.sub(r"\s+", " ", text)


def _plain_masked(text: str) -> tuple[str, list[str]]:
    """`_plain` with each inline code span's text replaced by a placeholder, and those texts."""
    out, codes, position = [], [], 0
    for match in CODE_SPAN.finditer(text):
        out.append(_plain_prose(text[position:match.start()]))
        code = match[2]
        if code.startswith(" ") and code.endswith(" ") and code.strip():
            code = code[1:-1]
        out.append(f"\ue000{len(codes)}\ue001")
        codes.append(code)
        position = match.end()
    out.append(_plain_prose(text[position:]))
    return "".join(out).strip(), codes


CODE_MARK = re.compile("\ue000(\\d+)\ue001")


def _unmask(text: str, codes: list[str]) -> str:
    return CODE_MARK.sub(lambda match: codes[int(match[1])], text)


def _plain(text: str) -> str:
    """Markdown as plain text: links, emphasis and extra whitespace go, but an inline code span keeps
    its exact text (only its backticks go; CommonMark strips one space padding both ends)."""
    masked, codes = _plain_masked(text)
    return _unmask(masked, codes)


def self_check_requirements(item: Item) -> tuple[list[str], list[str]]:
    authored = item.heading_cell.metadata.get("requirements")
    if authored is not None:
        if (not isinstance(authored, list) or not authored
                or not all(isinstance(r, str) and r.strip() for r in authored)):
            raise ValueError(f"FAIL: {item.key}: metadata.requirements must be a non-empty list of text")
        return [r.strip() for r in authored], []
    statement = FENCE.sub("", item.statement_md)
    listed = [_plain(match[1]) for line in statement.split("\n") if (match := LIST_ITEM.match(line))]
    listed = [entry for entry in listed if entry]
    if listed:
        return listed, []
    return statement_sentences(statement)[:MAX_REQUIREMENTS] or [item.label], [
        "self-check: no list in the statement"]


def also_check(item: Item) -> list[str]:
    """The heading cell's `metadata.also_check`: requirements an automatic check cannot see (a method
    the statement demands), shown as a self-check list beside the check (plan 102 Phase 0)."""
    authored = item.heading_cell.metadata.get("also_check")
    if authored is None:
        return []
    if (not isinstance(authored, list) or not authored
            or not all(isinstance(entry, str) and entry.strip() for entry in authored)):
        raise ValueError(f"FAIL: {item.key}: metadata.also_check must be a non-empty list of text")
    return [entry.strip() for entry in authored]


def _tie_text(text: str) -> str:
    return normalise(_plain(text), case="insensitive")


def statement_tie_findings(item: Item, kind: str) -> list[str]:
    """`FAIL:` per authored `also_check` or `requirements` entry that does not occur in the item's
    statement (both as plain text, whitespace collapsed and casefolded; an entry's closing `.`, `!`
    or `?` may end a sentence the statement continues). Authored metadata earns check 2 allowance
    (`check_texts`), so this tie is what stops an entry copied from a solution (plan 102 rule 5)."""
    findings = []
    authored_also = item.heading_cell.metadata.get("also_check")
    if authored_also is not None and kind == "self-check":
        findings.append(f"FAIL: {item.key}: metadata.also_check on a self-check item "
                        "(use requirements)")
    statement = _tie_text(item.statement_md)
    for name in ("also_check", "requirements"):
        authored = item.heading_cell.metadata.get(name)
        if not isinstance(authored, list) or (name == "also_check" and kind == "self-check"):
            continue
        for entry in authored:
            if not isinstance(entry, str) or not entry.strip():
                continue
            text = _tie_text(entry)
            if text not in statement and text.rstrip(".!?") not in statement:
                findings.append(f"FAIL: {item.key}: metadata.{name} entry is not in the statement: "
                                f"{entry.strip()!r}")
    return findings


MAX_REQUIREMENTS = 6
SPECIFICATION = re.compile(r"^\*\*Specification:\*\*\s*")
NOTE = re.compile(r"^\*\*(?:No real version|Real version):\*\*")
BOLD_LABEL = re.compile(r"^\*\*[^*]+\*\*$")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _sentences(paragraph: str) -> list[str]:
    """The paragraph's plain sentences. A sentence never ends inside an inline code span
    (`print("Hi. Bye")`), so the split runs with every span masked (content review 1, [fable] 3)."""
    masked, codes = _plain_masked(paragraph)
    return [_unmask(s, codes) for s in SENTENCE_END.split(masked) if s]


def statement_sentences(statement: str) -> list[str]:
    """A self-check checklist from statement prose (fences already removed): the sentences of the
    `**Specification:**` paragraph when there is one; else every prose sentence, with headings,
    panels, tables, quotes, bold labels and the `**No real version:**` / `**Real version:**` notes
    left out."""
    prose = [p.strip() for p in re.split(r"\n\s*\n", statement)
             if p.strip() and not p.lstrip().startswith(("#", ":::", "|", ">", "```"))]
    specification = [SPECIFICATION.sub("", p) for p in prose if SPECIFICATION.match(p)]
    if any(p.strip() for p in specification):
        return [s for p in specification for s in _sentences(p)]
    return [s for p in prose if not NOTE.match(p) and not SPECIFICATION.match(p)
            and not BOLD_LABEL.match(p) for s in _sentences(p)]


# --- the check object and answer fields --------------------------------------------------------


def item_uses_turtle(item: Item) -> bool:
    """A turtle item (D4's three-part rule applies in part C): its starter or solution code, a
    starter asset it ships, or its solution asset imports turtle. Course turtle solutions live in
    `assets/solutions_exN*.py` and starters in named `assets/*.py`, not in notebook cells."""
    sources = [item.starter, _solution_code(item)]
    entry = item.entry_dir
    for path in item.files:
        rel = path.split("/", 2)[2] if path.count("/") >= 2 else ""
        if rel.endswith(".py") and (entry / rel).is_file():
            sources.append((entry / rel).read_text(encoding="utf-8"))
    if item.entry_kind == "unit" and item.mode in ("exercise", "challenge") and item.number is not None:
        assets = (challenge_solution_assets(entry, item.number) if item.mode == "challenge"
                  else solution_assets(entry, item.number))
        sources.extend(path.read_text(encoding="utf-8") for path in assets)
    if item.mode == "try-it":
        asset = getattr(item.tryit, "asset", None)  # a turtle Try-it's solutions_tryit_<id>.py
        if asset is not None and asset.is_file():
            sources.append(asset.read_text(encoding="utf-8"))
    return any(imports_turtle(source) for source in sources if source)


# A one-token numeric output passes `output_fixed_by_statement` whenever the statement holds that
# number anywhere, so the report lists it for a content plan to confirm (content review 2).
SINGLE_NUMBER = re.compile(r"[-+]?\d+(?:\.\d+)?")
SINGLE_TOKEN_NOTE = "expected-output: single-token output"


def _check(root: Path, book: str, item: Item, kind: str,
           timings: TimingCache | None = None) -> tuple[dict, list[str]]:
    from .classify import confirmed_kind  # classify imports this module

    notes: list[str] = []
    if kind == "fixtures":
        body, notes = fixtures_check(root, book, item, timings)
    elif kind == "stdin-cases":
        body, notes = stdin_cases_check(root, book, item, timings)
    elif kind in ("answer", "predict", "expected-output"):
        canonical = canonical_text(item, kind)
        fmt, notes = answer_format(item, canonical)
        body = {"hash": format_hash(item.key, canonical, fmt), "answer_format": fmt}
        output = normalise(canonical, case="sensitive")
        if kind == "expected-output" and SINGLE_NUMBER.fullmatch(output):
            notes = [*notes, f"{SINGLE_TOKEN_NOTE} ({output})"]
        if kind == "predict":
            body["program"] = statement_program(item) or ""
    elif kind == "asserts":
        portable, reason = asserts_portability(item)
        if not portable:
            raise ValueError(f"FAIL: {item.key}: check-asserts: {reason}")
        source, functions = asserts_check(item)
        body = {"source": source, "functions": functions}
    elif kind == "self-check":
        requirements, notes = self_check_requirements(item)
        body = {"requirements": requirements}
    else:
        raise ValueError(f"FAIL: {item.key}: unknown check kind {kind}")
    turtle = item_uses_turtle(item)
    # A Try-it's kind is never a proposal: `cases.yaml` declares it or its cases fix it (`tryit_kind`).
    confirmed = confirmed_kind(item) is not None or item.mode == "try-it"
    check = {"kind": kind, **body, "turtle": turtle, "confirmed": confirmed}
    return check, notes


def tryit_kind(item: Item) -> tuple[str, str]:
    """(kind, reason) of a Try-it's `check` (plan tryit-001 A.3, the check contract).

    A single-check Try-it takes the check `cases.yaml` declares (`expected-output` or `self-check`,
    through the existing classifier's machinery). A case-backed Try-it's check is its 10 cases (the
    site uses them, the revision's kind is `cases`); its `check` object is only the export-time
    guard and never ships the reference asserts: `expected-output` (case 1's output, the worked
    sample) when the solution prints a stable output, else `self-check`. A stdin Try-it never
    takes the expected-output path (`expected_output_runs` rejects `input()`): it is verified only
    through its 10 stdin cases."""
    entry = getattr(item.tryit, "entry", None)
    if entry is None:
        raise ValueError(f"FAIL: {item.key}: a Try-it without a cases.yaml `try-its:` entry")
    if entry.check != "cases":
        return entry.check, f"declared `check: {entry.check}` in cases.yaml"
    if entry.entry.form == "stdin":
        return "self-check", "a stdin Try-it is checked by its 10 stdin cases"
    ok, why = expected_output_runs(item)
    if ok:
        return "expected-output", "its 10 cases are its check; case 1's output guards the export"
    return "self-check", f"its 10 cases are its check ({why})"


def check_data(root: Path, book: str, item: Item, kind: str) -> dict:
    """The schema's `check` object for `item` judged as `kind`."""
    return _check(root, book, item, kind)[0]


def check_notes(root: Path, book: str, item: Item, kind: str) -> list[str]:
    """Report lines for the check (unmatched sample, over-budget pairs, derived formats, …)."""
    return _check(root, book, item, kind)[1]


def _lesson_heading(root: Path, book: str) -> str | None:
    return publication_config(root, book).lesson_heading if book_flag(root, book, "publication") else None


def is_released(item: Item) -> bool:
    """Odd unit exercises show their Student Book answer after an attempt (D3, D5). A Try-it's
    answer is never released (`answer_visibility: none`; plan tryit-001 B.4)."""
    if item.mode == "try-it":
        return False
    return item.mode == "exercise" and item.number is not None and item.number % 2 == 1


def answer_fields(root: Path, book: str, item: Item) -> dict:
    """`answer_visibility` (+ `answer_md`, the Student Book appendix text, for odd unit exercises,
    and `answer_figures` when that answer draws with turtle)."""
    if is_released(item):
        fields = {"answer_visibility": "after-attempt",
                  "answer_md": student_answer_text(item.entry_dir, item.number,
                                                   _lesson_heading(root, book))}
        figures = answer_figures(item.entry_dir, item.number)
        if figures:
            fields["answer_figures"] = figures
        return fields
    return {"answer_visibility": "none"}


def answer_figures(entry_dir: Path, number: int) -> list[dict]:
    """The turtle drawings the Student Book appendix prints for odd unit Exercise `number`, as
    segments (`turtle_segments`), in `_answer_blocks`' order: each turtle real program with a sample
    input, then each printed solution asset that imports turtle. Read only through
    `student_answer_sources`, as `answer_md` is; the site draws these in place of the dropped TikZ."""
    groups, assets = student_answer_sources(Path(entry_dir))
    group = next((g for g in groups if g["number"] == number), None)
    if group is None:
        return []
    out = []
    for program, sample in real_programs(group):
        if imports_turtle(program) and sample is not None:
            out.append({"caption": "Drawing for the sample input: " + ", ".join(sample.splitlines()),
                        "segments": turtle_segments(program, stdin=sample + "\n")})
    for path in assets.get(number, []):
        source = path.read_text(encoding="utf-8")
        if "import turtle" in source or "from turtle import" in source:
            out.append({"caption": "Drawing made by the program above",
                        "segments": turtle_segments(source)})
    return out


# --- the hidden corpora (Phase F's answer-model checks; data only, never bundled) -------------


@dataclass(frozen=True)
class HiddenSource:
    """One piece of solution material.

    `entry` is the entry id; `item` names the item it belongs to (`Exercise 3`, `Challenge 1`,
    `Question 2`, `Problem 4`, `Milestone 2`) or is None; `origin` is the repo-relative path, plus
    `#<cell id>` for a notebook cell; `released` is True when the Student Book prints this material
    as an odd unit answer (through `student_answer_sources`).
    """

    entry: str
    item: str | None
    origin: str
    text: str
    released: bool


def _site_entries(root: Path, book: str) -> list[tuple[str, Path, str]]:
    out = []
    for entry_id, entry_dir in entries(book_path(root, book), "teacher"):
        kind = "unit" if entry_id.startswith("unit-") else (
            "checkpoint" if entry_id.startswith("checkpoint-") else "project")
        out.append((entry_id, entry_dir, kind))
    return out


def _rel(root: Path, path: Path) -> str:
    return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()


def _solution_cell_owners(cells, kind: str) -> dict[int, tuple[str, bool]]:
    """Cell index -> (item name, released) for a solutions notebook's cells."""
    owners: dict[int, tuple[str, bool]] = {}
    index_of = {id(cell): index for index, cell in enumerate(cells)}
    if kind == "unit":
        for group in item_groups(cells, "Exercise")[1]:
            for cell in group["cells"]:
                owners[index_of[id(cell)]] = (f"Exercise {group['number']}", group["number"] % 2 == 1)
        for challenge in unit_challenges(cells)[1]:
            for cell in challenge["cells"]:
                if id(cell) in index_of:
                    owners[index_of[id(cell)]] = (f"Challenge {challenge['number']}", False)
    elif kind == "checkpoint":
        for group in item_groups(cells, ITEM["checkpoint"])[1]:
            for cell in group["cells"]:
                owners[index_of[id(cell)]] = (f"Question {group['number']}", False)
    else:
        problems = item_groups(cells, "Problem")[1]
        for group in problems:
            for cell in group["cells"]:
                owners[index_of[id(cell)]] = (f"Problem {group['number']}", False)
        if not problems:
            for section in project_sections(cells):
                name = (f"Milestone {section['milestone']}" if section["milestone"] is not None
                        else section["heading"])
                for cell in section["cells"]:
                    owners[index_of[id(cell)]] = (name, False)
    return owners


def _printed_in_answer(cell) -> bool:
    """Whether the Student Book prints this code cell of an odd answer (see `_answer_blocks`)."""
    if VERIFY_TAG in cell.metadata.get("tags", []):
        return False
    return not (re.search(r"\brun_path\s*\(\s*[\"']assets/solutions_(?:ex|challenge|tryit_)",
                          cell.source)
                and "fake_turtle" in cell.source)


def _lesson_solutions(entry_dir: Path):
    path = Path(entry_dir) / "lesson-solutions.ipynb"
    return nbformat.read(path, as_version=4) if path.is_file() else None


def _lesson_solution_owners(cells) -> dict[int, str]:
    """Cell index -> `Try it: <id>` for a `lesson-solutions.ipynb`'s cells (each heading and the
    cells after it, up to the next heading)."""
    from tools.tryits import TRYIT_METADATA

    owners: dict[int, str] = {}
    owner = None
    for index, cell in enumerate(cells):
        if cell.cell_type == "markdown" and TRYIT_METADATA in cell.metadata:
            owner = f"Try it: {cell.metadata[TRYIT_METADATA]}"
        if owner is not None:
            owners[index] = owner
    return owners


def _lesson_solution_cells(root: Path, book: str, cell_type: str):
    """`(entry id, item, origin, cell)` for every `cell_type` cell of every unit's
    `lesson-solutions.ipynb` (a Try-it's solution is never released, plan tryit-001 A.6)."""
    for entry_id, entry_dir, kind in _site_entries(root, book):
        notebook = _lesson_solutions(entry_dir) if kind == "unit" else None
        if notebook is None:
            continue
        owners = _lesson_solution_owners(notebook.cells)
        rel = _rel(root, entry_dir / "lesson-solutions.ipynb")
        for index, cell in enumerate(notebook.cells):
            if cell.cell_type == cell_type:
                yield entry_id, owners.get(index), f"{rel}#{cell.get('id')}", cell


def solution_code_cells(root: Path, book: str) -> list[HiddenSource]:
    """Every code cell of every `solutions.ipynb` and `lesson-solutions.ipynb` of the book's
    syllabus entries."""
    out = []
    for entry_id, item, origin, cell in _lesson_solution_cells(root, book, "code"):
        out.append(HiddenSource(entry_id, item, origin, cell.source, False))
    for entry_id, entry_dir, kind in _site_entries(root, book):
        notebook = _solutions(entry_dir)
        if notebook is None:
            continue
        owners = _solution_cell_owners(notebook.cells, kind)
        rel = _rel(root, entry_dir / "solutions.ipynb")
        for index, cell in enumerate(notebook.cells):
            if cell.cell_type != "code":
                continue
            item, odd = owners.get(index, (None, False))
            out.append(HiddenSource(entry_id, item, f"{rel}#{cell.get('id')}", cell.source,
                                    odd and _printed_in_answer(cell)))
    return out


def solution_markdown_paragraphs(root: Path, book: str) -> list[HiddenSource]:
    """Every Markdown paragraph (`fenced_paragraphs`) of every `solutions.ipynb` and
    `lesson-solutions.ipynb` of the book."""
    out = []
    for entry_id, item, origin, cell in _lesson_solution_cells(root, book, "markdown"):
        for paragraph in fenced_paragraphs(cell.source):
            if paragraph.strip():
                out.append(HiddenSource(entry_id, item, origin, paragraph, False))
    for entry_id, entry_dir, kind in _site_entries(root, book):
        notebook = _solutions(entry_dir)
        if notebook is None:
            continue
        owners = _solution_cell_owners(notebook.cells, kind)
        rel = _rel(root, entry_dir / "solutions.ipynb")
        for index, cell in enumerate(notebook.cells):
            if cell.cell_type != "markdown":
                continue
            item, odd = owners.get(index, (None, False))
            for paragraph in fenced_paragraphs(cell.source):
                if paragraph.strip():
                    out.append(HiddenSource(entry_id, item, f"{rel}#{cell.get('id')}", paragraph, odd))
    return out


def solution_asset_files(root: Path, book: str) -> list[HiddenSource]:
    """Hidden solution files: `solution_assets` of every exercise (odd ones marked released),
    `challenge_solution_assets` of every challenge, every Try-it's `assets/solutions_tryit_*.py`
    (never released), every solution source (`exN.py`, `qN.py`, `pN.py`; an odd unit `exN.py` is
    released through its mirror cell) and every `assets/verify/**` file."""
    out: list[HiddenSource] = []
    seen: set[Path] = set()

    def add(entry_id: str, item: str | None, path: Path, released: bool) -> None:
        if path in seen or not path.is_file():
            return
        seen.add(path)
        out.append(HiddenSource(entry_id, item, _rel(root, path),
                                path.read_text(encoding="utf-8", errors="replace"), released))

    for entry_id, entry_dir, kind in _site_entries(root, book):
        notebook = _solutions(entry_dir)
        if notebook is not None and kind == "unit":
            for group in item_groups(notebook.cells, "Exercise")[1]:
                for path in solution_assets(entry_dir, group["number"]):
                    add(entry_id, f"Exercise {group['number']}", path, group["number"] % 2 == 1)
            for challenge in unit_challenges(notebook.cells)[1]:
                for path in challenge_solution_assets(entry_dir, challenge["number"]):
                    add(entry_id, f"Challenge {challenge['number']}", path, False)
        if kind == "unit" and (entry_dir / "assets").is_dir():
            from tools.tryits import ASSET_NAME

            for path in sorted((entry_dir / "assets").glob("solutions_tryit_*.py")):
                add(entry_id, f"Try it: {ASSET_NAME.fullmatch(path.name)[1]}", path, False)
        for name in tracked_paths(entry_dir):
            path = entry_dir / name
            if not is_solution_source(path):
                continue
            match = SOLUTION_SOURCE.match(path.name)
            released = False
            item = None
            if match and "verify" not in Path(name).parts[:-1]:
                number = int(re.search(r"\d+", path.stem)[0])
                item = {"ex": "Exercise", "q": "Question", "p": "Problem"}[match[1]] + f" {number}"
                released = kind == "unit" and match[1] == "ex" and number % 2 == 1
            add(entry_id, item, path, released)
    return out


def released_answers(root: Path, book: str) -> dict[str, str]:
    """item key -> `student_answer_text` for every odd unit exercise of the book."""
    from .items import entry_items

    out = {}
    for _entry_id, entry_dir, kind in _site_entries(root, book):
        if kind != "unit":
            continue
        for item in entry_items(root, book, entry_dir, kind):
            if is_released(item):
                out[item.key] = answer_fields(root, book, item)["answer_md"]
    return out


def canonical_texts(root: Path, book: str) -> dict[str, tuple[str, str, str]]:
    """item key -> (check kind, canonical text, case) for every `answer`, `predict` and
    `expected-output` item, under the kind the export uses (confirmed tag, else the proposal)."""
    from .classify import item_kind
    from .items import site_items

    out = {}
    for _entry_id, entry_dir, kind in _site_entries(root, book):
        for item in site_items(root, book, entry_dir, kind):
            check_kind = item_kind(root, book, item)[0]
            if check_kind in ("answer", "predict", "expected-output"):
                canonical = canonical_text(item, check_kind)
                fmt, _ = answer_format(item, canonical)
                out[item.key] = (check_kind, canonical, fmt["case"])
    return out


def shipped_asserts(root: Path, book: str) -> dict[str, str]:
    """item key -> the `asserts.source` the export ships, for every `asserts` item."""
    from .classify import item_kind
    from .items import site_items

    out = {}
    for _entry_id, entry_dir, kind in _site_entries(root, book):
        for item in site_items(root, book, entry_dir, kind):
            if item_kind(root, book, item)[0] == "asserts":
                out[item.key] = asserts_check(item)[0]
    return out


def check_texts(root: Path, book: str) -> list[tuple[str, str, str]]:
    """(item key, origin, text) of the student-visible text each item's `check` ships, computed from
    the repo, for check 2's baseline: a self-check item's requirements, any other item's
    `also_check`, and a hashed item's `answer_format.hint` and alias texts (origin
    `<statement notebook>#check:<key>`: derived from the statement or authored in its heading
    metadata; `statement_tie_findings` ties authored requirements and `also_check` to the statement),
    and an `asserts` item's shipped asserts (origin
    `<solutions>#asserts:<key>`, which ship by design)."""
    from .classify import item_kind
    from .items import site_items

    out = []
    for _entry_id, entry_dir, kind in _site_entries(root, book):
        for item in site_items(root, book, entry_dir, kind):
            check_kind = item_kind(root, book, item)[0]
            statement = f"{_rel(root, entry_dir / f'{item.notebook}.ipynb')}#check:{item.key}"
            if check_kind == "self-check":
                out += [(item.key, statement, text) for text in self_check_requirements(item)[0]]
            else:
                out += [(item.key, statement, text) for text in also_check(item)]
            if check_kind in ("answer", "predict", "expected-output"):
                fmt, _ = answer_format(item, canonical_text(item, check_kind))
                out.append((item.key, statement, fmt["hint"]))
                out += [(item.key, statement, text)
                        for pair in fmt.get("aliases", {}).items() for text in pair]
            elif check_kind == "asserts":
                solutions = f"{_rel(root, entry_dir / 'solutions.ipynb')}#asserts:{item.key}"
                out.append((item.key, solutions, asserts_check(item)[0]))
    return out


# --- test cases (design 015 D1-D3; plan cases-001 Phase B) --------------------------------------

RUNNER_PY = REPO_ROOT / "runner" / "py"
CASE_FILENAME = "<case>"
# The case driver: runs one case of one program in a fresh process, in a case-local working
# directory, exactly as the browser harness composes it (D3): the case seed, the given block or
# the stdin binding (sys.stdin holds the case's lines; input() and open(0) read it), the turtle
# binding, the program, then (expression) `setup` and `expr` with
# stdout captured apart, or (given-values, stdin) the `observe:` expression. It records the lines
# of the program that ran (`sys.settrace`, for the coverage rule) and writes its result as JSON.
_CASE_DRIVER = r'''
import builtins, importlib.util, io, json, os, sys, traceback

spec = json.loads(open(sys.argv[1], encoding="utf-8").read())


def load(name, path):
    found = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(found)
    found.loader.exec_module(module)
    return module


case_norm = load("py4kids_case_norm", spec["case_norm"])
fake_turtle = load("fake_turtle", spec["fake_turtle"])
fake_turtle.reset()
if spec["install_turtle"]:
    sys.modules["turtle"] = fake_turtle
sys.path.insert(0, os.getcwd())
namespace = {"__name__": "__main__", "__builtins__": builtins}
namespace.update(case_norm.turtle_binding(fake_turtle))
stdin = case_norm.stdin_stream("")
if spec["stdin"] is not None:
    # One stream, as the browser harness binds it: sys.stdin holds the case's text, and input()
    # and open(0) read that same stream (case_norm.stdin_binding).
    stdin = case_norm.stdin_stream(case_norm.stdin_text(spec["stdin"]))
    namespace.update(case_norm.stdin_binding())
lines = set()


def tracer(frame, event, arg):
    if frame.f_code.co_filename != spec["filename"]:
        return None
    if event == "line":
        lines.add(frame.f_lineno)
    return tracer


result = {"status": "ok", "stdout": "", "own_stdout": "", "observed": False, "canonical": None,
          "error": ""}
observed_out, own_out = io.StringIO(), io.StringIO()
real_stdout, real_stdin = sys.stdout, sys.stdin
sys.stdin = stdin
try:
    exec(compile(spec["prelude"], "<prelude>", "exec"), namespace)
    sys.stdout = own_out if spec["expr"] is not None else observed_out
    sys.settrace(tracer)
    try:
        exec(compile(spec["program"], spec["filename"], "exec"), namespace)
    except SystemExit as stop:
        # As the browser harness does: exit() / exit(0) ends the program normally and the case
        # goes on to its observation; any other exit code is the case's error.
        if stop.code not in (None, 0):
            raise
    finally:
        sys.settrace(None)
    sys.stdout = observed_out
    if spec["expr"] is not None:
        sys.settrace(tracer)
        try:
            if spec["setup"] is not None:
                exec(compile(spec["setup"], "<setup>", "exec"), namespace)
            value = eval(compile(spec["expr"], "<expr>", "eval"), namespace)
        finally:
            sys.settrace(None)
        result.update(observed=True, canonical=case_norm.canonical(value))
    elif spec["observe"] is not None:
        value = eval(compile(spec["observe"], "<observe>", "eval"), namespace)
        result.update(observed=True, canonical=case_norm.canonical(value))
except BaseException as error:  # every failure is the case's own result
    sys.settrace(None)
    # An exit during setup, expr or observe never gave a value: an error, as in the browser harness.
    result["status"] = "error"
    if isinstance(error, SystemExit):
        result["error"] = "SystemExit: the program stopped before giving a value"
    else:
        result["error"] = "".join(traceback.format_exception_only(type(error), error)).strip()
finally:
    sys.stdout, sys.stdin = real_stdout, real_stdin
result["stdout"] = observed_out.getvalue()
result["own_stdout"] = own_out.getvalue()
result["lines"] = sorted(lines)
with open(sys.argv[2], "w", encoding="utf-8") as handle:
    json.dump(result, handle)
'''


@dataclass(frozen=True)
class CaseRun:
    """One case of an entry, run on the reference solution (twice, hash seeds 0 and 1).

    `status` is `ok`, `error` or `timeout` (`error` also when the two runs disagree, with
    `detail` saying so). `stdout` is the observed output (the program's for given-values and stdin;
    `setup` and `expr`'s for an expression case); `own_stdout` is an expression case's definitions'
    own output, never observed. `lines` are the lines of `program` that ran.
    """

    n: int
    status: str
    stdout: str
    own_stdout: str
    observed: bool
    canonical: str | None
    detail: str
    program: str
    lines: frozenset[int]


def _case_norm():
    from tools import cases

    return cases._case_norm


def case_solution(item: Item, entry=None) -> str:
    """The reference solution the cases run: the solution cells' code, or for a turtle exercise
    whose solution cell runs `assets/solutions_exN*.py` (the course's turtle path), that asset; a
    turtle Try-it's (`mode="try-it"`) is `assets/solutions_tryit_<id>.py`. A fixture-built entry
    (plan acsl-cases-001) runs the judge solver file `assets/ex<N>.py` (the solution cell mirrors
    it, `tools/judge.py`'s mirror rule)."""
    if entry is not None and getattr(entry, "fixture", None) is not None:
        return entry.fixture.solver.read_text(encoding="utf-8")
    code = _solution_code(item)
    if item.mode == "try-it":
        # A turtle Try-it's solution cell runs `assets/solutions_tryit_<id>.py` (plan tryit-001).
        from tools.tryits import RUN_ASSET, asset_path

        tryit_id = item.key.rsplit("/", 1)[-1]
        named = RUN_ASSET.findall(code)
        if not named:
            return code
        asset = asset_path(item.entry_dir, tryit_id)
        if named != [tryit_id] or not asset.is_file():
            raise ValueError(f"FAIL: {item.key}: cases: a turtle Try-it's solution runs exactly "
                             f"its own assets/{asset.name}")
        return asset.read_text(encoding="utf-8")
    if (item.entry_kind == "unit" and item.mode == "exercise" and item.number is not None
            and re.search(r"\brun_path\s*\(\s*[\"']assets/solutions_ex", code)):
        assets = solution_assets(item.entry_dir, item.number)
        if len(assets) == 1:
            return assets[0].read_text(encoding="utf-8")
        raise ValueError(f"FAIL: {item.key}: cases: a turtle solution needs exactly one "
                         f"assets/solutions_ex{item.number}*.py, found {len(assets)}")
    return code


def decode_given(value: object) -> object:
    """A given value from `cases.yaml`: YAML has no tuple, so a string `"py: <literal>"` is the
    Python literal `<literal>` (`"py: (1, 2)"`); every other value is itself."""
    from tools.cases import decode_given as decode

    return decode(value)


def case_program(item: Item, entry, case) -> str:
    """The program a case runs on the reference solution (D3), every line number kept:

    - given-values: the solution with its leading givens set to the case's values and every
      top-level assert removed;
    - expression: the solution's definitions only (`setup` and `expr` run after it);
    - stdin: the solution with every top-level assert removed;
    - a fixture-built stdin entry (plan acsl-cases-001): the solver file **verbatim** (nothing
      stripped), compiled under its own filename (`case_filename`).
    """
    norm = _case_norm()
    if getattr(entry, "fixture", None) is not None:
        return case_solution(item, entry)
    solution = case_solution(item)
    try:
        if entry.form == "given-values":
            values = {name: decode_given(case[name]) for name in entry.given}
            return norm.replace_given(norm.strip_top_level_asserts(solution), entry.given, values)
        if entry.form == "expression":
            return norm.definitions_only(solution)
        return norm.strip_top_level_asserts(solution)
    except norm.CaseError as error:
        raise ValueError(f"FAIL: {item.key}: cases: {error}") from error


def case_filename(entry) -> str:
    """The filename a case's program is compiled, traced and reported under: the solver's own
    path for a fixture-built entry, else `<case>`."""
    fixture = getattr(entry, "fixture", None)
    return fixture.filename if fixture is not None else CASE_FILENAME


def item_file_map(item: Item) -> dict[str, Path]:
    """The item's files as the browser mounts them: entry-relative path -> repo file."""
    out = {}
    for path in item.files:
        parts = path.split("/")
        if parts[0] == "files" and len(parts) >= 3:
            relative = "/".join(parts[2:])
            out[relative] = Path(item.entry_dir) / relative
    return out


@functools.cache
def _case_run_once(program: str, files: tuple[tuple[str, str], ...],
                   mounts: tuple[tuple[str, str], ...], n: int, stdin: tuple[str, ...] | None,
                   setup: str | None, expr: str | None, observe: str | None, hash_seed: int,
                   timeout_s: float, filename: str = CASE_FILENAME) -> dict:
    """One run of one case in a fresh temporary directory holding only `mounts` (the item's
    files, entry-relative path -> repo path) and `files` (the case's own files, path -> text)."""
    norm = _case_norm()
    env = sandbox_env()
    env["PYTHONHASHSEED"] = str(hash_seed)
    with tempfile.TemporaryDirectory(prefix="py4kids-case-") as tmp:
        work = Path(tmp) / "work"
        work.mkdir()
        for relative, source in mounts:
            target = work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
        for relative, text in files:
            target = work / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        driver = Path(tmp) / "_case_driver.py"
        driver.write_text(_CASE_DRIVER, encoding="utf-8")
        spec_path, result_path = Path(tmp) / "spec.json", Path(tmp) / "result.json"
        install = any(imports_turtle(text) for text in (program, setup or "") if text)
        spec_path.write_text(json.dumps({
            "case_norm": str(RUNNER_PY / "case_norm.py"),
            "fake_turtle": str(RUNNER_PY / "fake_turtle.py"),
            "install_turtle": install, "prelude": norm.case_prelude(n), "program": program,
            "filename": filename, "stdin": list(stdin) if stdin is not None else None,
            "setup": setup, "expr": expr, "observe": observe,
        }), encoding="utf-8")
        try:
            completed = subprocess.run([sys.executable, str(driver), str(spec_path),
                                        str(result_path)], cwd=work, env=env,
                                       stdin=subprocess.DEVNULL, capture_output=True, text=True,
                                       timeout=timeout_s, check=False)
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "stdout": "", "own_stdout": "", "observed": False,
                    "canonical": None, "error": f"timed out after {timeout_s:g}s", "lines": []}
        if not result_path.is_file():
            detail = (completed.stderr.strip().splitlines() or ["the case driver failed"])[-1]
            return {"status": "error", "stdout": "", "own_stdout": "", "observed": False,
                    "canonical": None, "error": detail, "lines": []}
        return json.loads(result_path.read_text(encoding="utf-8"))


def case_runs(item: Item, entry, timeout_s: float = RUN_TIMEOUT_S) -> list[CaseRun]:
    """Every case of `entry` (a `tools.cases.CaseEntry`) run on the item's reference solution
    under D3's transformation (`case_program`), each in isolation (a fresh temporary directory
    holding only the item's files and the entry's `files:`, the case seed, the turtle binding,
    `RUN_TIMEOUT_S`), twice with hash seeds 0 and 1; the two runs must agree."""
    mounts = tuple(sorted((rel, str(path)) for rel, path in item_file_map(item).items()))
    files = tuple(sorted(entry.files.items()))
    filename = case_filename(entry)
    out = []
    for n, case in enumerate(entry.cases, start=1):
        program = case_program(item, entry, case)
        stdin = tuple(case) if entry.form == "stdin" else None
        setup = case.get("setup") if entry.form == "expression" else None
        expr = case["expr"] if entry.form == "expression" else None
        observe = entry.observe if entry.form != "expression" else None
        runs = [_case_run_once(program, files, mounts, n, stdin, setup, expr, observe, seed,
                               timeout_s, filename) for seed in (0, 1)]
        first, second = runs
        status, detail = first["status"], first.get("error", "")
        keys = ("status", "stdout", "observed", "canonical")
        if status == "ok" and any(first[k] != second[k] for k in keys):
            status, detail = "error", "the case's result differs between two runs"
        out.append(CaseRun(n, status, first["stdout"], first["own_stdout"], first["observed"],
                           first["canonical"], detail, program, frozenset(first["lines"])))
    return out


def case_format(check: dict) -> dict:
    """The format a case's stdout is normalised with: the item's `answer_format` when its check
    carries one, else `{case: sensitive}` (whitespace collapsed, no aliases)."""
    return check.get("answer_format") or {"case": "sensitive"}


def case_observation(run: CaseRun, fmt: dict) -> str:
    """The framed observation of a case (the stdout normalised with `fmt`, then length-framed)."""
    norm = _case_norm()
    stdout = normalise(run.stdout, case=fmt.get("case", "sensitive"),
                       whitespace=fmt.get("whitespace", "collapse"), aliases=fmt.get("aliases"))
    return norm.frame_observation(stdout, run.observed, run.canonical)


def case_inputs(entry, n: int, case) -> dict:
    """A bundle case without its hash: `n`, the inputs of its form, `files` and `observe`."""
    norm = _case_norm()
    data: dict = {"n": n}
    if entry.form == "given-values":
        data["given"] = {name: norm._literal_repr(name, decode_given(case[name]))
                         for name in entry.given}
    elif entry.form == "expression":
        if case.get("setup") is not None:
            data["setup"] = case["setup"]
        data["expr"] = case["expr"]
    else:
        data["stdin"] = list(case)
    if entry.files:
        data["files"] = dict(entry.files)
    if entry.observe is not None and entry.form != "expression":
        data["observe"] = entry.observe
    return data


def item_given(item: Item, entry) -> dict | None:
    """The bundle's `given` of a given-values item: `{names, block, body}` from its starter."""
    if entry.form != "given-values":
        return None
    norm = _case_norm()
    try:
        block, body = norm.split_given(item.starter, entry.given)
    except norm.CaseError as error:
        raise ValueError(f"FAIL: {item.key}: cases: the starter's givens: {error}") from error
    return {"names": list(entry.given), "block": block, "body": body}


@dataclass(frozen=True)
class CaseExport:
    given: dict | None
    cases: list[dict]
    runs: list[CaseRun]
    observations: list[str]


def case_entry(root: Path, book: str, item: Item):
    """The item's `cases.yaml` entry (a `tools.cases.CaseEntry`), or None: only unit exercises and
    case-backed Try-its of a `test_cases` book have one. A Try-it's entry is read through the one
    Try-it enumerator (`tools.tryits.unit_tryits`; the item's own `TryIt` when it carries one). A
    malformed `cases.yaml` raises `ValueError` (its findings).

    In a `judge` + `test_cases` book (plan acsl-cases-001) a program exercise of a unit in
    `fixture-cases.yaml` has the entry built from its fixtures (`tools.cases.fixture_entry`; its
    rule 1 and 8 findings raise), and a `cases.yaml` raises (fixture rule 7)."""
    from tools.cases import CASES_FILE, FLAG, JUDGE_FLAG, fixture_entry, is_converted, unit_cases

    if item.mode == "try-it":
        if item.entry_kind != "unit" or not book_flag(root, book, FLAG):
            return None
        tryit = item.tryit
        if tryit is None:
            from tools.tryits import unit_tryits

            tryit_id = item.key.rsplit("/", 1)[-1]
            found, findings = unit_tryits(root, book, item.entry_dir)
            if findings:
                raise ValueError("\n".join(findings))
            tryit = next((t for t in found if t.id == tryit_id), None)
        entry = getattr(tryit, "entry", None)
        return entry.entry if entry is not None and entry.check == "cases" else None
    if item.entry_kind != "unit" or item.mode != "exercise" or not book_flag(root, book, FLAG):
        return None
    if book_flag(root, book, JUDGE_FLAG):
        if (Path(item.entry_dir) / CASES_FILE).is_file():
            raise ValueError(f"FAIL: {item.entry_dir.name}: fixture rule 7: a judge book's cases "
                             "are its fixtures; remove cases.yaml")
        if not is_converted(root, book, item):
            return None
        entry, findings = fixture_entry(item)
        if findings:
            raise ValueError("\n".join(findings))
        return entry
    parsed, findings = unit_cases(item.entry_dir)
    if findings:
        raise ValueError("\n".join(findings))
    return None if parsed is None else parsed.exercises.get(item.number)


def case_export(item: Item, entry, check: dict) -> CaseExport:
    """The bundle's `given` and `cases` of an item with a `cases.yaml` entry. Raises `ValueError`
    (`FAIL:`) when a case does not run clean and stable on the reference solution."""
    runs = case_runs(item, entry)
    fmt = case_format(check)
    cases, observations = [], []
    for run, case in zip(runs, entry.cases, strict=True):
        if run.status != "ok":
            raise ValueError(f"FAIL: {item.key}: case {run.n}: the reference solution gives "
                             f"{run.status}: {run.detail}")
        framed = case_observation(run, fmt)
        observations.append(framed)
        cases.append({**case_inputs(entry, run.n, case), "hash": case_hash(item.key, run.n, framed)})
    return CaseExport(item_given(item, entry), cases, runs, observations)
