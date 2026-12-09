# GRAIN: employer. Row count equals employer_base. Hub collapsed to employer before the join.
# Join miss and genuine zero kept apart: conversion_ratio null when not in hub or no aligned positions.
import polars as pl

SUMS = ["adjudicated_matched", "adjudicated_all", "approvals", "denials"]


def employer_uscis(net, uscis):
    agg = uscis.group_by("employer_name_key").agg(
        *[pl.col(c).sum() for c in SUMS],
        uscis_fy_count=pl.col("fy").drop_nulls().n_unique(),
        fein_set=pl.col("tax_id_last4").drop_nulls().unique(),
    )
    df = net.join(agg, on="employer_name_key", how="left").with_columns(
        in_uscis_hub=pl.col("adjudicated_matched").is_not_null().cast(pl.Int32))
    hub = pl.col("in_uscis_hub") == 1
    return df.with_columns(
        *[pl.col(c).fill_null(0) for c in SUMS],
        conversion_ratio=pl.when(hub & (pl.col("positions_aligned") > 0))
                           .then(pl.col("adjudicated_matched") / pl.col("positions_aligned")),
        fein_agrees=pl.when(hub).then(pl.col("fein_set").list.contains(pl.col("fein_last4")).cast(pl.Int32)),
    ).drop("fein_set")
