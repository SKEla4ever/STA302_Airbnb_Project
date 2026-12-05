# Step 7.1 selected working model, using the processed Step 7 offers.
prepare_m6_offers <- function(offers) {
  factor_levels <- list(
    city = c("amsterdam", "athens", "barcelona", "berlin", "budapest", "lisbon",
             "london", "paris", "rome", "vienna"),
    day_type = c("weekdays", "weekends"),
    room_type = c("Private room", "Entire home/apt"),
    host_is_superhost = c("Non-Superhost", "Superhost"),
    host_portfolio = c("Single offer", "2-4 offers", "5+ offers")
  )
  numeric_inputs <- c("realSum", "person_capacity", "bedrooms", "cleanliness_rating",
                      "guest_satisfaction_overall", "dist", "metro_dist",
                      "attr_index_norm", "rest_index_norm", "lng", "lat")
  stopifnot(all(c(numeric_inputs, names(factor_levels)) %in% names(offers)),
            all(is.finite(as.matrix(offers[numeric_inputs]))), all(offers$realSum > 0))
  offers$bedroom_group <- factor(pmin(offers$bedrooms, 3), levels = 0:3,
                                 labels = c("Studio", "1", "2", "3+"))
  factor_levels$bedroom_group <- levels(offers$bedroom_group)
  for (name in names(factor_levels)) {
    x <- factor(offers[[name]], levels = factor_levels[[name]])
    if (anyNA(x)) stop("Missing or unexpected category in ", name)
    contrasts(x) <- contr.treatment(levels(x))
    offers[[name]] <- x
  }
  offers$lng_c <- offers$lng - ave(offers$lng, offers$city, FUN = mean)
  offers$lat_c <- offers$lat - ave(offers$lat, offers$city, FUN = mean)
  offers
}

m6_formula <- log(realSum) ~
  city * day_type + city * room_type + day_type * room_type +
  person_capacity + bedroom_group +
  cleanliness_rating + I((cleanliness_rating - 9)^2) +
  guest_satisfaction_overall + I((guest_satisfaction_overall - 93)^2) +
  host_is_superhost + dist + metro_dist +
  attr_index_norm + I((attr_index_norm - 13)^2) + host_portfolio +
  rest_index_norm + lng_c + lat_c + city:lng_c + city:lat_c

m6_summary <- function(model) {
  target <- "day_typeweekends:room_typeEntire home/apt"
  estimate <- unname(coef(model)[target])
  interval <- as.numeric(confint(model, parm = target, level = 0.95))
  data.frame(n = nobs(model), rank = model$rank,
             adjusted_r2 = summary(model)$adj.r.squared, aic = AIC(model),
             ratio_of_ratios = exp(estimate), difference_pct = 100 * expm1(estimate),
             lower_pct = 100 * expm1(interval[1]), upper_pct = 100 * expm1(interval[2]))
}

if (sys.nframe() == 0L) {
  args <- commandArgs(trailingOnly = TRUE)
  if (length(args) != 1L) stop("Usage: Rscript model.R /path/to/part1_offers.csv")
  offers <- prepare_m6_offers(read.csv(args[[1]], stringsAsFactors = FALSE))
  m6 <- lm(m6_formula, data = offers, na.action = na.fail)
  stopifnot(m6$rank == length(coef(m6)), nobs(m6) == nrow(offers))
  print(m6_summary(m6), row.names = FALSE, digits = 9)
}
