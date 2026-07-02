# Changelog

## Repository Improvement Batch

- Added `scripts/validate-repo.py` to check plugin metadata, skill frontmatter, internal Markdown links, script syntax, bold-template index integrity, and root/plugin skill drift.
- Added `.github/workflows/validate.yml` so repository integrity checks run in CI.
- Added `scripts/sync-plugin-skill.sh` to copy canonical root skill files into the nested Claude Code plugin skill folder.
- Added `scripts/package-repo.sh` for clean validated repository ZIP creation.
- Hardened `scripts/deploy.sh` with safer local asset copying, array-based Vercel CLI invocation, no global CLI install fallback, clearer login/deploy messaging, and more robust URL extraction.
- Hardened `scripts/export-pdf.sh` with localhost-only serving, path traversal protection, clearer dependency errors, improved slide visibility control, and compact/full-HD export messaging.
- Expanded `scripts/extract-pptx.py` to include slide dimensions, shape geometry, z-order, alt text, tables, charts, richer image metadata, and friendlier missing-dependency guidance while keeping the list-of-slides JSON shape.
- Refactored `SKILL.md` to keep core instructions lighter and moved detailed PPT conversion plus share/export guidance into `references/`.
- Updated README and bold template documentation with quickstart, maintenance commands, troubleshooting, and release guidance.
- Expanded `.gitignore` for generated artifacts, caches, local agent outputs, and release ZIPs.
