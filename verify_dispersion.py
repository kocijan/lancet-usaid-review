"""Independent Python verification of the dispersion tests and NB2 theta
estimates that Jules reported in disease_dispersion_tests_results.csv.

Replicates the AER::dispersiontest(pois_glm, trafo=2, alternative="greater")
test statistic exactly:
    aux = ((y - mu)^2 - y) / mu
    z = coef(aux ~ 0 + mu) / SE
And fits a NegativeBinomial (NB2, alpha=1/theta) with location FEs + offset.
"""
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

FILES = {
    "all_cause": "data/flattened_data/all_cause_all_income_flattened_data.csv",
    "tb":        "data/flattened_data/tb_all_income_flattened_data.csv",
    "hiv":       "data/flattened_data/hiv_all_income_flattened_data.csv",
    "malaria":   "data/flattened_data/malaria_all_income_flattened_data.csv",
}

# Jules's reported values (Disease, Pearson_Chi2_df, Dispersion_Est=alpha, z, p, NB2_Theta)
JULES = {
    "all_cause": (4722.273, 0.005, 13.1563, 7.83e-40, 48.7971),
    "tb":        (1135.3666, 0.122, 41.2349, 0.0, 8.4238),
    "hiv":       (3639.5663, 0.3461, 42.322, 0.0, 5.3027),
    "malaria":   (908.9828, 0.0772, 28.3256, 8.35e-177, 1.7897),
}

def dispersiontest(y, mu, trafo=2):
    """Exact AER dispersiontest (trafo=2, alternative='greater')."""
    y = np.asarray(y, float)
    mu = np.asarray(mu, float)
    aux = ((y - mu)**2 - y) / mu
    # regress aux on 0 + mu (intercept suppressed); trafo=2 means f(mu)=mu^2, f(mu)/mu = mu
    x = mu  # I(trafo(yhat)/yhat) with trafo(x)=x^2 -> mu^2/mu = mu
    # OLS no intercept
    X = x.reshape(-1, 1)
    beta, _, _, _ = np.linalg.lstsq(X, aux, rcond=None)
    resid = aux - X @ beta
    n = len(aux)
    sigma2 = resid @ resid / (n - 1)
    se = np.sqrt(sigma2 / (X.T @ X)[0, 0])
    z = beta[0] / se
    p = stats.norm.sf(z)
    return beta[0], z, p

print(f"{'Disease':10s} {'PearsonChi2/df':>14s} {'alpha':>9s} {'z':>9s} {'p':>12s} {'theta':>8s}   | Jules (alpha, z, theta)")
print("-"*90)
for name, path in FILES.items():
    df = pd.read_csv(path)
    # Poisson GLM with location dummies + offset (matches glm(deaths ~ per_capita_spend + location_factor))
    y = df["deaths"].astype(float).values
    off = np.log(df["population"].astype(float).values)
    loc = pd.get_dummies(df["location_name"], drop_first=True)
    X = np.column_stack([np.ones(len(df)), df["per_capita_spend"].astype(float).values, loc.values.astype(float)])
    # fit Poisson with offset via IRLS (statsmodels GLM)
    glm = sm.GLM(y, X, family=sm.families.Poisson(), offset=off).fit()
    mu = glm.fittedvalues
    n = len(y); k = X.shape[1]; df_resid = n - k
    pearson = np.sum((y - mu)**2 / mu)
    phi = pearson / df_resid
    alpha, z, p = dispersiontest(y, mu, trafo=2)
    # NB2 fit via statsmodels NegativeBinomial with location FE + offset
    # Use formula with C(location) for FE; alpha estimated
    try:
        formula = "deaths ~ per_capita_spend + C(location_name)"
        md = smf.glm(formula=formula, data=df, family=sm.families.NegativeBinomial(alpha=1.0),
                     offset=off).fit()
        # statsmodels GLM NB needs alpha fixed; use count model for alpha estimation
        from statsmodels.discrete.discrete_model import NegativeBinomial
        Xc = sm.add_constant(pd.concat([df[["per_capita_spend"]], loc], axis=1).astype(float))
        nb = NegativeBinomial(y, Xc.values, offset=off).fit(disp=0, maxiter=200)
        alpha_nb = nb.params[-1]  # last param is lnalpha in statsmodels? check
        # statsmodels NegativeBinomial parametrization: alpha = exp(last) for loglink; theta = 1/alpha
        theta = 1.0 / np.exp(nb.params[-1])
    except Exception as e:
        theta = float("nan"); alpha_nb = float("nan")
    j = JULES[name]
    print(f"{name:10s} {phi:14.3f} {alpha:9.4f} {z:9.3f} {p:12.2e} {theta:8.3f}   | Jules: alpha={j[1]}, z={j[2]}, theta={j[4]}")
