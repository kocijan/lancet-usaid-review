library(fixest)

datasets <- list(
  all_cause = read.csv("data/flattened_data/all_cause_all_income_flattened_data.csv"),
  tb = read.csv("data/flattened_data/tb_all_income_flattened_data.csv"),
  hiv = read.csv("data/flattened_data/hiv_all_income_flattened_data.csv"),
  malaria = read.csv("data/flattened_data/malaria_all_income_flattened_data.csv")
)

results_table <- data.frame(
  Disease = character(),
  Model = character(),
  Controls = character(),
  Coef_Name = character(),
  Rate_Ratio = numeric(),
  P_val = numeric(),
  stringsAsFactors = FALSE
)

add_result <- function(disease, mod_type, controls, model) {
  summ <- summary(model)
  coefs <- summ$coeftable

  for (rn in rownames(coefs)) {
    if (grepl("per_capita_spend", rn)) {
      est <- coefs[rn, "Estimate"]
      pval <- coefs[rn, "Pr(>|z|)"]
      rr <- exp(est)

      results_table <<- rbind(results_table, data.frame(
        Disease = disease,
        Model = mod_type,
        Controls = controls,
        Coef_Name = rn,
        Rate_Ratio = round(rr, 4),
        P_val = pval
      ))
    }
  }
}

print("--- TIME-SHOCK CONTROLS ONLY ---")
for (disease in names(datasets)) {
  df <- datasets[[disease]]

  # create time shock dummies
  df$shock_2008 <- as.integer(df$year == 2008)
  df$shock_2015 <- as.integer(df$year == 2015)
  df$shock_2019 <- as.integer(df$year == 2019)
  df$shock_2020 <- as.integer(df$year == 2020)
  df$shock_2021 <- as.integer(df$year == 2021)

  # Continuous variable: per_capita_spend
  form_no_controls <- deaths ~ per_capita_spend | location_name
  form_time_shocks <- deaths ~ per_capita_spend + shock_2008 + shock_2015 + shock_2019 + shock_2020 + shock_2021 | location_name

  # Poisson
  pois_nc <- feglm(form_no_controls, offset = ~log(population), family = poisson(), data = df)
  pois_tc <- feglm(form_time_shocks, offset = ~log(population), family = poisson(), data = df)
  add_result(disease, "Poisson", "None", pois_nc)
  add_result(disease, "Poisson", "Time Shocks", pois_tc)

  # NB2
  nb_nc <- fenegbin(form_no_controls, offset = ~log(population), data = df)
  nb_tc <- fenegbin(form_time_shocks, offset = ~log(population), data = df)
  add_result(disease, "NB2", "None", nb_nc)
  add_result(disease, "NB2", "Time Shocks", nb_tc)
}

print(results_table)
write.csv(results_table, "time_shock_controls_results.csv", row.names = FALSE)
