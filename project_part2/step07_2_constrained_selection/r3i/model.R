# Step 7.2 selected working model. Source or run from the repository root.
# Sourcing defines the preparation, formula and summary helpers without fitting.
.r3i_m6_source_path <- file.path(
  "project_part2", "step07_1_manual_combinations", "m6", "model.R"
)
if (!file.exists(.r3i_m6_source_path)) {
  stop("Run or source r3i/model.R from the repository root so the M6 handoff is available.")
}
source(.r3i_m6_source_path, local = TRUE)
rm(.r3i_m6_source_path)

prepare_r3i_offers <- function(offers) {
  if (!("rest_index_norm" %in% names(offers))) {
    stop("Missing required column: rest_index_norm")
  }
  restaurant <- offers$rest_index_norm
  if (!is.numeric(restaurant) || any(!is.finite(restaurant)) || any(restaurant <= 0)) {
    stop("rest_index_norm must contain only positive, finite numeric values.")
  }
  prepare_m6_offers(offers)
}

# Preserve M6's factor references, existing adjustment terms and city slopes.
# R3 uses log restaurant alone; R3-I also adds the room-specific capacity slope.
r3i_formula <- update(
  m6_formula,
  . ~ . - rest_index_norm + log(rest_index_norm) + room_type:person_capacity
)

r3i_summary <- function(model) {
  target <- "day_typeweekends:room_typeEntire home/apt"
  stopifnot(inherits(model, "lm"), target %in% names(coef(model)),
            model$rank == length(coef(model)))
  model_summary <- summary(model)
  estimate <- unname(coef(model)[target])
  se <- unname(model_summary$coefficients[target, "Std. Error"])
  interval <- as.numeric(confint(model, parm = target, level = 0.95))
  data.frame(
    n = nobs(model), rank = model$rank,
    sse = deviance(model), rse = model_summary$sigma,
    adjusted_r2 = model_summary$adj.r.squared, aic = AIC(model), bic = BIC(model),
    focal_log = estimate, focal_se = se,
    ci_low_log = interval[1], ci_high_log = interval[2],
    ratio_of_ratios = exp(estimate),
    ci_low_ratio = exp(interval[1]), ci_high_ratio = exp(interval[2]),
    focal_pct = 100 * expm1(estimate),
    ci_low_pct = 100 * expm1(interval[1]), ci_high_pct = 100 * expm1(interval[2])
  )
}

if (sys.nframe() == 0L) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) != 1L) {
    stop(paste(
      "Usage from the repository root:",
      "Rscript project_part2/step07_2_constrained_selection/r3i/model.R",
      "/path/to/part1_offers.csv"
    ))
  }
  offers <- prepare_r3i_offers(read.csv(args[[1]], stringsAsFactors = FALSE))
  r3i <- lm(r3i_formula, data = offers, na.action = na.fail)
  stopifnot(r3i$rank == length(coef(r3i)), nobs(r3i) == nrow(offers))
  print(r3i_summary(r3i), row.names = FALSE, digits = 12)
}
