# Step 8 · Which predictors could be removed from M0?

**Carry M0 and `M0 − dist` forward to Step 9.** Removing distance to the city centre (`dist`) has little effect on overall fit or the estimated contrast between room types, but it gives up direct adjustment for proximity to the centre. Superhost status contributes even less to fit. Keep it in the main analysis because Part 1 explicitly specified it as an adjustment.

## Three predictors considered for removal

We fitted each model to the same 51,341 offers, using `log(realSum)` as the response. The Step 7 model, M0, has 46 coefficients including the intercept. Each reduced model omits one predictor. Its partial F-test measures that predictor’s contribution after adjusting for the others. The last column reports how much higher the estimated weekend-to-weekday geometric mean price ratio is for entire homes than for private rooms, expressed as $100[\exp(\hat\beta_{\mathrm{day}\times\mathrm{room}})-1]\%$.

| Predictor removed | Partial F(1, 51,295) | Ordinary p-value | Adjusted R² | Estimated contrast (ordinary 95% CI) |
|---|---:|---:|---:|---:|
| None (M0) | — | — | 0.687348 | +0.222% [−1.093%, +1.555%] |
| `dist` | 6.53 | 0.0106 | 0.687315 | +0.219% [−1.097%, +1.552%] |
| `host_is_superhost` | 1.33 | 0.248 | 0.687346 | +0.223% [−1.092%, +1.556%] |
| `metro_dist` | 29.02 | 7.21 × 10⁻⁸ | 0.687178 | +0.236% [−1.080%, +1.570%] |

- **Consider removing `dist`.** Part 1 proposed comparing models that retain one or both distance measures. After removing `dist`, the model still adjusts for distance to the nearest metro station and access to attractions. Adjusted R² falls by only 0.000034, and the estimated contrast changes by about 0.004 percentage points. The partial F-test ($p=0.0106$) still provides evidence of a conditional linear association between city-centre distance and log price. In Step 9, compare the two models’ residuals against city-centre distance within each city to see whether a stronger pattern emerges after removal.
- **Remove `host_is_superhost` only as a sensitivity check.** Its removal barely changes model fit, the estimated contrast, or its confidence interval in this sample. Keeping it in M0 preserves the intended comparison at the same Superhost status.
- **Retain `metro_dist`.** Distance to the nearest metro station contributes to M0 even after adjustment for city-centre distance and access to attractions. The earlier recommendation to drop metro distance applied to a different model.

## Why retain the remaining terms?

**Research design.** The `day_type:room_type` interaction defines the target contrast. The `city:day_type` and `city:room_type` interactions allow the weekend effect and the price difference between room types, respectively, to vary by city. Testing each city interaction as a block with 9 degrees of freedom gives $F=13.0$ and $F=277.9$, respectively, both with $p<0.001$. Retain all three interactions and their main effects.

**Other adjustments.** Removing `person_capacity`, the entire `bedroom_group` factor, or the entire `host_portfolio` factor gives $p<0.001$ in each partial F-test. For cleanliness, guest satisfaction, and access to attractions, removing only the quadratic term while retaining its linear term gives $F=106.1$, $273.3$, and $1127.6$, respectively. Although the two ratings are correlated, testing the linear and quadratic terms together for each rating gives $p<0.001$ in both cases. These results support retaining the predictors in their current forms.

M0’s residuals show unequal variance and a heavy upper tail. Offers may also be dependent. The ordinary F-tests and confidence intervals rely on the OLS assumptions and should be interpreted alongside changes in fit, stability of the estimated contrast, and the adjustments specified in Part 1.

[Part 1 proposal](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/f449137e8ddddf8c55fb40d60ba630da2ff06d02/project_part1_final/STA302_Group199_Part1_Proposal.pdf) · [Step 7 M0 specification](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step07_working_full_model/README.md)
