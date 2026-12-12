"""Per-cell concept attribution for the site export (design 012 D8, D11; plan 101 C).

A code cell's concepts come from `concept_scan.detect` with the book's scanner profile,
intersected with the book's registered concept ids. A heading or code cell's `metadata.concepts`
list overrides the scan; every id in it must be registered, or the export reports
`FAIL: <key>: unregistered concept <id>` (site-check fails on it).
"""

from __future__ import annotations

import ast
from dataclasses import dataclass
from pathlib import Path

import yaml

from tools.books import book_path
from tools.concept_scan import ScanProfile, detect, scanner_profile


@dataclass(frozen=True)
class Registry:
    """One book's concept registry (`curriculum/concepts.yaml`)."""

    concepts: tuple[dict, ...]  # each {id, name, category}, in registry order
    ids: frozenset[str]
    profile: ScanProfile

    def category(self, concept_id: str) -> str:
        for concept in self.concepts:
            if concept["id"] == concept_id:
                return concept["category"]
        raise ValueError(f"unregistered concept {concept_id}")


def book_registry(root: Path, book: str) -> Registry:
    path = book_path(root, book) / "curriculum" / "concepts.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    raw = data.get("concepts", []) if isinstance(data, dict) else []
    concepts = tuple(
        {"id": c["id"], "name": c.get("name", c["id"]), "category": c.get("category", "")}
        for c in raw if isinstance(c, dict) and isinstance(c.get("id"), str)
    )
    return Registry(concepts, frozenset(c["id"] for c in concepts), scanner_profile(list(raw)))


def cell_concepts(profile: ScanProfile, registered, source: str) -> list[str]:
    """The registered concepts `detect` finds in `source`, sorted; `[]` when it does not parse."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    used, _unknown = detect(tree, registered_concepts=set(registered), profile=profile)
    return sorted(set(used) & set(registered))


def concept_override(key: str, metadata, registered) -> tuple[list[str] | None, list[str]]:
    """A cell's `metadata.concepts` override: `(ids or None, findings)`.

    None means the cell has no override (scan instead). The ids keep only registered concepts,
    sorted and unique; every unregistered id gives `FAIL: <key>: unregistered concept <id>`.
    """
    if not hasattr(metadata, "get") or "concepts" not in metadata:
        return None, []
    value = metadata.get("concepts")
    if not isinstance(value, list) or not all(isinstance(v, str) for v in value):
        return [], [f"FAIL: {key}: metadata.concepts must be a list of concept ids"]
    findings = [f"FAIL: {key}: unregistered concept {v}" for v in value if v not in registered]
    return sorted({v for v in value if v in registered}), findings


# --- entry concept lists (schema 2.1.0; plan site-ux-001 C.3) ------------------------------------


class QualificationError(ValueError):
    """A manifest concept id that the book's registry and its `depends_on` closure cannot qualify."""


def _registry_ids(root: Path, book: str) -> frozenset[str]:
    """The ids of `book`'s `curriculum/concepts.yaml` (as `book_registry` reads them); empty when the
    book has none (an aio book, or an unknown id)."""
    path = book_path(root, book) / "curriculum" / "concepts.yaml"
    if not path.is_file():
        return frozenset()
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    raw = data.get("concepts", []) if isinstance(data, dict) else []
    return frozenset(c["id"] for c in raw if isinstance(c, dict) and isinstance(c.get("id"), str))


def qualify_concept(root: Path, book: str, concept_id: str, ids_of=None) -> str:
    """The id `book`'s entry exports for manifest concept `concept_id` (presentation only).

    The book's own registry always wins (the id is exported as is). Otherwise the id is looked up in
    the py4kids books of `book`'s transitive `depends_on` closure (`tools.curriculum`'s
    `_is_transitive_dependent`, the prereq checker's own walk): found in exactly one, it is exported
    as `<owner>:<id>` (`tools.books.qualified_concept_id_pattern`). Found in none or in several, it
    raises `QualificationError`. A peer is never a source (books.yaml: neither peer may require an id
    only the other introduces), so an id found only in a peer fails with that rule.
    """
    from tools.books import peers, py4kids_books, qualified_concept_id_pattern
    from tools.curriculum import QUALIFIED_CONCEPT_TAIL, _is_transitive_dependent

    ids_of = ids_of or (lambda other: _registry_ids(root, other))
    if concept_id in ids_of(book):
        return concept_id
    owners = [other for other in py4kids_books(root)
              if other != book and _is_transitive_dependent(root, book, other)
              and concept_id in ids_of(other)]
    if len(owners) == 1:
        qualified = f"{owners[0]}:{concept_id}"
        if not qualified_concept_id_pattern(root, book, QUALIFIED_CONCEPT_TAIL).fullmatch(qualified):
            raise QualificationError(f"FAIL: {book}: concept {qualified} is not a qualified id")
        return qualified
    if owners:
        raise QualificationError(
            f"FAIL: {book}: concept {concept_id} is ambiguous: it is registered by more than one "
            f"book of the depends_on closure ({', '.join(sorted(owners))})")
    in_peers = sorted(peer for peer in peers(root, book) if concept_id in ids_of(peer))
    if in_peers:
        raise QualificationError(
            f"FAIL: {book}: concept {concept_id} is registered only by peer {', '.join(in_peers)}; "
            "a book may not require an id only its peer introduces (books.yaml peers)")
    raise QualificationError(
        f"FAIL: {book}: concept {concept_id} is in neither the book's registry nor its depends_on "
        "closure")


def resolves(root: Path, book: str, concept_id: str) -> bool:
    """Whether an exported concept reference resolves: an id of `book`'s registry, or a qualified
    `<owner>:<id>` whose id is in the named owner's registry (a registered py4kids book)."""
    from tools.books import py4kids_books

    if concept_id in _registry_ids(root, book):
        return True
    owner, sep, local = concept_id.partition(":")
    return bool(sep) and owner in py4kids_books(root) and local in _registry_ids(root, owner)


def manifest_concept_lists(manifest: dict, kind: str) -> dict[str, list[str]]:
    """The raw `introduces`/`practices` an entry file exports: a unit's both lists, a checkpoint's
    or project's `practices` only (its `introduces` is always empty)."""
    concepts = manifest.get("concepts") if isinstance(manifest, dict) else None
    concepts = concepts if isinstance(concepts, dict) else {}

    def listed(field: str) -> list[str]:
        values = concepts.get(field) or []
        return [str(value) for value in values] if isinstance(values, list) else []

    return {"introduces": listed("introduces") if kind == "unit" else [],
            "practices": listed("practices")}


def entry_concepts(root: Path, book: str, entry_dir: Path, kind: str) -> dict[str, list[str]]:
    """`entry.concepts` for a py4kids entry: its manifest lists, each id qualified
    (`qualify_concept`), duplicates dropped in order. Raises `QualificationError` (every failing id,
    one `FAIL:` line each) when any id cannot be qualified."""
    path = Path(entry_dir) / "manifest.yaml"
    manifest = yaml.safe_load(path.read_text(encoding="utf-8")) if path.is_file() else {}
    out: dict[str, list[str]] = {}
    problems: list[str] = []
    memo: dict[str, frozenset[str]] = {}

    def ids_of(other: str) -> frozenset[str]:
        if other not in memo:
            memo[other] = _registry_ids(root, other)
        return memo[other]

    for field, values in manifest_concept_lists(manifest or {}, kind).items():
        exported: list[str] = []
        for value in values:
            try:
                qualified = qualify_concept(root, book, value, ids_of)
            except QualificationError as error:
                problems.append(f"{error} ({Path(entry_dir).name}.{field})")
                continue
            if qualified not in exported:
                exported.append(qualified)
        out[field] = exported
    if problems:
        raise QualificationError("\n".join(problems))
    return out
