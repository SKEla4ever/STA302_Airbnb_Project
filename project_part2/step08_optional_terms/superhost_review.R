# Describe the Superhost adjustment on the rows used by the full outcome model.
review_superhost <- function(data, fit, output_dir) {
  status <- data$host_is_superhost
  stopifnot(identical(levels(status), c("Non-Superhost", "Superhost")),
            identical(as.character(status), as.character(model.frame(fit)$host_is_superhost)),
            identical(rownames(data), rownames(model.frame(fit))))

  counts <- data.frame(offers = rep.int(1L, nrow(data)),
                       superhost_offers = as.integer(status == "Superhost"))
  city_cells <- aggregate(counts, data[c("city", "day_type", "room_type")], sum)
  pooled_cells <- aggregate(counts, data[c("day_type", "room_type")], sum)
  pooled_cells$city <- "All cities"
  prevalence <- rbind(pooled_cells[names(city_cells)], city_cells)
  prevalence$superhost_pct <- 100 * prevalence$superhost_offers / prevalence$offers
  write.csv(prevalence, file.path(output_dir, "superhost_prevalence.csv"),
            row.names = FALSE)

  # Compare ratings within each portfolio as well as across all offers.
  # The percentages in each portfolio sum to 100 across the two host statuses.
  # A shared profile occurs with both statuses at identical ratings and portfolio.
  profiles <- interaction(data$cleanliness_rating, data$guest_satisfaction_overall,
                          data$host_portfolio, drop = TRUE)
  shared_profile <- ave(counts$superhost_offers, profiles,
                        FUN = function(x) min(x) != max(x))
  portfolio_summary <- function(portfolio) {
    groups <- data.frame(host_portfolio = portfolio, host_is_superhost = status)
    values <- data.frame(mean_cleanliness = data$cleanliness_rating,
                         mean_satisfaction = data$guest_satisfaction_overall,
                         shared_rating_portfolio_profile_pct = 100 * shared_profile)
    means <- aggregate(values, groups, mean)
    n <- aggregate(counts["offers"], groups, sum)
    tab <- merge(n, means, by = names(groups))
    tab$status_pct_within_portfolio <- 100 * tab$offers /
      ave(tab$offers, tab$host_portfolio, FUN = sum)
    tab
  }
  overlap <- rbind(portfolio_summary(rep("All portfolios", nrow(data))),
                   portfolio_summary(data$host_portfolio))
  write.csv(overlap, file.path(output_dir, "superhost_overlap.csv"), row.names = FALSE)
}
