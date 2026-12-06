"""The aio export-time output cache (plan aio-003 Phase E, H.2), on tiny synthetic lessons.

Each test builds a throwaway git repository with a one-book registry, an artifact manifest and a
unit whose lesson is one or two code cells, then runs `site_outputs.notebook_outputs` for real (a
fresh kernel per uncached run). The kernel's temp dir is pointed away from the repository, so the
repository is *not* inside an allowed root by accident.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from pathlib import Path

import nbformat
import pytest
import yaml

from tools.aio import site_outputs
from tools.aio.site_export import AioExportError

BOOK = "aio-ml"
UNIT = "01-U1-demo"
OTHER = "02-U2-other"
ARTIFACT = "aio-ml/reference/cache/demo/thing.txt"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_manifest(repo: Path, data: bytes, sha: str | None = None) -> None:
    (repo / ARTIFACT).parent.mkdir(parents=True, exist_ok=True)
    (repo / ARTIFACT).write_bytes(data)
    manifest = {"schema": 1, "artifacts": [{
        "id": "thing", "url": "https://example.invalid/thing.txt", "path": ARTIFACT,
        "sha256": sha or _sha(data), "consumers": ["U1 lessons"]}]}
    path = repo / BOOK / "curriculum" / "artifacts.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(manifest), encoding="utf-8")


def write_lesson(repo: Path, unit: str, *sources: str, name: str = "01-demo.ipynb") -> Path:
    nb = nbformat.v4.new_notebook()
    nb.cells = [nbformat.v4.new_markdown_cell("# Demo")]
    nb.cells += [nbformat.v4.new_code_cell(source) for source in sources]
    path = repo / BOOK / "units" / unit / "lessons" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    nbformat.write(nb, path)
    return path


def git_add(repo: Path) -> None:
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)


@pytest.fixture
def repo(tmp_path, monkeypatch) -> Path:
    kernel_tmp = tmp_path / "kernel-tmp"
    kernel_tmp.mkdir()
    monkeypatch.setenv("TMPDIR", str(kernel_tmp))
    monkeypatch.setattr(tempfile, "tempdir", None)
    monkeypatch.setattr(site_outputs, "RUNS", [])
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    (repo / "books.yaml").write_text(yaml.safe_dump({"books_version": 2, "books": [
        {"id": BOOK, "root": BOOK, "content_model": "aio", "aio_round": 1}]}), encoding="utf-8")
    (repo / "uv.lock").write_text("version = 1\n", encoding="utf-8")
    write_manifest(repo, b"cached artifact\n")
    data = repo / BOOK / "units" / UNIT / "data" / "table.csv"
    data.parent.mkdir(parents=True)
    data.write_text("a,b\n1,2\n", encoding="utf-8")
    (repo / BOOK / "units" / OTHER).mkdir(parents=True)
    write_lesson(repo, UNIT, "print('hello')")
    git_add(repo)
    return repo


def run(repo: Path, lesson: Path) -> tuple[list[list[dict]], dict]:
    before = lesson.read_bytes()
    outputs = site_outputs.notebook_outputs(repo, BOOK, lesson)
    assert lesson.read_bytes() == before, "the repo notebook must stay byte-identical"
    return outputs, site_outputs.RUNS[-1]


def text(outputs: list[dict]) -> str:
    return "".join("".join(o.get("text", "")) for o in outputs if o.get("output_type") == "stream")


# --- the key (E.1) ------------------------------------------------------------------------------


def key(repo: Path) -> str:
    return site_outputs.notebook_key(repo, BOOK, repo / BOOK / "units" / UNIT / "lessons" / "01-demo.ipynb")


def test_key_is_stable(repo):
    assert key(repo) == key(repo)


def test_key_changes_with_the_artifact_manifest_checksum(repo):
    before = key(repo)
    write_manifest(repo, b"re-provisioned artifact\n")  # new bytes, new recorded sha256
    assert key(repo) != before


def test_key_changes_with_uv_lock(repo):
    before = key(repo)
    (repo / "uv.lock").write_text("version = 2\n", encoding="utf-8")
    assert key(repo) != before


def test_key_changes_with_a_tracked_unit_data_file(repo):
    before = key(repo)
    (repo / BOOK / "units" / UNIT / "data" / "table.csv").write_text("a,b\n1,3\n", encoding="utf-8")
    assert key(repo) != before


def test_untracked_files_are_not_hashed(repo):
    before = key(repo)
    (repo / BOOK / "units" / UNIT / "data" / "scratch.txt").write_text("x", encoding="utf-8")
    assert key(repo) == before


def test_consumed_artifacts_follow_unit_codes():
    rows = [
        {"id": "index", "path": "b/reference/cache/gensim/information.json", "sha256": "0",
         "consumers": ["gensim.downloader index"]},
        {"id": "glove", "path": "b/reference/cache/gensim/glove/glove.gz", "sha256": "1",
         "consumers": ["C5 lessons + practice, C9 lesson 03 + practice, r1-001 p05"]},
        {"id": "resnet", "path": "b/reference/cache/torch/hub/resnet.pth", "sha256": "2",
         "consumers": ["C10 lessons 02/03 + practice"]},
    ]
    units = ["05-C1-fundamentals", "10-C5-embeddings", "16-C9-reduction", "17-C10-cnn"]
    got = {unit: [row["id"] for row in site_outputs.select_consumed(rows, units, unit)] for unit in units}
    assert got == {"05-C1-fundamentals": [], "10-C5-embeddings": ["glove", "index"],
                   "16-C9-reduction": ["glove", "index"], "17-C10-cnn": ["resnet"]}
    assert site_outputs.unit_code("B2-019-attention-transformers") == "B2-019"


def test_a_corrupted_artifact_fails_before_lookup(repo):
    lesson = repo / BOOK / "units" / UNIT / "lessons" / "01-demo.ipynb"
    _, record = run(repo, lesson)
    assert record["status"] == "stored"
    (repo / ARTIFACT).write_bytes(b"corrupted\n")  # the manifest still records the old sha256
    with pytest.raises(AioExportError, match="aio-provision-cache.sh"):
        site_outputs.notebook_outputs(repo, BOOK, lesson)
    (repo / ARTIFACT).unlink()
    with pytest.raises(AioExportError, match="missing.*aio-provision-cache.sh"):
        site_outputs.notebook_outputs(repo, BOOK, lesson)


# --- execution, cache and recorder (E.2-E.4) ----------------------------------------------------


def test_outputs_are_cached_and_injected_cells_stripped(repo):
    lesson = write_lesson(repo, UNIT, "print('hello')", "x = 6 * 7\nx")
    git_add(repo)
    outputs, record = run(repo, lesson)
    assert record["status"] == "stored", record
    assert len(outputs) == 2
    assert text(outputs[0]) == "hello\n"
    assert outputs[1][0]["data"]["text/plain"] == "42"
    assert site_outputs.MARKER not in json.dumps(outputs)
    again, record = run(repo, lesson)
    assert record["status"] == "hit" and again == outputs


def test_reading_a_hashed_data_file_and_a_cached_artifact_stays_cacheable(repo):
    lesson = write_lesson(repo, UNIT, "print(open('../data/table.csv').read())",
                          "import os\nprint(open(os.environ['AIO_BOOK_ROOT'] + "
                          "'/reference/cache/demo/thing.txt').read())")
    git_add(repo)
    outputs, record = run(repo, lesson)
    assert record["status"] == "stored", record
    assert "1,2" in text(outputs[0]) and "cached artifact" in text(outputs[1])


def test_an_unmanifested_file_under_the_reference_cache_is_uncacheable(repo):
    """sol content review: `reference/cache/` is not an allowed directory, only its consumed artifacts."""
    stray = repo / "aio-ml" / "reference" / "cache" / "demo" / "stray.txt"
    stray.write_text("not in the manifest\n", encoding="utf-8")
    lesson = write_lesson(repo, UNIT, "import os\nprint(open(os.environ['AIO_BOOK_ROOT'] + "
                                      "'/reference/cache/demo/stray.txt').read())")
    git_add(repo)
    outputs, record = run(repo, lesson)
    assert "not in the manifest" in text(outputs[0])
    assert record["status"] == "uncacheable"
    assert any("stray.txt" in reason for reason in record["reasons"])

def test_matplotlib_lesson_stays_cacheable(repo):
    lesson = write_lesson(repo, UNIT, "import matplotlib.pyplot as plt\nplt.plot([1, 2, 3])\nplt.show()")
    git_add(repo)
    outputs, record = run(repo, lesson)
    assert record["status"] == "stored", record
    assert any("image/png" in o.get("data", {}) for o in outputs[0])


def test_a_read_outside_the_hashed_set_is_uncacheable(repo, tmp_path):
    outside = tmp_path / "outside.txt"
    outside.write_text("external\n", encoding="utf-8")
    lesson = write_lesson(repo, UNIT, f"print(open({str(outside)!r}).read())")
    git_add(repo)
    outputs, record = run(repo, lesson)
    assert text(outputs[0]) == "external\n\n"
    assert record["status"] == "uncacheable"
    assert any(str(outside) in reason for reason in record["reasons"])
    _, record = run(repo, lesson)  # never stored: the next export executes again
    assert record["status"] == "uncacheable"
    assert not list((repo / "build" / "aio-outputs" / BOOK).glob("*.json"))


def test_an_untracked_file_in_the_unit_is_an_outside_read(repo):
    lesson = write_lesson(repo, UNIT, "print(open('../data/late.csv').read())")
    git_add(repo)
    (repo / BOOK / "units" / UNIT / "data" / "late.csv").write_text("late\n", encoding="utf-8")
    _, record = run(repo, lesson)
    assert record["status"] == "uncacheable", record


def test_an_undeclared_artifact_read_is_uncacheable(repo):
    lesson = write_lesson(repo, OTHER, "import os\nprint(open(os.environ['AIO_BOOK_ROOT'] + "
                                       "'/reference/cache/demo/thing.txt').read())")
    git_add(repo)
    _, record = run(repo, lesson)
    assert record["status"] == "uncacheable"
    assert any("does not declare" in reason for reason in record["reasons"])


def test_a_subprocess_launch_is_uncacheable(repo):
    lesson = write_lesson(repo, UNIT, "import subprocess\nsubprocess.run(['true'], check=True)")
    git_add(repo)
    _, record = run(repo, lesson)
    assert record["status"] == "uncacheable"
    assert "process launch: subprocess.Popen" in record["reasons"]


def test_missing_telemetry_is_uncacheable(repo):
    lesson = write_lesson(repo, UNIT, "import io, sys\nsys.stdout = io.StringIO()")
    git_add(repo)
    _, record = run(repo, lesson)
    assert record == {**record, "status": "uncacheable", "reasons": ["missing telemetry"]}


def test_unparsable_telemetry_is_uncacheable():
    bad = [{"output_type": "stream", "name": "stdout", "text": site_outputs.MARKER + "{not json"}]
    assert site_outputs.telemetry_reasons(bad) == ["unparsable telemetry"]
    assert site_outputs.telemetry_reasons([]) == ["missing telemetry"]


def test_an_execution_failure_fails_the_export(repo):
    lesson = write_lesson(repo, UNIT, "1 / 0")
    git_add(repo)
    before = lesson.read_bytes()
    with pytest.raises(AioExportError, match="ZeroDivisionError"):
        site_outputs.notebook_outputs(repo, BOOK, lesson)
    assert lesson.read_bytes() == before


def test_the_kernels_own_proc_entry_stays_cacheable(repo):
    # `import torch` reads /proc/self/maps: process introspection, not lesson input.
    lesson = write_lesson(repo, UNIT, "print(len(open('/proc/self/maps').read()) > 0)")
    git_add(repo)
    _, record = run(repo, lesson)
    assert record["status"] == "stored", record
