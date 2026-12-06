# Box–Cox sensitivity for the enhanced models

On the 51,341 offers, transforming price and five quantitative predictors improved the upper Normal Q–Q tail and the held-out price predictions slightly. It **increased** the variation in residual spread across fitted-price bins and across cities. The nonzero response power also changes the research contrast. Carry the joint fit as a sensitivity alongside the log-price models.

## Matched design

For a positive input with fixed reference value $c$, use $g_a(x/c)=((x/c)^a-1)/a$ for $a\ne0$, or $\log(x/c)$ for $a=0$. The six reference values are €200, 2 km, 13 attraction points, 15 restaurant points, cleanliness 9 and satisfaction 93. These constants make transformed inputs numerically manageable. An intercept and the retained lower-order terms absorb the affine reparameterizations at the reference powers.

Four cases on each of M130 and M139 retain the same observations, categorical terms, room × capacity adjustment and city-specific coordinate surfaces. All five transformed predictors are positive in these data. Capacity and bedrooms enter as factors. The city-centered signed coordinates and their polynomial terms retain their geographic interpretation. Metro is absent from these matched M130/M139 fits.

| Case | Price | Distance | Attraction | Restaurant | Cleanliness | Satisfaction |
|---|---:|---:|---:|---:|---:|---:|
| Reference | 0 | 1 | 1 | 0 | 1 | 1 |
| Response only | −0.3121 | 1 | 1 | 0 | 1 | 1 |
| Predictors only | 0 | 0.4944 | 0.6942 | −0.0269 | 2.0000 | 2.0000 |
| Joint | −0.3124 | 0.5350 | 0.6334 | −0.0333 | 2.0000 | 2.0000 |

Distance, attraction and restaurant retain city-specific slopes with one common power per underlying variable. The common attraction quadratic and both rating quadratics are formed **after** transforming the corresponding predictor. A power of 2 for a rating with both linear and quadratic terms allows terms up to degree four on its original scale.

Powers were estimated **conditional on the M130 regression**. Each objective evaluation refits the ordinary least-squares coefficients. M139 then uses the same powers so the two research structures retain a matched basis. Selection is exploratory. Ordinary intervals condition on the reported powers and working error assumptions.

With response power $a$, compare the concentrated Gaussian working log likelihood on the original EUR scale. The per-observation objective minimized, up to the additive Gaussian constant, was

$$
\tfrac12\log(\mathrm{SSE}_a/n)
- (a-1)\overline{\log(P/200)} + \log(200).
$$

The last two terms account for the response Jacobian. Conditional regression treats the predictors as given, so predictor powers add no density Jacobian. This is the classical Box–Cox working criterion. It does not normalize a truncated Gaussian at the finite transformed-scale boundary for nonzero powers. Comparing plain transformed-response SSE, RSE or likelihood across different response scales would change units. Reproduction checks include a QR refit of the final design and convergence information for the bounded optimization.

## Diagnostic and holdout results

The deciles below are fixed within each branch using the reference log fit. Residuals use the internally standardized $e_i/[s\sqrt{1-h_{ii}}]$ definition. RMS is the count-weighted root mean squared group mean. The SD ratio divides the largest group SD by the smallest.

| M130 diagnostic | Reference | Response only | Predictors only | Joint |
|---|---:|---:|---:|---:|
| Fixed-decile mean RMS | 0.0644 | 0.0243 | 0.0657 | 0.0249 |
| Fixed-decile SD ratio | 1.226 | 1.500 | 1.228 | 1.497 |
| City SD ratio | 1.385 | 1.619 | 1.390 | 1.615 |
| Standardized 0.1% quantile | −2.821 | −3.270 | −2.834 | −3.295 |
| Standardized 99.9% quantile | 6.455 | 5.144 | 6.301 | 5.134 |
| Count of absolute standardized residuals above 4 | 226 | 179 | 219 | 174 |

The response transformation accounts for most of the upper-tail improvement. The lower tail extends further in the negative direction and the upper 99.9% quantile remains far beyond the normal reference of 3.09. The fitted-decile SD ratio grows from 1.230 to 1.497 in M139 and its city SD ratio grows from 1.384 to 1.618. These changes provide evidence against treating the transformation as a repair for all assumptions.

[Matched residual profiles and Normal Q–Q curves](figures/boxcox_diagnostics.png) · [Conditional price-power profiles](figures/boxcox_response_profile.png) · [All numeric diagnostics](tables/diagnostics.csv)

Two exploratory 80/20 splits assess prediction on a common log-price scale. In each split, powers and coefficients were learned from training responses only. The predicted log price is the log of the inverse-transformed fitted center, $\log(200)+\log(1+a\hat\mu)/a$, with limit $\log(200)+\hat\mu$ at zero. Under a symmetric transformed error this targets a median when the inverse exists. It does not apply a retransformation correction for an arithmetic mean. All predictions had valid inverses.

| Holdout design | Held-out offers | M130 reference | M130 joint | M139 reference | M139 joint |
|---|---:|---:|---:|---:|---:|
| Random within the 40 city × day × room groups | 10,270 | 0.23578 | 0.23232 | 0.23567 | 0.23222 |
| Random exact-coordinate keys within city, all offers at a key kept together | 10,389 | 0.23622 | 0.23169 | 0.23602 | 0.23153 |

Entries are mean absolute log-price errors. The first split has 6,568 held-out offers at coordinates also present in training. The second has zero exact city/coordinate overlaps and returns a training response power of −0.3020. It still samples the same cities and may include nearby offers or listings with slightly different recorded coordinates. The lack of verified listing IDs limits interpretation of both splits. These are descriptive internal checks, separate from the formal Step 8 comparison.

[Matched four-case holdout](tables/holdout.csv) · [Coordinate-grouped holdout](tables/holdout_grouped_coordinates.csv) · [Overlap counts](tables/holdout_overlap.csv)

## Rating bounds and the focal contrast

The primary search interval was [−2, 2] for each estimated power. Both ratings reached +2. Widening only their upper bounds to +8 while re-estimating all six powers gives interior estimates of 1.36 for cleanliness and 5.37 for satisfaction. Price remains −0.3124, the fixed-decile SD ratio changes from 1.497 to 1.488 and the upper 99.9% residual quantile changes from 5.134 to 5.071. The rating powers are sensitive to the chosen bounds. The diagnostic conclusion persists. [Bound check](tables/rating_boundary.csv)

For M130 with log response, the weekend × room contrast is +0.156% in the reference model and +0.190% with just the predictor powers fitted. With the joint nonzero response power, the M130 interaction is a difference of two weekend-minus-weekday differences in **expected transformed price**. Its estimate is −0.00216 with ordinary fixed-power 95% CI [−0.01380, 0.00949] in units of $g_{-0.31236}(P/200)$. M139 gives a corresponding offer-weighted contrast of +0.00355 [−0.00913, 0.01623]. Exponentiating these two transformed contrasts would not recover geometric price ratios. A price-scale contrast would require specifying covariate values, the price summary and the four room/day predictions. [All city, common and weighted contrasts](tables/contrasts.csv)

With the six powers fixed identically in both branches, the joint sensitivity gives an ordinary partial F(9, 51202) of 2.843 (p = 0.00239, partial R² = 0.00050) for city heterogeneity on its transformed scale. The log reference gives 4.431 (p = 0.00000804). These are separate within-case comparisons. [Matched heterogeneity comparisons](tables/heterogeneity_fixed_powers.csv)

## Reproduction

From the project root, using Python with NumPy, pandas, SciPy and Matplotlib, run

```sh
python3 project_part2/step08_reanalysis/boxcox/boxcox_sensitivity.py
python3 project_part2/step08_reanalysis/boxcox/check_sensitivity.py
python3 project_part2/step08_reanalysis/boxcox/plot_boxcox.py
```

The scripts use the same pinned data and Step 8 design helper as the formal catalog. The first command writes full-data and training-only powers, optimizer records, common-scale score summaries and conditional contrasts. The second checks the rating bounds and repeated coordinates. The third draws the diagnostic comparison and the conditional price-power profiles.
