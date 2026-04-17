# pdf2md — local-first PDF to Markdown converter
# Multi-stage build for minimal image size.
#
# Build:
#   docker build -t pdf2md .
#
# Run (untrusted PDFs — full isolation):
#   docker run --rm --network=none --cap-drop=ALL \
#     --read-only --tmpfs /tmp:noexec,nosuid,size=512m \
#     -v ./input:/input:ro -v ./output:/output \
#     pdf2md --source-pdf /input/doc.pdf --output-path /output
#
# Run (directory, recursive):
#   docker run --rm --network=none --cap-drop=ALL \
#     -v ./pdfs:/input:ro -v ./output:/output \
#     pdf2md --source-pdf /input --recursive --output-path /output

# ── Stage 1: Build ──────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build
COPY pyproject.toml README.md ./
COPY src/ src/

RUN pip install --no-cache-dir --prefix=/install .

# ── Stage 2: Runtime ────────────────────────────────────────────────────────
FROM python:3.12-slim

# Install qpdf for PDF repair support
RUN apt-get update && \
    apt-get install -y --no-install-recommends qpdf && \
    rm -rf /var/lib/apt/lists/*

# Non-root user for security
RUN groupadd --gid 1000 pdf2md && \
    useradd --uid 1000 --gid 1000 --create-home pdf2md

# Copy installed package from builder
COPY --from=builder /install /usr/local

# Create default mount points
RUN mkdir /input /output && chown pdf2md:pdf2md /output

USER pdf2md
WORKDIR /home/pdf2md

ENTRYPOINT ["pdf2md"]
CMD ["--help"]
