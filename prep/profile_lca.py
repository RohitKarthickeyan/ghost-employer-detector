"""Task 0.3 - resolve the FY2026 row count anomaly.

Reads each LCA file and reports grain and date-window facts so we can tell whether
FY2026 Q2's 1,039,355 rows are genuine application volume or a different grain.
Everything is read as string; no casting here.
"""
import sys
import polars as pl

FILES = [
    ("FY2024", "Data/LCA/LCA_Disclosure_Data_FY2024_Q4.xlsx"),
    ("FY2025", "Data/LCA/LCA_Disclosure_Data_FY2025_Q4.xlsx"),
    ("FY2026", "Data/LCA/LCA_Disclosure_Data_FY2026_Q4.xlsx"),
]

COLS = ["CASE_NUMBER", "CASE_STATUS", "VISA_CLASS", "RECEIVED_DATE", "EMPLOYER_STATE"]


def profile(tag, path):
    df = pl.read_excel(
        path,
        engine="calamine",
        columns=COLS,
        schema_overrides={c: pl.String for c in COLS},
    )
    n = df.height
    ncase = df["CASE_NUMBER"].n_unique()
    print(f"\n### {tag}  {path}")
    print(f"  rows              : {n:,}")
    print(f"  distinct CASE_NUM : {ncase:,}   dup ratio {n / max(1, ncase):.3f}x")
    print(f"  null CASE_NUM     : {df['CASE_NUMBER'].null_count():,}")

    rd = df["RECEIVED_DATE"].drop_nulls()
    print(f"  RECEIVED_DATE min : {rd.min()}")
    print(f"  RECEIVED_DATE max : {rd.max()}")

    print("  VISA_CLASS        :")
    for row in df["VISA_CLASS"].value_counts(sort=True).head(6).iter_rows():
        print(f"      {str(row[0]):20s} {row[1]:>9,}")

    tx = df.filter(pl.col("EMPLOYER_STATE") == "TX").height
    print(f"  EMPLOYER_STATE=TX : {tx:,}")

    keep = df.filter(
        (pl.col("EMPLOYER_STATE") == "TX")
        & (pl.col("VISA_CLASS") == "H-1B")
        & (pl.col("CASE_STATUS").is_in(["Certified", "Certified - Withdrawn"]))
    )
    print(f"  >> after TX + H-1B + certified filter: {keep.height:,}")
    return n, ncase, keep.height


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    total = 0
    for tag, path in FILES:
        if only and tag != only:
            continue
        total += profile(tag, path)[2]
    if not only:
        print(f"\n=== combined post-filter rows (pre-dedupe): {total:,} ===")
