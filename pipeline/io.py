import sys
from pathlib import Path

import polars as pl

OUT = Path(__file__).resolve().parents[1] / "out"
OLD = "--old" in sys.argv  # pre-refresh inputs (out/old_inputs/) and window, for snapshot parity (decision 029)
ALIGNED_FY = [2024, 2025] if OLD else [2024, 2025, 2026]  # LCA and USCIS both complete
USCIS_WINDOW_END = pl.date(ALIGNED_FY[-1], 9, 30)
OLD_INPUTS = {"lca_fy2026", "uscis_fy2024", "uscis_fy2025", "lca_poc"}
INPUTS = ["lca_fy2024", "lca_fy2025", "lca_fy2026", *(f"uscis_fy{y}" for y in ALIGNED_FY), "bls_tx", "lca_poc", "sos_results"]


def path(name: str) -> Path:
    return (OUT / "old_inputs" if OLD and name in OLD_INPUTS else OUT) / f"{name}.csv"


def read(name: str) -> pl.DataFrame:
    """All columns as strings (data-sources.md: cast only after filtering); quoted "" is null, as Foundry reads it."""
    return pl.read_csv(path(name), infer_schema=False, null_values=[""])
