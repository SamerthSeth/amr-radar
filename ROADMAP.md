# Roadmap

## Current release: MVP foundation

- Synthetic-data overview, interactive filters, country and pathogen pages, signal monitor, quality matrix, methodology, and CSV export.
- FastAPI read endpoints and SQLAlchemy schema, with SQLite local default and PostgreSQL Compose configuration.
- CSV/XLSX profiling, explicit mapping, validation report, and CLI tools.

## Next

- Test the adapter against a user-selected permitted WHO GLASS export and commit a reviewed example mapping (without committing restricted raw data).
- Persist validated imports and import histories through a protected operational workflow.
- Add WHO region mapping with versioned source and validation.
- Add component-level row validation, source version comparisons, and deduplication review tooling.
- Add country profile comparison charts with explicit denominator and continuity caveats.
- Add count-backed Wilson intervals to chart tooltips.
- Add end-to-end browser journey tests and accessibility review.

## Later

- Replace the hand-drawn coverage backdrop with a verified geographic dataset while retaining coverage semantics.
- Add versioned analysis configuration and persisted candidate-signal runs.
- Improve ingestion for real export schema variations after inspecting files.
- Publish reproducible demo deployment and screenshots after deployment approval.

No phase should be described as complete until its core behavior is implemented and checked.
