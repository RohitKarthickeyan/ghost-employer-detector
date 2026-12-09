"""Tasks 2.1 / 2.2 - narrow DOL LCA disclosure files to the TX H-1B certified subset.

Grain: one LCA application.

Globs every xlsx in Data/LCA/ and groups by the fiscal year in the filename, so adding
the missing quarterly files and re-running is all that is needed to complete the data.
One CSV per fiscal year; the union ACROSS fiscal years happens in Foundry, where
unionByName(allowMissingColumns=True) handles the confirmed 97 vs 98 column drift.

No dedupe here. Cases appear in more than one file and an arbitrary keep makes the
fiscal-year tag nondeterministic (trap 8); clean_lca dedupes with an ordered window.

No employer_name_key here either. This stays a pure filter-and-prune so the key is
computed in exactly one place per consumer, from the shared normalization.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

import polars as pl

SRC_DIR = Path("Data/LCA")
OUT_DIR = Path("out")

CERTIFIED = ["Certified", "Certified - Withdrawn"]

# CLAUDE.md section 3, with the two column names corrected against the real files:
# AGENT_ATTORNEY_NAME does not exist (it is LAST/FIRST/MIDDLE) and the dependency
# flag is H_1B_DEPENDENT, not H1B_DEPENDENT.
KEEP = [
    "CASE_NUMBER", "CASE_STATUS", "VISA_CLASS", "RECEIVED_DATE", "DECISION_DATE",
    "BEGIN_DATE", "END_DATE",
    "SOC_CODE", "SOC_TITLE", "JOB_TITLE", "FULL_TIME_POSITION",
    "TOTAL_WORKER_POSITIONS", "NEW_EMPLOYMENT", "CONTINUED_EMPLOYMENT",
    "CHANGE_PREVIOUS_EMPLOYMENT", "NEW_CONCURRENT_EMPLOYMENT", "CHANGE_EMPLOYER",
    "AMENDED_PETITION",
    "EMPLOYER_NAME", "TRADE_NAME_DBA", "EMPLOYER_ADDRESS1", "EMPLOYER_CITY",
    "EMPLOYER_STATE", "EMPLOYER_POSTAL_CODE", "EMPLOYER_PHONE", "EMPLOYER_FEIN",
    "NAICS_CODE",
    "AGENT_REPRESENTING_EMPLOYER", "AGENT_ATTORNEY_LAST_NAME",
    "AGENT_ATTORNEY_FIRST_NAME", "AGENT_ATTORNEY_EMAIL_ADDRESS",
    "AGENT_ATTORNEY_PHONE", "LAWFIRM_NAME_BUSINESS_NAME", "LAWFIRM_BUSINESS_FEIN",
    "SECONDARY_ENTITY", "SECONDARY_ENTITY_BUSINESS_NAME",
    "WORKSITE_WORKERS", "WORKSITE_ADDRESS1", "WORKSITE_CITY", "WORKSITE_STATE",
    "WORKSITE_POSTAL_CODE", "TOTAL_WORKSITE_LOCATIONS",
    "WAGE_RATE_OF_PAY_FROM", "WAGE_RATE_OF_PAY_TO", "WAGE_UNIT_OF_PAY",
    "PREVAILING_WAGE", "PW_UNIT_OF_PAY", "PW_WAGE_LEVEL", "PW_OES_YEAR",
    "H_1B_DEPENDENT", "WILLFUL_VIOLATOR", "SUPPORT_H1B", "STATUTORY_BASIS",
    "PREPARER_LAST_NAME", "PREPARER_FIRST_NAME", "PREPARER_BUSINESS_NAME",
    "PREPARER_EMAIL",
]

FILTER_COLS = ["EMPLOYER_STATE", "VISA_CLASS", "CASE_STATUS"]

# DOL header drift, verified across all nine files 2026-08-06. Only ONE column is
# spelled differently and only in one file: FY2025 Q1 publishes the dependency flag as
# H-1B_DEPENDENT (hyphen) while the other eight use H_1B_DEPENDENT (underscore).
# Without this the column is silently dropped for that quarter and the diagonal concat
# backfills null for all 11,688 FY2025 Q1 rows, which reads downstream as "not
# dependent" rather than "not read". Map source spelling -> canonical name.
COLUMN_ALIASES = {
    "H-1B_DEPENDENT": "H_1B_DEPENDENT",
}


def parse_name(path):
    """-> (fy, quarter) from the filename. Tolerates the FY2026 'Dislclosure' typo."""
    m = re.search(r"FY(\d{4}).*?Q(\d)", path.name, re.I)
    if not m:
        raise ValueError(f"cannot parse FY/quarter from {path.name}")
    return m.group(1), m.group(2)


def narrow(path):
    fy, q = parse_name(path)
    head = pl.read_excel(path, engine="calamine", read_options={"n_rows": 1})

    # canonical name -> the name this particular file actually uses
    canon = {COLUMN_ALIASES.get(c, c): c for c in head.columns}
    present = [c for c in KEEP if c in canon]
    missing = [c for c in KEEP if c not in canon]
    src_cols = [canon[c] for c in present]
    renames = {canon[c]: c for c in present if canon[c] != c}

    df = pl.read_excel(path, engine="calamine", columns=src_cols,
                       schema_overrides={c: pl.String for c in src_cols})
    if renames:
        df = df.rename(renames)
    total = df.height

    df = df.filter(
        (pl.col("EMPLOYER_STATE") == "TX")
        & (pl.col("VISA_CLASS") == "H-1B")
        & (pl.col("CASE_STATUS").is_in(CERTIFIED))
    ).with_columns([
        pl.lit(fy).alias("source_file_fy"),
        pl.lit(q).alias("source_file_quarter"),
    ])

    print(f"  {path.name:44s} FY{fy} Q{q}  {total:>8,} -> {df.height:>7,}"
          + (f"   missing: {','.join(missing)}" if missing else "")
          + (f"   renamed: {renames}" if renames else ""))
    return fy, df


def main():
    files = sorted(SRC_DIR.glob("*.xlsx"))
    if not files:
        sys.exit(f"no xlsx found in {SRC_DIR}")

    by_fy = defaultdict(list)
    print(f"narrowing {len(files)} file(s): TX + H-1B + certified")
    for p in files:
        fy, df = narrow(p)
        by_fy[fy].append(df)

    grand = 0
    print()
    for fy in sorted(by_fy):
        # diagonal concat mirrors unionByName(allowMissingColumns=True)
        merged = pl.concat(by_fy[fy], how="diagonal")
        out = OUT_DIR / f"lca_fy{fy}.csv"
        merged.write_csv(out)
        grand += merged.height
        qs = sorted(merged["source_file_quarter"].unique().to_list())
        print(f"  {out}: {merged.height:>7,} rows  {merged.width} cols  "
              f"quarters={','.join(qs)}")
        if len(qs) < 4 and fy in ("2024", "2025"):
            print(f"      WARNING: FY{fy} has {len(qs)} of 4 quarters. "
                  f"The aligned window against USCIS will be understated.")
    print(f"\n  total pre-dedupe rows: {grand:,}")


if __name__ == "__main__":
    main()
