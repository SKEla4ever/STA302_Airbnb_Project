# Base R reproduction of the frozen Step 7.2 catalog. Run from any directory:
#   Rscript reproduce_selection.R [part1_offers.csv] [output_directory]
# The optional output directory receives R-prefixed tables. By default the
# script prints the rankings and checks any Python comparison tables supplied.
# Data provenance: Step 7 revision 1b84118cc1087c3ee50c60cf7a00219d55831e77,
# processed Git blob 7e0512660309b22577aa51ba3534902862270aa1.
# Factor coding and M6 formula: PR #19, 770cf2e2bbad9ac5d8bd2cab6814908e0233ff0e.

args <- commandArgs(trailingOnly = TRUE)
if (length(args) > 2L) stop("Usage: Rscript reproduce_selection.R [processed CSV] [output directory]")
file_arg <- grep("^--file=", commandArgs(), value = TRUE)
here <- dirname(normalizePath(sub("^--file=", "", file_arg)))
root <- file.path(here, "..", "..")
paths <- if (length(args)) args[1] else file.path(root, c(
  "project_part1_final", "STA302_FinalProject_Group199 copy/part1_regression"),
  "data", "processed", "part1_offers.csv")
data_path <- paths[file.exists(paths)][1L]
if (is.na(data_path)) stop("Supply the path to the pinned part1_offers.csv.")
if (unname(tools::md5sum(data_path)) != "f7d6b14e061b29e3f19a88412b20d4e5")
  stop("Input bytes differ from the pinned processed CSV. Check the file and its line endings.")

source(file.path(here, "..", "step07_1_manual_combinations", "m6", "model.R"))
d <- prepare_m6_offers(read.csv(data_path, stringsAsFactors = FALSE))
keys <- d[c("source_file", "source_row_index")]
stopifnot(nrow(d) == 51341L, identical(d$analysis_row, seq_len(nrow(d))),
          !anyNA(keys), !anyDuplicated(keys),
          all(d$source_file == paste0(d$city, "_", d$day_type, ".csv")),
          all(d$metro_dist > 0), all(d$rest_index_norm > 0))
d$rest_c <- d$rest_index_norm - mean(d$rest_index_norm)
stopifnot(all(is.finite(log(d$metro_dist))), all(is.finite(log(d$rest_index_norm))),
          all(is.finite(d$rest_c^2)))
target <- "day_typeweekends:room_typeEntire home/apt"

# All six and only these six primary specifications are legal in catalog_decisions.md.
# The room-by-capacity interaction is the single admitted block. Every
# candidate retains M6's factor levels, city slopes and lower-order terms.
catalog <- expand.grid(room_capacity = c(FALSE, TRUE), restaurant_form = c("R1", "R2", "R3"),
                       KEEP.OUT.ATTRS = FALSE, stringsAsFactors = FALSE)
catalog$model_id <- paste0(catalog$restaurant_form, ifelse(catalog$room_capacity, "-I", ""))
formula_for <- function(restaurant, interaction, log_metro) {
  f <- m6_formula
  if (restaurant == "R2") f <- update(f, . ~ . + I(rest_c^2))
  if (restaurant == "R3") f <- update(f, . ~ . - rest_index_norm + log(rest_index_norm))
  if (interaction) f <- update(f, . ~ . + room_type:person_capacity)
  if (log_metro) f <- update(f, . ~ . - metro_dist + log(metro_dist))
  f
}

fit_one <- function(i, log_metro = FALSE) {
  spec <- catalog[i, ]
  f <- formula_for(spec$restaurant_form, spec$room_capacity, log_metro)
  fit <- lm(f, data = d, na.action = na.fail)
  stopifnot(fit$rank == length(coef(fit)), nobs(fit) == nrow(d),
            identical(row.names(model.frame(fit)), row.names(d)))
  s <- summary(fit)
  estimate <- unname(coef(fit)[target])
  se <- unname(s$coefficients[target, "Std. Error"])
  limits <- estimate + c(-1, 1) * qt(0.975, df.residual(fit)) * se
  data.frame(model_id = paste0(spec$model_id, if (log_metro) "-L" else ""),
             restaurant_form = spec$restaurant_form, room_capacity = spec$room_capacity,
             metro_form = if (log_metro) "log" else "raw",
             formula = paste(deparse(f, width.cutoff = 500L), collapse = " "),
             n = nobs(fit), rank = fit$rank, sse = deviance(fit), rse = s$sigma,
             adjusted_r2 = s$adj.r.squared, aic = AIC(fit), bic = BIC(fit),
             focal_log = estimate, focal_se = se, ci_low_log = limits[1], ci_high_log = limits[2],
             ratio_of_ratios = exp(estimate), focal_pct = 100 * expm1(estimate),
             ci_low_pct = 100 * expm1(limits[1]), ci_high_pct = 100 * expm1(limits[2]))
}

m6 <- fit_one(1L)
stopifnot(m6$model_id == "R1", m6$rank == 67L,
          abs(m6$sse - 5551.983445885987) < 1e-7,
          abs(m6$aic - 31635.8934358488) < 1e-7,
          abs(m6$focal_log - 0.00162586125753131) < 1e-10)
comparison_table <- function(tab) {
  tab$aic_minus_M6 <- tab$aic - m6$aic
  tab$bic_minus_M6 <- tab$bic - m6$bic
  tab$sse_change_pct_vs_M6 <- 100 * (tab$sse / m6$sse - 1)
  tab$focal_change_pp_vs_M6 <- tab$focal_pct - m6$focal_pct
  if (all(tab$metro_form == "raw")) {
    tab$aic_rank <- rank(tab$aic, ties.method = "min")
    tab$bic_rank <- rank(tab$bic, ties.method = "min")
    tab <- tab[order(tab$aic), ]
  }
  tab
}
grid <- comparison_table(rbind(m6, do.call(rbind, lapply(2:nrow(catalog), fit_one))))
stopifnot(nrow(grid) == 6L, setequal(grid$model_id, catalog$model_id))
print_cols <- c("model_id", "n", "rank", "aic", "aic_rank", "bic", "bic_rank",
                "adjusted_r2", "focal_pct", "ci_low_pct", "ci_high_pct")
print(grid[print_cols], row.names = FALSE, digits = 10)

check_numeric <- function(result, published_path, columns) {
  published <- read.csv(published_path, stringsAsFactors = FALSE, check.names = FALSE)
  stopifnot(!anyDuplicated(published$model_id), setequal(result$model_id, published$model_id),
            all(columns %in% names(published)))
  published <- published[match(result$model_id, published$model_id), ]
  for (col in columns) {
    if (!all(is.finite(published[[col]])) || max(abs(result[[col]] - published[[col]])) > 1e-6)
      stop("Mismatch with ", basename(published_path), " for ", col)
  }
  message("Verified ", nrow(result), " rows against ", basename(published_path))
}
numeric_cols <- names(grid)[vapply(grid, is.numeric, logical(1))]
published_path <- file.path(here, "tables", "catalog_comparison.csv")
if (file.exists(published_path)) check_numeric(grid, published_path, numeric_cols)
if (length(args) == 2L) {
  dir.create(args[2], showWarnings = FALSE, recursive = TRUE)
  write.csv(grid, file.path(args[2], "R_catalog_comparison.csv"), row.names = FALSE)
}

# Apply the shortlist rule declared before fitting in catalog_decisions.md.
winner <- grid[which.min(grid$aic), ]
bic_best <- grid$model_id[which.min(grid$bic)]
shortlist <- unique(c("R1", winner$model_id, bic_best))
if (bic_best == winner$model_id) {
  remaining <- grid[grid$room_capacity == winner$room_capacity &
                      grid$restaurant_form != winner$restaurant_form, ]
  shortlist <- unique(c(shortlist, remaining$model_id[which.min(remaining$aic)]))
}
indices <- match(shortlist, catalog$model_id)
stopifnot(length(indices) <= 4L, !anyNA(indices))
sensitivity <- comparison_table(do.call(rbind, lapply(indices, fit_one, log_metro = TRUE)))
sensitivity$raw_model_id <- sub("-L$", "", sensitivity$model_id)
paired <- grid[match(sensitivity$raw_model_id, grid$model_id), ]
for (metric in c("aic", "bic", "sse", "focal_pct")) {
  sensitivity[[paste0(metric, "_minus_matched_raw")]] <- sensitivity[[metric]] - paired[[metric]]
}
sensitivity_path <- file.path(here, "tables", "log_metro_sensitivity.csv")
if (file.exists(sensitivity_path)) {
  sensitivity_cols <- names(sensitivity)[vapply(sensitivity, is.numeric, logical(1))]
  check_numeric(sensitivity, sensitivity_path, sensitivity_cols)
}
message("Shortlist log-metro sensitivity")
print(sensitivity[c("model_id", "n", "rank", "aic", "aic_minus_matched_raw", "focal_pct",
                    "focal_pct_minus_matched_raw", "ci_low_pct", "ci_high_pct")],
      row.names = FALSE, digits = 10)
if (length(args) == 2L)
  write.csv(sensitivity, file.path(args[2], "R_log_metro_sensitivity.csv"), row.names = FALSE)
