# Step 6 · Response transformation



We used all 51,341 offers selected in Parts 1 and 2. Every recorded price is positive. The raw-price residuals show curvature, uneven spread, and a long upper tail under both predictor specifications. We compared response scales while keeping the city, day-type, and room-type terms and their pairwise interactions in every fit.

## Use Box–Cox to identify a simple power


|Predictors        | Preferred_power|
|:-----------------|---------------:|
|Part 1 predictors |          -0.281|
|Step 5 predictors |          -0.279|



![The Box–Cox profiles for both predictor specifications peak near a power of minus 0.28.](figures/box-cox-plot-1.png)

Figure 1. Each Gaussian Box–Cox profile is measured relative to its own maximum and divided by the sample size for readability. We also compare residual plots because the profile uses a working model with independent, normal errors and constant variance.

## Fit and diagnose the response candidates


|Predictors        |Scale                           | Mean pattern| Fitted SD ratio| Day-room SD ratio| Q–Q RMS| 99.9% residual| Max Cook| Max focal DFBETAS|
|:-----------------|:-------------------------------|------------:|---------------:|-----------------:|-------:|--------------:|--------:|-----------------:|
|Part 1 predictors |Raw EUR                         |        0.116|           6.500|             1.410|   0.601|          7.984|    0.113|             0.389|
|Part 1 predictors |Square root                     |        0.123|           2.494|             1.182|   0.312|          8.807|    0.035|             0.231|
|Part 1 predictors |Log                             |        0.052|           1.241|             1.121|   0.155|          6.084|    0.008|             0.108|
|Part 1 predictors |Negative reciprocal fourth root |        0.033|           1.374|             1.216|   0.106|          4.937|    0.004|             0.076|
|Step 5 predictors |Raw EUR                         |        0.103|           6.823|             1.418|   0.600|          7.768|    0.129|             0.391|
|Step 5 predictors |Square root                     |        0.120|           2.751|             1.191|   0.309|          8.592|    0.033|             0.234|
|Step 5 predictors |Log                             |        0.049|           1.227|             1.111|   0.152|          6.020|    0.007|             0.110|
|Step 5 predictors |Negative reciprocal fourth root |        0.038|           1.324|             1.205|   0.104|          4.947|    0.004|             0.078|

Square root provides moderate compression. The natural log also gives the interaction a ratio interpretation. The negative reciprocal fourth root, $-1/P^{1/4}$, is the simple power closest to the Box–Cox maxima. The minus sign keeps transformed prices in increasing order. The table compares dimensionless diagnostics across scales. The mean pattern is the RMS of ten fitted-decile mean residuals divided by the model’s residual SD. Each SD ratio compares the largest and smallest residual SD across the stated groups. Q–Q RMS compares standardized residual and normal quantiles from the 1st to 99th percentiles. The normal 99.9th percentile is about 3.09. The influence measures and screening counts in the [full comparison table](tables/response_comparison.csv) follow Module 8.


|Day and room type          | Raw EUR| Square root|   Log| Negative reciprocal fourth root|
|:--------------------------|-------:|-----------:|-----:|-------------------------------:|
|weekdays / Private room    |   0.914|       0.913| 1.032|                           1.090|
|weekends / Private room    |   0.910|       0.938| 1.067|                           1.118|
|weekdays / Entire home/apt |   1.213|       1.088| 0.980|                           0.941|
|weekends / Entire home/apt |   0.856|       0.991| 0.960|                           0.928|

The group table gives each room/day group’s residual SD relative to the overall residual SD, using the Step 5 predictors. Offers in each group can come from several cities.



**Part 1 predictors**

![Residual versus fitted, scale–location and Q–Q plots for Part 1 predictors.](figures/residual-comparison-1.png)

**Step 5 predictors**

![Residual versus fitted, scale–location and Q–Q plots for Step 5 predictors.](figures/residual-comparison-2.png)

Figure 2. The first two columns zoom to reveal central patterns and the Q–Q plots show the full residual range. All offers enter every fit and diagnostic summary. Orange lines connect full-sample means within fitted-value deciles in the first two columns and mark the normal reference in the third column.

## Choice and effect on the research question

**Use natural log price as the lead response for Step 7.** With the Step 5 predictors, the ratio of the largest to smallest residual SD falls from 6.82 to 1.23 across fitted-price deciles and from 1.42 to 1.11 across day/room groups. The log fit has a flatter mean residual curve and scale–location trend than the raw or square-root fit. The negative-quarter power reduces the upper tail and the largest individual influence further, but its spread varies more across fitted-price deciles (ratio 1.32) and day/room groups (1.21). Log price offers more even spread and a direct ratio interpretation. Right-tail departures from normality remain.

With the Step 5 predictors, maximum Cook’s distance falls from 0.129 on the raw scale to 0.0074 on the log scale. Maximum absolute interaction DFBETAS falls from 0.391 to 0.110, while the number of interaction DFBETAS above the course cutoff rises from 553 to 2,757. Extreme individual influence is smaller, and more offers cross the small screening threshold. Leverage depends on the predictor design, so it stays the same across response scales within each specification. Carry all offers into Step 7 and revisit influence after selecting the working specification.

On the log scale, the mean residual pattern and spread are similar for the two predictor specifications, and both produce interaction ratios close to one. Carry the Step 5 predictors as the lead specification, with the Part 1 predictors available for comparison.


|Predictors        | Log_interaction|    SE| Percent_change_in_ratio| CI_low_percent| CI_high_percent|
|:-----------------|---------------:|-----:|-----------------------:|--------------:|---------------:|
|Part 1 predictors |           0.001| 0.007|                   0.136|         -1.209|           1.499|
|Step 5 predictors |           0.002| 0.007|                   0.234|         -1.096|           1.582|

On the raw scale the interaction asks whether the adjusted **arithmetic mean price difference in euros** between weekend and weekday offers is the same for entire homes and private rooms. On the log scale the proposed question is **does the adjusted weekend-to-weekday price ratio differ between entire homes and private rooms within the sampled cities?** To be precise, the price ratios compare adjusted conditional geometric means. If $delta$ is the log-scale interaction, $exp(delta)$ equals the entire-home weekend-to-weekday ratio divided by the private-room ratio. The null is $H_0:delta=0$ (ratio of ratios equal to 1), against the two-sided alternative $H_A:delta
e0$. The percentage column expresses the percentage difference between these two ratios. Exponentiating the coefficient gives this multiplicative comparison. It does not recover a difference in arithmetic mean euros.

Neither predictor specification yields a conventional 95% interval that excludes zero on the log scale. The primary response and predictor choices used the same sample, so the displayed intervals are descriptive, model-based summaries. The samples are unpaired and listing or host identifiers are unavailable. Transforming prices cannot resolve possible dependence among nearby or repeated listings or turn this comparison into a causal effect.

**Course references.** STA302H1 Module 4, slides 11–16, 18–24, 33, and 50, on response transformations, Box–Cox guidance, interpretation, and rechecking residuals. Module 8, slides 39–47, on influence. See the [Step 6 task](https://github.com/SKEla4ever/STA302_Airbnb_Project/issues/7) and [Step 5 predictor comparison](../step05_predictor_forms/README.md).

**Reproduce.** From this directory run `Rscript -e 'knitr::knit("response_transformation.Rmd", output = "README.md")'` with R, knitr, and Cairo PNG support. The command regenerates the report, all figures, and the comparison CSV.
