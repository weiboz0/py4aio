#!/usr/bin/env bash
# The merge gate (design 016 D6 point 4; plans split-002, sep-002). Run it in the pull request's
# checkout, after the push. This command counts, because it takes nothing from the branch:
#
#   (unset $(git rev-parse --local-env-vars); export GIT_NO_REPLACE_OBJECTS=1; \
#     git fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
#     && base=$(git rev-parse refs/remotes/origin/main) \
#     && s=$(git show "$base:scripts/pre-merge-guard-from-main.sh") \
#     && [ -n "$s" ] && bash -c "$s" pre-merge-guard-from-main "$base")
#
# Its first line keeps git in this repository and at the remote's commits, as below in this script:
# without it another repository's script could be read here.
# `scripts/pre-merge-guard.sh --pr` does the same, but it is the branch's file: a convenience.
#
# One commit of main is noted before this text is read from it. That commit gives the script, the
# guard (or the pin of the shared base that has it), the rules and the main side of the merge; at the
# end it must still be main. Without a commit, as older branches call it, the script notes main
# itself.
# Merge only what was judged: `gh pr merge --squash --match-head-commit <head>`, one at a time, and
# only while origin/main is still <base>.
#
# Whose word counts: what the branch and main's other files say does not. The operator's own git
# configuration (~/.gitconfig, this clone's .git/config) and programs (git, uv, ssh) are trusted.
#
# Script and guard can come from two repositories: this one and the base. Each book repository tests
# its script against the guard at its pin (tests/test_guard_base.py). A version of the base may add
# arguments of the guard, and never renames or drops one.
set -euo pipefail

fail() { echo "FAIL: $*" >&2; exit 1; }

# A git hook sets GIT_DIR and the like, which would show another repository than the one here; a
# replacement (`git replace`) shows another commit than the remote has.
variables=$(git rev-parse --local-env-vars) || fail "git does not answer"
# shellcheck disable=SC2086 # a list of names
unset $variables
export GIT_NO_REPLACE_OBJECTS=1

repo=$(git rev-parse --show-toplevel) || fail "not in a git checkout"
in_repo() { git -C "$repo" "$@"; }

base=${1:-}
if [[ -z $base ]]; then
  in_repo fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
    || fail "origin/main fetch unavailable; the trusted-base guard is unverified"
  base=$(in_repo rev-parse refs/remotes/origin/main)
fi
[[ $base =~ ^[0-9a-f]{40,64}$ ]] || fail "not a commit id: $base"

# The tree the guard checks must be the one that merges: HEAD must equal the pushed branch head.
branch=$(in_repo symbolic-ref -q --short HEAD) || fail "detached HEAD; check out the PR branch"
in_repo fetch -q --no-recurse-submodules origin "+refs/heads/$branch:refs/remotes/origin/$branch" \
  || fail "origin/$branch fetch unavailable; push the branch first"
head=$(in_repo rev-parse HEAD)
pushed=$(in_repo rev-parse "refs/remotes/origin/$branch")
[[ $head == "$pushed" ]] || fail "HEAD $head is not the pushed origin/$branch $pushed; push or pull first"

tmp=$(mktemp -d "${TMPDIR:-/tmp}/pre-merge-guard-main.XXXXXX")
trap 'rm -rf -- "${tmp:?}"' EXIT
trap 'exit 130' INT TERM HUP
echo "trusted-base guard: head $head (origin/$branch) base $base (origin/main)" >&2

# --- the shared base (design 020). Its address stands here and is read from no branch. -----------
base_url=git@github-weiboz0:weiboz0/py4base.git
base_link=../py4base.git # the same, as .gitmodules has it: relative to this repository's own address

# The tree that the merge would write. Pins are judged on it, never on the head alone: a branch cut
# before the adoption has no pin, and that is no way back.
tree=$(in_repo merge-tree --write-tree "$base" "$head") \
  || fail "proposed merge with origin/main has conflicts (or git could not merge): ${tree#*$'\n'}"

pin_of() { # the commit of the base that commit or tree $1 ($2) pins; nothing when it has no `base`
  local entry
  entry=$(in_repo ls-tree "$1" -- base) || fail "$2: cannot be read"
  [[ -n $entry ]] || return 0
  [[ $entry == "160000 commit "* ]] || fail "$2: base is not a submodule; no file, folder or link may have that name"
  entry=${entry#160000 commit }
  echo "${entry%%$'\t'*}"
}

check_modules() { # commit or tree $1 ($2): a pin and its .gitmodules go together, and nothing else
  local pin others modules settings
  pin=$(pin_of "$1" "$2")
  others=$(in_repo ls-tree -r "$1" | awk '$1 == "160000"' | cut -f2 | sed '/^base$/d') || fail "$2: cannot be read"
  [[ -z $others ]] || fail "$2: a submodule other than base: $others"
  modules=$(in_repo ls-tree "$1" -- .gitmodules) || fail "$2: cannot be read"
  if [[ -z $pin ]]; then
    [[ -z $modules ]] || fail "$2: .gitmodules without a pin of the base"
    return 0
  fi
  [[ $modules == "100644 blob "* ]] || fail "$2: a pin of the base, and no ordinary file .gitmodules"
  # git itself reads the file. Each setting ends in NUL there, so a line break inside a value shows.
  # An empty second section has no settings; only its bracket gives it away.
  settings=$(in_repo config --blob "$1:.gitmodules" -z --list 2>/dev/null | tr '\n\0' '=\n' | sort) || settings=
  [[ $settings == "submodule.base.path=base"$'\n'"submodule.base.url=$base_link" \
    && $(in_repo show "$1:.gitmodules" | tr -cd '[' | wc -c) -eq 1 ]] \
    || fail "$2: .gitmodules must hold exactly the section \"base\" with path = base and url = $base_link"
}

check_modules "$head" "the branch"
check_modules "$tree" "the merged tree"
main_pin=$(pin_of "$base" "origin/main")
pin=$(pin_of "$tree" "the merged tree")

in_base() { git -C "$tmp/base.git" "$@"; }
if [[ -n $main_pin$pin ]]; then
  git clone -q --bare --no-recurse-submodules "$base_url" "$tmp/base.git" || fail "cannot read the base repository $base_url"
  for commit in $main_pin $pin; do
    # A commit on no branch any more is still there; ask for it by its id.
    in_base cat-file -e "$commit^{commit}" 2>/dev/null || \
      in_base fetch -q --no-recurse-submodules "$base_url" "$commit" 2>/dev/null \
      || fail "$commit is not in the base repository $base_url"
  done
fi

# A new pin: a final version, on a branch where the base keeps its versions. Main's own pin passed
# this once; a tag that moves later must not stop this repository.
if [[ -n $pin && $pin != "$main_pin" ]]; then
  tags=$(in_base tag --points-at "$pin")
  if ! grep -qxE 'v[0-9]+\.[0-9]+\.[0-9]+' <<< "$tags"; then
    [[ $tags != *-rc* ]] || fail "$pin is a release candidate (${tags//$'\n'/ }); only a final version may reach main"
    fail "$pin carries no tag vX.Y.Z of the base"
  fi
  [[ -n $(in_base for-each-ref --contains "$pin" refs/heads/main refs/heads/release/) ]] \
    || fail "$pin is not on main or a release/ branch of the base"
  if [[ -n $main_pin ]] && ! in_base merge-base --is-ancestor "$main_pin" "$pin"; then
    echo "NOTE: the pin moves backward or sideways, from $main_pin to $pin: this needs two reviewers" >&2
  fi
fi

# --- the guard ------------------------------------------------------------------------------------

# Two files run, and nothing else can be imported: they are written from a trusted commit into an
# empty folder and run there. In a checkout, a yaml.py or a tools/guard/ would take their place.
# The interpreter is a throwaway uv environment holding only PyYAML (the guard's one dependency),
# never a project's environment.
run_guard() { # run_guard REPOSITORY COMMIT ARGUMENTS...: the guard that COMMIT has, on this repository
  local code name
  code=$(mktemp -d "$tmp/guard.XXXXXX")
  mkdir "$code/tools"
  : > "$code/tools/__init__.py"
  for name in guard.py retired_roots.py; do
    git -C "$1" cat-file blob "$2:tools/$name" > "$code/tools/$name" || fail "$2 has no tools/$name"
  done
  shift 2
  (cd "$code" && env -u PYTHONPATH -u PYTHONHOME -u PYTHONSAFEPATH \
    uv run --isolated --no-project --python 3.12 --with 'pyyaml>=6' python -m tools.guard --pr --repo "$repo" "$@")
}

# The next guard, when this merge exchanges it: a new pin's or, without a pin again, this
# repository's own. It is tried once, with the merged tree as if it were main. If it cannot run here
# or refuses what would stand on main, every later pull request would be stopped.
if [[ $pin != "$main_pin" ]]; then
  trial=$(in_repo -c user.name=guard -c user.email=guard@example.invalid \
    commit-tree "$tree" -p "$base" -p "$head" -m "the merged tree as if it were main")
  if [[ -n $pin ]]; then
    next=("$tmp/base.git" "$pin" --pins "$tmp/base.git")
  else
    # The way back: script and guard must be those that stood here before the pin.
    last=
    line=$(in_repo rev-list --first-parent "$base") # assigned first, so that git's failure stops here
    for commit in $line; do
      its_pin=$(pin_of "$commit" "$commit")
      [[ -n $its_pin ]] || { last=$commit; break; }
    done
    [[ -n $last ]] || fail "main never stood without a pin: there is no guard to go back to"
    code=(scripts/pre-merge-guard-from-main.sh tools/guard.py tools/retired_roots.py)
    restored=$(in_repo ls-tree "$tree" -- "${code[@]}")
    former=$(in_repo ls-tree "$last" -- "${code[@]}")
    [[ $restored == "$former" ]] \
      || fail "the pin goes, and ${code[*]} are not those of $last, main's newest commit without a pin"
    next=("$repo" "$last")
  fi
  run_guard "${next[@]}" --base "$trial" --head "$trial" >&2 \
    || fail "the guard of ${next[1]} refuses the merged tree as the next main, or cannot run on it"
fi

# The judge is the guard that is in force on main: the base's at main's pin or, without a pin, main's
# own. There is no fallback from one to the other.
judge=(--base "$base" --head "$head")
[[ -z $main_pin$pin ]] || judge+=(--pins "$tmp/base.git")
if [[ -n $main_pin ]]; then
  run_guard "$tmp/base.git" "$main_pin" "${judge[@]}" || exit
else
  run_guard "$repo" "$base" "${judge[@]}" || exit
fi

now=$(in_repo ls-remote origin refs/heads/main | awk '$2 == "refs/heads/main" {print $1}') \
  || fail "cannot ask origin where main is"
[[ $now == "$base" ]] || fail "main moved from $base to $now; run the guard again"
