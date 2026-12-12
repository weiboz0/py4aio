"""The answer-model checks over a written bundle (design 012 D5; plan 101 Phase F).

`answer_model_findings(root, book, bundle_dir)` reads a bundle exactly as the site would (its
`book.json`, `entries/*.json` and copied `files/**`) and checks it against the hidden material that
`tools/export/answers.py` hands out as data (it never reads a solution itself):

1. **Leak, code.** The hidden code corpus is every code cell of every `solutions.ipynb` plus every
   hidden solution file (`solution_asset_files`: even and challenge solution assets, `exN/qN/pN.py`,
   `assets/verify/**`), minus what the Student Book releases as odd answers. Only the exact assert
   statements some item ships as `asserts.source` (compared by `ast.unparse`) are cut from it first.
   Each remaining stream is **counted**, never dropped: its occurrences (non-overlapping, as
   `solution_leak` matches it: the whole block, or a run inside it for a stream of 30+ tokens)
   across the JSON strings (with every code fence inside one) and copied files may not exceed its
   occurrences across the baseline sources (a trace exercise's solution is often its statement's
   own program, so a visible stream is allowed exactly as many copies as the exported sources
   hold). Every `asserts.source` must parse to top-level `assert` statements only.
2. **Leak, text.** Every hidden canonical text (`canonical_texts`), of any length, is counted as a
   whole token sequence in every counted string (`counted`: every field no tie check holds) and in
   the copied files; the count may not exceed its count in the baseline: the source text of exactly
   the material the bundle maps (`AnswerModel.baseline`; of the concept registry, only the exported
   projection's `name` fields).
3. **Odd answers.** Every `after-attempt` item's `answer_md` equals `student_answer_text`, and the
   `after-attempt` keys are exactly the odd unit exercises of the statement notebooks.
4. **Hashes.** Every `answer`, `predict` and `expected-output` item's `check.hash` equals
   `answer_hash(key, canonical, case=..., whitespace=..., aliases=...)` under its shipped
   `answer_format` (`answers.format_hash`; plan 102 Phase 0 adds `whitespace` and `aliases`).
5. **Visibility.** No `none` item carries `answer_md`.
7. **Cases** (schema 2.2.0; plan cases-001 B.5). Every item's `cases` are re-derived from the repo
   (`answers.case_export`: its `cases.yaml` entry run on the reference solution): each case's
   inputs must equal its entry's and its hash the re-derived observation's; a case carries only
   the typed projection's keys (`CASE_KEYS`: never an expected text); and an item ships cases
   exactly when its `cases.yaml` entry exists. The leak check is provenance-scoped: a case-k
   (k >= 2) expected text (its normalised stdout, or its observed value) found in the item's
   shipped page fails unless it also appears in the item's own statement or starter. A single
   short token (`PUBLIC_WORD`: `4`, `True`, `Gold`) is public vocabulary and never flagged.
   A Try-it (schema 3.0.0; plan tryit-001 B.4) is covered like an exercise: `case_exports` reads
   each unit's Try-its through the one enumerator (`items.tryit_items`), so a case-backed Try-it
   ships exactly its `cases.yaml` entry's cases; its solution (`lesson-solutions.ipynb`, a turtle
   Try-it's `assets/solutions_tryit_<id>.py`) is in the hidden corpora and never released.
8. **Converted fixtures** (schema 3.1.0; plan acsl-cases-001). The opt-in list
   (`fixture-cases.yaml`) is read independently: every program exercise of a listed unit ships
   the `stdin-cases` check and nothing else does; its check holds exactly `kind`, `match: line`,
   `cpu_ms`, `turtle`, `confirmed` and the `lines` answer format with its hint (no expected
   output, fixture path or other field); and no fixture file of it (`files/<entry>/fixtures/
   <stem>/...`, `.in` or `.out`) is in the bundle. The structural checks raise no false alarm on
   a short number a statement or an input shows. Its `cpu_ms` is held by the timing tie, with
   the solver stem taken from the repository item (`assets/ex<N>.py`), never from a fixture URL.
   Its cases are re-derived from the fixtures by check 7, in the `lines` format.
6. **Leak, prose.** Every hidden solution Markdown paragraph (`fenced_paragraphs`) of at least 40
   characters (whitespace-normalised), or holding its item's canonical text, is counted like check 2
   over every bundle string and copied file against the same baseline.

Every string field check 2 does not count is held by a named tie check (`TIES`, `tie_of`): keys
name cells of mapped notebooks, ids are the syllabus's, paths name copied files, enums and hashes
validate against the schema, titles and labels are the sources' headings, tags are their cell's,
turtle figure segments equal the replay of the block's own code (an odd answer's `answer_figures`, captions
included, equal the replay of its released answer programs), `concepts` is the registry's
exported projection (a reference may be a qualified `<book>:<id>` of the named book's registry),
`entry.concepts` and a block's `teaches` equal their manifest lists and source cell metadata
(`concept lists`), divisions and `settings` are the book's config, and `pdfs` are the release's
links. A `fixtures` or `stdin-cases` item's `check.cpu_ms` (a number, so never counted) is tied to
the committed timing cache (`tools/export/timings/<book>.json`): it equals the item's entry, whose
fingerprint is the current solver's and fixtures'. Fields that repeat another field by design are also skipped by check 1: a concept card's
`definition_md` and `term` must equal its glossary record's and its `distractors` must be glossary
terms, a predict item's `check.program` must be the item's own starter or statement code, and an
asserts item's `check.functions` must be names its asserts call.
"""

from __future__ import annotations

import ast
import json
import re
import tokenize
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import nbformat

from tools.books import book_flag, book_path, book_subtitle, book_title, publication_config
from tools.publish import (
    code_tokens,
    entries,
    item_groups,
    read_source,
    student_answer_sources,
    student_answer_text,
)
from tools.publish_audit import solution_leak
from tools.tryits import is_tryit_cell
from tools.turtle_figure import turtle_segments

from . import answers
from .bundle import UNRELEASED, _settings, dumps, pdf_links, schema_findings
from .concepts import QualificationError, Registry, book_registry, entry_concepts, resolves
from .ids import PANEL
from .lesson import ROUTE_TYPES
from .normalise import normalise
from .timing import CACHE_DIR, TimingCache

# Every string field of the bundle is either counted by check 2 or held by a named tie check (plan 101
# content review 2, [sol] 3): no string field is silently left out. The counted fields are the
# content a student reads; an unknown field is counted too (`counted` is `tie_of(...) is None`).
COUNTED_FIELDS = frozenset({
    "md", "code", "output", "sample_input", "statement_md", "starter", "answer_md", "requirements",
    "hint", "source", "name", "definition_md", "term", "reference_md", "also_check", "aliases",
    # schema 2.0.0, aio books only (plan aio-003 C): read by the aio adapter's D.10 leak guard.
    "summary", "instructions", "notation_md",
})
# The named tie checks (`AnswerModel._tie_findings`): each holds its fields to the repo sources or to
# a counted field, so a value cannot carry text the sources do not. Keys, ids, paths, enums, titles
# and labels are never matched by check 2 (plan 101 Phase F: "never in keys, labels or titles").
TIES = {
    "schema": "the bundle validates against the schema (enums, consts and sha256 patterns)",
    "keys": "a key is a cell id of a statement or lesson notebook the entry maps (plus its part, "
            "`asset:` or `predict` suffix, or a `try-it` cell's `panel`), or a glossary card key "
            "of a registered concept",
    "ids": "book, entry and entry-file ids are the book's and its syllabus entries'",
    "paths": "a bundle path names a copied file whose repo source exists",
    "release": "the release tag is `unreleased` or `pdfs-<date>` and `pdfs` are its links",
    "settings": "`settings` is the book's publication and ACSL season config",
    "routes": "a lesson block's route is a `route_code` route of the block's type",
    "figures": "a turtle figure equals the replay of the block's own (counted) code; an odd "
               "answer's figures (segments and captions) equal the replay of its released answer "
               "programs",
    "tags": "a block's tags are tags of its source cell",
    "registry": "`concepts` is the registry's exported projection; concept references are its ids, "
                "or qualified `<book>:<id>` ids of the named book's registry",
    "divisions": "an item's divisions are the season ladder's",
    "titles": "titles are the book's, the entry notebook's H1 and the item's own heading text; "
              "labels are `<Exercise|Question|...> <number>`, or a Try-it's `Try it: <title>`",
    "predict program": "a predict item's program is its own starter or statement code",
    "assert functions": "assert function names are called by the item's counted asserts",
    "glossary cards": "a concept card's term and definition are its glossary record's and its "
                      "distractors are glossary terms",
    "timings": "a fixtures or stdin-cases item's cpu_ms is its current entry in the committed "
               "timing cache",
    "given split": "an item's `given` is its own shipped starter split at its `cases.yaml` "
                   "entry's declared givens (`split_given`)",
    "case inputs": "an item's `cases` inputs (given values, setup, expr, stdin, files, observe) "
                   "are its `cases.yaml` entry's, in order (check 7)",
    "tryit panel": "a Try-it item's `statement_md` and `starter` repeat its `tryit-panel` block "
                   "(the panel's Markdown below its heading, and its code) exactly",
    "concept lists": "an entry's `entry.concepts` equals its manifest's lists after the exporter's "
                     "deterministic qualification, and a block's `teaches` equals its source "
                     "cell's `metadata.teaches` (on the cell's first block only)",
}
FIELD_TIES = {
    "key": "keys", "block": "keys", "prelude": "keys",
    "id": "ids", "file": "ids",
    "files": "paths", "in_file": "paths", "out_file": "paths",
    "hash": "schema", "schema_version": "schema", "kind": "schema", "type": "schema",
    "probe": "schema", "match": "schema", "case": "schema", "whitespace": "schema",
    "answer_visibility": "schema",
    "mode": "schema",
    "tag": "release", "content_hash": "schema",
    "lesson_heading": "settings", "acsl_divisions": "settings",
    "route": "routes", "color": "figures", "caption": "figures", "tags": "tags",
    "concept": "registry", "concepts": "registry", "category": "registry",
    "division": "divisions",
    "title": "titles", "subtitle": "titles", "label": "titles",
    "program": "predict program", "functions": "assert functions", "distractors": "glossary cards",
    # schema 2.0.0, aio books only (plan aio-003 C): enums, ids and paths.
    "content_model": "schema", "set": "schema", "difficulty": "schema", "unlock": "schema",
    "entries": "ids", "images": "paths",
    # schema 2.1.0 (plan site-ux-001 C): concept ids; the `concept lists` tie checks their paths.
    "introduces": "registry", "practices": "registry", "teaches": "registry",
    # schema 2.2.0 (plan cases-001 B): an item's given and cases (`tie_of` routes by pointer).
    "names": "given split", "body": "given split",
    "setup": "case inputs", "expr": "case inputs", "stdin": "case inputs", "observe": "case inputs",
    "given": "case inputs",
}
TREE_TIES = {"release": "release", "pdfs": "release", "settings": "settings"}  # book.json config
CARD_TIED = frozenset({"definition_md", "term"})  # a concept card repeats its glossary record
# Fields that repeat another bundle field by design: check 1 skips them, the tie holds them.
REPEATS = frozenset({"predict program", "assert functions", "glossary cards", "given split",
                     "tryit panel"})
CASE_KEYS = frozenset({"n", "given", "setup", "expr", "stdin", "files", "observe", "hash"})
CASE_FORMS = ({"given"}, {"expr"}, {"setup", "expr"}, {"stdin"})
PUBLIC_WORD = 5  # a single word token this short is public vocabulary (`4`, `True`, `Gold`)
def released_item(item: dict) -> bool:
    """The released-answer filter: only an odd unit exercise (`kind: unit`, a number, visibility
    `after-attempt`) has its answer in the baseline. A Try-it (`kind: try-it`) never does, whatever
    its fields say: its solution (`lesson-solutions.ipynb`, `assets/solutions_tryit_*.py`) stays
    hidden (plan tryit-001 A.6)."""
    if item.get("kind") == "try-it":
        return False
    return (item.get("answer_visibility") == "after-attempt" and item.get("kind") == "unit"
            and isinstance(item.get("number"), int))


# Item fields that are not its page: the released answer (shown after an attempt by design), the
# check data the client never projects for a cased item, and the case inputs themselves.
CASE_LEAK_SKIP = ("answer_md", "answer_figures", "check/source", "check/program", "cases",
                  "given", "statement_md", "starter")
HASHED_KINDS = ("answer", "predict", "expected-output")
# A `stdin-cases` check's only keys (schema 3.1.0): anything else could carry an expected text.
STDIN_CASES_CHECK_KEYS = frozenset({"kind", "match", "cpu_ms", "answer_format", "turtle",
                                    "confirmed"})
STEM = {"unit": "exercises", "checkpoint": "checkpoint", "project": "brief"}
STEMS = frozenset({"lesson", *STEM.values()})
ENTRY_DIR = {"unit": "units", "checkpoint": "checkpoints", "project": "projects"}
LABEL = re.compile(r"^(Exercise|Question|Challenge|Problem|Milestone) (\d+)$")
TRYIT_LABEL = "Try it: "  # a Try-it item's label is `Try it: <title>` (schema 3.0.0)
RELEASE_TAG = re.compile(r"^pdfs-\d{4}-\d{2}-\d{2}$")
PROSE_MIN = 40
LONG_STREAM = 30  # `solution_leak` embeds only streams this long
NGRAM = 8
FENCE = re.compile(r"^[ \t]*(```|~~~)[^\n]*\n(.*?)^[ \t]*\1[ \t]*$", re.MULTILINE | re.DOTALL)
WORD = re.compile(r"\w+|[^\w\s]")
FIXTURE = re.compile(r"^fixtures/([^/]+)/(\d+\.(?:in|out))$")
SEPARATOR = "\0"


# --- reading a bundle ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BundleString:
    where: str  # `<bundle file>:<json pointer>`
    owner: str  # the nearest enclosing `key`, else the bundle file
    field: str
    value: str


@dataclass
class Bundle:
    path: Path
    documents: dict[str, object]  # `book.json`, `entries/<id>.json`
    files: dict[str, str | None]  # `files/...` -> text (None when not UTF-8)
    strings: list[BundleString] = field(default_factory=list)


def _pointer(string: BundleString) -> list[str]:
    return string.where.split(":", 1)[1].split("/")


def _is_tryit_key(key: str) -> bool:
    """A Try-it item's key: `book/entry/lesson/<id>` (no statement notebook item is keyed `lesson`)."""
    parts = key.split("/")
    return len(parts) == 4 and parts[2] == "lesson" and "#" not in parts[3]


def tie_of(string: BundleString) -> str | None:
    """The named tie check (`TIES`) that holds this string, or None when check 2 counts it."""
    pointer = _pointer(string)
    if string.field in ("hash", "content_hash"):
        return "schema"  # a sha256 pattern holds no text
    if len(pointer) >= 3 and pointer[0] == "items" and pointer[2] in ("cases", "given"):
        return "case inputs" if pointer[2] == "cases" else "given split"  # schema 2.2.0
    if (len(pointer) == 3 and pointer[0] == "items" and pointer[2] in ("statement_md", "starter")
            and _is_tryit_key(string.owner)):
        return "tryit panel"  # schema 3.0.0: the item repeats its panel block
    if pointer[0] in TREE_TIES:
        return TREE_TIES[pointer[0]]
    if pointer[0] == "cards" and string.field in CARD_TIED:
        return "glossary cards"
    if string.where.startswith("book.json:concepts/") and string.field in ("id", "category"):
        return "registry"
    return FIELD_TIES.get(string.field)


def tied(string: BundleString) -> bool:
    """A field that repeats another bundle field by design (check 1 skips it; a tie holds it)."""
    return tie_of(string) in REPEATS


def counted(string: BundleString) -> bool:
    """Whether check 2 counts this string: every field no tie check holds."""
    return tie_of(string) is None


def _walk(value, where: str, pointer: list[str], owner: str, out: list[BundleString]) -> None:
    if isinstance(value, dict) and pointer and pointer[-1] == "aliases":
        # An `answer_format.aliases` map: both its typed keys and its canonical values are text a
        # student sees, so each is a counted string named `aliases` (plan 102 Phase 0).
        for name in sorted(value):
            for part, text in (("key", name), ("value", value[name])):
                if isinstance(text, str):
                    out.append(BundleString(f"{where}:{'/'.join([*pointer, name, part])}", owner,
                                            "aliases", text))
        return
    if isinstance(value, dict):
        if isinstance(value.get("key"), str):
            owner = value["key"]
        for name in sorted(value):
            _walk(value[name], where, [*pointer, name], owner, out)
    elif isinstance(value, list):
        for index, element in enumerate(value):
            _walk(element, where, [*pointer, str(index)], owner, out)
    elif isinstance(value, str):
        name = next((part for part in reversed(pointer) if not part.isdigit()), "")
        out.append(BundleString(f"{where}:{'/'.join(pointer)}", owner, name, value))


def load_bundle(bundle_dir: Path) -> Bundle:
    """The bundle's JSON documents, copied files and every string value with its location."""
    bundle_dir = Path(bundle_dir)
    documents: dict[str, object] = {"book.json": json.loads(
        (bundle_dir / "book.json").read_text(encoding="utf-8"))}
    for path in sorted((bundle_dir / "entries").glob("*.json")):
        documents[f"entries/{path.name}"] = json.loads(path.read_text(encoding="utf-8"))
    files: dict[str, str | None] = {}
    for path in sorted((bundle_dir / "files").rglob("*")):
        if path.is_file():
            try:
                files[path.relative_to(bundle_dir).as_posix()] = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                files[path.relative_to(bundle_dir).as_posix()] = None
    bundle = Bundle(bundle_dir, documents, files)
    for name, document in documents.items():
        _walk(document, name, [], name, bundle.strings)
    return bundle


def _entry_docs(bundle: Bundle) -> list[tuple[dict, dict]]:
    """(book.json entry record, entry document) in syllabus order."""
    book = bundle.documents["book.json"]
    return [(record, bundle.documents[record["file"]]) for record in book["entries"]
            if record["file"] in bundle.documents]


def _items(bundle: Bundle):
    for record, document in _entry_docs(bundle):
        for index, item in enumerate(document["items"]):
            yield record, index, item


# --- token helpers ------------------------------------------------------------------------------


def _tokens(source: str) -> tuple:
    try:
        return code_tokens(source)
    except (tokenize.TokenError, SyntaxError, ValueError):
        return ()


class _StreamIndex:
    """`solution_leak(block, [stream])` for many hidden streams at once (exact, or embedded when long)."""

    def __init__(self, streams: list[tuple]):
        self.streams = streams
        self.exact: dict[tuple, list[int]] = defaultdict(list)
        self.prefix: dict[tuple, list[int]] = defaultdict(list)
        for index, stream in enumerate(streams):
            if not stream:
                continue
            self.exact[stream].append(index)
            if len(stream) >= LONG_STREAM:
                self.prefix[stream[:NGRAM]].append(index)

    def hits(self, block: tuple) -> list[int]:
        found = set(self.exact.get(block, ()))
        if len(block) >= LONG_STREAM and self.prefix:
            for start in range(len(block) - NGRAM + 1):
                found.update(self.prefix.get(block[start:start + NGRAM], ()))
        return sorted(i for i in found if solution_leak(block, [self.streams[i]]))

    def occurrences(self, block: tuple) -> dict[int, int]:
        """Hidden stream -> its non-overlapping occurrences in `block` (1 for an exact match)."""
        return {i: _occurrences(block, self.streams[i]) for i in self.hits(block)}

    def text_occurrences(self, text: str) -> Counter:
        """Occurrences in a text: the larger of its whole-text stream's count and its code fences'
        summed counts, so a fence inside a tokenisable text is not counted twice."""
        whole, fences = _tokens(text), []
        if "```" in text or "~~~" in text:
            fences = [_tokens(match[2]) for match in FENCE.finditer(text)]
        out: Counter = Counter(self.occurrences(whole) if whole else {})
        fenced: Counter = Counter()
        for block in fences:
            if block:
                fenced.update(self.occurrences(block))
        for i, n in fenced.items():
            out[i] = max(out[i], n)
        return out


def _occurrences(block: tuple, stream: tuple) -> int:
    """Non-overlapping occurrences of `stream` in `block`, as `solution_leak` matches it: the whole
    block, or (for a stream of at least `LONG_STREAM` tokens) a contiguous run inside it."""
    if block == stream:
        return 1
    if len(stream) < LONG_STREAM:
        return 0
    count, start, size = 0, 0, len(stream)
    while start <= len(block) - size:
        if block[start:start + size] == stream:
            count += 1
            start += size
        else:
            start += 1
    return count


class _TokenCounter:
    """Whole-token-sequence counts over a list of texts (texts never join into one match)."""

    def __init__(self, texts: list[str]):
        self.words: list[str] = []
        for text in texts:
            self.words += WORD.findall(text)
            self.words.append(SEPARATOR)
        self._index: dict[bool, dict[str, list[int]]] = {}

    def _positions(self, folded: bool) -> dict[str, list[int]]:
        if folded not in self._index:
            index: dict[str, list[int]] = defaultdict(list)
            for position, word in enumerate(self.words):
                index[word.casefold() if folded else word].append(position)
            self._index[folded] = index
        return self._index[folded]

    def count(self, needle: list[str], folded: bool) -> int:
        if not needle:
            return 0
        index = self._positions(folded)
        if folded:
            needle = [word.casefold() for word in needle]
        words = self.words
        total = 0
        for start in index.get(needle[0], ()):
            end = start + len(needle)
            if end <= len(words) and all(
                    (words[start + i].casefold() if folded else words[start + i]) == needle[i]
                    for i in range(1, len(needle))):
                total += 1
        return total


def _canonical_words(canonical: str) -> list[str]:
    return WORD.findall(canonical)


def _contains_canonical(text: str, canonical: str, case: str) -> bool:
    words = _canonical_words(canonical)
    return bool(words) and _TokenCounter([text]).count(words, case == "insensitive") > 0


def _squash(text: str) -> str:
    return " ".join(text.split())


# --- the model ----------------------------------------------------------------------------------


def _file_source(entry_dir: Path, bundle_path: str) -> Path | None:
    """The repo source of a copied file `files/<entry>/<relative>` (fixtures from their asset pair)."""
    parts = bundle_path.split("/", 2)
    if len(parts) != 3 or parts[0] != "files" or parts[1] != entry_dir.name:
        return None
    fixture = FIXTURE.match(parts[2])
    return entry_dir / "assets" / fixture[1] / fixture[2] if fixture else entry_dir / parts[2]


@dataclass(frozen=True)
class Source:
    """One piece of student-visible source text the bundle maps (`origin`: repo path[#part])."""

    origin: str
    text: str


class AnswerModel:
    """The hidden corpora of one book (read once) and the checks over any bundle of it."""

    def __init__(self, root: Path, book: str):
        self.root, self.book = Path(root), book
        self.base = book_path(self.root, book)
        self.entry_dirs = dict(entries(self.base, "student"))
        self.lesson_heading = (publication_config(self.root, book).lesson_heading
                               if book_flag(self.root, book, "publication") else None)
        self.stats: dict[str, int] = {}
        self._read_cache: dict[Path, str] = {}
        self._cells_cache: dict[tuple[str, str], list | None] = {}
        self._resolves_cache: dict[str, bool] = {}

    counted = staticmethod(counted)

    @cached_property
    def registry(self) -> Registry:
        """The concept registry as the export projects it (`{id, name, category}` per concept)."""
        return book_registry(self.root, self.book)

    # -- hidden material (answers.py, as data) --

    @cached_property
    def shipped(self) -> dict[str, str]:
        return answers.shipped_asserts(self.root, self.book)

    @cached_property
    def removed_asserts(self) -> set[str]:
        """`ast.unparse` of every assert statement some item ships as `asserts.source`."""
        out: set[str] = set()
        for source in self.shipped.values():
            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue
            out |= {ast.unparse(node) for node in tree.body if isinstance(node, ast.Assert)}
        return out

    def _strip_shipped(self, text: str) -> str:
        try:
            tree = ast.parse(text)
        except SyntaxError:
            return text
        drop: set[int] = set()
        for node in tree.body:
            if isinstance(node, ast.Assert) and ast.unparse(node) in self.removed_asserts:
                drop.update(range(node.lineno - 1, node.end_lineno))
        if not drop:
            return text
        return "".join(line for number, line in enumerate(text.splitlines(keepends=True))
                       if number not in drop)

    @cached_property
    def hidden_code(self) -> list[answers.HiddenSource]:
        """Unreleased solution code cells and solution files."""
        cells = answers.solution_code_cells(self.root, self.book)
        files = answers.solution_asset_files(self.root, self.book)
        return [source for source in [*cells, *files] if not source.released]

    @cached_property
    def _hidden_streams(self) -> list[tuple[answers.HiddenSource, tuple]]:
        out = []
        for source in self.hidden_code:
            stream = _tokens(self._strip_shipped(source.text))
            if stream:
                out.append((source, stream))
        return out

    @cached_property
    def hidden_prose(self) -> list[answers.HiddenSource]:
        """Unreleased solution Markdown paragraphs."""
        return [p for p in answers.solution_markdown_paragraphs(self.root, self.book)
                if not p.released and p.text.strip()]

    @cached_property
    def canonicals(self) -> dict[str, tuple[str, str, str]]:
        return answers.canonical_texts(self.root, self.book)

    @cached_property
    def check_texts(self) -> list[tuple[str, str, str]]:
        return answers.check_texts(self.root, self.book)

    # -- the baseline: source text of exactly what the bundle maps --

    def _read(self, path: Path) -> str:
        if path not in self._read_cache:
            self._read_cache[path] = read_source(path, "student")
        return self._read_cache[path]

    def _rel(self, path: Path) -> str:
        return path.resolve().relative_to(self.root.resolve()).as_posix()

    def _notebook_sources(self, path: Path, output_keys: set[str] | None, key_prefix: str
                          ) -> list[Source]:
        notebook = nbformat.reads(self._read(path), as_version=4)
        rel = self._rel(path)
        out = []
        for cell in notebook.cells:
            out.append(Source(f"{rel}#{cell.get('id')}", cell.source))
            if isinstance(cell.metadata.get("sample_input"), str):
                out.append(Source(f"{rel}#{cell.get('id')}:sample_input",
                                  cell.metadata["sample_input"]))
            if output_keys is None or f"{key_prefix}{cell.get('id')}" not in output_keys:
                continue
            for output in cell.get("outputs", []):
                text = output.get("text") or output.get("data", {}).get("text/plain", "")
                if text:
                    out.append(Source(f"{rel}#{cell.get('id')}:output", "".join(text)))
        return out

    def baseline(self, bundle: Bundle) -> list[Source]:
        """The student-visible source text of exactly the material `bundle` maps: its entries'
        lesson and statement notebooks (lesson outputs where a block ships one, and a cell's
        `sample_input`), each lesson asset listing, the source of every copied file (fixtures
        included), the glossary, the quick reference and the concept registry when exported, the
        check text each item ships (`answers.check_texts`: requirements, answer-format hints, the
        asserts of `asserts` items) and `student_answer_text` of every `after-attempt` item."""
        book = bundle.documents["book.json"]
        out: list[Source] = []
        back = self.base / "back-matter"
        if book.get("glossary") and (back / "glossary.md").is_file():
            out.append(Source(self._rel(back / "glossary.md"), self._read(back / "glossary.md")))
        if book.get("reference_md") and (back / "quick-reference.md").is_file():
            out.append(Source(self._rel(back / "quick-reference.md"),
                              self._read(back / "quick-reference.md")))
        if book.get("concepts"):
            # Only the exported projection of the registry earns allowance, field by field: its
            # counted field `name` (ids and categories are tied to the projection, not counted).
            # A comment or an unexported field of `concepts.yaml` never ships, so it earns nothing.
            registry = self._rel(self.base / "curriculum" / "concepts.yaml")
            out += [Source(f"{registry}#concept:{concept['id']}/name", concept["name"])
                    for concept in self.registry.concepts]
        item_keys = {item["key"] for _record, _index, item in _items(bundle)}
        out += [Source(origin, text) for key, origin, text in self.check_texts if key in item_keys]
        for record, document in _entry_docs(bundle):
            entry_dir = self.entry_dirs.get(record["id"])
            if entry_dir is None:
                continue
            prefix = f"{self.book}/{record['id']}/"
            if document["lesson"]:
                blocks = document["lesson"]["blocks"]
                with_output = {block["key"] for block in blocks if "output" in block}
                out += self._notebook_sources(entry_dir / "lesson.ipynb", with_output,
                                              prefix + "lesson/")
                for block in blocks:
                    _, _, part = block["key"].partition("#")
                    if part.startswith("asset:"):
                        asset = entry_dir / "assets" / part.removeprefix("asset:")
                        out.append(Source(f"{self._rel(asset)}#listing", self._read(asset)))
            statement = entry_dir / f"{STEM.get(record['kind'], '-')}.ipynb"
            if (document["items"] or document["intro"] or document["outro"]) and statement.is_file():
                out += self._notebook_sources(statement, None, "")
            for path in document["files"]:
                source = _file_source(entry_dir, path)
                if source is None:
                    continue
                try:
                    text = source.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    continue
                out.append(Source(self._rel(source), text))
            cases_file = entry_dir / "cases.yaml"
            if any("cases" in item for item in document["items"]) and cases_file.is_file():
                # The case inputs ship by design (D3); cases.yaml holds no expected text.
                out.append(Source(self._rel(cases_file), cases_file.read_text(encoding="utf-8")))
            released = [item for item in document["items"] if released_item(item)]
            if released:
                sources = student_answer_sources(entry_dir)
                solutions = self._rel(entry_dir / "solutions.ipynb")
                for item in released:
                    try:
                        text = student_answer_text(entry_dir, item["number"], self.lesson_heading,
                                                   sources=sources)
                    except ValueError:
                        continue
                    out.append(Source(f"{solutions}#answer:{item['key']}", text))
        return out

    # -- the checks --

    def _content_texts(self, bundle: Bundle) -> list[tuple[str, str]]:
        texts = [(s.where, s.value) for s in bundle.strings if counted(s)]
        texts += [(path, text) for path, text in bundle.files.items() if text is not None]
        return texts

    def canonical_counts(self, bundle: Bundle, baseline: list[Source] | None = None
                         ) -> list[tuple[str, int, int]]:
        """(item key, bundle count, baseline count) per hidden canonical text (check 2)."""
        baseline = self.baseline(bundle) if baseline is None else baseline
        shipped = _TokenCounter([text for _, text in self._content_texts(bundle)])
        allowed = _TokenCounter([source.text for source in baseline])
        out = []
        for key, (_kind, canonical, case) in sorted(self.canonicals.items()):
            words = _canonical_words(canonical)
            if not words:
                continue
            folded = case == "insensitive"
            out.append((key, shipped.count(words, folded), allowed.count(words, folded)))
        return out

    def findings(self, bundle_dir: Path) -> list[str]:
        """Checks 1-6 and the tie checks. A check that cannot read a malformed bundle (a field the
        schema requires is missing or retyped) gives a `FAIL:` instead of crashing."""
        bundle = load_bundle(bundle_dir)
        findings: list[str] = []

        def run(name: str, check, *args) -> list[str]:
            try:
                return check(*args)
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
                return [(f"FAIL: {self.book}: {name} could not read the bundle "
                         f"({type(error).__name__}: {error})")]

        baseline: list[Source] = []
        problem = run("the baseline", lambda: baseline.extend(self.baseline(bundle)) or [])
        findings += problem
        findings += run("check 1", self._asserts_findings, bundle)
        if not problem:
            findings += run("check 1", self._code_findings, bundle, baseline)
            findings += run("check 2", self._text_findings, bundle, baseline)
        findings += run("check 3", self._odd_findings, bundle)
        findings += run("check 4", self._hash_findings, bundle)
        findings += run("check 5", self._visibility_findings, bundle)
        findings += run("check 7", self._case_findings, bundle)
        findings += run("check 8", self._stdin_cases_findings, bundle)
        if not problem:
            findings += run("check 6", self._prose_findings, bundle, baseline)
        findings += run("the tie checks", self._tie_findings, bundle)
        return findings

    def _asserts_findings(self, bundle: Bundle) -> list[str]:
        out = []
        for _record, _index, item in _items(bundle):
            check = item["check"]
            if check.get("kind") != "asserts":
                continue
            try:
                tree = ast.parse(check.get("source", ""))
            except SyntaxError:
                tree = None
            if tree is None or not all(isinstance(node, ast.Assert) for node in tree.body):
                out.append(f"FAIL: {item['key']}: asserts.source holds non-assert code")
        return out

    def _code_findings(self, bundle: Bundle, baseline: list[Source]) -> list[str]:
        """Each hidden stream is counted, never dropped: its occurrences (`_occurrences`, as
        `solution_leak` matches it) across the bundle strings and copied files may not outnumber its
        occurrences across the exported sources."""
        streams = self._hidden_streams
        index = _StreamIndex([stream for _, stream in streams])
        allowed: Counter = Counter()
        for source in baseline:
            allowed.update(index.text_occurrences(source.text))
        by_value: dict[str, list[BundleString]] = defaultdict(list)
        for string in bundle.strings:
            if not tied(string):
                by_value[string.value].append(string)
        located = [(value, [(s.owner, s.where) for s in strings])
                   for value, strings in by_value.items()]
        located += [(text, [(path, path)]) for path, text in bundle.files.items() if text is not None]
        places: dict[int, list[tuple[str, str]]] = defaultdict(list)
        shipped: Counter = Counter()
        for value, where in located:
            for i, n in index.text_occurrences(value).items():
                places[i] += where
                shipped[i] += n * len(where)
        self.stats.update(hidden_code=len(streams), hidden_code_visible=len(allowed))
        out: list[str] = []
        for i in sorted(places):
            if shipped[i] <= allowed[i]:
                continue
            origin = streams[i][0].origin
            for owner, where in places[i]:
                out.append(f"FAIL: {self.book}: {owner}: solution code leaked into {where} "
                           f"({shipped[i]} occurrence(s), {allowed[i]} in exported sources) "
                           f"(from {origin})")
        return out

    def _text_findings(self, bundle: Bundle, baseline: list[Source]) -> list[str]:
        counts = self.canonical_counts(bundle, baseline)
        self.stats["canonicals"] = len(counts)
        out = []
        for key, shipped, allowed in counts:
            if shipped > allowed:
                _kind, canonical, case = self.canonicals[key]
                where = [place for place, text in self._content_texts(bundle)
                         if _contains_canonical(text, canonical, case)][:3]
                out.append(f"FAIL: {self.book}: {key}: hidden answer text leaked into the bundle "
                           f"({shipped} occurrence(s), {allowed} in exported sources; "
                           f"in {', '.join(where)})")
        return out

    def _odd_keys(self) -> set[str]:
        """Keys of the odd unit exercises, read from the statement notebooks."""
        keys = set()
        for entry_id, entry_dir in self.entry_dirs.items():
            path = entry_dir / "exercises.ipynb"
            if not entry_id.startswith("unit-") or not path.is_file():
                continue
            cells = nbformat.reads(self._read(path), as_version=4).cells
            for group in item_groups(cells, "Exercise")[1]:
                if group["number"] % 2:
                    keys.add(f"{self.book}/{entry_id}/exercises/{group['cells'][0].get('id')}")
        return keys

    def _odd_findings(self, bundle: Bundle) -> list[str]:
        out = []
        odd = self._odd_keys()
        seen = set()
        outside = set()
        for record, _index, item in _items(bundle):
            if record["id"] not in self.entry_dirs:
                if record["id"] not in outside:
                    outside.add(record["id"])
                    out.append(f"FAIL: {self.book}: {record['id']}: entry is not in the syllabus")
                continue
            key = item["key"]
            seen.add(key)
            if item.get("answer_visibility") != "after-attempt":
                if key in odd:
                    out.append(f"FAIL: {key}: odd unit exercise is not after-attempt")
                continue
            if key not in odd or item["kind"] != "unit":
                out.append(f"FAIL: {key}: after-attempt but not an odd unit exercise")
                continue
            entry_dir = self.entry_dirs[record["id"]]
            try:
                expected = student_answer_text(entry_dir, item["number"], self.lesson_heading)
            except ValueError:
                expected = None
            if item.get("answer_md") != expected:
                out.append(f"FAIL: {key}: answer_md differs from the Student Book appendix text "
                           f"(student_answer_text)")
        out += [f"FAIL: {key}: odd unit exercise missing from the bundle" for key in sorted(odd - seen)]
        return out

    def _hash_findings(self, bundle: Bundle) -> list[str]:
        out = []
        seen = set()
        for _record, _index, item in _items(bundle):
            check, key = item["check"], item["key"]
            if check.get("kind") not in HASHED_KINDS:
                continue
            seen.add(key)
            known = self.canonicals.get(key)
            if known is None or known[0] != check["kind"]:
                out.append(f"FAIL: {key}: {check['kind']} item without a matching canonical text")
                continue
            if check.get("hash") != answers.format_hash(key, known[1], check.get("answer_format", {})):
                out.append(f"FAIL: {key}: check.hash does not match its canonical answer")
        out += [f"FAIL: {key}: canonical text for an item the bundle does not hash"
                for key in sorted(set(self.canonicals) - seen)]
        return out

    # -- check 7: the cases (plan cases-001 B.5) --

    @cached_property
    def case_exports(self) -> dict[str, tuple]:
        """item key -> (repo item, its `cases.yaml` entry, its `CaseExport` or the `ValueError`
        deriving it raised) for every unit exercise and case-backed Try-it with an entry (the
        Try-its through the one enumerator, `items.tryit_items`)."""
        from tools.cases import FLAG

        from .classify import item_kind
        from .items import entry_items, tryit_items

        out: dict[str, tuple] = {}
        if not book_flag(self.root, self.book, FLAG):
            return out
        converted = self.converted_units
        for entry_id, entry_dir in self.entry_dirs.items():
            if not entry_id.startswith("unit-") or not (
                    (entry_dir / "cases.yaml").is_file() or entry_dir.name in converted):
                continue
            # A Try-it mismatch raises (a check-7 FAIL); the export already refused it.
            units = [*entry_items(self.root, self.book, entry_dir, "unit"),
                     *tryit_items(self.root, self.book, entry_dir)]
            for item in units:
                try:
                    entry = answers.case_entry(self.root, self.book, item)
                except ValueError as error:
                    out[item.key] = (item, None, error)
                    continue
                if entry is None:
                    continue
                kind = item_kind(self.root, self.book, item)[0]
                try:
                    check = {}
                    if entry.fixture is not None:
                        # Read independently of the shipped check: the `lines` format (check 8
                        # holds the shipped one to it).
                        check = {"answer_format": dict(answers.LINES_FORMAT)}
                    elif kind in HASHED_KINDS:
                        fmt, _ = answers.answer_format(item, answers.canonical_text(item, kind))
                        check = {"answer_format": fmt}
                    out[item.key] = (item, entry, answers.case_export(item, entry, check))
                except ValueError as error:
                    out[item.key] = (item, entry, error)
        return out

    # -- check 8: converted fixtures (plan acsl-cases-001) --

    @cached_property
    def converted_units(self) -> frozenset[str]:
        """The opt-in list's units, read from the repo (empty when it cannot be read: the export
        then fails on it, and check 8 reports it)."""
        from tools.cases import converted_units

        try:
            return converted_units(self.root, self.book)
        except ValueError:
            return frozenset()

    @cached_property
    def converted_items(self) -> dict[str, object]:
        """item key -> the repo item, for every program exercise (`assets/ex<N>.py`) of a unit the
        opt-in list converts."""
        from tools.cases import program_solver

        from .items import entry_items

        out: dict[str, object] = {}
        for entry_id, entry_dir in self.entry_dirs.items():
            if entry_id.startswith("unit-") and entry_dir.name in self.converted_units:
                for item in entry_items(self.root, self.book, entry_dir, "unit"):
                    if program_solver(item) is not None:
                        out[item.key] = item
        return out

    def _stdin_cases_findings(self, bundle: Bundle) -> list[str]:
        from tools.cases import converted_units, program_solver

        out: list[str] = []
        try:
            converted_units(self.root, self.book)
        except ValueError as error:
            out += [line for line in str(error).splitlines() if line.strip()]
        converted = self.converted_items
        for record, _index, item in _items(bundle):
            key, check = item["key"], item["check"]
            repo = converted.get(key)
            if repo is None:
                if check.get("kind") == "stdin-cases":
                    out.append(f"FAIL: {key}: ships a stdin-cases check, but it is not a program "
                               "exercise of a unit in fixture-cases.yaml")
                continue
            if check.get("kind") != "stdin-cases":
                out.append(f"FAIL: {key}: a converted program exercise ships a "
                           f"{check.get('kind')} check, not stdin-cases")
                continue
            extra = sorted(set(check) - STDIN_CASES_CHECK_KEYS)
            if extra:
                out.append(f"FAIL: {key}: its stdin-cases check carries {', '.join(extra)} (only "
                           f"{', '.join(sorted(STDIN_CASES_CHECK_KEYS))}; never an expected "
                           "output)")
            if check.get("match") != "line":
                out.append(f"FAIL: {key}: its stdin-cases check must match line by line")
            if check.get("answer_format") != answers.LINES_FORMAT:
                out.append(f"FAIL: {key}: its stdin-cases answer_format must be exactly "
                           f"{answers.LINES_FORMAT}")
            if not isinstance(item.get("cases"), list):
                out.append(f"FAIL: {key}: a stdin-cases item ships no cases")
            stem = program_solver(repo).stem
            prefix = f"files/{record['id']}/fixtures/{stem}/"
            shipped = sorted(path for path in bundle.files if path.startswith(prefix))
            shipped += sorted(path for path in item.get("files", []) if path.startswith(prefix))
            for path in dict.fromkeys(shipped):
                out.append(f"FAIL: {key}: fixture file {path} of a converted item ships")
        return out

    def _case_findings(self, bundle: Bundle) -> list[str]:
        out: list[str] = []
        derived = self.case_exports
        for record, index, item in _items(bundle):
            key = item["key"]
            if "cases" not in item and "given" not in item:
                if key in derived:
                    out.append(f"FAIL: {key}: its cases.yaml entry ships no cases")
                continue
            if key not in derived:
                out.append(f"FAIL: {key}: ships cases without a cases.yaml entry")
                continue
            _item, _entry, export = derived[key]
            if isinstance(export, Exception):
                out.append(f"FAIL: {key}: its cases cannot be re-derived: {export}")
                continue
            out += self._case_projection(key, item, export)
            out += self._case_leaks(bundle, record, index, item, export)
        return out

    @staticmethod
    def _case_projection(key: str, item: dict, export) -> list[str]:
        out = []
        cases = item.get("cases")
        if not isinstance(cases, list) or len(cases) != len(export.cases):
            shipped = len(cases) if isinstance(cases, list) else "no"
            return [(f"FAIL: {key}: ships {shipped} cases, its cases.yaml entry has "
                     f"{len(export.cases)}")]
        if item.get("given") != export.given:
            out.append(f"FAIL: {key}: `given` is not its starter split at its declared givens")
        for shipped, expected in zip(cases, export.cases, strict=True):
            n = expected["n"]
            if not isinstance(shipped, dict):
                out.append(f"FAIL: {key}: case {n} is not an object")
                continue
            extra = sorted(set(shipped) - CASE_KEYS)
            if extra:
                out.append(f"FAIL: {key}: case {n} carries {', '.join(extra)} (the typed case "
                           f"projection admits only {', '.join(sorted(CASE_KEYS))})")
            form = set(shipped) & {"given", "setup", "expr", "stdin"}
            if form not in CASE_FORMS:
                out.append(f"FAIL: {key}: case {n} has no single form ({sorted(form)})")
            inputs = {k: v for k, v in shipped.items() if k != "hash"}
            if inputs != {k: v for k, v in expected.items() if k != "hash"}:
                out.append(f"FAIL: {key}: case {n}'s inputs are not its cases.yaml entry's")
            if shipped.get("hash") != expected["hash"]:
                out.append(f"FAIL: {key}: case {n}'s hash does not match its re-derived "
                           "observation")
        return out

    def _case_leaks(self, bundle: Bundle, record: dict, index: int, item: dict,
                    export) -> list[str]:
        key = item["key"]
        prefix = f"{record['file']}:items/{index}/"
        page = [s for s in bundle.strings if s.where.startswith(prefix) and counted(s)
                and not any(s.where[len(prefix):].startswith(skip) for skip in CASE_LEAK_SKIP)]
        own = "\n".join([item.get("statement_md", ""), item.get("starter", "")])
        fmt = item["check"].get("answer_format") or {"case": "sensitive"}
        out = []
        for run in export.runs[1:]:
            texts = [normalise(run.stdout, case="sensitive",
                               whitespace=fmt.get("whitespace", "collapse"))]
            if run.observed and run.canonical is not None:
                texts.append(run.canonical)
            for text in texts:
                words = _canonical_words(text)
                if not words or (len(words) == 1 and len(words[0]) <= PUBLIC_WORD):
                    continue
                folded = fmt.get("case") == "insensitive"
                case = "insensitive" if folded else "sensitive"
                if _contains_canonical(own, text, case):
                    continue
                where = [s.where for s in page if _contains_canonical(s.value, text, case)]
                if where:
                    out.append(f"FAIL: {key}: case {run.n}'s expected result leaked into "
                               f"{', '.join(where[:3])}")
        return out

    def _tie_tryit_panel(self, bundle: Bundle) -> list[str]:
        """A Try-it item's `statement_md` and `starter` (never counted: they repeat the panel) equal
        its `tryit-panel` block's Markdown below the heading and its code; only a `try-it` item
        is keyed `…/lesson/<id>`."""
        from .lesson import panel_statement

        out = []
        for record, document in _entry_docs(bundle):
            panels = {block["key"]: block for block in (document["lesson"] or {}).get("blocks", [])
                      if block.get("type") == "tryit-panel"}
            for item in document["items"]:
                if item.get("kind") != "try-it":
                    if _is_tryit_key(item["key"]):
                        out.append(f"FAIL: {item['key']}: only a Try-it item is keyed by a "
                                   "lesson cell")
                    continue
                panel = panels.get(item.get("block"))
                if panel is None:
                    out.append(f"FAIL: {item['key']}: names no tryit-panel block of "
                               f"{record['id']}")
                    continue
                if (item["statement_md"] != panel_statement(panel.get("md", ""))
                        or item["starter"] != panel.get("code")):
                    out.append(f"FAIL: {item['key']}: statement_md or starter is not its panel's")
        return out

    def _tie_given_split(self, bundle: Bundle) -> list[str]:
        """Held by check 7 (`_case_projection` compares `given` with the re-derived split); here
        only the shape: every `given` string sits on an item that also ships cases."""
        return [f"FAIL: {item['key']}: ships `given` without cases"
                for _record, _index, item in _items(bundle) if "given" in item
                and "cases" not in item]

    def _tie_case_inputs(self, bundle: Bundle) -> list[str]:
        """Held by check 7 (`_case_projection` compares every case's inputs with its entry's)."""
        return []

    def _visibility_findings(self, bundle: Bundle) -> list[str]:
        return [f"FAIL: {item['key']}: answer_visibility none but answer_md ships"
                for _record, _index, item in _items(bundle)
                if item.get("answer_visibility") == "none" and "answer_md" in item]

    def _prose_findings(self, bundle: Bundle, baseline: list[Source]) -> list[str]:
        labels = {(record["id"], item["label"]): item["key"] for record, _i, item in _items(bundle)}
        # A lesson-solutions.ipynb paragraph is owned by `Try it: <id>` (`answers`), not the label.
        labels.update({(record["id"], f"{TRYIT_LABEL}{item['key'].rsplit('/', 1)[-1]}"): item["key"]
                       for record, _i, item in _items(bundle) if item.get("kind") == "try-it"})
        corpus: dict[str, answers.HiddenSource] = {}
        for paragraph in self.hidden_prose:
            text = _squash(paragraph.text)
            key = labels.get((paragraph.entry, paragraph.item or ""))
            canonical = self.canonicals.get(key) if key else None
            if len(text) >= PROSE_MIN or (canonical and _contains_canonical(
                    paragraph.text, canonical[1], canonical[2])):
                corpus.setdefault(text, paragraph)
        self.stats["hidden_prose"] = len(corpus)
        places = [(s.where, _squash(s.value)) for s in bundle.strings]
        places += [(path, _squash(text)) for path, text in bundle.files.items() if text is not None]
        shipped_text = SEPARATOR.join(text for _, text in places)
        allowed_text = SEPARATOR.join(_squash(source.text) for source in baseline)
        out = []
        for text, paragraph in corpus.items():
            shipped = shipped_text.count(text)
            if not shipped:
                continue
            allowed = allowed_text.count(text)
            if shipped > allowed:
                where = [place for place, value in places if text in value][:3]
                out.append(f"FAIL: {self.book}: {paragraph.origin}: solution prose leaked into "
                           f"{', '.join(where)} ({shipped} occurrence(s), {allowed} in exported "
                           f"sources)")
        return out

    # -- the tie checks: every string field check 2 does not count (`TIES`) --

    def _tie_findings(self, bundle: Bundle) -> list[str]:
        """Each named tie check (`TIES`) over the bundle; one that cannot read it gives a FAIL."""
        out: list[str] = []
        for name in TIES:
            try:
                out += getattr(self, "_tie_" + name.replace(" ", "_"))(bundle)
            except (KeyError, IndexError, TypeError, ValueError, AttributeError) as error:
                out.append(f"FAIL: {self.book}: tie check {name!r} could not read the bundle "
                           f"({type(error).__name__}: {error})")
        return out

    @staticmethod
    def _held(bundle: Bundle, tie: str) -> list[BundleString]:
        return [string for string in bundle.strings if tie_of(string) == tie]

    def _cells(self, entry_id: str, stem: str):
        """The cells of an entry's `stem` notebook, or None when there is no such notebook."""
        if (entry_id, stem) not in self._cells_cache:
            entry_dir = self.entry_dirs.get(entry_id)
            path = entry_dir / f"{stem}.ipynb" if entry_dir is not None else None
            self._cells_cache[entry_id, stem] = (
                nbformat.reads(self._read(path), as_version=4).cells
                if path is not None and stem in STEMS and path.is_file() else None)
        return self._cells_cache[entry_id, stem]

    def _key_cell(self, key: str):
        """(entry id, stem, cell index, cells, suffix parts) of a block or item key, or None when the
        key names no cell of a notebook the book maps."""
        parts = key.split("/") if isinstance(key, str) else []
        if len(parts) != 4 or parts[0] != self.book:
            return None
        entry_id, stem, rest = parts[1], parts[2], parts[3]
        cell_id, *suffix = rest.split("#")
        cells = self._cells(entry_id, stem)
        if cells is None:
            return None
        index = next((i for i, cell in enumerate(cells) if cell.get("id") == cell_id), None)
        return None if index is None else (entry_id, stem, index, cells, suffix)

    def _valid_key(self, key: str) -> bool:
        glossary = re.fullmatch(rf"{re.escape(self.book)}/back-matter/glossary/([^/#]+)", key or "")
        if glossary:
            return glossary[1] in self.registry.ids
        found = self._key_cell(key)
        if found is None:
            return False
        entry_id, _stem, _index, _cells, suffix = found
        for position, part in enumerate(suffix):
            if position == 0 and part.isdigit() and int(part) >= 1:
                continue
            if position == len(suffix) - 1 and part == "predict":
                continue
            if (position == 0 and len(suffix) == 1 and part == PANEL and _stem == "lesson"
                    and is_tryit_cell(_cells[_index])):
                continue  # a Try-it's panel block (schema 3.0.0)
            name = part.removeprefix("asset:")
            if (position == 0 and part.startswith("asset:") and ".." not in name.split("/")
                    and (self.entry_dirs[entry_id] / "assets" / name).is_file()):
                continue
            return False
        return True

    def _tie_schema(self, bundle: Bundle) -> list[str]:
        out = schema_findings("book.json", bundle.documents["book.json"], "book_file")
        for name, document in bundle.documents.items():
            if name != "book.json":
                out += schema_findings(name, document, "entry_file")
        return out

    def _tie_keys(self, bundle: Bundle) -> list[str]:
        return [f"FAIL: {self.book}: {s.where}: key names no cell of a mapped notebook ({s.value})"
                for s in self._held(bundle, "keys") if not self._valid_key(s.value)]

    def _tie_ids(self, bundle: Bundle) -> list[str]:
        book = bundle.documents["book.json"]
        out = []
        for string in self._held(bundle, "ids"):
            document, _, pointer = string.where.partition(":")
            if pointer == "book/id":
                ok = string.value == self.book
            elif document == "book.json" and re.fullmatch(r"entries/\d+/file", pointer):
                record = book["entries"][int(pointer.split("/")[1])]
                ok = string.value == f"entries/{record['id']}.json"
            elif pointer == "entry/id":
                ok = document == f"entries/{string.value}.json" and string.value in self.entry_dirs
            else:
                ok = string.value in self.entry_dirs
            if not ok:
                out.append(f"FAIL: {self.book}: {string.where}: not the book's or a syllabus "
                           f"entry's id ({string.value})")
        return out

    def _tie_paths(self, bundle: Bundle) -> list[str]:
        out = []
        for string in self._held(bundle, "paths"):
            if string.value not in bundle.files:
                out.append(f"FAIL: {self.book}: {string.where}: names no copied file "
                           f"({string.value})")
        for path in bundle.files:
            entry_dir = self.entry_dirs.get(path.split("/")[1]) if path.count("/") >= 2 else None
            source = _file_source(entry_dir, path) if entry_dir is not None else None
            if source is None or not source.is_file():
                out.append(f"FAIL: {self.book}: {path}: copied file has no repo source")
        return out

    def _tie_release(self, bundle: Bundle) -> list[str]:
        book = bundle.documents["book.json"]
        release = book.get("release") or {}
        tag = release.get("tag")
        out = []
        if tag != UNRELEASED and not (isinstance(tag, str) and RELEASE_TAG.match(tag)):
            out.append(f"FAIL: {self.book}: book.json release.tag is not `{UNRELEASED}` or "
                       f"`pdfs-<date>` ({tag})")
        elif book.get("pdfs") != pdf_links(self.book, tag):
            out.append(f"FAIL: {self.book}: book.json pdfs are not the links of release {tag}")
        return out

    def _tie_settings(self, bundle: Bundle) -> list[str]:
        settings = bundle.documents["book.json"].get("settings")
        if settings != json.loads(dumps(_settings(self.root, self.book))):
            return [f"FAIL: {self.book}: book.json settings differ from the book's config"]
        return []

    def _blocks(self, bundle: Bundle):
        """Every block of the bundle (lesson, intro, `before`, outro) with its owning entry id."""
        for record, document in _entry_docs(bundle):
            for block in (document["lesson"] or {}).get("blocks", []):
                yield record["id"], block
            for block in [*document["intro"], *document["outro"]]:
                yield record["id"], block
            for item in document["items"]:
                for block in item["before"]:
                    yield record["id"], block

    def _tie_routes(self, bundle: Bundle) -> list[str]:
        return [f"FAIL: {block['key']}: route {block['route']} is not a route_code route of a "
                f"{block['type']} block"
                for _entry, block in self._blocks(bundle)
                if "route" in block and ROUTE_TYPES.get(block["route"]) != block["type"]]

    def _tie_figures(self, bundle: Bundle) -> list[str]:
        out = []
        for _entry, block in self._blocks(bundle):
            if "figure" not in block:
                continue
            stdin = None
            if block.get("route") == "tryit+figure" and isinstance(block.get("sample_input"), str):
                stdin = "\n".join(block["sample_input"].split(" | ")) + "\n"
            try:
                replay = json.loads(json.dumps(turtle_segments(block["code"], stdin=stdin)))
            except Exception as error:  # noqa: BLE001 - any replay failure is a mismatch
                replay = f"replay failed: {error}"
            if block["figure"] != replay:
                out.append(f"FAIL: {block['key']}: turtle figure differs from the replay of its "
                           f"code")
        for record, _index, item in _items(bundle):
            entry_dir = self.entry_dirs.get(record["id"])
            expected = []
            if (entry_dir is not None and item.get("answer_visibility") == "after-attempt"
                    and isinstance(item.get("number"), int)):
                try:
                    expected = json.loads(json.dumps(answers.answer_figures(entry_dir,
                                                                            item["number"])))
                except Exception as error:  # noqa: BLE001 - any replay failure is a mismatch
                    expected = f"replay failed: {error}"
            if item.get("answer_figures", []) != expected:
                out.append(f"FAIL: {item['key']}: answer_figures differ from the replay of its "
                           f"released answer programs")
        return out

    def _tie_timings(self, bundle: Bundle) -> list[str]:
        from tools.cases import program_solver

        cache = TimingCache(self.root, self.book)
        out = []
        for record, _index, item in _items(bundle):
            check = item["check"]
            if check.get("kind") == "stdin-cases":
                # No fixture URL ships: the stem is the repository item's solver.
                repo = self.converted_items.get(item["key"])
                if repo is None:
                    continue  # check 8 reports it
                stem = program_solver(repo).stem
            elif check.get("kind") == "fixtures":
                stem = FIXTURE.match(check["cases"][0]["in_file"].split("/", 2)[2])[1]
            else:
                continue
            entry_dir = self.entry_dirs.get(record["id"])
            found = cache.entry(item["key"])
            fingerprint = (answers.item_fingerprint(entry_dir, stem)
                           if entry_dir is not None else None)
            if found is None or check.get("cpu_ms") != found.get("cpu_ms"):
                out.append(f"FAIL: {item['key']}: check.cpu_ms is not its entry in "
                           f"{CACHE_DIR}/{self.book}.json")
            elif fingerprint is None or found.get("fingerprint") != fingerprint:
                out.append(f"FAIL: {item['key']}: stale timing in {CACHE_DIR}/{self.book}.json")
        return out

    def _tie_tags(self, bundle: Bundle) -> list[str]:
        out = []
        for _entry, block in self._blocks(bundle):
            if not block.get("tags"):
                continue
            found = self._key_cell(block["key"])
            allowed = set(found[3][found[2]].metadata.get("tags", [])) if found else set()
            for tag in block["tags"]:
                if tag not in allowed:
                    out.append(f"FAIL: {block['key']}: tag {tag} is not a tag of its source cell")
        return out

    def _tie_registry(self, bundle: Bundle) -> list[str]:
        out = []
        projection = [dict(concept) for concept in self.registry.concepts]
        if bundle.documents["book.json"].get("concepts") != projection:
            out.append(f"FAIL: {self.book}: book.json concepts are not the registry's exported "
                       f"projection")
        out += [f"FAIL: {self.book}: {s.where}: not a registered concept id ({s.value})"
                for s in self._held(bundle, "registry")
                if not s.where.startswith("book.json:concepts/")
                and s.value not in self.registry.ids and not self._resolves(s.value)]
        return out

    def _resolves(self, concept_id: str) -> bool:
        """A qualified `<book>:<id>` whose id is in the named book's registry (memoised)."""
        if concept_id not in self._resolves_cache:
            self._resolves_cache[concept_id] = resolves(self.root, self.book, concept_id)
        return self._resolves_cache[concept_id]

    def _tie_concept_lists(self, bundle: Bundle) -> list[str]:
        """Path-sensitive (plan site-ux-001 C.3): `entry.concepts` is exactly the manifest's lists as
        `concepts.entry_concepts` qualifies them, and `teaches` sits only on a lesson cell's first
        block and equals that cell's `metadata.teaches`."""
        out = []
        for record, document in _entry_docs(bundle):
            entry_id = record["id"]
            entry_dir = self.entry_dirs.get(entry_id)
            if entry_dir is None:
                continue  # the ids tie reports it
            try:
                expected = entry_concepts(self.root, self.book, entry_dir, record["kind"])
            except QualificationError as error:
                out += str(error).splitlines()
                continue
            if document["entry"].get("concepts") != expected:
                out.append(f"FAIL: {self.book}: entries/{entry_id}.json: entry.concepts is not the "
                           f"manifest's lists after qualification")
            first: set[str] = set()
            for block in (document["lesson"] or {}).get("blocks", []):
                cell_key = block["key"].split("#", 1)[0]
                wanted = None
                if cell_key not in first:
                    first.add(cell_key)
                    found = self._key_cell(block["key"])
                    if found is not None:
                        metadata = found[3][found[2]].metadata
                        wanted = metadata.get("teaches") if "teaches" in metadata else None
                if block.get("teaches") != wanted:
                    out.append(f"FAIL: {block['key']}: teaches is not its source cell's "
                               f"metadata.teaches on the cell's first block")
            for block in [*document["intro"], *document["outro"],
                          *(b for item in document["items"] for b in item["before"])]:
                if "teaches" in block:
                    out.append(f"FAIL: {block['key']}: teaches outside a lesson block")
        return out

    def _tie_divisions(self, bundle: Bundle) -> list[str]:
        ladder = _settings(self.root, self.book).get("acsl_divisions", [])
        return [f"FAIL: {s.owner}: division {s.value} is not on the season ladder"
                for s in self._held(bundle, "divisions") if s.value not in ladder]

    def _entry_title(self, entry_id: str, kind: str, has_lesson: bool) -> str:
        cells = self._cells(entry_id, "lesson") if has_lesson else None
        if cells:
            return cells[0].source.splitlines()[0].removeprefix("# ")
        for cell in self._cells(entry_id, STEM.get(kind, "-")) or []:
            if cell.cell_type == "markdown" and cell.source.startswith("# "):
                return cell.source.splitlines()[0].removeprefix("# ").strip()
        return entry_id

    @cached_property
    def _exported_titles(self) -> dict[str, str]:
        """Every item's title as the exporter derives it from its heading (exact tie, content
        review 3): a title may not carry any other text, even text found in its own statement."""
        from .items import entry_content, tryit_items

        kinds = {"units": "unit", "checkpoints": "checkpoint", "projects": "project"}
        titles = {item.key: item.title for entry_dir in self.entry_dirs.values()
                  for item in entry_content(self.root, self.book, entry_dir,
                                            kinds[entry_dir.parent.name]).items}
        for entry_dir in self.entry_dirs.values():
            if kinds[entry_dir.parent.name] == "unit":
                titles.update({item.key: item.title
                               for item in tryit_items(self.root, self.book, entry_dir)})
        return titles

    def _tie_titles(self, bundle: Bundle) -> list[str]:
        book = bundle.documents["book.json"]
        out = []
        if book["book"]["title"] != book_title(self.root, self.book) or (
                book["book"]["subtitle"] != book_subtitle(self.root, self.book)):
            out.append(f"FAIL: {self.book}: book.json book title or subtitle is not books.yaml's")
        for record, document in _entry_docs(bundle):
            expected = self._entry_title(record["id"], record["kind"], bool(document["lesson"]))
            if record["title"] != expected or document["entry"]["title"] != expected:
                out.append(f"FAIL: {self.book}: {record['id']}: entry title is not the H1 of its "
                           f"notebook")
            for item in document["items"]:
                if item.get("kind") == "try-it":
                    if item["label"] != f"{TRYIT_LABEL}{item['title']}":
                        out.append(f"FAIL: {item['key']}: label {item['label']} is not "
                                   f"`{TRYIT_LABEL}<title>`")
                    if item["title"] != self._exported_titles.get(item["key"]):
                        out.append(f"FAIL: {item['key']}: title is not the Try-it's heading text")
                    continue
                label = LABEL.match(item["label"])
                if not label or (isinstance(item.get("number"), int)
                                 and int(label[2]) != item["number"]):
                    out.append(f"FAIL: {item['key']}: label {item['label']} is not "
                               f"`<kind> <number>`")
                if item["title"] != self._exported_titles.get(item["key"]):
                    out.append(f"FAIL: {item['key']}: title is not the item's heading text")
        return out

    def _tie_predict_program(self, bundle: Bundle) -> list[str]:
        out = []
        for _record, _index, item in _items(bundle):
            check = item["check"]
            if check.get("kind") == "predict":
                program = _squash(check.get("program", ""))
                if program and program not in _squash(item["starter"]) and program not in _squash(
                        item["statement_md"]):
                    out.append(f"FAIL: {item['key']}: check.program is not the item's own code")
        return out

    def _tie_assert_functions(self, bundle: Bundle) -> list[str]:
        out = []
        for _record, _index, item in _items(bundle):
            check = item["check"]
            if check.get("kind") == "asserts":
                try:
                    called = {node.func.id for node in ast.walk(ast.parse(check.get("source", "")))
                              if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)}
                except SyntaxError:
                    called = set()
                if not set(check.get("functions", [])) <= called:
                    out.append(f"FAIL: {item['key']}: check.functions names a function the "
                               f"asserts do not call")
        return out

    def _tie_glossary_cards(self, bundle: Bundle) -> list[str]:
        out = []
        book = bundle.documents["book.json"]
        glossary = {record["concept"]: record["definition_md"] for record in book.get("glossary", [])}
        terms = {record["concept"]: record["term"] for record in book.get("glossary", [])}
        for _record, document in _entry_docs(bundle):
            for card in document["cards"]:
                if card.get("kind") != "concept":
                    continue
                if card.get("definition_md") != glossary.get(card.get("concept")):
                    out.append(f"FAIL: {card['key']}: concept card definition_md differs from "
                               f"the glossary")
                if card.get("term") != terms.get(card.get("concept")):
                    out.append(f"FAIL: {card['key']}: concept card term differs from the glossary")
                if not set(card.get("distractors", [])) <= set(terms.values()):
                    out.append(f"FAIL: {card['key']}: concept card distractor is not a glossary "
                               f"term")
        return out


def answer_model_findings(root: Path, book: str, bundle_dir: Path) -> list[str]:
    """Checks 1-6 of plan 101 Phase F over the bundle written in `bundle_dir`."""
    return AnswerModel(root, book).findings(bundle_dir)

