#!/usr/bin/env bash
set -euo pipefail

dest="${AGENTS_SKILLS_DIR:-$HOME/.agents/skills}"
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
repo_url="${SKILLS_REPO_URL:-}"

if [[ -z "$repo_url" ]] && git -C "$script_dir" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  repo_url="$(git -C "$script_dir" remote get-url origin 2>/dev/null || true)"
fi

mkdir -p "$(dirname "$dest")"

if git -C "$dest" rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  if ! git -C "$dest" remote get-url origin >/dev/null 2>&1; then
    echo "Skills directory is ready at $dest"
    echo "No git remote is configured yet. Add one with: git remote add origin <repo-url>"
    exit 0
  fi

  echo "Updating existing skills repo at $dest"
  git -C "$dest" pull --ff-only
  exit 0
fi

if [[ -n "$repo_url" ]]; then
  if [[ -e "$dest" && -n "$(find "$dest" -mindepth 1 -maxdepth 1 2>/dev/null | head -n 1)" ]]; then
    echo "Refusing to clone into non-empty non-git directory: $dest" >&2
    echo "Move it aside first, or set AGENTS_SKILLS_DIR to another path." >&2
    exit 1
  fi

  rm -rf "$dest"
  git clone "$repo_url" "$dest"
  echo "Installed skills repo at $dest"
  exit 0
fi

if [[ "$script_dir" != "$dest" ]]; then
  mkdir -p "$dest"
  rsync -a \
    --exclude '.git/' \
    --exclude '.repo-backups/' \
    --exclude '.DS_Store' \
    --exclude '.system/' \
    --exclude 'codex-primary-runtime/' \
    --exclude '**/__pycache__/' \
    --exclude '*.pyc' \
    --exclude 'output/' \
    "$script_dir"/ "$dest"/
  echo "Copied skills from $script_dir to $dest"
  exit 0
fi

echo "Skills directory is ready at $dest"
echo "No git remote is configured yet. Add one with: git remote add origin <repo-url>"
