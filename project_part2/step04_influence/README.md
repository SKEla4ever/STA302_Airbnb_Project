# Step 4 · Influence of individual Airbnb offers



**Carry all 51,341 offers forward.** The adjusted weekend–weekday gap was €3.88 larger for entire homes than for private rooms. After any single omission, the estimate was between €1.71 and €6.02. Extreme prices contribute to uncertainty, and residual curvature persists across the sensitivity refits. Each price covers two guests for two nights. All comparisons use the Part 1 model, with its original euro scale, adjustment variables, and interaction terms.

## Course screening rules


|Measure                                          |  Cutoff|  Maximum| Flagged|
|:------------------------------------------------|-------:|--------:|-------:|
|Absolute standardized residual                   | 4.00000| 65.24896|     173|
|Leverage                                         | 0.00160|  0.00761|    4520|
|Cook's distance                                  | 0.98380|  0.11318|       0|
|Absolute DFFITS                                  | 0.05652|  2.21124|     615|
|Largest absolute DFBETAS across 41 terms         | 0.00883|  1.51107|    4421|
|Absolute DFBETAS for the room-by-day interaction | 0.00883|  0.38870|     564|

Module 8 (slide 47) uses absolute standardized residuals above 4 for a large sample. With $k=41$ coefficients including the intercept, the leverage cutoff is $2k/n$. The influence cutoffs are the median of $F_{k,n-k}$ for Cook’s distance, $2\sqrt{k/n}$ for absolute DFFITS and $2/\sqrt{n}$ for absolute DFBETAS. Part 1 also reported a supplementary Cook’s distance count using $4/n$.

The standardized residual identifies unusually high or low prices given the predictors. Leverage identifies unusual predictor combinations. Cook’s distance measures the change across fitted values, DFFITS the change in the offer’s own fitted value, and DFBETAS the change in each coefficient when the offer is omitted. Counts overlap. The last row isolates the coefficient that answers the research question.

## Which offers warranted investigation?



All 51,341 offers matched the original files on price, predictors, and source index. The records passed the room-type, occupancy, and rating checks. The [case review](tables/reviewed_offers.csv) identifies the 12 offers selected for closer inspection, with their source keys, observed and fitted prices, and the median price in each city/day/room-type group. It includes the largest values on each diagnostic and both the global and interaction-specific influence rankings.

- **Vienna private rooms.** The weekday and weekend files record €13,664 and €13,656 for one-bedroom offers for two. The respective group medians are €139 and €137. The two records have similar distances to the city centre and metro. Listing IDs are unavailable, so we retain both offers and also omit them together in one refit.
- **London and Athens entire homes.** A €15,500 London weekday offer has the largest Cook’s distance and DFFITS. Its largest standardized coefficient change concerns attraction accessibility. An €18,545 Athens weekday offer has the largest standardized residual, but its leverage is below the course cutoff. Both prices agree with their source CSVs. The archive cannot verify what a guest would actually have paid.
- **Berlin weekend entire home.** The highest-leverage offer is 25.28 km from the city centre and 14.27 km from the metro. Its standardized residual is 0.56 and its focal DFBETAS is 0.0041. The unusual location warrants attention when assessing distance terms in Step 5.
- **Barcelona weekend entire homes.** Source indices 898 and 899 both advertise €6,942.77, but record different distances to the city centre and the metro. Equal prices alone provide insufficient evidence to merge these records.

## Does omitting these offers change the answer?


|Refit                                   | Offers| Estimate (€)| Change (€)| SE (€)| 95% lower (€)| 95% upper (€)|
|:---------------------------------------|------:|------------:|----------:|------:|-------------:|-------------:|
|All offers                              |  51341|         3.88|       0.00|   5.72|         -7.33|         15.09|
|Omit largest Cook's distance            |  51340|         5.69|       1.81|   5.57|         -5.23|         16.62|
|Omit largest downward shift             |  51340|         1.71|      -2.17|   5.59|         -9.25|         12.67|
|Omit largest upward shift               |  51340|         6.02|       2.14|   5.59|         -4.94|         16.99|
|Omit 10 largest Cook's distances        |  51331|         4.37|       0.49|   4.39|         -4.23|         12.96|
|Omit 5 largest absolute focal DFBETAS   |  51336|         5.75|       1.87|   5.16|         -4.37|         15.87|
|Omit both reviewed Vienna private rooms |  51339|         3.85|      -0.03|   5.46|         -6.85|         14.55|

Each row refits the same model after omitting the listed offers.

| Metric | Meaning |
|---|---|
| Refit | Which offers were omitted for the sensitivity check. |
| Offers | Number of offers used in the refit. |
| Estimate (€) | Adjusted weekend–weekday price gap for entire homes minus the corresponding gap for private rooms. A positive estimate means the gap is larger for entire homes. |
| Change (€) | Refit estimate minus the full-sample estimate of €3.88. |
| SE (€) | Standard error of the estimated difference, in euros. |
| 95% lower and upper (€) | Endpoints of the conventional 95% confidence interval. |

**Cook’s distance** measures an offer’s influence on the overall fit. **Focal DFBETAS** measures its influence on the weekend-by-room-type coefficient. The **largest downward and upward shifts** are the biggest changes from omitting a single offer.

Every reported confidence interval included zero.

The two directional refits verify the most negative and most positive single-deletion changes computed across all 51,341 offers. The top-ten and top-five refits test whether a small group of extreme cases drives overall fit or the interaction, respectively. The [refit table](tables/sensitivity.csv) lists exactly which records each scenario omits. Intervals use the usual OLS standard errors and are provisional given the uneven residual spread and possible dependence among offers.



![Mean errors curve from positive to negative and back. Spread remains largest in the highest fitted-price decile after both group omissions.](figures/residual-patterns-1.png)

Figure 1. Each point represents one fitted-price decile using the original model’s boundaries. Positive mean residuals indicate underestimation. The right panel shows how widely observed prices vary around their fitted values.

## Observation decision

Retain the reviewed offers in the primary analysis. The source checks found no transcription or scope error that would justify correction or exclusion. Matching the archive establishes the recorded asking price. Its accuracy at the time of collection cannot be independently verified.

Every reported 95% interval includes zero. Removing the ten offers with the largest Cook’s distances reduces the interaction SE from €5.72 to €4.39, while shifting the estimate by only €0.49. Across those two fits, the ratio of largest to smallest within-decile residual SD falls from 6.50 to 5.58. Both panels still show systematic patterns. For Steps 5–6, assess predictor functional forms and the response scale on the full sample. Recheck influence after the specification changes.

**Course reference.** STA302H1 Module 8, *The Problem with Problematic Observations*, slides 39–47 and 62. Part 1 provides the baseline data and fitted model. The [Step 4 task](https://github.com/SKEla4ever/STA302_Airbnb_Project/issues/5) is part of the [Part 2 workflow](https://github.com/SKEla4ever/STA302_Airbnb_Project/issues/4).

**Reproduce.** From this directory, run `Rscript -e 'knitr::knit("influence.Rmd", output = "README.md")'` with R, knitr and Cairo PNG support. The command regenerates this report, its figure and both CSV tables from the versioned Part 1 inputs.
