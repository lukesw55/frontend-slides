#!/usr/bin/env python3
"""
Validate the Frontend Slides repository.

Checks:
- Plugin and marketplace JSON parse and contain expected fields.
- Root and plugin SKILL.md files have valid frontmatter.
- Root skill files and nested plugin skill files stay in sync.
- Bold template selection index matches the template folders.
- Internal Markdown links point to files that exist.
- Bash and Python helper scripts pass syntax checks.

This script intentionally uses only the Python standard library.
"""

from __future__ import annotations

import json
import os
import py_compile
import re
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable


ROOT = Path(__file__).resolve().parents[1]
PLUGIN_SKILL = ROOT / "plugins" / "frontend-slides" / "skills" / "frontend-slides"


SYNC_ITEMS = [
    "SKILL.md",
    "STYLE_PRESETS.md",
    "animation-patterns.md",
    "html-template.md",
    "viewport-base.css",
    "bold-template-pack",
    "references",
    "scripts/deploy.sh",
    "scripts/export-pdf.sh",
    "scripts/extract-pptx.py",
]


REQUIRED_JSON_FIELDS = {
    ".claude-plugin/marketplace.json": ["name", "description", "owner", "plugins"],
    "plugins/frontend-slides/.claude-plugin/plugin.json": [
        "name",
        "version",
        "description",
        "skills",
        "author",
        "homepage",
        "repository",
        "license",
    ],
}


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warn(self, message: str) -> None:
        self.warnings.append(message)

    def ok(self) -> bool:
        return not self.errors


def rel(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_skill_frontmatter(path: Path, report: Report) -> dict[str, str]:
    if not path.exists():
        report.error(f"Missing skill file: {rel(path)}")
        return {}

    text = read_text(path)
    if not text.startswith("---\n"):
        report.error(f"{rel(path)} must start with YAML frontmatter delimited by ---")
        return {}

    end = text.find("\n---", 4)
    if end == -1:
        report.error(f"{rel(path)} has no closing YAML frontmatter delimiter")
        return {}

    frontmatter = text[4:end].strip()
    fields: dict[str, str] = {}

    for line in frontmatter.splitlines():
        if not line.strip():
            continue
        if ":" not in line:
            report.error(f"{rel(path)} has malformed frontmatter line: {line!r}")
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip().strip("'\"")

    allowed = {"name", "description"}
    unexpected = set(fields) - allowed
    missing = allowed - set(fields)

    if unexpected:
        report.error(f"{rel(path)} frontmatter has unsupported fields: {sorted(unexpected)}")
    if missing:
        report.error(f"{rel(path)} frontmatter is missing fields: {sorted(missing)}")

    name = fields.get("name", "")
    description = fields.get("description", "")

    if name != "frontend-slides":
        report.error(f"{rel(path)} frontmatter name must be 'frontend-slides', found {name!r}")
    if len(description) < 80:
        report.error(f"{rel(path)} frontmatter description should be descriptive enough to trigger the skill")
    if "\n" in description:
        report.error(f"{rel(path)} frontmatter description must be a single line")

    return fields


def validate_json_files(report: Report) -> None:
    for relative_path, fields in REQUIRED_JSON_FIELDS.items():
        path = ROOT / relative_path
        if not path.exists():
            report.error(f"Missing JSON file: {relative_path}")
            continue
        try:
            data = json.loads(read_text(path))
        except json.JSONDecodeError as exc:
            report.error(f"{relative_path} is invalid JSON: {exc}")
            continue

        for field_name in fields:
            if field_name not in data:
                report.error(f"{relative_path} is missing required field: {field_name}")

    marketplace_path = ROOT / ".claude-plugin" / "marketplace.json"
    plugin_path = ROOT / "plugins" / "frontend-slides" / ".claude-plugin" / "plugin.json"

    if marketplace_path.exists() and plugin_path.exists():
        marketplace = json.loads(read_text(marketplace_path))
        plugin = json.loads(read_text(plugin_path))

        if marketplace.get("name") != "frontend-slides":
            report.error(".claude-plugin/marketplace.json name must be frontend-slides")
        if plugin.get("name") != "frontend-slides":
            report.error("plugins/frontend-slides/.claude-plugin/plugin.json name must be frontend-slides")

        sources = [entry.get("source") for entry in marketplace.get("plugins", [])]
        if "./plugins/frontend-slides" not in sources:
            report.error("marketplace plugin source must include ./plugins/frontend-slides")

        skills_path = plugin.get("skills")
        if skills_path != "./skills/":
            report.error("plugin.json skills must point to ./skills/ for Claude Code plugin packaging")


def iter_files(path: Path) -> Iterable[Path]:
    if path.is_file():
        yield path
        return

    for candidate in sorted(path.rglob("*")):
        if candidate.is_file():
            yield candidate


def compare_item(source: Path, target: Path, report: Report) -> None:
    if not source.exists():
        report.error(f"Canonical skill item is missing: {rel(source)}")
        return
    if not target.exists():
        report.error(f"Plugin skill item is missing or out of sync: {rel(target)}")
        return

    if source.is_file():
        if not target.is_file():
            report.error(f"Plugin skill item should be a file: {rel(target)}")
            return
        if source.read_bytes() != target.read_bytes():
            report.error(f"Plugin copy differs from canonical file: {rel(source)} -> {rel(target)}")
        return

    if not target.is_dir():
        report.error(f"Plugin skill item should be a directory: {rel(target)}")
        return

    source_files = {p.relative_to(source).as_posix(): p for p in iter_files(source)}
    target_files = {p.relative_to(target).as_posix(): p for p in iter_files(target)}

    for missing in sorted(set(source_files) - set(target_files)):
        report.error(f"Plugin copy is missing: {rel(target / missing)}")
    for extra in sorted(set(target_files) - set(source_files)):
        report.error(f"Plugin copy has extra unsynced file: {rel(target / extra)}")
    for shared in sorted(set(source_files) & set(target_files)):
        if source_files[shared].read_bytes() != target_files[shared].read_bytes():
            report.error(f"Plugin copy differs: {rel(source_files[shared])} -> {rel(target_files[shared])}")


def validate_skill_sync(report: Report) -> None:
    if not PLUGIN_SKILL.exists():
        report.error(f"Missing plugin skill directory: {rel(PLUGIN_SKILL)}")
        return

    for item in SYNC_ITEMS:
        compare_item(ROOT / item, PLUGIN_SKILL / item, report)


def validate_template_index(report: Report) -> None:
    index_path = ROOT / "bold-template-pack" / "selection-index.json"
    templates_root = ROOT / "bold-template-pack" / "templates"

    if not index_path.exists():
        report.error("Missing bold-template-pack/selection-index.json")
        return
    if not templates_root.exists():
        report.error("Missing bold-template-pack/templates/")
        return

    try:
        index = json.loads(read_text(index_path))
    except json.JSONDecodeError as exc:
        report.error(f"bold-template-pack/selection-index.json is invalid JSON: {exc}")
        return

    templates = index.get("templates")
    if not isinstance(templates, list):
        report.error("selection-index.json must contain a templates list")
        return

    declared_count = index.get("template_count")
    if declared_count != len(templates):
        report.error(f"template_count is {declared_count}, but templates list has {len(templates)} entries")

    dirs = {p.name for p in templates_root.iterdir() if p.is_dir()}
    slugs: set[str] = set()

    required_entry_fields = {
        "slug",
        "name",
        "tagline",
        "mood",
        "tone",
        "formality",
        "density",
        "scheme",
        "best_for",
        "avoid_for",
        "preview_md",
        "design_md",
    }

    for entry in templates:
        if not isinstance(entry, dict):
            report.error("Each template entry must be an object")
            continue

        missing = required_entry_fields - set(entry)
        if missing:
            report.error(f"Template entry is missing fields {sorted(missing)}: {entry.get('slug', '<unknown>')}")

        slug = entry.get("slug")
        if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            report.error(f"Invalid template slug: {slug!r}")
            continue

        if slug in slugs:
            report.error(f"Duplicate template slug: {slug}")
        slugs.add(slug)

        if slug not in dirs:
            report.error(f"Template slug {slug!r} is in the index but has no folder")

        for key in ("preview_md", "design_md"):
            value = entry.get(key)
            if not isinstance(value, str):
                report.error(f"Template {slug} has invalid {key}: {value!r}")
                continue
            path = ROOT / value
            if not path.exists():
                report.error(f"Template {slug} references missing {key}: {value}")

        if not isinstance(entry.get("mood"), list) or not entry.get("mood"):
            report.error(f"Template {slug} must have a non-empty mood list")
        if not isinstance(entry.get("tone"), list) or not entry.get("tone"):
            report.error(f"Template {slug} must have a non-empty tone list")

    for folder in sorted(dirs - slugs):
        report.error(f"Template folder is missing from selection index: {folder}")


def strip_markdown_code_fences(text: str) -> str:
    # Good enough for link checking: remove fenced code blocks so placeholder commands
    # do not look like real Markdown links.
    return re.sub(r"```.*?```", "", text, flags=re.DOTALL)


def validate_markdown_links(report: Report) -> None:
    link_pattern = re.compile(r"(?<!!)\[[^\]]+\]\(([^)]+)\)")
    ignore_prefixes = ("http://", "https://", "mailto:", "tel:", "#", "data:", "javascript:")

    for md_path in sorted(ROOT.rglob("*.md")):
        if any(part in {".git", "node_modules", ".vercel"} for part in md_path.parts):
            continue

        text = strip_markdown_code_fences(read_text(md_path))
        for match in link_pattern.finditer(text):
            raw_target = match.group(1).strip()
            if not raw_target:
                continue

            # Remove optional title: [text](file.md "title")
            if " " in raw_target and not raw_target.startswith("<"):
                raw_target = raw_target.split(" ", 1)[0]

            target = raw_target.strip("<>").strip()
            if target.startswith(ignore_prefixes) or "://" in target:
                continue

            target = target.split("#", 1)[0].split("?", 1)[0]
            if not target:
                continue

            if target.startswith("/"):
                candidate = ROOT / target.lstrip("/")
            else:
                candidate = (md_path.parent / target).resolve()

            try:
                candidate.relative_to(ROOT.resolve())
            except ValueError:
                report.error(f"{rel(md_path)} links outside the repo: {raw_target}")
                continue

            if not candidate.exists():
                report.error(f"{rel(md_path)} has broken link: {raw_target}")


def validate_script_syntax(report: Report) -> None:
    for py_path in sorted((ROOT / "scripts").glob("*.py")):
        try:
            py_compile.compile(str(py_path), doraise=True)
        except py_compile.PyCompileError as exc:
            report.error(f"Python syntax check failed for {rel(py_path)}: {exc.msg}")

    bash = "bash"
    for sh_path in sorted((ROOT / "scripts").glob("*.sh")):
        # Relative POSIX path: a native Windows path (C:\...) loses its
        # backslashes when Git Bash parses the argument.
        result = subprocess.run(
            [bash, "-n", sh_path.relative_to(ROOT).as_posix()],
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        if result.returncode != 0:
            report.error(f"Bash syntax check failed for {rel(sh_path)}:\n{result.stderr.strip()}")


def validate_expected_files(report: Report) -> None:
    expected = [
        ".github/workflows/validate.yml",
        "scripts/validate-repo.py",
        "scripts/sync-plugin-skill.sh",
        "scripts/package-repo.sh",
        "references/share-export.md",
        "references/ppt-conversion.md",
    ]
    for item in expected:
        if not (ROOT / item).exists():
            report.error(f"Expected file is missing: {item}")


def main() -> int:
    report = Report()

    validate_expected_files(report)
    validate_json_files(report)
    parse_skill_frontmatter(ROOT / "SKILL.md", report)
    parse_skill_frontmatter(PLUGIN_SKILL / "SKILL.md", report)
    validate_template_index(report)
    validate_markdown_links(report)
    validate_script_syntax(report)
    validate_skill_sync(report)

    print("Frontend Slides repository validation")
    print("=" * 44)

    if report.errors:
        print("\nErrors:")
        for message in report.errors:
            print(f"  - {message}")

    if report.warnings:
        print("\nWarnings:")
        for message in report.warnings:
            print(f"  - {message}")

    if report.ok():
        print("\nAll checks passed.")
        return 0

    print(f"\nValidation failed with {len(report.errors)} error(s).")
    print("Run `bash scripts/sync-plugin-skill.sh` if the nested plugin skill drifted from the root skill files.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
