#!/usr/bin/env bash
set -euo pipefail

# Helper para crear y limpiar worktrees aislados en .worktrees/<slug>
# asegurando .git/info/exclude y el symlink a apps/web/node_modules.

ROOT_DIR="$(git rev-parse --show-toplevel)"
CMD="${1:-}"
SLUG="${2:-}"

usage() {
  echo "Uso: $0 add <slug> [base] | rm <slug>" >&2
  exit 2
}

if [[ -z "$CMD" || -z "$SLUG" ]]; then
  usage
fi

WORKTREE_DIR="$ROOT_DIR/.worktrees/$SLUG"
BRANCH_NAME="$SLUG"
if [[ "$SLUG" != */* ]]; then
  BRANCH_NAME="feat/$SLUG"
fi

case "$CMD" in
  add)
    BASE_REF="${3:-HEAD}"
    EXCLUDE_FILE="$(git -C "$ROOT_DIR" rev-parse --git-path info/exclude)"
    mkdir -p "$(dirname "$EXCLUDE_FILE")"
    grep -qxF '.worktrees/' "$EXCLUDE_FILE" 2>/dev/null || echo '.worktrees/' >> "$EXCLUDE_FILE"
    mkdir -p "$ROOT_DIR/.worktrees"
    git -C "$ROOT_DIR" worktree add "$WORKTREE_DIR" -b "$BRANCH_NAME" "$BASE_REF"
    if [[ -d "$ROOT_DIR/apps/web/node_modules" && ! -e "$WORKTREE_DIR/apps/web/node_modules" ]]; then
      ln -s "$ROOT_DIR/apps/web/node_modules" "$WORKTREE_DIR/apps/web/node_modules"
    fi
    echo "OK: worktree listo en $WORKTREE_DIR (rama $BRANCH_NAME)"
    ;;
  rm)
    git -C "$ROOT_DIR" worktree remove "$WORKTREE_DIR"
    if git -C "$ROOT_DIR" show-ref --verify --quiet "refs/heads/$BRANCH_NAME"; then
      git -C "$ROOT_DIR" branch -d "$BRANCH_NAME" || echo "Nota: la rama $BRANCH_NAME no está fusionada; conserva su ref."
    fi
    rmdir "$ROOT_DIR/.worktrees" 2>/dev/null || true
    echo "OK: worktree $WORKTREE_DIR eliminado."
    ;;
  *)
    usage
    ;;
esac
