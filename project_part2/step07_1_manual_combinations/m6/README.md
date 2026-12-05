# M6 working model for Step 7.2

M6 extends the Step 7 log-price model with linear restaurant accessibility and city-specific longitude and latitude slopes. It keeps metro distance in kilometres. Longitude and latitude are centered at each city's mean across the common analysis sample. The existing city-by-day, city-by-room and day-by-room interactions retain the research contrast shared across the ten cities. [Step 7 baseline](https://github.com/SKEla4ever/STA302_Airbnb_Project/tree/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step07_working_full_model)

| Model on 51,341 offers | Rank | Adjusted R² | AIC | Adjusted ratio difference | Ordinary 95% CI |
| --- | ---: | ---: | ---: | ---: | --- |
| M0 · Step 7 reference | 46 | 0.68735 | 32,888.13 | +0.222% | [−1.093%, +1.555%] |
| M4 · Add city-specific coordinate slopes | 66 | 0.69402 | 31,800.27 | +0.196% | [−1.105%, +1.514%] |
| **M6 · Add restaurant accessibility to M4** | **67** | **0.69501** | **31,635.89** | **+0.163%** | **[−1.136%, +1.479%]** |
| M7 · Replace raw metro distance in M6 with log distance | 67 | 0.69500 | 31,636.71 | +0.165% | [−1.134%, +1.481%] |

The M6 weekend-to-weekday geometric-mean price ratio for entire homes is 1.00163 times the corresponding ratio for private rooms. Its interval includes 1. The spatial block accounted for the largest improvement in fit, and restaurant accessibility explained an additional 0.324% of M4's residual sum of squares. M7's AIC is 0.82 higher than M6's, and the focal estimates agree to within 0.003 percentage points. Keep M7 as a sensitivity comparison.

M6 retains mild mean curvature, differences in residual spread across cities, and a heavy right tail. Dependence among offers remains possible. The ordinary interval uses the fitted OLS model and omits uncertainty from model selection.

## Fit M6

Run this from the repository root with base R. The command prints the model-level statistics shown above. The input is the processed Part 1 CSV used by the pinned Step 7 revision.

```sh
Rscript project_part2/step07_1_manual_combinations/m6/model.R project_part1_final/data/processed/part1_offers.csv
```

To work with the fitted model in R and use it in subsequent comparisons, run the following from the same directory.

```r
source("project_part2/step07_1_manual_combinations/m6/model.R")
offers <- prepare_m6_offers(read.csv("project_part1_final/data/processed/part1_offers.csv"))
m6 <- lm(m6_formula, data = offers, na.action = na.fail)
m6_summary(m6)
```

The reported metrics were verified by rerunning the Step 7.1 Python analysis. The base R entry point follows the same formula, factor references, centering and ordinary t interval. It has not been executed locally.
