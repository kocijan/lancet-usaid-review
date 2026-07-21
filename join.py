import polars as pl
import argparse

def overall_bin_spends(
    data: pl.DataFrame,
    exclude_high_incomes: bool = False,
    exclude_upper_middle_incomes: bool = False
) -> pl.DataFrame:
    if exclude_high_incomes:
        data = data.filter(pl.col("income_group") != "High income")
    if exclude_upper_middle_incomes:
        data = data.filter(pl.col("income_group") != "Upper middle income")

    q1 = data.select(pl.col("per_capita_spend").quantile(0.25)).item()
    q2 = data.select(pl.col("per_capita_spend").quantile(0.50)).item()
    q3 = data.select(pl.col("per_capita_spend").quantile(0.75)).item()

    # Create a spend_quartile column using these thresholds
    data = data.with_columns([
        pl.when(pl.col("per_capita_spend") <= q1).then(1)
        .when(pl.col("per_capita_spend") <= q2).then(2)
        .when(pl.col("per_capita_spend") <= q3).then(3)
        .otherwise(4)
        .alias("spend_quartile_overall")
    ])

    # Add dummy variables for each quartile
    data = data.with_columns([
        (pl.col("spend_quartile_overall") == 1).alias("is_q1_overall"),
        (pl.col("spend_quartile_overall") == 2).alias("is_q2_overall"),
        (pl.col("spend_quartile_overall") == 3).alias("is_q3_overall"),
        (pl.col("spend_quartile_overall") == 4).alias("is_q4_overall")
    ])
    return data

def by_year_bin_spends(
    data: pl.DataFrame,
    exclude_high_incomes: bool = False,
    exclude_upper_middle_incomes: bool = False
) -> pl.DataFrame:
    if exclude_high_incomes:
        data = data.filter(pl.col("income_group") != "High income")
    if exclude_upper_middle_incomes:
        data = data.filter(pl.col("income_group") != "Upper middle income")

    data = data.with_columns([
        pl.when(
            pl.col("per_capita_spend") <= pl.col("per_capita_spend")
            .quantile(0.25)
            .over("year")
        ).then(1)
        .when(
            pl.col("per_capita_spend") <= pl.col("per_capita_spend")
            .quantile(0.50)
            .over("year")
        ).then(2)
        .when(
            pl.col("per_capita_spend") <= pl.col("per_capita_spend")
            .quantile(0.75)
            .over("year")
        ).then(3)
        .otherwise(4)
        .alias("spend_quartile")
    ])

    # dummies
    data = data.with_columns([
        (pl.col("spend_quartile") == 1).alias("is_q1_by_year"),
        (pl.col("spend_quartile") == 2).alias("is_q2_by_year"),
        (pl.col("spend_quartile") == 3).alias("is_q3_by_year"),
        (pl.col("spend_quartile") == 4).alias("is_q4_by_year")
    ])
    return data

def process_disease(mortality_path, deaths_col, out_prefix):
    mortality = pl.read_csv(mortality_path)
    # Rename the deaths column to 'all_cause_deaths' to match existing R scripts
    # Wait, the prompt says: "Keep the deaths column named generically (e.g. `deaths`) OR keep the disease-specific name and pass it through — your choice, but document it."
    # Let's keep it generic "all_cause_deaths" so R code doesn't have to change the formula, OR we can rename it to `deaths`.
    # Actually, let's rename it to `deaths` and just remember it for our R scripts. Wait, original was `all_cause_deaths`. If I name it `deaths`, I'll break `regressions.R` if I run it on the original data unless I adapt it. Let me just rename whatever the target column is to `all_cause_deaths` in the flattened files so we don't need to change formulas. But wait, it's better to name it something generic like 'deaths', or keep it disease-specific. I'll just rename it to `deaths` and rename the original as well. Or wait, let's rename it to `deaths` so we know.

    mortality = mortality.rename({deaths_col: "deaths"})

    exposures = pl.read_csv("data/exposure_data/usaid_disbursements.csv")
    bridge = pl.read_csv("data/other_data/exposure_mortality_country_bridge.csv")
    data = mortality.join(
        bridge,
        left_on="location_name",
        right_on="mortality_country_name"
    ).join(
        exposures,
        left_on=["year", "exposure_country_name"],
        right_on=["Fiscal Year", "Country Name"]
    )

    # overall
    overall_bin_spends(by_year_bin_spends(data)).write_csv(f"data/flattened_data/{out_prefix}_all_income_flattened_data.csv")

    non_high = overall_bin_spends(
        by_year_bin_spends(data, exclude_high_incomes=True),
        exclude_high_incomes=True
    )
    non_high.write_csv(f"data/flattened_data/{out_prefix}_non_high_income_data.csv")

    low = overall_bin_spends(
        by_year_bin_spends(
            data,
            exclude_upper_middle_incomes=True,
            exclude_high_incomes=True
        ),
        exclude_upper_middle_incomes=True,
        exclude_high_incomes=True
    )
    low.write_csv(f"data/flattened_data/{out_prefix}_low_income_data.csv")
    
    # Report N and country counts for non-high income which is used for analysis
    unique_countries = non_high["location_name"].n_unique()
    total_n = non_high.shape[0]
    print(f"Disease: {out_prefix} | N = {total_n} | Countries = {unique_countries}")

def main() -> None:
    # All causes
    process_disease("data/mortality_data/all_cause_deaths_by_year_by_country.csv", "all_cause_deaths", "all_cause")
    # TB
    process_disease("data/mortality_data/tuberculosis_deaths_by_year_by_country.csv", "tuberculosis_deaths", "tb")
    # HIV
    process_disease("data/mortality_data/hiv_aids_deaths_by_year_by_country.csv", "hiv_aids_deaths", "hiv")
    # Malaria
    process_disease("data/mortality_data/malaria_deaths_by_year_by_country.csv", "malaria_deaths", "malaria")
    
if __name__ == "__main__":
    main()
