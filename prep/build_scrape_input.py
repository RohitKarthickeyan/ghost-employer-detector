"""Task 2.5 - build the registry worklist from the narrowed LCA CSVs.

This is a local worklist, not a feature table. The pipeline's single grain change
still happens in pipeline/base.py (employer_base).

Emits one row per distinct employer_name_key with the FEIN values seen for it, which
the scraper uses to confirm matches: a Comptroller candidate counts as a match only
when its feiNumber equals an LCA EMPLOYER_FEIN.
"""
import glob

import polars as pl

from normalize import employer_name_key

OUT = "out/scrape_input.csv"


def main():
    files = sorted(glob.glob("out/lca_fy*.csv"))
    if not files:
        raise SystemExit("no out/lca_fy*.csv - run narrow_lca.py first")

    frames = [
        pl.read_csv(f, schema_overrides={"EMPLOYER_FEIN": pl.String},
                    infer_schema_length=0)
        .select(["EMPLOYER_NAME", "EMPLOYER_FEIN", "RECEIVED_DATE"])
        for f in files
    ]
    df = pl.concat(frames, how="diagonal")
    print(f"read {len(files)} file(s), {df.height:,} filings")

    df = df.with_columns(
        pl.col("EMPLOYER_NAME")
        .map_elements(employer_name_key, return_dtype=pl.String)
        .alias("employer_name_key")
    ).filter(pl.col("employer_name_key") != "")

    agg = (
        df.sort("RECEIVED_DATE", descending=True)
        .group_by("employer_name_key")
        .agg([
            pl.col("EMPLOYER_NAME").first().alias("employer_name_recent"),
            pl.col("EMPLOYER_FEIN").drop_nulls().unique().alias("fein_list"),
            pl.len().alias("filing_count"),
        ])
        .with_columns(
            pl.col("fein_list").list.join("|").alias("fein_candidates")
        )
        .drop("fein_list")
        .sort("filing_count", descending=True)
    )

    # The group_by above already guarantees one row per key. Asserted rather than
    # assumed because the scraper's resume logic dedupes against a `done` snapshot
    # taken once, so a duplicated key here becomes a duplicated fetch.
    assert agg["employer_name_key"].n_unique() == agg.height, \
        "duplicate employer_name_key in worklist"

    agg.write_csv(OUT)
    print(f"  wrote {OUT}: {agg.height:,} distinct employer keys")
    print(f"  with at least one FEIN: "
          f"{agg.filter(pl.col('fein_candidates') != '').height:,}")
    print(f"  est. runtime at 2 calls x 1.5s: "
          f"{agg.height * 3 / 3600:.1f} h")


if __name__ == "__main__":
    main()
