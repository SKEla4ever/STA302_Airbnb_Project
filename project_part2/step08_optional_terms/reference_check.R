# Run after sourcing the pinned Step 7.2 R3-I handoff from the project root.
verify_reference <- function(data, fit, csv_path, output_dir) {
  published <- read.csv(file.path("project_part2", "step07_2_constrained_selection",
                                  "tables", "catalog_comparison.csv"),
                        stringsAsFactors = FALSE)
  ref <- published[published$model_id == "R3-I", , drop = FALSE]
  stopifnot(nrow(ref) == 1L, inherits(fit, "lm"))
  checks <- list()
  check <- function(metric, expected, observed, tolerance = NA_real_) {
    error <- if (is.na(tolerance)) NA_real_ else abs(observed - expected)
    passed <- if (is.na(tolerance)) {
      identical(as.character(expected), as.character(observed))
    } else {
      is.finite(error) && error <= tolerance
    }
    display <- function(x) if (is.numeric(x)) sprintf("%.16g", x) else as.character(x)
    checks[[metric]] <<- data.frame(metric = metric, expected = display(expected),
                                    observed = display(observed), absolute_error = error,
                                    tolerance = tolerance, passed = passed,
                                    stringsAsFactors = FALSE)
  }

  check("processed_csv_md5", "f7d6b14e061b29e3f19a88412b20d4e5",
        unname(tools::md5sum(csv_path)))
  keys <- c("source_file", "source_row_index", "analysis_row")
  csv_columns <- names(read.csv(csv_path, nrows = 0L))
  source_keys <- read.csv(csv_path, stringsAsFactors = FALSE,
                          colClasses = ifelse(csv_columns %in% keys, NA_character_, "NULL"))
  frame <- model.frame(fit)
  check("analysis_row_is_original_sequence", TRUE,
        identical(data$analysis_row, seq_len(nrow(data))))
  check("source_file_and_row_unique", TRUE,
        !anyNA(data[keys]) && !anyDuplicated(data[c("source_file", "source_row_index")]))
  check("source_keys_match_pinned_order", TRUE,
        all(vapply(keys, function(k) identical(source_keys[[k]], data[[k]]), logical(1))))
  check("source_file_matches_city_and_day", TRUE,
        all(data$source_file == paste0(data$city, "_", data$day_type, ".csv")))
  check("fitted_rows_in_source_order", TRUE, identical(row.names(frame), row.names(data)))
  check("fitted_log_response_in_source_order", TRUE,
        identical(as.numeric(model.response(frame)), log(data$realSum)))
  check("bedroom_group_matches_source", TRUE,
        all(as.character(data$bedroom_group) == c("Studio", "1", "2", "3+")[
          pmin(data$bedrooms, 3) + 1L]))

  expected_levels <- list(
    city = c("amsterdam", "athens", "barcelona", "berlin", "budapest",
             "lisbon", "london", "paris", "rome", "vienna"),
    day_type = c("weekdays", "weekends"), room_type = c("Private room", "Entire home/apt"),
    host_is_superhost = c("Non-Superhost", "Superhost"),
    host_portfolio = c("Single offer", "2-4 offers", "5+ offers"),
    bedroom_group = c("Studio", "1", "2", "3+")
  )
  for (field in names(expected_levels)) {
    lv <- expected_levels[[field]]
    check(paste0(field, "_levels"), paste(lv, collapse = " | "),
          paste(fit$xlevels[[field]], collapse = " | "))
    check(paste0(field, "_treatment_coding"), TRUE,
          identical(fit$contrasts[[field]], contr.treatment(lv)))
  }
  for (field in c("lng", "lat")) {
    centered <- data[[paste0(field, "_c")]]
    city_means <- tapply(data[[field]], data$city, mean)
    expected <- data[[field]] - unname(city_means[as.character(data$city)])
    check(paste0(field, "_within_city_centering_max_error"), 0,
          max(abs(centered - expected)), 1e-12)
    check(paste0(field, "_max_abs_centered_city_mean"), 0,
          max(abs(tapply(centered, data$city, mean))), 1e-12)
  }

  # R can reverse the displayed operands of an interaction during formula updates.
  term_set <- function(f) {
    labels <- attr(terms(f), "term.labels")
    sort(vapply(strsplit(labels, ":", fixed = TRUE),
                function(x) paste(sort(x), collapse = ":"), character(1)))
  }
  check("terms_match_step72_formula", TRUE,
        identical(term_set(formula(fit)), term_set(as.formula(ref$formula))))
  check("full_rank", TRUE, fit$rank == length(coef(fit)) && !anyNA(coef(fit)))
  check("coefficient_count", ref$rank, length(coef(fit)), 0)
  check("residual_df", ref$n - ref$rank, df.residual(fit), 0)
  actual <- r3i_summary(fit)
  for (name in c("n", "rank", "sse", "rse", "adjusted_r2", "aic", "bic",
                 "focal_log", "focal_se", "ci_low_log", "ci_high_log",
                 "ratio_of_ratios", "focal_pct", "ci_low_pct", "ci_high_pct")) {
    tolerance <- switch(name, n = 0, rank = 0, sse = 1e-7, aic = 1e-7,
                        bic = 1e-7, 1e-10)
    check(name, ref[[name]], actual[[name]], tolerance)
  }
  result <- do.call(rbind, unname(checks))
  write.csv(result, file.path(output_dir, "reference_check.csv"),
            row.names = FALSE, na = "")
  if (!all(result$passed)) {
    stop("R3-I reference checks failed: ", paste(result$metric[!result$passed], collapse = ", "))
  }
  invisible(result)
}
