# GRAIN: filing in, employer out; anchored on employer_uscis so row count equals employer_base. Features only.
# Windows: COMPLETE_FY for timing and burst, ALIGNED for withdrawal vs USCIS, FULL for attestations and dispersion.
# Every date is filing_date (RECEIVED_DATE), never BEGIN_DATE (trap 1).
import polars as pl

from pipeline.io import ALIGNED_FY as ALIGNED

COMPLETE_FY = ALIGNED  # same years since FY2026 Q3/Q4 landed; split again if a partial LCA year is added
PREREG = ((2, 1), (3, 20))  # (month, day) start and end, around early-March cap registration
CAP_FILE_MONTHS = [4, 5, 6]
BURST_DAYS = 14
MIN_FY_FILINGS_FOR_SHARE = 3
PREREG_HEAVY_SHARE = 0.60
MIN_HEAVY_FY_FOR_REPEAT = 2
MIN_ALIGNED_FILINGS_FOR_WITHDRAWAL = 3
HIGH_WITHDRAWAL_SHARE = 0.30


def _flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def _ratio(num, den):
    return pl.when(den > 0).then(num / den).otherwise(0.0).cast(pl.Float64)


def employer_behavior(enriched, uscis):
    k = "employer_name_key"
    d = pl.col("filing_date")
    (sm, sd), (em, ed) = PREREG
    df = enriched.with_columns(
        in_complete_fy=_flag(pl.col("fy").is_in(COMPLETE_FY)),
        in_aligned=_flag(pl.col("fy").is_in(ALIGNED)),
        in_prereg=_flag(((d.dt.month() == sm) & (d.dt.day() >= sd)) | ((d.dt.month() == em) & (d.dt.day() <= ed))),
        in_cap_file=_flag(d.dt.month().is_in(CAP_FILE_MONTHS)),
        attest_dependent=_flag(pl.col("H_1B_DEPENDENT").fill_null("").str.strip_chars() == "Yes"),
        attest_willful=_flag(pl.col("WILLFUL_VIOLATOR").fill_null("").str.strip_chars() == "Yes"),
        attest_secondary=_flag(pl.col("SECONDARY_ENTITY").fill_null("").str.strip_chars() == "Yes"),
        secondary_entity_name=pl.when(pl.col("SECONDARY_ENTITY_BUSINESS_NAME").fill_null("").str.strip_chars() != "")
            .then(pl.col("SECONDARY_ENTITY_BUSINESS_NAME").str.to_uppercase().str.strip_chars()),
    )

    cfy = df.filter(pl.col("in_complete_fy") == 1).with_columns(_day=d.dt.epoch("d")).sort(k, "_day")
    # window [day, day + 13] starting on each filing day; max over starts is the true max
    burst = (cfy.rolling("_day", period=f"{BURST_DAYS}i", offset="-1i", group_by=k).agg(_w=pl.len())
                .group_by(k).agg(beh_max_14d_filings=pl.col("_w").max()))
    per_year = (cfy.group_by(k, "fy").agg(_n=pl.len(), _p=pl.col("in_prereg").sum())
                   .group_by(k).agg(
                       beh_qualifying_fy_count=(pl.col("_n") >= MIN_FY_FILINGS_FOR_SHARE).sum(),
                       beh_prereg_heavy_fy_count=((pl.col("_n") >= MIN_FY_FILINGS_FOR_SHARE)
                                                  & (pl.col("_p") / pl.col("_n") >= PREREG_HEAVY_SHARE)).sum()))

    c, cfy_, al, wd = pl.col, pl.col("in_complete_fy"), pl.col("in_aligned"), pl.col("flag_withdrawn")
    agg = df.group_by(k).agg(
        beh_filings_complete_fy=cfy_.sum(),
        _filings_aligned=al.sum(),
        _filings_full=pl.len(),
        beh_prereg_filings=(c("in_prereg") * cfy_).sum(),
        beh_capfile_filings=(c("in_cap_file") * cfy_).sum(),
        beh_withdrawn_filings_aligned=(wd * al).sum(),
        beh_withdrawn_positions_aligned=(wd * al * c("positions_new_change")).sum(),
        beh_pct_dependent=c("attest_dependent").mean(),
        beh_pct_willful_violator=c("attest_willful").mean(),
        beh_pct_secondary_entity=c("attest_secondary").mean(),
        beh_distinct_secondary_entities=c("secondary_entity_name").drop_nulls().n_unique(),
        beh_max_worksite_locations=c("n_worksite_locations").max(),
        beh_avg_worksite_locations=c("n_worksite_locations").cast(pl.Float64).mean(),
        beh_max_worksite_workers=c("n_worksite_workers").max(),
        beh_distinct_worksite_cities=c("WORKSITE_CITY").drop_nulls().n_unique(),
        _distinct_worksite_states=c("WORKSITE_STATE").drop_nulls().n_unique(),
    ).join(burst, on=k, how="left").join(per_year, on=k, how="left").with_columns(
        *[c(x).fill_null(0) for x in ("beh_max_14d_filings", "beh_qualifying_fy_count", "beh_prereg_heavy_fy_count")])

    agg = agg.with_columns(
        beh_pct_prereg=_ratio(c("beh_prereg_filings"), c("beh_filings_complete_fy")),
        beh_pct_capfile=_ratio(c("beh_capfile_filings"), c("beh_filings_complete_fy")),
        beh_burst_share=_ratio(c("beh_max_14d_filings"), c("beh_filings_complete_fy")),
        beh_pct_withdrawn_aligned=_ratio(c("beh_withdrawn_filings_aligned"), c("_filings_aligned")),
        beh_worksite_states_per_filing=_ratio(c("_distinct_worksite_states").cast(pl.Float64), c("_filings_full")),
        beh_prereg_repeats_annually=_flag((c("beh_qualifying_fy_count") >= MIN_HEAVY_FY_FOR_REPEAT)
                                          & (c("beh_prereg_heavy_fy_count") >= MIN_HEAVY_FY_FOR_REPEAT)),
        beh_dependent_inconsistent=_flag((c("beh_pct_dependent") > 0) & (c("beh_pct_dependent") < 1)),
        beh_any_willful_violator=_flag(c("beh_pct_willful_violator") > 0),
    )

    out = uscis.select(k, _pct_withdrawn_full=c("pct_withdrawn").fill_null(0.0),
                       _adjudicated_matched=c("adjudicated_matched").fill_null(0)).join(agg, on=k, how="left")
    ints = ["beh_filings_complete_fy", "beh_prereg_filings", "beh_capfile_filings", "beh_max_14d_filings",
            "beh_qualifying_fy_count", "beh_prereg_heavy_fy_count", "beh_prereg_repeats_annually",
            "beh_withdrawn_filings_aligned", "beh_withdrawn_positions_aligned", "beh_dependent_inconsistent",
            "beh_any_willful_violator", "beh_distinct_secondary_entities", "beh_max_worksite_locations",
            "beh_max_worksite_workers", "beh_distinct_worksite_cities"]
    dbls = ["beh_pct_prereg", "beh_pct_capfile", "beh_burst_share", "beh_pct_withdrawn_aligned", "beh_pct_dependent",
            "beh_pct_willful_violator", "beh_pct_secondary_entity", "beh_avg_worksite_locations",
            "beh_worksite_states_per_filing"]
    out = out.with_columns(*[c(x).fill_null(0) for x in ints], *[c(x).fill_null(0.0).cast(pl.Float64) for x in dbls])
    out = out.with_columns(
        beh_withdrawal_window_gap=(c("_pct_withdrawn_full") - c("beh_pct_withdrawn_aligned")).cast(pl.Float64),
        # withdrawn LCAs with no petition behind them
        beh_lottery_ticket_pattern=_flag((c("_filings_aligned").fill_null(0) >= MIN_ALIGNED_FILINGS_FOR_WITHDRAWAL)
                                         & (c("beh_pct_withdrawn_aligned") >= HIGH_WITHDRAWAL_SHARE)
                                         & (c("_adjudicated_matched") == 0)),
    )
    return out.select(
        k, "beh_filings_complete_fy", "beh_prereg_filings", "beh_pct_prereg", "beh_capfile_filings", "beh_pct_capfile",
        "beh_max_14d_filings", "beh_burst_share", "beh_qualifying_fy_count", "beh_prereg_heavy_fy_count",
        "beh_prereg_repeats_annually", "beh_withdrawn_filings_aligned", "beh_withdrawn_positions_aligned",
        "beh_pct_withdrawn_aligned", "beh_withdrawal_window_gap", "beh_lottery_ticket_pattern", "beh_pct_dependent",
        "beh_pct_willful_violator", "beh_dependent_inconsistent", "beh_any_willful_violator",
        "beh_pct_secondary_entity", "beh_distinct_secondary_entities", "beh_max_worksite_locations",
        "beh_avg_worksite_locations", "beh_max_worksite_workers", "beh_distinct_worksite_cities",
        "beh_worksite_states_per_filing")
