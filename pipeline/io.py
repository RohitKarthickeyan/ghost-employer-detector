from pathlib import Path

import polars as pl

OUT = Path(__file__).resolve().parents[1] / "out"
INPUTS = ["lca_fy2024", "lca_fy2025", "lca_fy2026", "uscis_fy2024", "uscis_fy2025", "bls_tx", "lca_poc", "sos_results"]


def path(name: str) -> Path:
    return OUT / f"{name}.csv"


def read(name: str) -> pl.DataFrame:
    """All columns as strings (data-sources.md: cast only after filtering); quoted "" is null, as Foundry reads it."""
    return pl.read_csv(path(name), infer_schema=False, null_values=[""])
