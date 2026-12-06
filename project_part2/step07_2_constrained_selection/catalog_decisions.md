# Catalog declared before candidate fitting

The common sample comprises the 51,341 offers in Step 7.1 M6. Use maximum-likelihood Gaussian AIC as the primary ranking and BIC as a sensitivity criterion. Count the variance parameter in both criteria. Rank only the following six raw-metro models.

| ID | Restaurant representation | Capacity by room type |
| --- | --- | --- |
| R1 (M6) | Linear | Absent |
| R1-I | Linear | Present |
| R2 | Linear + centered quadratic | Absent |
| R2-I | Linear + centered quadratic | Present |
| R3 | Natural log of the positive index | Absent |
| R3-I | Natural log of the positive index | Present |

The restaurant quadratic adds the square of the raw index minus its common-sample mean, i.e. `(rest_index_norm - mean(rest_index_norm))^2`. The term `room_type:person_capacity` allows different linear capacity slopes. Both main effects remain. Keep every other M6 term, including both slopes by city and the three original factor interactions. M4 and M7 remain historical references outside the ranking.

## Admission evidence

All 25 input columns were audited. Each additional source column identifies an offer, supplies an alternate encoding of an included construct, or yields an already-derived adjustment. Restaurant accessibility is positive on all rows. Its M6 standardized residual means are negative in the lowest and highest index deciles. Compare the three restaurant representations on identical raw-index bins.

Capacity ranges from two to six in both room types. The M6 mean standardized residual at capacity four is +0.153 in private rooms (1,321 offers) and +0.036 in entire homes (12,588). At six it is +0.477 versus −0.045, with just 114 private rooms. The difference at shared, well-populated values and the differing upper-capacity patterns justify the room-specific linear slope. Treat the high-capacity private-room pattern cautiously.

Defer a common capacity quadratic. The pooled standardized residual means at capacities 2–6 are −0.011, −0.001, +0.047, −0.090 and −0.031. The dip at five and rebound at six give little indication of smooth curvature shared by both room types. Step 5 also retained linear capacity on the raw-price response. It explicitly checked a bedroom quadratic. [Step 5 predictor-form review](https://github.com/SKEla4ever/STA302_Airbnb_Project/tree/75b923a1197c9d479c754f86e24271579bd4442e/project_part2/step05_predictor_forms)

## Shortlist and stopping rule

Review M6 and the AIC winner. If BIC favors a third specification, include it. If the criteria agree, include the best alternative restaurant representation at the winner's interaction setting to isolate the functional-form decision. Use at most four distinct models. Evaluate each shortlisted model under log metro as a separate sensitivity fit. Assess full-sample residual patterns and matched influence deletions before choosing the Step 8 reference. Deletions of model terms are reserved for Step 8.
