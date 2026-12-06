# Data directory

- `official/who_glass_2024/source_exports/` contains unchanged WHO GLASS latest-year chart exports.
- `official/who_glass_2024/time_series_exports/` contains 93 unchanged WHO GLASS country trend-chart exports, covering comparable trend data from 2018–2024.
- The dashboard export rows are transformed into AMR Radar's app format by `scripts/import_who_glass_exports.py`; the source files remain unchanged.
- `sample/synthetic_demo.json` is a deterministic fictional fixture for tests and development only.
- `raw/` and `processed/` remain ignored by Git for local import work.

See [DATA_SOURCES.md](../DATA_SOURCES.md) for the observation years, attribution, reuse terms, and the limits of this snapshot. WHO’s wider dashboard includes 2016–2017 reports not present in this export set; the latest published observation year in the 2026 dashboard refresh is 2024.
