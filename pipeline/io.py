from pathlib import Path

import polars as pl

OUT = Path(__file__).resolve().parents[1] / "out"
ALIGNED_FY = [2024, 2025, 2026]  # LCA and USCIS both complete (decision 029)
USCIS_WINDOW_END = pl.date(ALIGNED_FY[-1], 9, 30)
INPUTS = ["lca_fy2024", "lca_fy2025", "lca_fy2026", *(f"uscis_fy{y}" for y in ALIGNED_FY), "bls_tx", "lca_poc", "sos_results"]


def path(name: str) -> Path:
    return OUT / f"{name}.csv"


def read(name: str) -> pl.DataFrame:
    """All columns as strings (data-sources.md: cast only after filtering); quoted "" is null."""
    return pl.read_csv(path(name), infer_schema=False, null_values=[""])
