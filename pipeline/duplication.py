# GRAIN: filing in, employer out; parallel collapse keyed to employer_base. Features only, no points.
import math

import polars as pl

MIN_FILINGS_FOR_DUPLICATION = 5
COMMON_TITLE_EMPLOYERS = 50  # SOFTWARE DEVELOPER is filed by 850 TX employers
WAGE_CV_REFERENCE = 0.20  # measured median wage CV among evaluable employers is 0.168
VOLUME_REFERENCE_FILINGS = 50.0

# Order matters: III before II, IV and VI before V and I.
TITLE_ABBREVIATIONS = [
    (r"\bSR\b", "SENIOR"), (r"\bJR\b", "JUNIOR"), (r"\bENGG\b", "ENGINEER"), (r"\bENGR\b", "ENGINEER"),
    (r"\bENG\b", "ENGINEER"), (r"\bMGR\b", "MANAGER"), (r"\bDIR\b", "DIRECTOR"), (r"\bASST\b", "ASSISTANT"),
    (r"\bASSOC\b", "ASSOCIATE"), (r"\bSYS\b", "SYSTEMS"), (r"\bSYSTEM\b", "SYSTEMS"),
    (r"\bAPPS\b", "APPLICATIONS"), (r"\bAPPLICATION\b", "APPLICATIONS"), (r"\bIII\b", "3"), (r"\bII\b", "2"),
    (r"\bIV\b", "4"), (r"\bVI\b", "6"), (r"\bV\b", "5"), (r"\bI\b", "1"), (r"\bLEVEL\b", " "),
]


def job_title_norm(c):
    """Formatting-only title normalization; "" for null."""
    c = (c.fill_null("").str.to_uppercase().str.replace_all("&", " AND ", literal=True)
          .str.replace_all(r"[.'`]", "").str.replace_all(r"[^A-Z0-9 ]", " ")
          .str.replace_all(r"\s+", " ").str.strip_chars(" "))
    for p, r in TITLE_ABBREVIATIONS:
        c = c.str.replace_all(p, r)
    return c.str.replace_all(r"\s+", " ").str.strip_chars(" ")


def _share(num, den):
    return num.cast(pl.Float64).fill_null(0.0) / pl.max_horizontal(den.cast(pl.Float64).fill_null(0.0), pl.lit(1.0))


def employer_duplication(enriched, base):
    k = "employer_name_key"
    f = enriched.select(k, "JOB_TITLE", "soc_base", "wage_from_annual").with_columns(
        job_title_norm=job_title_norm(pl.col("JOB_TITLE")))

    t = (f.group_by(k, "job_title_norm").agg(t_filings=pl.len())
          .with_columns(t_total=pl.col("t_filings").sum().over(k))
          .with_columns(t_share=pl.col("t_filings") / pl.col("t_total"))
          .sort([k, "t_filings", "job_title_norm"], descending=[False, True, False])
          .with_columns(t_rank=pl.int_range(1, pl.len() + 1).over(k)))
    title = t.group_by(k).agg(
        distinct_title_norm=pl.len(),
        dup_filing_count=pl.col("t_total").max(),
        title_hhi=(pl.col("t_share") ** 2).sum(),
        title_entropy_raw=(-pl.col("t_share") * pl.col("t_share").log()).sum(),
        top_title_n=pl.col("t_filings").filter(pl.col("t_rank") == 1).sum(),
        top3_title_n=pl.col("t_filings").filter(pl.col("t_rank") <= 3).sum(),
        dominant_title=pl.col("job_title_norm").filter(pl.col("t_rank") == 1).first(),
    )

    soc = (f.group_by(k, "soc_base").agg(s=pl.len()).with_columns(s=pl.col("s") / pl.col("s").sum().over(k))
            .group_by(k).agg(distinct_soc_base=pl.col("soc_base").drop_nulls().n_unique(), soc_hhi=(pl.col("s") ** 2).sum()))

    # Spark cast(double as string) differs from polars for some values; only distinctness matters here.
    profile = pl.concat_str([pl.col("job_title_norm"), pl.col("soc_base").fill_null(""),
                             pl.col("wage_from_annual").cast(pl.String).fill_null("")], separator="|")
    wage = f.group_by(k).agg(
        distinct_title_raw=pl.col("JOB_TITLE").drop_nulls().n_unique(),
        distinct_filing_profiles=profile.n_unique(),
        distinct_wage_values=pl.col("wage_from_annual").drop_nulls().n_unique(),
        n_wage_known=pl.col("wage_from_annual").count(),
        wage_sd_raw=pl.col("wage_from_annual").std(),
        wage_mean_raw=pl.col("wage_from_annual").mean(),
    )

    users = f.group_by("job_title_norm").agg(title_user_count=pl.col(k).n_unique())
    common = (f.join(users, on="job_title_norm", how="left").group_by(k)
               .agg(pct_filings_common_title=(pl.col("title_user_count").fill_null(0) >= COMMON_TITLE_EMPLOYERS).cast(pl.Float64).mean()))
    dom_users = title.group_by("dominant_title").agg(dominant_title_employer_count=pl.col(k).n_unique())
    title = (title.join(dom_users, on="dominant_title", how="left")
                  .join(users.rename({"job_title_norm": "dominant_title", "title_user_count": "dominant_title_user_count"}),
                        on="dominant_title", how="left"))

    df = (base.select(k).join(title, on=k, how="left").join(soc, on=k, how="left")
              .join(wage, on=k, how="left").join(common, on=k, how="left"))
    zero = ["dup_filing_count", "distinct_title_raw", "distinct_title_norm", "distinct_soc_base", "distinct_wage_values",
            "distinct_filing_profiles", "dominant_title_employer_count", "dominant_title_user_count", "n_wage_known"]
    df = df.with_columns(*[pl.col(c).fill_null(0) for c in zero], dominant_title=pl.col("dominant_title").fill_null(""),
                         pct_filings_common_title=pl.col("pct_filings_common_title").fill_null(0.0),
                         title_hhi=pl.col("title_hhi").fill_null(1.0), soc_hhi=pl.col("soc_hhi").fill_null(1.0))

    n, nw, mean = pl.col("dup_filing_count"), pl.col("n_wage_known"), pl.col("wage_mean_raw").fill_null(0.0)
    df = df.with_columns(
        title_diversity_ratio=_share(pl.col("distinct_title_norm"), n),
        soc_diversity_ratio=_share(pl.col("distinct_soc_base"), n),
        wage_diversity_ratio=_share(pl.col("distinct_wage_values"), n),
        profile_diversity_ratio=_share(pl.col("distinct_filing_profiles"), n),
        top_title_share=_share(pl.col("top_title_n"), n),
        top3_title_share=_share(pl.col("top3_title_n"), n),
        title_entropy_norm=pl.when(n > 1).then(
            (pl.col("title_entropy_raw").fill_null(0.0) / n.cast(pl.Float64).log()).clip(0.0, 1.0)).otherwise(1.0),
        wage_variance_evaluable=(nw >= 2).cast(pl.Int32),
        wage_annual_mean=mean,
        wage_annual_stddev=pl.when(nw >= 2).then(pl.col("wage_sd_raw").fill_null(0.0)).otherwise(0.0),
        wage_cv=pl.when((nw >= 2) & (mean > 0)).then(pl.col("wage_sd_raw").fill_null(0.0) / mean).otherwise(0.0),
        duplication_evaluable=(n >= MIN_FILINGS_FOR_DUPLICATION).cast(pl.Int32),
    )
    uniformity = (1.0 - pl.col("wage_cv") / WAGE_CV_REFERENCE).clip(0.0, 1.0)
    df = df.with_columns(title_template_index=pl.when(pl.col("duplication_evaluable") == 1).then(
        ((1.0 - pl.col("title_entropy_norm")) + uniformity + pl.col("pct_filings_common_title")) / 3.0).otherwise(0.0))
    volume = (n.cast(pl.Float64).log1p() / math.log1p(VOLUME_REFERENCE_FILINGS)).clip(upper_bound=1.0)
    return df.with_columns(template_volume_index=pl.col("title_template_index") * volume).select(
        k, "dup_filing_count", "distinct_title_raw", "distinct_title_norm", "title_diversity_ratio",
        "distinct_soc_base", "soc_diversity_ratio", "top_title_share", "top3_title_share", "title_hhi",
        "title_entropy_norm", "soc_hhi", "n_wage_known", "distinct_wage_values", "wage_diversity_ratio",
        "wage_annual_mean", "wage_annual_stddev", "wage_cv", "wage_variance_evaluable", "distinct_filing_profiles",
        "profile_diversity_ratio", "dominant_title", "dominant_title_employer_count", "dominant_title_user_count",
        "pct_filings_common_title", "duplication_evaluable", "title_template_index", "template_volume_index")
