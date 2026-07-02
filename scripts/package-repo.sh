#!/usr/bin/env bash
# package-repo.sh — validate and package a clean Frontend Slides repository ZIP.
#
# Usage:
#   bash scripts/package-repo.sh [output-zip]
#
# Default:
#   dist/frontend-slides-main-improved.zip

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEFAULT_OUTPUT="$ROOT_DIR/dist/frontend-slides-main-improved.zip"
OUTPUT_ZIP="${1:-$DEFAULT_OUTPUT}"

info() { printf 'ℹ %s\n' "$*"; }
ok() { printf '✓ %s\n' "$*"; }

info "Validating repository before packaging..."
python3 "$ROOT_DIR/scripts/validate-repo.py"

mkdir -p "$(dirname "$OUTPUT_ZIP")"

info "Creating clean ZIP: $OUTPUT_ZIP"
python3 - "$ROOT_DIR" "$OUTPUT_ZIP" <<'PY'
from __future__ import annotations

import fnmatch
import sys
import zipfile
from pathlib import Path

root = Path(sys.argv[1]).resolve()
output = Path(sys.argv[2]).resolve()
top_name = root.name

exclude_dirs = {
    ".git",
    "node_modules",
    ".vercel",
    ".frontend-slides",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    "dist",
}

exclude_patterns = {
    ".DS_Store",
    "*.pyc",
    "*.pyo",
    "*.log",
    "*.tmp",
    "*.swp",
    "*.zip",
}

def should_exclude(path: Path) -> bool:
    rel_parts = path.relative_to(root).parts
    if any(part in exclude_dirs for part in rel_parts):
        return True
    name = path.name
    return any(fnmatch.fnmatch(name, pattern) for pattern in exclude_patterns)

with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
    for path in sorted(root.rglob("*")):
        if path == output or should_exclude(path):
            continue
        if path.is_dir():
            continue
        archive_name = Path(top_name) / path.relative_to(root)
        archive.write(path, archive_name.as_posix())

print(output)
PY

ok "Package complete."
