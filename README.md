# pdf2md

Local-first PDF to Markdown converter tuned for Obsidian vaults.

## What It Does

- Converts one PDF or a directory of PDFs into Markdown notes.
- Adds Obsidian-friendly YAML frontmatter (`title`, `source`, `created`, `tags`).
- Supports conservative/aggressive cleanup modes.
- Handles filename collisions deterministically.
- Optionally writes a `manifest.json` run report.

## Install

```bash
pip install -e .[dev]
```

For better extraction quality:

```bash
pip install pypdf
```

Optional repair support:

```bash
brew install qpdf
```

## Usage

```bash
pdf2md --source-pdf ./my-paper.pdf --output-path ./vault/inbox
pdf2md --source-pdf ./pdfs --recursive --manifest
pdf2md --source-pdf ./my-paper.pdf --cleanup aggressive --overwrite
```

### Dry Run

```bash
pdf2md --source-pdf ./pdfs --recursive --dry-run
```
