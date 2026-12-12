"""`entry.concepts` and its deterministic qualification (schema 2.1.0; plan site-ux-001 C.3, G.1).

A contest book's manifests name its Python dependency's concepts unqualified; the exporter qualifies
each such id as `<owner>:<id>` through the book's transitive `depends_on` closure. The book's own
registry always wins; none, several or a peer-only owner fails the export.
"""

import importlib.util
from pathlib import Path

import pytest

from tools.books import qualified_concept_id_pattern
from tools.curriculum import QUALIFIED_CONCEPT_TAIL
from tools.export.bundle import ExportError, export_book
from tools.export.concepts import (
    QualificationError,
    entry_concepts,
    manifest_concept_lists,
    qualify_concept,
    resolves,
)

_spec = importlib.util.spec_from_file_location(
    "site_demo_book", Path(__file__).parent / "fixtures" / "site" / "demo_book.py")
demo_book = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_book)

# base <- mid <- top (transitive); top also depends on other, which re-registers `shared`;
# contest-a and contest-b are peers depending on base.
BOOKS = """books_version: 2
books:
- id: base
  number: 1
  root: base
  depends_on: []
- id: other
  number: 1
  root: other
  depends_on: []
- id: mid
  number: 2
  root: mid
  depends_on: [base]
- id: top
  number: 3
  root: top
  depends_on: [mid, other]
- id: contest-a
  number: 2
  root: contest-a
  depends_on: [base]
  peers: [contest-b]
- id: contest-b
  number: 2
  root: contest-b
  depends_on: [base]
  peers: [contest-a]
"""
REGISTRIES = {
    "base": ["print", "accumulator", "shared", "local-too"],
    "other": ["shared", "elsewhere"],
    "mid": ["grid-2d"],
    "top": ["local-too", "dp"],
    "contest-a": ["str-split"],
    "contest-b": ["str-split", "bits"],
}


@pytest.fixture
def root(tmp_path):
    (tmp_path / "books.yaml").write_text(BOOKS, encoding="utf-8")
    for book, ids in REGISTRIES.items():
        path = tmp_path / book / "curriculum" / "concepts.yaml"
        path.parent.mkdir(parents=True)
        path.write_text("concepts:\n" + "".join(
            f"- {{id: {concept}, name: {concept}, category: data}}\n" for concept in ids),
            encoding="utf-8")
    return tmp_path


def test_local_registry_wins(root):
    assert qualify_concept(root, "top", "local-too") == "local-too"  # base registers it too
    assert qualify_concept(root, "top", "dp") == "dp"
    assert qualify_concept(root, "contest-a", "str-split") == "str-split"  # its peer has it too


def test_direct_and_transitive_depends_on(root):
    assert qualify_concept(root, "mid", "accumulator") == "base:accumulator"
    assert qualify_concept(root, "top", "accumulator") == "base:accumulator"  # via mid
    assert qualify_concept(root, "top", "grid-2d") == "mid:grid-2d"
    assert qualify_concept(root, "top", "elsewhere") == "other:elsewhere"
    pattern = qualified_concept_id_pattern(root, "top", QUALIFIED_CONCEPT_TAIL)
    assert pattern.fullmatch(qualify_concept(root, "top", "accumulator"))


def test_found_nowhere_fails(root):
    with pytest.raises(QualificationError, match="neither the book's registry nor its depends_on"):
        qualify_concept(root, "top", "no-such-concept")
    with pytest.raises(QualificationError):
        qualify_concept(root, "base", "grid-2d")  # a dependent is never a source


def test_two_depends_on_books_is_ambiguous(root):
    with pytest.raises(QualificationError, match=r"ambiguous.*\(base, other\)"):
        qualify_concept(root, "top", "shared")


def test_peer_only_fails(root):
    with pytest.raises(QualificationError, match="only by peer contest-b"):
        qualify_concept(root, "contest-a", "bits")


def test_resolves(root):
    assert resolves(root, "top", "dp")
    assert resolves(root, "top", "base:accumulator")
    assert resolves(root, "top", "other:shared")  # resolution, not qualification
    assert not resolves(root, "top", "base:dp")
    assert not resolves(root, "top", "nobook:print")
    assert not resolves(root, "top", "accumulator")  # foreign ids resolve only qualified


def test_entry_concepts_from_the_manifest(root):
    unit = root / "top" / "units" / "unit-01-x"
    unit.mkdir(parents=True)
    (unit / "manifest.yaml").write_text(
        "concepts:\n  introduces: [dp]\n  requires: [print]\n"
        "  practices: [accumulator, grid-2d, local-too, accumulator]\n", encoding="utf-8")
    assert entry_concepts(root, "top", unit, "unit") == {
        "introduces": ["dp"], "practices": ["base:accumulator", "mid:grid-2d", "local-too"]}
    # A checkpoint or project exports `practices` only.
    assert entry_concepts(root, "top", unit, "checkpoint")["introduces"] == []
    assert manifest_concept_lists({}, "unit") == {"introduces": [], "practices": []}
    (unit / "manifest.yaml").write_text(
        "concepts:\n  introduces: [nope]\n  practices: [shared]\n", encoding="utf-8")
    with pytest.raises(QualificationError) as error:
        entry_concepts(root, "top", unit, "unit")
    lines = str(error.value).splitlines()
    assert len(lines) == 2 and lines[0].endswith("(unit-01-x.introduces)")


def test_export_fails_on_an_unqualifiable_id(tmp_path):
    root = demo_book.build_demo_root(tmp_path / "root")
    manifest = root / "demo" / "units" / "unit-02-more" / "manifest.yaml"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace(
        "practices: []", "practices: [no-such-concept]"), encoding="utf-8")
    with pytest.raises(ExportError) as error:
        export_book(root, "demo", tmp_path / "bundle")
    assert error.value.findings == [
        ("FAIL: demo: concept no-such-concept is in neither the book's registry nor its depends_on "
         "closure (unit-02-more.practices)")]


