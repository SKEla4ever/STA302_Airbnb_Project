# Grouped residual diagnostics and matched influence checks

[Shortlist residual profiles](shortlist_profiles.pdf) shows the 67-, 124-, 130- and 139-coefficient log-price models. Page 1 compares fitted-price deciles, room/capacity groups and city/day/room groups. Pages 2–5 show centre distance, attraction, log restaurant index and metro distance within each city. Pages 6–7 show the same city grids for C1 and M139. Page 8 shows cross-day residual pairs at two zoom levels. All plots and summaries use training residuals.

| Same offers, same groups | C1 | Location + surface (124) | M130 | M139 |
|---|---:|---:|---:|---:|
| Fixed C1 fitted-decile RMS of standardized residual means | 0.07155 | 0.06512 | 0.06420 | 0.06392 |
| Largest / smallest city residual SD | 1.389 | 1.388 | 1.386 | 1.385 |
| Within-city centre-distance decile RMS, log-price units | 0.04758 | 0.02684 | 0.02681 | 0.02678 |
| 1 km cell RMS, log-price units | 0.10902 | 0.09328 | 0.09325 | 0.09319 |
| 99.9th percentile of standardized residuals | 6.303 | 6.476 | 6.455 | 6.406 |
| Maximum leverage | 0.0314 | 0.3173 | 0.3174 | 0.3175 |
| Weekday–weekend residual correlation in strict proxy pairs | 0.9534 | 0.9517 | 0.9516 | 0.9516 |

The largest improvement in the within-city location profiles occurs before fitting M130. Adding the M139 interaction makes little difference to the fitted-decile spread or extreme upper tail. Unequal spread and positive cross-day residual association remain. The room × capacity indicators in M130/M139 and city × day × room indicators in M139 force the corresponding *training* residual group means to zero, up to numerical precision.

## Definition of each comparison

- **Groups and units.** Each row is one offer. Ordinary residuals have log-price units. Internally standardized residuals are $e_i/[s\sqrt{1-h_{ii}}]$. For each grouping, the reported RMS of group means is $\sqrt{\sum_g n_g\bar e_g^2/\sum_g n_g}$. The standardized version substitutes standardized residuals before grouping. This gives each offer equal weight. A residual SD ratio divides the largest group sample SD by the smallest.
- **Fixed versus own deciles.** All candidates use the S_C1 full-sample fitted-value deciles for the fixed-bin summaries. For each model the own-decile summary uses its own fitted-value quantiles. Predictor deciles use common observed predictor values, calculated either across all offers or separately within each city. Ties at an internal percentile boundary go into the lower bin. Counts and predictor ranges are in [binned_profiles.csv](binned_profiles.csv).
- **Location and subgroups.** Cell coordinates are integer floors of the east/north offsets from the sample centroid of each city, in kilometres. The displayed maps and spatial RMS use 945 cells with at least five offers, covering 50,046 of 51,341 offers. [cell_profiles.csv](cell_profiles.csv) retains every occupied cell and its count. City SDs, ten room/capacity groups and forty city/day/room groups are in [city_profiles.csv](city_profiles.csv), [room_capacity_profiles.csv](room_capacity_profiles.csv) and [city_day_room_profiles.csv](city_day_room_profiles.csv).
- **Cross-day proxy check.** Match on exact city, source longitude and latitude, room type, capacity, bedrooms, Superhost, portfolio, cleanliness and guest satisfaction. Each retained profile occurs once on a weekday and once on a weekend. There are 18,315 pairs, covering 36,630 rows (71.35%). The procedure excludes 97 ambiguous cross-day profiles and all profiles observed on only one side. No price or residual enters matching. Pearson correlation between ordinary weekday and weekend residuals is descriptive. Shared listing or local characteristics could generate this association. The data omit identifiers for the listing and host.
- **Influence.** Cook’s distance uses all regression coefficients including the intercept. The $4/n$ value is a screening threshold. The full sample supplies the primary fit. For one sensitivity, remove the union of each shortlist model’s five largest Cook’s distances, ranking ties by analysis-row ID. This gives nine common rows. For a second sensitivity, remove the ten offers flagged by Cook’s distance in the archived M6 analysis. Each model is refitted with exactly the same omissions and its full-sample predictor coding. Full rank is checked every time. M139 uses the original offer shares for its weighted summary in every refit.

| Target | Full sample | Omit 9 shared shortlist cases | Omit 10 historical cases |
|---|---:|---:|---:|
| M130 common ratio-of-ratios, expressed as % above 1 | +0.156% | +0.032% | +0.086% |
| M139 offer-weighted log contrast, back-transformed | +0.840% | +0.681% | +0.753% |
| M139 Barcelona ratio-of-ratios, expressed as % above 1 | +16.659% | +12.959% | +14.627% |

Barcelona shows the largest city shift in these sensitivity runs. These shifts quantify dependence on small shared sets of observations. The source keys are available in [deletion_cases.csv](deletion_cases.csv), and each refit and nominal ordinary interval is in [matched_deletion_sensitivity.csv](matched_deletion_sensitivity.csv).

[diagnostic_summary.csv](diagnostic_summary.csv) covers all 11 core log-price candidates, two matched raw-metro sensitivities and two historical metro fits. Box–Cox response diagnostics have their own units and are reported in the separate Box–Cox analysis. To rebuild the tables and eight-page PDF, run `python3 project_part2/step08_reanalysis/profiles/run_profiles.py` from the project root with NumPy, SciPy, pandas and Matplotlib installed.
