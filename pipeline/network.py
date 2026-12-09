# GRAIN: employer. Row count equals employer_base. Cluster sizes only, no scoring.
import polars as pl

CLUSTERS = {
    "cluster_addr_key": "address_cluster_size",
    "employer_phone": "phone_cluster_size",
    "preparer_email": "preparer_cluster_size",
    "preparer_business_name": "preparer_firm_cluster_size",
    "attorney_email": "attorney_cluster_size",
    "lawfirm_name": "lawfirm_cluster_size",
}


def employer_network(base):
    df = base.with_columns(cluster_addr_key=pl.concat_str(
        [pl.col(c).fill_null("") for c in ("employer_address", "employer_city", "employer_zip")],
        separator="|").str.to_uppercase())
    out = df
    for src, name in CLUSTERS.items():
        # blank keys are not a cluster
        counts = (df.filter(pl.col(src).fill_null("").str.strip_chars() != "")
                    .group_by(src).agg(pl.col("employer_name_key").n_unique().alias(name)))
        out = out.join(counts, on=src, how="left").with_columns(pl.col(name).fill_null(1))
    return out.with_columns(max_cluster_size=pl.max_horizontal(*CLUSTERS.values())).with_columns(
        in_any_cluster=(pl.col("max_cluster_size") > 1).cast(pl.Int32))
