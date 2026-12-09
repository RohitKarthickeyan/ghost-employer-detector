# Project map

File paths. Pipeline stage names are the module names in `pipeline/CONTEXT.md`.

## Source data (downloaded, read-only)

| Path | Contents |
|---|---|
| `Data/LCA/LCA_Disclosure_Data_FY2024_Q1.xlsx` | 99,692 populated rows, 97 cols. Oct-Dec 2023 |
| `Data/LCA/LCA_Disclosure_Data_FY2024_Q2.xlsx` | 123,978 rows, 97 cols. Jan-Mar 2024 |
| `Data/LCA/LCA_Disclosure_Data_FY2024_Q3.xlsx` | 216,470 rows, 97 cols. Apr-Jun 2024. Cap-season spike |
| `Data/LCA/LCA_Disclosure_Data_FY2024_Q4.xlsx` | 120,897 rows, 97 cols. Jul-Sep 2024 |
| `Data/LCA/LCA_Disclosure_Data_FY2025_Q1.xlsx` | 107,414 rows, **97 cols**. Oct-Dec 2024. The odd file: no `LAWFIRM_BUSINESS_FEIN`, and `H-1B_DEPENDENT` hyphenated |
| `Data/LCA/LCA_Disclosure_Data_FY2025_Q2.xlsx` | 132,133 rows, 98 cols. Jan-Mar 2025 |
| `Data/LCA/LCA_Disclosure_Data_FY2025_Q3.xlsx` | 238,425 rows, 98 cols. Apr-Jun 2025. Cap-season spike |
| `Data/LCA/LCA_Disclosure_Data_FY2025_Q4.xlsx` | 118,580 rows, 98 cols. Jul-Sep 2025 |
| `Data/LCA/LCA_Disclosure_Data_FY2026_Q{1-4}.xlsx` | Quarter-scoped, 98 cols, downloaded 2026-11-18. Replaced the cumulative `LCA_Dislclosure_Data_FY2026_Q2.xlsx`, deleted 2026-11-18 |
| `Data/USCIS/Employer Information 2026-11-18.csv` | 21,754 rows, FY2024 to FY2026. UTF-16, tab separated, TX-only, commas stripped from counts. Replaced the 2026-08-05 `Employer Information.csv`, deleted 2026-11-18 |
| `Data/BLS/oesm25all/all_data_M_2025.xlsx` | 413,527 rows. Sheet `All May 2025 data` |
| `Data/BLS/oesm24all/all_data_M_2024.xlsx` | Surplus, not used |

---

## Local code

`pipeline/CONTEXT.md` and `web/CONTEXT.md` list those packages. `prep/` (run from the project
root with `PYTHONPATH=prep`):

| Path | Purpose |
|---|---|
| `prep/normalize.py` | Canonical normalization, imported by `pipeline/` (trap 5) |
| `prep/test_normalize.py` | Fixtures |
| `prep/profile_lca.py` | Grain and date-window profiling for any LCA file |
| `prep/narrow_lca.py` | Globs `Data/LCA/*.xlsx`, filters TX + H-1B + certified, one CSV per FY. Carries `COLUMN_ALIASES` |
| `prep/narrow_lca_poc.py` | `EMPLOYER_POC_*` sidecar. Same TX+H-1B+certified filter, deduped to one row per `CASE_NUMBER` |
| `prep/narrow_uscis.py` | UTF-16 TSV to CSV, one file per FY |
| `prep/narrow_bls.py` | OEWS to Texas state detailed occupations |
| `prep/build_scrape_input.py` | Distinct employer key worklist for the registry |
| `prep/scrape_sos.py` | Comptroller JSON client, resumable, single-instance locked |
| `prep/refetch_sos.py` | Targeted re-fetch of keys a normal resume cannot reach |
| `prep/resolve_sos.py` | `out/sos_cache.jsonl` to `out/sos_results.csv`, FEIN-confirmed rule |

**Every attribute key is defined once, in `pipeline/graph.py`**, including the POC slots.
`poc`, `allowlist` and `scored` import from there; the reverse import is a cycle. Decision 018.

---

## Generated (not version controlled)

| Path | Contents |
|---|---|
| `out/lca_fy{2024,2025,2026}.csv` | Narrowed LCA, TX + H-1B + certified |
| `out/uscis_fy{2024,2025,2026}.csv` | Narrowed USCIS |
| `out/lca_poc.csv` | POC sidecar from `narrow_lca_poc.py` |
| `out/bls_tx.csv` | 801 Texas SOC rows |
| `out/scrape_input.csv` | Registry worklist |
| `out/sos_cache.jsonl` | Raw registry responses. Append-only resume key |
| `out/scrape.log` | Scraper progress. Windowed rate, average parenthesized |
| `out/scrape.run1.log` | Archived log of the first run |
| `out/scrape.lock` | Held open by the running scraper. Kernel releases on death |
| `out/sos_results.csv` | Resolved registry results, input to `employer_sos` |
