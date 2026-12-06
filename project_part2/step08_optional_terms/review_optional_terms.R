# From the repository root: Rscript project_part2/step08_optional_terms/review_optional_terms.R
# Optional arguments: processed CSV path, then output tables directory.
args <- commandArgs(trailingOnly = TRUE)
if (length(args) > 2L) stop("Expected at most a CSV path and an output tables directory.")
step <- file.path("project_part2", "step08_optional_terms")
csv_path <- if (length(args)) args[[1]] else "project_part1_final/data/processed/part1_offers.csv"
output_dir <- if (length(args) == 2L) args[[2]] else file.path(step, "tables")

source("project_part2/step07_2_constrained_selection/r3i/model.R")
source(file.path(step, "reference_check.R"))
source(file.path(step, "metro_review.R"))
source(file.path(step, "superhost_review.R"))

offers <- prepare_r3i_offers(read.csv(csv_path, stringsAsFactors = FALSE))
full <- lm(r3i_formula, data = offers, na.action = na.fail)
dir.create(output_dir, recursive = TRUE, showWarnings = FALSE)
checks <- verify_reference(offers, full, csv_path, output_dir)
review_metro(offers, full, output_dir)
review_superhost(offers, full, output_dir)

# Audit the manually reviewed blocks against every column of the reference design.
design <- model.matrix(full)
term_labels <- c("(Intercept)", attr(terms(full), "term.labels"))
column_terms <- term_labels[attr(design, "assign") + 1L]
normalize_term <- function(x) {
  unname(vapply(strsplit(gsub(" ", "", x, fixed = TRUE), ":", fixed = TRUE),
                function(parts) paste(sort(parts), collapse = ":"), character(1)))
}
review <- read.csv(file.path(step, "tables", "term_review.csv"), stringsAsFactors = FALSE)
blocks <- lapply(strsplit(review$terms, " | ", fixed = TRUE), normalize_term)
reviewed <- unlist(blocks, use.names = FALSE)
columns <- normalize_term(column_terms)
stopifnot(!anyDuplicated(reviewed), setequal(reviewed, columns),
          all(vapply(blocks, function(b) sum(columns %in% b), integer(1)) ==
                review$coefficient_count),
          identical(review$terms[review$disposition == "candidate"], "metro_dist"))

# Freeze the new specification without fitting the reduced response model.
no_metro <- update(formula(full), . ~ . - metro_dist)
reduced_design <- model.matrix(no_metro, data = offers)
keep <- colnames(design) != "metro_dist"
stopifnot(identical(colnames(reduced_design), colnames(design)[keep]),
          identical(rownames(reduced_design), rownames(design)),
          all(reduced_design == design[, keep, drop = FALSE]))
formula_text <- function(f) paste(deparse(f, width.cutoff = 500L), collapse = " ")
catalog <- data.frame(
  candidate_id = c("F", "C1"),
  role = c("Fixed R3-I reference", "Admitted reduction"),
  removed_term = c("", "metro_dist"),
  removed_df = c(0L, sum(!keep)),
  expected_coefficients = c(ncol(design), ncol(reduced_design)),
  n = nobs(full),
  exact_formula = c(formula_text(formula(full)), formula_text(no_metro)),
  step9_comparison = c("Full raw-metro reference for C1",
                       "Compare with F and with the matched R3-I-L log-metro sensitivity"),
  stringsAsFactors = FALSE
)
write.csv(catalog, file.path(output_dir, "candidate_catalog.csv"), row.names = FALSE)
cat(sprintf("%d reference checks passed on %s offers. Step 9 catalog: F and C1.\n",
            nrow(checks), format(nobs(full), big.mark = ",")))
