# Summary of Diagnostic Tests and Regression Models

## 1. Dispersion Tests (Poisson vs Negative Binomial)

We evaluated the Poisson and Negative Binomial (NB) models using three binning specifications: continuous, binned-by-year, and binned-overall. In all cases, the models controlled for location fixed effects and offset the log-population.

### Model Fit Comparisons

| Model Specification | Metric | Poisson | NB1 (Quasi-Poisson) | NB2 | Conclusion |
|---------------------|--------|---------|---------------------|-----|------------|
| **Continuous** | Deviance/df | 4894.02 | 4894.02 | 1.06 | Strong overdispersion in Poisson (Dev/df >> 1). NB2 fit is adequate (~1). |
| | Goodness-of-fit p-value | < 2.2e-16 | N/A | N/A | Reject Poisson model adequacy. |
| | Dispersion (phi or theta)| 5224.86 (phi) | 5224.86 (phi) | 43.63 (theta)| High dispersion present. |
| | **LR Test vs NB2** | - | - | T = 1.1e+07, p-val < 2.2e-16 | **NB2 significantly better.** |
| **Binned (Year)** | Deviance/df | 4945.93 | 4945.93 | 1.06 | Strong overdispersion in Poisson. NB2 fit is adequate. |
| | Goodness-of-fit p-value | < 2.2e-16 | N/A | N/A | Reject Poisson model adequacy. |
| | Dispersion (phi or theta)| 5263.73 (phi) | 5263.72 (phi) | 43.68 (theta)| High dispersion present. |
| | **LR Test vs NB2** | - | - | T = 1.1e+07, p-val < 2.2e-16 | **NB2 significantly better.** |
| **Binned (Overall)**| Deviance/df | 4819.83 | 4819.83 | 1.06 | Strong overdispersion in Poisson. NB2 fit is adequate. |
| | Goodness-of-fit p-value | < 2.2e-16 | N/A | N/A | Reject Poisson model adequacy. |
| | Dispersion (phi or theta)| 5135.25 (phi) | 5135.25 (phi) | 44.08 (theta)| High dispersion present. |
| | **LR Test vs NB2** | - | - | T = 1.1e+07, p-val < 2.2e-16 | **NB2 significantly better.** |


**Verdict on the author's claim:** The rigorous likelihood-ratio boundary test and deviance checks strongly support the author's claim that a Negative Binomial specification is preferred. The Poisson model exhibits severe overdispersion (scaled deviance $\gg 1$), while the NB2 scaled deviance is very close to 1, indicating adequate fit.

## 2. Bootstrapped Robustness (1000 Simulations, 10% Country Drop)

Re-running the country selection simulations with both the original Poisson and NB2 specifications yields the following stability for the continuous per-capita spend variable:

*   **Poisson significant (p < 0.05):** 100.0% of resamples
*   **NB2 significant (p < 0.05):** 6.3% of resamples
*   **LR Test significant (p < 0.05):** 100.0% of resamples

The NB2 specification correctly accounts for the overdispersion, leading to larger, more appropriate standard errors. Consequently, the effect of USAID spending is not robustly significant across subsamples when the proper overdispersed (NB2) model is applied, compared to the spuriously certain Poisson model. The likelihood-ratio test always prefers the NB2 model.

## 3. Sensitivity to Controls

We checked whether the overdispersion was entirely a result of missing controls by including year fixed effects (`year_factor`).

| Metric | Without Controls (Location FE only) | With Year FE Controls |
|--------|------------------------------------|------------------------|
| Poisson Deviance/df | 4894.02 | 3715.80 |
| NB1 Dispersion (phi)| 5224.86 | 3898.83 |
| NB2 Theta (1/alpha) | 43.63 | 56.46 |
| NB2 Deviance/df | 1.06 | 1.07 |

**Conclusion on Controls:** While adding time controls reduces the raw overdispersion somewhat (Poisson scaled deviance drops from ~4894 to ~3715), severe overdispersion clearly remains ($\gg 1$). The NB2 model remains necessary and continues to provide an adequate fit (Dev/df ~ 1.07). This indicates that omitted variables (at least those we can readily control for) do not fully explain the excess variance, and overdispersion modelling remains essential.
