# Step 7.2 · Constrained selection for the Airbnb log-price model

**Use R3-I as the Step 8 working reference.** Replace the linear restaurant-accessibility term in M6 with its natural log and let the capacity slope differ between private rooms and entire homes. Keep raw metro distance and the city-specific coordinate slopes. Both information criteria prefer R3-I, and the two changes improve the residual patterns that motivated them.

The selected-model [R3-I handoff](r3i/README.md) provides a base R entry point for Step 8. R3 without the capacity interaction remains a comparison model; R3-I is the recommended reference.

The research contrast changes by **+0.039 percentage points**. Under R3-I the weekend-to-weekday geometric-mean price ratio for entire homes is **1.00202 times** the corresponding ratio for private rooms, or **0.202% higher** (ordinary 95% CI **−1.092% to +1.513%**). The interval allows differences in either direction. The log interaction estimate is 0.002018, with SE 0.006630.

## Frozen catalog and results

All candidates used the same 51,341 offers and were full rank. M6 was reproduced before the search, including its rank of 67 and SSE of 5,551.98345. The schema audit covered all 25 input fields and identified no additional distinct measured construct. Every restaurant index is positive (0.593–100). The three restaurant forms were crossed with the presence or absence of the capacity-by-room interaction. A common capacity quadratic was deferred after inspection of support and M6 residuals. [Pre-fit decisions](catalog_decisions.md) · [M6 verification](tables/preflight_m6.csv) · [Schema audit](tables/preflight_schema.csv)

| Model | Restaurant form | Capacity × room | Rank | AIC | BIC | Adjusted R² | Focal difference |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| **R3-I** | **Log** | **Yes** | **68** | **31,178.68** | **31,789.07** | **0.69772** | **+0.202%** |
| R3 | Log | No | 67 | 31,272.47 | 31,874.02 | 0.69716 | +0.209% |
| R2-I | Linear + centered quadratic | Yes | 69 | 31,421.59 | 32,040.83 | 0.69629 | +0.146% |
| R2 | Linear + centered quadratic | No | 68 | 31,514.48 | 32,124.87 | 0.69573 | +0.154% |
| R1-I | Linear | Yes | 68 | 31,542.84 | 32,153.23 | 0.69556 | +0.155% |
| R1 (M6) | Linear | No | 67 | 31,635.89 | 32,237.44 | 0.69501 | +0.163% |

AIC was primary. BIC produced the same order. The criteria count the regression coefficients and the unknown variance. M6, R3-I and R2-I received detailed review. R2-I isolates the alternative restaurant shape at the same capacity specification. Relative to M6, R3-I lowers AIC by 457.21 and BIC by 448.37. Its in-sample SSE falls by **0.890%**, and its residual SE falls from 0.32906 to 0.32760 log-price units. M4 and M7 are outside the search. [Complete formulas, rankings, CIs and diagnostics](tables/catalog_comparison.csv) · [Historical references](tables/historical_references.csv)

## Decisions and diagnostic trade-offs

| Suggestion | Decision for Step 8 | Evidence |
| --- | --- | --- |
| Log restaurant index | Adopt the log form in R3-I | On the same ten raw-index bins, the RMS of mean standardized residuals falls from 0.0437 (M6) to 0.0281 (R3-I). Using log restaurant alone lowers AIC by 363.42 with the same model rank. The fitted restaurant elasticity is 0.1533, equivalent to about 1.47% higher conditional geometric-mean price per 10% higher index with other terms fixed. |
| Linear + quadratic restaurant index | Retain R2-I as a comparison | Its restaurant-bin RMS is 0.0400, and its AIC is 242.92 above R3-I with one additional coefficient. The quadratic leaves a larger negative mean residual in the lowest index decile. |
| Capacity × room type | Adopt the interaction | Comparing R3-I with R3 lowers AIC by 93.79 for one added coefficient. Count-weighted RMS across room-by-capacity cells falls from 0.0530 to 0.0331. One additional unit of capacity is associated with 12.46% higher adjusted geometric-mean price for private rooms and 8.32% for entire homes, over observed capacities 2–6. |
| Common capacity quadratic | Defer | M6 shows different residual patterns by room type and no consistent shared bend. Private rooms have only 178 and 114 offers at capacities 5 and 6, respectively. |
| Log metro distance | Keep raw metro as the reference, log as sensitivity | In the matched R3-I fit, switching to log metro lowers AIC by 1.38 and changes the focal measure to +0.205%, a +0.003 percentage-point change. The shortlist order is unchanged, with zero excluded offers. |
| Other available columns | Exclude from this search | Room and portfolio flags duplicate existing coding. The raw accessibility indices are rescalings within each source file. Source keys identify observations. |

The private-room result is visible at capacity four, where 1,321 offers support the comparison. Their mean standardized residual falls from +0.153 (M6) to −0.006 (R3-I). At capacity six it falls from +0.477 to +0.134. The smaller cell still has appreciable uncertainty. [Capacity counts and residuals](tables/room_capacity_residuals.csv) · [Log-metro sensitivity](tables/log_metro_sensitivity.csv)

![Mean standardized residuals in fixed restaurant deciles and room-by-capacity cells for the three shortlisted models](figures/shortlist_target_profiles.png)

**Spread, location and tails.** Spatial-cell RMS falls from 0.11185 to 0.10902 log-price units using the same 945 cells with at least five offers (50,046 mapped offers). The fitted-decile residual SD ratio increases from 1.188 to 1.199, and fitted-bin residual RMS increases from 0.0635 to 0.0714. The city SD ratio stays near 1.39. The Q–Q plot retains a heavy upper tail, with maximum standardized residual 15.19. Observed mean log price broadly tracks fitted log price, with remaining curvature. Shared listings, hosts or local markets may induce dependence. [R3-I diagnostic plots](figures/fit_diagnostics_R3-I.png) · [City comparison](figures/shortlist_city_diagnostics.png) · [Spatial map](figures/spatial_residuals_R3-I.png)

**Collinearity.** The R3-I VIFs are 18.35 for log restaurant accessibility and 11.33 for linear attraction. Restaurant and attraction indices correlate within every city (Pearson r from 0.516 to 0.904). The treatment-coded capacity interaction has VIF 29.25. Its parents remain in the model, and the focal interaction VIF stays at 4.61. Individual location slopes warrant caution. [Within-city predictor overlap](figures/location_overlap_by_city.png) · [Shortlist coefficients](tables/shortlist_coefficients.csv)

**Influence.** Across five matched case-deletion checks, R3-I's SSE reduction relative to M6 ranges from 0.875% to 0.917%. The highest Cook's distance, focal DFBETAS magnitude and leverage each occur at the same respective offer as in M6. Omitting the five highest M6 focal DFBETAS gives +0.006% (ordinary 95% CI −1.277% to +1.307%). All deletion intervals include zero. Separately, 9 of 10 restaurant deciles show lower SSE in the full fits. Among the 50,827 offers outside the largest 1% of absolute M6 residuals, those same fits still show a 0.817% SSE improvement. These are same-data sensitivity checks. The reported intervals omit specification-search uncertainty and assume the ordinary OLS error structure. [Matched deletion refits and sample sizes](tables/matched_deletion_sensitivity.csv) · [SSE by restaurant decile](tables/restaurant_decile_sse.csv)

## Step 8 candidate simplifications

1. **Assess removing raw metro distance first.** Its R3-I coefficient is −0.00104 log-price units per km (ordinary SE 0.00261) after the other location adjustments. A matched nested comparison can check the loss of fit, focal change, and local residual pattern.
2. **Use R3 as the existing one-term reduction for capacity × room.** Its AIC is 93.79 higher and the capacity-by-room residual pattern is larger, supporting retention. Reuse this comparison when evaluating parsimony.
3. **Keep the research hierarchy intact.** Preserve the three original factor interactions and their parents. When assessing location terms, compare coherent blocks and retain the linear parent of each retained quadratic. The high VIFs alone give little guidance on which location information can be discarded.

## Reproduce or use the reference

The input is the processed CSV at Git blob `7e0512660309b22577aa51ba3534902862270aa1`. Its eligible source keys were matched to the 20 original city/day files. The M6 specification is pinned to PR #19 commit `770cf2e2bbad9ac5d8bd2cab6814908e0233ff0e`, based on Step 7 revision `1b84118cc1087c3ee50c60cf7a00219d55831e77`. [Pinned inputs](https://github.com/SKEla4ever/STA302_Airbnb_Project/tree/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part1_final/data) · [M6 implementation](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/770cf2e2bbad9ac5d8bd2cab6814908e0233ff0e/project_part2/step07_1_manual_combinations/m6/model.R)

From the Step 7.2 directory, run either command below. The Python analysis rebuilds comparison tables, diagnostics, figures and deletion refits. It uses the included Step 7.1 helpers and historical tables in `../step07_1_manual_combinations/`. The base R script fits and ranks the primary catalog, fits the log-metro shortlist, and checks numeric results against the accompanying CSVs.

A fresh Python run from the PR branch reproduced all 18 archived CSV tables, including the six-model catalog, log-metro fits, and matched deletion checks. Numerical comparisons used absolute tolerance `1e-8` and relative tolerance `1e-10`; all passed. The input Git blob matched the pinned value above. The verified environment used Python 3.12 with the package versions in [requirements.txt](requirements.txt). The base R scripts were reviewed but have not been executed locally because no R executable was available.

Install the Python dependencies with `python3 -m pip install -r requirements.txt`, preferably in the project's virtual environment.

```sh
python3 run_selection.py --processed /path/to/part1_offers.csv --raw-dir /path/to/raw
Rscript reproduce_selection.R /path/to/part1_offers.csv
```

For subsequent Step 8 fits, the following base R code uses the included M6 preparation and formula.

```r
source("../step07_1_manual_combinations/m6/model.R")
offers <- prepare_m6_offers(read.csv("/path/to/part1_offers.csv"))
step8_formula <- update(m6_formula, . ~ . - rest_index_norm +
                        log(rest_index_norm) + room_type:person_capacity)
step8_reference <- lm(step8_formula, data = offers, na.action = na.fail)
```
