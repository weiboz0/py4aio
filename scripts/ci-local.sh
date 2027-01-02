#!/usr/bin/env bash
# Authoritative local gate for this repository (split from py4kids, design 016 D3).
# It is py4kids' ci-local reduced to the steps the aio content model uses (design 014): the
# py4kids-model checks, the site build, the runner and the py4kids publication editions stay in
# py4kids. Step 1 rejects any book that is not content_model: aio and any registry flag this
# reduced gate does not run.
set -euo pipefail
script_repo_root=$(cd "$(dirname "$0")/.." && pwd)
export PY4KIDS_CI=1

# --all-books renders every publication book's editions (required before a release) and executes
# every aio notebook; without it, steps 3 and 5 run only what the change touches (design 014 D9).
# It also runs the fail-closed overlap scan
# (`overlap-scan --require-corpus`, design 014 D4).
# The two probes are ported from usaaio's ci-local (plan aio-001 Phase E) and exit before step 1:
# --registry-probe [--root REPO] prints the aio catalog adapter's records ("<id>\t<aio_round>\t<root>"),
# --solution-probe BOOK_ROOT RELATIVE runs one aio solution notebook exactly as step 3 does.
usage="usage: scripts/ci-local.sh [--all-books] | --registry-probe [--root REPO] | --solution-probe BOOK_ROOT RELATIVE"
scope_args=()
all_books=0
registry_probe=0
probe_root=
solution_probe_root=
solution_probe_relative=
while (($#)); do
  case "$1" in
    --all-books) scope_args=(--all-books) ;;
    --registry-probe) registry_probe=1 ;;
    --root) (($# >= 2)) || { echo "$usage" >&2; exit 2; }; probe_root=$2; shift ;;
    --solution-probe)
      (($# >= 3)) || { echo "$usage" >&2; exit 2; }
      solution_probe_root=$2
      solution_probe_relative=$3
      shift 2
      ;;
    *) echo "$usage" >&2; exit 2 ;;
  esac
  shift
done
((${#scope_args[@]})) && all_books=1
if [[ -n $probe_root ]] && ((!registry_probe)); then
  echo "$usage" >&2; exit 2
fi

# aio notebook execution (usaaio a20128f ci-local step 3, ported verbatim apart from the
# AIO_BOOK_ROOT rename and the aio dependency group): each notebook runs from its book root, where
# `--project ..` is the py4kids root. The round-2 book's transformer-to-capstone practice solutions
# (units B2-020..B2-024) and the r2-001 mock-test solutions are bounded at 20 s each.
run_solution_notebook() {
  local book_root=$1
  local relative=$2
  {
    if [[ $relative == units/B2-020-language-transformers/practice/p??_solution.ipynb || $relative == units/B2-021-cross-modal-transformers-vision/practice/p??_solution.ipynb || $relative == units/B2-022-probabilistic-latent-models/practice/p??_solution.ipynb || $relative == units/B2-023-generative-models-diffusion/practice/p??_solution.ipynb || $relative == units/B2-024-gpu-scientific-ml-capstone/practice/p??_solution.ipynb || $relative == mocktests/r2-001/solutions/p??_solution.ipynb ]]; then
      (cd "$book_root" && AIO_BOOK_ROOT="$book_root" timeout 20s uv run --project .. --group aio jupyter execute "$relative")
    else
      (cd "$book_root" && AIO_BOOK_ROOT="$book_root" uv run --project .. --group aio jupyter execute "$relative")
    fi
  }
}

if [[ -n $solution_probe_root || -n $solution_probe_relative ]]; then
  [[ -n $solution_probe_root && -n $solution_probe_relative ]] || exit 2
  run_solution_notebook "$solution_probe_root" "$solution_probe_relative"
  exit $?
fi

cd "$script_repo_root"
repo_root=$(pwd -P)

# The aio catalog adapter (aio_tools/books.py, design 014 D1/D4): the content_model: aio books in
# dependency order, one "<id>\t<aio_round>\t<absolute root>" line each (BookSpec.number := aio_round).
aio_registry_records() {
  PYTHONPATH="$script_repo_root${PYTHONPATH:+:$PYTHONPATH}" \
    uv run --project "$script_repo_root" --group aio python - "$1" <<'PY'
import sys

from aio_tools.books import load_book_catalog

for book in load_book_catalog(sys.argv[1]).books:
    print(f"{book.id}\t{book.number}\t{book.root}")
PY
}

if ((registry_probe)); then
  if ! records=$(aio_registry_records "${probe_root:-$repo_root}"); then
    echo "FAIL: cannot load registered aio books from ${probe_root:-$repo_root}" >&2
    exit 1
  fi
  printf '%s\n' "$records"
  exit 0
fi

step() { echo; echo "=== $1 ==="; }

step "1/6 registry + lint"
# The book list and each book's feature flags come from books.yaml (design 008); nothing here pins
# a book id. One line per book: "<id> <flag> <flag> ...".
books="$(uv run python - <<'PY'
import sys
from pathlib import Path

import yaml

# The flags this gate runs: `publication` (the aio editions, step 5), `site` (the aio site-check,
# step 4; the site itself is built in py4kids), `test_cases` (the aio cases-check, step 4), and
# `teaching_markers` and `try_its_complete` (the aio teaching-check, step 4). Every other py4kids
# flag needs its steps restored from py4kids first.
SUPPORTED = ("publication", "site", "test_cases", "teaching_markers", "try_its_complete")
UNSUPPORTED = ("judge", "patterns", "acsl", "labs")

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
if catalog.get("books_version") != 2:
    sys.exit("FAIL: books.yaml books_version must be 2")
for book in catalog["books"]:
    if book.get("root") != book["id"] or not Path(book["root"]).is_dir():
        sys.exit(f"FAIL: book {book['id']!r}: root must equal the id and exist")
    # content_model / aio_round (design 014 D1): only imported olympiad books are run here.
    if book.get("content_model") != "aio":
        sys.exit(f"FAIL: book {book['id']!r}: only content_model: aio books are supported here")
    rnd = book.get("aio_round")
    if not isinstance(rnd, int) or isinstance(rnd, bool) or rnd < 1:
        sys.exit(f"FAIL: book {book['id']!r}: an aio book requires a positive integer aio_round")
    unsupported = [flag for flag in UNSUPPORTED if flag in book]
    if unsupported:
        sys.exit(f"FAIL: book {book['id']!r}: flags this gate does not run: {', '.join(unsupported)}")
    flags = [flag for flag in SUPPORTED if book.get(flag) is True]
    print(book["id"], *flags)
PY
)"
echo "registry: $(cut -d' ' -f1 <<< "$books" | paste -sd' ')"
uv run ruff check tools/ aio_tools/ tests/ scripts/ runner/py

# `dependency_group` is a routing VALUE (design 011 §7), read as a SEPARATE line from the boolean
# feature flags above: "<id> <group-or-empty>". A book with a group runs its heavy notebook/exec
# and test commands under `uv run --group <group>`; a group-free book runs plain `uv run`.
groups="$(uv run python - <<'PY'
import yaml

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
for book in catalog["books"]:
    print(book["id"], book.get("dependency_group") or "")
PY
)"
declare -A GROUP
while read -r gid ggrp; do GROUP["$gid"]="$ggrp"; done <<< "$groups"

# `content_model` and `aio_round` (design 014 D1/D2) are likewise VALUES read on their own line:
# "<id> <model> <aio_round-or-empty>" (py4kids when absent; validated in the registry check above).
# Step 1 admits only aio books, so every registered book runs the aio commands below.
models="$(uv run python - <<'PY'
import yaml

catalog = yaml.safe_load(open("books.yaml", encoding="utf-8"))
for book in catalog["books"]:
    print(book["id"], book.get("content_model") or "py4kids", book.get("aio_round") or "")
PY
)"
declare -A MODEL
declare -A ROUND
while read -r mid mmodel mround; do MODEL["$mid"]="$mmodel"; ROUND["$mid"]="$mround"; done <<< "$models"
is_aio() { [[ "${MODEL[$1]:-py4kids}" == aio ]]; }

# The aio books, from the aio catalog adapter (usaaio step 1: load the catalog and validate every
# root). Every aio command runs under the aio dependency group (design 014 D8), so an aio book
# must declare `dependency_group: aio`, and the adapter must see exactly the aio books above.
AIO_IDS=()
AIO_ROUNDS=()
AIO_ROOTS=()
aio_expected=()
while read -r mid _; do
  if is_aio "$mid"; then
    aio_expected+=("$mid")
    if [[ "${GROUP[$mid]:-}" != aio ]]; then
      echo "FAIL: book '$mid': a content_model: aio book requires dependency_group: aio" >&2; exit 1
    fi
  fi
done <<< "$models"
if ((${#aio_expected[@]})); then
  if ! aio_records=$(aio_registry_records "$repo_root"); then
    echo "FAIL: cannot load the registered aio books" >&2; exit 1
  fi
  while IFS=$'\t' read -r aid around aroot; do
    AIO_IDS+=("$aid"); AIO_ROUNDS+=("$around"); AIO_ROOTS+=("$aroot")
    if [[ "${ROUND[$aid]:-}" != "$around" ]]; then
      echo "FAIL: aio book '$aid': adapter round $around != books.yaml aio_round ${ROUND[$aid]:-}" >&2; exit 1
    fi
  done <<< "$aio_records"
  if [[ "$(printf '%s\n' "${AIO_IDS[@]}" | LC_ALL=C sort)" != "$(printf '%s\n' "${aio_expected[@]}" | LC_ALL=C sort)" ]]; then
    echo "FAIL: the aio catalog adapter books (${AIO_IDS[*]}) differ from books.yaml (${aio_expected[*]})" >&2; exit 1
  fi
  PYTHONPATH="$script_repo_root${PYTHONPATH:+:$PYTHONPATH}" uv run --group aio python - <<'PY'
from aio_tools.books import load_book_catalog, validate_book_root

catalog = load_book_catalog(".")
errors = [error for book in catalog.books for error in validate_book_root(book)]
if errors:
    raise SystemExit("\n".join(errors))
print("aio registry: " + " -> ".join(f"{book.id} (aio_round {book.number})" for book in catalog.books))
PY
fi
# The registered aio book serving round N (the role usaaio's book number played).
aio_root_for_round() {
  local i
  for i in "${!AIO_IDS[@]}"; do
    [[ ${AIO_ROUNDS[$i]} == "$1" ]] && { echo "${AIO_ROOTS[$i]}"; return 0; }
  done
  return 1
}
aio_id_for_round() {
  local i
  for i in "${!AIO_IDS[@]}"; do
    [[ ${AIO_ROUNDS[$i]} == "$1" ]] && { echo "${AIO_IDS[$i]}"; return 0; }
  done
  return 1
}
# An aio per-book or all-books check (`py4kids-tools aio`, the ported usaaio CLI; exit codes pass
# through unchanged, 3 = SKIP).
aio_check() { uv run --group aio py4kids-tools aio "$@"; }

has_flag() { [[ " $2 " == *" $1 "* ]]; }

# Run a py4kids-tools check for a book, routed through its dependency group when it declares one.
book_run() {
  local book="$1"; shift
  local grp="${GROUP[$book]:-}"
  if [[ -n "$grp" ]]; then
    uv run --group "$grp" py4kids-tools --book "$book" "$@"
  else
    uv run py4kids-tools --book "$book" "$@"
  fi
}

step "2/6 unit tests"
# The global suite stays GROUP-FREE: it must not require any book's dependency group (design 011
# §7), so it never imports the aio stack.
uv run pytest -q

# The aio content model's suite (design 014 D2/D4): one routed run, not per book, since it covers
# both books; it lives outside tests/ so the group-free run above never imports the aio stack.
# It includes the six content suites usaaio re-ran in its step 7 (language transformer, latent,
# generative, capstone, vision transformer, r2-001), so they are not repeated below.
if ((${#AIO_IDS[@]})); then
  echo "routed suite: aio content model (uv run --group aio)"
  uv run --group aio pytest -q aio_tools/tests
fi

step "3/6 notebook structure + execution"
# aio books (design 014 D2; usaaio step 3 ported verbatim): problem-notebook hygiene, then every
# solution, practice-solution and mock-test-solution notebook, then every lesson, executed
# top to bottom from the book root (run_solution_notebook, above).
# CI budget (design 014 D9): the full aio run measured over 60 CI-minutes (plan aio-001 Phase E),
# so on an ordinary branch aio_tools/ci_scope.py --exec routes each aio book to `full`, `scoped`
# (only the changed unit and mock-test folders) or `none`; --all-books, a missing merge-base, and
# any change to the aio tooling, the gate or the environment run everything. A book with no route
# line runs in full (fail-safe). Hygiene always runs.
declare -A AIO_EXEC
if ((${#AIO_IDS[@]})); then
  aio_exec_routes=$(uv run --group aio python -m aio_tools.ci_scope --exec "${scope_args[@]}")
  while read -r route_mode route_book route_rest; do
    [[ -n ${route_mode:-} ]] || continue
    AIO_EXEC["$route_book"]="$route_mode ${route_rest:-}"
  done <<< "$aio_exec_routes"
fi
aio_exec_prefixes=()
aio_exec_mode=full
aio_in_exec_scope() {
  [[ $aio_exec_mode == full ]] && return 0
  local prefix
  for prefix in "${aio_exec_prefixes[@]}"; do
    [[ $1 == "$prefix"* ]] && return 0
  done
  return 1
}
# The executed notebooks import their units' data/*.py helpers; no bytecode is written into the
# book trees, whose step-2 inventory tests require them cache-free (a re-run would otherwise fail).
export PYTHONDONTWRITEBYTECODE=1
for index in "${!AIO_IDS[@]}"; do
  book=${AIO_IDS[$index]}
  book_root=${AIO_ROOTS[$index]}
  echo "running [$book]: hygiene-check"
  aio_check --book "$book" hygiene-check || { rc=$?; [[ $rc -eq 3 ]] || exit "$rc"; }
  read -r aio_exec_mode aio_exec_rest <<< "${AIO_EXEC[$book]:-full}"
  aio_exec_prefixes=()
  route_kind=
  for token in ${aio_exec_rest:-}; do
    case $token in
      --units) route_kind=units ;;
      --mocktests) route_kind=mocktests ;;
      *) aio_exec_prefixes+=("$route_kind/$token/") ;;
    esac
  done
  case $aio_exec_mode in
    full) echo "aio exec: $book: full" ;;
    scoped) echo "aio exec: $book: scoped to ${aio_exec_prefixes[*]}" ;;
    none)
      echo "SKIP: $book: aio notebook execution (change-routed: no aio exec input changed; --all-books runs it)"
      continue
      ;;
    *) echo "FAIL: unknown aio exec route: $aio_exec_mode $book" >&2; exit 1 ;;
  esac
  mapfile -t notebooks < <(
    find "$book_root/units" "$book_root/mocktests" -type f \
      \( -path '*/solutions/*.ipynb' -o -path '*/practice/*solution*.ipynb' \) \
      | LC_ALL=C sort
  )
  for notebook in "${notebooks[@]}"; do
    relative=${notebook#"$book_root"/}
    aio_in_exec_scope "$relative" || continue
    echo "executing [$book]: $relative"
    run_solution_notebook "$book_root" "$relative"
  done
  mapfile -t lessons < <(
    find "$book_root/units" -type f -name '*.ipynb' \
      -not -path '*/practice/*' -not -path '*/.ipynb_checkpoints/*' | LC_ALL=C sort
  )
  for notebook in "${lessons[@]}"; do
    relative=${notebook#"$book_root"/}
    aio_in_exec_scope "$relative" || continue
    echo "executing [$book]: $relative"
    if grep -q '"try-it"' "$notebook"; then
      # A lesson runs without its Try-it starters, and each starter runs alone (plan aio-007).
      AIO_BOOK_ROOT="$book_root" uv run --group aio python -m aio_tools.tryits run-lesson "$notebook"
      continue
    fi
    (cd "$book_root" && AIO_BOOK_ROOT="$book_root" uv run --project .. --group aio jupyter execute "$relative")
  done
done
unset PYTHONDONTWRITEBYTECODE

step "4/6 curriculum + assets"
# The site export check (design 014 D7) keeps its meaning for an aio book; the site build that
# consumes the export runs in py4kids.
while read -r book flags <&3; do
  if has_flag site "$flags"; then
    book_run "$book" site-check
  fi
done 3<<< "$books"

if ((${#AIO_IDS[@]})); then
  # aio per-book checks (usaaio step 5; hygiene-check ran in step 3). Exit 3 is the printed SKIP,
  # tolerated here exactly as usaaio does; --all-books then runs the fail-closed overlap scan.
  for book in "${AIO_IDS[@]}"; do
    for c in prereq-check coverage-check scope-check schedule-check tolerance-check blueprint-check overlap-scan answerkey-check layer-boundary-check unit-order-check api-comments-check parity-audit teaching-check cases-check; do
      echo "running [$book]: $c"
      aio_check --book "$book" "$c" || { rc=$?; [[ $rc -eq 3 ]] || exit "$rc"; }
    done
    if ((all_books)); then
      echo "running [$book]: overlap-scan --require-corpus"
      aio_check --book "$book" overlap-scan --require-corpus
    fi
  done
  # aio all-books checks (usaaio step 6): no SKIP tolerance.
  for c in prereq-check scope-check schedule-check; do
    aio_check --all "$c"
  done
  # Register verification (usaaio step 4) for the aio_round 1 book; verify-register's own
  # `number != 1` guard reads aio_round through the adapter.
  aio_round1_id=$(aio_id_for_round 1) || { echo "FAIL: no registered aio_round 1 book" >&2; exit 1; }
  uv run --group aio python scripts/aio/verify-register.py --book "$aio_round1_id"
fi

if ((${#AIO_IDS[@]})); then
  # Step 4b (a part of step 4, as in py4kids' seven-step gate) is usaaio step 7: the generated material inventories and course-structure documents must be
  # current, and the three mutation verifiers must kill every planted mutant. Book roots resolve
  # from aio_round, never from an id; no command here tolerates a SKIP.
  aio_round1_root=$(aio_root_for_round 1) || { echo "FAIL: no registered aio_round 1 book" >&2; exit 1; }
  aio_round2_root=$(aio_root_for_round 2) || { echo "FAIL: no registered aio_round 2 book" >&2; exit 1; }
  echo "--- 4b: aio generated evidence + mutation checks ---"
  uv run --group aio python -m aio_tools.audit_curriculum --root "$aio_round1_root" --check
  uv run --group aio python -m aio_tools.audit_curriculum --root "$aio_round2_root" --check
  uv run --group aio python -m aio_tools.render_curriculum_roadmap --root "$repo_root" --check
  for book_root in "${AIO_ROOTS[@]}"; do
    uv run --group aio python -m aio_tools.render_course_structure --root "$book_root" --check
  done
  uv run --group aio python -m aio_tools.verify_training_mutations --repo-root "$repo_root"
  uv run --group aio python -m aio_tools.verify_classical_mutations --repo-root "$repo_root"
  uv run --group aio python -m aio_tools.verify_attention_mutations --repo-root "$repo_root"
fi

step "5/6 PDF build"
# An aio publication book's editions (design 014 D6) are routed by aio_tools/ci_scope.py:
# full when the change touches aio_tools/ (not its tests), scripts/aio/, runner/py/ (the grader),
# books.yaml, pyproject.toml, uv.lock, scripts/ci-local.sh or .python-version, or with --all-books;
# scoped to the changed units and mock tests, glossary-only, or none (printed as INFO) for a change
# under the book's own paths.
rendered=()
skipped=()
# The aio edition routes (usaaio a20128f step 8, ported verbatim apart from paths, the aio group,
# the route loop reading fd 4, the book-set check and the rendered/skipped bookkeeping): the router prints one "<mode> <book> [--units ...] [--mocktests ...]" line per aio
# publication book. The arguments are the registered aio publication books; a missing, repeated or
# unregistered routed book fails, as does an unknown mode. full/scoped join `rendered`,
# glossary/none join `skipped` with their route. The router command is overridable for the tests.
aio_edition_router=(uv run --group aio python -m aio_tools.ci_scope)
aio_edition_routes() {
  local edition_routes route_mode route_book route_rest expected routed
  local -a route_scope routed_books=()
  if ! edition_routes=$("${aio_edition_router[@]}" --root "$repo_root" "${scope_args[@]}"); then
    echo "FAIL: aio edition router (aio_tools/ci_scope.py) failed" >&2; exit 1
  fi
  while read -r route_mode route_book route_rest; do
    [[ -n ${route_mode:-} ]] || continue
    routed_books+=("${route_book:-}")
  done <<< "$edition_routes"
  expected=$(printf '%s\n' "$@" | sort)
  routed=$(printf '%s\n' "${routed_books[@]}" | sort)
  if [[ "$routed" != "$expected" ]]; then
    echo "FAIL: aio edition routes ($(paste -sd' ' <<< "$routed")) differ from books.yaml's aio publication books ($*)" >&2
    exit 1
  fi
  while read -r route_mode route_book route_rest <&4; do
    [[ -n ${route_mode:-} ]] || continue
    read -r -a route_scope <<< "${route_rest:-}"
    case $route_mode in
      full)
        uv run --group aio bash scripts/aio/build-book.sh --book "$route_book"
        uv run --group aio python -m aio_tools.publish_audit --root "$repo_root" --book "$route_book"
        rendered+=("$route_book")
        ;;
      scoped)
        uv run --group aio bash scripts/aio/build-book.sh --book "$route_book" "${route_scope[@]}"
        uv run --group aio python -m aio_tools.publish_audit --root "$repo_root" --book "$route_book" "${route_scope[@]}"
        rendered+=("$route_book (scoped ${route_scope[*]})")
        ;;
      glossary)
        uv run --group aio python -m aio_tools.publish_audit --root "$repo_root" --book "$route_book" --glossary-only
        skipped+=("$route_book (glossary audit only)")
        ;;
      none)
        echo "INFO build-book: $route_book unchanged (change-routed)"
        skipped+=("$route_book (change-routed)")
        ;;
      *) echo "FAIL: unknown edition route: $route_mode $route_book" >&2; exit 1 ;;
    esac
  done 4<<< "$edition_routes"
}
while read -r book flags <&3; do
  # aio PDFs (design 014 D2; usaaio step 8): syllabus, unit practice handouts, mock-test papers
  # and solutions, through the aio group. Exit 3 means the toolchain is absent: SKIP, as usaaio.
  uv run --group aio bash scripts/aio/build-pdf.sh --book "$book" \
    || { rc=$?; [[ $rc -eq 3 ]] || exit "$rc"; echo "SKIP: $book: aio PDFs (lualatex or pandoc absent)"; }
done 3<<< "$books"
aio_publication_books=()
while read -r book flags; do
  if is_aio "$book" && has_flag publication "$flags"; then aio_publication_books+=("$book"); fi
done <<< "$books"
aio_edition_routes "${aio_publication_books[@]}"
echo "book editions rendered: ${rendered[*]:-none}; skipped: ${skipped[*]:-none}"

step "6/6 pre-merge guard"
bash scripts/pre-merge-guard.sh

echo
echo "ci-local: ALL GREEN"
