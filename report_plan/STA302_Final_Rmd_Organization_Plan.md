# STA302 Part 2 — Final Rmd Organization Plan

## 1. 目标与组织原则

最终 Rmd 应是一份简洁、可从头运行的 **experimental record**。读者应能沿着代码和输出看清：initial model 有什么问题、哪些 transformations 有帮助、为什么尝试更复杂的 models、这些 models 改善了什么、为什么最后选择 `M0 - dist`。

建议采用 **一个主 Rmd、统一的数据处理、简短的 model definitions、集中生成的 comparison tables，以及关键阶段的 diagnostic plots**。每组实验只保留一至两行 English comments，说明目的和决定；详细解释由正式报告承担。

这里的 M0 指 Step 7 已经完成 transformations 的 46-coefficient model。当前 final model 是删去 `dist` 后的 45-coefficient model；`metro_dist` 仍然保留。[1][2]

## 2. 建议的最终文件

| 文件或目录 | 用途 |
|---|---|
| `STA302_Part2_Experiment_Record.Rmd` | 唯一的主要分析入口，包含必要的 data preparation、model fitting、tables 和 plots |
| 同名 rendered document | 用于直接阅读；提交格式以 assignment handout 为准 |
| `data/raw/` | 原有的 20 个 CSV；采用相对路径读取，不依赖在线下载 |

最终提交目录只需包含运行所必需的文件。原始阶段文件继续作为 archive 保留。关键计算直接放进 Rmd；仅当确有必要时使用一个随提交附带的短 helper script，不通过隐藏脚本省略分析过程。

## 3. Rmd 的章节结构

| Section | 保留的代码 | 最少应展示的输出 | 要证明的事情 |
|---|---|---|---|
| **1. Setup and data preparation** | 读取 20 个 CSV；原有 exclusions；missing-value audit；factor coding；构造 bedroom groups 和必要 transformations | 一张 sample audit，加一张简短 reference-level 表 | 所有结果基于明确且一致的数据 |
| **2. Initial model and influence check** | 拟合 initial raw-price OLS；原有 influence screen；关键 case-deletion refit | Initial residuals-versus-fitted、Normal Q–Q；一张简短 sensitivity table | 原始问题无法仅靠删除少数 extreme offers 解释 |
| **3. Transformations and construction of M0** | 原有 predictor-form comparisons；response transformations；attraction form comparison；拟合 M0 | Transformation comparison；必要的 before/after plots；M0 fit row | 为什么保留 log response、bedroom groups 和 quadratic terms |
| **4. Extensions beyond M0** | 用明确的 formulas 或 `update()` 定义代表性 candidates；复现原 constrained selection | 一张 log-response comparison table；少量对照 diagnostic panels | 复杂 models 的收益、代价，以及未解决的问题 |
| **5. Return to M0 and simplification** | 复现 optional-predictor comparisons；拟合 `M0 - dist`；计算 nested comparisons | M0 与 reduced models 的 comparison table；M0/final distance-residual comparison | 为什么选择删去 `dist`，同时保留其他重要 terms |
| **6. Final specification and estimates** | 从已拟合的 final model 提取 formula、coefficients、CIs、fit statistics 和 focal contrast | 完整 formula；一张 coefficient table；一张 focal-result table | 最终 model 到底是什么、产出了什么 |
| **7. Final diagnostics** | 集中计算课内 diagnostics 与已有 dependence evidence | 一套完整 final diagnostic figures；一张 influence/VIF summary；简短 limitation comments | 最终 model 的适用范围与剩余问题 |
| **8. Sensitivity, internal validation and session information** | 必要的 final sensitivity refits；复用原 validation split；`sessionInfo()` | 简短 sensitivity/validation tables；运行环境 | 主要结论的稳定性与可复现性 |

Section 2–5 按实验发生顺序排列。不要把后来选择的 formula 写成一开始就已经确定的 specification。[1]

## 4. 具体保留哪些实验

### 4.1 Initial model → M0

保留四个决定对应的计算：

1. **Initial influence check**：完整样本与原有 top-Cook's-distance deletion sensitivity 的比较。原始记录没有足够证据支持将这些 offers 当作错误删除，main analysis 继续使用完整 eligible sample。[1]
2. **Predictor forms**：保留 log metro、rating quadratics、bedroom grouping 等实际测试的 candidate definitions，用一个小表集中结果；详细 plots 只展示真正支持决定的比较。
3. **Response transformation**：保留 raw、square-root、log 和原 Box–Cox candidate 的拟合与必要 diagnostics。展示用于决定 log response 的原 Box–Cox evidence，而不是只保留最终 `log()`。
4. **M0 formation**：保留 attraction linear/log/quadratic 的比较以及最终 M0 formula。9、93、13 等 centering constants 必须与原实验一致；一行注释说明出处，不重新寻找一套新的 constants。

不同 response scales 的 ordinary RSS、RSE、R²、adjusted R²、AIC 或 BIC 不应直接混在一起排序。Transformation 的选择主要由相应 diagnostics、原 Box–Cox procedure 和 research interpretation 支持；采用不同 response 时，interaction 的 interpretation 也要相应改变。

### 4.2 M0 之后的代表性 extensions

以下 models 在同一张 experiment index 中保留名称、来源、exact formula change 和实验目的。实际公式应从历史代码恢复，不能仅根据 coefficient count 推测。[1]

| Model / experiment | 最小保留内容 |
|---|---|
| **M0** | 所有 log-response comparisons 的 baseline |
| **M6** | Restaurant accessibility 和 city-specific coordinate slopes 的扩展 |
| **R3-I** | 原 constrained candidate set、selection criterion，以及 log restaurant / room-specific capacity specification |
| **M130** | 更灵活的 location、coordinate 和 capacity adjustments |
| **M139** | 在 M130 上加入 `city × day_type × room_type`，展示 city-specific contrasts |
| **Joint Box–Cox experiment** | 单独的小表或 panels，记录 tail 与 variance diagnostics 的 trade-off |
| **Model A** | 回到 M0 后增加 city-specific distance slopes 的方向 |
| **Model B** | 回到 M0 后增加 log restaurant accessibility 和 room-specific capacity slopes 的方向 |
| **91-coefficient model** | 后续复杂 specification，作为返回 M0 前的重要比较 |

Intermediate candidates 不必各占一个 subsection。若它们属于同一个明确的 candidate set，可以通过短循环统一拟合，并把结果合并进 comparison table。为证明 constrained selection 的过程，保留原 search scope 与 selection rule；只重新拟合被选中的 formula 不足以复现 selection。

WLS、robust regression、GLS 等已排除在 course-only final analysis 之外的探索，仅在 experiment index 留一句 scope note 和 archive reference，不加入主要执行链。[1]

### 4.3 Comparison table 的统一格式

同 response、同 observations 的主要 comparison table 建议使用：

`Model | Formula change | n | k | Adjusted R² | RSE | AIC | BIC | Focal estimate | Ordinary 95% CI`

- `k` 明确指包含 intercept 的 regression coefficient count；不要与 AICc 中包括 variance parameter 的参数数量混用。
- Nested partial F-tests 单独放在需要支持增删决定的行或小表中。比较必须使用相同 observations、相同 response，并满足 nesting；factor 和 interaction 通常按 block 检验。
- M139 的 estimand 是 city-specific contrasts，不应在 focal column 中把一个 reference-city coefficient 当作原来的 common contrast；另给一个小表即可。
- 若引用 prediction improvement，必须使用同一个 archived split，并由各自的 training fit 计算；不要将 full-data fit 和 validation fit 混在同一列。

## 5. M0 → final model：需要单独留下的证据

至少保留 M0、`M0 - dist`、`M0 - host_is_superhost` 和 `M0 - metro_dist` 的 optional-predictor comparison，随后明确选定 `M0 - dist`。保留 research interaction、interaction hierarchy，以及 Part 1 prespecified adjustments 的理由可以各用一行 comment 表达。[2][3]

下面是已归档结果的 **reproduction targets**，不是本次重新拟合的结果。真正的 Rmd 必须从 model objects 计算输出。[2][3]

| Quantity | M0 | Final: M0 − dist |
|---|---:|---:|
| Observations | 51,341 | 51,341 |
| Coefficients, including intercept | 46 | 45 |
| Adjusted R² | 0.687348 | 0.687315 |
| Focal estimated contrast | +0.222% | +0.219% |
| Ordinary 95% CI | [−1.093%, +1.555%] | [−1.097%, +1.552%] |

另外输出 `dist` 的 partial F-test、partial R²，以及 AIC/AICc/BIC 的比较。归档结果为 ordinary p = 0.0106、partial R² = 0.0127%；AIC/AICc 偏向 M0，BIC 偏向 reduced model。[2]

推荐的短注释：

```r
# Remove the common city-centre distance slope for parsimony.
# Its contribution is small; the focal estimate and diagnostics change little.
```

这里不能写成 “dist was insignificant”。同时用一行注明：删除后不再直接调整共同的 city-centre distance slope。[2]

## 6. Final model 应展示的内容

### 6.1 Exact specification

最终输出完整 formula，并说明 natural log response、factor reference levels、bedroom groups 和 metro distance units。[2]

```r
log(realSum) ~
  city * day_type + city * room_type + day_type * room_type +
  person_capacity + bedroom_group +
  cleanliness_rating + I((cleanliness_rating - 9)^2) +
  guest_satisfaction_overall + I((guest_satisfaction_overall - 93)^2) +
  host_is_superhost + host_portfolio + metro_dist +
  attr_index_norm + I((attr_index_norm - 13)^2)
```

Reference levels 沿用 Amsterdam、weekdays、Private room、Studio、Non-Superhost、Single offer。打印一次完整 coefficient table，包含 Estimate、SE、t、p 和 ordinary 95% CI。另用一个短表给出 `n`、model rank、residual df、RSS、RSE、R² 和 adjusted R²，避免再打印多份重复的 `summary()`。[2]

Focal result 从 `day_type:room_type` coefficient 和对应 CI 计算 `100 * (exp(beta) - 1)`；两端 CI 同样转换。这是两类 room types 的 weekend-to-weekday **geometric mean price ratios 的相对差异**，不能写成 arithmetic mean price difference。[2]

### 6.2 Final diagnostics 的精简布局

| 检查方向 | 保留输出 |
|---|---|
| Mean structure / linearity | Residuals versus fitted；必要的 residuals-versus-predictor panels；`dist` 在各 city 内的 residual profiles |
| Constant variance | Scale–Location；按 city、room type 或 bedroom group 汇总 residual spread 的短表 |
| Normality | 完整 Normal Q–Q plot，必须保留 upper tail |
| Uncorrelated errors | 数据来源的一行说明；已有 proxy-pair matching rule 与 residual correlation 的短表 |
| Additional course conditions | Observed versus fitted response；底层 numerical predictors 的 pairs plot，显示基本关系 |
| Multicollinearity | Model rank 和精简 VIF/GVIF output，明确 coding 和 reported quantity |
| Outliers, leverage and influence | Standardized residuals、leverage、Cook's distance、DFFITS、DFBETAS 的 thresholds、flag counts、maxima 和关键 row IDs；配一组必要的 influence plots |

Influence thresholds 沿用课内约定，并根据实际 `n` 和 `k` 计算。DFBETAS 同时关注 overall screen 和 focal interaction；flag 不直接等于应删除的 observation。含 interactions 的 VIF 较高也不自动构成删除 main effects 的理由。[2]

每组 plots 后只留一行观察。例如：

```r
# The upper Q-Q tail remains heavy after the log transformation.
# Similar residuals in proxy pairs suggest dependence; listing IDs are unavailable.
```

Proxy pairs 不能当作已经验证的同一 listing。数据的 row order 也不能直接当作时间。Observed-versus-fitted 与 pairs plots 提供线索，不足以单独证明所有 assumptions 成立。[2]

## 7. 怎样使代码保持 minimal

1. **一次 data preparation。** 将 exclusions、factor levels、derived columns 集中完成。保留 source-file / row identifiers，检查 missing values 和 transformation domains；可比 models 使用完全相同的 rows，避免 `lm()` 静默改变样本。
2. **一次 model fitting。** 通过明确 formulas 和 `update()` 生成 candidates。后续 tables、plots、contrasts 都读取同一份 model object，不为每种输出重复拟合。
3. **两三个短 helper functions 足够。** 可复用 fit-statistics extraction、focal-contrast extraction、diagnostic plotting；避免为此建立通用分析 framework。
4. **计算与展示分开。** Candidates 可以集中拟合，只有主 comparison table 和关键 figures 被打印。Final coefficients 只完整展示一次。
5. **输出由代码生成。** 不手填 coefficients、p-values、CIs 或 comparison metrics，不以导入旧 CSV / screenshot 代替核心计算。
6. **保留会改变决定的证据。** Initial、transformed baseline、代表性 extension、final 应有对照 diagnostics；其他 models 不再各画一整套相同 plots。两阶段图形使用一致的处理规则，并明确 response units。
7. **Short comments，清晰名称。** 使用 `m_initial`、`m0`、`m6`、`m130`、`m139`、`m91`、`m_final`；每组实验一至两行 comments，不逐行解释 R syntax。

例如，已有 `m0` 后，final fitting 与 nested comparison 只需：

```r
# Compare the transformed baseline with the reduced final specification.
m_final <- update(m0, . ~ . - dist)
anova(m_final, m0)
AIC(m0, m_final)
BIC(m0, m_final)
```

AICc 若保留，应统一使用包含 residual variance parameter 的定义。Main diagnostic plots 不截去重要的 tail；如使用 zoomed panel，应同时提供 full-range evidence 并标注。

## 8. Sensitivity 与 validation 如何控制篇幅

Final sensitivity 只保留已经影响解释的几次 refits，例如删除 top influential offers 后 focal estimate / CI 的变化，用一个小表呈现，main fit 仍保留全部 eligible offers。[2]

Internal validation 复用已归档的 coordinate-grouped split 和相同预处理，不另造新 split。由于 model development 已使用完整数据，这部分要标作 **retrospective internal validation**；不能重新命名成独立、未接触的 final test set。保留简短的 training / held-out MSE table 即可，若同时展示 RMSE，明确单位为 log-price units。[2]

结尾三至四行 comments 交代：remaining unequal variance、heavy upper tail、local mean patterns、possible dependence，以及 ordinary inference 的 limitations。CI 包含 zero 不等于证明两类 room effects 完全相同；common contrast 也不等于各 city 的 contrasts 相同。[2]

## 9. 实际整理顺序与完成标准

### 整理顺序

1. 根据 experimental history 建立 model index，找回每个保留 model 的 exact formula、data version 和 archived source。早期 Step 4–7 的代码可从 history 中注明的 Git commit 恢复。[1]
2. 从原有 minimal Rmd 提取 data import 与 coding；按 Part 2 decisions 加入 transformations，删除重复 data preparation 和无关图形。[4]
3. 按 Section 2–5 组织 fitting code；把 candidate outputs 合并成统一 tables，并复现原 constrained selection。
4. 接上 final specification、focal result、完整 diagnostics、必要 sensitivity 和原 validation split。
5. 在 fresh R session 从原始 CSV 完整 render 一次，核对 sample size、model rank、主要 fit statistics、focal result 和图形。

### 完成标准

- Rmd 无需已有 `.RData`、`.GlobalEnv` objects 或预先保存的 fitted models，能够按顺序运行。
- All model comparisons 可追溯到 exact formulas、response scale 和分析 rows。
- 能复现 51,341 observations、45 coefficients，以及归档 final results；若不一致，先定位原因，再解释任何必要的修正。
- 能从输出看清 log transformation 的收益、复杂 extensions 的真实收益与 limitations，以及删去 `dist` 的 trade-off。
- Final model 的重要 diagnostics 全部保留；图形来自本次运行，普通 warnings 在整理阶段得到检查。
- 保留相对路径、必要 packages、原 split/seed 和 `sessionInfo()`；最终提交 format 按 handout 核对。
- 文字以短 comments 为主，不重复写实验长报告。

## Sources

[1] [Experimental history](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/7e37cd93d73141f6db9ac70b8bfa00fce070672c/project-part2-stage-work/STA302_Experimental_log.md).

[2] [Final model diagnostics](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/7e37cd93d73141f6db9ac70b8bfa00fce070672c/project-part2-stage-work/STA302_Final_Model_Diagnostics.md) and [final specification](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/7e37cd93d73141f6db9ac70b8bfa00fce070672c/project-part2-stage-work/final_model.md).

[3] [M0 optional-predictor review](https://chatgpt.com/library?file_id=libfile_fde3_f-52a58bddd7bc8191abe669f219499825_36fd1a7537588191891968691bf984ee&account_id=personal).

[4] [Existing Part 1 minimal Rmd](https://github.com/SKEla4ever/STA302_Airbnb_Project/blob/7e37cd93d73141f6db9ac70b8bfa00fce070672c/project_part1_final/part1_model_minimal.Rmd).
