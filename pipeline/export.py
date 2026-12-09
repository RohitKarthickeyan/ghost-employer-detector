import hashlib
import os
import json
import sqlite3
from pathlib import Path

import polars as pl

from pipeline import io

DB = Path(__file__).resolve().parents[1] / "web" / "data" / "ghost.sqlite"
TABLES = {"employer": "employer_objects", "lca_filing": "lca_filing_objects",
          "employer_edge": "employer_edges", "qa_check": "qa_checks"}
# Only what web/ reads (keeps the committed artifact under GitHub's 50 MB warning).
COLUMNS = {"lca_filing": ["employer_id", "case_number", "filing_date", "job_title", "soc_code", "pw_wage_level",
                          "wage_from_annual", "prevailing_wage_annual", "worksite_city", "worksite_state",
                          "lawfirm_name", "preparer_business_name"]}
INDEXES = ["employer(employer_id)", "employer(risk_tier, risk_score)", "lca_filing(employer_id)",
           "employer_edge(src)", "employer_edge(dst)", "employer_edge(component_id)"]


def data_version() -> str:
    h = hashlib.sha256()
    for p in [*(io.path(n) for n in io.INPUTS), *sorted(Path(__file__).parent.glob("*.py")), Path(__file__).parent.parent / "prep" / "normalize.py"]:
        h.update(p.read_bytes())
    return h.hexdigest()[:12]


def _sql_type(t) -> str:
    return "INTEGER" if t.is_integer() or t == pl.Boolean else "REAL" if t.is_float() else "TEXT"


def export(f: dict, db: Path = DB, version: str | None = None) -> None:
    db.parent.mkdir(parents=True, exist_ok=True)
    tmp = db.with_suffix(".tmp")
    tmp.unlink(missing_ok=True)
    con = sqlite3.connect(tmp)
    for table, frame in TABLES.items():
        src = f[frame].select(COLUMNS[table]) if table in COLUMNS else f[frame]
        df = src.with_columns(
            *(pl.col(c).map_elements(lambda v: json.dumps(v.to_list() if isinstance(v, pl.Series) else v), return_dtype=pl.String) for c, t in src.schema.items()
              if isinstance(t, (pl.List, pl.Array, pl.Struct))),
            pl.col(pl.Date, pl.Datetime).cast(pl.String))
        cols = ", ".join(f'"{c}" {_sql_type(t)}' for c, t in df.schema.items())
        con.execute(f"CREATE TABLE {table} ({cols})")
        con.executemany(f"INSERT INTO {table} VALUES ({', '.join('?' * df.width)})", df.iter_rows())
    for i, ix in enumerate(INDEXES):
        con.execute(f"CREATE INDEX ix{i} ON {ix}")
    qa = "FAIL" if (f["qa_checks"]["result"] == "FAIL").any() else "PASS"
    con.execute("CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT)")
    con.executemany("INSERT INTO meta VALUES (?, ?)", [("data_version", version or data_version()), ("qa_status", qa)])
    con.commit()
    con.execute("VACUUM")
    con.close()
    os.replace(tmp, db)  # atomic: readers never see a half-written db


if __name__ == "__main__":
    from pipeline.run import run
    export(run())
    print(f"wrote {DB} ({DB.stat().st_size / 1e6:.1f} MB)")
