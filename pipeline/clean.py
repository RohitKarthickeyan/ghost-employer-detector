# GRAIN: clean_lca one LCA application; clean_uscis employer x fiscal year; clean_bls TX x SOC.
import polars as pl

from prep import normalize as N

LCA_INTS = {
    "TOTAL_WORKER_POSITIONS": "positions_total",
    "NEW_EMPLOYMENT": "n_new_employment",
    "CHANGE_EMPLOYER": "n_change_employer",
    "TOTAL_WORKSITE_LOCATIONS": "n_worksite_locations",
    "WORKSITE_WORKERS": "n_worksite_workers",
}
USCIS_COUNTS = [
    "adjudicated_matched", "adjudicated_all",
    "new_employment_approval", "new_employment_denial",
    "change_of_employer_approval", "change_of_employer_denial",
    "continuation_approval", "continuation_denial",
    "change_with_same_employer_approval", "change_with_same_employer_denial",
    "new_concurrent_approval", "new_concurrent_denial",
    "amended_approval", "amended_denial",
]
BLS_WAGES = {"A_MEAN": "bls_annual_mean", "A_MEDIAN": "bls_annual_median",
             "A_PCT25": "bls_annual_pct25", "A_PCT10": "bls_annual_pct10"}


def apply(fn, col, dtype=pl.String):
    return pl.col(col).map_elements(fn, return_dtype=dtype, skip_nulls=False)


def to_int(col):
    """Trap 16: strip thousands commas before the cast; unparseable becomes 0."""
    return pl.col(col).str.replace_all(",", "").cast(pl.Int64, strict=False).fill_null(0)


def to_date(col):
    return pl.col(col).str.slice(0, 10).str.to_date(strict=False)


def annual(amount, unit):
    return pl.struct(amount, unit).map_elements(lambda s: N.annualize_wage(s[amount], s[unit]), return_dtype=pl.Float64)


def clean_lca(*frames):
    df = pl.concat(frames, how="diagonal").with_columns(
        filing_date=to_date("RECEIVED_DATE"),  # trap 1: never BEGIN_DATE
        decided_date=to_date("DECISION_DATE"),
        employment_start_date=to_date("BEGIN_DATE"),
        employer_name_key=apply(N.employer_name_key, "EMPLOYER_NAME"),
        soc_base=apply(N.soc_base, "SOC_CODE"),
        naics_sector=apply(N.naics_sector, "NAICS_CODE"),
        fein_last4=apply(N.fein_last4, "EMPLOYER_FEIN"),
        wage_from_annual=annual("WAGE_RATE_OF_PAY_FROM", "WAGE_UNIT_OF_PAY"),
        prevailing_wage_annual=annual("PREVAILING_WAGE", "PW_UNIT_OF_PAY"),
        known_wage_unit=pl.col("WAGE_UNIT_OF_PAY").str.strip_chars().is_in(list(N.WAGE_MULTIPLIER)).fill_null(False).cast(pl.Int32),
        **{dst: to_int(src) for src, dst in LCA_INTS.items()},
    )
    d = pl.col("filing_date")
    df = df.with_columns(
        fy=pl.when(d.dt.month() >= 10).then(d.dt.year() + 1).otherwise(d.dt.year()),
        positions_new_change=pl.col("n_new_employment") + pl.col("n_change_employer"),
    )
    # Trap 8: deterministic keep, earliest source file first.
    return (df.sort(pl.col("source_file_fy").cast(pl.Int32), pl.col("source_file_quarter").cast(pl.Int32), "filing_date")
              .unique("CASE_NUMBER", keep="first", maintain_order=True))


def clean_uscis(*frames):
    df = pl.concat(frames, how="diagonal").with_columns(
        employer_name_key=apply(N.employer_name_key, "employer_name"),
        fy=pl.col("fiscal_year").cast(pl.Int32),
        **{c: to_int(c) for c in USCIS_COUNTS},
    )
    return df.with_columns(
        approvals=pl.col("new_employment_approval") + pl.col("change_of_employer_approval"),
        denials=pl.col("new_employment_denial") + pl.col("change_of_employer_denial"),
    ).filter(pl.col("employer_name_key") != "")


def clean_bls(df):
    def wage(c):
        s = pl.col(c).fill_null("").str.replace_all(r"[,$]", "")
        return pl.when(s.str.contains(r"^\d+(\.\d+)?$")).then(s.cast(pl.Float64, strict=False))

    return df.select(
        soc_base="OCC_CODE", bls_soc_title="OCC_TITLE", total_employment="TOT_EMP",
        **{dst: wage(src) for src, dst in BLS_WAGES.items()}, wage_suppressed="wage_suppressed",
    )
