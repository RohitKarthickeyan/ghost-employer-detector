"""Extract the EMPLOYER_POC_* block from the DOL LCA files.

Grain: one LCA application, one row per CASE_NUMBER (deduped, trap 8).

Separate sidecar rather than an edit to narrow_lca.py's KEEP, so no existing dataset
is re-uploaded and no rebuild is triggered. Filter is identical to narrow_lca.py.
"""
import re
import sys
from pathlib import Path

import polars as pl

SRC_DIR = Path("Data/LCA")
OUT_PATH = Path("out/lca_poc.csv")

CERTIFIED = ["Certified", "Certified - Withdrawn"]
FILTER_COLS = ["EMPLOYER_STATE", "VISA_CLASS", "CASE_STATUS"]
ANCHOR = ["CASE_NUMBER", "EMPLOYER_NAME"]
POC_PREFIX = "EMPLOYER_POC_"


def narrow(path):
    m = re.search(r"FY(\d{4}).*?Q(\d)", path.name, re.I)
    if not m:
        raise ValueError(f"cannot parse FY/quarter from {path.name}")
    fy, q = m.group(1), m.group(2)

    head = pl.read_excel(path, engine="calamine", read_options={"n_rows": 1})
    poc_cols = sorted(c for c in head.columns if c.startswith(POC_PREFIX))
    want = ANCHOR + poc_cols
    src_cols = want + [c for c in FILTER_COLS if c not in want]

    df = pl.read_excel(path, engine="calamine", columns=src_cols,
                       schema_overrides={c: pl.String for c in src_cols})
    total = df.height
    df = df.filter(
        (pl.col("EMPLOYER_STATE") == "TX")
        & (pl.col("VISA_CLASS") == "H-1B")
        & (pl.col("CASE_STATUS").is_in(CERTIFIED))
    ).select(want).with_columns(pl.lit(f"{fy}Q{q}").alias("source_file"))

    print(f"  {path.name:44s} {total:>8,} -> {df.height:>7,}   poc_cols={len(poc_cols)}")
    return df


def main():
    files = sorted(SRC_DIR.glob("*.xlsx"))
    if not files:
        sys.exit(f"no xlsx found in {SRC_DIR}")

    print(f"extracting {POC_PREFIX}* from {len(files)} files: TX + H-1B + certified")
    df = pl.concat([narrow(p) for p in files], how="diagonal")
    poc_cols = sorted(c for c in df.columns if c.startswith(POC_PREFIX))

    print(f"\n  pre-dedupe {df.height:,} rows, {df['CASE_NUMBER'].n_unique():,} distinct cases")
    for c in poc_cols:
        nn = df[c].is_not_null().sum()
        print(f"    {c:32s} {100.0 * nn / df.height:6.2f}% populated")

    df = df.sort(["CASE_NUMBER", "source_file"]).unique(
        subset=["CASE_NUMBER"], keep="first", maintain_order=True)

    OUT_PATH.parent.mkdir(exist_ok=True)
    df.write_csv(OUT_PATH)
    print(f"\n  {OUT_PATH}: {df.height:,} rows  {df.width} cols")
    print(f"  {', '.join(df.columns)}")


if __name__ == "__main__":
    main()
