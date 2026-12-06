# STA302 Step 8 — Airbnb price models and assumption diagnostics

Allowing the effects of location to vary by city produced the largest improvement in the residual mean structure. The RMS of mean residuals across within-city distance groups fell from 0.0476 log-price units in C1 to 0.0268 in M130. Allowing the weekend-by-room interaction to vary as well revealed opposing estimates in Amsterdam and Barcelona. Unequal residual variance, a heavy upper tail and strong residual association between matched weekday and weekend offers remain. Applying Box–Cox transformations to both price and predictors reduced the upper tail but increased differences in residual spread across cities and fitted-price groups.

**Carry C1, the 124-coefficient location model, M130 and M139 into Step 9.** Keep the 131- and 140-coefficient raw-metro models as matched sensitivities. The log-price models answer the question about adjusted weekend-to-weekday price ratios directly. The joint Box–Cox experiment also assesses sensitivity to the response scale. [Diagnostic atlas](diagnostics/Step08_Diagnostic_Atlas.pdf) · [Shortlist residual profiles](profiles/shortlist_profiles.pdf) · [Box–Cox diagnostics](boxcox/figures/boxcox_diagnostics.png)

## Data and research target

The sample contains 51,341 eligible offers in ten cities, drawn from 20 city/day files. Price is the advertised total EUR amount for two guests staying two nights. Each fit preserves the same ordered analysis rows and source file/row keys. The analysis checks the processed CSV against its pinned Git blob, aligns eligible offers to the raw source files, verifies factor levels and transformation domains, and checks design rank and residual degrees of freedom. [Reference checks](tables/reference_checks.csv)

Part 1 asked how the adjusted weekend–weekday price difference in EUR varies between entire homes and private rooms. The log response adopted before this step gives the contrast a multiplicative interpretation. Within a city, compare the weekend/weekday ratio of conditional geometric-mean prices for entire homes with that ratio for private rooms. Inference applies to the sampled offers. The data lack verified listing IDs and repeated samples across many independent weekends in each city.

This analysis refitted 11 core models, two raw-metro sensitivities and the historical raw- and log-metro models F and L. Most core specifications had already appeared in the assumption experiments following the earlier Step 9. The revised Step 8 organizes that exploratory evidence, adds the matched M139 + raw-metro fit, and runs the complete diagnostic and transformation comparisons.

## Model construction

C1 includes all city/day/room main effects and pairwise interactions, linear capacity by room type, a bedroom factor, linear and quadratic cleanliness and satisfaction terms, Superhost status, host portfolio, centre distance, linear and quadratic attraction terms, log restaurant index and city-specific linear coordinates. Coefficient counts include the intercept. For a model with $k$ coefficients, residual degrees of freedom are $n-k$, RSE is $\sqrt{\mathrm{SSE}/(n-k)}$, and Gaussian AIC and BIC use $k+1$ estimated parameters including the error variance.

| Model | Change | Coefficients | Adjusted R² | RSE | AIC | BIC |
|---|---|---:|---:|---:|---:|---:|
| C1 | Historical baseline | 67 | .697721 | .327592 | 31,176.84 | 31,778.38 |
| 124 | C1 + city-specific location slopes and coordinate curvature | 124 | .707838 | .322064 | 29,486.11 | 30,591.89 |
| M130 | 124 + categorical capacity by room type | 130 | .708171 | .321880 | 29,433.54 | 30,592.39 |
| M139 | M130 + city × day × room | 139 | .708347 | .321783 | 29,411.57 | 30,650.04 |
| 131 | M130 + raw metro distance | 131 | .708318 | .321799 | 29,408.57 | **30,576.28** |
| 140 | M139 + raw metro distance | 140 | .708495 | .321702 | **29,386.51** | 30,633.83 |

- **Location.** Adding nine city slope deviations for centre distance, attraction or log restaurant access separately accounts for 1.01%, 1.40% or 1.69% of C1's residual SSE. Adding all three blocks accounts for 2.21%. The joint slopes still explain 1.69% of residual SSE after fitting coordinate curvature. After fitting the slopes, adding $u^2$, $uv$ and $v^2$ by city accounts for 1.27%. The east/north coordinates $u,v$ are centred within city and measured in approximate kilometres.
- **Capacity.** Replacing the two room-specific linear slopes in model 124 with five capacity levels per room type adds six degrees of freedom. The ordinary partial F statistic is 10.742 and partial R² is 0.126%. AIC falls by 52.57 and BIC increases by only 0.51. The 124-coefficient model remains a competitive simpler option.
- **Metro.** Adding raw metro distance gives a partial F statistic of 0.160 in C1, 26.90 in M130 and 26.99 in M139. In each enhanced model it accounts for about 0.053% of the remaining SSE and improves both information criteria. The common and offer-weighted contrast estimates change to +0.150% and +0.837%. In six fixed distance bands, including under 100 m, the pooled mean residual changes sign several times and patterns vary by city. The review therefore deferred enhanced log-metro variants.

For each nested pair, partial R² is the decrease in SSE divided by the reduced model's SSE. The comparison map records 16 nested comparisons verified on the same ordered design columns, plus three nonnested comparisons. Historical F and L use different metro functions. Historical F also contains a metro term absent from M130 and M139. [Exact formulas and provenance](tables/candidate_catalog.csv) · [Term decisions](tables/term_review.csv) · [Comparison map](tables/comparison_plan.csv) · [Nested tests](tables/nested_comparisons.csv) · [Metro-distance profiles](tables/metro_band_profiles.csv)

## Weekend-by-room contrast

Let $\theta$ be the weekend–weekday difference in expected log price for entire homes minus the corresponding difference for private rooms, at fixed city and adjustment values. The table reports $100(\exp(\theta)-1)$. For Barcelona, the adjusted weekend/weekday geometric-mean price ratio for entire homes is estimated to be 16.66% higher than the corresponding ratio for private rooms. Estimating the weekend premium for either room type alone requires a different contrast.

| Target | Estimate | Ordinary pointwise 95% CI |
|---|---:|---:|
| M130, common contrast | +0.156% | [−1.115%, +1.443%] |
| M139, fixed offer-share-weighted average of city log contrasts, exponentiated | +0.840% | [−0.553%, +2.252%] |
| M139, Amsterdam | −6.877% | [−11.972%, −1.488%] |
| M139, Barcelona | +16.659% | [+9.488%, +24.300%] |

The M130–M139 comparison tests equality of all ten city contrasts. The ordinary partial $F(9,51202)=4.431$ gives $p=8.04\times10^{-6}$ and partial R² of 0.0778%. AIC falls by 21.97 while BIC rises by 57.65. City contrasts can differ even when the interval for their weighted average includes zero. Ordinary intervals are pointwise and conditional on the chosen model. Dependence, unequal variance and prior model exploration limit their interpretation. [All ten city estimates, SEs, intervals and counts](tables/focal_contrasts.csv)

![City-specific weekend-by-room contrasts and ordinary pointwise intervals](figures/city_contrasts.png)

## Assumption diagnostics

The table uses in-sample residuals. The fitted-value bins are fixed across log-price models using C1's fitted-value deciles. Write $e_i$ for the ordinary residual in log-price units and $r_i=e_i/[s\sqrt{1-h_{ii}}]$ for its internally standardized value. The RMS of group means is $\sqrt{\sum_g n_g\bar e_g^2/\sum_g n_g}$, using $r_i$ in place of $e_i$ where indicated. Each SD ratio divides the largest group sample SD by the smallest. The separate Box–Cox comparison below fixes bins within each branch using that branch’s log-price baseline.

| In-sample diagnostic | C1 | M130 | M139 |
|---|---:|---:|---:|
| Fixed fitted-decile RMS of mean standardized residuals | .07155 | .06420 | .06392 |
| Within-city distance-decile RMS of mean residuals, log-price units | .04758 | .02681 | .02678 |
| 1 km cell RMS of mean residuals, log-price units | .10902 | .09325 | .09319 |
| Fixed fitted-decile residual SD ratio | 1.196 | 1.201 | 1.200 |
| City residual SD ratio | 1.389 | 1.386 | 1.385 |
| Standardized residual 99.9th percentile | 6.30 | 6.45 | 6.41 |
| Maximum leverage | .0314 | .3174 | .3175 |
| Weekday–weekend proxy-pair residual correlation | .953 | .952 | .952 |

**Linearity and additional conditions.** Read observed response versus fitted values, directional quantitative-predictor pairs, residuals versus fitted values, and residuals versus individual predictors together. A fitted-level mean pattern remains after the improvements in M139. The observed–fitted plot can reveal departures along the fitted index; it cannot verify the full single-index condition from training data. The course's conditional predictor-mean condition affects how confidently a residual pattern can be attributed to one predictor. Location predictors may have curved relationships, and the attraction quadratic is a deterministic function of attraction itself. Unbiased OLS estimation separately requires the conditional mean specification, including $E[\varepsilon\mid X]=0$.

**Constant variance and Normality.** City and fitted-group spread differences persist after location adjustment. In M139, 226 observations have absolute standardized residuals above 4 and the largest standardized residual is 15.32. The Q–Q plot and histogram reveal a heavy upper tail. The Normal 99.9th percentile is approximately 3.09.

**Independence.** There are 18,315 proxy pairs with exactly one weekday and one weekend offer sharing city, coordinates, room type, capacity, bedrooms, host status, portfolio and both ratings. Their residual correlation is 0.952 in M139. The check excludes 97 ambiguous cross-day keys. Shared property or local characteristics could generate this association; the matching variables cannot establish listing identity. The spatial comparison uses 945 grid cells containing at least five offers. Source row order describes extraction order and has no known equally spaced temporal interpretation.

**Influence and multicollinearity.** No M139 observations exceed the course Cook's D cutoff, while 2,443 exceed the DFFITS cutoff. The highest leverage occurs in outer Budapest and the largest Cook's D occurs in Barcelona. Removing the union of the top five Cook's D observations from each shortlist model gives nine common cases. M130's common estimate shifts from +0.156% to +0.032%, M139's weighted estimate from +0.840% to +0.681%, and the Barcelona estimate from +16.659% to +12.959%. All nine remain in the primary fits. The maximum individual-column VIF in M139 is about 4,603 for the Paris indicator. Its magnitude depends on the treatment coding, interactions and polynomial basis. M130's common interaction column has VIF 4.61. In M139, the corresponding coefficient refers to Amsterdam. Contrast SEs and the matched deletion results directly describe stability for the research targets.

The complete room × capacity block forces the ten within-cell training mean residuals to zero in M130 and M139. The complete city × day × room block does the same across 40 cells in M139. These properties follow from the OLS normal equations. [Grouped diagnostics and counts](profiles/diagnostic_summary.csv) · [Matched case deletion](profiles/matched_deletion_sensitivity.csv) · [Course influence cutoffs and flags](influence/README.md)

## Box–Cox sensitivity for both predictors and response

On the same offers and enhanced model structure, compare the log baseline, response-only, predictor-only and joint transformations. For positive scaled input $t$, use $B_\lambda(t)=(t^\lambda-1)/\lambda$, with $B_0(t)=\log t$. Price is scaled by €200. The five transformed predictors are centre distance, attraction index, restaurant index, cleanliness and satisfaction. Rebuild each affected quadratic and city interaction from the transformed predictor. Categorical terms retain their levels. The signed city-centred coordinates retain their geographic units and quadratic surface.

The conditional regression profile likelihood refits OLS at each set of candidate powers and incorporates the response Jacobian. The powers estimated under M130 are also used for M139, making their interaction structures comparable on the same scale. For the table below the fitted deciles come from the reference M130, and SD ratios use within-group standardized residuals.

| M130 diagnostic | Baseline | Response only | Predictors only | Joint |
|---|---:|---:|---:|---:|
| Fixed-decile RMS of mean standardized residuals | .0644 | .0243 | .0657 | .0249 |
| Standardized residual 99.9th percentile | 6.455 | 5.144 | 6.301 | 5.134 |
| Count with absolute standardized residual > 4 | 226 | 179 | 219 | 174 |
| Fixed fitted-decile SD ratio | 1.226 | 1.500 | 1.228 | 1.497 |
| City SD ratio | 1.385 | 1.619 | 1.390 | 1.615 |
| Maximum leverage | .317 | .317 | .251 | .254 |

The joint powers over the primary search range [−2, 2] are **−0.312 for price, 0.535 for distance, 0.633 for attraction, −0.033 for restaurant access, and +2 for both ratings**. Both rating powers reach the upper bound. Extending the upper bound for ratings to +8 and re-estimating all six powers gives 1.36 for cleanliness and 5.37 for satisfaction. The price power remains −0.3124, the M130 upper 99.9th percentile is 5.07 and the fitted-decile SD ratio is 1.488. The rating powers are more sensitive to the search range than the price power. [Powers](boxcox/tables/powers.csv) · [Rating boundary check](boxcox/tables/rating_boundary.csv)

Most of the improvement in upper-tail behaviour and fitted-level mean structure comes from transforming price. Transforming predictors also reduces maximum leverage. The city spread ratio worsens and the M130 proxy-pair correlation remains high at 0.957. M139 shows the same trade-off. At the fixed joint powers, the M130–M139 interaction comparison gives ordinary $F(9,51202)=2.843$ and conditional $p=.00239$. This test concerns the transformed-price interaction. The M130 joint interaction is −0.00216 transformed-price units (ordinary fixed-power 95% CI [−0.01380, +0.00949]). At a nonzero response power, exponentiating this difference of differences does not give a percentage contrast. Raw SSE, RSE and adjusted R² also depend on the response scale. [Diagnostics by fit](boxcox/tables/diagnostics.csv) · [Transformed contrasts](boxcox/tables/contrasts.csv) · [Fixed-power comparisons](boxcox/tables/heterogeneity_fixed_powers.csv)

For a held-out check, all offers with the same city and exact coordinates stay on one side of the split. There are 40,952 training and 10,389 held-out offers. Powers and coefficients are estimated only on the training rows. Using the inverse-transformed fitted centre, the mean absolute log-price error falls from 0.23622 to 0.23169 in M130 and from 0.23602 to 0.23153 in M139. This evaluates prediction within the sampled cities. Nearby coordinates can still be dependent, and the inverse-transformed centre does not estimate the arithmetic mean price in EUR. [Full Box–Cox methods](boxcox/README.md) · [Grouped holdout](boxcox/tables/holdout_grouped_coordinates.csv)

## Diagnostic figure guide

The bookmarked atlas has 90 pages for 21 distinct fits, including all 15 log-price models and three additional transformation cases for each enhanced branch. Each four-page model section covers overall diagnostics, numeric predictors, categorical predictors and influence, in that order. Axes are comparable within the same response specification. For different response scales use standardized diagnostics and common-scale holdout error. [Diagnostic atlas](diagnostics/Step08_Diagnostic_Atlas.pdf) · [Page index](diagnostics/plot_index.csv) · [Eight-page shortlist profiles](profiles/shortlist_profiles.pdf)

| Question | Where to look |
|---|---|
| How do the four shortlist models fit? | Atlas [C1, pp. 2–5](diagnostics/Step08_Diagnostic_Atlas.pdf#page=2), [124, pp. 6–9](diagnostics/Step08_Diagnostic_Atlas.pdf#page=6), [M130, pp. 10–13](diagnostics/Step08_Diagnostic_Atlas.pdf#page=10) and [M139, pp. 14–17](diagnostics/Step08_Diagnostic_Atlas.pdf#page=14). |
| How do both transformations change the residuals? | Compare the overall panels above with [joint M130, pp. 18–21](diagnostics/Step08_Diagnostic_Atlas.pdf#page=18) and [joint M139, pp. 22–25](diagnostics/Step08_Diagnostic_Atlas.pdf#page=22). Inspect Q–Q, histogram, Scale–Location and paired residual plots. |
| What changes when raw metro is included? | Compare [131, pp. 26–29](diagnostics/Step08_Diagnostic_Atlas.pdf#page=26) with M130, and [140, pp. 30–33](diagnostics/Step08_Diagnostic_Atlas.pdf#page=30) with M139. |
| How are the additional conditions assessed? | The first page of each section shows observed response versus fitted. [Atlas pp. 87–90](diagnostics/Step08_Diagnostic_Atlas.pdf#page=87) show directional predictor pairs. Read conditional means in both directions, including the distance/access curves. |
| Is there evidence of dependence? | Use the paired plot on each model's first page, [archive order on p. 86](diagnostics/Step08_Diagnostic_Atlas.pdf#page=86), and [spatial/pair plots on profile pp. 6–8](profiles/shortlist_profiles.pdf#page=6). |
| Where did the location and capacity adjustment help? | [Profile pp. 1–5](profiles/shortlist_profiles.pdf#page=1) use common bins and counts for fitted-price, room/capacity, city/day/room and within-city predictor groups. |
| Which offers are influential? | The fourth page of each model section covers leverage, absolute standardized residuals, Cook's distance, DFFITS, maximum absolute DFBETAS and residual versus leverage. [Extreme cases with source identifiers](influence/tables/catalog_extreme_cases.csv) · [Contrast-specific influence](influence/tables/catalog_contrast_influence.csv) |

## Step 9 handoff

1. Decide whether the primary estimand is common across the cities or an offer-share-weighted summary of city-specific contrasts. For the latter, report the ten city estimates and their uncertainty alongside the weighted summary.
2. Use C1 → 124 → M130 to assess location and capacity adjustment. Use M130 → M139 to assess city heterogeneity on a matched design. Review whether controlling for transit access justifies taking 131 or 140 forward.
3. Account for unequal variance, heavy tails, uncertain listing identity and residual dependence when interpreting nominal CIs and partial F-tests. The choice of final model should reflect the research target, interpretability and diagnostics.
4. The planned refits, matched raw-metro check and joint power experiment are complete. Enhanced log-metro variants and further reductions that re-pool individual location slopes remain deferred pending a substantive or diagnostic reason to reopen them.

## Reproduction and sources

Run these commands from the repository root with Python 3. Install NumPy, pandas, SciPy, Matplotlib and pypdf from the step's dependency file.

```sh
python3 -m pip install -r project_part2/step08_reanalysis/requirements.txt
python3 project_part2/step08_reanalysis/reproduce.py
```

The loader uses `project_part1_final/data/processed/part1_offers.csv` and its sibling `project_part1_final/data/raw/` directory with all 20 original CSV files. It verifies the processed Git blob `7e0512660309b22577aa51ba3534902862270aa1` and the mapping back to raw source rows. The analysis imports the established coding and raw-data verification from `project_part2/step07_1_manual_combinations/models.py`. For an equivalent checkout layout, `STEP8_PROCESSED` and `STEP8_RAW_DIR` can point to those same canonical inputs. The reproduction script rebuilds model tables, profile and influence checks, the Box–Cox experiment, the diagnostic atlas and the city contrast figure.

The raw CSV files are from Gyódi and Nawaro's supplementary dataset, distributed under CC BY 4.0. The processed data retain the two study room types and add the project's factor coding, source identifiers and analysis order. [Dataset and citation](https://doi.org/10.5281/zenodo.4446043) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

Course references use PDF page numbers. Module 3, pp. 24–47, covers observed versus fitted plots, residual diagnostics, Normality and the two additional conditions. Module 4, p. 29, considers transforming predictors and the response together. Module 8, pp. 46–47, covers problematic observations. The Part 2 handout, pp. 2 and 9, describes the required diagnostics and analysis sequence.
