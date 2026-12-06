# Final model · Airbnb weekend pricing by room type

**The final model is the Step 7 OLS model with city-centre distance (`dist`) removed.** It has 45 coefficients, including the intercept, fitted to 51,341 offers in ten European cities. The response is the natural log of the total advertised price for two guests staying two nights.

The weekend-to-weekday geometric mean price ratio is estimated to be **0.219% higher for entire homes than for private rooms** after adjustment (ordinary 95% CI **−1.097% to +1.552%**). The data allow small differences in either direction. The model adjusts for city, metro distance and attraction accessibility. Offers being compared may differ in distance to the city centre.

## Evidence for the choice

| Decision | What the comparison showed |
|---|---|
| Use log price | With the Step 5 predictors held fixed, the ratio of the largest to smallest residual SD across fitted-value deciles fell from 6.823 on raw price to 1.227 on log price. The log response also gives the weekend contrast a direct price-ratio interpretation. [Step 6 results](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step06_response_transformation/README.md) |
| Establish M0 | Step 7 retained the bedroom groups and rating quadratics. Adding the attraction quadratic reduced the root mean square of mean standardized residuals across attraction deciles from 0.093 to 0.055. The three pairwise interactions allow city-specific weekend and room-type differences while estimating one common room-type contrast. [Step 7 results](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step07_working_full_model/README.md) |
| Shortlist a deletion | Superhost status contributed little to M0's fit ($p=0.248$), but Part 1 explicitly included it as an adjustment. Metro distance retained a conditional association ($F=29.02$). City-centre distance was the candidate taken forward. [Step 8 term review](STA302_Step08_M0_Optional_Predictors_EN.md) |
| Select M0 without `dist` | The distance slope was detectable ($p=0.0106$), but its partial R² was only **0.0127%**. Removing it lowered BIC by 4.31, moved the target estimate by **−0.0037 percentage points**, and left the residual patterns much the same. AIC and AICc favoured M0 by 4.53. Given the priority on simplicity and the stability of the research result, we selected the reduced model. [Step 9 comparison](STA302_Step09_M0_Model_Comparison.md) |

## Exact specification

```r
final_formula <- log(realSum) ~
  city * day_type + city * room_type + day_type * room_type +
  person_capacity + bedroom_group +
  cleanliness_rating + I((cleanliness_rating - 9)^2) +
  guest_satisfaction_overall + I((guest_satisfaction_overall - 93)^2) +
  host_is_superhost + host_portfolio + metro_dist +
  attr_index_norm + I((attr_index_norm - 13)^2)
```

Use the original treatment coding. The reference levels are Amsterdam, weekdays, Private room, Studio, Non-Superhost and Single offer. Bedroom groups are Studio (0), 1, 2 and 3+ bedrooms. Metro distance enters in kilometres. The constants 9, 93 and 13 centre the squared terms. The fitted model has adjusted R² **0.687315**, residual SE **0.333184** on the log-price scale and **51,296** residual degrees of freedom. [All 45 coefficients and ordinary 95% CIs](final_model_coefficients.csv) · [Analysis data](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part1_final/data/processed/part1_offers.csv)

## What the diagnostics show

The paired plots compare the original M0 with the selected model. Both show a heavy upper residual tail and some unequal spread. The distance profiles also show persistent underprediction near the centre of Athens. These limitations, along with possible dependence among offers, warrant caution with the ordinary CI. The figures document the diagnostics completed during model selection. [Paired OLS plots](STA302_Step09_M0_OLS_Diagnostics.png) · [Distance profiles for all ten cities](STA302_Step09_M0_Distance_Residuals.png)
