library(fixest)
library(AER)

# 1. Load data
all_cause <- read.csv("data/flattened_data/all_cause_all_income_flattened_data.csv")
tb <- read.csv("data/flattened_data/tb_all_income_flattened_data.csv")
hiv <- read.csv("data/flattened_data/hiv_all_income_flattened_data.csv")
malaria <- read.csv("data/flattened_data/malaria_all_income_flattened_data.csv")

# Ensure factors for `glm` location FE equivalence
all_cause$location_factor <- as.factor(all_cause$location_name)
tb$location_factor <- as.factor(tb$location_name)
hiv$location_factor <- as.factor(hiv$location_name)
malaria$location_factor <- as.factor(malaria$location_name)

datasets <- list(
  all_cause = all_cause,
  tb = tb,
  hiv = hiv,
  malaria = malaria
)

results_table <- data.frame(
  Disease = character(),
  Pearson_Chi2_df = numeric(),
  Dispersion_Est = numeric(),
  z_stat = numeric(),
  p_val = numeric(),
  NB2_Theta = numeric(),
  stringsAsFactors = FALSE
)

print("--- FORMAL OVERDISPERSION TESTS (Cameron-Trivedi) ---")

for (name in names(datasets)) {
  df <- datasets[[name]]

  # For AER::dispersiontest to work on a GLM, we fit a Poisson GLM with location as a dummy factor
  # Formula: deaths ~ per_capita_spend + location_factor + offset(log(population))
  # Since there are many locations, we use glm
  pois_glm <- glm(deaths ~ per_capita_spend + location_factor, offset = log(population), family = poisson(), data = df)

  # Run dispersion test (alternative="greater" checks for overdispersion, var = mu + alpha*mu^2)
  # dispersiontest default traverses var = mu + c * f(mu). trafo = 1 means var = mu + c * mu (NB1)
  # trafo = 2 means var = mu + c * mu^2 (NB2)
  # We'll use trafo = 2 to match NB2
  dt <- dispersiontest(pois_glm, trafo = 2, alternative = "greater")

  # Also compute Pearson chi2 / df
  n <- nobs(pois_glm)
  k <- length(coef(pois_glm))
  df_resid <- n - k
  y <- pois_glm$y
  mu <- pois_glm$fitted.values
  pearson_chi_sq <- sum((y - mu)^2 / mu)
  phi <- pearson_chi_sq / df_resid

  # Fit fenegbin to get the theta
  nb2_model <- fenegbin(deaths ~ per_capita_spend | location_name, offset = ~log(population), data = df)
  theta_val <- nb2_model$theta

  results_table <- rbind(results_table, data.frame(
    Disease = name,
    Pearson_Chi2_df = round(phi, 4),
    Dispersion_Est = round(dt$estimate, 4),
    z_stat = round(dt$statistic, 4),
    p_val = dt$p.value,
    NB2_Theta = round(theta_val, 4)
  ))
}

print(results_table)
write.csv(results_table, "disease_dispersion_tests_results.csv", row.names = FALSE)
