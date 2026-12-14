#!/usr/bin/env bash
# Manage lane worktrees: one lane = one GitHub issue = one worktree = one branch.
#   scripts/lane.sh start <issue> [slug]   create ../unfold-lanes/<issue> on branch lane/<issue>-<slug>
#   scripts/lane.sh clean <issue>          remove the worktree and its local branch
#   scripts/lane.sh list                   show lane worktrees
set -euo pipefail

cmd="${1:-}"
root="$(git rev-parse --show-toplevel)"
lanes_dir="$(dirname "$root")/$(basename "$root")-lanes"

case "$cmd" in
  start)
    issue="${2:?issue number required}"
    slug="${3:-task}"
    branch="lane/${issue}-${slug}"
    path="${lanes_dir}/${issue}"
    mkdir -p "$lanes_dir"
    git -C "$root" fetch origin main --quiet
    git -C "$root" worktree add "$path" -b "$branch" origin/main
    echo "$path"
    ;;
  clean)
    issue="${2:?issue number required}"
    path="${lanes_dir}/${issue}"
    branch="$(git -C "$path" rev-parse --abbrev-ref HEAD 2>/dev/null || true)"
    git -C "$root" worktree remove --force "$path"
    if [[ -n "$branch" && "$branch" == lane/* ]]; then
      git -C "$root" branch -D "$branch" >/dev/null 2>&1 || true
    fi
    git -C "$root" worktree prune
    echo "cleaned lane ${issue}"
    ;;
  list)
    git -C "$root" worktree list | grep -- "-lanes/" || echo "no lanes"
    ;;
  *)
    echo "usage: scripts/lane.sh start <issue> [slug] | clean <issue> | list" >&2
    exit 2
    ;;
esac
