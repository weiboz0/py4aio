"""The aio site export (plan aio-003 D, H.1, H.3, H.5): adapter, answer gate and leak guard.

Synthetic-book tests use `site_fixture.site_book`; the real-book tests export `aio-ml` and `aio-dl`
with `site_outputs.notebook_outputs` patched to empty outputs (Phase E owns export-time execution).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from conftest import ROOT
from site_fixture import (
    HIDDEN_ASSIGN,
    HIDDEN_CODE,
    HIDDEN_PROSE,
    MARKER_LINE,
    MOCK_HIDDEN_CODE,
    NUMERIC_KEY,
    RUBRIC_LINE,
    SEED_CELL,
    empty_outputs,
    site_book,
    write_yaml,
)

from tools.aio import site_export, site_outputs
from tools.aio.books import load_book_catalog
from tools.aio.site_export import (
    AioExportError,
    AioSiteExporter,
    LeakGuard,
    mc_key,
    mock_rows,
    parse_glossary,
    requirements,
    resolve_label,
)
from tools.export import bundle
from tools.export.bundle import ExportError, export_book
from tools.export.normalise import answer_hash

BOOK = "aio-ml"


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    return site_book(tmp_path)


def export(repo: Path, tmp_path: Path) -> Path:
    out = tmp_path / "bundle"
    export_book(repo, BOOK, out)
    return out


def load(out: Path, relative: str) -> dict:
    return json.loads((out / relative).read_text(encoding="utf-8"))


def items_by_label(entry: dict) -> dict[str, dict]:
    return {item["label"]: item for item in entry["items"]}


# --- the adapter on a synthetic book -------------------------------------------------------------


def test_book_json(repo, tmp_path):
    out = export(repo, tmp_path)
    book = load(out, "book.json")
    assert book["book"]["content_model"] == "aio"
    assert [(e["id"], e["kind"], e["number"]) for e in book["entries"]] == [
        ("01-F1-alpha", "unit", 1), ("r1-001", "mocktest", None)]
    assert book["notation_md"].startswith("# Notation")
    assert book["reference_md"] == ""
    assert [c["id"] for c in book["concepts"]] == ["alpha-idea", "beta-idea"]
    assert book["concepts"][0] == {"id": "alpha-idea", "name": "Alpha idea", "category": "basics"}
    assert book["glossary"][0] == {"term": "Alpha idea", "definition_md": "The first idea.",
                                   "concept": "alpha-idea", "units": [], "entries": ["01-F1-alpha"]}
    assert book["pdfs"] is None


def test_lesson_parts_reveals_and_outputs(repo, tmp_path, monkeypatch):
    calls = []

    def recorded(repo_root, book, path):
        calls.append(Path(path).name)
        return empty_outputs(repo_root, book, path)

    monkeypatch.setattr(site_outputs, "notebook_outputs", recorded)
    out = export(repo, tmp_path)
    entry = load(out, "entries/01-F1-alpha.json")
    parts = entry["lesson"]["parts"]
    assert [p["title"] for p in parts] == ["Alpha Basics", "Session 1: First Steps"]
    overview, session = parts
    assert [b["type"] for b in overview["blocks"]] == ["prose", "code", "notice"]
    assert overview["blocks"][2]["md"].startswith("## Code in this unit")
    assert all(b["runnable"] is False for p in parts for b in p["blocks"] if b["type"] == "code")
    # Outputs per notebook: the session stores every output, the overview needs the export run.
    assert calls == ["lesson.ipynb"]
    types = [b["type"] for b in session["blocks"]]
    assert types == ["prose", "answer-reveal", "code", "code", "prose", "answer-reveal", "prose"]
    details = session["blocks"][1]
    assert details["summary"] == "Checkpoint 1" and details["md"] == "DETAILSBODY four"
    assert "DETAILSBODY" not in session["blocks"][0]["md"]
    assert session["blocks"][2]["output"] == "LESSONCODE\n"
    image = session["blocks"][3]
    assert "output" not in image and len(image["images"]) == 1
    assert re.fullmatch(r"files/01-F1-alpha/_outputs/[0-9a-f]{64}\.png", image["images"][0])
    assert (out / image["images"][0]).read_bytes().startswith(b"\x89PNG")
    assert entry["files"] == image["images"]
    section = session["blocks"][5]
    assert section["summary"] == "Answers"
    assert "OPENANSWER" in section["md"] and "ANSWERCODE = 7" in section["md"]
    assert session["blocks"][4]["md"] == "## Self-quiz answers"
    assert session["blocks"][6]["md"].startswith("## Next topic")
    keys = [b["key"] for b in session["blocks"]]
    assert keys[:2] == ["aio-ml/01-F1-alpha/01-first/s1-0", "aio-ml/01-F1-alpha/01-first/s1-0#2"]
    assert entry["review"]["title"] == "Unit Review"
    assert [b["type"] for b in entry["review"]["blocks"]] == ["prose", "answer-reveal"]
    assert entry["review"]["blocks"][1]["summary"] == "Self-quiz answers"


def test_outputs_never_mix(repo, tmp_path, monkeypatch):
    """A notebook with one unstored code cell takes every output from the export-time run."""
    def fresh(repo_root, book, path):
        return [[{"output_type": "stream", "name": "stdout", "text": "FRESH\n"}]
                for cell in json.loads(Path(path).read_text())["cells"] if cell["cell_type"] == "code"]

    monkeypatch.setattr(site_outputs, "notebook_outputs", fresh)
    session = repo / "aio-ml" / "units" / "01-F1-alpha" / "lessons" / "01-first.ipynb"
    data = json.loads(session.read_text())
    data["cells"][4]["outputs"] = []
    session.write_text(json.dumps(data))
    entry = load(export(repo, tmp_path), "entries/01-F1-alpha.json")
    outputs = [b.get("output") for b in entry["lesson"]["parts"][1]["blocks"] if b["type"] == "code"]
    assert outputs == ["FRESH\n", "FRESH\n"]


def test_practice_items_and_answer_gate(repo, tmp_path):
    out = export(repo, tmp_path)
    items = items_by_label(load(out, "entries/01-F1-alpha.json"))
    assert list(items) == ["F1-p01", "F1-p02", "F1-p03", "F1-p04", "F1-p05", "F1-p06"]
    p01 = items["F1-p01"]
    assert p01["key"] == "aio-ml/01-F1-alpha/p01/p01-0"
    assert (p01["kind"], p01["set"], p01["type"], p01["difficulty"], p01["runnable"]) == (
        "practice", "A", "mc", "intro", False)
    assert p01["check"]["kind"] == "answer"
    assert p01["check"]["hash"] == answer_hash(p01["key"], "B", case="insensitive")
    assert p01["check"]["answer_format"] == {"case": "insensitive", "hint": "One letter, A–E"}
    assert p01["answer_visibility"] == "after-attempt" and "answer_p01 = \"B\"" in p01["answer_md"]
    assert "**Type:**" not in p01["statement_md"] and "Practice p01" not in p01["statement_md"]
    assert p01["starter"] == 'answer_p01 = "?"\n'
    p02 = items["F1-p02"]  # Set A self-check: requirements from bold Task leads, answer shown
    assert p02["check"] == {"kind": "self-check", "turtle": False, "confirmed": False,
                            "unlock": "checklist", "requirements": [
                                "Task A — add. Write `visible_solver(x)` returning x plus one.",
                                "Task B — test. Call it on 3."]}
    assert p02["answer_visibility"] == "after-attempt" and "visible_solver" in p02["answer_md"]
    assert p02["starter"] == "# YOUR CODE HERE\n"
    for label in ("F1-p03", "F1-p04"):  # Set B: no answer, no hash
        item = items[label]
        assert item["answer_visibility"] == "none" and "answer_md" not in item
        assert item["check"]["kind"] == "self-check" and item["check"]["unlock"] == "checklist"
    assert items["F1-p03"]["check"]["requirements"] == ["define `hidden_solver(x)`;",
                                                        "print its value at 2."]
    assert items["F1-p04"]["check"]["requirements"] == ["I worked the problem and can justify each step"]
    p05 = items["F1-p05"]  # Set A MC with no letter key: self-check, answer still shown
    assert p05["check"]["kind"] == "self-check"
    assert p05["check"]["requirements"] == ["I worked the problem and wrote down my answer"]
    assert p05["answer_visibility"] == "after-attempt"
    p06 = items["F1-p06"]  # the key from an assert conjunct
    assert p06["check"]["hash"] == answer_hash(p06["key"], "E", case="insensitive")


def test_mock_test_entry(repo, tmp_path):
    out = export(repo, tmp_path)
    entry = load(out, "entries/r1-001.json")
    assert entry["entry"] == {"id": "r1-001", "kind": "mocktest", "title": "Mock Test r1-001"}
    assert entry["lesson"] is None
    assert entry["mocktest"] == {"total_points": 30, "instructions": ["Answer every part."],
                                 "days": [{"day": 1, "duration_minutes": 60}]}
    assert entry["intro"][0]["md"].startswith("# Mock Test r1-001")
    first, second = entry["items"]
    assert (first["kind"], first["points"], first["key"]) == ("mocktest", 15, "aio-ml/r1-001/p01/theory")
    assert first["check"]["requirements"] == ["Part 1.1", "Part 1.2"]
    assert (second["points"], second["key"]) == (15, "aio-ml/r1-001/p02/mp2-0")
    assert "day" not in first
    for item in entry["items"]:
        assert item["answer_visibility"] == "none" and "answer_md" not in item
    text = json.dumps(entry)
    for hidden in ("SPECTEXT", "answer_key", "answer_tolerance", "DATAROW", "telescoping"):
        assert hidden not in text


def test_two_day_mock(repo, tmp_path):
    mock = repo / "aio-ml" / "mocktests" / "r1-001"
    test_md = (mock / "test.md").read_text().replace("duration_minutes: 60",
                                                     "days: 2\nday_duration_minutes: 240")
    (mock / "test.md").write_text(test_md)
    manifest = (mock / "manifest.yaml").read_text().replace("  points: 15\n", "  points: 15\n  day: 2\n")
    manifest = manifest.replace("  points: 10\n", "  points: 10\n  day: 1\n")
    manifest = manifest.replace("  points: 5\n", "  points: 5\n  day: 1\n")
    (mock / "manifest.yaml").write_text(manifest)
    entry = load(export(repo, tmp_path), "entries/r1-001.json")
    assert entry["mocktest"]["days"] == [{"day": 1, "duration_minutes": 240},
                                         {"day": 2, "duration_minutes": 240}]
    assert [item["day"] for item in entry["items"]] == [1, 2]


def test_mock_rows_allow_list():
    rows = mock_rows({"problems": [{"id": "r1-001-p01-1", "points": 5, "answer_key": "C",
                                    "answer_tolerance": 0.1, "spec": "x", "data": ["d"],
                                    "section": "s", "day": 1, "files": ["theory/p01.md"]}]})
    assert rows == [{"id": "r1-001-p01-1", "points": 5, "files": ["theory/p01.md"], "day": 1}]


def test_glossary_cards_placed_in_the_first_unit(repo, tmp_path):
    entry = load(export(repo, tmp_path), "entries/01-F1-alpha.json")
    assert [card["key"] for card in entry["cards"]] == [
        "aio-ml/back-matter/glossary/alpha-idea", "aio-ml/back-matter/glossary/beta-idea"]


def test_ledger_keys_are_unique_and_stable(repo, tmp_path):
    first = export_book(repo, BOOK, tmp_path / "a")
    second = export_book(repo, BOOK, tmp_path / "b")
    assert first.keys == second.keys and len(set(first.keys)) == len(first.keys)
    assert first.content_hash == second.content_hash


def test_missing_cell_id_fails(repo, tmp_path):
    path = repo / "aio-ml" / "units" / "01-F1-alpha" / "practice" / "p02.ipynb"
    data = json.loads(path.read_text())
    del data["cells"][1]["id"]
    path.write_text(json.dumps(data))
    with pytest.raises(ExportError, match="has no id"):
        export(repo, tmp_path)


def test_unregistered_concept_fails(repo, tmp_path):
    manifest = repo / "aio-ml" / "units" / "01-F1-alpha" / "manifest.yaml"
    manifest.write_text(manifest.read_text().replace("- beta-idea\n  difficulty: core",
                                                     "- gamma-idea\n  difficulty: core"))
    with pytest.raises(ExportError, match="gamma-idea"):
        export(repo, tmp_path)


# --- entry.concepts (schema 2.1.0; plan site-ux-001 C.3) -------------------------------------------


def _with_import(repo: Path) -> None:
    """The fixture book imports `aio-base:zeta` and its unit uses it."""
    syllabus = repo / BOOK / "syllabus.md"
    syllabus.write_text(syllabus.read_text().replace(
        "syllabus_version: 1\n", "imports:\n  book: aio-base\n  concepts:\n  - zeta\n"
        "syllabus_version: 1\n"))
    manifest = repo / BOOK / "units" / "01-F1-alpha" / "manifest.yaml"
    manifest.write_text(manifest.read_text().replace("concepts_used: []",
                                                     "concepts_used:\n- aio-base:zeta\n- alpha-idea"))


def test_entry_concepts_are_the_unit_manifest(repo, tmp_path):
    _with_import(repo)
    out = export(repo, tmp_path)
    unit = load(out, "entries/01-F1-alpha.json")
    assert unit["entry"]["concepts"] == {"introduces": ["alpha-idea", "beta-idea"],
                                         "practices": ["aio-base:zeta", "alpha-idea"]}
    assert "concepts" not in load(out, "entries/r1-001.json")["entry"]  # a mock test has none


def test_unresolvable_entry_concept_fails(repo, tmp_path):
    manifest = repo / BOOK / "units" / "01-F1-alpha" / "manifest.yaml"
    manifest.write_text(manifest.read_text().replace("concepts_used: []",
                                                     "concepts_used:\n- aio-base:zeta"))
    with pytest.raises(ExportError) as error:
        export(repo, tmp_path)
    assert ("FAIL: 01-F1-alpha/manifest.yaml:practices: concept aio-base:zeta is neither in the "
            "syllabus registry nor a qualified import") in error.value.findings


@pytest.mark.parametrize("field, wrong", [("introduces", ["alpha-idea", "alpha-idea"]),
                                          ("practices", ["beta-idea"]),
                                          ("practices", ["aio-other:zeta"])])
def test_wrong_but_valid_entry_concept_fails(repo, tmp_path, monkeypatch, field, wrong):
    """The aio equality check (its `_concepts` path): a substituted id fails the export."""
    _with_import(repo)

    def change(_self, concepts, *_args):
        concepts[field] = list(wrong)

    _inject(monkeypatch, "entry_concepts", change)
    with pytest.raises(ExportError) as error:
        export(repo, tmp_path)
    assert ("FAIL: entries/01-F1-alpha.json: entry.concepts is not the manifest's concepts_taught "
            "/ concepts_used") in error.value.findings


# --- isolation (H.1, H.5) ---------------------------------------------------------------------------


def test_content_model_branch_skips_py4kids_readers(repo, tmp_path, monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("a py4kids-only reader was called for an aio book")

    for name in ("book_registry", "entries", "publication_config", "_settings", "TimingCache",
                 "lesson_export", "entry_content", "entry_concepts"):
        monkeypatch.setattr(bundle, name, refuse)
    export(repo, tmp_path)


def test_site_check_skips_answer_model_for_aio(repo, tmp_path, monkeypatch):
    from tools.export import check

    def refuse(*_args, **_kwargs):
        raise AssertionError("answer_model_findings runs only for py4kids books")

    monkeypatch.setattr(check, "answer_model_findings", refuse)
    findings = check._compute(repo, BOOK, tmp_path / "check")
    assert not [f for f in findings if f.startswith("FAIL:")], findings
    assert any(f.startswith("INFO: aio-ml: classification proposed: 0/8") for f in findings), findings


def test_export_path_never_opens_hidden_sources(repo, tmp_path, monkeypatch):
    """Structural rule: with the guard's reader disabled, the export opens no Set B solution, no
    mock-test solution, rubric or data file."""
    opened: list[str] = []
    real = Path.read_text

    def spy(self, *args, **kwargs):
        opened.append(Path(self).as_posix())
        return real(self, *args, **kwargs)

    monkeypatch.setattr(AioSiteExporter, "_hide_sources", lambda self: None)
    monkeypatch.setattr(Path, "read_text", spy)
    AioSiteExporter(repo, BOOK).export()
    solutions = [path for path in opened if path.endswith("_solution.ipynb")]
    assert {Path(p).name for p in solutions} == {
        "p01_solution.ipynb", "p02_solution.ipynb", "p05_solution.ipynb", "p06_solution.ipynb"}
    assert not [p for p in opened if "/solutions/" in p or p.endswith("rubric.md") or "/data/" in p]
    assert not [p for p in opened if p.endswith(("p03_solution.ipynb", "p04_solution.ipynb"))]


def test_selected_solution_asserts_the_gate(repo):
    exporter = AioSiteExporter(repo, BOOK)
    row = next(r for r in exporter.publisher.practices("F1-alpha") if r["id"] == "F1-p03")
    with pytest.raises(AssertionError, match="selected"):
        exporter._selected_solution(row, "F1-alpha")


# --- the leak guard: negative fault injection, one per route (H.3) ---------------------------------


def _inject(monkeypatch, method: str, change) -> None:
    real = getattr(AioSiteExporter, method)

    def patched(self, *args, **kwargs):
        result = real(self, *args, **kwargs)
        change(self, result, *args)
        return result

    monkeypatch.setattr(AioSiteExporter, method, patched)


def _item(result, label):
    return result if result.get("label") == label else None


def _leaks(repo, tmp_path) -> list[str]:
    with pytest.raises(ExportError) as error:
        export(repo, tmp_path)
    leaks = [f for f in error.value.findings if ": leak: " in f or "never ships" in f]
    assert leaks, error.value.findings
    return leaks


def test_leak_set_b_code_into_a_statement(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["label"] == "F1-p02":
            item["statement_md"] += "\n\n```python\n" + HIDDEN_CODE + "\n```"
    _inject(monkeypatch, "practice_item", change)
    assert any("p03_solution.ipynb" in f for f in _leaks(repo, tmp_path))


def test_leak_set_b_prose_into_an_item(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["label"] == "F1-p04":
            item["check"]["requirements"].append(HIDDEN_PROSE)
    _inject(monkeypatch, "practice_item", change)
    assert any("p03_solution.ipynb" in f for f in _leaks(repo, tmp_path))


def test_leak_set_b_answer_assignment(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["label"] == "F1-p03":
            item["starter"] = "x = 1\n" + HIDDEN_ASSIGN + "\n"
    _inject(monkeypatch, "practice_item", change)
    assert any("p03_solution.ipynb" in f and HIDDEN_ASSIGN in f for f in _leaks(repo, tmp_path))


def test_leak_rubric_line_into_the_mock_intro(repo, tmp_path, monkeypatch):
    def change(_self, result, *_args):
        result[1]["intro"][0]["md"] += "\n\n" + RUBRIC_LINE
    _inject(monkeypatch, "mocktest_entry", change)
    assert any("rubric.md" in f for f in _leaks(repo, tmp_path))


def test_leak_marker_line_into_a_theory_statement(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["key"].endswith("/p01/theory"):
            item["statement_md"] += "\n\n" + MARKER_LINE
    _inject(monkeypatch, "_mock_item", change)
    assert any("answers.md" in f for f in _leaks(repo, tmp_path))


def test_leak_numeric_answer_key_into_its_item(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["key"].endswith("/p01/theory"):
            item["statement_md"] += f"\n\nThe value is {NUMERIC_KEY}."
    _inject(monkeypatch, "_mock_item", change)
    assert any("answer_key r1-001-p01-2" in f for f in _leaks(repo, tmp_path))


def test_leak_answer_key_json_key(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["key"].endswith("/p01/theory"):
            item["answer_key"] = "C"
    _inject(monkeypatch, "_mock_item", change)
    with pytest.raises(ExportError):  # the schema refuses the unknown field first
        export(repo, tmp_path)
    exporter = AioSiteExporter(repo, BOOK)
    made = exporter.export()
    document = made.documents["entries/r1-001.json"]
    document["items"][0]["answer_key"] = "C"
    with pytest.raises(AioExportError, match="JSON key 'answer_key' never ships"):
        made.guard.check({"entries/r1-001.json": json.dumps(document).encode()})


def test_leak_set_b_answer_md_as_if_selected(repo, tmp_path, monkeypatch):
    from tools.aio.publish import Chapter

    def change(self, item, unit, row, _number):
        if item["label"] == "F1-p02":
            solution = repo / "aio-ml" / "units" / "01-F1-alpha" / "practice" / "p03_solution.ipynb"
            chapter = Chapter(file="x.qmd", kind="answers", title="")
            self.publisher._solution_emitter(solution, unit, level=3)(chapter)
            item["answer_md"] = chapter.text()
    _inject(monkeypatch, "practice_item", lambda self, item, entry_id, unit, row, number:
            change(self, item, unit, row, number))
    assert any("p03_solution.ipynb" in f for f in _leaks(repo, tmp_path))


def test_leak_mock_solution_code(repo, tmp_path, monkeypatch):
    def change(_self, item, *_args):
        if item["key"].endswith("/p02/mp2-0"):
            item["starter"] = MOCK_HIDDEN_CODE + "\n"
    _inject(monkeypatch, "_mock_item", change)
    assert any("p02_solution.ipynb" in f for f in _leaks(repo, tmp_path))


def test_leak_solution_text_through_a_lesson_output(repo, tmp_path, monkeypatch):
    """sol content review: an export-time output is scanned, never added to the exempt corpus."""
    def fresh(repo_root, book, path):
        return [[{"output_type": "stream", "name": "stdout", "text": HIDDEN_PROSE + "\n"}]
                for cell in json.loads(Path(path).read_text())["cells"] if cell["cell_type"] == "code"]

    monkeypatch.setattr(site_outputs, "notebook_outputs", fresh)
    session = repo / "aio-ml" / "units" / "01-F1-alpha" / "lessons" / "01-first.ipynb"
    data = json.loads(session.read_text())
    data["cells"][4]["outputs"] = []
    session.write_text(json.dumps(data))
    assert any("p03_solution.ipynb" in f and "01-first" not in f.split(" carries")[1]
               for f in _leaks(repo, tmp_path))


def test_leak_through_text_the_statement_drops(repo, tmp_path, monkeypatch):
    """sol content review, round 2: the exemption corpus is the rendered statement, so hidden text
    in a dropped metadata paragraph is not exempt when it ships elsewhere (here, a lesson output)."""
    statement = repo / "aio-ml" / "units" / "01-F1-alpha" / "practice" / "p02.ipynb"
    data = json.loads(statement.read_text())
    source = data["cells"][0]["source"]
    text = "".join(source) if isinstance(source, list) else source
    data["cells"][0]["source"] = text + "\n\n**Concepts:** " + HIDDEN_PROSE
    statement.write_text(json.dumps(data))

    def fresh(repo_root, book, path):
        return [[{"output_type": "stream", "name": "stdout", "text": HIDDEN_PROSE + "\n"}]
                for cell in json.loads(Path(path).read_text())["cells"] if cell["cell_type"] == "code"]

    monkeypatch.setattr(site_outputs, "notebook_outputs", fresh)
    session = repo / "aio-ml" / "units" / "01-F1-alpha" / "lessons" / "01-first.ipynb"
    lesson = json.loads(session.read_text())
    lesson["cells"][4]["outputs"] = []
    session.write_text(json.dumps(lesson))
    assert any("p03_solution.ipynb" in f for f in _leaks(repo, tmp_path))

def test_leak_into_a_parsed_glossary_record(repo, tmp_path, monkeypatch):
    """sol content review, round 3: the glossary corpus is its own parse of the source, so hidden
    text added to the shipped records after parsing is caught, not exempted."""
    real_cards = site_export.concept_cards

    def cards(registry, glossary, **kwargs):
        glossary[0]["definition_md"] += " " + HIDDEN_PROSE
        return real_cards(registry, glossary, **kwargs)

    monkeypatch.setattr(site_export, "concept_cards", cards)
    assert any("p03_solution.ipynb" in f and "book.json" in f for f in _leaks(repo, tmp_path))

def test_a_mock_item_never_carries_an_answer_check(repo, tmp_path, monkeypatch):
    """sol content review: the schema refuses an `answer` check (a reversible hash) on a mock item."""
    def change(_self, item, *_args):
        if item["key"].endswith("/p01/theory"):
            item["check"] = {"kind": "answer", "hash": answer_hash(item["key"], "C", case="insensitive"),
                             "answer_format": dict(site_export.MC_FORMAT), "turtle": False,
                             "confirmed": False}
    _inject(monkeypatch, "_mock_item", change)
    with pytest.raises(ExportError) as error:
        export(repo, tmp_path)
    assert any("r1-001" in f for f in error.value.findings), error.value.findings

# --- the leak guard: positives -----------------------------------------------------------------------


def test_shared_seed_cell_is_not_a_signature(repo, tmp_path):
    exporter = AioSiteExporter(repo, BOOK)
    made = exporter.export()
    signatures = [signature for _where, signature in made.guard.signatures()]
    assert " ".join(SEED_CELL.split()) not in signatures
    assert " ".join(HIDDEN_CODE.split()) in signatures
    export(repo, tmp_path)  # the Set A answer_md ships the seed cell without failing


def test_numeric_key_inside_hashes_and_keys_is_not_a_leak():
    guard = LeakGuard("aio-ml")
    guard.hide("manifest answer_key", NUMERIC_KEY)
    document = {"schema_version": "3.0.0", "items": [{
        "key": f"aio-ml/r1-001/p01/{NUMERIC_KEY}abc", "statement_md": f"See x{NUMERIC_KEY}9 and 3.{NUMERIC_KEY}.",
        "check": {"kind": "answer", "hash": "sha256:" + (NUMERIC_KEY * 13)[:64]}}]}
    book = {"release": {"content_hash": "sha256:" + ("0" + NUMERIC_KEY) * 10 + "0000"}}
    guard.check({"entries/x.json": json.dumps(document).encode(),
                 "book.json": json.dumps(book).encode()})
    document["items"][0]["statement_md"] = f"The answer is {NUMERIC_KEY}."
    with pytest.raises(AioExportError, match="leak"):
        guard.check({"entries/x.json": json.dumps(document).encode()})


def test_title_fields_are_not_scanned():
    guard = LeakGuard("aio-ml")
    guard.hide("rubric", RUBRIC_LINE)
    guard.check({"entries/x.json": json.dumps({"items": [{"title": RUBRIC_LINE}]}).encode()})


# --- MC keys, requirement routes, glossary ---------------------------------------------------------


@pytest.mark.parametrize(("sources", "expected"), [
    (['answer_p03 = "C"'], "C"),
    (['ANSWER = "A"', 'ANSWER = "D"'], "D"),
    (['answer = "E"'], "E"),
    (['answer_p01a = "B"', 'answer_p01b = "free text"'], "B"),
    (["answer_p02 = choices[1]", 'assert answer_p02 == "B"'], "B"),
    (['assert valid == ["B"] and ANSWER == "B"'], "B"),
    (["answer_p04 = 7", "assert answer_p04 == 7"], None),
    (['other = "C"', 'assert other == "C"'], None),
    (['answer_p05 = "F"'], None),
    (["%matplotlib inline", 'answer_p06 = "A"'], "A"),
])
def test_mc_key(sources, expected):
    assert mc_key(sources) == expected


def test_requirement_routes():
    assert requirements(["**(a)** Show it. More.", "**Claim 1.** It holds."], "B") == (
        1, ["(a) Show it.", "Claim 1. It holds."])
    assert requirements(["**Banned (zero points).** No loops.", "Your proof must:",
                         "1. compute x;\n2. compare\n   with y."], "B") == (
        2, ["compute x;", "compare with y."])
    assert requirements(["**Type:** proof", "Plain prose."], "A") == (
        3, ["I worked the problem and wrote down my answer"])
    assert requirements([], "C")[0] == 3
    metadata = "**Program layer:** Round 2 extension  \n**Compute:** `compute.policy: cpu`"
    assert requirements([metadata], "B") == (3, ["I worked the problem and can justify each step"])
    assert requirements(["**Program.** Write it.", "**Compute the mean.** Print it."], "B") == (
        1, ["Program. Write it.", "Compute the mean. Print it."])


def test_resolve_label():
    folders = ["06-C1-ml", "16-C10-cnn", "B2-019-attention", "B2-020-language"]
    assert resolve_label("C1", folders) == "06-C1-ml"
    assert resolve_label("C10", folders) == "16-C10-cnn"
    assert resolve_label("B2-019", folders) == "B2-019-attention"
    assert resolve_label("C2", folders) is None


@pytest.mark.parametrize("book", ["aio-ml", "aio-dl"])
def test_real_glossaries_resolve(book):
    root = load_book_catalog(ROOT).by_id(book).root
    folders = [p.name for p in sorted((root / "units").iterdir()) if (p / "manifest.yaml").is_file()]
    text = (root / "back-matter" / "glossary.md").read_text(encoding="utf-8")
    records = parse_glossary(text, folders, book)
    assert len(records) == text.count("<!-- concept:")
    assert all(len(record["entries"]) == 1 and record["units"] == [] for record in records)


def test_glossary_failures():
    folders = ["01-F1-alpha"]
    with pytest.raises(AioExportError, match="unresolved unit label 'F9'"):
        parse_glossary("**X** — Def. *(F9)*\n<!-- concept: x -->\n", folders, BOOK)
    with pytest.raises(AioExportError, match="no `<!-- concept: id -->` comment"):
        parse_glossary("**X** — Def. *(F1)*\n\n", folders, BOOK)


# --- the real books (H.1, H.3) ---------------------------------------------------------------------


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    patch = pytest.MonkeyPatch()
    patch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    real_flag = bundle.book_flag
    patch.setattr(bundle, "book_flag",
                  lambda root, book, flag: True if flag == "site" else real_flag(root, book, flag))
    made = {}
    try:
        for book in ("aio-ml", "aio-dl"):
            out = tmp_path_factory.mktemp(f"site-{book}") / "bundle"
            made[book] = (export_book(ROOT, book, out), out)
    finally:
        patch.undo()
    return made


def _entries(out: Path) -> list[dict]:
    book = load(out, "book.json")
    return [load(out, record["file"]) for record in book["entries"]]


def test_real_requirement_routes(real):
    assert real["aio-ml"][0].report["routes"] == {"1": 175, "2": 4, "3": 218, "4": 0}
    # aio-dl's 118/0/0 in plan D.4 counted the `**Program layer:**` metadata as a prompt; metadata
    # never yields a requirement (coordinator decision, a recorded plan deviation). Its prompts are
    # under `## Task` (route 4, plan aio-005 Phase D); a multiple-choice one stays generic.
    assert real["aio-dl"][0].report["routes"] == {"1": 2, "2": 0, "3": 11, "4": 105}


def test_real_mc_answer_checks(real):
    fallbacks = sorted(real["aio-ml"][0].report["mc_self_check"]
                       + real["aio-dl"][0].report["mc_self_check"])
    assert fallbacks == ["B2-020-p02", "B2-021-p01", "B2-021-p04"]
    total = 0
    for book in ("aio-ml", "aio-dl"):
        for entry in _entries(real[book][1]):
            for item in entry["items"]:
                if item["kind"] == "practice" and item["set"] == "A" and item["type"] in site_export.MC_TYPES:
                    total += 1
                    expected = "self-check" if item["label"] in fallbacks else "answer"
                    assert item["check"]["kind"] == expected, item["label"]
                elif item["check"]["kind"] == "answer":  # and a Try-it that is a short answer
                    assert item["kind"] == "try-it", f"{item['label']}: only Set A MC items are auto-checked"
    assert total == 70


def test_real_mock_tests(real):
    r1 = load(real["aio-ml"][1], "entries/r1-001.json")
    assert len(r1["items"]) == 9 and sum(item["points"] for item in r1["items"]) == 300
    assert r1["mocktest"]["days"] == [{"day": 1, "duration_minutes": 180}]
    r2 = load(real["aio-dl"][1], "entries/r2-001.json")
    assert [d["day"] for d in r2["mocktest"]["days"]] == [1, 2]
    assert {item["day"] for item in r2["items"]} == {1, 2}
    assert sum(item["points"] for item in r2["items"]) == 300


def test_real_mock_checklists_follow_the_statements(real):
    """fable content review: `Part <problem>.<n>` per sub-part, one line for a single-row problem."""
    for book, test in (("aio-ml", "r1-001"), ("aio-dl", "r2-001")):
        for item in load(real[book][1], f"entries/{test}.json")["items"]:
            number = item["number"]
            for line in item["check"]["requirements"]:
                assert (re.fullmatch(rf"Part {number}\.\d+", line)
                        or line == f"I worked Problem {number} and can justify each step"), line

def test_real_answer_visibility(real):
    for book in ("aio-ml", "aio-dl"):
        for entry in _entries(real[book][1]):
            for item in entry["items"]:
                if item["kind"] in ("mocktest", "try-it") or item["set"] in ("B", "C"):
                    assert item["answer_visibility"] == "none" and "answer_md" not in item, item["key"]
                    if item["kind"] != "try-it":
                        assert item["check"]["kind"] in (
                            ("self-check",) if item["kind"] == "mocktest" else ("self-check", "program-cases"))
                else:
                    assert item["answer_visibility"] == "after-attempt" and item["answer_md"]


def test_real_files_come_only_from_outputs_and_the_shipping_inventory(real):
    from tools.aio.site_runnable import shipping_inventory

    for book in ("aio-ml", "aio-dl"):
        files = sorted(p.relative_to(real[book][1]).as_posix()
                       for p in (real[book][1] / "files").rglob("*") if p.is_file()) \
            if (real[book][1] / "files").is_dir() else []
        ships = {f"files/{name.removeprefix('units/')}" for name in shipping_inventory(ROOT / book)}
        data = {f for f in files if not re.fullmatch(r"files/[^/]+/_outputs/[0-9a-f]{64}\.png", f)}
        assert data <= ships
        assert bool(data) == (ROOT / "runner" / "packages.json").is_file()  # py4aio runs no page


def test_real_bundles_ship_no_notebook_links_or_provenance_lines(real):
    """fable content review: `.ipynb` links are rewritten to entry URLs (or their text), and aio-dl's
    `**Concepts:**` / `**Program layer:**` provenance paragraphs never reach a statement."""
    ids = {book: {record["id"] for record in load(real[book][1], "book.json")["entries"]}
           for book in ("aio-ml", "aio-dl")}
    targets = set()
    for book in ("aio-ml", "aio-dl"):
        for entry in _entries(real[book][1]):
            text = json.dumps(entry, ensure_ascii=False)
            assert not re.search(r"\]\([^()\s]*\.ipynb\)", text), entry["entry"]["id"]
            targets |= set(re.findall(r"\]\(/(aio-ml|aio-dl)/([^/()]+)/(?:review/|practice/|#part-\d+)?\)", text))
            assert not re.search(r"\]\(\.", text), entry["entry"]["id"]
            for part in (entry["lesson"] or {}).get("parts", []):
                for block in part["blocks"]:
                    assert "**Program layer:**" not in block.get("md", ""), block["key"]
            for item in entry["items"]:
                assert not re.search(r"^\*\*(?:Concepts|Program layer|Set|Type):\*\*",
                                     item["statement_md"], re.MULTILINE) or item["kind"] == "mocktest", \
                    item["key"]
    assert targets and all(folder in ids[book] for book, folder in targets), targets


def test_clean_rewrites_notebook_links():
    md = ("see [aio-ml:F1](../../../../aio-ml/units/01-F1-scientific-python/lesson.ipynb) and "
          "[B2-019](../../B2-019-attention-transformers/lesson.ipynb), [web](https://x.org/a.ipynb)")
    assert site_export._clean(md) == ("see [aio-ml:F1](/aio-ml/01-F1-scientific-python/) and "
                                      "B2-019, [web](https://x.org/a.ipynb)")

def test_real_mock_items_carry_no_own_answer_keys(real):
    import yaml

    for book, test in (("aio-ml", "r1-001"), ("aio-dl", "r2-001")):
        root = load_book_catalog(ROOT).by_id(book).root / "mocktests" / test
        manifest = yaml.safe_load((root / "manifest.yaml").read_text())
        keys = {str(row["answer_key"]) for row in manifest["problems"]
                if len(str(row.get("answer_key", ""))) >= 3}
        # A key the test's own statements print (a value such as `100` in the problem text) is not
        # hidden: only hidden-only keys count (D.10's corpus rule).
        shipped = "\n".join(path.read_text(encoding="utf-8") for path in [
            root / "test.md", *sorted((root / "theory").glob("*.md")),
            *sorted((root / "problems").glob("*.ipynb"))])
        keys = {key for key in keys if not re.search(rf"(?<![\w.]){re.escape(key)}(?![\w])", shipped)}
        entry = load(real[book][1], f"entries/{test}.json")
        for item in entry["items"]:
            text = json.dumps({k: v for k, v in item.items() if k not in ("key", "check")},
                              ensure_ascii=False)
            for key in keys:
                assert not re.search(rf"(?<![\w.]){re.escape(key)}(?![\w])", text), (item["key"], key)
            assert "answer_key" not in text and "answer_tolerance" not in text


def test_real_guard_has_signatures_and_passes(real, monkeypatch):
    # The guard ran before the write (export_book raised nothing); it was not vacuous.
    monkeypatch.setattr(site_outputs, "notebook_outputs", empty_outputs)
    for book in ("aio-ml", "aio-dl"):
        exporter = AioSiteExporter(ROOT, book)
        made = exporter.export()
        assert len(made.guard.signatures()) > 1000
        mock_sources = [where for where, _sig in made.guard.signatures()
                        if "mocktests/" in where]
        assert mock_sources


def test_real_ledgers_match(real):
    for book in ("aio-ml", "aio-dl"):
        ledger = ROOT / "site" / "ids" / f"{book}.json"
        assert json.loads(ledger.read_text()) == sorted(set(real[book][0].keys))


def test_real_entry_concepts_equal_the_manifests(real):
    """Plan site-ux-001 C.3: every real unit's entry.concepts is its manifest's lists, aio-dl's
    `aio-ml:` imports exported as they are."""
    import yaml

    qualified = 0
    for book in ("aio-ml", "aio-dl"):
        for entry in _entries(real[book][1]):
            if entry["entry"]["kind"] != "unit":
                assert "concepts" not in entry["entry"]
                continue
            units = load_book_catalog(ROOT).by_id(book).root / "units"
            manifest = yaml.safe_load((units / entry["entry"]["id"] / "manifest.yaml")
                                      .read_text(encoding="utf-8"))
            assert entry["entry"]["concepts"] == {
                "introduces": list(dict.fromkeys(manifest.get("concepts_taught") or [])),
                "practices": list(dict.fromkeys(manifest.get("concepts_used") or []))}
            qualified += sum(c.startswith("aio-ml:") for c in entry["entry"]["concepts"]["practices"])
    assert qualified > 0


# --- in-class Try-its (plan aio-007): lesson-solutions.ipynb is always a hidden source ------------------------


@pytest.mark.parametrize("hidden", ["program", "reasoning", "verify"])
def test_a_tryit_solution_in_the_bundle_is_a_leak(repo, tmp_path, hidden) -> None:
    from tryit_fixture import ANSWER, CENTRE, SPREAD, cell, tryit, write_cells

    unit = repo / "aio-ml" / "units" / "01-F1-alpha"
    path = unit / "lessons" / "01-first.ipynb"
    cells = json.loads(path.read_text(encoding="utf-8"))["cells"]
    cells[2:2] = [tryit("t-c", "centre", "Set `centred` and `width`."), cell("t-cc", "code", CENTRE["starter"]),
                  tryit("t-s", "a range", "What is the range?"), cell("t-sa", "markdown", ANSWER)]
    write_cells(path, cells)
    write_cells(unit / "lesson-solutions.ipynb", [
        cell("s0", "markdown", "# F1-alpha — Lesson solutions"),
        cell("s1", "markdown", "#### Try it: centre", tryit="t-c"), cell("s2", "code", CENTRE["solution"]),
        cell("s3", "markdown", f"#### Try it: a range\n\n{SPREAD['heading']}", tryit="t-s"),
        cell("s4", "code", SPREAD["verify"], tags=["verify"])])
    write_yaml(unit / "cases.yaml", {"cases_version": 1, "unit": "F1-alpha", "items": {}, "try-its": {
        "t-c": {**CENTRE["entry"], "concept": "alpha-idea"}, "t-s": {**SPREAD["entry"], "concept": "beta-idea"}}})
    out = export(repo, tmp_path)
    # This repository has no runner, so the program is a self-check, with the keys that it has where it runs.
    made = {item["key"]: item["check"]["kind"] for item in load(out, "entries/01-F1-alpha.json")["items"][6:]}
    assert made == {f"{BOOK}/01-F1-alpha/01-first/t-c": "self-check", f"{BOOK}/01-F1-alpha/01-first/t-s": "answer"}
    assert "SENTINELSOLUTION" not in "".join(p.read_text(encoding="utf-8") for p in out.rglob("*.json"))
    leaked = {"program": CENTRE["solution"], "verify": SPREAD["verify"],
              "reasoning": SPREAD["heading"].split("\n\n")[0]}[hidden]
    exported = site_export.export_aio(repo, BOOK)
    document = json.dumps({"entry": {"md": leaked}}).encode()  # as an exporter's bug would ship it
    with pytest.raises(site_export.AioExportError) as caught:
        exported.guard.check({"entries/x.json": document})
    assert "lesson-solutions.ipynb" in str(caught.value)
