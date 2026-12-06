# STA302 Airbnb Project — Experimental History

Our experimental process can be summarized as follows: **we first established M0 through transformations, then attempted to improve the model by adding more predictors and interactions. These extensions did improve parts of the mean fit, but the major assumption problems persisted, and the improvements to the focal research contrast were limited. Therefore, we ultimately accepted some loss in fit, returned to M0, and removed `dist`, whose contribution was very small.**

It is important to clarify that **the base model we ultimately returned to was M0, which had already undergone transformations in Step 7, rather than the initial model fitted directly to raw EUR prices.** The final choice reflects a trade-off among parsimony, interpretability, and research scope. It does not mean that the simpler model outperformed the more complex models on every statistical criterion. [Final model specification][final]

# I. Addressing the Problems in the Original Model and Establishing M0

## 1. Starting with the original price model: determining whether the problems were primarily caused by outliers

The initial model was fitted directly to EUR prices, but its residuals exhibited curvature, substantial unequal variance, and a long upper tail. We therefore first used influence diagnostics and case-deletion sensitivity analysis to examine the effects of a small number of extreme offers. Even after temporarily removing the ten observations with the largest Cook's distances, the ratio of residual SDs across groups remained **5.58**, and systematic residual patterns did not disappear. Verification against the original CSV files revealed no recording errors sufficient to justify deletion, so we retained all observations and shifted our attention to model specification. [Step 4 experimental record][step4]

## 2. Modifying the functional forms of predictors: improving local curvature

We experimented with `log(metro_dist)`, quadratic terms for ratings, and both a quadratic form and categorical grouping for bedrooms, aiming to avoid restricting the relationship between predictors and price to a single straight line. The results showed that **rating quadratics + bedroom groups** were the most helpful combination: on the same raw-price scale, adjusted $R^2$ increased from approximately **0.261 to 0.267**, although the improvement remained limited. The alternative forms had their own problems: log metro distance did not noticeably improve the overall fit and worsened the residual pattern at the far end of the distance range, while the bedroom quadratic increased maximum leverage; unequal variance and the heavy upper tail also persisted. [Step 5 experimental record][step5]

## 3. Changing the response scale: selecting log price

Because modifying the predictors alone could not adequately address the spread and upper-tail problems, we then compared raw price, square-root price, log price, and the negative-quarter power suggested by Box–Cox. **The log transformation produced the most substantial improvement in the early stages**: holding the Step 5 predictors fixed, the ratio of the largest to the smallest residual SD across fitted-price groups decreased from approximately **6.82 to 1.23**, while the research contrast could be interpreted as a comparison of weekend-to-weekday geometric-mean price ratios between the two room types. The square-root transformation did not sufficiently improve unequal variance, while the negative-quarter power further compressed the upper tail but produced less uniform spread and a more complicated research interpretation; we therefore retained log price while acknowledging that normality and possible dependence remained unresolved. [Step 6 experimental record][step6]

## 4. Integrating these modifications to establish the subsequent base model, M0

After re-examining the residuals of the log-price model, we identified curvature in attraction accessibility, compared linear, log, and quadratic forms, and retained the better-performing quadratic form. This produced the **46-coefficient M0**, which already included bedroom groups, quadratic terms for ratings and attraction accessibility, and all three pairwise interactions among city, day type, and room type, with an adjusted $R^2$ of approximately **0.68735**. M0 captured the main mean structure, but local curvature, unequal residual spread across cities, a heavy upper tail, and possible dependence remained; these problems motivated the subsequent extensions. [Final model specification][final] · [Complete Step 7 record][step7]

# II. Extending M0: Searching for Omitted Information and a More Flexible Mean Structure

## 5. Manually comparing M0–M7: adding restaurant accessibility and coordinates

We first compared combinations of raw versus log metro distance, the inclusion or exclusion of restaurant accessibility, and whether longitude and latitude slopes should vary by city, hoping to incorporate location information that the original model had not adequately captured. We provisionally selected **M6**, which added restaurant accessibility and city-specific coordinate slopes, increasing the number of coefficients from **46 to 67** and adjusted $R^2$ from **0.68735 to 0.69501**. This did improve some location-specific mean patterns, but log metro distance provided no clear additional advantage, unequal spread across cities and the heavy upper tail persisted in M6, and information overlap among related location predictors increased. [Step 7.1 results][step71]

## 6. Conducting constrained model selection: from M6 to R3-I

Next, we compared linear, quadratic, and log forms of restaurant accessibility within a predefined candidate set and tested whether `room_type × person_capacity` was necessary, avoiding the indiscriminate addition of terms. Both AIC and BIC supported **R3-I**, which used log restaurant accessibility and allowed the two room types to have different capacity slopes, further increasing adjusted $R^2$ to approximately **0.69772**. It improved local residual patterns for restaurant accessibility and capacity, but the SSE reduction relative to M6 was only approximately **0.89%**; the heavy upper tail, unequal spread, and location multicollinearity persisted, and the focal contrast remained close to zero. [Step 7.2 results][step72]

## 7. Extending C1 to the 124- and 130-coefficient models: more comprehensive adjustment for location and capacity

Given the extensive location adjustments already included in R3-I, the additional contribution of metro distance was very small, so we temporarily removed it to obtain **C1**. We subsequently added city-specific distance and accessibility slopes, quadratic coordinate terms, and room-specific categorical capacity to construct the 124- and 130-coefficient models. **M130 achieved an adjusted $R^2$ of approximately 0.70817**, and within-city distance-related residual patterns were substantially reduced, demonstrating the value of a more flexible mean structure. The problem was that these gains primarily concerned mean fit: differences in spread across cities and the upper tail were not resolved correspondingly, while the more complex coordinate terms produced higher leverage, requiring more careful examination of the influence of a small number of unusual locations. [Initial Step 9 results][oldstep9] · [Step 8 reanalysis results][step8results]

## 8. From M130 to M139: testing whether the focal contrast varies by city

We further added `city × day_type × room_type`, allowing the previously common weekend-by-room contrast to become ten city-specific contrasts, resulting in **M139**. Overall adjusted $R^2$ increased only from **0.70817 to 0.70835**, but the model revealed meaningful heterogeneity: for example, the estimates for Amsterdam and Barcelona were approximately **−6.88% and +16.66%**, respectively. Thus, the main value of M139 was in answering how cities differed from one another, while the error assumptions remained unresolved; ultimately selecting the pooled model also meant accepting the limitation of a common contrast, rather than claiming that the results were the same in every city. [Step 8 reanalysis results][step8results]

## 9. Experimenting with joint Box–Cox transformations: transforming both predictors and the response

Since adding predictors still could not resolve the assumption violations, we compared transforming only the response, transforming only the predictors, and transforming both simultaneously. Joint Box–Cox transformations did reduce the heavy upper tail, but M130's ratio of residual SDs across fitted groups instead increased from approximately **1.23 to 1.50**, and the ratio of residual SDs across cities increased from approximately **1.39 to 1.62**. This demonstrated that improving one diagnostic could worsen another, and that a non-log response would change the estimand, preventing the interaction from being directly exponentiated into the original price-ratio comparison; we therefore did not use it to replace the final log response. [Step 8 reanalysis results][step8results]

## 10. Exploring methods that directly address variance and dependence

We also experimented with WLS, robust regression, and GLS to determine whether unequal variance, extreme observations, and possible dependence could be addressed more directly. Each method improved some aspects of the problem: for example, city WLS reduced differences in standardized residual spread across cities, but the heavy tail or other variance patterns remained, while methods involving proxy pairing relied on listing identities that could not be verified. Subsequently, in accordance with the **course-only scope**, these methods were excluded from the formal final analysis, and we continued to use OLS, transformations, interactions, and the diagnostics required by the course. [Assumption experiments][assumptionreview] · [Course-only model consolidation][courseonly]

# III. Refocusing on the Research Question, Returning to M0, and Simplifying It

## 11. Reorganizing Step 8: starting from M0 and comparing only two clear directions

To make the experimental logic easier to explain, we returned to M0 and explored two directions: **Model A** added city-specific centre-distance and metro-distance slopes, while **Model B** added log restaurant accessibility and room-specific capacity slopes. The adjusted $R^2$ values of A and B reached approximately **0.69333** and **0.69082**, respectively; the former improved within-city distance patterns, while the latter improved predictions for some higher-capacity private rooms. The actual gains of both models could be identified, but the heavy upper tail, unequal spread, and possible dependence persisted, and the estimate and CI of the focal weekend-by-room contrast did not change materially. [Step 8 experiment][step8experiment]

## 12. Developing a 91-coefficient model: improved prediction, but persistent problems with focal inference

Within the reorganized candidate family, we further added city-specific location terms and interactions involving host portfolio and bedroom group, producing the **91-coefficient model** that was subsequently evaluated. It achieved an adjusted $R^2$ of **0.70268**, and its internal holdout MSE was approximately **2.9%** lower than that of Model B, so this extension did improve prediction and cannot simply be dismissed as overfitting. However, the focal contrast remained approximately **+0.20%**, very close to M0's **+0.22%**, the ordinary CI still included zero, and neither the heavy upper tail nor the matched-pair residual correlation of approximately **0.95** was resolved. [Step 10 evaluation of the 91-coefficient model][step10old]

## 13. Returning to M0: prioritizing an interpretable pooled comparison

After these comparisons, we ultimately prioritized retaining the more interpretable M0 because the additional terms in the complex models were primarily useful for fitting location and property characteristics in greater detail, while providing limited improvement to the estimate and precision of the prespecified pooled contrast. This decision accepted the loss of some mean-fit and prediction improvements while preserving the effective log transformation, quadratic terms, and interactions required by the research question. After returning to M0, we reassessed optional predictors: although `host_is_superhost` contributed very little, it was a prespecified adjustment; `metro_dist` still contributed to M0, so we did not carry forward the decision to remove metro distance that had been made for a more complex model. [Step 10 evaluation of the 91-coefficient model][step10old] · [Step 8 review of optional M0 predictors][optional]

## 14. Finally removing `dist`: trading a very small loss of fit for simplicity

We ultimately selected **`M0 − dist`, with 45 coefficients**: after removing city-centre distance, adjusted $R^2$ decreased only from **0.687348 to 0.687315**, the focal estimate changed from **+0.222% to +0.219%**, and the residual diagnostics remained nearly unchanged. This decision was not made because `dist` was statistically insignificant — its ordinary $p$-value was 0.0106, and AIC/AICc also slightly favored the full M0 — but because its partial $R^2$ was only **0.0127%**, BIC supported the reduced model, and the research result was insensitive to its removal. We therefore accepted the loss of direct adjustment for city-centre distance and explicitly retained unequal variance, the heavy upper tail, local mean patterns, and possible dependence as limitations of the final model. [Step 9 M0 model comparison][step9final]

# IV. What Were the Persistent Obstacles Throughout the Project?

## 1. Improving the mean structure does not automatically repair the error structure

Adding predictors and interactions primarily improves $E(Y\mid X)$, while the problems we repeatedly encountered also included unequal variance, heavy tails, and correlated errors. The experiments repeatedly produced the same result: mean residuals in certain areas moved closer to zero, but residual spread, the upper tail, and cross-day residual association remained substantial. Therefore, better fit does not directly guarantee more reliable ordinary SEs, tests, and CIs. [Step 8 reanalysis results][step8results]

## 2. The data lack key information required to address these problems

The dataset lacks reliable listing IDs and host IDs, as well as sufficient information to explain unusually expensive offers. Consequently, we cannot determine which observations belong to the same property or host, or which extreme prices arise from special circumstances. In the final model, the residual correlation among 18,315 strictly matched weekday/weekend offer pairs remains approximately **0.955**; this strongly suggests shared unexplained information, but matching cannot establish the true identities, and neither transformations nor additional mean terms can recover the missing information. [Final model diagnostics][finaldiagnostics]

## 3. Many of the added predictors explain similar information

City-centre distance, metro distance, attraction accessibility, restaurant accessibility, and coordinates describe different aspects of location. Adding them can therefore refine the mean fit without necessarily providing a substantial amount of independent new information, while also making individual coefficients more difficult to interpret. We even conducted a particularly illustrative check: through equivalent residualization, the restaurant-column VIF was reduced from **18.35 to 2.53**, yet the fitted values, residuals, focal estimate, and CI remained unchanged, demonstrating that simply reducing VIF does not resolve the main difficulties of the project. [Assumption experiments][assumptionreview]

## 4. Explaining overall price variation and identifying the focal contrast are two different tasks

A predictor can significantly improve overall price fit while barely changing the specific contrast of whether weekend-to-weekday ratios differ between entire homes and private rooms. Our pooled estimate remained very small across multiple specifications, while city-specific models indicated that some cities might exhibit associations in different directions. Therefore, we cannot expect that continually adding predictors will necessarily produce a statistically significant and easily summarized overall conclusion. [Step 10 evaluation of the 91-coefficient model][step10old] · [Step 8 reanalysis results][step8results]

## 5. The final choice necessarily involved explicit trade-offs, rather than identifying a model that dominated on every criterion

Log transformation, additional location terms, city-specific contrasts, and further Box–Cox transformations each improved different aspects of the model, but no approach simultaneously achieved simpler interpretation, better performance on all diagnostics, and more reliable focal inference. The final **45-coefficient model** should therefore be described as a relatively parsimonious pooled descriptive model selected after comparison: it produces a focal estimate of **+0.219%**, with an ordinary 95% CI of **[−1.097%, +1.552%]**. This result must be reported together with the limitations arising from dependence, city heterogeneity, and residual patterns. [Final model diagnostics][finaldiagnostics]

[final]: https://chatgpt.com/library?file_id=libfile_fde3_f-2a564ac8c3608191b1aae726f66d020c_36fd1a7537588191891968691bf984ee&account_id=personal
[step4]: https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step04_influence/README.md
[step5]: https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step05_predictor_forms/README.md
[step6]: https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step06_response_transformation/README.md
[step7]: https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/1b84118cc1087c3ee50c60cf7a00219d55831e77/project_part2/step07_working_full_model/README.md
[step71]: https://chatgpt.com/library?file_id=libfile_fde3_f-940dfc0192088191b185bef2d367b10d_36fd1a7537588191891968691bf984ee&account_id=personal
[step72]: https://chatgpt.com/library?file_id=libfile_fde3_f-0aede7b066c08191bc05a526397d3a0d_36fd1a7537588191891968691bf984ee&account_id=personal
[oldstep9]: https://chatgpt.com/library?file_id=libfile_fde3_f-3b24a1fb953c819184da6d07e414d6fb_36fd1a7537588191891968691bf984ee&account_id=personal
[step8results]: https://chatgpt.com/library?file_id=libfile_fde3_f-580c4ecb426c81918f721e9c523fea16_36fd1a7537588191891968691bf984ee&account_id=personal
[assumptionreview]: https://chatgpt.com/library?file_id=libfile_fde3_f-63797706fa508191af3da96f1d8ee60d_36fd1a7537588191891968691bf984ee&account_id=personal
[courseonly]: https://chatgpt.com/library?file_id=libfile_fde3_f-ebf3d0264c688191a9e5a2eeac085861_36fd1a7537588191891968691bf984ee&account_id=personal
[step8experiment]: https://chatgpt.com/library?file_id=libfile_fde3_f-12eab172253c81919a5156397735975b_36fd1a7537588191891968691bf984ee&account_id=personal
[step10old]: https://chatgpt.com/library?file_id=libfile_fde3_f-f55e00e0ca588191bbeb8c37d7e32922_36fd1a7537588191891968691bf984ee&account_id=personal
[optional]: https://chatgpt.com/library?file_id=libfile_fde3_f-8d4356fa01ec8191b1e7175ec6065c4a_36fd1a7537588191891968691bf984ee&account_id=personal
[step9final]: https://chatgpt.com/library?file_id=libfile_fde3_f-6edb5b80dcc08191ba6fc1a42a726100_36fd1a7537588191891968691bf984ee&account_id=personal
[finaldiagnostics]: https://chatgpt.com/library?file_id=libfile_fde3_f-fe0a90f15e5081919750eaa5b23dba48_36fd1a7537588191891968691bf984ee&account_id=personal
