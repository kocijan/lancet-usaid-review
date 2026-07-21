"""Fetch cause-specific mortality (TB, HIV/AIDS, malaria) for the analysis
country set, from the WHO Global Health Observatory (GHO) OData API.

WHY WHO GHO INSTEAD OF IHME GBD
-------------------------------
The original all-cause file (IHME-GBD_2021_DATA-a7aeb2d1-1.csv) came from the
IHME GBD Results Tool, which requires an authenticated account and delivers
files asynchronously by email; it cannot be pulled programmatically, and the
underlying GBD cause-specific estimates are non-redistributable. The WHO GHO
API is fully open (no key), authoritative, and provides country-year death
counts for exactly the three policy-relevant causes we need.

IMPORTANT CAVEAT: WHO GHO and IHME GBD are DIFFERENT estimation systems. Absolute
counts will not match GBD exactly (different models, garbage-code redistribution,
HIV/TB attribution rules). For a faithful replication of Goflaw's numbers you
would still want the GBD cause files. These WHO figures are the best openly
automatable substitute and are appropriate for the *directional* question:
does overdispersion worsen and does the USAID effect collapse under NB2 when we
disaggregate by cause?

INDICATORS USED
  TB:      TB_e_mort_exc_tbhiv_num  (Number of deaths due to TB, excl. HIV)
  HIV:     HIV_0000000006           (Number of people dying from HIV-related causes)
  Malaria: MALARIA_EST_DEATHS       (Estimated number of malaria deaths)

Outputs (data/mortality_data/):
  disease_specific_deaths_who.csv        long format (one row per country-year-cause)
  disease_specific_deaths_who_wide.csv   wide format (one row per country-year)
  tuberculosis_deaths_by_year_by_country.csv }
  hiv_aids_deaths_by_year_by_country.csv     } schema mirrors
  malaria_deaths_by_year_by_country.csv      } all_cause_deaths_by_year_by_country.csv
"""
import csv, json, time, urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parent
MORT = REPO / "data" / "mortality_data"
FLAT = REPO / "data" / "flattened_data" / "all_income_flattened_data.csv"

YEARS = range(2001, 2022)
INDICATORS = {
    "tb":      "TB_e_mort_exc_tbhiv_num",
    "hiv":     "HIV_0000000006",
    "malaria": "MALARIA_EST_DEATHS",
}
LABEL = {"tb": "Tuberculosis", "hiv": "HIV/AIDS", "malaria": "Malaria"}


def analysis_countries():
    """Derive the country set + ISO3 + income group from the flattened data
    that the regressions actually use."""
    name2iso, inc = {}, {}
    with open(FLAT) as f:
        for r in csv.DictReader(f):
            name2iso[r["location_name"]] = r["Country Code"]
            inc[r["location_name"]] = r["income_group"]
    return name2iso, inc


def fetch(code):
    url = f"https://ghoapi.azureedge.net/api/{code}"
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return json.load(r)["value"]
        except Exception as e:
            print(f"  retry {code} ({attempt}): {e}")
            time.sleep(3)
    raise RuntimeError(f"failed to fetch {code}")


def main():
    name2iso, inc = analysis_countries()
    iso2name = {v: k for k, v in name2iso.items()}
    isos = set(name2iso.values())

    cell = {}  # (iso, year) -> {disease: value}
    for dis, code in INDICATORS.items():
        print("fetching", dis, code)
        n = 0
        for rec in fetch(code):
            if rec.get("SpatialDimType") != "COUNTRY":
                continue
            d1 = rec.get("Dim1")
            if d1 not in (None, "SEX_BTSX", "BTSX", "TOTL"):
                continue  # skip sex/age disaggregated rows
            iso, yr, val = rec.get("SpatialDim"), rec.get("TimeDim"), rec.get("NumericValue")
            if iso in isos and isinstance(yr, int) and yr in YEARS and val is not None:
                cell.setdefault((iso, yr), {})[dis] = val
                n += 1
        print(f"  usable country-year rows: {n}")

    isos_sorted = sorted(isos)

    # long
    long_rows = []
    for iso in isos_sorted:
        for yr in YEARS:
            c = cell.get((iso, yr), {})
            for dis in ("tb", "hiv", "malaria"):
                if dis in c:
                    long_rows.append({
                        "location_name": iso2name[iso], "iso3": iso, "year": yr,
                        "cause_name": LABEL[dis], "deaths": int(round(c[dis])),
                        "income_group": inc.get(iso2name[iso], ""),
                        "source": "WHO Global Health Observatory",
                    })
    _write(MORT / "disease_specific_deaths_who.csv",
           ["location_name", "iso3", "year", "cause_name", "deaths", "income_group", "source"],
           long_rows)

    # wide
    wide_rows = []
    for iso in isos_sorted:
        for yr in YEARS:
            c = cell.get((iso, yr), {})
            wide_rows.append({
                "location_name": iso2name[iso], "iso3": iso, "year": yr,
                "tb_deaths": int(round(c["tb"])) if "tb" in c else "",
                "hiv_deaths": int(round(c["hiv"])) if "hiv" in c else "",
                "malaria_deaths": int(round(c["malaria"])) if "malaria" in c else "",
                "income_group": inc.get(iso2name[iso], ""),
                "source": "WHO Global Health Observatory",
            })
    _write(MORT / "disease_specific_deaths_who_wide.csv",
           ["location_name", "iso3", "year", "tb_deaths", "hiv_deaths",
            "malaria_deaths", "income_group", "source"], wide_rows)

    # per-disease files mirroring all_cause_deaths_by_year_by_country.csv schema
    per = {
        "tb":      ("tuberculosis_deaths", "tuberculosis_deaths_by_year_by_country.csv"),
        "hiv":     ("hiv_aids_deaths",     "hiv_aids_deaths_by_year_by_country.csv"),
        "malaria": ("malaria_deaths",      "malaria_deaths_by_year_by_country.csv"),
    }
    for dis, (col, fname) in per.items():
        rows = [{"location_name": r["location_name"], "year": r["year"],
                 col: r[f"{dis}_deaths"], "income_group": r["income_group"]}
                for r in wide_rows if r[f"{dis}_deaths"] != ""]
        _write(MORT / fname, ["location_name", "year", col, "income_group"], rows)

    # coverage report
    total = len(isos_sorted) * len(list(YEARS))
    print("\nCoverage (country-year cells, of %d):" % total)
    for dis in ("tb", "hiv", "malaria"):
        have = sum(1 for v in cell.values() if dis in v)
        print(f"  {dis:8s}: {have:4d}  ({have/total*100:.1f}%)")


def _write(path, fields, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    print("wrote", len(rows), "rows ->", path.name)


if __name__ == "__main__":
    main()
