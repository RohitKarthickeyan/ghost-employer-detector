import argparse

import polars as pl

from pipeline import io


def dry() -> None:
    for name in io.INPUTS:
        p = io.path(name)
        if p.exists():
            rows = pl.scan_csv(p, infer_schema=False).select(pl.len()).collect().item()
            print(f"{name:14} found    {rows:>8,} rows  {p.stat().st_size / 1e6:8.1f} MB")
        else:
            print(f"{name:14} MISSING  {p}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true", required=True)
    ap.parse_args()
    dry()
