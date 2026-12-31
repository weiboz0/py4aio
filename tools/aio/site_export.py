"""The aio site export: an aio book's bundle entries and book fields (design 014 D7; plan aio-003 D).

`tools/export/bundle.py` `export_book` branches here for a `content_model: aio` book, right after
its `site` gate, and shares only the tail (schema validation, duplicate keys, content hash, write,
report). No py4kids-only reader (`book_registry`, `tools.publish.entries`, `publication_config`)
is called for an aio book.

The bundle boundary is the aio Student Edition (`tools/aio/publish.py`, edition `student`):

- **Units** (publication `chapters` order): the lesson as `parts` (the overview `lesson.ipynb`, then
  `lessons/NN-*.ipynb`), the `review.ipynb` page, and one `practice` item per manifest row.
  In-lesson and review answer units (`<details>`, ANSWER_HEADING sections, ANSWER_PARAGRAPH
  paragraphs, found with the publisher's own parsers) become collapsed `answer-reveal` blocks.
  Every code block and item is `runnable: false` until aio-003b.
- **Practice answers** ship only when `Publisher.selected(row)` is true (the Student Edition's
  selector, Set A): `answer_md` is the publisher's own `_solution_emitter` text, and a Set A MC item
  with a letter key gets an `answer` check. Every other item is a self-check with no answer, and its
  solution notebook is never opened.
- **Mock tests** (publication `mocktests` order): one `mocktest` item per problem `pNN`, from the
  `test.md` front matter and body, `theory/*.md` and `problems/*.ipynb`. The manifest is read only
  through `mock_rows` (allow-listed fields); `solutions/**`, `rubric.md` and `data/**` are never
  opened by the export path.

Hidden sources (`*_solution.ipynb` of an unselected row, every `lesson-solutions.ipynb`,
`mocktests/*/solutions/**`, `rubric.md`)
are opened in exactly two places: `_selected_solution` (behind `selected(row)`) and `LeakGuard`
(D.10), which scans every text-bearing bundle string for hidden-only signatures before the write.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

from tools.aio import site_outputs
from tools.aio.books import (
    BookSpec,
    PublicationConfig,
    load_book_catalog,
    load_publication_config,
    unit_dir,
)
from tools.aio.checks.answerkey import MARKER_RE
from tools.aio.publish import (
    FRONT_MATTER,
    TAG,
    Chapter,
    Publisher,
    answer_regions,
    fence_code,
    parse_details,
    practice_title,
    title_text,
)
from tools.export.cards import concept_cards
from tools.export.ids import item_key, missing_id_findings
from tools.export.normalise import answer_hash

MC_TYPES = frozenset({"mc", "mc-normal-form", "mc-multipart"})
MC_FORMAT = {"case": "insensitive", "hint": "One letter, A–E"}
ANSWER_NAME = re.compile(r"^(?:answer_p\d+\w*|ANSWER|answer)$")
LETTER = re.compile(r"^[A-E]$")
METADATA_PARAGRAPH = re.compile(r"^\*\*(?:Type|Set|Concepts|Program layer):\*\*")
# A cross-book unit link as the sources write it (`../../../../aio-ml/units/<folder>/lesson.ipynb`)
# becomes that entry's site URL; any other relative notebook link becomes its text (fable review).
BOOK_LINK = re.compile(r"\]\((?:\.\./)+(aio-ml|aio-dl)/units/([^/()\s]+)/[^()\s]*\)")
NOTEBOOK_LINK = re.compile(r"\[([^\]]*)\]\((?![a-z][a-z0-9+.-]*:|/)[^()\s]*\.ipynb\)")
API_CARD = "<!-- api-card -->"
COMMENT_LINE = re.compile(r"^[ \t]*<!--.*?-->[ \t]*(?:\n|$)", re.MULTILINE)
SLOT = re.compile(r"YOUR CODE HERE", re.IGNORECASE)
# D.4 requirement routes: bold prompt leads (route 1), "must:" bullets (route 2), else generic.
PROMPT_LEAD = re.compile(
    r"^\*\*(?:(?:Task|Part|Compute|Program|Claim|Scenario|Reasoning)\b|\(\w+\))")
# Metadata is never a requirement: the listed leads, and the `**<Program|Compute …>:**` colon form
# of aio-dl's first-cell metadata (`**Program layer:**`, `**Compute:**`); a prompt such as
# `**Program.**` or `**Compute the …**` still counts (plan aio-003 D.4, coordinator decision).
NEVER_LEAD = re.compile(
    r"^\*\*(?:(?:Type|Set|Concepts|Banned|Qualified|Time|Minutes|Remediation|Data|Your answer)\b"
    r"|(?:Program|Compute)[^*]*:\*\*)")
BULLET = re.compile(r"^(?:[-*+]|\d+[.)])\s+")
BOLD_LEAD = re.compile(r"^\*\*(.+?)\*\*\s*(.*)\Z", re.DOTALL)
SENTENCE = re.compile(r"^(.+?[.!?:])(?=\s|$)")
GENERIC = {"A": "I worked the problem and wrote down my answer",
           "B": "I worked the problem and can justify each step",
           "C": "I worked the problem and can justify each step"}
CANONICAL = re.compile(r"<!--\s*syllabus-canonical\s*-->\s*```yaml\n(.*?)\n```", re.DOTALL)
MOCK_ROW_FIELDS = ("id", "points", "type", "files", "day", "difficulty", "concepts")
MOCK_PROBLEM = re.compile(r"^r\d+-\d{3}-(p\d+)(?:-(\d+))?$")
GLOSSARY_LINE = re.compile(
    r"^\*\*(?P<term>.+?)\*\* — (?P<definition>.+?)\s*\*\((?P<labels>[^)]+)\)\*[ \t]*$")
GLOSSARY_CONCEPT = re.compile(r"^<!-- concept: (?P<concept>[\w-]+)(?:; index: [^>]+?)? -->\s*$")
BANNED_KEYS = frozenset({"answer_key", "answer_tolerance", "spec"})
IMAGE = "image/png"


class AioExportError(ValueError):
    """An aio export failure; `findings` are `FAIL:` lines."""

    def __init__(self, findings: list[str]):
        self.findings = list(findings)
        super().__init__("\n".join(self.findings))


@dataclass
class AioExport:
    """What `export_book` needs from the adapter: documents, files, keys, report and the guard."""

    book_doc: dict  # book.json without `release`
    documents: dict[str, dict]  # `entries/<id>.json` -> document
    files: dict[str, bytes]  # `files/<entry>/...` -> bytes
    keys: list[str]
    report: dict
    guard: LeakGuard


# --- small helpers ------------------------------------------------------------------------------


def _norm(text: str) -> str:
    return " ".join(text.split())


def _read_cells(path: Path) -> list[dict[str, Any]]:
    """A notebook's cells with joined sources, ids, tags and outputs (read raw, never executed)."""
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    cells = []
    for cell in raw.get("cells", []):
        source = cell.get("source", "")
        if isinstance(source, list):
            source = "".join(source)
        cells.append({"cell_type": cell.get("cell_type", ""), "source": source,
                      "id": cell.get("id"), "tags": list((cell.get("metadata") or {}).get("tags", [])),
                      "outputs": cell.get("outputs")})
    return cells


def _clean(md: str) -> str:
    """Markdown without whole-line HTML comments (`<!-- api-teach -->`), which the site's renderer
    (`html: false`) would print as text, with notebook links rewritten for the site (`BOOK_LINK`)."""
    return site_links(COMMENT_LINE.sub("", md)).strip()


def site_links(md: str) -> str:
    """Notebook links rewritten for the site: a cross-book unit link to its entry URL, any other
    relative `.ipynb` link to its text."""
    return NOTEBOOK_LINK.sub(r"\1", BOOK_LINK.sub(r"](/\1/\2/)", md))


def _paragraphs(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]


def _block(key: str, kind: str, tags: list[str] | None = None) -> dict:
    return {"key": key, "type": kind, "needs_prelude": False, "prelude": [], "files": [],
            "concepts": [], "probe": None, "tags": list(tags or [])}


def _summary(raw: str) -> str:
    plain = " ".join(TAG.sub("", raw).split())
    return plain or "Answers"


def _output_text(outputs: Iterable[dict]) -> tuple[str, list[bytes]]:
    """Text outputs (stream, `text/plain` of a result without an image, errors) and PNG bytes."""
    text: list[str] = []
    images: list[bytes] = []
    for output in outputs or []:
        kind = output.get("output_type")
        if kind == "stream":
            value = output.get("text", "")
            text.append("".join(value) if isinstance(value, list) else str(value))
        elif kind in ("execute_result", "display_data"):
            data = output.get("data") or {}
            if IMAGE in data:
                value = data[IMAGE]
                value = "".join(value) if isinstance(value, list) else str(value)
                images.append(base64.b64decode(value))
            elif "text/plain" in data:
                value = data["text/plain"]
                value = "".join(value) if isinstance(value, list) else str(value)
                text.append(value if value.endswith("\n") else value + "\n")
        elif kind == "error":
            text.append(f"{output.get('ename', 'Error')}: {output.get('evalue', '')}\n")
    return "".join(text), images


# --- MC keys and requirements (D.4) -------------------------------------------------------------


def _letter(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str) and LETTER.match(node.value):
        return node.value
    return None


def _key_compare(node: ast.AST) -> str | None:
    """`<answer name> == "<letter>"` -> the letter."""
    if (isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], ast.Eq)
            and isinstance(node.left, ast.Name) and ANSWER_NAME.match(node.left.id)):
        return _letter(node.comparators[0])
    return None


def mc_key(sources: Iterable[str]) -> str | None:
    """The letter key of an MC solution notebook's code cells, or None (D.4).

    1. The last simple assignment of a one-letter `"A"`-`"E"` literal to `answer_pNN*`, `ANSWER` or
       `answer` (`answerkey._answer_literal`'s rule, extended to those names);
    2. else the last top-level `assert` whose test is, or has as a conjunct of a top-level `and`,
       `<one of those names> == "<letter>"`.
    """
    literal: str | None = None
    asserted: str | None = None
    for source in sources:
        try:
            tree = ast.parse(source)
        except SyntaxError:
            continue
        for statement in tree.body:
            if (isinstance(statement, ast.Assign) and len(statement.targets) == 1
                    and isinstance(statement.targets[0], ast.Name)
                    and ANSWER_NAME.match(statement.targets[0].id)):
                letter = _letter(statement.value)
                if letter:
                    literal = letter
            elif isinstance(statement, ast.Assert):
                test = statement.test
                conjuncts = (test.values if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And)
                             else [test])
                for conjunct in conjuncts:
                    letter = _key_compare(conjunct)
                    if letter:
                        asserted = letter
                        break
    return literal or asserted


def _requirement(paragraph: str) -> str:
    match = BOLD_LEAD.match(paragraph)
    if not match:
        return _norm(paragraph.replace("**", ""))
    lead = _norm(match[1])
    rest = _norm(re.split(r"\n\s*\*\*", match[2], maxsplit=1)[0])  # up to the next bold-lead line
    sentence = SENTENCE.match(rest)
    text = f"{lead} {sentence[1] if sentence else rest}".strip()
    return _norm(text.replace("**", ""))


def _bullets(paragraph: str) -> list[str]:
    items: list[list[str]] = []
    for line in paragraph.splitlines():
        if BULLET.match(line.strip()):
            items.append([BULLET.sub("", line.strip(), count=1)])
        elif items and line.strip():
            items[-1].append(line.strip())
    return [_norm(" ".join(item).replace("**", "")) for item in items if _norm(" ".join(item))]


def requirements(prompt_paragraphs: list[str], set_: str) -> tuple[int, list[str]]:
    """(route, checklist) from a statement's prompt paragraphs (D.4)."""
    leads = [p for p in prompt_paragraphs if PROMPT_LEAD.match(p) and not NEVER_LEAD.match(p)]
    if leads:
        return 1, [_requirement(p) for p in leads]
    for index, paragraph in enumerate(prompt_paragraphs[:-1]):
        if paragraph.rstrip().endswith("must:") and BULLET.match(prompt_paragraphs[index + 1]):
            found = _bullets(prompt_paragraphs[index + 1])
            if found:
                return 2, found
    return 3, [GENERIC.get(set_, GENERIC["B"])]


# --- statements ---------------------------------------------------------------------------------


def _is_slot(source: str) -> bool:
    if SLOT.search(source):
        return True
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return False
    return any(isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
               and ANSWER_NAME.match(s.targets[0].id) for s in tree.body)


def mock_requirements(problem: str, rows: list[dict]) -> list[str]:
    """A mock problem's checklist: `Part <problem>.<n>` per `-N` sub-part row, or one line for a
    problem with a single unnumbered row (`r1-001-p09`)."""
    number = int(problem[1:])
    parts = [MOCK_PROBLEM.match(str(row.get("id", ""))) for row in rows]
    if len(rows) == 1 and parts[0] and not parts[0][2]:
        return [f"I worked Problem {number} and can justify each step"]
    if not all(found and found[2] for found in parts):
        raise AioExportError([f"FAIL: {problem}: a multi-row mock problem needs a -N id on every row"])
    return [f"Part {number}.{int(found[2])}" for found in parts]


def render_statement(cells: list[dict], *, drop_metadata: bool) -> tuple[str, str, list[str]]:
    """(statement_md, starter, prompt paragraphs) of a statement notebook.

    The first cell's `# ` title paragraph is dropped (the item carries its title) and, with
    `drop_metadata`, so are its metadata paragraphs (`**Type:**` / `**Set:**`, which the site shows
    as a label, and aio-dl's `**Concepts:**` / `**Program layer:**` provenance lines). Given code is fenced; answer slots stay as written and also form the starter."""
    parts: list[str] = []
    slots: list[str] = []
    prompts: list[str] = []
    first = True
    for cell in cells:
        text = cell["source"]
        if cell["cell_type"] == "markdown":
            paragraphs = _paragraphs(text)
            if first:
                first = False
                if paragraphs and paragraphs[0].startswith("# "):
                    paragraphs = paragraphs[1:]
                if drop_metadata:
                    paragraphs = [p for p in paragraphs if not METADATA_PARAGRAPH.match(p)]
            if paragraphs:
                parts.append(_clean("\n\n".join(paragraphs)))
                prompts += paragraphs
        elif cell["cell_type"] == "code" and text.strip():
            parts.append(fence_code(text))
            if _is_slot(text):
                slots.append(text.strip("\n").rstrip())
    starter = "\n\n".join(slots)
    return "\n\n".join(parts), starter + "\n" if starter else "", prompts


# --- the mock-test manifest allow-list (D.5) ----------------------------------------------------


def mock_rows(manifest: dict) -> list[dict]:
    """The only reader of a mock-test manifest: each problem row's allow-listed fields.

    `answer_key`, `answer_tolerance`, `spec` (and every other field) never leave this function."""
    rows = []
    for raw in (manifest or {}).get("problems") or []:
        if not isinstance(raw, dict):
            continue
        rows.append({name: raw[name] for name in MOCK_ROW_FIELDS if name in raw})
    return rows


# --- concepts, glossary, notation (D.6-D.8) -----------------------------------------------------


def canonical_syllabus(book_root: Path) -> dict:
    text = (Path(book_root) / "syllabus.md").read_text(encoding="utf-8")
    match = CANONICAL.search(text)
    if not match:
        raise AioExportError([f"FAIL: {book_root.name}: syllabus.md has no syllabus-canonical yaml block"])
    return yaml.safe_load(match[1]) or {}


def resolve_label(label: str, folders: list[str]) -> str | None:
    """A glossary label -> its unit folder: aio-ml `C1` is the folder whose second segment is the
    code (`06-C1-…`); aio-dl `B2-019` is the folder with that prefix. None unless exactly one."""
    found = [name for name in folders
             if (len(name.split("-")) > 1 and name.split("-")[1] == label) or name.startswith(label + "-")]
    return found[0] if len(found) == 1 else None


def parse_glossary(text: str, folders: list[str], book: str) -> list[dict]:
    """`**term** — definition *(LABEL)*` + `<!-- concept: id -->` records (aio glossary parser)."""
    records: list[dict] = []
    failures: list[str] = []
    lines = text.splitlines()
    for number, line in enumerate(lines, 1):
        if not line.startswith("**"):
            continue
        match = GLOSSARY_LINE.match(line)
        if not match:
            if " — " in line:
                failures.append(f"FAIL: {book}: glossary line {number}: no `*(LABEL)*` unit tag")
            continue
        concept = GLOSSARY_CONCEPT.match(lines[number]) if number < len(lines) else None
        if not concept:
            failures.append(f"FAIL: {book}: glossary line {number} ({match['term']}): "
                            "no `<!-- concept: id -->` comment on the next line")
            continue
        entries: list[str] = []
        for label in (part.strip() for part in match["labels"].split(",")):
            folder = resolve_label(label, folders)
            if folder is None:
                failures.append(f"FAIL: {book}: glossary line {number} ({match['term']}): "
                                f"unresolved unit label {label!r}")
            elif folder not in entries:
                entries.append(folder)
        if entries:
            records.append({"term": match["term"], "definition_md": match["definition"].strip(),
                            "concept": concept["concept"], "units": [], "entries": entries})
    if failures:
        raise AioExportError(failures)
    return records


# --- the leak guard (D.10) ----------------------------------------------------------------------

# Text-bearing fields: `answer_model.COUNTED_FIELDS` plus the aio fields (plan aio-003 D.10).
TEXT_FIELDS = frozenset({
    "md", "code", "output", "sample_input", "statement_md", "starter", "answer_md", "requirements",
    "hint", "source", "name", "definition_md", "term", "reference_md", "also_check", "aliases",
    "summary", "instructions", "notation_md",
})
ASSIGNMENT = re.compile(r"^\s*(?:answer_p\d+\w*|ANSWER)\s*=\s*(?P<value>.+?)\s*$")
WORD = re.compile(r"(?<![\\A-Za-z])[A-Za-z]+")
LINE_MARKER = re.compile(r"^(?:>\s*)*(?:(?:[-*+]|\d+[.)])\s+)?")
TABLE_RULE = re.compile(r"^\s*\|?[\s:|-]*-{3,}[\s:|-]*\|?\s*$")


def _is_literal(text: str) -> bool:
    try:
        ast.literal_eval(text)
    except (ValueError, SyntaxError):
        return False
    return True


def prose_lines(text: str) -> list[str]:
    """Lines with at least three alphabetic words that are not LaTeX commands, outside display
    math (`\\[ … \\]`, `$$ … $$`) and table rules."""
    out: list[str] = []
    in_math = False
    for line in text.splitlines():
        stripped = line.strip()
        if in_math:
            if stripped.endswith(("\\]", "$$")):
                in_math = False
            continue
        if stripped.startswith("\\[") and not stripped.endswith("\\]"):
            in_math = True
            continue
        if stripped.startswith("$$") and (stripped == "$$" or not stripped[2:].endswith("$$")):
            in_math = True
            continue
        if stripped.startswith(("\\[", "$$")) or TABLE_RULE.match(stripped):
            continue
        if len(WORD.findall(stripped)) >= 3:
            out.append(LINE_MARKER.sub("", stripped))
    return out


def _token_bounded(text: str, signature: str) -> bool:
    """`signature` (no whitespace) occurs in `text` as a whole token."""
    start = text.find(signature)
    while start >= 0:
        before = text[start - 1] if start else " "
        stop = start + len(signature)
        after = text[stop] if stop < len(text) else " "
        continued = (after == "." and stop + 1 < len(text) and text[stop + 1].isdigit()) or (
            before == "." and start >= 2 and text[start - 2].isdigit())
        if not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_") \
                and not continued:
            return True
        start = text.find(signature, start + 1)
    return False


class _Index:
    """Normalised texts with a whitespace-token index, for fast signature containment."""

    def __init__(self, texts: Iterable[str]):
        self.texts = [_norm(text) for text in texts]
        self.tokens: dict[str, set[int]] = {}
        for number, text in enumerate(self.texts):
            for token in set(text.split(" ")):
                self.tokens.setdefault(token, set()).add(number)
        self.joined = "\n".join(self.texts)

    def where(self, signature: str) -> list[int]:
        """Indices of the texts containing `signature` (whole token when it has no whitespace)."""
        tokens = signature.split(" ")
        if len(tokens) == 1:
            if not _token_bounded(self.joined, signature):
                return []
            return [n for n, text in enumerate(self.texts) if _token_bounded(text, signature)]
        interior = tokens[1:-1]
        if interior:
            postings = sorted((self.tokens.get(token, set()) for token in interior), key=len)
            candidates = set(postings[0])
            for posting in postings[1:]:
                candidates &= posting
                if not candidates:
                    return []
        else:
            candidates = set(range(len(self.texts))) if signature in self.joined else set()
        return sorted(n for n in candidates if signature in self.texts[n])


@dataclass
class LeakGuard:
    """D.10: hidden-only signatures, checked against every text-bearing bundle string."""

    book: str
    corpus: list[tuple[str, str]] = field(default_factory=list)  # (where, text) the adapter may ship
    hidden: list[tuple[str, str]] = field(default_factory=list)  # (where, raw signature)
    _signatures: list[tuple[str, str]] | None = None

    def ship(self, where: str, text: str) -> None:
        self.corpus.append((where, text))

    def hide(self, where: str, text: str) -> None:
        signature = _norm(text)
        if signature:
            self.hidden.append((where, signature))

    def hide_notebook(self, path: Path, label: str) -> None:
        for index, cell in enumerate(_read_cells(path)):
            source = cell["source"]
            if cell["cell_type"] == "code":
                lines = [line for line in source.splitlines()
                         if line.strip() and not line.strip().startswith("#")]
                if lines:
                    self.hide(f"{label} cell {index}", source)
                for line in source.splitlines():
                    match = ASSIGNMENT.match(line)
                    if match and _is_literal(match["value"]):
                        self.hide(f"{label} cell {index} (answer)", line)
            elif cell["cell_type"] == "markdown":
                for paragraph in _paragraphs(source):
                    if len(_norm(paragraph)) >= 40:
                        self.hide(f"{label} cell {index}", paragraph)

    def signatures(self) -> list[tuple[str, str]]:
        """The hidden-only signatures: those found in no file of the shipped-source corpus."""
        if self._signatures is None:
            index = _Index(text for _where, text in self.corpus)
            seen: set[str] = set()
            out = []
            for where, signature in self.hidden:
                if signature in seen:
                    continue
                seen.add(signature)
                if not index.where(signature):
                    out.append((where, signature))
            self._signatures = out
        return self._signatures

    def check(self, contents: dict[str, bytes]) -> None:
        """Raise `AioExportError` on a banned JSON key or a hidden signature in shipped text."""
        findings: list[str] = []
        strings: list[tuple[str, str]] = []
        for relative in sorted(contents):
            data = contents[relative]
            if relative.endswith(".json") and not relative.startswith("files/"):
                document = json.loads(data)
                for pointer, key in _keys_in(document, relative):
                    if key in BANNED_KEYS:
                        findings.append(f"FAIL: {relative}:{pointer}: JSON key {key!r} never ships")
                strings += _text_strings(document, relative)
            elif relative.startswith("files/"):
                try:
                    strings.append((relative, data.decode("utf-8")))
                except UnicodeDecodeError:
                    continue
        index = _Index(text for _where, text in strings)
        for where, signature in self.signatures():
            for number in index.where(signature):
                shown = signature if len(signature) <= 60 else signature[:57] + "..."
                findings.append(f"FAIL: {self.book}: leak: {strings[number][0]} carries hidden text "
                                f"from {where}: {shown!r}")
        if findings:
            raise AioExportError(findings)


def _keys_in(value, pointer: str):
    if isinstance(value, dict):
        for key, child in value.items():
            yield f"{pointer}/{key}", key
            yield from _keys_in(child, f"{pointer}/{key}")
    elif isinstance(value, list):
        for number, child in enumerate(value):
            yield from _keys_in(child, f"{pointer}/{number}")


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, list):
        return [text for child in value for text in _strings(child)]
    if isinstance(value, dict):
        return [text for key, child in value.items() for text in [key, *_strings(child)]
                if isinstance(text, str)]
    return []


def _text_strings(value, where: str) -> list[tuple[str, str]]:
    """Every string under a text-bearing field (`TEXT_FIELDS`) of a bundle document."""
    out: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key in TEXT_FIELDS:
                out += [(f"{where}/{key}", text) for text in _strings(child)]
            else:
                out += _text_strings(child, f"{where}/{key}")
    elif isinstance(value, list):
        for number, child in enumerate(value):
            out += _text_strings(child, f"{where}/{number}")
    return out


# --- the exporter -------------------------------------------------------------------------------


class AioSiteExporter:
    def __init__(self, repo_root: Path, book_id: str):
        self.repo_root = Path(repo_root).resolve()
        self.book_id = book_id
        self.spec: BookSpec = load_book_catalog(self.repo_root).by_id(book_id)
        self.config: PublicationConfig = load_publication_config(self.spec)
        self.publisher = Publisher(self.repo_root, self.spec, self.config, "student")
        self.root = self.spec.root
        self.guard = LeakGuard(book_id)
        self.files: dict[str, bytes] = {}
        self.report: dict = {
            "book": book_id, "content_model": "aio", "probes": {}, "concept_findings": [],
            "tag_findings": [], "metadata_findings": [], "over_budget": {},
            "unmatched_samples": [], "single_token_outputs": [], "notes": {},
            "classification": {"total": 0, "confirmed": 0, "by_kind": {}, "unconfirmed": []},
            "routes": {"1": 0, "2": 0, "3": 0}, "mc_answer": [], "mc_self_check": [],
            "outputs": {"stored": [], "export_time": []}, "concept_units": {},
        }
        syllabus = canonical_syllabus(self.root)
        self.concepts = [c for c in syllabus.get("concepts") or [] if isinstance(c, dict)]
        self.concept_ids = {str(c["id"]) for c in self.concepts}
        imports = syllabus.get("imports") or {}
        self.imported = {f"{imports.get('book')}:{c}" for c in imports.get("concepts") or []}

    # paths -----------------------------------------------------------------------------------

    def rel(self, path: Path) -> str:
        return Path(path).relative_to(self.root).as_posix()

    def _check_ids(self, paths: Iterable[Path]) -> None:
        missing = [finding for path in paths for finding in missing_id_findings(path)]
        if missing:
            raise AioExportError(missing)

    def _concepts(self, where: str, ids: Iterable[str]) -> list[str]:
        out: list[str] = []
        for concept in ids:
            concept = str(concept)
            if concept not in self.concept_ids and concept not in self.imported:
                self.report["concept_findings"].append(
                    f"FAIL: {where}: concept {concept} is neither in the syllabus registry nor a "
                    "qualified import")
                continue
            if concept not in out:
                out.append(concept)
        return out

    def _manifest_lists(self, unit: str) -> dict[str, list[str]]:
        """A unit manifest's `concepts_taught` -> introduces and `concepts_used` -> practices, as
        strings, duplicates dropped in order (schema 2.1.0; plan site-ux-001 C.3)."""
        manifest = yaml.safe_load((unit_dir(self.root, unit) / "manifest.yaml")
                                  .read_text(encoding="utf-8")) or {}
        out: dict[str, list[str]] = {}
        for field_name, source in (("introduces", "concepts_taught"), ("practices", "concepts_used")):
            values = manifest.get(source) or []
            out[field_name] = list(dict.fromkeys(str(v) for v in values)) if isinstance(values, list) else []
        return out

    def entry_concepts(self, entry_id: str, unit: str) -> dict[str, list[str]]:
        """`entry.concepts` of a unit: each manifest id through `_concepts` (a syllabus id or a
        qualified import, exported as is; any other id is a `concept_findings` FAIL)."""
        return {field_name: self._concepts(f"{entry_id}/manifest.yaml:{field_name}", ids)
                for field_name, ids in self._manifest_lists(unit).items()}

    def entry_concepts_findings(self, entry_id: str, unit: str, document: dict) -> list[str]:
        """The aio equality check (the `_concepts` path; aio bundles skip answer_model): a unit's
        `entry.concepts` equals its manifest's lists exactly, and each id resolves."""
        exported = (document.get("entry") or {}).get("concepts")
        if exported != self._manifest_lists(unit):
            return [(f"FAIL: entries/{entry_id}.json: entry.concepts is not the manifest's "
                     "concepts_taught / concepts_used")]
        out = []
        for field_name, ids in exported.items():
            for concept in ids:
                if concept not in self.concept_ids and concept not in self.imported:
                    out.append(f"FAIL: entries/{entry_id}.json: entry.concepts.{field_name} "
                               f"{concept} is neither in the syllabus registry nor a qualified import")
        return out

    # notebooks -> blocks (D.2) ------------------------------------------------------------

    def _outputs(self, path: Path, cells: list[dict]) -> list[list[dict]]:
        """Per code cell outputs: all stored, or all from the export-time run (never mixed)."""
        code = [cell for cell in cells if cell["cell_type"] == "code"]
        if all(cell["outputs"] for cell in code):
            self.report["outputs"]["stored"].append(self.rel(path))
            return [cell["outputs"] for cell in code]
        fresh = site_outputs.notebook_outputs(self.repo_root, self.book_id, path)
        if len(fresh) != len(code):
            raise AioExportError([(f"FAIL: {self.rel(path)}: export-time outputs give {len(fresh)} "
                                   f"cells for {len(code)} code cells")])
        self.report["outputs"]["export_time"].append(self.rel(path))
        return [list(outputs or []) for outputs in fresh]

    def notebook_blocks(self, entry_id: str, unit: str, path: Path) -> tuple[str, list[dict]]:
        """(title, blocks) of a lesson, overview or review notebook (D.2)."""
        cells = _read_cells(path)
        stem = path.stem
        source_rel = self.rel(path)
        regions = answer_regions([{"cell_type": c["cell_type"], "source": c["source"]} for c in cells])
        outputs = iter(self._outputs(path, cells))
        corpus: list[str] = []
        blocks: list[dict] = []
        title = ""
        pending: dict[int, dict] = {}  # region index -> {"block", "pieces"}
        first_markdown = True

        def flush(number: int) -> None:
            state = pending.pop(number)
            md = "\n\n".join(piece for piece in state["pieces"] if piece.strip()).strip()
            if md:
                state["block"]["md"] = md
            else:
                blocks.remove(state["block"])

        for index, cell in enumerate(cells):
            for number, region in enumerate(regions):
                if number in pending and region.end == (index, 0):
                    flush(number)
            text, kind = cell["source"], cell["cell_type"]
            corpus.append(_clean(text) if kind == "markdown" else text)  # as it ships, not raw
            base = item_key(self.book_id, entry_id, stem, cell["id"])
            counter = [0]

            def key(base=base, counter=counter) -> str:
                counter[0] += 1
                return base if counter[0] == 1 else f"{base}#{counter[0]}"

            cell_outputs: list[dict] = next(outputs) if kind == "code" else []
            start = 0
            if kind == "markdown" and first_markdown:
                first_markdown = False
                lead = len(text) - len(text.lstrip())
                if text[lead:].startswith("# "):
                    end = text.find("\n\n", lead)
                    end = len(text) if end < 0 else end
                    title = title_text(text[lead:end], unit)
                    start = end
            cuts: list[tuple[int, int, int | None]] = []
            position = start
            for number, region in enumerate(regions):
                if region.end <= (index, 0) or region.start >= (index + 1, 0):
                    continue
                inside_start = region.start[1] if region.start[0] == index else 0
                inside_end = region.end[1] if region.end[0] == index else len(text)
                inside_start = max(inside_start, position)
                if inside_start > position:
                    cuts.append((position, inside_start, None))
                cuts.append((inside_start, inside_end, number))
                position = inside_end
            if position < len(text) or not cuts:
                cuts.append((position, len(text), None))
            for cut_start, cut_end, number in cuts:
                if number is None:
                    if kind == "markdown":
                        self._markdown_blocks(blocks, text, cut_start, cut_end, cell["tags"], key,
                                              f"{source_rel} cell {index}")
                    elif kind == "code" and text.strip():
                        blocks.append(self._code_block(entry_id, key(), cell, cell_outputs))
                    continue
                state = pending.get(number)
                if state is None:
                    block = _block(key(), "answer-reveal", cell["tags"])
                    block["summary"] = "Answers"
                    blocks.append(block)
                    state = pending[number] = {"block": block, "pieces": []}
                if kind == "markdown":
                    state["pieces"].append(self._section_text(text, cut_start, cut_end,
                                                              f"{source_rel} cell {index}"))
                elif kind == "code" and text.strip():
                    state["pieces"].append(fence_code(text))
                region = regions[number]
                if number in pending and region.end[0] == index and region.end[1] == cut_end:
                    flush(number)
        for number in sorted(pending):
            flush(number)
        self.guard.ship(source_rel, "\n".join(corpus))
        return title or stem, blocks

    @staticmethod
    def _section_text(text: str, start: int, end: int, where: str) -> str:
        """An answer section's text, a nested `<details>` shown as its bold name and body."""
        pieces: list[str] = []
        cursor = start
        for details in parse_details(text, where):
            if not (start <= details.start < end):
                continue
            pieces.append(text[cursor:details.start].strip())
            pieces.append(f"**{_summary(details.summary)}**")
            pieces.append(text[details.body_start:details.body_end].strip())
            cursor = details.end
        pieces.append(text[cursor:end].strip())
        return _clean("\n\n".join(piece for piece in pieces if piece))

    def _markdown_blocks(self, blocks: list[dict], text: str, start: int, end: int,
                         tags: list[str], key, where: str) -> None:
        piece = text[start:end]
        if piece.lstrip().startswith(API_CARD):
            body = _clean(piece.lstrip()[len(API_CARD):])
            if body:
                block = _block(key(), "notice", tags)
                block["md"] = body
                blocks.append(block)
            return
        cursor = start
        for details in parse_details(text, where):
            if not (start <= details.start < end):
                continue
            plain = _clean(text[cursor:details.start])
            if plain:
                block = _block(key(), "prose", tags)
                block["md"] = plain
                blocks.append(block)
            body = _clean(text[details.body_start:details.body_end])
            if body:
                block = _block(key(), "answer-reveal", tags)
                block["md"] = body
                block["summary"] = _summary(details.summary)
                blocks.append(block)
            cursor = details.end
        plain = _clean(text[cursor:end])
        if plain:
            block = _block(key(), "prose", tags)
            block["md"] = plain
            blocks.append(block)

    def _code_block(self, entry_id: str, key: str, cell: dict, outputs: list[dict]) -> dict:
        block = _block(key, "code", cell["tags"])
        block["code"] = cell["source"]
        block["runnable"] = False
        text, images = _output_text(outputs)
        if text:
            block["output"] = text  # never shipped-source corpus: an output is scanned, not exempt
        paths = []
        for data in images:
            path = f"files/{entry_id}/_outputs/{hashlib.sha256(data).hexdigest()}.png"
            self.files[path] = data
            if path not in paths:
                paths.append(path)
        if paths:
            block["images"] = paths
        return block

    # practice items (D.4) ------------------------------------------------------------------

    def _selected_solution(self, row: dict, unit: str) -> Path:
        """The one export-path opener of a practice solution: only behind `selected(row)`."""
        if not self.publisher.selected(row):
            raise AssertionError(f"{row.get('id')}: a solution is opened only when selected(row)")
        return unit_dir(self.root, unit) / str(row["solution_path"])

    def answer_md(self, row: dict, unit: str) -> str:
        """The solution text the Student Edition prints for a selected row (never re-derived)."""
        solution = self._selected_solution(row, unit)
        chapter = Chapter(file="site-answer.qmd", kind="answers", title="")
        self.publisher._solution_emitter(solution, unit, level=3)(chapter)
        text = site_links(chapter.text())
        self.guard.ship(self.rel(solution), text)  # the printed answer, as it ships
        return text

    def practice_item(self, entry_id: str, unit: str, row: dict, number: int) -> dict:
        statement = unit_dir(self.root, unit) / str(row["path"])
        cells = _read_cells(statement)
        set_ = str(row.get("set"))
        key = item_key(self.book_id, entry_id, statement.stem, cells[0]["id"])
        statement_md, starter, prompts = render_statement(cells, drop_metadata=True)
        # The exemption corpus is the rendered text, so a dropped metadata paragraph or a rewritten
        # link target is never exempt (sol content review, round 2).
        self.guard.ship(self.rel(statement), statement_md + "\n" + starter)
        selected = self.publisher.selected(row)
        item: dict = {
            "key": key, "kind": "practice", "number": number, "label": str(row["id"]),
            "title": practice_title(statement, unit), "division": [], "stretch": False,
            "concepts": self._concepts(key, row.get("concepts") or []),
            "statement_md": statement_md, "starter": starter, "files": [],
            "answer_visibility": "none", "before": [], "runnable": False,
            "set": set_, "type": str(row["type"]), "difficulty": str(row["difficulty"]),
        }
        check: dict | None = None
        if row["type"] in MC_TYPES and selected:
            solution = self._selected_solution(row, unit)
            letter = mc_key(c["source"] for c in _read_cells(solution) if c["cell_type"] == "code")
            if letter:
                check = {"kind": "answer",
                         "hash": answer_hash(key, letter, case=MC_FORMAT["case"]),
                         "answer_format": dict(MC_FORMAT), "turtle": False, "confirmed": False}
                self.report["mc_answer"].append(str(row["id"]))
                if row["type"] == "mc-multipart":
                    _route, found = requirements(prompts, set_)
                    rest = [line for line in found if not line.startswith("Part A")]
                    item["also_check"] = rest or ["Part B: I wrote my answer"]
            else:
                self.report["mc_self_check"].append(str(row["id"]))
        if check is None:
            route, found = requirements(prompts, set_)
            if not (row["type"] in MC_TYPES and selected):
                self.report["routes"][str(route)] += 1
            check = {"kind": "self-check", "requirements": found, "turtle": False,
                     "confirmed": False, "unlock": "checklist"}
        item["check"] = check
        if selected:
            item["answer_visibility"] = "after-attempt"
            item["answer_md"] = self.answer_md(row, unit)
        return item

    # entries --------------------------------------------------------------------------------

    def unit_entry(self, unit: str) -> tuple[str, dict]:
        folder = unit_dir(self.root, unit)
        entry_id = folder.name
        notebooks = [folder / "lesson.ipynb", *sorted((folder / "lessons").glob("*.ipynb"))]
        notebooks = [path for path in notebooks if path.is_file()]
        review = folder / "review.ipynb"
        rows = self.publisher.practices(unit)
        statements = [folder / str(row["path"]) for row in rows]
        self._check_ids([*notebooks, *([review] if review.is_file() else []), *statements])
        parts = []
        for path in notebooks:
            title, blocks = self.notebook_blocks(entry_id, unit, path)
            parts.append({"title": title, "blocks": blocks})
        entry: dict = {
            "entry": {"id": entry_id, "kind": "unit", "title": self.config.chapter(unit).title,
                      "concepts": self.entry_concepts(entry_id, unit)},
            "lesson": {"parts": parts} if parts else None,
        }
        if review.is_file():
            title, blocks = self.notebook_blocks(entry_id, unit, review)
            entry["review"] = {"title": title if title != "review" else "Review", "blocks": blocks}
        entry["intro"] = []
        entry["items"] = [self.practice_item(entry_id, unit, row, number)
                          for number, row in enumerate(rows, 1)]
        entry["outro"] = []
        entry["cards"] = []
        return entry_id, entry

    def mocktest_entry(self, test: str) -> tuple[str, dict]:
        root = self.root / "mocktests" / test
        text = (root / "test.md").read_text(encoding="utf-8")
        match = FRONT_MATTER.match(text)
        front = yaml.safe_load(match[0].strip().strip("-")) if match else {}
        body = text[match.end():] if match else text
        # The body and the instructions ship; the rest of the front matter never does.
        self.guard.ship(self.rel(root / "test.md"),
                        "\n".join([body, *(str(line) for line in front.get("instructions") or [])]))
        if "days" in front:
            days = [{"day": day, "duration_minutes": int(front["day_duration_minutes"])}
                    for day in range(1, int(front["days"]) + 1)]
        else:
            days = [{"day": 1, "duration_minutes": int(front["duration_minutes"])}]
        manifest = yaml.safe_load((root / "manifest.yaml").read_text(encoding="utf-8")) or {}
        groups: dict[str, list[dict]] = {}
        for row in mock_rows(manifest):
            found = MOCK_PROBLEM.match(str(row.get("id", "")))
            if not found:
                raise AioExportError([(f"FAIL: {self.rel(root)}: problem id {row.get('id')!r} is not "
                                       f"{test}-pNN[-N]")])
            groups.setdefault(found[1], []).append(row)
        items = []
        for problem in sorted(groups, key=lambda name: int(name[1:])):
            items.append(self._mock_item(test, root, problem, groups[problem]))
        intro = _block(item_key(self.book_id, test, "test", "body"), "prose")
        intro["md"] = body.strip()
        entry = {
            "entry": {"id": test, "kind": "mocktest", "title": f"Mock Test {test}"},
            "lesson": None,
            "mocktest": {"total_points": int(front["total_points"]),
                         "instructions": [str(line) for line in front.get("instructions") or []],
                         "days": days},
            "intro": [intro] if intro["md"] else [], "items": items, "outro": [], "cards": [],
        }
        return test, entry

    def _mock_item(self, test: str, root: Path, problem: str, rows: list[dict]) -> dict:
        files: list[str] = []
        for row in rows:
            for name in row.get("files") or []:
                name = str(name)
                if name not in files:
                    files.append(name)
        parts: list[str] = []
        slots: list[str] = []
        cell_id = "theory"
        for position, name in enumerate(files):
            relative = Path(name)
            if relative.parts[0] not in ("theory", "problems") or ".." in relative.parts:
                raise AioExportError([(f"FAIL: {test}/{name}: a mock-test statement comes only from "
                                       "theory/ or problems/")])
            path = root / relative
            if path.suffix == ".md":
                text = path.read_text(encoding="utf-8")
                front = FRONT_MATTER.match(text)
                parts.append(text[front.end():].strip() if front else text.strip())
                self.guard.ship(self.rel(path), parts[-1])
            elif path.suffix == ".ipynb":
                self._check_ids([path])
                cells = _read_cells(path)
                if position == 0:
                    cell_id = cells[0]["id"]
                md, starter, _prompts = render_statement(cells, drop_metadata=False)
                self.guard.ship(self.rel(path), md + "\n" + starter)
                parts.append(md)
                if starter:
                    slots.append(starter.rstrip("\n"))
            else:
                raise AioExportError([f"FAIL: {test}/{name}: unknown statement file type"])
        key = item_key(self.book_id, test, problem, cell_id)
        days = {row["day"] for row in rows if "day" in row}
        if len(days) > 1:
            raise AioExportError([f"FAIL: {test} {problem}: sub-parts span days {sorted(days)}"])
        concepts = [concept for row in rows for concept in row.get("concepts") or []]
        item: dict = {
            "key": key, "kind": "mocktest", "number": int(problem[1:]),
            "label": f"Problem {int(problem[1:])}", "title": f"Problem {int(problem[1:])}",
            "division": [], "stretch": False, "concepts": self._concepts(key, concepts),
            "statement_md": "\n\n".join(part for part in parts if part),
            "starter": "\n\n".join(slots) + "\n" if slots else "", "files": [],
            "check": {"kind": "self-check",
                      "requirements": mock_requirements(problem, rows),
                      "turtle": False, "confirmed": False, "unlock": "checklist"},
            "answer_visibility": "none", "before": [], "runnable": False,
            "points": sum(int(row.get("points", 0)) for row in rows),
        }
        if days:
            item["day"] = int(days.pop())
        return item

    # hidden sources for the guard (D.10) ------------------------------------------------------

    def _hide_sources(self) -> None:
        for unit in self.config.units:
            folder = unit_dir(self.root, unit)
            for row in self.publisher.practices(unit):
                if not self.publisher.selected(row):
                    solution = folder / str(row["solution_path"])
                    self.guard.hide_notebook(solution, self.rel(solution))
            # In-class Try-its (plan aio-007): the site ships only their hashes and grading data.
            tryits = folder / "lesson-solutions.ipynb"
            if tryits.is_file():
                self.guard.hide_notebook(tryits, self.rel(tryits))
        for test in self.config.mocktests:
            root = self.root / "mocktests" / test
            for solution in sorted((root / "solutions").glob("*.ipynb")):
                self.guard.hide_notebook(solution, self.rel(solution))
            answers = root / "solutions" / "answers.md"
            texts = []
            if answers.is_file():
                texts.append((answers, answers.read_text(encoding="utf-8")))
                for line in texts[-1][1].splitlines():
                    if MARKER_RE.fullmatch(line.strip()):
                        self.guard.hide(f"{self.rel(answers)} (marker)", line)
            rubric = root / "rubric.md"
            if rubric.is_file():
                texts.append((rubric, rubric.read_text(encoding="utf-8")))
            for path, text in texts:
                for line in prose_lines(text):
                    self.guard.hide(self.rel(path), line)
            # The guard is the only other reader of the raw manifest: answer_key values (>= 3 chars).
            manifest = yaml.safe_load((root / "manifest.yaml").read_text(encoding="utf-8")) or {}
            for raw in manifest.get("problems") or []:
                value = raw.get("answer_key") if isinstance(raw, dict) else None
                if value is not None and len(str(value).strip()) >= 3:
                    self.guard.hide(f"{self.rel(root / 'manifest.yaml')} answer_key {raw.get('id')}",
                                    str(value))

    # the book --------------------------------------------------------------------------------

    def export(self) -> AioExport:
        documents: dict[str, dict] = {}
        book_entries: list[dict] = []
        order: list[str] = []
        entry_docs: dict[str, dict] = {}
        units: dict[str, str] = {}
        for number, unit in enumerate(self.config.units, 1):
            entry_id, entry = self.unit_entry(unit)
            entry_docs[entry_id] = entry
            units[entry_id] = unit
            order.append(entry_id)
            book_entries.append({"id": entry_id, "kind": "unit", "title": entry["entry"]["title"],
                                 "number": number, "file": f"entries/{entry_id}.json"})
            for concept in yaml.safe_load((unit_dir(self.root, unit) / "manifest.yaml")
                                          .read_text(encoding="utf-8")).get("concepts_taught") or []:
                self.report["concept_units"].setdefault(str(concept), entry_id)
        for test in self.config.mocktests:
            entry_id, entry = self.mocktest_entry(test)
            entry_docs[entry_id] = entry
            order.append(entry_id)
            book_entries.append({"id": entry_id, "kind": "mocktest", "title": entry["entry"]["title"],
                                 "number": None, "file": f"entries/{entry_id}.json"})

        folders = [path.name for path in sorted((self.root / "units").iterdir())
                   if (path / "manifest.yaml").is_file()]
        glossary_path = self.root / "back-matter" / "glossary.md"
        glossary_text = glossary_path.read_text(encoding="utf-8") if glossary_path.is_file() else ""
        glossary = parse_glossary(glossary_text, folders, self.book_id)
        # The corpus is its own parse of the source, never the records that ship (sol content
        # review, round 3): a later change to `glossary` cannot exempt itself.
        self.guard.ship(self.rel(glossary_path) if glossary_path.is_file() else "glossary",
                        "\n".join(_strings(parse_glossary(glossary_text, folders, self.book_id))))
        registry = [{"id": str(c["id"]), "category": str(c.get("cluster", ""))} for c in self.concepts]
        missing = sorted({record["concept"] for record in glossary} - self.concept_ids)
        if missing:
            raise AioExportError([(f"FAIL: {self.book_id}: glossary concepts missing from the syllabus "
                                   f"registry: {missing}")])
        for record, card in zip(glossary, concept_cards(registry, glossary, book=self.book_id),
                                strict=True):
            entry_docs[record["entries"][0]]["cards"].append(card)
        names = {}
        for record in glossary:
            names.setdefault(record["concept"], record["term"])
        notation_path = self.root / "back-matter" / "notation.md"
        notation = notation_path.read_text(encoding="utf-8") if notation_path.is_file() else ""
        self.guard.ship("back-matter/notation.md", notation)

        keys: list[str] = []
        from tools.export import SCHEMA_VERSION

        for entry_id in order:
            entry = entry_docs[entry_id]
            listed = [path for part in (entry["lesson"] or {}).get("parts", [])
                      for block in part["blocks"] for path in block.get("images", [])]
            listed += [path for block in (entry.get("review") or {}).get("blocks", [])
                       for path in block.get("images", [])]
            document = {"schema_version": SCHEMA_VERSION, **entry, "files": sorted(set(listed))}
            documents[f"entries/{entry_id}.json"] = document
            if entry_id in units:
                self.report["concept_findings"] += self.entry_concepts_findings(
                    entry_id, units[entry_id], document)
            keys += entry_keys(document)
            for item in entry["items"]:
                kind = item["check"]["kind"]
                counts = self.report["classification"]
                counts["total"] += 1
                counts["by_kind"][kind] = counts["by_kind"].get(kind, 0) + 1
                counts["unconfirmed"].append(item["key"])
        if self.report["concept_findings"]:
            raise AioExportError(self.report["concept_findings"])
        self._hide_sources()

        book_doc = {
            "schema_version": SCHEMA_VERSION,
            "book": {"id": self.book_id, "title": self.spec.title, "subtitle": self.spec.subtitle,
                     "flags": {"acsl": False, "judge": False}, "content_model": "aio"},
            "entries": book_entries,
            "concepts": [{"id": str(c["id"]), "name": names.get(str(c["id"]), str(c["id"])),
                          "category": str(c.get("cluster", ""))} for c in self.concepts],
            "glossary": glossary,
            "reference_md": "",
            "notation_md": notation,
            "settings": {"lesson_heading": ""},
            # The aio editions are volumed, which the four-link `pdfs` shape cannot express yet.
            "pdfs": None,
        }
        return AioExport(book_doc=book_doc, documents=documents, files=dict(self.files), keys=keys,
                         report=self.report, guard=self.guard)


def entry_keys(entry: dict) -> list[str]:
    """Every block, item and card key of an aio entry document, in bundle order."""
    keys = [block["key"] for part in (entry.get("lesson") or {}).get("parts", [])
            for block in part["blocks"]]
    keys += [block["key"] for block in (entry.get("review") or {}).get("blocks", [])]
    keys += [block["key"] for block in entry["intro"]]
    for item in entry["items"]:
        keys += [block["key"] for block in item["before"]]
        keys.append(item["key"])
    keys += [block["key"] for block in entry["outro"]]
    keys += [card["key"] for card in entry["cards"]]
    return keys


def export_aio(repo_root: Path, book_id: str) -> AioExport:
    """The aio adapter's entry point (`tools/export/bundle.py` `export_book`)."""
    return AioSiteExporter(repo_root, book_id).export()
