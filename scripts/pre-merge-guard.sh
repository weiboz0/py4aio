#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
# The merge gate (`--pr`) is MAIN's guard, never this branch's (design 016 D6 point 4; plans
# split-002, sep-002): note main's commit, take the trusted script from it and hand the commit over.
# This file is the branch's, so it is a convenience; the command that counts stands in that script's
# header. Without arguments, as in ci-local, the checkout is checked by itself.
if [[ $# -eq 1 && $1 == --pr ]]; then
  # Only this repository, and its commits as the remote has them; the trusted script says why.
  # shellcheck disable=SC2046 # a list of names
  unset $(git rev-parse --local-env-vars)
  export GIT_NO_REPLACE_OBJECTS=1
  git fetch -q --no-recurse-submodules origin +refs/heads/main:refs/remotes/origin/main \
    || { echo "FAIL: origin/main fetch unavailable; the merge is not checked" >&2; exit 1; }
  base=$(git rev-parse refs/remotes/origin/main)
  script=$(git show "$base:scripts/pre-merge-guard-from-main.sh") && [[ -n $script ]] \
    || { echo "FAIL: origin/main has no scripts/pre-merge-guard-from-main.sh; nothing else can judge a merge" >&2; exit 1; }
  exec bash -c "$script" pre-merge-guard-from-main "$base"
fi
exec uv run python -m tools.guard "$@"
