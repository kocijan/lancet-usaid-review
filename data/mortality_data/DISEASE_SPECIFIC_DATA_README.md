# Cause-specific mortality data (TB, HIV/AIDS, malaria)

These files supply the disease-specific death counts needed for the disaggregated
cause-specific regressions (Task 3 of the "dispersion diagnostics" work). Jules
correctly flagged that the repo only contained **all-cause** deaths
(`IHME-GBD_2021_DATA-a7aeb2d1-1.csv`); these files fill that gap.

## Source: WHO Global Health Observatory (GHO), not IHME GBD

The original all-cause file was exported from the **IHME GBD Results Tool**, which
(a) requires an authenticated account, (b) delivers files asynchronously by email,
and (c) covers non-redistributable estimates — so it cannot be fetched
programmatically. Our World in Data likewise blocks CSV export of the GBD
cause series ("non-redistributable data").

The **WHO GHO OData API** (`https://ghoapi.azureedge.net/api/`) is fully open (no
key), authoritative, and provides country-year death counts for exactly the three
causes we need. `fetch_who_disease_mortality.py` (repo root) reproduces these files.

| Cause      | WHO GHO indicator          | Indicator name                                        |
|------------|----------------------------|-------------------------------------------------------|
| TB         | `TB_e_mort_exc_tbhiv_num`  | Number of deaths due to tuberculosis, excluding HIV   |
| HIV/AIDS   | `HIV_0000000006`           | Number of people dying from HIV-related causes        |
| Malaria    | `MALARIA_EST_DEATHS`       | Estimated number of malaria deaths                    |

## ⚠️ Important caveat — WHO ≠ GBD

WHO GHO and IHME GBD are **different estimation systems** (different models,
garbage-code redistribution, HIV/TB attribution rules). Absolute counts will
**not** match GBD exactly, so these files are **not** a byte-faithful replication
of Goflaw's GBD-based numbers. They are the best openly automatable substitute and
are appropriate for the **directional** questions:

- Does overdispersion get worse when we disaggregate by cause?
- Does the USAID effect lose significance / flip under NB2 for specific diseases?

For an exact GBD replication, download the GBD cause files manually from the
Results Tool (`https://vizhub.healthdata.org/gbd-results/`) and re-run.

## Country set and years

Countries and ISO3 codes are derived from `all_income_flattened_data.csv` (the set
the regressions actually use: 176 countries), years 2001–2021. Note the WHO TB
indicator is TB **excluding** HIV-coinfected deaths (matches GBD's TB cause split).

## Coverage (country-year cells, of 3,696 = 176 × 21)

| Cause    | Cells | Coverage |
|----------|-------|----------|
| TB       | 3,362 | 91.0%    |
| HIV/AIDS | 2,778 | 75.2%    |
| Malaria  | 2,206 | 59.7%    |

Missing cells are structural: WHO does not publish malaria death estimates for
malaria-free countries (most of Europe, N. America, etc.), and reports HIV deaths
only where an estimation program exists. This is expected and mirrors how GBD
disaggregation also thins out for these causes — which is itself part of the story
(disaggregated models run on far fewer, more heterogeneous observations).

## Files

| File | Format |
|------|--------|
| `disease_specific_deaths_who.csv` | long: `location_name, iso3, year, cause_name, deaths, income_group, source` |
| `disease_specific_deaths_who_wide.csv` | wide: one row per country-year, `tb_deaths / hiv_deaths / malaria_deaths` |
| `tuberculosis_deaths_by_year_by_country.csv` | mirrors `all_cause_deaths_by_year_by_country.csv` schema |
| `hiv_aids_deaths_by_year_by_country.csv` | " |
| `malaria_deaths_by_year_by_country.csv` | " |

The per-disease files use the same 4-column schema as
`all_cause_deaths_by_year_by_country.csv`, so `join.py` can consume them by
swapping the input filename and the deaths-column name.
