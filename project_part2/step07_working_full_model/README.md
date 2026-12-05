# Step 7 · Working full model



We model the natural log of the total advertised price for two guests staying two nights. The working full fit retains all 51,341 offers across the ten cities. It carries forward Step 4’s decision to retain the unusual offers, Step 5’s rating quadratics and bedroom groups, and Step 6’s choice of log price. A final check of the integrated log fit led to one additional predictor change, a quadratic attraction-accessibility term.

## Specification and targeted recheck


``` r
offers$bedroom_group <- factor(pmin(offers$bedrooms, 3), levels = 0:3,
                               labels = c("Studio", "1", "2", "3+"))
working_formula <- log(realSum) ~
  city * day_type + city * room_type + day_type * room_type +
  person_capacity + bedroom_group + cleanliness_rating +
  I((cleanliness_rating - 9)^2) + guest_satisfaction_overall +
  I((guest_satisfaction_overall - 93)^2) + host_is_superhost +
  dist + metro_dist + attr_index_norm + I((attr_index_norm - 13)^2) +
  host_portfolio
```

The reference levels are Amsterdam, weekdays, private rooms, studios, non-Superhosts, and single-offer hosts. The city-by-day interaction lets weekend-to-weekday ratios vary by city, and the city-by-room interaction lets entire-to-private price ratios vary by city. The difference between the two room types’ weekend effects is common across the ten cities on the log scale.


|Specification              | Attraction_RMS| Fitted_RMS| Fitted_SD_ratio| Adjusted_R2| Interaction_percent|
|:--------------------------|--------------:|----------:|---------------:|-----------:|-------------------:|
|Step 6 · Linear attraction |          0.093|      0.049|           1.227|       0.680|               0.234|
|Log attraction             |          0.102|      0.082|           1.216|       0.686|               0.321|
|Quadratic attraction       |          0.055|      0.059|           1.199|       0.687|               0.222|

The integrated Step 6 fit showed its clearest broad nonlinear predictor pattern across attraction-accessibility deciles. The RMS columns summarize the size of the binned mean standardized residuals. Compared with the linear term, the quadratic reduced attraction-bin RMS from 0.093 to 0.055 and slightly improved residual spread across fitted-value deciles. Fitted-bin RMS rose from 0.049 to 0.059. We accepted that trade-off because attraction-specific curvature improved, the fitted-bin means were still small relative to one residual SD, and the focal contrast barely changed. Log attraction worsened both binned mean summaries. The quadratic keeps the linear attraction term and uses one extra coefficient.

## Check the mean, spread, and error distribution



![The working log-price model has mild curvature, similar spread across fitted values, and a long right tail in the Q–Q plot.](figures/residual-diagnostics-1.png)

Figure 1. The residual and observed-response panels zoom in on the centre. The boxplots omit individual outlier marks, and the Q–Q panel shows the full residual range. Orange curves connect means within fitted-value deciles.

### Individual residuals against all predictor terms

Module 3, slides 23–25 and 33, calls for residuals against fitted values and predictors and allows standardized residuals. The next panels display each offer's standardized residual against all nine numerical model terms. Categorical panels cover the six factors and all three pairwise interaction groups. The full-range views expose extremes, and the central views make differences in spread and patterns around zero easier to see. All 51,341 offers are included in each panel's data.



![Full-range standardized residuals against all nine numerical model terms.](figures/numeric-residuals-1.png)

![The same numerical predictor plots with the residual axis limited to minus four through four.](figures/numeric-residuals-2.png)

Figure 2. Each point is an offer's standardized residual. Both views use the full predictor ranges. The central view clips 200 residuals outside [−4, 4], which appear in the full-range view. Vertical bands are expected for discrete values such as capacity and cleanliness. Look for changes in centre or vertical spread across each predictor. A horizontal zero line provides a reference.



![Full-range standardized residual distributions for six categorical predictors and three interaction groups.](figures/categorical-residuals-1.png)

![The same categorical panels with the standardized residual axis limited to minus four through four.](figures/categorical-residuals-2.png)

Figure 3. Boxes summarize each group's median and interquartile range. Individual residuals appear at their group positions, including extreme values in the full-range view. The central view clips the same residuals as Figure 2. Interaction panels allow spread to vary jointly by the two factors. AMS, ATH, BCN, BER, BUD, LIS, LON, PAR, ROM, and VIE follow the model's city order. These plots complement the Q–Q, fitted-value and influence checks. They cannot establish independence among offers or the full conditional mean predictor condition.

### Supplementary means within predictor groups



![Binned residuals versus each quantitative predictor and the bedroom groups.](figures/predictor-diagnostics-1.png)

Figure 4. Points are mean standardized residuals within true levels for discrete predictors and quantile bins for continuous predictors. The dashed line shows the Step 6 fit’s attraction pattern on the same bins. These averages supplement the individual-residual plots above.

- **Mean structure.** The residual-versus-fitted plot retains slight curvature. Some low cleanliness levels and the ends of the satisfaction scale also show departures from zero. Residual means by bedroom group are near zero as expected when a separate group term is fitted. The observed log-price trend is broadly increasing and close to the diagonal, an informal check of the conditional mean response condition.
- **Spread and tails.** Residual spread across fitted-value deciles varies by a factor of about 1.20. City group boxplots still show differences in spread. The right tail remains visibly heavier than the normal reference.
- **Independence.** Offers can share a host, listing, or local market. Host and listing identifiers are unavailable, and the file order is not a time series. City terms account for broad city differences. Within-city dependence remains possible after adjustment and limits what the ordinary OLS standard errors establish.

## Check predictor relationships and collinearity



![Pairwise plots show nonlinear associations between attraction accessibility and both distance measures.](figures/predictor-pairs-1.png)

Figure 5. Pairwise plots of the original quantitative predictors on a systematic sample of 1,800 rows for display. Curved relationships involving accessibility and distance leave the conditional mean predictor condition uncertain. The squared predictor terms are deterministic functions of their linear terms. The pairwise screen cannot establish the full multivariable condition.


|column                                    |  VIF|
|:-----------------------------------------|----:|
|person_capacity                           | 2.28|
|cleanliness_rating                        | 2.77|
|I((cleanliness_rating - 9)^2)             | 2.86|
|guest_satisfaction_overall                | 4.05|
|I((guest_satisfaction_overall - 93)^2)    | 3.99|
|dist                                      | 3.81|
|metro_dist                                | 1.67|
|attr_index_norm                           | 5.76|
|I((attr_index_norm - 13)^2)               | 2.58|
|day_typeweekends:room_typeEntire home/apt | 4.61|

The design has full rank. The linear attraction term has VIF 5.76, above Module 7’s guideline of 5 for numerical predictors. Interpret the two attraction coefficients together, since jointly they describe one curve. The CSV also records reference-coded indicator and interaction column VIFs as supplementary, coding-dependent diagnostics. Several are high because the design includes the city-by-day and city-by-room interactions. The focal interaction’s column VIF is 4.61. Preserve the research terms and their hierarchy when screening optional terms.

## Investigate influence and test sensitivity


|Measure                               |  Cutoff|  Maximum| Flagged|
|:-------------------------------------|-------:|--------:|-------:|
|Absolute standardized residual        | 4.00000| 15.08653|     200|
|Leverage                              | 0.00179|  0.01377|    3729|
|Cook’s distance                       | 0.98556|  0.01415|       0|
|Absolute DFFITS                       | 0.05987|  0.80724|    2359|
|Maximum absolute DFBETAS across terms | 0.00883|  0.70542|   17487|
|Absolute interaction DFBETAS          | 0.00883|  0.11147|    2717|

The course thresholds screen every offer. The [case table](tables/reviewed_offers.csv) links priority cases to their original source rows. A London weekday private-room offer (€2,586) has the largest Cook’s distance and absolute DFFITS. A London weekend private room has the same price and nearly identical attraction accessibility. The two Vienna private rooms from Step 4 still produce the largest changes in the interaction when omitted individually, and in opposite directions. The Athens weekday offer at €18,545 has the largest standardized residual. The maximum-leverage offer, an Amsterdam weekend offer, has a standardized residual near zero. The archived values agree with the analysis data. Listing IDs are unavailable, so the group checks omit the London and Vienna pairs to see whether possible repeated offers affect the result.


|scenario                      |     n| ratio_difference_percent| CI_low_percent| CI_high_percent| fitted_decile_SD_ratio|
|:-----------------------------|-----:|------------------------:|--------------:|---------------:|----------------------:|
|All offers                    | 51341|                    0.222|         -1.093|           1.555|                  1.199|
|Largest downward single shift | 51340|                    0.147|         -1.165|           1.477|                  1.199|
|Largest upward single shift   | 51340|                    0.296|         -1.018|           1.628|                  1.199|
|Top 10 Cook on log scale      | 51331|                    0.210|         -1.094|           1.531|                  1.192|
|Top 5 interaction DFBETAS     | 51336|                    0.031|         -1.275|           1.354|                  1.194|
|Top 10 Cook from Step 4       | 51331|                    0.157|         -1.140|           1.471|                  1.195|
|Two Vienna private rooms      | 51339|                    0.221|         -1.090|           1.549|                  1.198|
|Two London private rooms      | 51339|                    0.220|         -1.095|           1.551|                  1.200|

## Decision for Step 8

**Proceed to Step 8 with the 46-coefficient working full model and all 51,341 offers.** The estimated adjusted weekend-to-weekday geometric-mean price ratio was **0.22% higher for entire homes than for private rooms** (ordinary 95% CI **−1.09% to +1.56%**). The null is that the log interaction is zero, equivalently that the two weekend-to-weekday ratios are equal. This comparison uses the log-scale research question established in Step 6.

The most extreme single deletions put the percentage difference between 0.15% and 0.30%. Removing the five highest absolute interaction DFBETAS moves it closer to zero, about 0.03%. Every interval still includes zero. The raw-scale and log-scale Cook deletion groups leave fitted-decile residual spread similar to the full fit, and a long upper tail persists. The source checks and sensitivity results support retaining these offers.

The log scale gives a relatively even spread across fitted-value deciles, and the focal estimate is small across the sensitivity fits. The remaining mild mean curvature, city differences in spread, heavy upper tail, and possible dependence limit inference. Carry these concerns into Step 8 and recheck them when comparing reduced models. Treat ordinary OLS intervals and any later partial F tests as provisional given these limitations and the data-guided model choices.

**Course references.** STA302H1 Module 3, slides 13, 27–28, 33 and 40–44, on assumptions, residuals and conditional checks. Module 4, slides 7–9 and 50, on transformations and rechecking diagnostics. Module 7, slides 37–39, on VIF. Module 8, slides 39–47 and 62, on influence and when exclusion is justified. See the [Step 7 task](https://github.com/SKEla4ever/STA302_Airbnb_Project/issues/8).

**Reproduce.** From this directory run `Rscript -e 'knitr::knit("working_full_model.Rmd", output = "README.md")'` with R, knitr, and Cairo PNG support. The specification chunk defines the formula for the next step. The outputs include [VIFs](tables/vif.csv), [reviewed source records](tables/reviewed_offers.csv), and the [sensitivity refits](tables/sensitivity.csv).
