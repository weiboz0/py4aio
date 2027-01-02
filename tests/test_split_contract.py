"""The two-book repository's contract after the split from py4kids (design 016 D2, D3).

This repository holds only the AI Olympiad books (`content_model: aio`, design 014). They depend
on no py4kids book: their baseline is declared by the aio content model, so no frozen py4kids
prerequisite contract is copied here. The reduced ci-local runs only the aio commands, so its
step 1 must refuse any book or flag whose checks it does not run.
"""

import hashlib
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
BOOKS = {"aio-ml": 1, "aio-dl": 2}


def _registry() -> list[dict]:
    return yaml.safe_load((REPO / "books.yaml").read_text(encoding="utf-8"))["books"]


def test_registry_holds_only_the_two_aio_books():
    books = _registry()
    assert {book["id"]: book.get("aio_round") for book in books} == BOOKS
    for book in books:
        assert book["root"] == book["id"] and (REPO / book["root"]).is_dir()
        assert book["content_model"] == "aio"
        assert book["dependency_group"] == "aio"
    depends = {book["id"]: book.get("depends_on") for book in books}
    assert depends == {"aio-ml": [], "aio-dl": ["aio-ml"]}


def test_no_py4kids_book_or_frozen_contract_is_carried():
    for retired in ("python-projects", "python-concepts", "usaco-bronze", "acsl", "recsys", "roar"):
        assert not (REPO / retired).exists(), retired


def _step1_registry_script() -> str:
    text = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    match = re.search(r'step "1/6 registry \+ lint".*?<<\'PY\'\n(.*?)\nPY\n', text, re.DOTALL)
    assert match, "ci-local step 1 registry script not found"
    return match.group(1)


def _run_step1(root: Path, books: list[dict]) -> subprocess.CompletedProcess:
    for book in books:
        book.setdefault("root", book["id"])
        (root / book["root"]).mkdir(parents=True, exist_ok=True)
    (root / "books.yaml").write_text(
        yaml.safe_dump({"books_version": 2, "books": books}), encoding="utf-8"
    )
    return subprocess.run([sys.executable, "-c", _step1_registry_script()], cwd=root,
                          capture_output=True, text=True, check=False)


def test_ci_local_step1_accepts_the_real_registry():
    result = subprocess.run([sys.executable, "-c", _step1_registry_script()], cwd=REPO,
                            capture_output=True, text=True, check=False)
    assert result.returncode == 0, result.stderr
    expected = []
    for book in _registry():
        flags = [flag for flag in (
            "publication", "site", "test_cases", "teaching_markers", "try_its_complete") if book.get(flag) is True]
        expected.append(" ".join([book["id"], *flags]))
    assert result.stdout.splitlines() == expected


AIO = {"content_model": "aio", "aio_round": 1}


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({}, "only content_model: aio books"),
        ({"content_model": "py4kids"}, "only content_model: aio books"),
        ({"content_model": "aio"}, "requires a positive integer aio_round"),
        ({"content_model": "aio", "aio_round": True}, "requires a positive integer aio_round"),
        ({**AIO, "judge": True}, "flags this gate does not run: judge"),
        ({**AIO, "patterns": True}, "flags this gate does not run: patterns"),
        ({**AIO, "acsl": True}, "flags this gate does not run: acsl"),
        ({**AIO, "labs": True}, "flags this gate does not run: labs"),
    ],
)
def test_ci_local_step1_rejects_what_the_reduced_gate_does_not_run(tmp_path, entry, message):
    result = _run_step1(tmp_path, [{"id": "ok", **AIO}, {"id": "bad", **entry}])
    assert result.returncode != 0
    assert "FAIL: book 'bad':" in result.stderr and message in result.stderr


def test_ci_local_step1_prints_the_flags_it_runs(tmp_path):
    result = _run_step1(tmp_path, [{"id": "a", **AIO, "publication": True, "site": True,
                                    "test_cases": True, "teaching_markers": True,
                                    "try_its_complete": True}, {"id": "b", **AIO, "site": False}])
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        "a publication site test_cases teaching_markers try_its_complete", "b"]


def test_an_aio_books_cases_go_to_the_aio_check():
    from tools.cases import cases_findings

    finding, = cases_findings(REPO, "aio-ml")
    assert "py4kids-tools aio --book aio-ml cases-check" in finding


def test_the_text_that_the_browser_records_are_of_is_unchanged():
    """`case_runs` puts this text into each program of the browser records, which py4kids makes and both
    repositories hold. Its own test of it, in aio_tools/tests/test_case_runs.py, skips here with that
    whole file, because this repository has no browser runner."""
    from aio_tools import case_runs

    assert hashlib.sha256(case_runs._helpers().encode()).hexdigest()[:16] == "65756242cc878d79"


def unlinted(script: str) -> list[str]:
    """The packages of this repository that ruff does not read in step 1 (plan sep-003)."""
    command, = re.findall(r"^uv run ruff check (.*)$", script, re.MULTILINE)
    wheel = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["hatch"]["build"]["targets"]["wheel"]
    packages = [name for name in wheel["only-include"] if (REPO / name).is_dir()]
    assert packages == ["tools", "aio_tools"]
    return [name for name in packages if f"{name}/" not in command.split()]


def test_ci_local_step1_lints_every_package():
    script = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    assert unlinted(script) == []
    assert unlinted(script.replace(" aio_tools/", "", 1)) == ["aio_tools"]


def test_ci_local_names_aio_tools_only_as_the_package():
    """Its shell function had that name; now a line with it is a path or a module of the AI tools."""
    script = (REPO / "scripts/ci-local.sh").read_text(encoding="utf-8")
    assert re.findall(r"^.*\baio_tools\b(?![/.]).*$", script, re.MULTILINE) == []
    assert script.count("aio_check() {") == 1
