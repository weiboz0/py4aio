"""What of an aio book runs in the browser (plan aio-005 Phase D, design 019 D2).

A lesson block is runnable when its notebook, up to and including it, imports only the runner's
packages and the standard library, launches no process, and reads no file outside the shipping
inventory (`curriculum/parity-audit.yaml`, plan aio-004); a practice item, when its statement **and**
its solution do. The rule is computed by the parity audit's own reader, never set by hand.

**Browser-verified** is computed too. `browser_runs.json` has one row per block or item that the rule
passes: the digest of exactly what was run, and `ok` or what went wrong. Only `ok` for the current
digest is runnable. A missing or stale row is a `site-check` failure; the rows are written by

    scripts/browser-runs.sh --write

which has this module write each book's jobs and runs every one under Node with the runner's own Pyodide, packages and harness. An item's row
never says more than `ok` or `failed`: the job file holds solutions, so it stays in the book's `build/`.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import sys
from collections.abc import Iterable
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

import yaml

from tools.aio.books import load_book_catalog
from tools.aio.parity_audit import (
    AuditError,
    Cell,
    Facts,
    Tree,
    _code,
    _Program,
    parse_code,
    read_cells,
)

RUNS = Path(__file__).with_name("browser_runs.json")
#: What the key of an item's test cases ends with in it (runner/scripts/rows.ts).
CASES = "#cases"
FORMAT = "browser-runs/1"
RUNNER = Path("runner")
Pair = tuple[list[Cell], list[Cell]]  # a Try-it's statement and solution


@cache
def _packages(repo_root: Path) -> dict[str, str]:
    """Import name -> the runner's package name (`runner/packages.json`)."""
    listed = json.loads((repo_root / RUNNER / "packages.json").read_text(encoding="utf-8"))
    return {name: package for package, row in listed.items() for name in row["provides"]}


@cache
def _pin(repo_root: Path) -> str:
    package = json.loads((repo_root / RUNNER / "package.json").read_text(encoding="utf-8"))
    return package["devDependencies"]["pyodide"]


def shipping_inventory(book_root: Path) -> list[str]:
    """The data files the site may mount, relative to the book. (Only the table's head is read.)"""
    path = book_root / "curriculum" / "parity-audit.yaml"
    if not path.is_file():
        return []
    head = path.read_text(encoding="utf-8").split("\nunits:\n", 1)[0]
    return [str(name) for name in (yaml.safe_load(head) or {}).get("shipping_inventory") or []]


class _Prefixes(Tree):
    """The audit's tree, which can also read a notebook up to one of its code cells."""

    def __init__(self, root: Path):
        super().__init__(root)
        self._sources: dict[str, list[str]] = {}

    def prefix(self, relative: str, sources: list[str], name: str = "") -> Facts:
        """The facts of the notebook `relative` cut to its first code cells, `sources`; with a `name`, of
        another program that runs where the notebook does (a Try-it's starter or solution)."""
        name = f"{relative}@{name or len(sources)}.ipynb"  # the same folder, so relative reads resolve
        self._sources[name] = sources
        self._programs[name] = _Program([parse_code(source) for source in sources],
                                        (self.root / relative).parent)
        return self.facts(name)

    def _relative(self, base: Path, item: str) -> str:
        """A lesson that looks upwards for the book's root (`next(p for p in [here, *here.parents] …)`)
        and joins `units/…` to it reads that file, not one below its own folder."""
        found = super()._relative(base, item)
        tail = f"units/{found.rsplit('units/', 1)[-1]}"
        return tail if found not in self.tracked and found.count("units/") > 1 and tail in self.tracked else found

    def _own_facts(self, relative: str) -> tuple[Facts, set[str]]:
        if relative not in self._sources or relative in self._own:
            return super()._own_facts(relative)
        # `Tree._own_facts` for a notebook, without its magics: no lesson has any, and a cell with
        # one cannot run in the browser, which the browser run finds.
        program = self.program(relative)
        base = (self.root / relative).parent
        own, modules = program.facts(), set()
        for name in sorted(own.packages):
            if name in sys.stdlib_module_names:
                own.packages.discard(name)
            elif module := self._module(name, self.home(relative)):
                own.packages.discard(name)
                modules.add(module)
        for candidates in program.reads():
            located = {self._relative(base, item) for item in candidates}
            known = located & self.tracked
            own.files |= known
            if not known:
                own.missing |= located or {"an unnamed file"}
        modules |= {name for name in own.files if name.endswith(".py")}
        own.files |= modules
        self._own[relative] = own, modules
        return self._own[relative]


@dataclass
class Verdict:
    """What the rule says of one program: `packages` in the runner's names, `needs` by import name."""

    runnable: bool
    packages: list[str]
    needs: list[str]


@dataclass
class Job:
    """One program to run in the browser's Python: a lesson part's block, or an item's solution."""

    key: str
    code: str
    digest: str


@dataclass
class Part:
    """A lesson part's candidates, in order, run in one session as the page runs them."""

    entry: str
    cwd: str
    packages: list[str]
    files: list[str]
    blocks: list[Job] = field(default_factory=list)
    outputs: dict[str, dict] = field(default_factory=dict)  # key -> the stored output, to compare

    def add(self, key: str, code: str, digest: str) -> None:
        self.blocks.append(Job(key, code, digest))


class Runnable:
    """The rule for one book."""

    def __init__(self, repo_root: Path, book_root: Path, runs: Path | None = None):
        self.repo_root, self.book_root = Path(repo_root).resolve(), Path(book_root).resolve()
        # A repository without the runner (py4aio) serves no page: nothing there is runnable.
        self.enabled = (self.repo_root / RUNNER / "packages.json").is_file()
        self.provided = _packages(self.repo_root) if self.enabled else {}
        self.inventory = shipping_inventory(self.book_root) if self.enabled else []
        self.tree = _Prefixes(self.book_root) if self.enabled else None
        path = runs or RUNS
        rows = json.loads(path.read_text(encoding="utf-8"))["rows"] if path.is_file() else {}
        self.rows: dict[str, dict] = rows
        self.findings: list[str] = []
        self.seen: set[str] = set()

    def part(self, entry: str, cwd: str, packages: list[str], files: list[str]) -> Part:
        return Part(entry, cwd, packages, files)

    def item_job(self, key: str, solution: str, digest: str, cwd: str, packages: list[str],
                 files: list[str], cells: Pair | None = None) -> tuple[Job, str, list[str], list[str]]:
        code = solution_code(self.book_root / solution) if cells is None else _joined(cells[1])
        return Job(key, code, digest), cwd, packages, files

    def files(self, folder: str) -> list[str]:
        """The inventory's files of the unit `folder` (`units/NN-…`): all of them are mounted."""
        return [name for name in self.inventory if name.startswith(folder + "/")]

    def _verdict(self, facts: Iterable[Facts], written: set[str] = frozenset()) -> Verdict:
        total = Facts()
        for one in facts:
            total.merge(one)
        needs = sorted(total.packages - set(self.provided))
        outside = (total.files - set(self.inventory) - written) | (total.missing - written)
        packages = sorted({self.provided[name] for name in total.packages if name in self.provided})
        return Verdict(not (needs or total.launches or outside), packages, needs)

    def block(self, relative: str, sources: list[str]) -> Verdict:
        """The verdict on the last of a notebook's code cells `sources` (all of them up to it)."""
        return self._verdict([self.tree.prefix(relative, sources)])

    def statement(self, relative: str) -> Verdict:
        """The verdict on a statement alone: what a page may say about it."""
        return self._verdict([self.tree.facts(relative)])

    def item(self, statement: str, solution: str, cells: Pair | None = None, name: str = "") -> Verdict:
        """The verdict on an item. Reads the solution: the exporter calls it only through
        `AioSiteExporter.solution_facts`. A Try-it, `name`, brings its own `cells`; its notebook is the
        lesson part that it stands in."""
        if cells is None:
            stated, solved = self.tree.facts(statement), self.tree.facts(solution)
        else:
            stated, solved = (self.tree.prefix(statement, _code(one), f"{name}-{number}")
                              for number, one in enumerate(cells))
        return self._verdict([stated, solved], solved.written)

    # browser runs --------------------------------------------------------------------------

    def digest(self, sources: list[str], packages: list[str], files: list[str], cwd: str) -> str:
        """What was run: the code, the packages and Pyodide, the mounted files and the folder."""
        parts = [FORMAT, _pin(self.repo_root), cwd, *packages, *sources]
        out = hashlib.sha256()
        for part in parts:
            out.update(f"{len(part)}:".encode() + part.encode("utf-8"))
        for name in files:
            data = (self.book_root / name).read_bytes()
            out.update(f"{name}:{len(data)}:".encode() + data)
        return out.hexdigest()

    def item_digest(self, statement: str, solution: str, packages: list[str], files: list[str],
                    cells: Pair | None = None) -> str:
        """Over every cell of both notebooks, as the audit's own published fingerprint is, so that
        a short solution cannot be guessed from it."""
        pair = cells or [read_cells(self.book_root / path) for path in (statement, solution)]
        sources = [cell.source for one in pair for cell in one]
        return self.digest(sources, packages, files, str(Path(statement).parent))

    def verified(self, key: str, digest: str) -> bool:
        """Did `key` run in the browser's Python, as it is now? Notes a missing or stale row."""
        self.seen.add(key)
        row = self.rows.get(key)
        if row is None or row.get("digest") != digest:
            state = "no row" if row is None else "a stale row"
            self.findings.append(f"FAIL: {key}: {state} in tools/aio/browser_runs.json; "
                                 "run scripts/browser-runs.sh --write")
            return False
        return row.get("result") == "ok"

    def cases_verified(self, key: str) -> None:
        """Notes an item whose test cases have not passed in the browser's Python (`case_runs.py`). Whether its
        row is current is for `scripts/browser-runs.sh --check` to say: that takes a run of the item."""
        self.seen.add(key + CASES)
        row = self.rows.get(key + CASES)
        if row is None or row.get("result") != "ok":
            state = "no row for" if row is None else "a failed run of"
            self.findings.append(f"FAIL: {key}: {state} its test cases in tools/aio/browser_runs.json; "
                                 "run scripts/browser-runs.sh --write, and read the report")

    def leftover(self, book: str) -> list[str]:
        """Rows of `book` that name no candidate any more."""
        if not self.enabled:
            return []
        return [f"FAIL: {key}: a row in tools/aio/browser_runs.json for nothing that could run"
                for key in sorted(self.rows) if key.startswith(book + "/") and key not in self.seen]


# --- the jobs of the two-runtime run ------------------------------------------------------------


def _mounted(book_root: Path, names: list[str]) -> list[dict]:
    return [{"path": name, "encoding": "base64",
             "data": base64.b64encode((book_root / name).read_bytes()).decode("ascii")}
            for name in names]


def write_jobs(repo_root: Path, book: str, out: Path) -> dict:
    """Every candidate of `book`, with the solutions' code, for `runner/scripts/browser-runs.ts`."""
    from tools.aio.site_export import AioSiteExporter

    exporter = AioSiteExporter(repo_root, book)
    parts, items = exporter.browser_jobs()
    root = exporter.root
    jobs = {
        "book": book,
        "rows": str(RUNS),
        "parts": [{"entry": part.entry, "cwd": part.cwd, "packages": part.packages,
                   "files": _mounted(root, part.files),
                   "blocks": [{**vars(job), "stored": part.outputs[job.key]} for job in part.blocks]}
                  for part in parts],
        "items": [{**vars(job), "cwd": cwd, "packages": packages, "files": _mounted(root, files)}
                  for job, cwd, packages, files in items],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(jobs, ensure_ascii=False, indent=1), encoding="utf-8")
    return jobs


def solution_code(path: Path) -> str:
    """A solution's program: its code cells, in order."""
    return _joined(read_cells(path))


def _joined(cells: list[Cell]) -> str:
    return "\n\n".join(source.strip("\n") for source in _code(cells) if source.strip())


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="The jobs of the browser-verified run")
    parser.add_argument("command", choices=["jobs"])
    parser.add_argument("--book", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[2]
    out = args.out.resolve()
    book = load_book_catalog(repo_root).by_id(args.book)
    if not out.is_relative_to(book.root / "build"):
        parser.error("the job file holds solutions: write it under the book's build/")
    jobs = write_jobs(repo_root, args.book, out)
    print(f"{args.book}: {sum(len(part['blocks']) for part in jobs['parts'])} blocks and "
          f"{len(jobs['items'])} items to run -> {out}")
    return 0


__all__ = ["AuditError", "Job", "Part", "Runnable", "Verdict", "shipping_inventory", "solution_code"]

if __name__ == "__main__":
    raise SystemExit(main())
