# Step 8 · Optional terms in the Airbnb price model

The [revised Step 8 analysis](../step08_reanalysis/README.md) contains the current Step 9 shortlist, course diagnostic plots and joint Box–Cox sensitivity. This page records the earlier optional-term review.

**Carry two specifications into Step 9.** F is the Step 7.2 working full model, R3-I. C1 removes only distance to the nearest metro station (`metro_dist`). Keep Superhost status in both specifications because the original research question explicitly conditions on it. The complete review covers 24 formula terms and the intercept, grouped into 15 blocks. [Frozen candidate catalog](tables/candidate_catalog.csv) · [Term-by-term evidence](tables/term_review.csv)

| ID | Model | Coefficients, including intercept | Removed df | Step 9 use |
|---|---|---:|---:|---|
| F | Published R3-I with raw metro distance | 68 | 0 | Working full reference |
| C1 | F with `metro_dist` removed | 67 | 1 | Compare separately with F and with the matched log-metro model |

### The reference and research contrast

Step 8 uses the R3-I specification from PR #20 at commit `f449137e8ddddf8c55fb40d60ba630da2ff06d02`. The processed CSV matches Git blob `7e0512660309b22577aa51ba3534902862270aa1`. The model uses all 51,341 offers across ten cities, the natural log of the advertised total price for two guests staying two nights, and the original within-city coordinate centering and factor references. [Pinned R3-I entry point](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/f449137e8ddddf8c55fb40d60ba630da2ff06d02/project_part2/step07_2_constrained_selection/r3i/model.R) · [Reference checks](tables/reference_check.csv)

| R3-I measure | Reproduced value |
|---|---:|
| Design rank / residual df | 68 / 51,273 |
| SSE / residual SE | 5,502.545764 / 0.327595 |
| Adjusted R² | 0.697717 |
| AIC / BIC | 31,178.68 / 31,789.07 |
| Focal log interaction / ordinary SE | 0.002018 / 0.006630 |
| Ratio of ratios / ordinary 95% CI | 1.002020 / [0.989084, 1.015125] |

At fixed city and adjustment values, the weekend-to-weekday ratio of conditional geometric-mean prices is estimated to be **0.202% higher** for entire homes than for private rooms (ordinary 95% CI **−1.092% to +1.513%**). The interval allows differences in either direction. The pairwise city interactions allow city-specific day and room contrasts while the focal ratio of ratios is common across cities.

### Why metro distance advances to Step 9

The full model's raw metro slope is −0.001043 log-price units per km (ordinary SE 0.002611). City-centre distance, attraction access, log restaurant access and city-specific coordinate slopes would all remain in C1. The correlation of metro and city-centre distance is 0.557 across offers and ranges from 0.084 in Athens to 0.830 in Budapest. The other location measures capture some of the same variation, to different degrees by city. [Location overlap](tables/metro_location_overlap.csv)

The mean residual in F is close to zero in the two nearest pooled distance bands. Within cities, the directions differ. Positive values below mean that the observed log price exceeded the fitted log price on average. The fixed distance bands give the near-station comparison the same physical meaning across cities.

| Distance to nearest station | All cities, mean residual (offers) | Athens | Budapest |
|---|---:|---:|---:|
| Under 100 m | −0.0029 (2,072) | +0.0581 (161) | −0.0382 (195) |
| 1 to under 2 km | +0.0134 (6,062) | −0.0685 (352) | +0.1718 (156) |

The 100 to under 250 m pooled band has mean residual +0.0021 across 10,855 offers. Small cells limit comparisons at the extremes. These descriptions of the fitted full model leave the loss from deletion to be measured in Step 9. [All six bands in all ten cities](tables/metro_residual_profiles.csv) · [City residual profiles](figures/metro_residual_profiles.pdf)

The archived R3-I-L sensitivity fit replaces raw distance with `log(metro_dist)`. It uses the same 51,341 offers and 68 coefficients. Its AIC is lower by 1.382 and its focal estimate is +0.2047%, an increase of 0.0027 percentage points from F. This fit keeps a possible nonlinear near-station association available when C1 is evaluated. [Matched log-metro sensitivity](../step07_2_constrained_selection/tables/log_metro_sensitivity.csv)

### Why Superhost status stays

The Part 1 proposal names Superhost status as an adjustment alongside guest ratings, host portfolio size and location. Dropping the badge would change which host characteristics are held fixed. The full-model coefficient of +0.001702 (ordinary SE 0.003619) describes the badge's conditional price association. It does not establish that the other host variables encode it. [Original proposal, page 1](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/f449137e8ddddf8c55fb40d60ba630da2ff06d02/project_part1_final/STA302_Group199_Part1_Proposal.pdf)

Superhosts account for 13,191 of 51,341 offers (25.69%). All 40 city × day × room groups contain both statuses. Prevalence ranges from 10.22% to 44.46%. Superhost offers have higher mean cleanliness (9.83 vs 9.24) and overall satisfaction (96.90 vs 91.18). Yet 91.20% of offers have an exact combination of the two ratings and portfolio category observed under both statuses. These covariates describe related, distinguishable characteristics. The Superhost-only deletion (C2) and joint metro/Superhost deletion (C3) are excluded from the frozen catalog. [Subgroup prevalence](tables/superhost_prevalence.csv) · [Ratings and portfolio overlap](tables/superhost_overlap.csv)

### Remaining terms and Step 9 comparisons

Retain the focal interaction, city-specific day and room effects, and their parents. The published comparison with R3 shows that removing the room-specific capacity slope increases AIC by 93.79 and worsens room-by-capacity residual RMS from 0.0331 to 0.0530. Preserve bedrooms and host portfolio as complete factors, and retain the linear parents of the cleanliness, satisfaction and attraction quadratics. Log restaurant access and linear attraction have VIFs of approximately 18.35 and 11.3. Earlier spatial diagnostics support keeping the city-specific coordinate slopes. Pooling those slopes (18 df) or removing the entire coordinate block (20 df) is deferred. [Block review and underlying evidence](tables/term_review.csv)

1. Fit C1 on the same ordered rows. Compare C1 against F and against R3-I-L in **two separate, one-df nested comparisons**. The raw- and log-metro models are nonnested with each other. For them, retain the information criteria and residual comparisons.
2. Record rank, SSE, residual SE, adjusted R², AIC, BIC, ordinary partial F-test and partial R² for each applicable pair. For reduced model R and its matched full model M, partial R² is `(SSE_R - SSE_M) / SSE_R`.
3. Report the focal log coefficient, ordinary SE and CI, and the ratio of ratios on the price scale. Give its signed percentage-point change from F as `100 * (exp(beta_C1) - exp(beta_F))`, along with the absolute magnitude. The near-zero reference coefficient makes relative changes in the coefficient hard to interpret.
4. Recheck the six metro bands, including the near-station and city-specific cells above. Compare omitted-predictor residuals, fitted-value curvature and spread, Q–Q tails, spatial residuals and sensitivity to influential offers. Weigh the loss of a distinct transit-access measure when deciding whether C1 is acceptable.

Unequal residual spread, a heavy upper tail, remaining mean curvature, overlap among location predictors and possible dependence among offers remain. Ordinary intervals and partial F-tests rely on the fitted OLS error assumptions and omit model-search uncertainty. All comparisons here use in-sample evidence. F remains available for final selection if C1 compromises adjustment or diagnostics.

### Reproduction

The archived analysis used the pinned Step 7.2 Python QR fit and passed 43 reference checks. A separate SVD calculation reproduced the 15 published fit and focal measures and the 184 rows in the four targeted diagnostic tables. The PDF displays the mean residuals and counts in the metro table. The local environment had no working R runtime, so execution of the base R entry point remains unverified.

From the pinned repository root with the Step 8 directory added, reproduce the tables using the same Python packages as Step 7.2. The calculation uses the processed CSV and the twenty corresponding raw city/day files to check offer identities. It fits F and verifies that the C1 design equals F with exactly one column removed.

```sh
python3 project_part2/step08_optional_terms/review_optional_terms.py
```

The base R entry point sources the original R3-I helper. It checks the full fit, generates the metro and Superhost tables and figure, and verifies the term review and the frozen C1 design. It fits only F.

```sh
Rscript project_part2/step08_optional_terms/review_optional_terms.R
```

For another data layout, pass the processed CSV as `--processed /path/to/part1_offers.csv` to the Python script or as the first positional argument to the R script. Python also accepts `--raw-dir /path/to/raw` and `--out /path/to/tables`. R accepts an optional second argument for the output tables directory.
