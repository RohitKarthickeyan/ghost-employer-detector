# GRAIN: employer. The employer's own point of contact, a link family separate from representation (decision 015).
# Ungated peer counts; the allowlist gates them downstream. Counts and flags 0, never null.
import polars as pl

# Keys imported from the graph, never copied (trap 5).
from pipeline.graph import _address_key, poc_attribute_values

ZERO = ["poc_peer_count_email", "poc_peer_count_person", "poc_peer_count_phone", "poc_peer_count_address",
        "poc_distinct_emails", "poc_distinct_persons", "poc_peer_count_any", "poc_address_differs_from_employer"]


def employer_poc(poc, lca):
    k = "employer_name_key"
    df = poc.join(lca.select("CASE_NUMBER", k, "filing_date", "EMPLOYER_ADDRESS1", "EMPLOYER_CITY", "EMPLOYER_POSTAL_CODE"),
                  on="CASE_NUMBER", how="inner").filter(pl.col(k).fill_null("").str.strip_chars() != "")

    attrs = poc_attribute_values(poc, lca).select(k, "attr_slot", "attr_value").with_columns(
        degree=pl.col(k).n_unique().over("attr_slot", "attr_value"))
    per_slot = attrs.group_by(k, "attr_slot").agg(peers=(pl.col("degree") - 1).max(), n=pl.col("attr_value").n_unique())
    pivot = lambda slot, col: pl.col(col).filter(pl.col("attr_slot") == slot).max()
    pivoted = per_slot.group_by(k).agg(
        **{f"poc_peer_count_{s}": pivot(f"poc_{s}", "peers") for s in ("email", "person", "phone", "address")},
        poc_distinct_emails=pivot("poc_email", "n"), poc_distinct_persons=pivot("poc_person", "n"))

    # one peer reached through two slots counts once
    shared = attrs.filter(pl.col("degree") > 1)
    any_peers = (shared.join(shared, on=["attr_slot", "attr_value"]).filter(pl.col(k) != pl.col(f"{k}_right"))
                       .group_by(k).agg(poc_peer_count_any=pl.col(f"{k}_right").n_unique()))

    c = pl.col
    addr = (df.select(k, poc_addr=_address_key("EMPLOYER_POC_ADDRESS1", "EMPLOYER_POC_CITY", "EMPLOYER_POC_POSTAL_CODE"),
                      emp_addr=_address_key("EMPLOYER_ADDRESS1", "EMPLOYER_CITY", "EMPLOYER_POSTAL_CODE"))
              .drop_nulls().group_by(k).agg(poc_address_differs_from_employer=(c("poc_addr") != c("emp_addr")).max()))

    # Display contact from the most recent filing; CASE_NUMBER breaks ties (trap 6).
    parts = [c(f"EMPLOYER_POC_{p}_NAME") for p in ("FIRST", "MIDDLE", "LAST")]
    # matches the Foundry display name: blank, NA, N/A, NONE, NOT APPLICABLE parts are dropped
    name = pl.concat_str([pl.when(~x.str.strip_chars(" ").str.to_uppercase().is_in(["", "NA", "N/A", "NONE", "NOT APPLICABLE"])).then(x.str.strip_chars(" "))
                          for x in parts],
                         separator=" ", ignore_nulls=True)
    contact = (df.sort(["filing_date", "CASE_NUMBER"], descending=True, nulls_last=True).unique(k, keep="first")
                 .select(k, employer_poc_name=name, employer_poc_job_title=c("EMPLOYER_POC_JOB_TITLE").str.strip_chars(" "),
                         employer_poc_as_of_date=c("filing_date")))

    base = lca.select(k).filter(c(k).fill_null("").str.strip_chars() != "").unique()
    out = base.join(pivoted, on=k, how="left").join(any_peers, on=k, how="left").join(addr, on=k, how="left")
    return out.with_columns(*[c(z).fill_null(0).cast(pl.Int32) for z in ZERO]).select(k, *ZERO).join(contact, on=k, how="left")
