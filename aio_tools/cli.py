"""usaaio-tools CLI."""

import argparse
import sys
from collections.abc import Callable

import aio_tools
from aio_tools.books import load_book_catalog, validate_book_root
from aio_tools.cases import check_cases
from aio_tools.checks.answerkey import check_answerkey
from aio_tools.checks.api_comments import check_api_comments
from aio_tools.checks.blueprint import check_blueprint
from aio_tools.checks.coverage import check_coverage
from aio_tools.checks.hygiene import check_hygiene
from aio_tools.checks.layer_boundary import check_layer_boundary
from aio_tools.checks.new_mocktest import scaffold_mocktest
from aio_tools.checks.overlap import check_overlap, check_overlap_paths
from aio_tools.checks.prereq import check_prereq
from aio_tools.checks.schedule import check_schedule
from aio_tools.checks.scope import check_scope
from aio_tools.checks.tolerance import check_tolerance
from aio_tools.checks.unit_order import check_unit_order
from aio_tools.model import Report
from aio_tools.parity_audit import check_parity_audit
from aio_tools.teaching import check_teaching

CheckFn = Callable[..., Report]

SUBCOMMANDS: dict[str, tuple[str, CheckFn | None]] = {
    "answerkey-check": ("cross-check mock-test answer keys against solutions", check_answerkey),
    "blueprint-check": ("verify a mock test against mocktests/blueprint.yaml", check_blueprint),
    "overlap-scan": ("flag problems too similar to the reference corpus", check_overlap),
    "prereq-check": ("verify the unit DAG and concept closure", check_prereq),
    "coverage-check": ("verify every taught concept has at least three practice problems", check_coverage),
    "scope-check": ("verify the layered curriculum roadmap contract", check_scope),
    "schedule-check": (
        "verify the canonical 40-week allocation or selected book policy",
        check_schedule,
    ),
    "hygiene-check": ("verify student notebooks contain no solutions or outputs", check_hygiene),
    "layer-boundary-check": (
        "verify the Book 1 / Book 2 ownership and evidence boundary",
        check_layer_boundary,
    ),
    "tolerance-check": ("verify calls state absolute and relative tolerances", check_tolerance),
    "unit-order-check": (
        "verify Book 1 unit folders follow the declared teaching order",
        check_unit_order,
    ),
    "api-comments-check": (
        "verify library calls are explained where students first meet them",
        check_api_comments,
    ),
    "parity-audit": (
        "check how every practice item and concept will be checked (curriculum/parity-audit.yaml)",
        check_parity_audit,
    ),
    "cases-check": (
        "run every unit's cases.yaml against its rules (plan aio-006)",
        check_cases,
    ),
    "teaching-check": (
        "check the teaching markers and the in-class Try-its of every lesson (plan aio-007)",
        check_teaching,
    ),
    "new-mocktest": ("scaffold a mock test from the blueprint", None),
}


def add_book_selection_arguments(parser: argparse.ArgumentParser) -> None:
    """Add the future cutover's required, mutually exclusive book selection."""
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--book", metavar="BOOK_ID", help="select one registered book")
    selection.add_argument(
        "--all",
        action="store_true",
        dest="all_books",
        help="select all registered books in dependency order",
    )


def print_report(report: Report) -> int:
    for note in report.notes:
        print(f"INFO {report.name}: {note}")
    for warning in report.warnings:
        print(f"WARNING {report.name}: {warning}")
    if report.skipped:
        print(f"SKIP {report.name}: {report.skipped}")
    for error in report.errors:
        print(f"ERROR {report.name}: {error}", file=sys.stderr)
    if report.errors:
        print(f"FAIL {report.name}", file=sys.stderr)
        return 1
    if report.skipped:
        return 3
    print(f"PASS {report.name}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="usaaio-tools")
    parser.add_argument("--version", action="version", version=f"usaaio-tools {aio_tools.__version__}")
    parser.add_argument("--root", default=".", help="repository root")
    add_book_selection_arguments(parser)
    sub = parser.add_subparsers(dest="command")
    for name, (help_text, fn) in SUBCOMMANDS.items():
        command_parser = sub.add_parser(name, help=help_text)
        if fn is None:
            command_parser.add_argument("test_id")
            command_parser.add_argument("--date", required=True)
        if name == "parity-audit":
            action = command_parser.add_mutually_exclusive_group()
            action.add_argument(
                "--write", action="store_true",
                help="recompute the table; the reviewed fields are kept",
            )
            action.add_argument(
                "--observe", action="store_true",
                help="run the `code` solutions; write a private report under build/parity-audit/",
            )
            action.add_argument(
                "--accept", metavar="ITEM", help="record that the review of one item is finished",
            )
            action.add_argument(
                "--check-fragment", metavar="FILE",
                help="check the reviewed rows in one fragment; writes nothing",
            )
            action.add_argument(
                "--import", metavar="FILE", nargs="+", dest="import_files",
                help="merge fragments into the table; accept every item that has no error",
            )
        if name == "teaching-check":
            command_parser.add_argument("--unit", metavar="UNIT", help="check one unit (`F1`)")
            command_parser.add_argument(
                "--write-markers", action="store_true",
                help="put the markers where the audit table says, and change nothing else",
            )
        if name == "cases-check":
            command_parser.add_argument("--unit", metavar="UNIT", help="check one unit (`F1`)")
            command_parser.add_argument("--item", metavar="ITEM", help="check one item (`F1-p03`), or a Try-it by its id")
            command_parser.add_argument(
                "--every-unit",
                action="store_true",
                help="also warn of what the rows of units without a cases.yaml give away",
            )
        if name == "overlap-scan":
            # py4kids aio-001 Phase D: the overlap gates' fail-closed modes.
            command_parser.add_argument(
                "--require-corpus",
                action="store_true",
                help="fail (instead of SKIP) on a missing corpus or any corpus extraction failure",
            )
            command_parser.add_argument(
                "--paths",
                metavar="DIR",
                help=(
                    "archive mode: scan every file under DIR against every registered book's "
                    "reference corpus (implies --require-corpus; fails closed on unscannable files)"
                ),
            )

    arguments = sys.argv[1:] if argv is None else argv
    if not arguments:
        parser.print_help()
        return 0
    args = parser.parse_args(arguments)
    if args.command is None:
        parser.print_help()
        return 0

    try:
        catalog = load_book_catalog(args.root)
    except (ValueError, OSError) as exc:
        print(f"ERROR book-selection: {exc}", file=sys.stderr)
        return 1
    if args.all_books:
        selected = list(catalog.books)
    else:
        try:
            selected = [catalog.by_id(args.book)]
        except KeyError as exc:
            print(f"ERROR book-selection: {exc}", file=sys.stderr)
            return 1
    if args.command == "parity-audit" and args.all_books and (
            args.accept or args.check_fragment or args.import_files):
        print("ERROR parity-audit: --accept, --check-fragment and --import need --book",
              file=sys.stderr)
        return 1
    if args.command == "new-mocktest":
        if args.all_books:
            print("ERROR new-mocktest: --all is not supported", file=sys.stderr)
            return 1
        try:
            structural_errors = validate_book_root(selected[0])
            if structural_errors:
                for error in structural_errors:
                    print(f"ERROR {selected[0].id}: {error}", file=sys.stderr)
                return 1
            path = scaffold_mocktest(
                selected[0].root,
                args.test_id,
                args.date,
                book_number=selected[0].number,
            )
        except (FileExistsError, ValueError) as exc:
            print(f"ERROR new-mocktest: {exc}", file=sys.stderr)
            return 1
        print(f"created {path}")
        return 0

    if args.command == "overlap-scan" and args.paths is not None:
        for book in catalog.books:
            structural_errors = validate_book_root(book)
            if structural_errors:
                for error in structural_errors:
                    print(f"ERROR {book.id}: {error}", file=sys.stderr)
                return 1
        return print_report(check_overlap_paths(args.paths, [book.root for book in catalog.books]))

    check = SUBCOMMANDS[args.command][1]
    assert check is not None
    exit_code = 0
    for book in selected:
        try:
            structural_errors = validate_book_root(book)
            if structural_errors:
                for error in structural_errors:
                    print(f"ERROR {book.id}: {error}", file=sys.stderr)
                exit_code = 1
                continue
            if args.command == "overlap-scan":
                report = check(
                    book.root, book_number=book.number, require_corpus=args.require_corpus
                )
            elif args.command == "parity-audit":
                report = check(
                    book.root, write=args.write, observe=args.observe, accept_item=args.accept,
                    fragment=args.check_fragment, import_files=args.import_files,
                )
            elif args.command == "teaching-check":
                report = check(book.root, unit=args.unit, write=args.write_markers)
            elif args.command == "cases-check":
                report = check(book.root, unit=args.unit, item=args.item, every_unit=args.every_unit)
            elif args.command == "answerkey-check":
                report = check(book.root, book_number=book.number)
            elif args.command in {"schedule-check", "unit-order-check"}:
                report = check(book.root, book_spec=book)
            else:
                report = check(book.root)
            if len(selected) > 1:
                report.name = f"{book.id}:{report.name}"
            exit_code = max(exit_code, print_report(report))
        except (ValueError, KeyError, OSError) as exc:
            # One malformed book must not suppress diagnostics for later --all books.
            print(f"ERROR {book.id}:{args.command}: {exc}", file=sys.stderr)
            exit_code = 1
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
