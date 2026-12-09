import argparse
import time

import polars as pl

from pipeline import io
from pipeline.clean import clean_bls, clean_lca, clean_uscis
from pipeline.enrich import lca_enriched


def dry() -> None:
    for name in io.INPUTS:
        p = io.path(name)
        if p.exists():
            rows = pl.scan_csv(p, infer_schema=False).select(pl.len()).collect().item()
            print(f"{name:14} found    {rows:>8,} rows  {p.stat().st_size / 1e6:8.1f} MB")
        else:
            print(f"{name:14} MISSING  {p}")


def run() -> dict:
    f = {}
    f["clean_lca"] = clean_lca(*(io.read(f"lca_fy{y}") for y in (2024, 2025, 2026)))
    f["clean_uscis"] = clean_uscis(io.read("uscis_fy2024"), io.read("uscis_fy2025"))
    f["clean_bls"] = clean_bls(io.read("bls_tx"))
    f["lca_enriched"] = lca_enriched(f["clean_lca"], f["clean_bls"])
    return f


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    if ap.parse_args().dry:
        dry()
    else:
        t = time.perf_counter()
        for name, df in run().items():
            print(f"{name:16} {df.height:>8,} rows")
        print(f"done in {time.perf_counter() - t:.1f}s")
