# Analytical methodology

AMR Radar is an exploratory research tool. It does not provide clinical decision support or prove outbreaks, causation, transmission, or pathogen change.

## Observation semantics

- Preserve reported source percentages and counts; identify derived fields separately.
- Keep missing values null. Never convert absent measurements or reporting years to zero.
- Do not interpolate missing years by default.
- Use a denominator only when the source supplies a valid count or denominator. Never reverse-engineer counts from percentages.
- Treat unadjusted reported data and modelled estimates as different data products.

## Trend summaries

The interface's overview line is an arithmetic mean of non-null reported percentages in each selected reporting year. It is not a pooled, population-weighted, or modelled estimate. Country comparisons can reflect differences in sample sizes, case mix, laboratory methods, and reporting continuity.

Year-over-year change is the absolute percentage-point difference between adjacent available observations. Missing years are not interpolated. The current API's robust candidate signal compares the latest valid observation with the prior median and the prior median absolute deviation (MAD).

## Candidate signal eligibility

Default configuration (`robust-change-v1`):

- At least 4 non-missing reporting years.
- Latest tested sample size at least 30.
- Absolute last step at least 15 percentage points.
- Latest value's absolute deviation from the prior median at least 2 MAD-scaled deviations (`1.4826 × MAD`).

These are AMR Radar defaults, not WHO criteria. A zero historical MAD is handled explicitly: a value equal to the baseline is not flagged; a value that differs is considered an infinite robust deviation, subject to the absolute-change and sample rules. The stored version/configuration should be retained with each persisted signal.

An insufficient series returns an insufficient-data explanation instead of a forced model result. A candidate signal is a prompt for review of source continuity, AST methods, case mix, sampling, and denominators.

## Confidence intervals

When valid resistant counts `x` and denominator `n` exist, use a two-sided 95% Wilson score interval for a binomial proportion. For `p=x/n` and `z=1.96`, the center is `(p + z²/(2n))/(1+z²/n)` and the half-width is `z√(p(1-p)/n + z²/(4n²))/(1+z²/n)`. Convert interval endpoints to 0–100 percentage units. If counts/denominator are absent or invalid, no interval is manufactured.

## Data-quality score

The current equal-weight dataset score is the arithmetic mean of three displayed percentages: measurement completeness, sample-size availability, and duplicate-free dimension groups. Its components are visible. This is an AMR Radar data-check summary, not an official WHO rating and not a measure of representativeness. Continuity and validity checks are shown separately as the importer expands.

## Synthetic evaluation

The deterministic fixture includes a designed step change, missing measurement, missing sample-size record, and absent country-year coverage. Tests check those expected mechanics only. Synthetic tests do not establish real-world predictive accuracy.
