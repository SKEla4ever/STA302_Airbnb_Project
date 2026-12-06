# Step 9 · Does metro distance need to stay in the Airbnb price model?

**Carry C1 and F into Step 10. C1 is the preferred simplification if the research question requires general location adjustment. F is the reference to keep if the team wants to compare offers at the same distance from a metro station.** L remains the sensitivity analysis for a nonlinear metro association. All three use the same 51,341 offers in ten cities.

C1 removes one coefficient. Relative to F it lowers AIC by 1.84 and BIC by 10.69, increases SSE by 0.00031%, and moves the focal estimate by +0.00103 percentage points. Replacing raw distance with log distance recovers more SSE, but C1 still has a 0.46 lower AIC than L. Five matched case-deletion checks preserve this ordering. The choice for Step 10 turns on which location characteristics the research question holds fixed.

## What the three models estimate

The response is the natural log of the advertised total price for two guests staying two nights. The focal coefficient is the weekend × entire-home interaction. At fixed city and included covariates, its exponential is the weekend-to-weekday conditional geometric-mean price ratio for entire homes divided by the corresponding ratio for private rooms. The model allows city-specific day and room contrasts, with a common focal ratio of ratios across cities.

| Model | Metro term | Other location adjustments |
|---|---|---|
| F · Step 7.2 R3-I | Distance to the nearest station in km | City, city-centre distance, attraction access, log restaurant access and city-specific coordinate slopes |
| C1 · Reduced model | Omitted | Same as F |
| L · Step 7.2 R3-I-L | Natural log of distance to the nearest station in km | Same as F |

The three models retain Superhost status, the rating and attraction quadratics, the city–day and city–room interactions, and room-specific capacity slopes. Their exact formulas are in the model table. The design matrices agree column for column after removing the respective metro column from F and L. [Formulas and fit metrics](tables/model_comparison.csv) · [Source, coding and reference checks](tables/reference_check.csv)

## Fit and nested comparisons

| Measure | F | C1 | L |
|---|---:|---:|---:|
| Regression coefficients, including intercept | 68 | 67 | 68 |
| Residual df | 51,273 | 51,274 | 51,273 |
| SSE | 5,502.545764 | 5,502.562895 | 5,502.397684 |
| Residual SE, log-price units | 0.327595 | 0.327592 | 0.327591 |
| Adjusted R² | 0.69771652 | 0.69772148 | 0.69772466 |
| AIC | 31,178.680 | **31,176.839** | 31,177.298 |
| BIC | 31,789.070 | **31,778.384** | 31,787.689 |

L has the smallest SSE and the highest adjusted R². C1 has the lowest AIC and BIC. AIC barely separates C1 and L, while BIC favours C1 by 9.30 units. The information criteria include the residual-variance parameter and use Gaussian ML variance SSE/n. Residual SE uses the residual degrees of freedom.

| Term added to C1 | SSE increase on deletion | Increase relative to full SSE | Partial F (1, 51,273) | Ordinary p-value | Partial R² |
|---|---:|---:|---:|---:|---:|
| Raw metro distance (F) | 0.017131 | 0.000311% | 0.1596 | 0.6895 | 0.00000311 |
| Log metro distance (L) | 0.165211 | 0.003003% | 1.5395 | 0.2147 | 0.00003002 |

Each partial R² divides the SSE gain by C1's SSE. Even the log term explains about 0.0030% of the variation left unexplained by C1. The same data support both comparisons. F and L are nonnested, so their comparison uses information criteria and residual diagnostics. [Nested comparisons and ordinary metro coefficient estimates](tables/nested_comparisons.csv)

## Stability of the research contrast

| Model | Focal log estimate | Ordinary SE | Ratio of ratios | Percentage difference (ordinary 95% CI) | Change from F, percentage points |
|---|---:|---:|---:|---:|---:|
| F | 0.00201796 | 0.00662952 | 1.002020 | +0.20200% [−1.09160%, +1.51251%] | — |
| C1 | 0.00202823 | 0.00662941 | 1.002030 | +0.20303% [−1.09056%, +1.51353%] | +0.00103 |
| L | 0.00204489 | 0.00662939 | 1.002047 | +0.20470% [−1.08891%, +1.51522%] | +0.00270 |

Under C1 the estimated weekend-to-weekday price ratio for entire homes is 0.203% higher than for private rooms at the same values of the included covariates. Its interval allows a smaller or a larger ratio. Dropping raw metro changes the interval width by −0.000014 percentage points against a reference width of 2.60411. C1's comparison holds the remaining location variables fixed and allows metro distance to vary. [Estimates, transformed intervals and signed changes](tables/focal_contrasts.csv)

## Where metro distance makes a difference

| Pooled metro distance | Offers | F mean residual | C1 mean residual | L mean residual |
|---|---:|---:|---:|---:|
| Under 100 m | 2,072 | −0.00294 | −0.00264 | +0.00141 |
| 100 to under 250 m | 10,855 | +0.00209 | +0.00230 | +0.00372 |
| 250 to under 500 m | 17,730 | −0.00830 | −0.00816 | −0.00806 |
| 500 m to under 1 km | 11,827 | +0.00667 | +0.00668 | +0.00585 |
| 1 to under 2 km | 6,062 | +0.01335 | +0.01300 | +0.01121 |
| 2 km or more | 2,795 | −0.01047 | −0.01165 | −0.01342 |

A positive residual means observed log price exceeded fitted log price. The log term brings the pooled mean closer to zero below 100 m, while moving it farther from zero in the 100–250 m band. Residual SD in these two bands is about 0.339 and 0.337 log-price units, respectively, under all three fits. The log term gives a different near-station adjustment without a consistent improvement across bands. [Raw and log distance plots](figures/metro_distance.png) · [All pooled and city-specific means, SDs and counts](tables/metro_residual_profiles.csv)

Within a city, the baseline pattern is larger than the change from dropping metro. Below 100 m, C1 mean residuals are +0.0585 in Athens (161 offers) and −0.0379 in Budapest (195 offers). In the Budapest 1–2 km band the C1 mean is +0.1715 (156 offers). Across city bands with at least 30 offers, the largest absolute C1−F difference is 0.00191 in Budapest at ≥2 km (158 offers), and the largest absolute C1−L difference is 0.00567 in Rome below 100 m (213 offers). Four city bands contain 1–29 offers and one is empty. The table flags each cell below 30. [Matched city-band comparisons](figures/metro_by_city.png)

## Residual diagnostics

| Measure | F | C1 | L |
|---|---:|---:|---:|
| Fitted-decile RMS of mean standardized residuals | 0.07143 | 0.07138 | 0.07134 |
| Fitted-decile residual SD, max/min | 1.19883 | 1.19890 | 1.19889 |
| City × day × room RMS of mean log residuals | 0.00912 | 0.00912 | 0.00912 |
| Room × capacity RMS of mean standardized residuals | 0.03308 | 0.03307 | 0.03304 |
| Spatial-cell RMS of mean log residuals | 0.109017 | 0.109024 | 0.108985 |
| 99th percentile of standardized residuals | 2.949 | 2.948 | 2.947 |
| Maximum standardized residual | 15.188 | 15.187 | 15.186 |

All numerical fitted-decile summaries use the same ten bins formed from F's fitted values. Each bin has equal weight in the fitted-decile RMS. The city, room and spatial RMS statistics weight each group mean by its offer count. The spatial RMS covers the same 945 within-city 1 km cells containing at least five offers (50,046 offers). Across all 40 city × day × room groups, the largest absolute change in mean log residual from F to C1 is 0.000027. Standardization uses each fit's residual SE and leverage. [Diagnostic summary](tables/diagnostic_summary.csv) · [Fitted deciles](tables/fitted_deciles.csv) · [Research subgroups](tables/city_day_room_residuals.csv) · [Room and capacity](tables/room_capacity_residuals.csv) · [Spatial cells](tables/spatial_cells.csv) · [City summaries](tables/city_diagnostics.csv)

Residual curvature, unequal spread and the heavy upper tail persist. For C1 the mean residual is +0.0276 in the lowest F-fitted decile, −0.0289 in the seventh and +0.0462 in the highest. The within-city residual SD ranges from 0.264 in Lisbon to 0.366 in Barcelona. The same Athens weekday offer (analysis row 3,577) has the largest standardized residual in all three models. The plots show each fit against its own fitted values on matched axes. [Residual, scale–location and normal Q–Q plots](figures/fit_diagnostics.png)

## Matched influence sensitivity

The five historical deletion sets were identified by source file and source-row key. Each row below uses the same remaining offers for all three models. Refits preserve full-sample factor coding and coordinate centering. All sets retain both one-column nestings and the original design ranks.

| Scenario | Retained offers | F focal % | C1 focal % | L focal % |
|---|---:|---:|---:|---:|
| Complete sample | 51,341 | +0.20200 | +0.20303 | +0.20470 |
| Omit top 10 M6 Cook's distance | 51,331 | +0.12554 | +0.12579 | +0.12746 |
| Omit top 5 absolute M6 focal DFBETAS | 51,336 | +0.00634 | +0.00729 | +0.00889 |
| Omit top 5 M6 leverage | 51,336 | +0.20006 | +0.20222 | +0.20382 |
| Omit 5 highest advertised prices | 51,336 | +0.26174 | +0.26288 | +0.26453 |
| Omit 9 pooled extension-term DFBETAS cases | 51,332 | +0.18092 | +0.18174 | +0.18336 |

Across these deletions, C1−F ranges from +0.00025 to +0.00216 percentage points. Omitting the five offers with the highest focal DFBETAS has a larger effect on C1 itself (−0.19574 percentage points). All deletion intervals include zero. C1 has the lowest AIC on every matched subset, with an advantage over L of 0.43–0.63. The complete sample remains the primary analysis. [Deletion results and contrasts](tables/influence_sensitivity.csv) · [Removed observation identities](tables/influence_deletion_cases.csv)

## Step 10 decision and limits

The original research question asks for adjustment for location. C1 meets that wording through city, city-centre distance, attraction and restaurant accessibility, and city-specific geographic slopes. The observed cost of saving one coefficient is small on the measured fit, focal and residual scales. If the intended statement explicitly conditions on distance to a station, F preserves that comparison and L shows its sensitivity to the distance scale. The substantial residual differences by city and distance band persist under all three specifications.

The analysis uses the observed sample throughout. Local market conditions or offers from the same host or listing may induce dependence. Location predictors overlap. Unequal error variance, upper-tail departures and mean curvature limit the precision of ordinary OLS intervals and partial F-tests. These intervals also omit specification-search uncertainty. The data provide neither a prespecified equivalence margin nor an out-of-sample or causal assessment.

## Reproduce

From the repository root, with Python 3.12 and the packages listed below installed, run

```sh
python3 project_part2/step09_model_comparison/compare_models.py
```

The default inputs are `project_part1_final/data/processed/part1_offers.csv` and the sibling `raw/` directory. For another data layout, pass `--processed /path/to/part1_offers.csv` and, if needed, `--raw-dir /path/to/raw`. The script writes 13 CSV tables and three figures into this step’s directory. Use `--out /path/to/output` to write them elsewhere.

Execution used Python 3.12.5, NumPy 2.2.1, SciPy 1.15.1, pandas 2.2.3 and Matplotlib 3.10.9. The pinned Python QR implementation fits F and L, an economy SVD fits C1, and matched deletion refits use QR. The environment had no R runtime. A separate SVD with a different parameterization independently reproduced the three full-sample estimates, comparison metrics and the 15 deletion fits. The Step 7.2 source revision is `f449137e8ddddf8c55fb40d60ba630da2ff06d02` and the processed CSV is Git blob `7e0512660309b22577aa51ba3534902862270aa1`. [Step 9 entry point](compare_models.py) · [Pinned project source](https://github.com/SKEla4ever/STA302_Airbnb_Project/tree/f449137e8ddddf8c55fb40d60ba630da2ff06d02)

The offer data come from Kristóf Gyódi and Łukasz Nawaro (2021), *Determinants of Airbnb prices in European cities: A spatial econometrics approach (Supplementary Material)*, licensed under CC BY 4.0. The course project's processed CSV combines the source files, restricts the analysis to private rooms and entire homes/apartments, and adds the project identifiers and factor coding. [Original dataset](https://doi.org/10.5281/zenodo.4446043) · [License](https://creativecommons.org/licenses/by/4.0/)
