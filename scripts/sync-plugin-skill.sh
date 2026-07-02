#!/usr/bin/env bash
# sync-plugin-skill.sh — copy canonical root skill files into the Claude Code plugin skill folder.
#
# Run this after editing SKILL.md, support files, scripts, references, or the bold template pack.
# The root files are treated as canonical; validation fails if the plugin copy drifts.

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PLUGIN_SKILL_DIR="$ROOT_DIR/plugins/frontend-slides/skills/frontend-slides"

info() { printf 'ℹ %s\n' "$*"; }
ok() { printf '✓ %s\n' "$*"; }
err() { printf '✗ %s\n' "$*" >&2; }

copy_file() {
  local source="$1"
  local target="$2"

  if [[ ! -f "$source" ]]; then
    err "Missing source file: ${source#$ROOT_DIR/}"
    exit 1
  fi

  mkdir -p "$(dirname "$target")"
  cp "$source" "$target"
}

copy_dir() {
  local source="$1"
  local target="$2"

  if [[ ! -d "$source" ]]; then
    err "Missing source directory: ${source#$ROOT_DIR/}"
    exit 1
  fi

  rm -rf "$target"
  mkdir -p "$(dirname "$target")"
  cp -R "$source" "$target"
}

info "Syncing canonical root skill files into plugin skill folder..."

mkdir -p "$PLUGIN_SKILL_DIR/scripts"

copy_file "$ROOT_DIR/SKILL.md" "$PLUGIN_SKILL_DIR/SKILL.md"
copy_file "$ROOT_DIR/STYLE_PRESETS.md" "$PLUGIN_SKILL_DIR/STYLE_PRESETS.md"
copy_file "$ROOT_DIR/animation-patterns.md" "$PLUGIN_SKILL_DIR/animation-patterns.md"
copy_file "$ROOT_DIR/html-template.md" "$PLUGIN_SKILL_DIR/html-template.md"
copy_file "$ROOT_DIR/viewport-base.css" "$PLUGIN_SKILL_DIR/viewport-base.css"

copy_dir "$ROOT_DIR/bold-template-pack" "$PLUGIN_SKILL_DIR/bold-template-pack"
copy_dir "$ROOT_DIR/references" "$PLUGIN_SKILL_DIR/references"

copy_file "$ROOT_DIR/scripts/deploy.sh" "$PLUGIN_SKILL_DIR/scripts/deploy.sh"
copy_file "$ROOT_DIR/scripts/export-pdf.sh" "$PLUGIN_SKILL_DIR/scripts/export-pdf.sh"
copy_file "$ROOT_DIR/scripts/extract-pptx.py" "$PLUGIN_SKILL_DIR/scripts/extract-pptx.py"

ok "Plugin skill folder is synced."

if command -v python3 >/dev/null 2>&1; then
  info "Running validation..."
  python3 "$ROOT_DIR/scripts/validate-repo.py"
fi
