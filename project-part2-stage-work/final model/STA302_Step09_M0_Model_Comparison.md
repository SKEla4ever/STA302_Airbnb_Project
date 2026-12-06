# Step 9 · Selecting M0 without city-centre distance

**Select `M0 − dist` for the main analysis and carry it into Step 10.** Removing city-centre distance saves one coefficient, lowers BIC by 4.31, and changes the estimated room-type contrast by only 0.0037 percentage points. The original M0 serves as the sensitivity check for this choice.

Both OLS fits use `log(realSum)` and the same 51,341 offers from ten cities. The reduced model removes only the common slope for `dist` (km). It retains metro distance, attraction accessibility, and every other M0 term. Given the fitted Step 7 model `M0`, the selected 45-coefficient model can be reproduced in R.

```r
selected_model <- update(M0, . ~ . - dist)
```

## Does distance contribute after adjustment?

In M0, the estimated distance slope is **−0.003068 log-price units per km** (SE 0.001201, ordinary 95% CI [−0.005421, −0.000715]). Holding the other predictors fixed, one additional kilometre corresponds to a **0.31% lower geometric mean price** (95% CI for the change [−0.54%, −0.07%]).

For a zero distance slope, the two-sided t-test gives $t=-2.555$ (51,295 df). The partial F-test gives $F(1,51{,}295)=6.529$. With one coefficient removed, $F=t^2$ and both give **$p=0.0106$**. The association is detectable, but distance explains only **0.0127%** of the variation left unexplained by the reduced model (partial R²).

## How much fit does one coefficient buy?

| Measure | M0 | M0 without `dist` | Which model does it favour? |
|---|---:|---:|---|
| Coefficients, including intercept | 46 | 45 | Reduced model is smaller |
| Adjusted R² ↑ | 0.687348 | 0.687315 | M0, by 0.000034 |
| AIC ↓ | 32,888.13 | 32,892.66 | M0, by 4.53 |
| AICc ↓ | 32,888.22 | 32,892.75 | M0, by 4.53 |
| BIC ↓ | 33,303.90 | 33,299.59 | Reduced model, by 4.31 |

The difference comes from the penalty for one extra coefficient. Adding `dist` lowers $-2\log L$ by 6.53. AIC charges 2 for that coefficient, while BIC charges $\log(51{,}341)=10.85$. With more than 51,000 offers, the small-sample correction in AICc adds less than 0.09 to either AIC.

## Does removal improve precision or diagnostics?

| VIF for the indicated design column | M0 | M0 without `dist` |
|---|---:|---:|
| City-centre distance (`dist`) | 3.813 | — |
| Metro distance (`metro_dist`) | 1.673 | 1.294 |
| Attraction accessibility (linear term) | 5.759 | 3.423 |
| Day type × room type (target interaction) | 4.607 | 4.607 |

Removing `dist` reduces collinearity among location predictors, especially for attraction accessibility. The target interaction’s VIF barely changes, and its log-scale SE rounds to 0.006742 in both fits.

**Residual diagnostics.** The residuals-versus-fitted and scale–location plots are nearly identical. Across fitted-value deciles, the largest residual SD is 1.199 times the smallest in M0 and 1.203 times the smallest after deletion. Both Q–Q plots bend sharply upward in the upper tail (maximum standardized residual 15.09 in each). The same offer has the largest Cook’s distance in both leverage plots (0.0142 vs 0.0143). [Paired OLS diagnostic plots](STA302_Step09_M0_OLS_Diagnostics.png)

**Distance within cities.** The two models’ mean residuals nearly coincide across the ten distance groups within each city. Both underpredict offers nearest the centre of Athens (mean log-price residual +0.244 vs +0.245) and overpredict those farthest away (−0.142 vs −0.145). Removing `dist` leaves this local pattern in place. [Distance plots for all ten cities](STA302_Step09_M0_Distance_Residuals.png)

## What changes for the research question?

The target is the percentage difference between the adjusted weekend-to-weekday geometric mean price ratio for entire homes and the corresponding ratio for private rooms. The selected model estimates **+0.219%** (ordinary 95% CI [−1.097%, +1.552%]). Reintroducing `dist` in M0 gives **+0.222%** ([−1.093%, +1.555%]). Both intervals allow small differences in either direction.

**Interpretation after deletion.** The comparison holds city, metro distance, attraction accessibility, and the other retained predictors fixed. The offers being compared may differ in distance to the city centre. We accept this change in adjustment because the focal estimate, its precision, and the residual patterns are stable. Unequal residual spread, the heavy upper tail, and possible dependence among offers still limit the ordinary tests and intervals.

**Course references.** [STA302 Final Review, pp. 27–29 and 32](https://chatgpt.com/library?file_id=libfile_fde3_f-eab09e76d14c8191927294fec5bab90c_36fd1a7537588191891968691bf984ee&account_id=personal) · [Module 9, PDF pp. 13–15](https://chatgpt.com/library?file_id=libfile_fde3_f-79a6189643808191a3ca8a92dc3461f8_36fd1a7537588191891968691bf984ee&account_id=personal) · [Step 8 candidate review](STA302_Step08_M0_Optional_Predictors_EN.md)
