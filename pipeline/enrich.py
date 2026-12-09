# GRAIN: one LCA application, unchanged from clean_lca. Every flag 0/1, never null (trap 3).
import polars as pl

from pipeline.clean import apply
from prep import normalize as N

SENIOR_TITLE_RE = r"\b(SENIOR|SR|LEAD|PRINCIPAL|STAFF|MANAGER|DIRECTOR|ARCHITECT|HEAD)\b"


def flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def lca_enriched(lca, bls):
    wage, pw, p25 = pl.col("wage_from_annual"), pl.col("prevailing_wage_annual"), pl.col("bls_annual_pct25")
    return lca.join(bls, on="soc_base", how="left").with_columns(
        bls_matched=flag(pl.col("bls_annual_median").is_not_null()),
        flag_no_suite_token=flag(~apply(N.has_suite_token, "EMPLOYER_ADDRESS1", pl.Boolean)),
        flag_wage_at_floor=flag((wage - pw).abs() < 1.0),
        # one BLS snapshot across filing years: FY2025+ only
        flag_below_market=flag((pl.col("fy") >= 2025) & (wage < p25)),
        flag_level1_senior_title=flag(
            (pl.col("PW_WAGE_LEVEL").fill_null("").str.strip_chars() == "I")
            & pl.col("JOB_TITLE").fill_null("").str.to_uppercase().str.contains(SENIOR_TITLE_RE)),
        flag_worksite_out_of_state=flag(pl.col("WORKSITE_STATE") != pl.col("EMPLOYER_STATE")),  # trap 2: a signal, not a filter
        flag_withdrawn=flag(pl.col("CASE_STATUS") == "Certified - Withdrawn"),
    )
