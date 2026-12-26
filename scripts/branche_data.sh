#!/usr/bin/env bash
# L'historique vit sur une branche "data" séparée, pour garder le code propre.
set -euo pipefail

case "${1:-}" in
  preparer)
    git config user.name "github-actions[bot]"
    git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
    if git ls-remote --exit-code --heads origin data >/dev/null; then
      git fetch origin data
      git worktree add -B data data FETCH_HEAD
    else
      git worktree add --orphan -b data data
    fi
    ;;
  publier)
    cd data
    git add -A
    git diff --cached --quiet && exit 0
    git commit -qm "${2:-données}"
    for essai in 1 2 3 4 5; do
      git push -q origin data && exit 0
      git pull --rebase origin data
      sleep $((essai * 3))
    done
    exit 1
    ;;
  *)
    echo "usage: $0 preparer|publier [message]" >&2
    exit 2
    ;;
esac
