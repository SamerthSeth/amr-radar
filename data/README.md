# Data directory

- `official/who_glass_2024/source_exports/` contains the unchanged WHO GLASS chart exports used in the bundled release.
- The dashboard export rows are transformed into AMR Radar's app format by `scripts/import_who_glass_exports.py`; the source files remain unchanged.
- `sample/synthetic_demo.json` is a deterministic fictional fixture for tests and development only.
- `raw/` and `processed/` remain ignored by Git for local import work.

See [DATA_SOURCES.md](../DATA_SOURCES.md) for the observation year, attribution, reuse terms, and the limits of this snapshot.
