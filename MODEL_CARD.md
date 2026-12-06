# Model and analytics card

## Deployed methods

No machine-learning or predictive model is deployed. The product currently computes descriptive summaries and a deterministic, configurable rule-based candidate signal (`robust-change-v1`).

## Intended use

Support researchers and public-health analysts in inspecting aggregated AMR surveillance records, data availability, and unusual reported changes that may warrant further investigation.

## Out-of-scope use

Diagnosis, medicine or dosage recommendation, individual outcome prediction, outbreak confirmation, causal inference, and country ranking by resistance.

## Rule behavior

Requires at least four non-missing years and a latest tested count of at least 30. Flags a final step of at least 15 absolute percentage points when the latest observation is at least two MAD-scaled deviations from the historical median. Configuration and algorithm version are returned in evidence. Sparse records return an insufficient-data result.

## Evaluation and limitations

Unit tests use deterministic synthetic series with known changes. No real WHO dataset is bundled or evaluated, so no sensitivity, specificity, predictive validity, or clinical performance is claimed. Small counts, varying AST methods, changing case mix, selective reporting, and missingness can all affect apparent changes. Expert review is required.
