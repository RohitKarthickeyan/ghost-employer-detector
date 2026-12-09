"""Task 2.3 - narrow the USCIS H-1B Employer Data Hub extract.

Grain: employer x fiscal year.

The file is UTF-16 and TAB separated despite its .csv extension, and its headers carry
trailing whitespace. It is already filtered to Texas.

FY2026 is dropped on purpose (CLAUDE.md section 3): adjudication lags filing, and a
partial recent year depresses every recent filer's ratio.
"""
import pandas as pd

from normalize import employer_name_key

SRC = "Data/USCIS/Employer Information 2026-11-18.csv"
KEEP_FY = {"2024", "2025"}

# CLAUDE.md section 4 restricts the LCA denominator to NEW_EMPLOYMENT + CHANGE_EMPLOYER
# positions, so the numerator has to be the matching petition types, not a blanket total.
MATCHED = [
    "New Employment Approval", "New Employment Denial",
    "Change of Employer Approval", "Change of Employer Denial",
]
ALL_ADJ = MATCHED + [
    "Continuation Approval", "Continuation Denial",
    "Change with Same Employer Approval", "Change with Same Employer Denial",
    "New Concurrent Approval", "New Concurrent Denial",
    "Amended Approval", "Amended Denial",
]


def main():
    df = pd.read_csv(SRC, sep="\t", encoding="utf-16", dtype=str).fillna("")
    df.columns = [c.strip() for c in df.columns]
    print(f"read {len(df):,} rows, {len(df.columns)} cols")

    before = len(df)
    df = df[df["Employer (Petitioner) Name"].str.strip() != ""]
    print(f"  dropped {before - len(df):,} rows with blank employer name")

    df["employer_name_key"] = df["Employer (Petitioner) Name"].map(employer_name_key)
    df["tax_id_last4"] = df["Tax ID"].str.strip()

    for c in ALL_ADJ:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0).astype(int)

    df["adjudicated_matched"] = df[MATCHED].sum(axis=1)
    df["adjudicated_all"] = df[ALL_ADJ].sum(axis=1)

    out_cols = [
        "Fiscal Year", "Employer (Petitioner) Name", "employer_name_key",
        "tax_id_last4", "Industry (NAICS) Code", "Petitioner City",
        "Petitioner State", "Petitioner Zip Code",
        "adjudicated_matched", "adjudicated_all",
    ] + ALL_ADJ

    # Spaces and parentheses in column names force backticks through every downstream
    # query. Rename once, here, rather than everywhere later.
    rename = {
        "Fiscal Year": "fiscal_year",
        "Employer (Petitioner) Name": "employer_name",
        "Industry (NAICS) Code": "naics_code",
        "Petitioner City": "petitioner_city",
        "Petitioner State": "petitioner_state",
        "Petitioner Zip Code": "petitioner_zip",
    }
    rename.update({c: c.lower().replace(" ", "_") for c in ALL_ADJ})

    for fy in sorted(KEEP_FY):
        sub = df[df["Fiscal Year"].str.strip() == fy][out_cols].rename(columns=rename)
        path = f"out/uscis_fy{fy}.csv"
        sub.to_csv(path, index=False)
        print(f"  {path}: {len(sub):,} rows  "
              f"adjudicated_matched={sub['adjudicated_matched'].sum():,}  "
              f"adjudicated_all={sub['adjudicated_all'].sum():,}")

    dropped = df[~df["Fiscal Year"].str.strip().isin(KEEP_FY)]
    print(f"  excluded FY2026 and other: {len(dropped):,} rows (per section 3)")


if __name__ == "__main__":
    main()
