import argparse
import sys
import time

import polars as pl

from pipeline import io
from pipeline.allowlist import multitenancy_allowlist
from pipeline.base import employer_base
from pipeline.behavior import employer_behavior
from pipeline.duplication import employer_duplication
from pipeline.graph import employer_edges, employer_graph, graph_hub_attributes
from pipeline.poc import employer_poc
from pipeline.sos import employer_sos
from pipeline.clean import clean_bls, clean_lca, clean_uscis
from pipeline.export import DB, export
from pipeline.enrich import lca_enriched
from pipeline.network import employer_network
from pipeline.objects import employer_objects, lca_filing_objects
from pipeline.qa import qa_checks
from pipeline.scored import employer_scored
from pipeline.uscis import employer_uscis


def dry() -> None:
    for name in io.INPUTS:
        p = io.path(name)
        if p.exists():
            rows = pl.scan_csv(p, infer_schema=False).select(pl.len()).collect().item()
            print(f"{name:14} found    {rows:>8,} rows  {p.stat().st_size / 1e6:8.1f} MB")
        else:
            print(f"{name:14} MISSING  {p}")


def run(read=io.read) -> dict:
    f = {}
    f["clean_lca"] = clean_lca(*(read(f"lca_fy{y}") for y in (2024, 2025, 2026)))
    f["clean_uscis"] = clean_uscis(*(read(f"uscis_fy{y}") for y in io.ALIGNED_FY))
    f["clean_bls"] = clean_bls(read("bls_tx"))
    f["lca_enriched"] = lca_enriched(f["clean_lca"], f["clean_bls"])
    f["employer_base"] = employer_base(f["lca_enriched"])
    f["employer_network"] = employer_network(f["employer_base"])
    f["employer_uscis"] = employer_uscis(f["employer_network"], f["clean_uscis"])
    poc = read("lca_poc")
    f["multitenancy_allowlist"] = multitenancy_allowlist(f["clean_lca"], poc)
    f["employer_graph"] = employer_graph(f["clean_lca"], f["employer_uscis"], poc)
    f["employer_edges"] = employer_edges(f["clean_lca"], f["employer_graph"], poc)
    f["graph_hub_attributes"] = graph_hub_attributes(f["clean_lca"])
    f["employer_duplication"] = employer_duplication(f["lca_enriched"], f["employer_base"])
    f["employer_behavior"] = employer_behavior(f["lca_enriched"], f["employer_uscis"])
    f["employer_poc"] = employer_poc(poc, f["clean_lca"])
    f["employer_sos"] = employer_sos(f["employer_base"], read("sos_results"))
    f["employer_scored"] = employer_scored(*(f[k] for k in ("employer_base", "employer_uscis", "employer_graph",
                                           "employer_behavior", "employer_duplication", "employer_sos",
                                           "multitenancy_allowlist", "clean_lca")), poc, f["employer_poc"])
    f["employer_objects"] = employer_objects(*(f[k] for k in ("employer_scored", "employer_base", "employer_sos",
                                               "employer_graph", "employer_poc")))
    f["lca_filing_objects"] = lca_filing_objects(f["clean_lca"], poc)
    f["qa_checks"] = qa_checks(f)
    return f


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--old", action="store_true", help="old inputs and FY2024-FY2025 window")
    if ap.parse_args().dry:
        dry()
    else:
        t = time.perf_counter()
        f = run()
        for name, df in f.items():
            print(f"{name:22} {df.height:>8,} rows")
        qa = f["qa_checks"]
        for name, value, expected, result in qa.filter(pl.col("result") == "FAIL").iter_rows():
            print(f"FAIL {name}: {value} (expected {expected})")
        fails = (qa["result"] == "FAIL").sum()
        print(f"qa: {qa.height - fails} PASS, {fails} FAIL; done in {time.perf_counter() - t:.1f}s")
        export(f)
        print(f"wrote {DB} ({DB.stat().st_size / 1e6:.1f} MB)")
        sys.exit(1 if fails else 0)
