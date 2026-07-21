import csv, json, numpy as np, pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf

# Load flattened all-income data (has per_capita_spend, population, quartiles, FE keys)
flat = pd.read_csv('./data/flattened_data/all_income_flattened_data.csv')
wide = pd.read_csv('./data/mortality_data/disease_specific_deaths_who_wide.csv')

df = flat.merge(wide[['location_name','year','tb_deaths','hiv_deaths','malaria_deaths']],
                on=['location_name','year'], how='left')

print("merged rows:", len(df), "| countries:", df.location_name.nunique())

# quartile dummy (overall bins) -> use spend_quartile_overall as factor, baseline q1
df['q'] = df['spend_quartile_overall'].astype(int)
df['logpop'] = np.log(df['population'])

def run(outcome, label):
    d = df.dropna(subset=[outcome]).copy()
    d = d[d[outcome] >= 0]
    d[outcome] = d[outcome].round().astype(int)
    # need variation
    n = len(d); nc = d.location_name.nunique()
    # Poisson with quartile dummies + offset (no FE for speed/dispersion test), C(year)
    # Use quartile as categorical, baseline q=1
    d['qf'] = pd.Categorical(d['q'], categories=[1,2,3,4])
    try:
        pois = smf.glm(f"{outcome} ~ C(qf)", data=d,
                       family=sm.families.Poisson(), offset=d['logpop']).fit()
        # Cameron-Trivedi dispersion: regress ((y-mu)^2 - y)/mu on mu (or 1) -> test
        mu = pois.mu
        y = d[outcome].values
        aux = ((y - mu)**2 - y) / mu
        # NB2 form: aux ~ mu, alpha estimate
        import statsmodels.api as sm2
        X = sm2.add_constant(mu)
        ols = sm2.OLS(aux, mu).fit()  # through-origin on mu -> alpha (NB2)
        alpha = ols.params[0]; tstat = ols.tvalues[0]
        # pearson dispersion
        pear = (pois.resid_pearson**2).sum() / pois.df_resid
        # NB2 fit
        nb = smf.glm(f"{outcome} ~ C(qf)", data=d,
                     family=sm.families.NegativeBinomial(alpha=max(alpha,1e-4)),
                     offset=d['logpop']).fit()
        theta = 1/alpha if alpha>0 else float('inf')
        print(f"\n=== {label} (n={n}, countries={nc}) ===")
        print(f"  Poisson Pearson dispersion (chi2/df): {pear:,.1f}  (>>1 = overdispersed)")
        print(f"  Cameron-Trivedi alpha (NB2): {alpha:.4f}  t={tstat:.2f}  -> theta≈{theta:.2f}")
        # significance of top quartile (q4) under each model
        def sig(model):
            key=[k for k in model.params.index if 'qf)[T.4]' in k]
            if not key: return 'n/a'
            k=key[0]
            return f"RR={np.exp(model.params[k]):.3f} p={model.pvalues[k]:.3g}"
        print(f"  Q4 (highest spend) vs Q1  Poisson: {sig(pois)}")
        print(f"  Q4 (highest spend) vs Q1  NB2:     {sig(nb)}")
    except Exception as e:
        print(f"  {label}: model error {e}")

run('all_cause_deaths','ALL-CAUSE (baseline)')
run('tb_deaths','TUBERCULOSIS')
run('hiv_deaths','HIV/AIDS')
run('malaria_deaths','MALARIA')
