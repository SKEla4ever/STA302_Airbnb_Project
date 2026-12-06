# Influence and multicollinearity

The screen uses all 51,341 offers for each fit. It covers the 15 log-response catalog fits and the four Box–Cox specifications on each of the M130 and M139 branches. The full-sample powers, design basis, city weights and centering constants are held fixed when calculating single-case influence. Box–Cox results therefore describe the fitted OLS step conditional on those powers. The effect of re-estimating the powers appears in the separate transformation experiment.

## Course screens

Here \(k\) includes the intercept. For this sample, Module 8, PDF pp. 46–47, flags leverage \(h_{ii}>2k/n\), absolute internally standardized residual \(|r_i|>4\), Cook’s distance \(D_i>F^{-1}_{k,n-k}(0.5)\), \(|\mathrm{DFFITS}_i|>2\sqrt{k/n}\), and \(|\mathrm{DFBETAS}_{ji}|>2/\sqrt{n}\). Cook’s distance averages influence across the fitted coefficient space. DFFITS measures change in a case’s own fitted value. DFBETAS measures change in an individual coefficient in deleted-sigma standard error units. All coefficients, including the intercept, are screened for every observation. The focal-contrast extension applies the same standardization to a fixed linear combination of coefficients. Screening prompts investigation of observations on the full data.

| Fit | Max leverage | Number with abs. standardized residual > 4 | Max abs. standardized residual | Max Cook’s D | Number flagged by DFFITS | Max absolute DFBETAS, any coefficient |
|---|---:|---:|---:|---:|---:|---:|
| C1 | .0314 | 204 | 15.19 | .00889 | 2,487 | .643 |
| M130 | .3174 | 226 | 15.31 | .01863 | 2,421 | 1.191 |
| M139 | .3175 | 226 | 15.32 | .01688 | 2,443 | 1.172 |
| M130, joint Box–Cox | .2539 | 174 | 9.73 | .01224 | 2,652 | 1.012 |
| M139, joint Box–Cox | .2541 | 175 | 9.74 | .01121 | 2,687 | 1.001 |

No case exceeds the course Cook cutoff in these five fits. DFFITS and DFBETAS identify sensitivity of particular fitted values and coefficients. The largest DFFITS and any-coefficient DFBETAS in both principal fits occur at source index 883 in the Barcelona weekend file, chiefly affecting the local east–west quadratic. Budapest weekday index 1942 has the highest leverage. Athens weekday index 1510 has the largest standardized residual. The joint transformation leaves those three case identities unchanged.

The largest absolute DFBETAS for the M130 common interaction is .115 (Vienna weekday index 210). In M139 the Barcelona-specific contrast reaches .510 (Barcelona weekend index 898), while the maxima for equal-city and offer-weighted contrasts are .203 and .127. For joint Box–Cox, the corresponding values are .076, .328, .130 and .134 on that model’s transformed-response scale. The absolute DFBETAS screening threshold is .00883 at this sample size. Across 139 coefficients, 25,069 offers cross it for at least one coefficient in log M139. A flag describes a single-deletion sensitivity and does not establish a recording error.

## VIF and coding

Each coefficient table includes the ordinary column VIF from the full design, \(1/(1-R_j^2)\), for every nonconstant column. The numerical 0/1 columns therefore have coding-specific VIFs. Use the models’ joint block comparisons when interpreting a multilevel factor, interactions, or polynomial adjustments. Under the exported catalog coding, the largest M130/M139 VIFs are 4,598/4,603 for the Paris indicator. The weekend × room column has VIF 4.61 in M130 (common contrast) and 89.54 in M139 (Amsterdam-specific contrast). These columns express different quantities in their respective designs.

The Box–Cox reference uses centered predictors and dimensionless scales. This equivalent baseline changes the largest M130 column VIF to 2,750 even with the same fitted values and leverage. Comparisons within the Box–Cox experiment should use its own reference. With joint powers, the largest M130 column VIF is 1,288 for transformed restaurant accessibility. Substantial design overlap remains. Changes in coding alone provide no new information about residual assumptions or the precision of a fixed focal contrast.

## Output and reproducibility

Each suite has four CSVs under [tables](tables/). The screen summary gives all cutoffs, counts and maxima. The coefficient screen has each column’s VIF, maximum absolute DFBETAS, source key, and flag count. The contrast influence table identifies the maximal case for each research contrast. The extreme cases table gives the record attaining each global maximum. Analysis row IDs are one-based and original source indices are zero-based. On the Box–Cox branch, the coefficient key identifies the matching design slot and the design column field gives its transformation.

Run `python3 influence/run_influence.py` from the revised Step 8 directory after generating the Box–Cox powers. To run just the log-response fits, add `--suite catalog`. Analytic M139 results were checked against four explicit case-deletion QR refits and two direct VIF auxiliary regressions.
