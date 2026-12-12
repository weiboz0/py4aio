"""Answer normalisation and hashing (design 012 D5; plan 101 B, Review Focus 3), and the test-case
observation hash (plan cases-001 Phase A).

`tools/export/hash_vectors.json` pins every case below for part C's JavaScript port. Each
vector's expected normalised text (and each case vector's framed observation) is written out here
by hand, so the code and the committed file are both checked against an independent statement of
the rule. Answer vectors come first; case vectors follow, each marked `"kind": "case"`.
Regenerate the file (only when VECTORS change) with `uv run python tests/test_site_normalise.py`.
"""

import hashlib
import importlib.util
import json
import re
from pathlib import Path

import pytest

from tools.export.normalise import answer_hash, case_hash, normalise

REPO = Path(__file__).resolve().parents[1]


def _load_case_norm():
    """runner/py/case_norm.py under a unique module name, as the exporter loads it."""
    spec = importlib.util.spec_from_file_location(
        "py4kids_case_norm_vectors", REPO / "runner" / "py" / "case_norm.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


case_norm = _load_case_norm()

VECTORS_PATH = REPO / "tools" / "export" / "hash_vectors.json"
NBSP = " "
U01E14A = "python-concepts/unit-01-output-and-variables/exercises/u01e14a"
TAB_ALIAS = {"\\t": "\t"}
LINES_KEY = "acsl/unit-00-acsl-foundations/exercises/lines"

# (input, case, expected normalised text, item key[, whitespace, aliases]) — plan 102 Phase 0
# adds `whitespace` (default "collapse") and `aliases` (default none) to `answer_format`.
VECTORS = [
    ("5", "sensitive", "5", "acsl/unit-01-computer-number-systems/exercises/ex1#1"),
    ("  5  ", "sensitive", "5", "acsl/unit-01-computer-number-systems/exercises/ex2"),
    ("a\r\nb\r\n", "sensitive", "a\nb", "book/unit-01-x/exercises/crlf"),
    ("a\rb", "sensitive", "a\nb", "book/unit-01-x/exercises/cr"),
    ("x  \r\ny\t\r\n", "sensitive", "x\ny", "book/unit-01-x/exercises/crlf-trailing"),
    ("a\t\tb", "sensitive", "a b", "book/unit-01-x/exercises/tabs"),
    ("1 \t 0  1", "sensitive", "1 0 1", "book/unit-01-x/exercises/mixed-ws"),
    (f"a{NBSP}b", "sensitive", "a b", "book/unit-01-x/exercises/nbsp"),
    (f"{NBSP}x{NBSP}", "sensitive", "x", "book/unit-01-x/exercises/nbsp-edges"),
    ("a b　c", "sensitive", "a b c", "book/unit-01-x/exercises/em-ideographic"),
    ("a\x1fb", "sensitive", "a b", "book/unit-01-x/exercises/unit-separator"),
    ("a\x85b", "sensitive", "a b", "book/unit-01-x/exercises/nel"),
    ("a b", "sensitive", "a b", "book/unit-01-x/exercises/line-separator"),
    ("a﻿b", "sensitive", "a﻿b", "book/unit-01-x/exercises/bom-kept"),
    ("\n\n  \nhello\n\n", "sensitive", "hello", "book/unit-01-x/exercises/blank-edges"),
    ("\r\n \t\r\nhello\r\n\r\n", "sensitive", "hello", "book/unit-01-x/exercises/blank-crlf"),
    ("a\n\nb", "sensitive", "a\n\nb", "book/unit-01-x/exercises/internal-blank"),
    ("a  \n   \nb", "sensitive", "a\n\nb", "book/unit-01-x/exercises/ws-only-line"),
    ("", "sensitive", "", "book/unit-01-x/exercises/empty"),
    (" \n\t\n", "sensitive", "", "book/unit-01-x/exercises/blank-only"),
    ("Straße", "sensitive", "Straße", "book/unit-01-x/exercises/strasse-s"),
    ("Straße", "insensitive", "strasse", "book/unit-01-x/exercises/strasse-i"),
    ("Hello  World", "sensitive", "Hello World", "book/unit-01-x/exercises/hello-s"),
    ("Hello  World", "insensitive", "hello world", "book/unit-01-x/exercises/hello-i"),
    ("ﬁve", "insensitive", "five", "book/unit-01-x/exercises/ligature"),
    ("A + ~B", "sensitive", "A + ~B", "acsl/unit-08-boolean-algebra/exercises/ex6"),
    ("5E", "insensitive", "5e", "acsl/unit-01-computer-number-systems/exercises/ex4"),
    ("True\nFalse\n", "sensitive", "True\nFalse", "book/unit-01-x/exercises/multi"),
    # plan 102 Phase 0: aliases map a typed form to the canonical one, after whitespace and case.
    ("^ A B", "sensitive", "↑ A B", "acsl/unit-04-x/exercises/alias", "collapse", {"^": "↑"}),
    ("↑ A B", "sensitive", "↑ A B", "acsl/unit-04-x/exercises/alias", "collapse", {"^": "↑"}),
    ("^ A B", "sensitive", "^ A B", "acsl/unit-04-x/exercises/alias"),
    ("^  a\tb ", "insensitive", "↑ a b", "acsl/unit-04-x/exercises/alias-i", "collapse",
     {"^": "↑", "B": "b"}),
    ("<=>", "sensitive", "≤>", "acsl/unit-04-x/exercises/alias-longest", "collapse",
     {"<": "‹", "<=": "≤"}),
    # plan 102 Phase 0: `exact` keeps tabs, indentation and inner runs.
    ("a\tb", "sensitive", "a\tb", "book/unit-01-x/exercises/exact-tab", "exact"),
    ("a b", "sensitive", "a b", "book/unit-01-x/exercises/exact-tab", "exact"),
    ("a\tb", "sensitive", "a b", "book/unit-01-x/exercises/exact-tab"),
    ("a b", "sensitive", "a b", "book/unit-01-x/exercises/exact-tab"),
    ("  x\r\n\ty  \r\nz\t\r\n", "sensitive", "  x\n\ty\nz", "book/unit-01-x/exercises/exact-crlf",
     "exact"),
    ("\n \t\n  a  b\n\n\t\n", "sensitive", "  a  b", "book/unit-01-x/exercises/exact-blank-edges",
     "exact"),
    ("a\n\n  b", "sensitive", "a\n\n  b", "book/unit-01-x/exercises/exact-internal-blank", "exact"),
    ("A\tB", "insensitive", "a\tb", "book/unit-01-x/exercises/exact-i", "exact"),
    # plan 102 content review 1 ([fable] 2): a `whitespace: exact` hint says "type a tab as `\t`",
    # so `aliases: {"\\t": "\t"}` maps a typed backslash-t to a real tab after whitespace handling.
    # python-concepts u01e14a: the typed form and the real-tab canonical hash equal under the alias.
    ("Sun comes up\nBirds sing\n\\tThe end\n", "sensitive", "Sun comes up\nBirds sing\n\tThe end",
     U01E14A, "exact", TAB_ALIAS),
    ("Sun comes up\nBirds sing\n\tThe end\n", "sensitive", "Sun comes up\nBirds sing\n\tThe end",
     U01E14A, "exact", TAB_ALIAS),
    ("Sun comes up\nBirds sing\n\\tThe end\n", "sensitive", "Sun comes up\nBirds sing\n\\tThe end",
     U01E14A, "exact"),
    # plan 103 content review 3: under `insensitive` the alias KEYS and VALUES are casefolded too,
    # so an upper-case key matches the folded text and the canonical form folds.
    ("X", "insensitive", "y", "book/unit-01-x/exercises/alias-fold", "collapse", {"X": "Y"}),
    # plan acsl-cases-001: `lines` is tools/judge.py `_output_lines` exactly: Python splitlines
    # (every separator it knows), rstrip per line (Python's whitespace set), trailing empty lines
    # dropped, leading blank lines and indentation kept.
    ("\n\nhello\n", "sensitive", "\n\nhello", LINES_KEY, "lines"),
    (" \n\t\nhello", "sensitive", "\n\nhello", LINES_KEY, "lines"),
    ("a  \nb\t\n\n\n", "sensitive", "a\nb", LINES_KEY, "lines"),
    ("  x\n    y  \n", "sensitive", "  x\n    y", LINES_KEY, "lines"),
    ("a  b\t c\n", "sensitive", "a  b\t c", LINES_KEY, "lines"),
    ("a\n \nb\n", "sensitive", "a\n\nb", LINES_KEY, "lines"),
    ("a\r\nb\rc\x0bd\x0ce\x1cf\x1dg\x1eh\x85i\u2028j\u2029k", "sensitive",
     "a\nb\nc\nd\ne\nf\ng\nh\ni\nj\nk", LINES_KEY, "lines"),
    ("x\x1fy\n", "sensitive", "x\x1fy", LINES_KEY, "lines"),
    ("a\x1f\x1c", "sensitive", "a", LINES_KEY, "lines"),
    (f"a{NBSP}\u3000\u2000\u205f", "sensitive", "a", LINES_KEY, "lines"),
    ("a\ufeff", "sensitive", "a\ufeff", LINES_KEY, "lines"),
    ("a\u200b", "sensitive", "a\u200b", LINES_KEY, "lines"),
    ("\n", "sensitive", "", LINES_KEY, "lines"),
    ("", "sensitive", "", LINES_KEY, "lines"),
    ("15 10 4\n", "sensitive", "15 10 4", LINES_KEY, "lines"),
    ("Gold\nSILVER\n", "insensitive", "gold\nsilver", LINES_KEY, "lines"),
]


U03E05 = "python-concepts/unit-03-decisions/exercises/u03e05"

# Case vectors (plan cases-001, the observation encoding): (item key, case number, raw stdout,
# case, whitespace, aliases, observed, canonical or None, the framed text written out by hand).
CASE_VECTORS = [
    # multi-line stdout
    (U03E05, 1, "Gold\nSilver\n", "sensitive", "collapse", {}, False, None,
     "o1\n11\nGold\nSilver\n0"),
    # trailing (and leading) blank lines are normalised away before framing
    (U03E05, 2, "\n  Go  \n\n\n", "sensitive", "collapse", {}, False, None, "o1\n2\nGo\n0"),
    # an observed None differs from no observation
    (U03E05, 3, "", "sensitive", "collapse", {}, True, "None", "o1\n0\n\n1\nNone"),
    (U03E05, 3, "", "sensitive", "collapse", {}, False, None, "o1\n0\n\n0"),
    # stdout that contains the framing characters
    (U03E05, 4, "o1\n3\nabc\n0", "sensitive", "collapse", {}, False, None,
     "o1\n10\no1\n3\nabc\n0\n0"),
    # the collision pair: naive `stdout + "\n" + ("1\n" + canonical | "0")` gives "a\n1\n0" for
    # both; the length frame tells them apart
    (U03E05, 5, "a", "sensitive", "collapse", {}, True, "0", "o1\n1\na\n1\n0"),
    (U03E05, 5, "a\n1", "sensitive", "collapse", {}, False, None, "o1\n3\na\n1\n0"),
    # casefold and aliases touch stdout only, never the canonical value
    (U03E05, 6, "GOLD ^", "insensitive", "collapse", {"^": "↑"}, True, "'Gold ^'",
     "o1\n6\ngold ↑\n1\n'Gold ^'"),
    # the length counts code points (Python len), not UTF-16 units: 🎉 is one
    (U03E05, 7, "🎉 Gold", "sensitive", "collapse", {}, False, None, "o1\n6\n🎉 Gold\n0"),
    # exact whitespace keeps a tab; a turtle drawing observed as a canonical list of tuples
    (U03E05, 8, "\ta  b\n", "sensitive", "exact", {}, True,
     "[(0.0, 0.0, 100.0, 0.0, 'black', 1)]",
     "o1\n5\n\ta  b\n1\n[(0.0, 0.0, 100.0, 0.0, 'black', 1)]"),
    # plan acsl-cases-001: `lines` keeps a leading blank line and indentation, drops trailing
    # whitespace and trailing blank lines
    (LINES_KEY, 9, "\n  12\n3  \n\n", "sensitive", "lines", {}, False, None,
     "o1\n7\n\n  12\n3\n0"),
    (LINES_KEY, 10, "a\x0bb\u2028c\x1f\n", "sensitive", "lines", {}, False, None,
     "o1\n5\na\nb\nc\n0"),
]
CASE_FIELDS = {"kind", "item_key", "n", "stdout", "case", "whitespace", "aliases", "observed",
               "canonical", "framed", "hash"}


def _frame(row: tuple) -> str:
    _key, _n, stdout, case, whitespace, aliases, observed, canonical, _framed = row
    text = normalise(stdout, case=case, whitespace=whitespace, aliases=aliases)
    return case_norm.frame_observation(text, observed, canonical)


def build_case_vectors() -> list[dict]:
    out = []
    for row in CASE_VECTORS:
        key, n, stdout, case, whitespace, aliases, observed, canonical, _framed = row
        framed = _frame(row)
        out.append({
            "kind": "case",
            "item_key": key,
            "n": n,
            "stdout": stdout,
            "case": case,
            "whitespace": whitespace,
            "aliases": aliases,
            "observed": observed,
            "canonical": canonical,
            "framed": framed,
            "hash": case_hash(key, n, framed),
        })
    return out


def _answer_vectors(vectors: list[dict]) -> list[dict]:
    return [vector for vector in vectors if "kind" not in vector]


def _options(row: tuple) -> tuple[str, dict]:
    """(whitespace, aliases) of a vector row, with the defaults."""
    whitespace = row[4] if len(row) > 4 else "collapse"
    aliases = row[5] if len(row) > 5 else {}
    return whitespace, aliases


def build_vectors() -> list[dict]:
    """The committed file's content: one object per vector, computed by the code under test."""
    out = []
    for row in VECTORS:
        text, case, _expected, key = row[:4]
        whitespace, aliases = _options(row)
        out.append({
            "input": text,
            "case": case,
            "whitespace": whitespace,
            "aliases": aliases,
            "normalised": normalise(text, case=case, whitespace=whitespace, aliases=aliases),
            "item_key": key,
            "hash": answer_hash(key, text, case=case, whitespace=whitespace, aliases=aliases),
        })
    return out + build_case_vectors()


def write_vectors() -> None:
    VECTORS_PATH.write_text(
        json.dumps(build_vectors(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


@pytest.mark.parametrize("row", VECTORS)
def test_vector_normalises(row):
    text, case, expected, _key = row[:4]
    whitespace, aliases = _options(row)
    assert normalise(text, case=case, whitespace=whitespace, aliases=aliases) == expected


def test_vector_file_matches_code():
    assert json.loads(VECTORS_PATH.read_text(encoding="utf-8")) == build_vectors()


def test_vector_file_pins_every_case():
    vectors = _answer_vectors(json.loads(VECTORS_PATH.read_text(encoding="utf-8")))
    assert [vector["normalised"] for vector in vectors] == [row[2] for row in VECTORS]
    assert {vector["case"] for vector in vectors} == {"sensitive", "insensitive"}
    assert {vector["whitespace"] for vector in vectors} == {"collapse", "exact", "lines"}
    assert any(vector["aliases"] for vector in vectors)
    for vector in vectors:
        assert set(vector) == {"input", "case", "whitespace", "aliases", "normalised", "item_key",
                               "hash"}
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", vector["hash"])


def test_hash_is_salted_by_item_key():
    assert answer_hash("a/b/c/d", "5", case="sensitive") != answer_hash(
        "a/b/c/e", "5", case="sensitive"
    )


def test_hash_compares_normalised_text():
    assert answer_hash("a/b/c/d", " 5\r\n\n", case="sensitive") == answer_hash(
        "a/b/c/d", "5", case="sensitive"
    )
    assert answer_hash("a/b/c/d", "Yes", case="insensitive") == answer_hash(
        "a/b/c/d", "yes", case="insensitive"
    )
    assert answer_hash("a/b/c/d", "Yes", case="sensitive") != answer_hash(
        "a/b/c/d", "yes", case="sensitive"
    )


def _hash(key: str, text: str, **options) -> str:
    return answer_hash(key, text, case=options.pop("case", "sensitive"), **options)


def test_alias_makes_typed_and_canonical_forms_equal():
    key = "acsl/unit-04-x/exercises/alias"
    assert _hash(key, "^ A B", aliases={"^": "↑"}) == _hash(key, "↑ A B", aliases={"^": "↑"})
    assert _hash(key, "^ A B") != _hash(key, "↑ A B")
    assert _hash(key, "^ A B", aliases={}) == _hash(key, "^ A B")


def test_exact_whitespace_keeps_tabs_and_collapse_does_not():
    key = "book/unit-01-x/exercises/exact-tab"
    assert _hash(key, "a\tb", whitespace="exact") != _hash(key, "a b", whitespace="exact")
    assert _hash(key, "a\tb", whitespace="collapse") == _hash(key, "a b", whitespace="collapse")
    assert _hash(key, "a\tb") == _hash(key, "a b")  # collapse is the default
    # exact still folds CRLF, trailing spaces and blank edge lines
    assert _hash(key, "\r\n  x \r\n\ty\r\n\r\n", whitespace="exact") == _hash(
        key, "  x\n\ty", whitespace="exact")


def test_defaults_leave_existing_hashes_unchanged():
    """An item without `whitespace` or `aliases` hashes exactly as before plan 102."""
    for row in VECTORS:
        text, case, _expected, key = row[:4]
        if len(row) == 4:
            payload = f"py4kids-answer-v1\n{key}\n{normalise(text, case=case)}"
            assert answer_hash(key, text, case=case) == (
                "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest())
            assert answer_hash(key, text, case=case) == answer_hash(
                key, text, case=case, whitespace="collapse", aliases=None)


def test_typed_backslash_t_is_a_tab_under_the_tab_alias():
    """[fable] 2: a literal `\\t` typed for u01e14a's tab hashes as the tab only under the alias;
    the alias runs after `exact` whitespace handling, so a real tab and leading indentation stay."""
    canonical = "Sun comes up\nBirds sing\n\tThe end\n"
    typed = "Sun comes up\nBirds sing\n\\tThe end\n"
    exact = {"whitespace": "exact"}
    assert _hash(U01E14A, typed, aliases=TAB_ALIAS, **exact) == _hash(
        U01E14A, canonical, aliases=TAB_ALIAS, **exact)
    assert _hash(U01E14A, typed, **exact) != _hash(U01E14A, canonical, **exact)
    # exact still distinguishes a tab from a space with the alias present
    assert _hash(U01E14A, canonical.replace("\t", " "), aliases=TAB_ALIAS, **exact) != _hash(
        U01E14A, canonical, aliases=TAB_ALIAS, **exact)
    assert _hash(U01E14A, canonical, aliases=TAB_ALIAS, **exact) == _hash(
        U01E14A, canonical, **exact)


def test_unknown_whitespace_mode_is_rejected():
    with pytest.raises(ValueError):
        normalise("a", case="sensitive", whitespace="loose")


def test_hash_payload_is_pinned():
    payload = "py4kids-answer-v1\na/b/c/d\n5"
    expected = "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert answer_hash("a/b/c/d", "  5 ", case="sensitive") == expected


@pytest.mark.parametrize("row", CASE_VECTORS)
def test_case_vector_frames(row):
    assert _frame(row) == row[-1]


def test_case_vectors_in_the_file():
    vectors = json.loads(VECTORS_PATH.read_text(encoding="utf-8"))
    cases = [vector for vector in vectors if vector.get("kind") == "case"]
    assert [vector["framed"] for vector in cases] == [row[-1] for row in CASE_VECTORS]
    assert {vector.get("kind", "answer") for vector in vectors} == {"answer", "case"}
    for vector in cases:
        assert set(vector) == CASE_FIELDS
        assert re.fullmatch(r"sha256:[0-9a-f]{64}", vector["hash"])
    # every case vector hashes differently (the observed-None pair and the collision pair too)
    assert len({vector["hash"] for vector in cases}) == len(cases)


def test_case_hash_payload_is_pinned():
    framed = "o1\n4\nGold\n0"
    payload = f"py4kids-case-v1\n{U03E05}\n1\n{framed}"
    assert case_hash(U03E05, 1, framed) == (
        "sha256:" + hashlib.sha256(payload.encode("utf-8")).hexdigest())


def test_case_hash_is_salted_by_key_and_case_number():
    framed = "o1\n4\nGold\n0"
    assert case_hash(U03E05, 1, framed) != case_hash(U03E05, 2, framed)
    assert case_hash(U03E05, 1, framed) != case_hash("a/b/c/d", 1, framed)


def test_case_hash_does_not_normalise_again():
    """The canonical part is never casefolded or collapsed: only stdout was normalised."""
    assert case_hash(U03E05, 1, "o1\n0\n\n1\n'Gold'") != case_hash(
        U03E05, 1, "o1\n0\n\n1\n'gold'")
    assert case_hash(U03E05, 1, "o1\n0\n\n1\n'a  b'") != case_hash(
        U03E05, 1, "o1\n0\n\n1\n'a b'")


@pytest.mark.parametrize("n", [0, -1, True, 1.0])
def test_case_hash_rejects_a_bad_case_number(n):
    with pytest.raises(ValueError):
        case_hash(U03E05, n, "o1\n0\n\n0")


if __name__ == "__main__":
    write_vectors()
    print(f"wrote {VECTORS_PATH.relative_to(REPO)} ({len(VECTORS)} answer and {len(CASE_VECTORS)} case vectors)")
