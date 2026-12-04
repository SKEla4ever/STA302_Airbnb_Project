# Step 5 · Predictor functional forms



The Part 1 model systematically underestimates some low and high fitted prices and overestimates prices in the middle. Step 4 found that this curvature persisted after omitting potentially influential observations. Here we change how predictors enter the mean model, keeping all 51,341 offers and the original price response in euros. The focal interaction still measures how much larger the adjusted weekend–weekday gap is for entire homes than for private rooms.

## Evidence from the baseline residuals

We use residuals versus fitted values to assess the mean function and residuals versus predictors to locate potential sources of curvature. Group means keep observations at the same discrete predictor value together. For continuous predictors, we use quantile groups. These are descriptive summaries of the fitted residuals and can reflect patterns shared by correlated predictors.

- **Ratings.** The highest overall satisfaction bin has positive average residuals, while several middle bins have negative means. Cleanliness shows a similar departure near its upper limit. A quadratic term allows each rating slope to change smoothly. A single block tests flexibility in both correlated rating measures.
- **Size.** The baseline underestimates studios and offers with three or more bedrooms on average. The largest bedroom counts are sparse, with only 122 offers above three bedrooms. Compare a quadratic to four bedroom groups (studio, one, two, and three or more). Maximum occupancy stays linear because most occupancy groups have small mean residuals and the remaining pattern is concentrated in the five-person group.
- **Location.** Metro distance has negative average residuals near the station and positive averages at intermediate distances. Try the natural log, a simple way to let the mean price association vary more rapidly at short distances. Every metro distance is strictly positive. City-centre distance and attraction accessibility show smaller fluctuations without a clear single bend. Their original terms remain in the candidates.

## Candidate specifications



| Candidate | Change and reason |
|---|---|
| Log metro distance | Replace the raw metro-distance slope with a log-distance slope to allow a steeper association near a station. |
| Rating quadratics | Keep both rating terms and add their squared deviations from 9 and 93 so each slope can change across the rating scale. |
| Ratings + bedroom quadratic | Keep the raw bedroom term and add a squared deviation from one bedroom, testing smooth curvature in the size effect. |
| Ratings + bedroom groups | Keep the rating quadratics and estimate separate means for studios, one, two, and three or more bedrooms, conditional on the other predictors. Pooling prevents the very sparse upper counts from each getting a coefficient. |

All fits retain the original city, day type, room type, and their three pairwise interactions. Every quadratic keeps its corresponding linear term. The bedroom group model retains bedroom count as an adjustment through the four categories.

## Compare the adjusted contrast and fit


|Fit                         | Estimate (€)| SE (€)| 95% lower| 95% upper| Adjusted R²| Negative fits| Mean-error RMS (€)|
|:---------------------------|------------:|------:|---------:|---------:|-----------:|-------------:|------------------:|
|Part 1 baseline             |        3.881|  5.721|    -7.331|    15.094|       0.261|           195|             32.734|
|Log metro distance          |        3.938|  5.721|    -7.275|    15.152|       0.261|           188|             32.600|
|Rating quadratics           |        3.935|  5.712|    -7.261|    15.131|       0.263|           195|             32.988|
|Ratings + bedroom quadratic |        3.973|  5.712|    -7.222|    15.169|       0.263|           157|             32.487|
|Ratings + bedroom groups    |        4.921|  5.695|    -6.242|    16.084|       0.267|            55|             28.938|



|comparison                            | added_df| residual_df| partial_F|p      |
|:-------------------------------------|--------:|-----------:|---------:|:------|
|Baseline → rating quadratics          |        2|       51298|    77.026|<1e-16 |
|Rating quadratics → bedroom quadratic |        1|       51297|     9.071|0.0026 |

Mean-error RMS is the root mean square of ten fitted-price-bin mean residuals. It describes the size of systematic errors across fitted prices on the same euro scale. Each model uses deciles of its fitted values. Adjusted R² and the RMS summarize fit in this sample. The partial F comparisons apply to the nested additions only. The log-distance and bedroom group replacements are compared with residual patterns, adjusted R², and the focal contrast. The ordinary OLS intervals and F-test reference distributions are provisional because the residual spread is uneven and offer independence remains uncertain.

## Recheck the residuals and influence



![Mean residuals by predictor for the baseline and relevant alternatives.](figures/predictor-residuals-1.png)

Figure 1. Mean residuals by predictor. The same bins are used for every fit shown in each panel. The bedroom plot pools counts of three and above for display.



![Residuals versus fitted values, scale-location, and normal Q–Q plots for each specification.](figures/fitted-diagnostics-1.png)

Figure 2. Each row uses the full-sample fit named in the first panel. The first column uses common axis limits spanning the models’ 1st to 99th percentiles to make the mean patterns visible. The scale-location and Q–Q plots show the full range. Orange curves in the first two columns connect decile means.

## Step 6 handoff

**Carry forward the rating quadratics and bedroom groups as the lead raw-price candidate.** The baseline mean-error RMS fell from €32.73 to €28.94, and negative fitted prices fell from 195 to 55. The estimated difference between the adjusted weekend–weekday gaps was €4.92 (SE €5.70, 95% CI −€6.24 to €16.08). Every candidate interval includes zero.

- **Keep raw metro distance.** The log form made little difference to overall fit and worsened the mean residual at the far end of metro distance.
- **Keep the rating quadratics for the next comparison.** They move the highest satisfaction bin closer to zero and reduce some of the rating patterns. Departures remain among low cleanliness scores and at the ends of the satisfaction scale.
- **Prefer bedroom groups to the bedroom quadratic.** The quadratic only slightly reduces the positive mean residual in the three-or-more group and increases maximum leverage from 0.0119 in the ratings-only model to 0.0764. Within-group mean residuals are zero by construction when group indicators are fitted, so the choice relies on the improved residual-versus-fitted pattern and fewer negative fitted prices. Maximum leverage with groups is 0.0120. Maximum Cook’s distance rises from 0.113 in Part 1 to 0.129 with groups, and the largest absolute interaction DFBETAS is similar (0.389 vs. 0.391).

Uneven spread, a heavy upper tail, and fitted-value curvature persist. In Step 6, compare response scales using both the original and lead predictor specifications. Reassess these forms and their influence diagnostics on the chosen response scale before using them in the working full model.

**Course references.** STA302H1 Module 3, slides 27–28 and 33, on residual and Q–Q plots. Module 4, slides 7–9 and 50, on choosing simple transformations and rechecking residuals. Module 6, slide 50, on when partial F tests are appropriate. Module 8, slides 39–47, on leverage and influence. See the [Step 5 task](https://github.com/SKEla4ever/STA302_Airbnb_Project/issues/6) and [Step 4 findings](../step04_influence/README.md).

**Reproduce.** From this directory run `Rscript -e 'knitr::knit("predictor_forms.Rmd", output = "README.md")'` with R, knitr, and Cairo PNG support. The command regenerates this report, the figures, and the [model comparison table](tables/model_comparison.csv). The candidate formulas are defined in the `fit-candidates` chunk.
