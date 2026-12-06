# Data dictionary

## Canonical observation

One row represents an aggregate country, year, pathogen, antibiotic, and infection-type observation as supplied by a source. A source can provide a percentage without counts; AMR Radar keeps those counts null.

| Field | Type | Meaning |
|---|---|---|
| `id` | integer | Internal observation identifier. |
| `country_code` | string | Source country or area code. Demo identifiers are fictional. |
| `country_name` | string | Display label associated with the source code. |
| `reporting_year` | integer | Calendar/reporting year represented by the source. |
| `pathogen` | string | Bacterial group name; original source label is retained in metadata when normalized. |
| `antibiotic` | string | Antibiotic/antimicrobial label. |
| `infection_type` | string | Source infection, specimen, or syndrome category. |
| `tested_count` | integer, nullable | Interpretable AST denominator or tested isolate count when supplied. |
| `resistant_count` | integer, nullable | Resistant isolate count when supplied. |
| `intermediate_count` | integer, nullable | Intermediate isolate count when supplied. |
| `susceptible_count` | integer, nullable | Susceptible isolate count when supplied. |
| `denominator` | integer, nullable | Explicit source denominator, when present. |
| `resistance_percentage` | number 0–100, nullable | Reported source percentage or derived value only when counts support derivation. |
| `lower_confidence_bound` | number, nullable | Source or valid derived lower interval bound. |
| `upper_confidence_bound` | number, nullable | Source or valid derived upper interval bound. |
| `coverage_per_million` | number, nullable | Surveillance coverage indicator if supplied. |
| `observation_type` | string | `reported`, `derived`, or `synthetic_demo`; never conflate these. |
| `original_source_measure` | string, nullable | Original text/value as received. |
| `source_id` | foreign key | Data source and attribution metadata. |
| `import_batch_id` | foreign key | Import version, source file, dates, and validation report. |
| `source_row_id` | string, nullable | Source row identifier used for traceability/idempotence. |
| `metadata` | JSON | Additional source-specific fields and normalization notes. |
| `created_at` | timestamp | Database insertion time. |

## Provenance entities

- `Country`, `Pathogen`, `Antibiotic`, and `InfectionType` hold reusable dimension values.
- `DataSource` stores a source name, URL, and attribution/license statement.
- `ImportBatch` stores filename, version, period, retrieval/import dates, counts, and a validation report.
- `DataQualityIssue` stores row-level or batch-level validation findings.
- `SurveillanceIndicator` stores non-resistance coverage measures.
- `CandidateSignal` stores the algorithm version, configuration, and evidence used for reproducibility.
- `AnalysisConfiguration` stores named analysis parameters.

## Missing values and units

Null means not supplied/not available. It does not mean zero. Percentages use 0–100 units. AMR Radar does not infer sample counts from a percentage.
