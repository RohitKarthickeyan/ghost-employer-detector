"""Diff `run()` output against the Foundry snapshot in out/foundry_snapshot/."""
import sys
from pathlib import Path

import polars as pl

from pipeline.run import run

SNAP = Path(__file__).resolve().parent.parent / "out" / "foundry_snapshot"
KEYS = {"employer_objects": "employer_id", "lca_filing_objects": "case_number", "employer_edges": "edge_id",
        "qa_checks": "check_name", "employer_scored": "employer_name_key"}


def _norm(e: pl.Expr, dt) -> pl.Expr:
    if isinstance(dt, pl.List):
        return e.list.eval(pl.element().cast(pl.String)).list.join("\x1f")
    return e.cast(pl.String)


def compare(local: pl.DataFrame, snap: pl.DataFrame, key: str) -> dict:
    lk, sk = set(local[key].cast(pl.String)), set(snap[key].cast(pl.String))
    cols = [c for c in local.columns if c in snap.columns and c != key]
    j = local.with_columns(pl.col(key).cast(pl.String)).join(
        snap.with_columns(pl.col(key).cast(pl.String)), on=key, suffix="__s")
    mismatch = {}
    for c in cols:
        a, b, da, db = pl.col(c), pl.col(c + "__s"), local.schema[c], snap.schema[c]
        if all(d.is_numeric() or d == pl.Boolean for d in (da, db)):
            a, b = a.cast(pl.Float64), b.cast(pl.Float64)
            close = ((a - b).abs() <= 1e-9 * pl.max_horizontal(a.abs(), b.abs())) | (a == b)
            bad = ~(close.fill_null(False) | (a.is_null() & b.is_null()))
        else:
            bad = _norm(a, da).ne_missing(_norm(b, db))
        n = j.select(bad.sum()).item()
        if n:
            mismatch[c] = n
    return {"rows": (local.height, snap.height), "only_local": len(lk - sk), "only_snap": len(sk - lk),
            "cols_only_local": sorted(set(local.columns) - set(snap.columns)),
            "cols_only_snap": sorted(set(snap.columns) - set(local.columns)), "mismatch": mismatch}


def clean(r: dict) -> bool:
    return (r["rows"][0] == r["rows"][1] and not (r["only_local"] or r["only_snap"] or r["cols_only_local"]
            or r["cols_only_snap"] or r["mismatch"]))


if __name__ == "__main__":
    f, ok = run(), True
    for name, key in KEYS.items():
        r = compare(f[name], pl.read_parquet(SNAP / f"{name}.parquet"), key)
        good = clean(r)
        ok &= good
        print(f"{'OK  ' if good else 'DIFF'} {name}: " + ", ".join(f"{k}={v}" for k, v in r.items()))
    sys.exit(0 if ok else 1)
