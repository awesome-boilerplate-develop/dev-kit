#!/usr/bin/env bash
# Make the code graphs of this checkout ready to query (rule G1). Usage: bash graph-ready.sh   (from inside the repo)
# An index that exists is refreshed. A git worktree starts without one: when the main checkout has it, it is built here.
# It is never copied: code-review-graph stores absolute paths and refuses a graph built for another folder.
# Prints one line per tool: "<tool>: ready (refreshed|built)", "<tool>: no index" or "<tool>: failed: <error>".
# Exit 0 always: a missing graph never stops the work.
top=$(git rev-parse --show-toplevel 2>/dev/null) || { echo "not in a git repo"; exit 0; }
main=$(cd "$top" && cd "$(git rev-parse --git-common-dir)/.." && pwd -P)
here=$(cd "$(dirname "$0")" && pwd -P)
cd "$top" || exit 0

ready() { # <tool> <index folder> <index file> <refresh args> <build args>
  local tool=$1 dir=$2 db=$3 refresh=$4 build=$5 bin out how args
  if [ -f "$dir/$db" ]; then how=refreshed args=$refresh
  elif [ -f "$main/$dir/$db" ]; then how=built args=$build
  else echo "$tool: no index"; return; fi
  bin=$(command -v "$tool") || bin=$(bash "$here/install-graph-tools.sh" --check 2>/dev/null | grep -oE "/[^ ]*/$tool" | head -1)
  [ -n "$bin" ] || { echo "$tool: failed: not installed"; return; }
  # shellcheck disable=SC2086  # args is a short list of words
  if out=$("$bin" $args </dev/null 2>&1); then
    if git status --porcelain -- "$dir" | grep -q .; then # keep the index out of git, in a file git never pushes
      echo "$dir/" >> "$(git rev-parse --git-path info/exclude)"
    fi
    echo "$tool: ready ($how)"
  else
    echo "$tool: failed: $(printf '%s' "$out" | tail -1 | cut -c1-200)"
  fi
}

ready codegraph .codegraph codegraph.db "sync" "init"
ready code-review-graph .code-review-graph graph.db "update -q" "build -q"
