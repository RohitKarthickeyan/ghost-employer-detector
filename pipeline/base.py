# GRAIN CHANGE: filing in, employer out. The only grain change in the pipeline.
# positions_aligned = io.ALIGNED_FY, the only valid denominator against USCIS.
# positions_full = FY2024..FY2026, for anything computed from LCA alone.
import polars as pl

from pipeline.io import ALIGNED_FY as ALIGNED
FLAGS = ["flag_no_suite_token", "flag_wage_at_floor", "flag_below_market",
         "flag_level1_senior_title", "flag_worksite_out_of_state"]
RECENT = {
    "EMPLOYER_NAME": "employer_name", "EMPLOYER_ADDRESS1": "employer_address",
    "EMPLOYER_CITY": "employer_city", "EMPLOYER_STATE": "employer_state",
    "EMPLOYER_POSTAL_CODE": "employer_zip", "EMPLOYER_PHONE": "employer_phone",
    "EMPLOYER_FEIN": "employer_fein", "fein_last4": "fein_last4", "naics_sector": "naics_sector",
    "NAICS_CODE": "naics_code", "PREPARER_EMAIL": "preparer_email",
    "PREPARER_BUSINESS_NAME": "preparer_business_name",
    "AGENT_ATTORNEY_EMAIL_ADDRESS": "attorney_email", "LAWFIRM_NAME_BUSINESS_NAME": "lawfirm_name",
}


def distinct(c):
    """Spark countDistinct: nulls not counted."""
    return pl.col(c).drop_nulls().n_unique()


def employer_base(enriched):
    aligned = pl.col("fy").is_in(ALIGNED)
    agg = enriched.group_by("employer_name_key").agg(
        filing_count=pl.len(),
        distinct_cases=distinct("CASE_NUMBER"),
        positions_full=pl.col("positions_new_change").sum(),
        positions_aligned=pl.col("positions_new_change").filter(aligned).sum(),
        total_positions_full=pl.col("positions_total").sum(),
        filings_aligned=aligned.sum(),
        first_filing_date=pl.col("filing_date").min(),
        last_filing_date=pl.col("filing_date").max(),
        distinct_fy=distinct("fy"),
        # trap 6: proportions, never first()
        **{f"pct_{f[5:]}": pl.col(f).mean() for f in FLAGS},
        pct_withdrawn=pl.col("flag_withdrawn").mean(),
        pct_bls_matched=pl.col("bls_matched").mean(),
        distinct_soc=distinct("soc_base"),
        distinct_job_titles=distinct("JOB_TITLE"),
        distinct_worksite_states=distinct("WORKSITE_STATE"),
        distinct_worksites=distinct("WORKSITE_ADDRESS1"),
        h1b_dependent=pl.col("H_1B_DEPENDENT").max(),
        willful_violator=pl.col("WILLFUL_VIOLATOR").max(),
        secondary_entity=pl.col("SECONDARY_ENTITY").max(),
        avg_wage_annual=pl.col("wage_from_annual").mean(),
        avg_prevailing_annual=pl.col("prevailing_wage_annual").mean(),
        all_wage_units_known=pl.col("known_wage_unit").min(),
        distinct_fein_last4=distinct("fein_last4"),
    )
    # Display attributes from the most recent filing; CASE_NUMBER breaks ties (trap 6).
    recent = (enriched.sort(["filing_date", "CASE_NUMBER"], descending=True, nulls_last=True)
                      .unique("employer_name_key", keep="first")
                      .select("employer_name_key", *[pl.col(k).alias(v) for k, v in RECENT.items()]))
    return agg.join(recent, on="employer_name_key", how="left").with_columns(
        track=pl.when(pl.col("filing_count") >= 10).then(pl.lit("large")).otherwise(pl.lit("small")))
