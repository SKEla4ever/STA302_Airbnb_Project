# Descriptive checks for raw metro distance in the fitted R3-I model.
plot_metro_profiles <- function(profiles, path) {
  bands <- unique(profiles$metro_band_km)
  cities <- unique(profiles$city)
  x <- match(profiles$metro_band_km, bands)
  y <- length(cities) + 1L - match(profiles$city, cities)
  means <- profiles$mean_residual_log
  observed <- is.finite(means)
  sparse <- profiles$n > 0 & profiles$n < 30
  colors <- colorRampPalette(c("#8EB8D8", "#F7F7F2", "#EBA879"))(101)
  limit <- max(.05, ceiling(max(abs(means[observed])) / .05) * .05)
  fill <- rep("#E6E6E3", length(x))
  fill[observed] <- colors[1L + round(50 * (1 + means[observed] / limit))]

  pdf(path, width = 9, height = 7.4, family = "Helvetica", useDingbats = FALSE)
  on.exit(dev.off())
  par(mar = c(3.7, 6.8, 5.5, .8), xaxs = "i", yaxs = "i", family = "Helvetica")
  plot.new()
  plot.window(c(.5, length(bands) + .5), c(.5, length(cities) + .5))
  rect(x - .49, y - .48, x + .49, y + .48, col = fill, border = NA)
  rect(x[sparse] - .47, y[sparse] - .45, x[sparse] + .47, y[sparse] + .45,
       border = "#555555", lty = 2)
  text(x[observed], y[observed] + .14, sprintf("%+.3f", means[observed]), font = 2)
  text(x[observed], y[observed] - .19,
       paste0("n = ", format(profiles$n[observed], big.mark = ",", trim = TRUE)), cex = .75)
  text(x[!observed], y[!observed], "No offers", cex = .85)
  axis(2, at = seq_along(cities), labels = rev(tools::toTitleCase(cities)),
       las = 1, tick = FALSE, gap.axis = -.5)
  axis(3, at = seq_along(bands), labels = c("<0.10", "0.10 to <0.25", "0.25 to <0.50",
       "0.50 to <1", "1 to <2", "2 or more"), tick = FALSE, line = -.5, cex.axis = .92)
  mtext("R3-I mean log-price residual by distance to metro", 3, line = 3.4,
        adj = 0, font = 2, cex = 1.35)
  mtext("Distance to the nearest station (km)", 3, line = 1.6, adj = 0)
  mtext("Blue cells indicate lower observed log prices than fitted. Orange cells indicate higher log prices.",
        1, line = .9, adj = 0, cex = .84)
  mtext("Dashed borders mark cells with fewer than 30 offers.", 1, line = 2.1, adj = 0, cex = .84)
}

review_metro <- function(data, fit, output_dir) {
  distance <- data$metro_dist
  stopifnot(identical(rownames(model.frame(fit)), rownames(data)),
            all(is.finite(distance) & distance > 0))

  # Fixed physical distances in km give near-station bins the same meaning in every city.
  band <- cut(distance, breaks = c(0, .10, .25, .50, 1, 2, Inf), right = FALSE,
              labels = c("[0,0.10)", "[0.10,0.25)", "[0.25,0.50)", "[0.50,1)",
                         "[1,2)", "[2,Inf)"))
  groups <- c(list(pooled = seq_len(nrow(data))), split(seq_len(nrow(data)), data$city))
  residual_log <- residuals(fit)
  residual_std <- rstandard(fit)
  profiles <- do.call(rbind, lapply(names(groups), function(city) {
    rows <- groups[[city]]
    do.call(rbind, lapply(levels(band), function(label) {
      ix <- rows[band[rows] == label]
      count <- length(ix)
      data.frame(city = city, metro_band_km = label, n = count,
                 mean_metro_km = if (count) mean(distance[ix]) else NA_real_,
                 mean_residual_log = if (count) mean(residual_log[ix]) else NA_real_,
                 sd_residual_log = sd(residual_log[ix]),
                 mean_standardized_residual = if (count) mean(residual_std[ix]) else NA_real_)
    }))
  }))
  stopifnot(sum(profiles$n[profiles$city == "pooled"]) == nrow(data),
            sum(profiles$n[profiles$city != "pooled"]) == nrow(data))

  # Use the same transformations as the model. City rows remove between-city variation.
  location <- data.frame(dist = data$dist, attr_index_norm = data$attr_index_norm,
                         attr_centered_squared = (data$attr_index_norm - 13)^2,
                         log_rest_index_norm = log(data$rest_index_norm),
                         lng_c = data$lng_c, lat_c = data$lat_c)
  overlap <- do.call(rbind, lapply(names(groups), function(city) {
    rows <- groups[[city]]
    data.frame(city = city, n = length(rows), location_term = names(location),
               pearson_r_with_metro_dist = as.numeric(cor(distance[rows], location[rows, ])))
  }))
  write.csv(profiles, file.path(output_dir, "metro_residual_profiles.csv"), row.names = FALSE)
  write.csv(overlap, file.path(output_dir, "metro_location_overlap.csv"), row.names = FALSE)
  figure_dir <- file.path(dirname(output_dir), "figures")
  dir.create(figure_dir, recursive = TRUE, showWarnings = FALSE)
  plot_metro_profiles(profiles, file.path(figure_dir, "metro_residual_profiles.pdf"))
}
