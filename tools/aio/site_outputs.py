"""Export-time lesson outputs for the aio site export (design 014 D7; plan aio-003 Phase E).

`tools/aio/site_export.py` (plan aio-003 D.2) calls `notebook_outputs` for a lesson, overview or
review notebook that has a code cell without stored outputs. This module runs that notebook once,
in a fresh kernel, and caches the outputs.

**Key (E.1).** sha256 over, in this order, each part length-framed:
  - `FORMAT` (this module's cache format; bumping it invalidates every entry);
  - the notebook bytes;
  - the repository `uv.lock` bytes;
  - every git-tracked file under the notebook's unit directory and the book's `curriculum/` and
    `data/`, as sorted (repo-relative path, working-tree bytes);
  - the recorded SHA-256 of every provisioned artifact (design 014 D8) the unit consumes.

**Which artifacts a unit consumes.** The manifest is the one `scripts/aio/aio-provision-cache.sh`
reads: `<round-1 aio book>/curriculum/artifacts.yaml`. Only artifacts whose `path` lies under
this book's `reference/cache/` are candidates. Their `consumers:` entries are free text, so the
rule reads unit codes out of them as whole tokens:
  - a unit's code is the second segment of an `NN-CODE-slug` folder (`10-C5-embeddings` -> `C5`)
    or the first two segments otherwise (`B2-019-attention-transformers` -> `B2-019`);
  - an artifact is consumed **directly** by every unit whose code is a token of its consumers
    (`C5 lessons + practice` -> C5; `C10` never matches `C1`);
  - a **support** artifact (consumers naming no unit of the book, such as the gensim index and
    loader) is consumed by every unit that directly consumes an artifact in the same
    `reference/cache/<subdir>/`, or by every unit when no artifact there names a unit.
  The recorder backs the rule up: a run that reads a manifest artifact outside its consumed set
  is uncacheable ("undeclared artifact"), so a stale `consumers:` line can never yield a stale hit.

**Digest check.** Before any cache lookup every consumed artifact's on-disk SHA-256 is compared
with the manifest; a missing or mismatched file fails the export, naming
`scripts/aio/aio-provision-cache.sh`. (Digests are memoised per process by file identity:
device, inode, size, mtime and ctime.)

**Executor (E.2).** nbclient on an in-memory copy (the repo notebook is never written), in ci-local
step 3's environment: the shell runs from the book root with `AIO_BOOK_ROOT` set, and the kernel's
cwd is the notebook's own directory, because step 3's `jupyter execute` sets the kernel cwd to the
notebook's parent (lessons read `../data/...`); plus `PYTHONDONTWRITEBYTECODE=1` as in ci-local step 3,
a per-cell timeout of 1200 s, and a kernel launched from `sys.executable`: under
`uv run --group aio` that is the aio group's interpreter (no kernelspec lookup, so a user-level
`python3` kernelspec cannot substitute another environment).

**Recorder (E.3).** An injected first cell installs `sys.addaudithook`; it records read-mode `open`
events whose resolved path is outside the allowed roots (the hashed files above; the interpreter
prefixes and site-packages; the book's `reference/cache/`; `build/aio-outputs/`; the temp dir;
`~/.cache` (`$XDG_CACHE_HOME`); matplotlib's config dir; and the kernel process's own
`/proc/<pid>/`, since `import torch` reads `/proc/self/maps`, which is process introspection,
not lesson input), plus every `subprocess.Popen`,
`os.system`, `os.exec*`, `os.spawn*` and `os.posix_spawn` event. A `__pycache__/*.pyc` whose source
`.py` is hashed counts as hashed. An injected final cell prints the telemetry as one marked
stdout line. Both injected cells are stripped from the returned outputs.

**Uncacheable.** On any outside read, undeclared artifact read, process launch, or missing or
unparsable telemetry, the outputs are returned but **not stored**: the next export misses the
cache and re-executes the notebook. `RUNS` records every call (hit / stored / uncacheable, the
reasons, wall seconds) for the export report and the plan's measurements.

**Failure (E.4).** A cell error (other than a `raises-exception`-tagged cell) or a timeout raises
`AioExportError` with the error.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import sysconfig
import tempfile
import time
from pathlib import Path

import yaml

FORMAT = b"aio-outputs/1"
CELL_TIMEOUT = 1200
PROVISION = "scripts/aio/aio-provision-cache.sh"
MARKER = "<<aio-site-outputs-telemetry>>"
STATE = "_aio_site_outputs_recorder"
LAUNCH_EVENTS = ("subprocess.Popen", "os.system", "os.posix_spawn")
LAUNCH_PREFIXES = ("os.exec", "os.spawn")
TOKEN = re.compile(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")

# One record per `notebook_outputs` call: {"notebook", "status", "reasons", "seconds"}.
RUNS: list[dict] = []

_DIGESTS: dict[tuple, str] = {}


def _fail(message: str) -> Exception:
    from tools.aio.site_export import AioExportError  # lazy: site_export imports this module

    return AioExportError([f"FAIL: {message}"])


# --- registry and manifest ----------------------------------------------------------------------


def _registry(repo_root: Path) -> list[dict]:
    data = yaml.safe_load((repo_root / "books.yaml").read_text(encoding="utf-8")) or {}
    return [book for book in data.get("books") or [] if isinstance(book, dict)]


def _book_root(repo_root: Path, book: str) -> str:
    for record in _registry(repo_root):
        if record.get("id") == book:
            return str(record.get("root") or book)
    raise _fail(f"books.yaml: unknown book {book!r}")


def manifest_path(repo_root: Path) -> Path | None:
    """`<round-1 aio book>/curriculum/artifacts.yaml`, as `aio-provision-cache.sh` finds it."""
    roots = [record.get("root") for record in _registry(repo_root)
             if record.get("content_model") == "aio" and record.get("aio_round") == 1]
    if len(roots) != 1 or not isinstance(roots[0], str):
        return None
    book_dir = repo_root / roots[0]
    return book_dir / "curriculum" / "artifacts.yaml"


def _artifacts(repo_root: Path) -> list[dict]:
    path = manifest_path(repo_root)
    if path is None or not path.is_file():
        return []
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        rows = data["artifacts"]
        out = [{"id": str(row["id"]), "path": str(row["path"]), "sha256": str(row["sha256"]),
                "consumers": [str(c) for c in row.get("consumers") or []]} for row in rows]
    except Exception as exc:  # any manifest defect fails the export
        raise _fail(f"{path.relative_to(repo_root)}: unreadable artifact manifest ({exc}); "
                    f"see {PROVISION}") from exc
    return out


def unit_code(folder: str) -> str:
    """`10-C5-embeddings` -> `C5`; `B2-019-attention-transformers` -> `B2-019`."""
    parts = folder.split("-")
    if len(parts) >= 2 and parts[0].isdigit():
        return parts[1]
    return "-".join(parts[:2])


def _subdir(path: str) -> str:
    head, _, tail = path.partition("/reference/cache/")
    return head + "/" + tail.split("/", 1)[0]


def select_consumed(rows: list[dict], units: list[str], unit: str) -> list[dict]:
    """Of the book's artifact rows, those the unit folder `unit` consumes (module docstring)."""
    codes = {unit_code(name) for name in units} | {unit_code(unit)}
    code = unit_code(unit)

    def named(row: dict) -> set[str]:
        return {t for consumer in row["consumers"] for t in TOKEN.findall(consumer)} & codes

    direct = [row for row in rows if code in named(row)]
    out = list(direct)
    for row in rows:
        if named(row) or row in out:
            continue
        sub = _subdir(row["path"])
        peers = [other for other in rows if _subdir(other["path"]) == sub and named(other)]
        if not peers or any(other in direct for other in peers):
            out.append(row)
    return sorted(out, key=lambda row: row["path"])


def consumed_artifacts(repo_root: Path, book: str, unit: str) -> list[dict]:
    """The manifest artifacts under this book's `reference/cache/` that unit `unit` consumes."""
    book_root = _book_root(repo_root, book).rstrip("/")
    rows = [row for row in _artifacts(repo_root)
            if row["path"].startswith(book_root + "/reference/cache/")]
    if not rows:
        return []
    book_dir = repo_root / book_root
    units_dir = book_dir / "units"
    units = sorted(p.name for p in units_dir.iterdir() if p.is_dir()) if units_dir.is_dir() else []
    return select_consumed(rows, units, unit)


def _sha256_file(path: Path) -> str:
    stat = path.stat()
    ident = (str(path), stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns)
    if ident not in _DIGESTS:
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        _DIGESTS[ident] = digest.hexdigest()
    return _DIGESTS[ident]


def verify_artifacts(repo_root: Path, artifacts: list[dict]) -> None:
    """Fail unless every artifact is on disk with its recorded SHA-256."""
    for row in artifacts:
        path = repo_root / row["path"]
        if not path.is_file():
            raise _fail(f"{row['path']}: provisioned artifact {row['id']} is missing; run {PROVISION}")
        got = _sha256_file(path)
        if got != row["sha256"]:
            raise _fail(f"{row['path']}: provisioned artifact {row['id']} has sha256 {got}, the "
                        f"manifest records {row['sha256']}; re-provision with {PROVISION}")


# --- the key ------------------------------------------------------------------------------------


def _unit_dir(repo_root: Path, book_root: str, notebook: Path) -> Path:
    book_dir = repo_root / book_root
    units = (book_dir / "units").resolve()
    try:
        relative = notebook.resolve().relative_to(units)
    except ValueError:
        return notebook.resolve().parent
    return units / relative.parts[0]


def tracked_files(repo_root: Path, paths: list[Path]) -> list[str]:
    """Repo-relative git-tracked files under `paths`, sorted."""
    specs = [str(p.relative_to(repo_root)) for p in paths]
    result = subprocess.run(["git", "-C", str(repo_root), "ls-files", "-z", "--", *specs],
                            capture_output=True, check=False)
    if result.returncode != 0:
        raise _fail(f"git ls-files failed: {result.stderr.decode(errors='replace').strip()}")
    return sorted({name for name in result.stdout.decode().split("\0") if name})


def _frame(digest, label: bytes, data: bytes) -> None:
    digest.update(label + b"\0" + str(len(data)).encode() + b"\0" + data)


def cache_key(repo_root: Path, notebook: Path, tracked: list[str], artifacts: list[dict]) -> str:
    digest = hashlib.sha256()
    _frame(digest, b"format", FORMAT)
    _frame(digest, b"notebook", notebook.read_bytes())
    lock = repo_root / "uv.lock"
    _frame(digest, b"uv.lock", lock.read_bytes() if lock.is_file() else b"<missing>")
    for name in tracked:
        path = repo_root / name
        _frame(digest, b"path", name.encode())
        _frame(digest, b"bytes", path.read_bytes() if path.is_file() else b"<missing>")
    for row in artifacts:
        _frame(digest, b"artifact", f"{row['path']}\0{row['sha256']}".encode())
    return digest.hexdigest()


# --- the recorder -------------------------------------------------------------------------------


def _matplotlib_config_dir() -> str:
    if os.environ.get("MPLCONFIGDIR"):
        return os.environ["MPLCONFIGDIR"]
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "matplotlib")


def allowed_roots(repo_root: Path, book_root: str) -> list[str]:
    """Directories a cacheable run may read from (E.3), realpath'd, each ending in a separator.

    `reference/cache/` is not one: only the manifest artifacts a unit consumes are read there,
    as hashed files, so an unmanifested file in it is an outside read (uncacheable).
    """
    paths = {sys.prefix, sys.base_prefix, sys.exec_prefix, sys.base_exec_prefix}
    for name in ("stdlib", "platstdlib", "purelib", "platlib"):
        value = sysconfig.get_paths().get(name)
        if value:
            paths.add(value)
    import site

    paths.update(site.getsitepackages())
    paths.add(site.getusersitepackages())
    paths.add(str(outputs_dir(repo_root)))
    paths.add(tempfile.gettempdir())
    paths.add(os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache"))
    paths.add(_matplotlib_config_dir())
    return sorted({os.path.join(os.path.realpath(p), "") for p in paths if p})


RECORDER = r'''
def _aio_install(allowed_files, allowed_dirs, artifacts):
    import os, sys
    state = {"outside": set(), "undeclared": set(), "launch": set()}
    realpath, join, getcwd, split = os.path.realpath, os.path.join, os.getcwd, os.path.split
    accmode, wronly = os.O_ACCMODE, os.O_WRONLY
    launch, prefixes = %(launch)r, %(prefixes)r
    own = "/proc/%%d/" %% os.getpid()  # the kernel's own process introspection (torch reads maps)

    def hashed(path):
        if path in allowed_files:
            return True
        head, name = split(path)
        if os.path.basename(head) == "__pycache__" and name.endswith(".pyc"):
            return join(os.path.dirname(head), name.split(".", 1)[0] + ".py") in allowed_files
        return False

    def hook(event, args):
        if event == "open":
            path, mode, flags = (tuple(args) + (None, None, None))[:3]
            if path is None or isinstance(path, int):
                return
            if isinstance(mode, str):
                if "r" not in mode and "+" not in mode:
                    return
            elif isinstance(flags, int) and flags & accmode == wronly:
                return
            try:
                path = os.fsdecode(os.fspath(path))
                path = realpath(join(getcwd(), path))
            except Exception:
                state["outside"].add(repr(path))
                return
            if path in artifacts:
                state["undeclared"].add(path)
            elif not (hashed(path) or path.startswith(allowed_dirs) or path.startswith(own)):
                state["outside"].add(path)
        elif event in launch or event.startswith(prefixes):
            state["launch"].add(event)

    sys.addaudithook(hook)
    return state

%(state)s = _aio_install(set(%(files)r), tuple(%(dirs)r), set(%(artifacts)r))
del _aio_install
'''

DUMP = r'''
import json as _aio_json
print(%(marker)r + _aio_json.dumps({key: sorted(value) for key, value in %(state)s.items()}))
del _aio_json
'''


def _recorder_source(files: list[str], dirs: list[str], artifacts: list[str]) -> str:
    return RECORDER % {"launch": LAUNCH_EVENTS, "prefixes": LAUNCH_PREFIXES, "state": STATE,
                       "files": sorted(files), "dirs": dirs, "artifacts": sorted(artifacts)}


def telemetry_reasons(outputs: list[dict]) -> list[str]:
    """Uncacheable reasons from the dump cell's outputs (empty: cacheable)."""
    payload = None
    for output in outputs:
        if output.get("output_type") != "stream" or output.get("name") != "stdout":
            continue
        text = output.get("text", "")
        text = "".join(text) if isinstance(text, list) else str(text)
        for line in text.splitlines():
            if line.startswith(MARKER):
                payload = line[len(MARKER):]
    if payload is None:
        return ["missing telemetry"]
    try:
        data = json.loads(payload)
        outside, undeclared, launch = data["outside"], data["undeclared"], data["launch"]
    except (ValueError, KeyError, TypeError):
        return ["unparsable telemetry"]
    reasons = [f"read outside the hashed set: {path}" for path in outside[:20]]
    reasons += [f"read an artifact the unit does not declare: {path}" for path in undeclared]
    reasons += [f"process launch: {event}" for event in launch]
    return reasons


# --- the executor -------------------------------------------------------------------------------


def _kernel_manager():
    from jupyter_client.kernelspec import KernelSpec, KernelSpecManager
    from jupyter_client.manager import AsyncKernelManager

    class _ThisInterpreter(KernelSpecManager):
        def get_kernel_spec(self, kernel_name, *args, **kwargs):
            return KernelSpec(argv=[sys.executable, "-m", "ipykernel_launcher", "-f",
                                    "{connection_file}"],
                              display_name="aio site outputs", language="python", resource_dir="",
                              metadata={"supported_encryption": "curve"})

    return AsyncKernelManager(kernel_name="aio-site-outputs", kernel_spec_manager=_ThisInterpreter())


def execute(notebook: Path, book_dir: Path, recorder: str, rel: str) -> tuple[list[list[dict]], list[dict]]:
    """Run an in-memory copy; (outputs per original code cell, the dump cell's outputs)."""
    import nbformat
    from nbclient import NotebookClient
    from nbclient.exceptions import CellExecutionError, CellTimeoutError, DeadKernelError

    # Imported here: it needs the exporter, which imports this module.
    from tools.aio.tryits import lesson_starters

    nb = nbformat.reads(notebook.read_text(encoding="utf-8"), as_version=4)
    nb = copy.deepcopy(nb)
    # In-class Try-it starters are the student's: they do not run with the lesson and have no outputs.
    starters = lesson_starters(nb.cells)
    skipped = [number for number, index in enumerate(
        index for index, cell in enumerate(nb.cells) if cell.cell_type == "code") if index in starters]
    nb.cells = [cell for index, cell in enumerate(nb.cells) if index not in starters]
    nb.cells.insert(0, nbformat.v4.new_code_cell(recorder))
    nb.cells.append(nbformat.v4.new_code_cell(DUMP % {"marker": MARKER, "state": STATE}))
    env = dict(os.environ, AIO_BOOK_ROOT=str(book_dir), PYTHONDONTWRITEBYTECODE="1")
    client = NotebookClient(nb, timeout=CELL_TIMEOUT, km=_kernel_manager(),
                            resources={"metadata": {"path": str(notebook.parent)}})
    try:
        client.execute(env=env)
    except (CellExecutionError, CellTimeoutError, DeadKernelError) as exc:
        raise _fail(f"{rel}: export-time execution failed: {exc}") from exc
    code = [json.loads(json.dumps(cell.get("outputs", [])))
            for cell in nb.cells if cell.cell_type == "code"]
    outputs = code[1:-1]
    for number in skipped:  # in cell order, so each lands in its own place
        outputs.insert(number, [])
    return outputs, code[-1]


def _keyed(repo_root: Path, book: str, notebook: Path) -> tuple[str, list[str], list[dict]]:
    """(key, tracked files, consumed artifacts); the artifacts are verified first."""
    book_dir = repo_root / _book_root(repo_root, book)
    unit = _unit_dir(repo_root, _book_root(repo_root, book), notebook)
    artifacts = consumed_artifacts(repo_root, book, unit.name)
    verify_artifacts(repo_root, artifacts)  # before any lookup
    tracked = tracked_files(repo_root, [unit, book_dir / "curriculum", book_dir / "data"])
    return cache_key(repo_root, notebook, tracked, artifacts), tracked, artifacts


def notebook_key(repo_root: Path, book: str, notebook_path: Path) -> str:
    """The cache key of `notebook_path` (E.1), after the artifact digest check."""
    repo_root = Path(repo_root).resolve()
    return _keyed(repo_root, book, Path(notebook_path).resolve())[0]


def outputs_dir(repo_root: Path) -> Path:
    """`build/aio-outputs/`: the output cache (E.2)."""
    return Path(repo_root) / "build" / "aio-outputs"


def cache_entry(repo_root: Path, book: str, key: str) -> Path:
    return outputs_dir(repo_root) / book / f"{key}.json"


def notebook_outputs(repo_root: Path, book: str, notebook_path: Path) -> list[list[dict]]:
    """The outputs of every code cell of `notebook_path`, executed at export time.

    Returns one list per code cell, in cell order, each holding that cell's nbformat output dicts
    (`stream`, `execute_result`, `display_data`, `error`). The repo notebook is never written.
    """
    started = time.monotonic()
    repo_root = Path(repo_root).resolve()
    notebook = Path(notebook_path).resolve()
    book_root = _book_root(repo_root, book)
    book_dir = repo_root / book_root
    rel = str(notebook.relative_to(repo_root))
    key, tracked, artifacts = _keyed(repo_root, book, notebook)
    entry = cache_entry(repo_root, book, key)

    if entry.is_file():
        try:
            cached = json.loads(entry.read_text(encoding="utf-8"))
            if cached.get("key") == key and isinstance(cached.get("outputs"), list):
                RUNS.append({"notebook": rel, "status": "hit", "reasons": [],
                             "seconds": time.monotonic() - started})
                return cached["outputs"]
        except ValueError:
            pass  # a torn entry is a miss

    files = [os.path.realpath(repo_root / name) for name in tracked]
    files += [os.path.realpath(notebook), os.path.realpath(repo_root / "uv.lock")]
    consumed = {os.path.realpath(repo_root / row["path"]) for row in artifacts}
    files += sorted(consumed)  # keyed by their manifest sha256, verified before lookup
    undeclared = [os.path.realpath(repo_root / row["path"]) for row in _artifacts(repo_root)
                  if os.path.realpath(repo_root / row["path"]) not in consumed]
    recorder = _recorder_source(files, allowed_roots(repo_root, book_root), undeclared)
    outputs, dump = execute(notebook, book_dir, recorder, rel)
    reasons = telemetry_reasons(dump)

    if reasons:
        status = "uncacheable"
    else:
        status = "stored"
        entry.parent.mkdir(parents=True, exist_ok=True)
        tmp = entry.with_suffix(f".tmp{os.getpid()}")
        tmp.write_text(json.dumps({"key": key, "notebook": rel, "outputs": outputs}),
                       encoding="utf-8")
        os.replace(tmp, entry)
    RUNS.append({"notebook": rel, "status": status, "reasons": reasons,
                 "seconds": time.monotonic() - started})
    return outputs
