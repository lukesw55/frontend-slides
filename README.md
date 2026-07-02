# Frontend Slides

A coding-agent skill for creating stunning HTML presentations — from scratch or by converting PowerPoint files. It is packaged as a Claude Code plugin, and the core `SKILL.md` can also be read by other coding agents with filesystem and shell access.

> **This is a maintained fork** of [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides). It tracks the original and adds security-hardened scripts, repository validation, and CI. All design credit belongs to the original author — see [Credits](#credits).

## What This Does

Frontend Slides helps you create beautiful web presentations without writing CSS or JavaScript. Instead of asking you to describe your aesthetic in words, it generates visual previews and lets you pick what you like.

- **Zero dependencies** — single HTML files with inline CSS/JS. No npm, no build tools, no frameworks.
- **Visual style discovery** — can't articulate design preferences? Pick from generated previews.
- **PPT conversion** — convert existing PowerPoint files to web, preserving images and content.
- **Anti-AI-slop** — curated distinctive styles that avoid generic AI aesthetics.
- **Bold template pack** — 34 optional design-forward templates, loaded progressively.
- **Production quality** — accessible, fixed 16:9, well-commented code you can customize.

## Installation

### Via Claude Code marketplace source

Install directly from this fork. Run these as two separate Claude Code messages — do not paste both lines at once.

```text
/plugin marketplace add https://github.com/lukesw55/frontend-slides
```

After that finishes:

```text
/plugin install frontend-slides@frontend-slides
```

Use the HTTPS URL. The short `owner/repo` form can make Claude Code try SSH, which fails if GitHub is not already in your `known_hosts`.

Then invoke it with `/frontend-slides:frontend-slides`. Claude Code namespaces plugin-installed skills as `/plugin-name:skill-name`.

### Manual installation

```bash
mkdir -p ~/.claude/skills/frontend-slides/scripts
cp SKILL.md STYLE_PRESETS.md viewport-base.css html-template.md animation-patterns.md ~/.claude/skills/frontend-slides/
cp -R bold-template-pack ~/.claude/skills/frontend-slides/
cp scripts/extract-pptx.py scripts/deploy.sh scripts/export-pdf.sh ~/.claude/skills/frontend-slides/scripts/
```

Or clone directly:

```bash
git clone https://github.com/lukesw55/frontend-slides.git ~/.claude/skills/frontend-slides
```

Then invoke it with `/frontend-slides`. Standalone skills are not namespaced.

### Other coding agents

Agents such as Codex, Gemini CLI, OpenCode, or other local assistants can use the same core skill. Point the agent at this repo and ask it to use the Frontend Slides skill:

```text
https://github.com/lukesw55/frontend-slides
```

If the agent can read files, it should start from `SKILL.md` and load only the referenced support files it needs (`STYLE_PRESETS.md`, `viewport-base.css`, `html-template.md`, `animation-patterns.md`, `bold-template-pack/`, `scripts/`).

## Usage

### Create a new presentation

```text
/frontend-slides:frontend-slides

> "I want to create a pitch deck for my AI startup"
```

The skill will ask about your content, generate 3 style previews to compare, let you pick a direction, build the full deck, and open it in your browser.

### Convert a PowerPoint

```text
/frontend-slides:frontend-slides

> "Convert my presentation.pptx to a web slideshow"
```

The skill extracts text, images, and notes, shows you the extracted content for confirmation, lets you pick a style, and generates an HTML deck with your original assets.

## Recommendations & Tips

Getting the best results out of this skill comes down to a few habits:

- **Give a rich brief.** Audience, tone, and the one message each slide must land help the skill infer a fitting style. "Investor pitch, confident but not flashy, technical audience" beats "make a deck."
- **React, don't specify.** The style-discovery step exists because picking from previews is faster and better than describing a look in words. Skim the 3 previews and choose — you can always ask for a variation.
- **Name a style only if you already know it.** Otherwise let the skill propose. Forcing a preset up front skips the part that makes results distinctive.
- **Review extracted content before converting a PPT.** Check the extracted JSON and asset list first. Fix titles or missing images at that stage — it is cheaper than editing the generated HTML.
- **Split dense slides instead of shrinking.** If a source slide is too packed for a 1920×1080 stage, break it into two slides rather than cramming. Readability wins.
- **Keep decks as single HTML files.** Zero dependencies means the deck still opens years from now. Avoid bolting on frameworks.
- **Deploy a folder when the deck has many assets.** `bash scripts/deploy.sh ./my-deck/` uploads the whole folder as-is and is more reliable than deploying a standalone HTML file whose asset references must be reconstructed.
- **Approve before going public.** Deployment publishes to a public URL. Confirm the content is ready to share first, then check the live URL for missing images.
- **Use `--compact` for large PDFs.** `bash scripts/export-pdf.sh deck.html out.pdf --compact` renders at 1280×720, cutting file size 50–70% with minimal visual loss. Remember PDFs are static — animations and interactivity are flattened.

## Included Styles

Twelve curated presets ship in `STYLE_PRESETS.md`, spanning dark themes (Bold Signal, Electric Studio, Creative Voltage, Dark Botanical), light themes (Notebook Tabs, Pastel Geometry, Split Pastel, Vintage Editorial), and specialty looks (Neon Cyber, Terminal Green, Swiss Modern, Paper & Ink).

Beyond the presets, the **Bold Template Pack** adds 34 design-forward systems (Neo-Grid Bold, Editorial Tri-Tone, Creative Mode, Broadside, Signal, Vellum, and more), loaded progressively so the safe presets remain the default fallback. During style discovery the preview set is:

- 1 safe preset from `STYLE_PRESETS.md`
- at least 1 bold template from `bold-template-pack/selection-index.json`
- 1 wildcard — another bold template or a self-generated custom design

The agent reads the compact index first, loads only shortlisted `preview.md` cards for previews, and expands the full `design.md` for exactly one template after you pick it.

Browse the full gallery with screenshots in the [original template library](https://github.com/zarazhangrui/beautiful-html-templates).

## Architecture

The skill uses **progressive disclosure** — `SKILL.md` is a workflow map, and supporting files load on demand:

| File                                        | Purpose                                            | Loaded When                  |
| ------------------------------------------- | -------------------------------------------------- | ---------------------------- |
| `SKILL.md`                                  | Core workflow and rules                            | Always (skill invocation)    |
| `STYLE_PRESETS.md`                          | 12 curated visual presets                          | Phase 2 (style selection)    |
| `bold-template-pack/selection-index.json`   | Compact bold template metadata                     | Phase 2 (style selection)    |
| `bold-template-pack/templates/*/preview.md` | Tiny style cards for shortlisted previews          | Phase 2 (after shortlisting) |
| `bold-template-pack/templates/*/design.md`  | Full design system for the selected template       | Phase 3 (after selection)    |
| `viewport-base.css`                         | Mandatory fixed-stage CSS                          | Phase 3 (generation)         |
| `html-template.md`                          | HTML structure and JS features                     | Phase 3 (generation)         |
| `animation-patterns.md`                     | CSS/JS animation reference                         | Phase 3 (generation)         |
| `references/ppt-conversion.md`              | Detailed PPT conversion workflow                   | Phase 4 (conversion)         |
| `references/share-export.md`                | Deploy and PDF export guidance                     | Phase 6 (sharing/export)     |
| `scripts/extract-pptx.py`                   | PPT content/layout extraction                      | Phase 4 (conversion)         |
| `scripts/deploy.sh`                         | Deploy to Vercel                                   | Phase 6 (sharing)            |
| `scripts/export-pdf.sh`                     | Export slides to static PDF                        | Phase 6 (export)             |

## Sharing Your Presentations

**Deploy to a live URL** (Vercel free tier — the skill walks you through signup/login on first use):

```bash
bash scripts/deploy.sh ./my-deck/
bash scripts/deploy.sh ./presentation.html
```

**Export to PDF** (Playwright screenshots each slide; installs automatically; animations are not preserved):

```bash
bash scripts/export-pdf.sh ./my-deck/index.html
bash scripts/export-pdf.sh ./presentation.html ./output.pdf --compact
```

## Requirements

- A local coding agent with filesystem access and the ability to run shell commands
- Claude Code is required only for the marketplace-source install and `/frontend-slides:frontend-slides` command
- PPT conversion: Python with `python-pptx`
- URL deployment: Node.js + a Vercel account (free)
- PDF export: Node.js (Playwright installs automatically)

## Credits

Originally created by **[@zarazhangrui](https://github.com/zarazhangrui)** — [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides). The skill design, styles, and template pack are her work. This fork exists to maintain hardened scripts and repository tooling on top of the original; all design credit is hers.

## License

MIT — use it, modify it, share it.
