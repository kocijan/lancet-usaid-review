library(fixest)

df <- read.csv("data/flattened_data/non_high_income_data.csv")

# 1. Reproduce existing results and print summaries
models_pois <- list(
  continuous = feglm(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), family = poisson(), data = df),
  binned_year = feglm(all_cause_deaths ~ is_q2_by_year + is_q3_by_year + is_q4_by_year | location_name, offset = ~log(population), family = poisson(), data = df),
  binned_overall = feglm(all_cause_deaths ~ is_q2_overall + is_q3_overall + is_q4_overall | location_name, offset = ~log(population), family = poisson(), data = df)
)

models_nb2 <- list(
  continuous = fenegbin(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), data = df),
  binned_year = fenegbin(all_cause_deaths ~ is_q2_by_year + is_q3_by_year + is_q4_by_year | location_name, offset = ~log(population), data = df),
  binned_overall = fenegbin(all_cause_deaths ~ is_q2_overall + is_q3_overall + is_q4_overall | location_name, offset = ~log(population), data = df)
)

print("--- TASK 1: REPRODUCE BASELINE REGRESSIONS ---")
for (name in names(models_pois)) {
  cat(sprintf("\n--- Model: %s (Poisson) ---\n", name))
  print(summary(models_pois[[name]]))
  cat(sprintf("Log-Likelihood: %f\n", as.numeric(logLik(models_pois[[name]]))))

  cat(sprintf("\n--- Model: %s (Negative Binomial) ---\n", name))
  print(summary(models_nb2[[name]]))
  cat(sprintf("Log-Likelihood: %f\n", as.numeric(logLik(models_nb2[[name]]))))
}

# 2. Diagnostics Sequence
models_nb1 <- list(
  continuous = feglm(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), family = quasipoisson(), data = df),
  binned_year = feglm(all_cause_deaths ~ is_q2_by_year + is_q3_by_year + is_q4_by_year | location_name, offset = ~log(population), family = quasipoisson(), data = df),
  binned_overall = feglm(all_cause_deaths ~ is_q2_overall + is_q3_overall + is_q4_overall | location_name, offset = ~log(population), family = quasipoisson(), data = df)
)

results_table <- data.frame(
  Model = character(),
  Specification = character(),
  Metric = character(),
  Value = character(),
  stringsAsFactors = FALSE
)

add_result <- function(model_name, spec, metric, val) {
  results_table <<- rbind(results_table, data.frame(Model = model_name, Specification = spec, Metric = metric, Value = as.character(val)))
}

print("--- TASK 2 & 3: DISPERSION TESTS ---")
for (name in names(models_pois)) {
  pois <- models_pois[[name]]
  nb1 <- models_nb1[[name]]
  nb2 <- models_nb2[[name]]

  # Log-likelihoods
  ll_pois <- as.numeric(logLik(pois))
  ll_nb2 <- as.numeric(logLik(nb2))

  # LR Boundary Test
  T_stat <- 2 * (ll_nb2 - ll_pois)
  p_val_lr <- 0.5 * pchisq(T_stat, df = 1, lower.tail = FALSE)

  add_result(name, "Poisson vs NB2", "LR Test Statistic T", round(T_stat, 4))
  add_result(name, "Poisson vs NB2", "LR Test p-value", format.pval(p_val_lr, digits = 4))

  # Poisson Deviance and df
  n <- nobs(pois)
  k <- length(coef(pois)) + length(unique(df$location_name))
  df_resid <- n - k

  dev_pois <- deviance(pois)
  ratio_pois <- dev_pois / df_resid
  p_val_gof_pois <- pchisq(dev_pois, df = df_resid, lower.tail = FALSE)

  add_result(name, "Poisson", "Deviance", round(dev_pois, 4))
  add_result(name, "Poisson", "Deviance/df", round(ratio_pois, 4))
  add_result(name, "Poisson", "Goodness-of-fit p-value", format.pval(p_val_gof_pois, digits = 4))

  # Pearson Chi-sq & phi
  y <- pois$y
  mu <- pois$fitted.values
  pearson_chi_sq <- sum((y - mu)^2 / mu)
  phi <- pearson_chi_sq / df_resid

  add_result(name, "Poisson", "Pearson Chi-sq", round(pearson_chi_sq, 4))
  add_result(name, "Poisson", "Dispersion phi", round(phi, 4))

  # NB1 Deviance
  dev_nb1 <- deviance(nb1)
  ratio_nb1 <- dev_nb1 / df_resid
  add_result(name, "NB1 (Quasi-Poisson)", "Deviance", round(dev_nb1, 4))
  add_result(name, "NB1 (Quasi-Poisson)", "Deviance/df", round(ratio_nb1, 4))
  dispersion_nb1 <- summary(nb1)$dispersion
  add_result(name, "NB1 (Quasi-Poisson)", "Dispersion (phi)", round(dispersion_nb1, 4))

  # NB2 Deviance
  dev_nb2 <- deviance(nb2)
  ratio_nb2 <- dev_nb2 / df_resid
  add_result(name, "NB2", "Deviance", round(dev_nb2, 4))
  add_result(name, "NB2", "Deviance/df", round(ratio_nb2, 4))
  add_result(name, "NB2", "Theta (1/alpha)", round(nb2$theta, 4))
}

print(results_table)
write.csv(results_table, "dispersion_test_results.csv", row.names = FALSE)
