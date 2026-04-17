# Golden Files

This directory contains expected markdown output for determinism tests.

## How It Works

Each golden file corresponds to a fixture PDF in `tests/fixtures/`.
The golden-file test (`test_determinism.py`) processes the fixture and
compares the output byte-for-byte against the golden file.

## Updating Golden Files

When parser behavior changes intentionally:

```bash
pytest tests/test_determinism.py --update-golden
```

Always review the diff before committing updated golden files.
