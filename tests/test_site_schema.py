"""The bundle and progress-event JSON Schemas (design 012 D3, D11; plan 101 B)."""

import copy
import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

from tools.export import SCHEMA_VERSION

SCHEMA_DIR = Path(__file__).resolve().parents[1] / "tools" / "export" / "schema"
HASH = "sha256:" + "0" * 64
HASH2 = "sha256:" + "ab" * 32


def load(name: str) -> dict:
    return json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8"))


BUNDLE = load("bundle.schema.json")
EVENT = load("progress-event.schema.json")
EXPORT = load("progress-export.schema.json")


def validator(schema: dict, definition: str | None = None) -> Draft202012Validator:
    """A validator for the whole schema, or for one of its `$defs` (refs resolve against the root)."""
    root = Draft202012Validator(schema)
    return root if definition is None else root.evolve(schema=schema["$defs"][definition])


def errors(instance, schema=BUNDLE, definition=None) -> list[str]:
    return [error.message for error in validator(schema, definition).iter_errors(instance)]


def is_valid(instance, schema=BUNDLE, definition=None) -> bool:
    return validator(schema, definition).is_valid(instance)


# --- samples ---------------------------------------------------------------------------------


def block(key, type_, **fields):
    base = {"key": key, "type": type_, "needs_prelude": False, "prelude": [], "files": [],
            "concepts": [], "probe": None, "tags": []}
    base.update(fields)
    return base


def book_json() -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "book": {"id": "acsl", "title": "Contest Python: ACSL",
                 "subtitle": "From Elementary to Senior, one contest at a time",
                 "flags": {"acsl": True, "judge": True}},
        "release": {"tag": "unreleased", "content_hash": HASH},
        "entries": [
            {"id": "unit-01-computer-number-systems", "kind": "unit",
             "title": "Computer Number Systems", "number": 1,
             "file": "entries/unit-01-computer-number-systems.json"},
            {"id": "checkpoint-01-contest-1", "kind": "checkpoint", "title": "Contest 1",
             "number": 1, "file": "entries/checkpoint-01-contest-1.json"},
            {"id": "project-01-arcade-night", "kind": "project", "title": "Arcade Night",
             "number": None, "file": "entries/project-01-arcade-night.json"},
        ],
        "concepts": [{"id": "base-conversion", "name": "Number base conversion",
                      "category": "number-theory"}],
        "glossary": [{"term": "Hexadecimal", "definition_md": "Base 16, with digits `0`–`F`.",
                      "concept": "base-conversion", "units": [1, 3]}],
        "reference_md": "# Quick Reference\n\n| a | b |\n",
        "settings": {"lesson_heading": "^## Lesson", "acsl_divisions": ["junior", "senior"]},
        "pdfs": {edition: f"https://github.com/weiboz0/py4kids/releases/download/t/acsl-{edition}.pdf"
                 for edition in ("student-print", "student", "answer-key", "teacher")},
    }


def unit_entry() -> dict:
    key = "acsl/unit-01-computer-number-systems"
    return {
        "schema_version": SCHEMA_VERSION,
        "entry": {"id": "unit-01-computer-number-systems", "kind": "unit",
                  "title": "Computer Number Systems"},
        "lesson": {"blocks": [
            block(f"{key}/lesson/h0", "opener", md="Computers count in binary."),
            block(f"{key}/lesson/m1", "goals", md="### You will learn\n\n- bases"),
            block(f"{key}/lesson/m2", "prose", md="## Bases\n\nText."),
            block(f"{key}/lesson/m2#2", "prose", md="### More\n\nText.", tags=["slide-break"]),
            block(f"{key}/lesson/m3", "notice", md="**Notice:** hex digits."),
            block(f"{key}/lesson/c1", "code", code="x = 3", route="code", probe="standalone",
                  concepts=["base-conversion"]),
            block(f"{key}/lesson/c2", "code", code="print(x * 2)", output="6\n",
                  route="code+output", probe="prelude", needs_prelude=True,
                  prelude=[f"{key}/lesson/c1"]),
            block(f"{key}/lesson/c3", "tryit", code="n = input()", route="tryit-stdin",
                  stdin=True, sample_input="5\n"),
            block(f"{key}/lesson/c4", "error-demo", code="1/0", route="errordemo"),
            block(f"{key}/lesson/c5", "hang-demo", code="while True: pass", route="hangdemo"),
            block(f"{key}/lesson/c6", "turtle-figure", code="import turtle", route="figure",
                  figure=[{"x1": 0, "y1": 0, "x2": 100, "y2": 0, "color": "black", "width": 1}]),
            block(f"{key}/lesson/c7", "program", code="print(open('d.txt').read())",
                  route="program", files=["files/unit-01-computer-number-systems/d.txt"],
                  probe="mismatch"),
            block(f"{key}/lesson/a1#asset:hex.py", "program", code="print(hex(255))"),
            block(f"{key}/lesson/m9", "recap", md="### Recap\n\n- done"),
        ]},
        "intro": [block(f"{key}/exercises/p1", "prose", md="Work through these.")],
        "items": [
            {
                "key": f"{key}/exercises/e1", "kind": "unit", "number": 1, "label": "Exercise 1",
                "title": "Binary to decimal", "division": ["junior"], "stretch": False,
                "concepts": ["base-conversion"], "statement_md": "Convert `1011`.", "starter": "",
                "files": [], "check": {"kind": "answer", "hash": HASH,
                                       "answer_format": {"case": "sensitive", "hint": "a number"},
                                       "turtle": False, "confirmed": True},
                "answer_visibility": "after-attempt", "answer_md": "**Answer:** 11",
                "before": [],
            },
            {
                "key": f"{key}/exercises/e2", "kind": "unit", "number": 2, "label": "Exercise 2",
                "title": "Hex", "division": [], "stretch": False, "concepts": [],
                "statement_md": "Convert `FF`.", "starter": "# your code\n",
                "files": [], "check": {"kind": "answer", "hash": HASH2,
                                       "answer_format": {"case": "insensitive", "hint": "a number"},
                                       "turtle": False, "confirmed": False},
                "answer_visibility": "none",
                "before": [block(f"{key}/exercises/n1", "notice", md="**Notice:** a hint.")],
            },
            {
                "key": f"{key}/exercises/n2#2", "kind": "challenge", "number": None,
                "label": "Challenge 1", "title": "Draw", "division": [], "stretch": True,
                "concepts": [], "statement_md": "Draw a square.", "starter": "import turtle",
                "files": [], "check": {"kind": "self-check", "requirements": ["a square"],
                                       "turtle": True, "confirmed": False},
                "answer_visibility": "none",
                "before": [block(f"{key}/exercises/n2", "prose", md="## Challenge"),
                           block(f"{key}/exercises/s1", "starter", code="import turtle")],
            },
        ],
        "outro": [block(f"{key}/exercises/z1", "prose", md="Make it yours."),
                  block(f"{key}/exercises/z2", "goals", md="- [ ] it runs")],
        "cards": [
            {"key": f"{key}/lesson/c2#predict", "kind": "predict", "block": f"{key}/lesson/c2",
             "mode": "typed", "prelude": [f"{key}/lesson/c1"]},
            {"key": "acsl/back-matter/glossary/base-conversion", "kind": "concept",
             "concept": "base-conversion", "term": "Hexadecimal",
             "definition_md": "Base 16.", "mode": "choice",
             "distractors": ["Binary", "Octal", "Decimal"]},
            {"key": "acsl/back-matter/glossary/bfs", "kind": "concept", "concept": "bfs",
             "term": "Breadth-first search", "definition_md": "Level by level.",
             "mode": "flip", "distractors": []},
        ],
        "files": ["files/unit-01-computer-number-systems/d.txt"],
    }


def check(kind: str) -> dict:
    fmt = {"case": "sensitive", "hint": "one line"}
    base = {"turtle": False, "confirmed": False}
    data = {
        "fixtures": {"cases": [
            {"n": 1, "in_file": "files/unit-03-x/fixtures/ex1/1.in",
             "out_file": "files/unit-03-x/fixtures/ex1/1.out", "sample": True},
            {"n": 2, "in_file": "files/unit-03-x/fixtures/ex1/2.in",
             "out_file": "files/unit-03-x/fixtures/ex1/2.out", "sample": False}],
            "match": "token", "over_budget": [3], "cpu_ms": 200},
        "answer": {"hash": HASH, "answer_format": fmt},
        "asserts": {"source": "assert double(3) == 6", "functions": ["double"]},
        "expected-output": {"hash": HASH, "answer_format": fmt},
        "predict": {"hash": HASH, "answer_format": fmt, "program": "print(1 + 1)"},
        "self-check": {"requirements": ["it draws a square", "it uses a loop"]},
    }[kind]
    return {"kind": kind, **data, **base}


def item_with(check_data: dict, **fields) -> dict:
    item = copy.deepcopy(unit_entry()["items"][1])
    item["check"] = check_data
    item.update(fields)
    return item


# --- tests -----------------------------------------------------------------------------------


def test_schemas_are_valid_2020_12():
    Draft202012Validator.check_schema(BUNDLE)
    Draft202012Validator.check_schema(EVENT)
    assert BUNDLE["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert EVENT["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert BUNDLE["$id"] == f"py4kids/bundle/{SCHEMA_VERSION}"
    assert SCHEMA_VERSION == "3.1.0"


def _objects(node):
    if isinstance(node, dict):
        if node.get("type") == "object" or "properties" in node:
            yield node
        for value in node.values():
            yield from _objects(value)
    elif isinstance(node, list):
        for value in node:
            yield from _objects(value)


@pytest.mark.parametrize("schema", [BUNDLE, EVENT, EXPORT], ids=["bundle", "progress-event", "progress-export"])
def test_additional_properties_false_throughout(schema):
    objects = list(_objects(schema))
    assert objects
    for node in objects:
        if node.get("type") == "object" and "properties" in node:
            assert node.get("additionalProperties") is False, node
        elif node.get("type") == "object":  # a map (pdfs) constrains its keys and values
            assert "propertyNames" in node or node.get("additionalProperties") is False, node


def test_book_json_validates():
    assert errors(book_json()) == []
    assert errors(book_json(), definition="book_file") == []
    unreleased = book_json()
    unreleased["pdfs"] = None
    del unreleased["settings"]["acsl_divisions"]
    assert errors(unreleased, definition="book_file") == []


def test_book_json_rejects_unknown_and_missing_fields():
    extra = book_json()
    extra["book"]["owner"] = "x"
    assert not is_valid(extra, definition="book_file")
    missing = book_json()
    del missing["reference_md"]
    assert not is_valid(missing, definition="book_file")
    bad_edition = book_json()
    bad_edition["pdfs"]["deluxe"] = "https://example.com/x.pdf"
    assert not is_valid(bad_edition, definition="book_file")
    bad_version = book_json()
    bad_version["schema_version"] = "0.9.0"
    assert not is_valid(bad_version, definition="book_file")


def test_entry_with_intro_outro_and_before_validates():
    entry = unit_entry()
    assert errors(entry) == []
    assert errors(entry, definition="entry_file") == []
    assert entry["intro"] and entry["outro"] and entry["items"][1]["before"]


def test_checkpoint_entry_without_lesson_validates():
    entry = unit_entry()
    entry["entry"]["kind"] = "checkpoint"
    entry["lesson"] = None
    for item in entry["items"]:
        item["kind"] = "checkpoint"
        item["answer_visibility"] = "none"
        item.pop("answer_md", None)
    assert errors(entry, definition="entry_file") == []


@pytest.mark.parametrize("kind", ["code", "tryit", "error-demo", "program", "opener"])
def test_intro_outro_before_blocks_are_restricted(kind):
    entry = unit_entry()
    entry["intro"].append(block("acsl/unit-01-computer-number-systems/exercises/q",
                                kind, code="x", md="x"))
    assert not is_valid(entry, definition="entry_file")


def test_block_shape():
    good = block("b/unit-01-x/lesson/c1", "code", code="x = 1")
    assert is_valid(good, definition="block")
    assert not is_valid({**good, "type": "video"}, definition="block")
    assert not is_valid({**good, "extra": 1}, definition="block")
    assert not is_valid({**good, "probe": "timeout"}, definition="block")  # FAIL, never data
    assert not is_valid({**good, "probe": "error"}, definition="block")
    assert not is_valid(block("b/unit-01-x/lesson/c1", "code"), definition="block")  # no code
    assert not is_valid(block("b/unit-01-x/lesson/m1", "prose"), definition="block")  # no md
    assert not is_valid(block("b/unit-01-x/lesson/c6", "turtle-figure", code="t"),
                        definition="block")  # no figure
    tagless = dict(good)
    del tagless["tags"]
    assert not is_valid(tagless, definition="block")
    assert not is_valid({**good, "key": "not a key"}, definition="block")


@pytest.mark.parametrize(
    "kind", ["fixtures", "answer", "asserts", "expected-output", "predict", "self-check"]
)
def test_every_check_kind_validates(kind):
    assert errors(item_with(check(kind)), definition="item") == []
    assert errors(check(kind), definition="check") == []


def test_check_rejects_mixed_or_unknown_kinds():
    mixed = {**check("answer"), "requirements": ["x"]}
    assert not is_valid(mixed, definition="check")
    assert not is_valid({**check("answer"), "kind": "bogus"}, definition="check")
    no_flags = check("answer")
    del no_flags["confirmed"]
    assert not is_valid(no_flags, definition="check")
    assert not is_valid({**check("answer"), "hash": "md5:abc"}, definition="check")
    empty = {**check("self-check"), "requirements": []}
    assert not is_valid(empty, definition="check")


def test_fixtures_ship_paths_not_text():
    inline = check("fixtures")
    inline["cases"][0]["input"] = "3\n1 2 3\n"
    assert not is_valid(inline, definition="check")
    outside = check("fixtures")
    outside["cases"][0]["in_file"] = "assets/ex1/1.in"
    assert not is_valid(outside, definition="check")
    bad_match = {**check("fixtures"), "match": "exact"}
    assert not is_valid(bad_match, definition="check")


def test_answer_md_tied_to_after_attempt():
    hidden = item_with(check("answer"))
    assert is_valid(hidden, definition="item")
    assert not is_valid({**hidden, "answer_md": "**Answer:** 255"}, definition="item")
    odd = unit_entry()["items"][0]
    assert is_valid(odd, definition="item")
    no_answer = dict(odd)
    del no_answer["answer_md"]
    assert not is_valid(no_answer, definition="item")
    # after-attempt is for odd unit exercises only
    assert not is_valid({**odd, "number": 2}, definition="item")
    assert not is_valid({**odd, "kind": "checkpoint"}, definition="item")
    assert not is_valid({**odd, "kind": "challenge", "number": None}, definition="item")
    assert not is_valid({**odd, "answer_visibility": "always"}, definition="item")


def test_cards():
    cards = unit_entry()["cards"]
    for card in cards:
        assert errors(card, definition="card") == []
    predict, choice, flip = cards
    assert not is_valid({**predict, "mode": "choice"}, definition="card")
    assert not is_valid({**predict, "key": predict["block"]}, definition="card")  # needs #predict
    assert not is_valid({**choice, "distractors": ["a", "b", "c", "d"]}, definition="card")
    assert not is_valid({**choice, "distractors": []}, definition="card")  # choice needs one
    assert is_valid({**choice, "distractors": ["Binary"]}, definition="card")
    assert not is_valid({**flip, "distractors": ["x"]}, definition="card")
    assert not is_valid({**choice, "mode": "typed"}, definition="card")
    assert not is_valid({**choice, "key": "acsl/unit-01-x/lesson/c1"}, definition="card")


# --- progress events (D11) -------------------------------------------------------------------

EVENT_KINDS = ["lesson-run", "slide", "card", "exercise", "checkpoint", "project", "self-check"]


def event(kind: str, **fields) -> dict:
    base = {
        "schema": "py4kids/progress-event/1.0.0",
        "event_id": "6f1c2a9e-3b4d-4c5e-8f60-123456789abc",
        "book": "acsl",
        "item_key": "acsl/unit-01-computer-number-systems/exercises/e1",
        "kind": kind,
        "result": "pass",
        "detail": {},
        "duration_ms": 1200,
        "timestamp": "2026-10-05T12:00:00Z",
        "content_hash": HASH,
    }
    base.update(fields)
    return base


SAMPLE_DETAIL = {
    "lesson-run": ({"result": "done"}, {}),
    "slide": ({"result": "seen"}, {}),
    "card": ({"result": "pass"}, {"self_grade": "got-it", "box": 2}),
    "exercise": ({"result": "fail"}, {"cases": [{"n": 1, "pass": True}, {"n": 2, "pass": False}]}),
    "checkpoint": ({"result": "pass"}, {"cases": [{"n": 1, "pass": True}]}),
    "project": ({"result": "partial"}, {"checklist": [True, False]}),
    "self-check": ({"result": "done"}, {"checklist": [True, True], "self_grade": "not-yet"}),
}


@pytest.mark.parametrize("kind", EVENT_KINDS)
def test_progress_event_per_kind(kind):
    fields, detail = SAMPLE_DETAIL[kind]
    assert errors(event(kind, detail=detail, **fields), schema=EVENT) == []


def test_progress_event_fields_exactly_d11():
    assert set(EVENT["properties"]) == {"schema", "event_id", "book", "item_key", "kind",
                                        "result", "detail", "duration_ms", "timestamp",
                                        "content_hash", "revision"}
    # 1.1.0 (plan cases-001) adds only the optional `revision`.
    assert set(EVENT["required"]) == set(EVENT["properties"]) - {"revision"}
    assert EVENT["properties"]["kind"]["enum"] == EVENT_KINDS


REVISION = "sha256:" + "d" * 64


def test_progress_event_1_1_0_revision():
    """design 015 D6 / plan cases-001 D.2: 1.1.0 adds an optional check revision; 1.0.0 stays valid."""
    assert EVENT["$id"] == "py4kids/progress-event/1.1.0"
    assert EVENT["properties"]["schema"]["enum"] == ["py4kids/progress-event/1.0.0",
                                                     "py4kids/progress-event/1.1.0"]
    new = event("exercise", schema="py4kids/progress-event/1.1.0")
    assert errors(new, schema=EVENT) == []
    assert errors({**new, "revision": REVISION}, schema=EVENT) == []
    assert errors(event("exercise"), schema=EVENT) == []  # a legacy 1.0.0 event
    assert not is_valid(event("exercise", revision=REVISION), schema=EVENT)  # 1.0.0 never has one
    assert not is_valid({**new, "revision": "v1"}, schema=EVENT)
    assert not is_valid(event("exercise", schema="py4kids/progress-event/1.2.0"), schema=EVENT)


def test_progress_event_carries_no_code_or_text():
    assert not is_valid(event("exercise", code="print(1)"), schema=EVENT)
    assert not is_valid(event("exercise", detail={"text": "my answer is 5"}), schema=EVENT)
    assert not is_valid(event("exercise", detail={"answer": "5"}), schema=EVENT)
    assert not is_valid(event("exercise", detail={"cases": [{"n": 1, "pass": True,
                                                             "stdout": "5"}]}), schema=EVENT)
    assert not is_valid(event("card", detail={"self_grade": "maybe"}), schema=EVENT)
    assert not is_valid(event("card", detail={"box": "2"}), schema=EVENT)
    assert not is_valid(event("project", detail={"checklist": ["done"]}), schema=EVENT)
    assert not is_valid(event("bogus"), schema=EVENT)
    missing = event("slide")
    del missing["event_id"]
    assert not is_valid(missing, schema=EVENT)


def test_answer_format_aliases_and_whitespace():
    """plan 102 Phase 0: `aliases` ({typed: canonical} strings) and `whitespace` are optional."""
    fmt = {"case": "sensitive", "hint": "a prefix expression", "aliases": {"^": "↑"},
           "whitespace": "exact"}
    assert errors(fmt, definition="answer_format") == []
    assert errors({"case": "sensitive", "hint": "x", "whitespace": "collapse"},
                  definition="answer_format") == []
    for bad in ({"whitespace": "loose"}, {"aliases": {"^": 1}}, {"aliases": {"": "↑"}},
                {"aliases": {}}, {"aliases": ["^"]}, {"other": 1}):
        assert not is_valid({"case": "sensitive", "hint": "x", **bad}, definition="answer_format"), bad


@pytest.mark.parametrize("kind", ["fixtures", "answer", "asserts", "expected-output", "predict"])
def test_also_check_on_an_item(kind):
    """plan 102 Phase 0: an optional self-check list beside an automatic check."""
    assert errors(item_with(check(kind), also_check=["uses `+`"]), definition="item") == []
    assert not is_valid(item_with(check(kind), also_check=[]), definition="item")
    assert not is_valid(item_with(check(kind), also_check=[""]), definition="item")


def test_also_check_never_beside_a_self_check():
    assert not is_valid(item_with(check("self-check"), also_check=["x"]), definition="item")


# --- the progress export file (plan 105 Phase C) ----------------------------------------------


def export_errors(instance) -> list[str]:
    """Validate against the export schema, its event `$ref` resolved to the event schema."""
    registry = Registry().with_resource(EVENT["$id"], Resource.from_contents(EVENT))
    return [e.message for e in Draft202012Validator(EXPORT, registry=registry).iter_errors(instance)]


def export_file(**fields) -> dict:
    base = {
        "schema": "py4kids/progress-export/1.0.0",
        "exported_at": "2026-10-08T09:00:00.000Z",
        "events": [event("card", detail={"box": 2})],
        "cards": [{"key": "acsl/unit-08-boolean/lesson/l-003#predict", "book": "acsl", "box": 2,
                   "due": "2026-10-09T09:00:00.000Z", "updated_at": "2026-10-08T09:00:00.000Z"}],
        "resume": [{"book": "acsl", "entry": "unit-08-boolean", "href": "/acsl/unit-08-boolean/slides/#3",
                    "title": "Boolean Algebra (slides)", "updated_at": "2026-10-08T09:00:00.000Z"}],
    }
    base.update(fields)
    return base


def test_progress_export_schema():
    Draft202012Validator.check_schema(EXPORT)
    assert EXPORT["$id"] == "py4kids/progress-export/1.1.0"
    assert EXPORT["properties"]["schema"]["enum"] == ["py4kids/progress-export/1.0.0",
                                                      "py4kids/progress-export/1.1.0"]
    assert export_errors(export_file()) == []
    # Mixed versions (plan cases-001 D.2): a 1.1.0 export carries 1.0.0 and 1.1.0 events.
    mixed = [event("exercise"),
             event("exercise", schema="py4kids/progress-event/1.1.0", revision=REVISION)]
    assert export_errors(export_file(schema="py4kids/progress-export/1.1.0", events=mixed)) == []
    assert export_errors(export_file(events=mixed)) == []
    assert export_errors(export_file(events=[event("exercise", revision=REVISION)]))
    attempt = {"attempt_id": "00000000-0000-4000-8000-000000000001", "book": "acsl",
               "item_key": "acsl/unit-08-boolean/exercises/e1", "kind": "check",
               "code": "print(1)", "result": "pass", "timestamp": "2026-10-08T09:00:00Z"}
    assert export_errors(export_file(attempts=[attempt])) == []  # only when the student asks
    assert "attempts" not in EXPORT["required"]


def test_progress_export_rejects():
    card = export_file()["cards"][0]
    resume = export_file()["resume"][0]
    bad = [
        export_file(schema="py4kids/progress-export/2.0.0"),
        export_file(events=[event("card", detail={"code": "x"})]),  # events stay results-only
        export_file(cards=[{**card, "box": 6}]),
        export_file(cards=[{k: v for k, v in card.items() if k != "updated_at"}]),
        export_file(resume=[{**resume, "href": "//evil.example/"}]),
        export_file(resume=[{**resume, "href": "javascript:alert(1)"}]),
        export_file(extra=1),
    ]
    for instance in bad:
        assert export_errors(instance), instance


# --- schema 2.0.0: the aio books (plan aio-003 Phase C) ---------------------------------------

AIO_UNITS = ["06-C1-ml-fundamentals", "14-F7-kernels-convex-optimization", "01-F1-scientific-python",
             "B2-019-attention-transformers", "B2-024-gpu-scientific-ml-capstone"]


def _real_aio_ids() -> list[str]:
    root = Path(__file__).resolve().parents[1]
    ids = [path.name for book in ("aio-ml", "aio-dl") for path in sorted((root / book / "units").iterdir())
           if (path / "manifest.yaml").is_file()]
    ids += [path.name for book in ("aio-ml", "aio-dl") for path in sorted((root / book / "mocktests").iterdir())
            if (path / "manifest.yaml").is_file()]
    return ids


def test_entry_ids_accept_aio_and_py4kids():
    ids = _real_aio_ids()
    assert len(ids) == 19 + 6 + 2
    for entry_id in [*ids, *AIO_UNITS, "unit-01-x", "checkpoint-02-y", "project-01-arcade-night"]:
        assert is_valid(entry_id, definition="entry_id"), entry_id
    for bad in ["r1-01", "b2-019-x", "R1-001", "6-C1-x", "06-c1-x", "06-C1", "B2-19-x", "unit-01-X"]:
        assert not is_valid(bad, definition="entry_id"), bad


def test_entries_file_pattern_widened():
    doc = book_json()
    for entry_id, kind in [("06-C1-ml-fundamentals", "unit"), ("B2-019-attention-transformers", "unit"),
                           ("r1-001", "mocktest")]:
        doc["entries"].append({"id": entry_id, "kind": kind, "title": "T", "number": None,
                               "file": f"entries/{entry_id}.json"})
    assert errors(doc, definition="book_file") == []
    for bad in ["entries/r1-01.json", "entries/b2-019-x.json", "entries/06-C1-x.txt"]:
        broken = copy.deepcopy(doc)
        broken["entries"][-1]["file"] = bad
        assert not is_valid(broken, definition="book_file"), bad


def test_book_content_model_and_notation_optional():
    doc = book_json()
    assert "content_model" not in doc["book"] and "notation_md" not in doc
    doc["book"]["content_model"] = "aio"
    doc["notation_md"] = "# Notation\n"
    assert errors(doc, definition="book_file") == []
    doc["book"]["content_model"] = "py4kids"
    assert is_valid(doc, definition="book_file")
    doc["book"]["content_model"] = "other"
    assert not is_valid(doc, definition="book_file")


def test_glossary_entries_for_aio_records():
    doc = book_json()
    record = {"term": "Overfitting", "definition_md": "Memorising.", "concept": "base-conversion",
              "units": [], "entries": ["06-C1-ml-fundamentals"]}
    doc["glossary"].append(record)
    assert errors(doc, definition="book_file") == []
    doc["glossary"][-1] = {**record, "entries": []}
    assert not is_valid(doc, definition="book_file")
    doc["glossary"][-1] = {k: v for k, v in record.items() if k != "entries"}  # py4kids: units needed
    assert not is_valid(doc, definition="book_file")
    doc["glossary"][-1] = {**record, "entries": ["r1-01"]}
    assert not is_valid(doc, definition="book_file")


def aio_block(key, type_, **fields):
    return block(key, type_, **fields)


AIO_KEY = "aio-ml/06-C1-ml-fundamentals"


def practice_item(set_="A", **fields) -> dict:
    item = {
        "key": f"{AIO_KEY}/p01/2e010d64", "kind": "practice", "number": 1, "label": "C1-p01",
        "title": "Practice p01", "division": [], "stretch": False, "concepts": [],
        "statement_md": "Pick one.", "starter": 'answer_p01 = "?"', "files": [],
        "check": {"kind": "self-check", "requirements": ["I worked the problem"], "turtle": False,
                  "confirmed": False, "unlock": "checklist"},
        "answer_visibility": "none", "before": [], "runnable": False,
        "set": set_, "type": "drill", "difficulty": "intro",
    }
    item.update(fields)
    return item


def mock_item(**fields) -> dict:
    item = {
        "key": "aio-ml/r1-001/p01/theory", "kind": "mocktest", "number": 1, "label": "Problem 1",
        "title": "Problem 1", "division": [], "stretch": False, "concepts": [],
        "statement_md": "Answer every part.", "starter": "", "files": [],
        "check": {"kind": "self-check", "requirements": ["Part 1", "Part 2"], "turtle": False,
                  "confirmed": False, "unlock": "checklist"},
        "answer_visibility": "none", "before": [], "runnable": False, "points": 50,
    }
    item.update(fields)
    return item


def test_item_kinds_practice_and_mocktest():
    assert errors(practice_item(), definition="item") == []
    assert errors(mock_item(), definition="item") == []
    assert errors(mock_item(day=2), definition="item") == []
    assert not is_valid({**practice_item(), "kind": "bogus"}, definition="item")


def test_reveal_rule_per_kind():
    reveal = {"answer_visibility": "after-attempt", "answer_md": "**Answer.** B"}
    assert errors(practice_item("A", **reveal), definition="item") == []
    assert errors(practice_item("A", number=2, **reveal), definition="item") == []  # no odd rule
    assert not is_valid(practice_item("B", **reveal), definition="item")
    assert not is_valid(practice_item("C", **reveal), definition="item")
    assert not is_valid(mock_item(**reveal), definition="item")
    no_md = practice_item("A", answer_visibility="after-attempt")
    assert not is_valid(no_md, definition="item")
    assert not is_valid(practice_item("B", answer_md="x"), definition="item")  # md without reveal
    # the py4kids odd-unit rule is unchanged
    odd = unit_entry()["items"][0]
    assert is_valid(odd, definition="item")
    assert not is_valid({**odd, "number": 2}, definition="item")
    for kind in ("challenge", "checkpoint", "project"):
        assert not is_valid({**odd, "kind": kind}, definition="item"), kind


def test_answer_check_on_practice_needs_set_a():
    answer = {"kind": "answer", "hash": HASH, "turtle": False, "confirmed": False,
              "answer_format": {"case": "insensitive", "hint": "One letter, A–E"}}
    assert errors(practice_item("A", check=answer), definition="item") == []
    assert not is_valid(practice_item("B", check=answer), definition="item")
    assert errors(practice_item("A", check=answer, also_check=["Part B: explain"]),
                  definition="item") == []


def test_set_type_difficulty_points_day_rules():
    for field in ("set", "type", "difficulty"):
        missing = practice_item()
        del missing[field]
        assert not is_valid(missing, definition="item"), field
        assert not is_valid(mock_item(**{field: practice_item()[field]}), definition="item"), field
        unit = {**unit_entry()["items"][1], field: practice_item()[field]}
        assert not is_valid(unit, definition="item"), field
    assert not is_valid(practice_item(set="D"), definition="item")
    assert not is_valid(practice_item(difficulty="hard"), definition="item")
    no_points = mock_item()
    del no_points["points"]
    assert not is_valid(no_points, definition="item")
    assert not is_valid(practice_item(points=5), definition="item")
    assert not is_valid(practice_item(day=1), definition="item")
    assert not is_valid({**unit_entry()["items"][1], "day": 1}, definition="item")
    assert not is_valid(mock_item(day=0), definition="item")
    assert is_valid({**unit_entry()["items"][1], "runnable": False}, definition="item")


def test_check_self_unlock():
    good = {**check("self-check"), "unlock": "checklist"}
    assert errors(good, definition="check") == []
    assert not is_valid({**good, "unlock": "run"}, definition="check")
    assert not is_valid({**check("answer"), "unlock": "checklist"}, definition="check")


def test_blocks_runnable_images_answer_reveal():
    code = aio_block(f"{AIO_KEY}/lesson/c1", "code", code="import torch", runnable=False,
                     output="tensor([1])\n", images=[f"files/{AIO_KEY.split('/')[1]}/_outputs/{'a' * 64}.png"])
    assert errors(code, definition="block") == []
    assert not is_valid({**code, "runnable": "no"}, definition="block")
    assert not is_valid({**code, "images": ["outputs/x.png"]}, definition="block")
    reveal = aio_block(f"{AIO_KEY}/lesson/m3#2", "answer-reveal", md="1. B\n2. C", summary="Answers")
    assert errors(reveal, definition="block") == []
    assert not is_valid({k: v for k, v in reveal.items() if k != "summary"}, definition="block")
    assert not is_valid({k: v for k, v in reveal.items() if k != "md"}, definition="block")
    side = unit_entry()
    side["intro"].append(reveal)
    assert not is_valid(side, definition="entry_file")  # not a side block


def aio_unit_entry() -> dict:
    blocks = [aio_block(f"{AIO_KEY}/lesson/m1", "prose", md="Intro."),
              aio_block(f"{AIO_KEY}/lesson/c1", "code", code="x = 1", runnable=False)]
    return {
        "schema_version": SCHEMA_VERSION,
        "entry": {"id": "06-C1-ml-fundamentals", "kind": "unit", "title": "Machine Learning Fundamentals"},
        "lesson": {"parts": [{"title": "Overview", "blocks": blocks},
                             {"title": "Learning and task types",
                              "blocks": [aio_block(f"{AIO_KEY}/01-learning/m1", "prose", md="x")]}]},
        "review": {"title": "Review", "blocks": [
            aio_block(f"{AIO_KEY}/review/m1", "answer-reveal", md="A", summary="Answers")]},
        "intro": [], "items": [practice_item()], "outro": [], "cards": [], "files": [],
    }


def mock_entry(days=1) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "entry": {"id": "r2-001", "kind": "mocktest", "title": "Mock Test r2-001"},
        "lesson": None,
        "mocktest": {"total_points": 300, "instructions": ["Answer every part."],
                     "days": [{"day": d, "duration_minutes": 240} for d in range(1, days + 1)]},
        "intro": [aio_block("aio-dl/r2-001/test/body", "prose", md="# Mock Test")],
        "items": [mock_item(key="aio-dl/r2-001/p01/theory", day=1)], "outro": [], "cards": [],
        "files": [],
    }


def test_lesson_parts_one_of():
    assert errors(aio_unit_entry(), definition="entry_file") == []
    entry = aio_unit_entry()
    entry["lesson"]["parts"] = []
    assert not is_valid(entry, definition="entry_file")
    entry = aio_unit_entry()
    entry["lesson"]["blocks"] = []  # blocks and parts together
    assert not is_valid(entry, definition="entry_file")
    entry = aio_unit_entry()
    entry["lesson"]["parts"][0].pop("title")
    assert not is_valid(entry, definition="entry_file")
    assert errors(unit_entry(), definition="entry_file") == []  # py4kids blocks unchanged


def test_review_and_mocktest_per_kind():
    assert errors(mock_entry(1), definition="entry_file") == []
    assert errors(mock_entry(2), definition="entry_file") == []
    no_front = mock_entry()
    del no_front["mocktest"]
    assert not is_valid(no_front, definition="entry_file")
    zero_days = mock_entry()
    zero_days["mocktest"]["days"] = []
    assert not is_valid(zero_days, definition="entry_file")
    sections = mock_entry()
    sections["mocktest"]["points_by_section"] = {"concept-block": 50}
    assert not is_valid(sections, definition="entry_file")
    on_unit = aio_unit_entry()
    on_unit["mocktest"] = mock_entry()["mocktest"]
    assert not is_valid(on_unit, definition="entry_file")
    review_on_mock = mock_entry()
    review_on_mock["review"] = aio_unit_entry()["review"]
    assert not is_valid(review_on_mock, definition="entry_file")
    review_on_checkpoint = unit_entry()
    review_on_checkpoint["entry"]["kind"] = "checkpoint"
    review_on_checkpoint["review"] = aio_unit_entry()["review"]
    assert not is_valid(review_on_checkpoint, definition="entry_file")


# --- schema 2.1.0: entry concepts and teaches markers (plan site-ux-001 C) -------------------------


def test_entry_concepts_optional_and_shaped():
    doc = unit_entry()
    assert errors(doc, definition="entry_file") == []  # optional
    doc["entry"]["concepts"] = {"introduces": ["binary"],
                                "practices": ["python-projects:accumulator", "aio-ml:numpy-arrays"]}
    assert errors(doc, definition="entry_file") == []
    for bad in [{"introduces": []}, {"practices": []},
                {"introduces": [], "practices": [], "requires": []},
                {"introduces": ["x", "x"], "practices": []},
                {"introduces": ["Bad Id"], "practices": []},
                {"introduces": [], "practices": [":accumulator"]},
                {"introduces": [], "practices": ["a:b:c"]},
                ["binary"]]:
        broken = copy.deepcopy(doc)
        broken["entry"]["concepts"] = bad
        assert not is_valid(broken, definition="entry_file"), bad


def test_block_teaches_optional_and_unqualified():
    key = "acsl/unit-01-computer-number-systems/lesson/m9"
    assert is_valid(block(key, "prose", md="### Bases\n\nText."), definition="block")
    assert is_valid(block(key, "prose", md="### Bases", teaches=["bases", "hex"]), definition="block")
    for bad in [[], ["bases", "bases"], ["python-projects:accumulator"], "bases"]:
        assert not is_valid(block(key, "prose", md="x", teaches=bad), definition="block"), bad
