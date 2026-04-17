# pdf2md

Local-first, security-first PDF to Markdown converter designed for [Obsidian](https://obsidian.md/) vaults.

## Features

- Converts single PDFs or entire directories to Obsidian-ready Markdown
- YAML frontmatter generation (`title`, `source`, `created`, `tags`)
- Image extraction with wiki-link embeds (`![[...]]`)
- Conservative and aggressive cleanup modes
- Deterministic output (same PDF + config = byte-identical .md)
- Dry-run mode for safe previewing
- JSON manifest for run auditing
- Security-hardened: YAML injection prevention, path traversal blocking, wiki-link escaping
- Zero network during processing — fully offline
- Docker support for untrusted PDF isolation

## Requirements

- Python 3.11+
- Optional: [qpdf](https://qpdf.readthedocs.io/) for PDF repair (`brew install qpdf` / `apt install qpdf`)

## Installation

```bash
git clone <repo-url> && cd pdf2md
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Verify:

```bash
pdf2md --version
pdf2md setup
```

## Quick Start

```bash
# Convert a single PDF
pdf2md --source-pdf ./document.pdf

# Convert to a specific directory
pdf2md --source-pdf ./document.pdf --output-path ./vault/inbox

# Convert a directory of PDFs
pdf2md --source-pdf ./pdfs/ --recursive --output-path ./vault/inbox

# Preview without writing files
pdf2md --source-pdf ./pdfs/ --recursive --dry-run
```

## Usage

```
pdf2md --source-pdf PATH [OPTIONS]
pdf2md setup              # Check parser/dependency status
pdf2md version            # Print version
```

### Options

| Flag | Description | Default |
|------|-------------|---------|
| `--source-pdf PATH` | PDF file or directory (required) | — |
| `--output-path DIR` | Output directory | Current directory |
| `--recursive` | Recurse into subdirectories | Off |
| `--ocr auto\|always\|never` | OCR mode | `auto` |
| `--cleanup conservative\|aggressive` | Cleanup mode | `conservative` |
| `--overwrite` | Overwrite existing .md files | Off |
| `--no-repair` | Skip qpdf structural repair | Off |
| `--manifest` | Write manifest.json after run | Off |
| `--dry-run` | Show what would be processed | Off |
| `--config PATH` | Explicit config file path | Auto-discover |
| `--verbose` / `--quiet` | Log verbosity | Normal |
| `--version` | Print version and exit | — |

### Cleanup Modes

- **conservative** (default): Minimal whitespace normalization. Preserves original document structure. Safe for legal documents, contracts, and any content where fidelity matters.
- **aggressive**: Normalizes headings (setext → ATX), fixes list markers (`•` → `-`, `1)` → `1.`), de-hyphenates line-wrapped words, collapses excessive blank lines.

### Output Structure

```
output-path/
├── my-document.md                  # Markdown with frontmatter
├── my-document_assets/             # Extracted images
│   ├── image_001_001.png
│   ├── image_001_002.png
│   └── image_002_001.png
└── manifest.json                   # (if --manifest)
```

Filenames are lowercased with spaces replaced by hyphens: `AI Content Automation.pdf` → `ai-content-automation.md`.

### Frontmatter

Generated at the top of each .md file:

```yaml
---
title: my-document
source: My Document.pdf
created: 2026-04-17
tags:
  - pdf-import
---
```

Images are embedded as Obsidian wiki-links:

```markdown
![[my-document_assets/image_001_001.png]]
```

## Configuration

Settings are loaded in order (later overrides earlier):

1. Built-in defaults
2. `~/.config/pdf2md/config.toml`
3. `./config.toml`
4. `--config PATH` (explicit)
5. CLI flags

Copy and customize:

```bash
cp config.toml.example config.toml
```

See `config.toml.example` for all options with documentation.

## Docker

For processing untrusted PDFs in full isolation:

```bash
# Build
docker build -t pdf2md .

# Run — single file (no network, read-only, non-root)
docker run --rm --network=none --cap-drop=ALL \
  --read-only --tmpfs /tmp:noexec,nosuid,size=512m \
  -v ./input:/input:ro -v ./output:/output \
  pdf2md --source-pdf /input/document.pdf --output-path /output

# Run — directory
docker run --rm --network=none --cap-drop=ALL \
  -v ./pdfs:/input:ro -v ./output:/output \
  pdf2md --source-pdf /input --recursive --output-path /output
```

With docker compose:

```bash
# Place PDFs in ./input/, results appear in ./output/
docker compose run --rm pdf2md --source-pdf /input/doc.pdf --output-path /output
```

### Docker Security Model

| Control | Purpose |
|---------|---------|
| `--network=none` | Zero network egress during processing |
| `--cap-drop=ALL` | Drop all Linux capabilities |
| `--read-only` | Read-only root filesystem |
| `--tmpfs /tmp` | Writable temp with noexec |
| `-v ./input:/input:ro` | Input mounted read-only |
| Non-root user (UID 1000) | No privilege escalation |

## Security

- **Zero network during processing** — no HTTP calls, no telemetry, no cloud APIs
- **YAML injection prevention** — frontmatter values are escaped to block multiline/special char injection
- **Wiki-link escaping** — `[[...]]` in extracted PDF text is escaped to prevent unintended Obsidian links
- **Path traversal blocking** — `../` and control characters stripped from all filenames
- **Filename sanitization** — Unicode NFC normalization, unsafe character removal, case-fold collision detection
- **No shell injection** — all subprocess calls use list form, never `shell=True`
- **No eval/exec/pickle** — no dynamic code execution anywhere in the codebase

## Parser Backends

| Backend | Status | Best For |
|---------|--------|----------|
| `pypdf` | Default | Born-digital text PDFs |
| `docling` | Future | Tables, multi-column, scanned PDFs, OCR |

The parser is a pluggable function boundary (`ParseFn`). Switching backends requires no pipeline changes.

## Known Limitations

- **Scanned PDFs** produce sparse/empty output with the pypdf backend (OCR requires Docling, planned)
- **Images are appended** at the end of the note, not inline (pypdf doesn't provide position data)
- **Stylized text** (e.g., spaced-out characters in design-heavy PDFs) may extract poorly with pypdf
- **Per-file timeout** is configured but not enforced as a hard runtime cutoff yet

## Development

```bash
# Run tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=pdf2md

# Type check
# (add mypy to dev deps when ready)

# Quick smoke test
pdf2md --source-pdf tests/fixtures/sample.pdf --output-path /tmp/test --verbose
```

## License

MIT
