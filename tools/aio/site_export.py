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
- **What runs** (plan aio-005 Phase D): a lesson block or `code` item is `runnable` when
  `tools/aio/site_runnable.py`'s computed rule and its browser run both say so. It then names the
  runner's `packages` it needs, and its part (a lesson part) or itself (an item) the folder it runs
  in (`cwd`) and, for a part, its `session`; every file the shipping inventory lists for the unit is
  mounted, whatever a solution reads. A block's `prelude` is every earlier runnable block of its
  part. A read-only one `needs` the missing packages that its own shipped text imports. Review pages
  and mock tests stay read-only.
- **Scored practice** (plan aio-006 Phase C): a runnable item that its unit's `cases.yaml` lists, in a book
  with `test_cases: true`, ships its program cases (`tools/aio/site_cases.py`): `check` is `program-cases`,
  with `cases`, `program`, the checklist in `also_check` and `completion`. Any other item is exported as if
  there were no cases.
- **Maths** in `\\( \\)` and `\\[ \\]` becomes `$` and `$$` outside code (`dollar_math`): the site
  renders only dollar maths. The sources, and so the PDFs, keep theirs.
- **Practice answers** ship only when `Publisher.selected(row)` is true (the Student Edition's
  selector, Set A): `answer_md` is the publisher's own `_solution_emitter` text, and a Set A MC item
  with a letter key gets an `answer` check. Every other item is a self-check with no answer; its
  solution notebook is read only by `solution_facts`, which says whether the item runs and with
  which packages, gives the hashes of its cases, and nothing else.
- **In-class Try-its** (plan aio-007 Phase D): a Try-it is a `tryit-panel` block where it stands in its lesson
  part and a `try-it` item after the unit's practice, keyed `<book>/<unit>/<part>/<id>` and the same with
  `#panel`; its starter and answer cells have no key. A program ships its cases as a practice item does, and
  must run in the browser; a short answer ships the hash of its worked answer. No solution ships.
- **Markers:** a lesson cell's `teaches` goes to its first block.
- **Mock tests** (publication `mocktests` order): one `mocktest` item per problem `pNN`, from the
  `test.md` front matter and body, `theory/*.md` and `problems/*.ipynb`. The manifest is read only
  through `mock_rows` (allow-listed fields); `solutions/**`, `rubric.md` and `data/**` are never
  opened by the export path.

Hidden sources (`*_solution.ipynb` of an unselected row, every `lesson-solutions.ipynb`,
`mocktests/*/solutions/**`, `rubric.md`)
are opened in exactly five places: `_selected_solution` (behind `selected(row)`), `solution_facts`
(which returns two facts and the case hashes, and hides every error), for a unit's Try-its `cased` (their
grading rows) and `_tryits` (their worked answers), and `LeakGuard` (D.10), which scans every text-bearing bundle string for hidden-only signatures before the write.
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
from typing import TYPE_CHECKING, Any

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
from tools.export.ids import item_key, missing_id_findings, panel_key
from tools.export.lesson import panel_statement, tryit_panel
from tools.export.normalise import answer_hash

if TYPE_CHECKING:
    from tools.aio import site_cases
    from tools.aio.tryits import TryIt

MC_TYPES = frozenset({"mc", "mc-normal-form", "mc-multipart"})
MC_FORMAT = {"case": "insensitive", "hint": "One letter, A–E"}
ANSWER_NAME = re.compile(r"^(?:answer_p\d+\w*|ANSWER|answer)$")
LETTER = re.compile(r"^[A-E]$")
METADATA_PARAGRAPH = re.compile(r"^\*\*(?:Type|Set|Concepts|Program layer):\*\*")
# aio-dl lessons and reviews open with the same provenance paragraph; its links to the units it
# builds on are worth keeping (plan aio-005 Phase D).
PROVENANCE = re.compile(r"^\*\*Program layer:\*\*(?:(?!\n[ \t]*\n)[\s\S])*", re.MULTILINE)
REMEDIATION = re.compile(r"^\*\*Remediation:\*\*[ \t]*(.+?)[ \t]*$", re.MULTILINE)
# A cross-book unit link as the sources write it (`../../../../aio-ml/units/<folder>/lesson.ipynb`)
# becomes that entry's site URL, and a link within the book its page (`AioSiteExporter._linker`);
# any other relative notebook link becomes its text (fable review).
BOOK_LINK = re.compile(r"\]\((?:\.\./)+(aio-ml|aio-dl)/units/([^/()\s]+)/[^()\s]*\)")
NOTEBOOK_LINK = re.compile(r"\[([^\]]*)\]\((?![a-z][a-z0-9+.-]*:|/)([^()\s]*\.ipynb)\)")
FENCE = re.compile(r"[ \t>]*(`{3,}|~{3,})")
API_CARD = "<!-- api-card -->"
COMMENT_LINE = re.compile(r"^[ \t]*<!--.*?-->[ \t]*(?:\n|$)", re.MULTILINE)
SLOT = re.compile(r"YOUR CODE HERE", re.IGNORECASE)
# D.4 requirement routes: bold prompt leads (route 1), "must:" bullets (route 2), a `## Task` section
# (route 4, plan aio-005 Phase D), else generic (route 3).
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
TASK = re.compile(r"^## Task\b")
OPTION = re.compile(r"^\(?[A-E][.)]\s", re.MULTILINE)
TASK_PART = re.compile(r"(?=\bPart [A-Z]\d?[:.)]\s)")
# The verbs that open an instruction in the aio-dl tasks; a sentence without one is description.
INSTRUCTION = re.compile(
    r"^(?:Then,? )?(?:Add|Apply|Argue|Audit|Build|Calculate|Check|Choose|Classify|Compare|Compute"
    r"|Construct|Convert|Count|Decide|Define|Derive|Describe|Design|Determine|Diagnose|Distinguish"
    r"|Draw|Evaluate|Explain|Find|Fit|Fix|Give|Identify|Implement|Include|Interpret|Justify|List"
    r"|Measure|Name|Outline|Plan|Predict|Produce|Propose|Prove|Rank|Report|Select|Show|Sketch|Specify"
    r"|State|Test|Trace|Train|Use|Verify|Write)\b", re.IGNORECASE)
SENTENCES = re.compile(r"(?:`[^`]*`|\$[^$]*\$|[^.?!`$]|[.?!](?!\s+[A-Z`$(]|\s*$))+[.?!]?")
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
                      "teaches": (cell.get("metadata") or {}).get("teaches"),
                      "outputs": cell.get("outputs")})
    return cells


def _clean(md: str, link=None) -> str:
    """Markdown without whole-line HTML comments (`<!-- api-teach -->`), which the site's renderer
    (`html: false`) would print as text, and without aio-dl's provenance paragraph, with notebook
    links rewritten for the site (`site_links`)."""
    return site_links(PROVENANCE.sub(_provenance, COMMENT_LINE.sub("", md)), link).strip()


def _provenance(match: re.Match) -> str:
    found = REMEDIATION.search(match[0])
    return f"**Before you start:** {found[1]}" if found else ""


def site_links(md: str, link=None) -> str:
    """Notebook links rewritten for the site: a cross-book unit link to its entry URL, a link of the
    same book to its page (`link`: the notebook's own resolver), any other to its text."""
    def replace(match: re.Match) -> str:
        url = link(match[2]) if link else None
        return f"[{match[1]}]({url})" if url else match[1]

    return NOTEBOOK_LINK.sub(replace, BOOK_LINK.sub(r"](/\1/\2/)", md))


def _tex_end(text: str, start: int, close: str) -> int:
    """Where the `\\)` or `\\]` that closes TeX maths from `start` is, or -1 (none in the paragraph)."""
    at = start
    while at < len(text) - 1:
        if text[at] == "\\":
            if text[at + 1] == close:
                return at
            at += 2  # an escaped pair: `\\\\`, `\\{`
        elif text[at] == "$" or re.compile(r"\n[ \t]*\n").match(text, at):
            return -1
        else:
            at += 1
    return -1


def dollar_math(text: str) -> str:
    """`\\( … \\)` as `$…$` and `\\[ … \\]` as `$$…$$`, outside code and existing dollar maths.

    A backslash and the character after it are read as a pair, so the row spacing `\\\\[2pt]` is no
    opening bracket."""
    if "\\(" not in text and "\\[" not in text:
        return text
    out: list[str] = []
    at = 0
    while at < len(text):
        char = text[at]
        end = at + 1
        if (at == 0 or text[at - 1] == "\n") and (fence := FENCE.match(text, at)):
            closing = re.compile(rf"^[ \t>]*{fence[1][0]}{{{len(fence[1])},}}[ \t]*$", re.MULTILINE)
            found = closing.search(text, fence.end())
            end = found.end() if found else len(text)
        elif char == "`":
            ticks = re.compile("`+").match(text, at)[0]
            found = re.compile(rf"(?<!`){ticks}(?!`)").search(text, at + len(ticks))
            end = found.end() if found else at + len(ticks)
        elif char == "$":
            width = 2 if text.startswith("$$", at) else 1
            found = text.find("$" * width, at + width)
            blank = re.compile(r"\n[ \t]*\n").search(text, at)
            if found >= 0 and (blank is None or found < blank.start()):
                end = found + width
        elif char == "\\" and at + 1 < len(text):
            end = at + 2
            if text[at + 1] in "([":
                dollars, close = ("$", ")") if text[at + 1] == "(" else ("$$", "]")
                found = _tex_end(text, at + 2, close)
                if found >= 0 and text[at + 2:found].strip():
                    out.append(dollars + text[at + 2:found].strip() + dollars)
                    at = found + 2
                    continue
        out.append(text[at:end])
        at = end
    return "".join(out)


def _dollars(value, key: str = ""):
    """A document with `dollar_math` applied to its Markdown fields (`MARKDOWN_FIELDS`)."""
    if isinstance(value, dict):
        return {name: _dollars(child, name) for name, child in value.items()}
    if isinstance(value, list):
        return [_dollars(child, key) for child in value]
    return dollar_math(value) if isinstance(value, str) and key in MARKDOWN_FIELDS else value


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


def task_requirements(paragraphs: list[str]) -> list[str]:
    """The checklist of an aio-dl `## Task` section, or an empty list.

    Its named parts; else its bold leads after the opening instruction; else its instruction
    sentences. A multiple-choice task keeps the generic line: its options are no checklist."""
    start = next((n for n, p in enumerate(paragraphs) if TASK.match(p)), None)
    if start is None:
        return []
    first = paragraphs[start].split("\n", 1)[1].strip() if "\n" in paragraphs[start] else ""
    section = [first] if first else []
    for paragraph in paragraphs[start + 1:]:
        if paragraph.startswith("#"):
            break
        section.append(paragraph)
    if not section or any(OPTION.search(paragraph) for paragraph in section):
        return []
    parts = [_norm(part.replace("**", "")) for paragraph in section
             for part in TASK_PART.split(paragraph) if part.startswith("Part ")]
    if parts:
        return parts
    opening = [_norm(sentence) for sentence in SENTENCES.findall(section[0]) if _norm(sentence)]
    leads = [_requirement(p) for p in section[1:] if BOLD_LEAD.match(p) and not NEVER_LEAD.match(p)]
    if leads:
        return [*opening[:1], *leads]
    told = [_norm(sentence) for paragraph in section if not NEVER_LEAD.match(paragraph)
            for sentence in SENTENCES.findall(paragraph) if INSTRUCTION.match(_norm(sentence))]
    return told or opening[:1]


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
    found = task_requirements(prompt_paragraphs)
    if found:
        return 4, found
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


def render_statement(cells: list[dict], *, drop_metadata: bool, link=None) -> tuple[str, str, list[str]]:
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
                parts.append(_clean("\n\n".join(paragraphs), link))
                prompts += paragraphs
        elif cell["cell_type"] == "code" and text.strip():
            parts.append(fence_code(text))
            if _is_slot(text):
                slots.append(text.strip("\n").rstrip())
    starter = "\n\n".join(slots)
    return "\n\n".join(parts), starter + "\n" if starter else "", prompts


def whole_program(cells: list[dict]) -> str:
    """A statement's program: its given cells and answer slots in order, so that Run works."""
    sources = [cell["source"].strip("\n").rstrip() for cell in cells
               if cell["cell_type"] == "code" and cell["source"].strip()]
    return "\n\n\n".join(sources) + "\n" if sources else ""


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
    # A program item's cases (plan aio-006 Phase C); `source` and `name` are above.
    "what", "observe", "setup", "expected", "target", "given", "editor", "raises", "banned", "allow",
    "functions", "bans",
})
# The Markdown among them (and the cards'), where `dollar_math` applies.
MARKDOWN_FIELDS = frozenset({
    "md", "statement_md", "answer_md", "requirements", "also_check", "definition_md", "notation_md",
    "reference_md", "instructions", "summary", "term", "distractors", "what", "bans",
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
        self.corpus.append((where, dollar_math(text)))

    def hide(self, where: str, text: str) -> None:
        signature = _norm(dollar_math(text))  # as the bundle writes its maths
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


NOT_TEXT = frozenset({"key", "block", "hash", "kind", "type", "concepts", "tags", "number"})


def _named_strings(value, name: str = "") -> list[tuple[str, str]]:
    """(the field that holds it, text) of every string in a part of the bundle."""
    if isinstance(value, str):
        return [(name, value)]
    pairs = value.items() if isinstance(value, dict) else [(name, one) for one in value] if isinstance(
        value, list) else []
    return [found for key, child in pairs for found in _named_strings(child, key)]


def _count(text: str, answer: str) -> int:
    """How often `answer` stands in `text` as a whole token, however either is spaced."""
    squashed, wanted = " ".join(text.split()), r"\s*".join(re.escape(one) for one in "".join(answer.split()))
    return len(re.findall(rf"(?<![\w.]){wanted}(?!\w|\.\d)", squashed))


# --- the exporter -------------------------------------------------------------------------------


class AioSiteExporter:
    def __init__(self, repo_root: Path, book_id: str, runs: Path | None = None, jobs: int | None = None):
        self.repo_root = Path(repo_root).resolve()
        self.book_id = book_id
        self.spec: BookSpec = load_book_catalog(self.repo_root).by_id(book_id)
        self.config: PublicationConfig = load_publication_config(self.spec)
        self.publisher = Publisher(self.repo_root, self.spec, self.config, "student")
        self.root = self.spec.root
        self.guard = LeakGuard(book_id)
        self.files: dict[str, bytes] = {}
        from tools.aio import site_runnable  # it reads the parity audit, which imports this module

        self.jobs = jobs  # how many solutions run at once to make the case hashes (None: the default)
        self._cased: dict[str, site_cases.Cased] | None = None
        self._digests: dict[str, list[str] | None] = {}
        self._scored: list[str] = []  # the items that ship their cases
        self.runnable = site_runnable.Runnable(self.repo_root, self.root, runs)
        self._sources: dict[str, int] = {}  # code block key -> its cell's index in its notebook
        self._parts: list[site_runnable.Part] = []
        self._jobs: list[tuple] = []  # the items to run, for `browser_jobs`
        self._found: dict[str, list[TryIt]] = {}  # a unit's Try-its, for `_tryits`
        self.report: dict = {
            "book": book_id, "content_model": "aio", "probes": {}, "concept_findings": [],
            "tag_findings": [], "metadata_findings": [], "over_budget": {},
            "unmatched_samples": [], "single_token_outputs": [], "notes": {},
            "classification": {"total": 0, "confirmed": 0, "by_kind": {}, "unconfirmed": []},
            "routes": {"1": 0, "2": 0, "3": 0, "4": 0}, "mc_answer": [], "mc_self_check": [],
            "outputs": {"stored": [], "export_time": []}, "concept_units": {},
            "browser_runs": [], "runnable": {"blocks": 0, "items": 0}, "cases": {"items": 0, "cases": 0},
            "tryits": {},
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

    def _linker(self, path: Path):
        """How a notebook link written in `path` reads on the site: a page of this book, or None."""
        units = self.root / "units"

        def link(target: str) -> str | None:
            try:
                parts = (path.parent / target).resolve().relative_to(units).parts
            except ValueError:
                return None
            folder, rest = parts[0], parts[1:]
            if not (units / folder / Path(*rest)).is_file():
                return None
            page = f"/{self.book_id}/{folder}/"
            if rest == ("lesson.ipynb",):
                return page
            if rest == ("review.ipynb",):
                return f"{page}review/"
            if rest[0] == "lessons":
                names = sorted(p.name for p in (units / folder / "lessons").glob("*.ipynb"))
                return f"{page}#part-{names.index(rest[-1]) + 2}"  # the overview is part 1
            return f"{page}practice/" if rest[0] == "practice" else None

        return link

    # what runs in the browser (plan aio-005 Phase D) ------------------------------------------

    def _mounts(self, folder: str) -> tuple[list[str], list[str]]:
        """The unit `folder`'s inventory files: their paths in the book and in the bundle."""
        names = self.runnable.files(folder)
        entry_id = folder.split("/", 1)[1]
        paths = []
        for name in names:
            path = f"files/{entry_id}/{name.removeprefix(folder + '/')}"
            data = (self.root / name).read_bytes()
            self.files[path] = data
            paths.append(path)
            try:
                self.guard.ship(name, data.decode("utf-8"))
            except UnicodeDecodeError:
                pass
        return names, paths

    def _runnable_part(self, entry_id: str, path: Path, number: int, blocks: list[dict]) -> dict:
        """Mark a lesson part's runnable blocks; returns the part's own fields (`cwd`, `session`)."""
        if not self.runnable.enabled:
            return {}
        relative = self.rel(path)
        folder, cwd = f"units/{entry_id}", str(Path(relative).parent)
        cells = _read_cells(path)
        names = self.runnable.files(folder)
        code = [block for block in blocks if block["type"] == "code"]
        starters = self._starters(path)
        verdicts = {}
        for block in code:
            sources = [cell["source"] for index, cell in enumerate(cells[:self._sources[block["key"]] + 1])
                       if cell["cell_type"] == "code" and index not in starters]
            verdict = self.runnable.block(relative, sources)
            verdicts[block["key"]] = verdict
            if verdict.needs:
                block["needs"] = verdict.needs
        candidates = [block for block in code if verdicts[block["key"]].runnable]
        if not candidates:
            return {}
        packages = sorted({name for block in candidates for name in verdicts[block["key"]].packages})
        part = self.runnable.part(entry_id, cwd, packages, names)
        sources = []
        ran: list[str] = []
        for block in candidates:
            sources.append(block["code"])
            digest = self.runnable.digest(sources, packages, names, cwd)
            part.add(block["key"], block["code"], digest)
            part.outputs[block["key"]] = {"output": block.get("output", ""),
                                          "images": len(block.get("images", []))}
            if self.runnable.verified(block["key"], digest):
                block["runnable"] = True
                block["packages"] = verdicts[block["key"]].packages
                block["prelude"] = list(ran)
                block["needs_prelude"] = bool(ran)
                block["files"] = self._mounts(folder)[1]
                ran.append(block["key"])
        self._parts.append(part)
        self.report["runnable"]["blocks"] += len(ran)
        session = f"{entry_id}-p{number}"
        if len(session) > 64:
            raise AioExportError([f"FAIL: {entry_id}: a session name is at most 64 characters: {session}"])
        return {"cwd": cwd, "session": session} if ran else {}

    def solution_facts(self, row: dict, unit: str) -> dict:
        """`{"runnable": bool, "packages": [...]}` of an item, from its statement and its solution, and
        `cases`, the hash of each of its cases, when it has some and runs.

        The one place that reads an unselected solution, besides the leak guard. Nothing else about a
        solution leaves it: a path, an unsupported package, a parse error or a traceback becomes the
        item's id and "solution not classifiable"."""
        found = None
        try:
            folder = self.rel(unit_dir(self.root, unit))
            statement, solution = f"{folder}/{row['path']}", f"{folder}/{row['solution_path']}"
            cells = self.cased[str(row["id"])].cells if str(row["id"]) in self.cased else None
            verdict = self.runnable.item(statement, solution, cells, str(row["id"]))
            found = {"runnable": False, "packages": []}
            if verdict.runnable:
                names = self.runnable.files(folder)
                digest = self.runnable.item_digest(statement, solution, verdict.packages, names, cells)
                key = self._item_key(row, unit)
                self._jobs.append((key, digest, solution, str(Path(statement).parent),
                                   verdict.packages, names, cells))
                if self.runnable.verified(key, digest):
                    found = {"runnable": True, "packages": verdict.packages}
        except Exception:  # noqa: BLE001 - whatever it is, it may quote the solution
            found = None
        if found is None:  # raised here, so that no context carries the original error
            raise AioExportError([f"FAIL: {row.get('id')}: solution not classifiable"])
        name = str(row["id"])
        if found["runnable"] and name in self.cased:
            if not self._digests:  # every item at once, so that they can run side by side
                self._digests = self._site_cases.digests(
                    [(item, self._item_key(raw, unit_)) for item, raw, unit_ in self._cased_rows()], self.jobs)
            hashes = self._digests[name]
            if hashes is None:
                command = f"py4kids-tools aio --book {self.book_id} cases-check --item {name}"
                raise AioExportError([f"FAIL: {name}: its cases do not pass on its solution: run `{command}`"])
            found["cases"] = hashes
            self.runnable.cases_verified(self._item_key(row, unit))
        return found

    # scored practice (plan aio-006 Phase C) -----------------------------------------------------

    @property
    def _site_cases(self):
        from tools.aio import site_cases  # it reads the parity audit, which imports this module

        return site_cases

    @property
    def cased(self) -> dict[str, site_cases.Cased]:
        """The book's items and program Try-its with cases, by id; none while its `test_cases` flag is off."""
        if self._cased is None:
            from tools.aio.parity_audit import AuditError, load_table
            from tools.books import book_flag

            self._cased = {}
            if self.runnable.enabled and book_flag(self.repo_root, self.book_id, "test_cases"):
                try:
                    table = load_table(self.root)
                    for unit in self.config.units:
                        self._cased |= self._site_cases.cased_items(self.root, unit_dir(self.root, unit), table)
                except (self._site_cases.CasesNotUsable, AuditError) as exc:
                    raise AioExportError([f"FAIL: {self.book_id}: {exc}"]) from None
        return self._cased

    def _cased_rows(self) -> list[tuple]:
        """(item, its manifest row, its unit) of every item and Try-it with cases."""
        return [(self.cased[str(row["id"])], row, unit) for unit in self.config.units
                for row in [*self.publisher.practices(unit), *map(self._tryit_row, self._tryits(unit))]
                if str(row["id"]) in self.cased]

    def _item_key(self, row: dict, unit: str) -> str:
        statement = unit_dir(self.root, unit) / str(row["path"])
        if row.get("tryit"):
            return item_key(self.book_id, unit_dir(self.root, unit).name, statement.stem, str(row["id"]))
        return item_key(self.book_id, unit_dir(self.root, unit).name, statement.stem,
                        _read_cells(statement)[0]["id"])

    def browser_jobs(self) -> tuple[list, list]:
        """The candidates to run under Node (`tools/aio/site_runnable.py jobs`): the lesson parts, and
        `(job, cwd, packages, files)` per item with its solution's code. For `build/` only."""
        for unit in self.config.units:
            self.unit_entry(unit)
        items = []
        for key, digest, solution, cwd, packages, names, cells in self._jobs:
            job = None
            try:
                job = self.runnable.item_job(key, solution, digest, cwd, packages, names, cells)
            except Exception:  # noqa: BLE001 - as in `solution_facts`: it may quote the solution
                job = None
            if job is None:
                raise AioExportError([f"FAIL: {key}: solution not classifiable"])
            items.append(job)
        return self._parts, items

    # in-class Try-its (plan aio-007 Phase D) ----------------------------------------------------

    @staticmethod
    def _tryit_row(tryit: TryIt) -> dict:
        """A Try-it as `solution_facts` takes an item; its notebook is the lesson part that it stands in."""
        return {"id": tryit.id, "path": tryit.part, "solution_path": tryit.part, "tryit": True}

    def _tryits(self, unit: str) -> list[TryIt]:
        """The unit's Try-its, in the lesson's order, each matched in its three places and well formed.

        They hold their solutions: only `tryit_item`, `_tryit_leaks` and `solution_facts` may use those. What
        is wrong with one may quote its answer, so the finding names the Try-it only."""
        if unit not in self._found:
            from tools.aio import (
                tryits as ti,  # it reads the parity audit, which imports this module
            )

            tryits, errors = ti.unit_tryits(unit_dir(self.root, unit))
            if errors:
                raise AioExportError([f"FAIL: {unit}: {error}" for error in errors])
            wrong = [f"FAIL: {unit}: Try-it {tryit.id} is not well formed: run cases-check"
                     for tryit in tryits if ti.static_errors(tryit)]
            if wrong:
                raise AioExportError(wrong)
            self._found[unit] = tryits
        return self._found[unit]

    def _placed(self, unit: str, path: Path) -> dict[int, TryIt]:
        """The Try-its of one notebook, by the index of their statement cell."""
        part = path.relative_to(unit_dir(self.root, unit)).as_posix()
        found = {tryit.index: tryit for tryit in self._tryits(unit) if tryit.part == part}
        strays = [cell["id"] for index, cell in enumerate(_read_cells(path))
                  if "try-it" in cell["tags"] and index not in found]
        if strays:
            raise AioExportError([f"FAIL: {self.rel(path)}: cell {name}: a Try-it stands only in a lesson part"
                                  for name in strays])
        return found

    @staticmethod
    def _starters(path: Path) -> set[int]:
        """The indices of a notebook's starter cells, which do not run with the lesson."""
        from tools.aio.tryits import lesson_starters, read_notebook

        return lesson_starters(read_notebook(path).cells)

    def tryit_item(self, entry_id: str, unit: str, tryit: TryIt, panel: dict, number: int) -> dict:
        """A Try-it's item: its panel's statement and starter, and its check."""
        row = self._tryit_row(tryit)
        key = self._item_key(row, unit)
        label = f"Try it: {tryit.title}"
        item: dict = {
            "key": key, "kind": "try-it", "number": number, "label": label, "title": label, "division": [],
            "stretch": False, "concepts": panel["concepts"], "statement_md": panel_statement(panel["md"]),
            "starter": panel["code"], "files": [], "answer_visibility": "none", "before": [],
            "block": panel["key"], "runnable": False,
        }
        answer = self._worked_answer(tryit)
        if answer is not None:
            given = dict((tryit.entry or {})["answer_format"])
            if ", " in answer:  # `(90,5)` is right too; the hint already says that it is a tuple
                given["aliases"] = {", ": ","}
            item["check"] = {"kind": "answer", "answer_format": given, "turtle": False, "confirmed": False,
                             "hash": answer_hash(key, answer, case=given["case"], aliases=given.get("aliases"))}
        else:
            self._program_tryit(item, tryit, row, unit)
        self.report["tryits"][key] = item["check"]["kind"]
        return item

    def _program_tryit(self, item: dict, tryit: TryIt, row: dict, unit: str) -> None:
        """A program Try-it is scored by its cases, in the browser. `tryits.program_errors` refuses a package
        that no browser has. One that does not run there is a finding, and is exported as a self-check, so that
        `scripts/browser-runs.sh` can still make its row."""
        facts = {"runnable": False}
        if self.runnable.enabled:
            if tryit.id not in self.cased:
                raise AioExportError([f"FAIL: {tryit.id}: a program Try-it needs `test_cases: true` in books.yaml"])
            facts = self.solution_facts(row, unit)
            if not facts["runnable"]:
                self.runnable.findings.append(f"FAIL: {tryit.id}: this Try-it does not run in the browser")
        if facts["runnable"]:
            hashes = facts["cases"]
            folder = unit_dir(self.root, unit)
            item |= {"runnable": True, "packages": facts["packages"], "cwd": self.rel((folder / tryit.part).parent),
                     "files": self._mounts(self.rel(folder))[1], **self.cased[tryit.id].fields(hashes)}
            self._scored.append(tryit.id)
            self.report["runnable"]["items"] += 1
            self.report["cases"]["items"] += 1
            self.report["cases"]["cases"] += len(hashes)
        else:
            item["check"] = {"kind": "self-check", "requirements": ["My program does what the Try-it asks for"],
                             "turtle": False, "confirmed": False, "unlock": "checklist"}

    @staticmethod
    def _worked_answer(tryit: TryIt) -> str | None:
        from tools.aio.tryits import worked_answer

        return worked_answer(tryit) if tryit.answer_cell is not None else None

    def _tryit_leaks(self, unit: str, document: dict) -> list[str]:
        """A short answer is too short for the guard to look for it in the whole book (`7`), so this looks in the
        Try-it's own item and panel, where a string may hold it only as often as the author's cell does."""
        rows = {row["key"]: row for row in document["items"]}
        rows |= {block["key"]: block for part in (document["lesson"] or {}).get("parts", [])
                 for block in part["blocks"] if block["type"] == "tryit-panel"}
        out = []
        for tryit in self._tryits(unit):
            answer = self._worked_answer(tryit)
            if answer is None:
                continue
            key = self._item_key(self._tryit_row(tryit), unit)
            authored = max(_count(text, answer) for text in (
                tryit.statement.source, tryit.title, str((tryit.entry or {})["answer_format"]["hint"])))
            for row in (rows.get(key), rows.get(panel_key(key))):
                out += [f"FAIL: {tryit.id}: leak: `{where}` holds its worked answer"
                        for where, text in _named_strings(row or {}) if where not in NOT_TEXT
                        and _count(text, answer) > authored]
        return out

    # notebooks -> blocks (D.2) ------------------------------------------------------------

    def _outputs(self, path: Path, cells: list[dict]) -> list[list[dict]]:
        """Per code cell outputs: all stored, or all from the export-time run (never mixed)."""
        code = [cell for cell in cells if cell["cell_type"] == "code"]
        starters = [cells[index] for index in self._starters(path)]  # they have none, and need none
        if all(cell["outputs"] for cell in code if cell not in starters):
            self.report["outputs"]["stored"].append(self.rel(path))
            return [cell["outputs"] or [] for cell in code]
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
        link = self._linker(path)
        placed = self._placed(unit, path)
        members = {index for tryit in placed.values() for index in range(tryit.index, tryit.last + 1)}
        unplaced: list[str] = []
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
            if index in members:
                if kind == "code":
                    next(outputs)
                if index in placed:
                    if pending:
                        raise AioExportError([f"FAIL: {source_rel}: Try-it {cell['id']} stands in the answers"])
                    blocks.append(self._panel_block(entry_id, path, placed[index], link))
                    corpus += [blocks[-1]["md"], blocks[-1]["code"]]
                continue
            before = len(blocks)
            corpus.append(_clean(text, link) if kind == "markdown" else text)  # as it ships, not raw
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
                                              f"{source_rel} cell {index}", link)
                    elif kind == "code" and text.strip():
                        blocks.append(self._code_block(entry_id, key(), cell, cell_outputs))
                        self._sources[blocks[-1]["key"]] = index
                    continue
                state = pending.get(number)
                if state is None:
                    block = _block(key(), "answer-reveal", cell["tags"])
                    block["summary"] = "Answers"
                    blocks.append(block)
                    state = pending[number] = {"block": block, "pieces": []}
                if kind == "markdown":
                    state["pieces"].append(self._section_text(text, cut_start, cut_end,
                                                              f"{source_rel} cell {index}", link))
                elif kind == "code" and text.strip():
                    state["pieces"].append(fence_code(text))
                region = regions[number]
                if number in pending and region.end[0] == index and region.end[1] == cut_end:
                    flush(number)
            if cell["teaches"] is not None:
                if len(blocks) > before:
                    blocks[before]["teaches"] = self._concepts(blocks[before]["key"], cell["teaches"])
                else:
                    unplaced.append(f"FAIL: {source_rel}: cell {cell['id']}: `teaches` on a cell with no block")
        if unplaced:
            raise AioExportError(unplaced)
        for number in sorted(pending):
            flush(number)
        self.guard.ship(source_rel, "\n".join(corpus))
        return title or stem, blocks

    def _panel_block(self, entry_id: str, path: Path, tryit: TryIt, link) -> dict:
        key = item_key(self.book_id, entry_id, path.stem, tryit.id)
        block = tryit_panel(key, tryit.statement, tryit.starter, list(tryit.statement.metadata.get("tags", [])),
                            self._concepts(key, [tryit.concept]))
        block["md"] = _clean(block["md"], link)
        return block

    @staticmethod
    def _section_text(text: str, start: int, end: int, where: str, link=None) -> str:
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
        return _clean("\n\n".join(piece for piece in pieces if piece), link)

    def _markdown_blocks(self, blocks: list[dict], text: str, start: int, end: int,
                         tags: list[str], key, where: str, link=None) -> None:
        piece = text[start:end]
        if piece.lstrip().startswith(API_CARD):
            body = _clean(piece.lstrip()[len(API_CARD):], link)
            if body:
                block = _block(key(), "notice", tags)
                block["md"] = body
                blocks.append(block)
            return
        cursor = start
        for details in parse_details(text, where):
            if not (start <= details.start < end):
                continue
            plain = _clean(text[cursor:details.start], link)
            if plain:
                block = _block(key(), "prose", tags)
                block["md"] = plain
                blocks.append(block)
            body = _clean(text[details.body_start:details.body_end], link)
            if body:
                block = _block(key(), "answer-reveal", tags)
                block["md"] = body
                block["summary"] = _summary(details.summary)
                blocks.append(block)
            cursor = details.end
        plain = _clean(text[cursor:end], link)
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
        text = site_links(chapter.text(), self._linker(solution))
        self.guard.ship(self.rel(solution), text)  # the printed answer, as it ships
        return text

    def _item_run(self, row: dict, unit: str, cells: list[dict]) -> dict:
        """An item's `runnable` and what goes with it. What a read-only one `needs` comes from its
        statement alone (an empty list: the site says only that it does not run here). Multiple choice, proofs
        and prose have no program to run, and so no `needs`."""
        relative = self.rel(unit_dir(self.root, unit) / str(row["path"]))
        if (not self.runnable.enabled or row["type"] in MC_TYPES or row["type"] == "proof"
                or not any(cell["cell_type"] == "code" for cell in cells)):
            return {"runnable": False}
        needs = self.runnable.statement(relative).needs
        facts = self.solution_facts(row, unit)
        if not facts["runnable"]:
            return {"runnable": False, "needs": needs}
        self.report["runnable"]["items"] += 1
        return {"runnable": True, "packages": facts["packages"], "cwd": str(Path(relative).parent),
                "files": self._mounts(self.rel(unit_dir(self.root, unit)))[1],
                **({"cases": facts["cases"]} if "cases" in facts else {})}

    def practice_item(self, entry_id: str, unit: str, row: dict, number: int) -> dict:
        statement = unit_dir(self.root, unit) / str(row["path"])
        cells = _read_cells(statement)
        set_ = str(row.get("set"))
        key = item_key(self.book_id, entry_id, statement.stem, cells[0]["id"])
        statement_md, starter, prompts = render_statement(cells, drop_metadata=True,
                                                          link=self._linker(statement))
        run = self._item_run(row, unit, cells)
        hashes = run.pop("cases", None)
        if run["runnable"]:
            starter = whole_program(cells)
        # The exemption corpus is the rendered text, so a dropped metadata paragraph or a rewritten
        # link target is never exempt (sol content review, round 2).
        self.guard.ship(self.rel(statement), statement_md + "\n" + starter)
        selected = self.publisher.selected(row)
        item: dict = {
            "key": key, "kind": "practice", "number": number, "label": str(row["id"]),
            "title": practice_title(statement, unit), "division": [], "stretch": False,
            "concepts": self._concepts(key, row.get("concepts") or []),
            "statement_md": statement_md, "starter": starter, "files": [],
            "answer_visibility": "none", "before": [], **run,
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
        if hashes is not None:
            item.update(self.cased[str(row["id"])].fields(hashes))
            self._scored.append(str(row["id"]))
            self.report["cases"]["items"] += 1
            self.report["cases"]["cases"] += len(hashes)
        elif str(row["id"]) in self.cased:
            self.runnable.findings.append(f"FAIL: {row['id']}: it has cases, but it does not run in the browser")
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
        for number, path in enumerate(notebooks, 1):
            title, blocks = self.notebook_blocks(entry_id, unit, path)
            parts.append({"title": title, "blocks": blocks,
                          **self._runnable_part(entry_id, path, number, blocks)})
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
        panels = {block["key"]: block for part in parts for block in part["blocks"]
                  if block["type"] == "tryit-panel"}
        for number, tryit in enumerate(self._tryits(unit), 1):
            panel = panels[panel_key(self._item_key(self._tryit_row(tryit), unit))]
            entry["items"].append(self.tryit_item(entry_id, unit, tryit, panel, number))
        entry["outro"] = []
        entry["cards"] = []
        used = {name for part in parts for block in part["blocks"] for name in block.get("packages", [])}
        used |= {name for item in entry["items"] for name in item.get("packages", [])}
        if used:
            entry["packages"] = sorted(used)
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
                for tryit in self._tryits(unit):
                    if (answer := self._worked_answer(tryit)) is not None:  # the paragraph is too short for it
                        self.guard.hide(f"{self.rel(tryits)} (worked answer)", f"**Answer:** `{answer}`")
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

    def _case_leaks(self) -> list[str]:
        """The leak guard's reading of what a Set B or C item's cases ship. No message quotes a text."""
        return [f"FAIL: {name}: leak: `{where}` holds something that is only in the solution; cases-check "
                "and parity-audit say what"
                for name in self._scored if self.cased[name].set_ in ("B", "C")
                for where in self.cased[name].leaks()]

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
            listed += [path for part in (entry["lesson"] or {}).get("parts", [])
                       for block in part["blocks"] for path in block["files"]]
            listed += [path for item in entry["items"] for path in item["files"]]
            document = _dollars({"schema_version": SCHEMA_VERSION, **entry,
                                 "files": sorted(set(listed))})
            documents[f"entries/{entry_id}.json"] = document
            if entry_id in units:
                self.report["concept_findings"] += self.entry_concepts_findings(
                    entry_id, units[entry_id], document)
            keys += entry_keys(document)
            for item in entry["items"]:
                if item["kind"] == "try-it":
                    continue  # `report["tryits"]`
                kind = item["check"]["kind"]
                counts = self.report["classification"]
                counts["total"] += 1
                counts["by_kind"][kind] = counts["by_kind"].get(kind, 0) + 1
                counts["unconfirmed"].append(item["key"])
        if self.report["concept_findings"]:
            raise AioExportError(self.report["concept_findings"])
        from tools.export.bundle import tryit_panel_findings  # it imports this module

        unmatched = [finding for entry_id in units
                     for finding in tryit_panel_findings(entry_id, documents[f"entries/{entry_id}.json"])]
        if unmatched:
            raise AioExportError(unmatched)
        self._hide_sources()
        if leaks := [*self._case_leaks(), *(leak for entry_id, unit in units.items() for leak in
                                            self._tryit_leaks(unit, documents[f"entries/{entry_id}.json"]))]:
            raise AioExportError(leaks)
        self.report["browser_runs"] = [*self.runnable.findings, *self.runnable.leftover(self.book_id)]

        book_doc = _dollars({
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
        })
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
