"""Task 2.4 - narrow BLS OEWS to Texas state-level detailed occupations.

Grain: state x SOC.

The downloaded workbook is the "all data" release, a superset of the state file:
AREA_TYPE 2 is state level, and PRIM_STATE TX with I_GROUP cross-industry gives the
same rows the state file would.

BLS uses * for suppressed and # for above-ceiling. Both force numeric columns to
string, so they are cleared here before anything tries to cast (CLAUDE.md section 3).
Values stay as strings for upload; typing happens in the Foundry transform.
"""
import polars as pl

SRC = "Data/BLS/oesm25all/all_data_M_2025.xlsx"
SHEET = "All May 2025 data"
OUT = "out/bls_tx.csv"

COLS = ["AREA_TITLE", "AREA_TYPE", "PRIM_STATE", "I_GROUP", "O_GROUP",
        "OCC_CODE", "OCC_TITLE", "TOT_EMP", "A_MEAN", "A_MEDIAN", "A_PCT25", "A_PCT10"]
WAGE_COLS = ["A_MEAN", "A_MEDIAN", "A_PCT25", "A_PCT10"]
SUPPRESSED = ["*", "#"]


def main():
    df = pl.read_excel(SRC, engine="calamine", sheet_name=SHEET, columns=COLS,
                       schema_overrides={c: pl.String for c in COLS})
    print(f"read {df.height:,} rows")

    tx = df.filter(
        (pl.col("AREA_TYPE") == "2")
        & (pl.col("PRIM_STATE") == "TX")
        & (pl.col("I_GROUP") == "cross-industry")
        & (pl.col("O_GROUP") == "detailed")
    )
    print(f"  TX state-level detailed cross-industry: {tx.height:,}")

    n_supp = tx.filter(pl.any_horizontal(
        [pl.col(c).is_in(SUPPRESSED) for c in WAGE_COLS])).height
    print(f"  rows with a suppressed/above-ceiling marker: {n_supp}")

    # clear markers before any cast; keep the row and record that it was suppressed
    tx = tx.with_columns([
        pl.when(pl.col(c).is_in(SUPPRESSED)).then(None).otherwise(pl.col(c)).alias(c)
        for c in WAGE_COLS
    ]).with_columns(
        pl.when(pl.col("A_MEAN").is_null()).then(pl.lit("1")).otherwise(pl.lit("0"))
        .alias("wage_suppressed")
    )

    out = tx.select(["OCC_CODE", "OCC_TITLE", "TOT_EMP",
                     "A_MEAN", "A_MEDIAN", "A_PCT25", "A_PCT10", "wage_suppressed"])
    out.write_csv(OUT)
    print(f"  wrote {OUT}: {out.height:,} rows, {out.width} cols")
    print(f"  distinct OCC_CODE: {out['OCC_CODE'].n_unique():,}")


if __name__ == "__main__":
    main()
