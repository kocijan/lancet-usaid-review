library(fixest)

datasets <- list(
  tb = read.csv("data/flattened_data/tb_all_income_flattened_data.csv"),
  hiv = read.csv("data/flattened_data/hiv_all_income_flattened_data.csv"),
  malaria = read.csv("data/flattened_data/malaria_all_income_flattened_data.csv")
)

results_table <- data.frame(
  Disease = character(),
  Specification = character(),
  Model = character(),
  Coef_Name = character(),
  Rate_Ratio = numeric(),
  P_val = numeric(),
  NB2_Theta = numeric(),
  stringsAsFactors = FALSE
)

add_result <- function(disease, spec, mod_type, model) {
  # Get coefs
  summ <- summary(model)
  coefs <- summ$coeftable
  theta <- if(mod_type == "NB2") model$theta else NA

  for (rn in rownames(coefs)) {
    if (rn != "(Intercept)") {
      est <- coefs[rn, "Estimate"]
      pval <- coefs[rn, "Pr(>|z|)"]
      rr <- exp(est)

      results_table <<- rbind(results_table, data.frame(
        Disease = disease,
        Specification = spec,
        Model = mod_type,
        Coef_Name = rn,
        Rate_Ratio = round(rr, 4),
        P_val = pval,
        NB2_Theta = if(is.na(theta)) NA else round(theta, 4)
      ))
    }
  }
}

for (disease in names(datasets)) {
  df <- datasets[[disease]]

  # 1. Overall Binned
  form_overall <- deaths ~ is_q2_overall + is_q3_overall + is_q4_overall | location_name
  pois_ov <- feglm(form_overall, offset = ~log(population), family = poisson(), data = df)
  nb_ov <- fenegbin(form_overall, offset = ~log(population), data = df)
  add_result(disease, "Overall Binned", "Poisson", pois_ov)
  add_result(disease, "Overall Binned", "NB2", nb_ov)

  # 2. By-Year Binned
  form_yr <- deaths ~ is_q2_by_year + is_q3_by_year + is_q4_by_year | location_name
  pois_yr <- feglm(form_yr, offset = ~log(population), family = poisson(), data = df)
  nb_yr <- fenegbin(form_yr, offset = ~log(population), data = df)
  add_result(disease, "By-Year Binned", "Poisson", pois_yr)
  add_result(disease, "By-Year Binned", "NB2", nb_yr)

  # 3. Continuous
  form_cont <- deaths ~ per_capita_spend | location_name
  pois_cont <- feglm(form_cont, offset = ~log(population), family = poisson(), data = df)
  nb_cont <- fenegbin(form_cont, offset = ~log(population), data = df)
  add_result(disease, "Continuous", "Poisson", pois_cont)
  add_result(disease, "Continuous", "NB2", nb_cont)
}

print(results_table)
write.csv(results_table, "cause_specific_regression_results.csv", row.names = FALSE)
