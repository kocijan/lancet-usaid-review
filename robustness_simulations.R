library(fixest)
library(ggplot2)
library(viridis)
library(patchwork)

df <- read.csv("data/flattened_data/non_high_income_data.csv")

continuousAidPoisson <- function(data) {
  model <- feglm(
    all_cause_deaths ~ per_capita_spend | location_name,
    offset = ~log(population),
    family = poisson(),
    data = data
  )
  return(model)
}

continuousAidNB <- function(data) {
  model <- fenegbin(
    all_cause_deaths ~ per_capita_spend | location_name,
    offset = ~log(population),
    data = data
  )
  return(model)
}

set.seed(1234)

n_sims <- 1000
results_list <- vector("list", n_sims)

for (i in 1:n_sims) {
  unique_countries <- unique(df$location_name)
  num_to_drop <- ceiling(0.10 * length(unique_countries))
  countries_to_drop <- sample(unique_countries, num_to_drop, replace = FALSE)
  filtered <- df[!(df$location_name %in% countries_to_drop), ]

  model_pois <- continuousAidPoisson(filtered)
  model_nb <- continuousAidNB(filtered)

  pois_coef <- summary(model_pois)$coeftable["per_capita_spend", "Estimate"]
  pois_pval <- summary(model_pois)$coeftable["per_capita_spend", "Pr(>|z|)"]

  nb_coef <- summary(model_nb)$coeftable["per_capita_spend", "Estimate"]
  nb_pval <- summary(model_nb)$coeftable["per_capita_spend", "Pr(>|z|)"]

  ll_pois <- as.numeric(logLik(model_pois))
  ll_nb <- as.numeric(logLik(model_nb))
  T_stat <- 2 * (ll_nb - ll_pois)
  # Mix of chi-sq(0) and chi-sq(1)
  lr_pval <- 0.5 * pchisq(T_stat, df = 1, lower.tail = FALSE)

  results_list[[i]] <- data.frame(
    Sim = i,
    Poisson_Coef = pois_coef,
    Poisson_Pval = pois_pval,
    NB_Coef = nb_coef,
    NB_Pval = nb_pval,
    LR_Stat = T_stat,
    LR_Pval = lr_pval
  )

  if (i %% 50 == 0) {
    cat(sprintf("Completed %d simulations\n", i))
  }
}

sim_results <- do.call(rbind, results_list)
write.csv(sim_results, "robustness_simulation_results.csv", row.names = FALSE)

# Summaries
cat("\n--- SUMMARY OF SIMULATIONS ---\n")
cat(sprintf("Poisson significant (p < 0.05): %.1f%%\n", 100 * mean(sim_results$Poisson_Pval < 0.05)))
cat(sprintf("NB significant (p < 0.05): %.1f%%\n", 100 * mean(sim_results$NB_Pval < 0.05)))
cat(sprintf("LR test significant (p < 0.05): %.1f%%\n", 100 * mean(sim_results$LR_Pval < 0.05)))
