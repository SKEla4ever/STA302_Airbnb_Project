# R3-I working model for Step 8

**R3-I is the selected Step 7.2 working reference.** It replaces M6's linear restaurant-accessibility term with `log(rest_index_norm)` and adds `room_type:person_capacity`. Raw metro distance, city-specific coordinate slopes, the three existing factor interactions, and every other M6 adjustment remain. **R3** names the separate candidate with log restaurant accessibility and a common capacity slope; **R3-I** includes the additional interaction.

R3-I ranked first under both AIC and BIC in the six-model primary catalog. Relative to M6, it adds one coefficient, lowers AIC by 457.21 and BIC by 448.37, and reduces in-sample SSE by 0.890%. See the [full Step 7.2 report](../README.md) and [candidate comparison](../tables/catalog_comparison.csv) for the complete search and sensitivity results.

## Published reference results

These results use the same 51,341 offers as M6 and the natural log of advertised price for **two guests and two nights**.

| Measure | R3-I |
| --- | ---: |
| Observations | 51,341 |
| Coefficients, including intercept | 68 |
| SSE | 5502.545764465419 |
| Residual SE | 0.327595152799 |
| Adjusted R-squared | 0.697716521978 |
| AIC | 31178.67950187838 |
| BIC | 31789.070402201927 |
| Focal log interaction | 0.002017955120 |
| Ordinary SE of focal interaction | 0.006629517458 |
| Focal ratio of ratios | 1.002019992561 |
| Ordinary 95% CI for ratio of ratios | [0.989084049077, 1.015125121500] |
| Ratio-of-ratios percentage difference | +0.201999256% |
| Ordinary 95% CI on percentage scale | [−1.091595092%, +1.512512150%] |

The entire-home weekend-to-weekday conditional geometric-mean price ratio is estimated to be 1.00202 times the corresponding private-room ratio. The interval includes 1. This is an adjusted association shared across cities, not a causal effect or an entire-home weekend premium by itself. The capacity interaction allows different capacity slopes by room type while preserving that focal contrast.

## Fit or reuse R3-I

Run from the **repository root** with base R and the processed Part 1 CSV:

```sh
Rscript project_part2/step07_2_constrained_selection/r3i/model.R project_part1_final/data/processed/part1_offers.csv
```

To retain the fitted model for subsequent comparisons, source the same file from the repository root:

```r
source("project_part2/step07_2_constrained_selection/r3i/model.R")
offers <- prepare_r3i_offers(read.csv(
  "project_part1_final/data/processed/part1_offers.csv",
  stringsAsFactors = FALSE
))
r3i <- lm(r3i_formula, data = offers, na.action = na.fail)
r3i_summary(r3i)
```

Sourcing only defines helpers and the formula. The entry point reuses [M6 preparation and coding](../../step07_1_manual_combinations/m6/model.R), including within-city coordinate centering, and requires a positive, finite restaurant index. No rows are silently excluded. The references remain Amsterdam, weekdays, private rooms, studios, non-Superhosts, and single-offer hosts.

The results above come from the executed Python analysis and its saved comparison table. This base R handoff follows the same specification and ordinary t interval; it has not been executed in the preparation environment.

## Remaining limitations and handoff

Restaurant and room-capacity residual patterns improve, while fitted-bin mean curvature, unequal residual spread, a heavy upper tail, and possible dependence remain. Restaurant, attraction, and other location terms overlap substantially. The ordinary intervals assume the fitted OLS error structure and omit uncertainty from specification selection; the comparisons are in-sample.

Keep the log-metro fit as a close sensitivity alternative. Assessing removal of raw metro distance is a proposed Step 8 comparison, not a change already made to this reference. Preserve the research interactions and hierarchy when considering simplification.
