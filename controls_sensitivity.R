library(fixest)

df <- read.csv("data/flattened_data/non_high_income_data.csv")
incomes <- read.csv("data/other_data/incomes.csv")
# Join incomes data
df <- merge(df, incomes, by = "location_name", all.x = TRUE)

df$year_factor <- as.factor(df$year)
df$income_group_factor <- as.factor(df$income_group.x)

# Note: income_group_factor might be collinear with location_name.
# We will use year_factor as an additional control since we use location fixed effects.

print("--- CONTROLS SENSITIVITY ---")

# Without Controls (Continuous)
pois_nc <- feglm(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), family = poisson(), data = df)
nb1_nc <- feglm(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), family = quasipoisson(), data = df)
nb2_nc <- fenegbin(all_cause_deaths ~ per_capita_spend | location_name, offset = ~log(population), data = df)

n_nc <- nobs(pois_nc)
k_nc <- length(coef(pois_nc)) + length(unique(df$location_name))
df_resid_nc <- n_nc - k_nc

dev_pois_nc <- deviance(pois_nc) / df_resid_nc
dev_nb1_nc <- deviance(nb1_nc) / df_resid_nc
dev_nb2_nc <- deviance(nb2_nc) / df_resid_nc
phi_nb1_nc <- summary(nb1_nc)$dispersion
theta_nb2_nc <- nb2_nc$theta

# With Controls (Continuous) - Adding Year Fixed Effects
pois_wc <- feglm(all_cause_deaths ~ per_capita_spend | location_name + year_factor, offset = ~log(population), family = poisson(), data = df)
nb1_wc <- feglm(all_cause_deaths ~ per_capita_spend | location_name + year_factor, offset = ~log(population), family = quasipoisson(), data = df)
nb2_wc <- fenegbin(all_cause_deaths ~ per_capita_spend | location_name + year_factor, offset = ~log(population), data = df)

n_wc <- nobs(pois_wc)
k_wc <- length(coef(pois_wc)) + length(unique(df$location_name)) + length(unique(df$year_factor)) - 1
df_resid_wc <- n_wc - k_wc

dev_pois_wc <- deviance(pois_wc) / df_resid_wc
dev_nb1_wc <- deviance(nb1_wc) / df_resid_wc
dev_nb2_wc <- deviance(nb2_wc) / df_resid_wc
phi_nb1_wc <- summary(nb1_wc)$dispersion
theta_nb2_wc <- nb2_wc$theta

# Create comparison table
sensitivity_table <- data.frame(
  Model = c("Poisson Deviance/df", "NB1 Deviance/df", "NB1 Dispersion (phi)", "NB2 Deviance/df", "NB2 Theta (1/alpha)"),
  Without_Controls = c(dev_pois_nc, dev_nb1_nc, phi_nb1_nc, dev_nb2_nc, theta_nb2_nc),
  With_Year_Controls = c(dev_pois_wc, dev_nb1_wc, phi_nb1_wc, dev_nb2_wc, theta_nb2_wc)
)

print(sensitivity_table)
write.csv(sensitivity_table, "controls_sensitivity_results.csv", row.names = FALSE)
