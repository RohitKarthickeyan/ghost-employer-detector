# Project map

## Foundry

| Thing | Identifier |
|---|---|
| Host | `rk.usw-16.palantirfoundry.com` |
| Project | `/H1b-fraud-detection-b2eba4/H1b Fraud` |
| Project RID | `ri.compass.main.folder.eb9d8876-6bea-4ca6-bf03-6c68ae43450e` |
| Ontology | `ri.ontology.main.ontology.51e8b567-0956-4f25-a783-f85fd277882a` |
| Ontology default branch | `ri.ontology.main.branch.2566631c-69be-48f8-a87e-4069c40528a9` |
| **Global branch** (ontology edits) | `ri.branch..branch.fae3cb10-0357-4fc2-9877-7d391d4e06be` |
| Merge proposal (**DEPLOYED** 2026-08-08) | `ri.branch..proposal.94372710-8c62-46de-bc37-6901364172a6` |
| `Employer` object type | `ngciab20.employer` = `ri.ontology.main.object-type.0e0e3915-51ae-40b0-975b-3da61b55ebfb` |
| `LcaFiling` object type | `ngciab20.lca-filing` = `ri.ontology.main.object-type.e565deeb-3010-4693-91b0-5ec94a5d3f52` |
| Employer to filing link | `ngciab20.employer-to-lca-filing-link` = `ri.ontology.main.relation.69cc1bf3-feec-48b5-952a-86913c81bd60` |
| `set-employer-risk-explanation` action (**merged**) | `ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856` |
| Second global branch (actions, **merged**) | `ri.branch..branch.96dcc7d3-9337-4b7b-a969-da8387d84523` |
| Transforms repo | `ri.stemma.main.repository.3d1af080-0823-4025-9a7a-0bec59ad15bb` |

**Token lives in `.claude/settings.local.json` in plaintext and expires 2026-08-11.** Never
commit it and never copy it into the transforms repo. Auth failures after that date are
expiry, not configuration.

**The two branch RIDs above are not interchangeable, and this is the trap `PLAN.md` warns
about.** Every ontology MCP tool (`create_or_update_foundry_object_type`,
`create_or_update_foundry_link_type`) requires `globalBranchRid` in the form
`ri.branch..branch.{UUID}` (note the empty middle segment). The ontology's own
`defaultBranchRid` is `ri.ontology.main.branch.*` and **will not work there**. The global
branch above was created 2026-08-08 with `create_global_branch`; object types created on it
are not visible in the main ontology until a global proposal is merged.

**Two more things that only show up once you try it.** Object and link ids are **namespaced on
creation**: `employer` came back as `ngciab20.employer`, and the link type had to reference the
namespaced ids rather than the ones requested. And **merging a proposal cannot be done through
the MCP tools** - `create_global_proposal` opens it, approval is a UI action, and
`close_global_proposal` closes it **without** merging and cannot be undone.

---

## Datasets

| Dataset | RID |
|---|---|
| `raw_lca_fy2024` | `ri.foundry.main.dataset.df658b99-a56a-4fe6-9372-b3a7bb3d1038` |
| `raw_lca_fy2025` | `ri.foundry.main.dataset.8c010adf-7289-44a9-a143-f12c83ae28c6` |
| `raw_lca_fy2026` | `ri.foundry.main.dataset.8f5a4823-93b1-4244-874a-04a47a7fa747` |
| `raw_uscis_fy2024` | `ri.foundry.main.dataset.29e54e56-62bc-4dc7-898f-7baedfaa2359` |
| `raw_uscis_fy2025` | `ri.foundry.main.dataset.c9d8bc01-30a1-4b94-b3a4-5c9576e11437` |
| `raw_bls_oews_tx` | `ri.foundry.main.dataset.d4e18574-8080-4cc9-b427-247b45080c0b` |
| `clean_lca` | `ri.foundry.main.dataset.c57f029e-008a-40a1-bd00-93e3165847d2` |
| `clean_uscis` | `ri.foundry.main.dataset.e7ab6d31-1b67-4fce-9732-701485d1150e` |
| `clean_bls` | `ri.foundry.main.dataset.9e33483a-e4a2-4d7e-8e65-4cd64dabf609` |
| `lca_enriched` | `ri.foundry.main.dataset.64095074-000a-4eac-b207-be7c1cc99714` |
| `employer_base` | `ri.foundry.main.dataset.529ed5fb-aaa2-4264-884d-26c57a7959cd` |
| `employer_network` | `ri.foundry.main.dataset.ed2135d6-2c97-41af-bbbd-26d5a9843e8b` |
| `employer_uscis` | `ri.foundry.main.dataset.41681d5e-4b85-45d7-995c-f246a765840b` |
| `employer_graph` | `ri.foundry.main.dataset.d0cfcc3d-a6fe-4954-9dd7-df40df8116fd` |
| `graph_hub_attributes` | `ri.foundry.main.dataset.4faca9ce-8311-458d-bb4a-16e3578e8bd6` |
| `employer_behavior` | `ri.foundry.main.dataset.78d655ec-d180-4477-9e05-eb60b9a80ec5` |
| `employer_duplication` | `ri.foundry.main.dataset.a1657d8a-7152-4af3-ae8f-59d06cbb3d51` |
| `qa_checks` | `ri.foundry.main.dataset.581f79e5-9ca0-4a50-90b3-3447cbb76971` |
| `raw_sos_results` | `ri.foundry.main.dataset.bba5013a-fa93-4239-8d32-ed39db7b55f1` |
| `multitenancy_allowlist` | `ri.foundry.main.dataset.c6327a03-c579-4a77-a154-899e4a65de34` |
| `employer_sos` | `ri.foundry.main.dataset.9feb7fc7-bbc8-4766-b2ea-e6b0a15f64e8` |
| `employer_scored` | `ri.foundry.main.dataset.f8962826-f8cf-427a-9422-5695c4e33fbe` |
| `employer_edges` | `ri.foundry.main.dataset.eeef4fa5-b770-44ba-a389-ae0aeacfe32b` |
| `employer_objects` | `ri.foundry.main.dataset.e79a3a3e-6f78-4cdc-94e9-9e3b767c2809` |
| `lca_filing_objects` | `ri.foundry.main.dataset.a67f0dce-07c5-4fcf-adeb-d6ca52529585` |
| `build_specs` | `ri.foundry.main.dataset.3fc52eb0-8724-4af0-887f-b9d3353df0ce` |
| `raw_lca_poc` | `ri.foundry.main.dataset.663323ec-0a33-4618-a635-4d7cbbeb8a73` |
| `employer_poc` | `ri.foundry.main.dataset.678562f4-d237-449c-a93c-534508502cbe` |

`raw_sos_results` was created 2026-08-09 by `create_and_write_to_foundry_dataset`, all 30
columns declared STRING, primary key `employer_name_key`. Because it was created rather than
re-uploaded, the schema-clearing SNAPSHOT problem in `../archive/foundry/foundry-ops.md` did not apply. **It will
apply to every future re-upload of this dataset.**

### `build_specs` is documentation, not pipeline data

Uploaded 2026-08-09 so AI FDE can take the two build specs as Foundry context. **It is not an
input to any transform** and nothing downstream reads it. Grain is one row per line of markdown,
PK `(spec_name, line_no)`: 166 lines for `aip-logic-spec`, 303 for `workshop-build-spec`.

Line-per-row rather than one cell per document, because a whole markdown file in a CSV cell is
exactly the embedded-comma and embedded-newline parse failure this project has hit before.

**Blank lines read back as NULL**, 37 and 70 respectively, matching the sources exactly. That is
a CSV round trip turning empty string into null, not lost content. Coalesce when rebuilding:

```sql
SELECT concat_ws('\n', collect_list(coalesce(line_text, '')))
FROM `ri.foundry.main.dataset.3fc52eb0-8724-4af0-887f-b9d3353df0ce`
WHERE spec_name = 'aip-logic-spec'
```

**The markdown files in `docs/reference/` remain the source of truth.** This dataset is a copy
and goes stale the moment either file is edited; re-upload rather than editing it in place.

---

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

Run from the project root with `PYTHONPATH=prep`.

| Path | Purpose |
|---|---|
| `prep/normalize.py` | Canonical normalization. Mirrored by `shared.py` in the transforms repo |
| `prep/test_normalize.py` | Fixtures. `FIXTURES` is imported by the Foundry-side test |
| `prep/profile_lca.py` | Grain and date-window profiling for any LCA file |
| `prep/narrow_lca.py` | Globs `Data/LCA/*.xlsx`, filters TX + H-1B + certified, one CSV per FY. Carries `COLUMN_ALIASES` |
| `prep/narrow_lca_poc.py` | `EMPLOYER_POC_*` sidecar. Same TX+H-1B+certified filter, deduped to one row per `CASE_NUMBER` |
| `prep/narrow_uscis.py` | UTF-16 TSV to CSV, FY2024 + FY2025 |
| `prep/narrow_bls.py` | OEWS to Texas state detailed occupations |
| `prep/build_scrape_input.py` | Distinct employer key worklist for the registry |
| `prep/scrape_sos.py` | Comptroller JSON client, resumable, single-instance locked |

---

## Transforms repo

Cloned at `foundry-repo/`. Separate git remote, its own commit history. Do not copy `Data/`
or `.claude/settings.local.json` into it.

Transforms live in `transforms-python/src/ghost_employer/datasets/`:
`clean_lca.py`, `clean_uscis.py`, `clean_bls.py`, `lca_enriched.py`, `employer_base.py`,
`employer_network.py`, `employer_uscis.py`, `employer_graph.py`, `employer_duplication.py`,
`employer_behavior.py`, `employer_poc.py`, `multitenancy_allowlist.py`, `employer_sos.py`,
`employer_scored.py`, `employer_objects.py`, `lca_filing_objects.py`, `qa_checks.py`.

**Every attribute key in the pipeline is defined once, in `employer_graph.py`**, including
the POC slots. `employer_poc`, `multitenancy_allowlist` and `employer_scored` all import from
there. The POC slots cannot move back into `employer_poc`: it imports the key helpers from
`employer_graph`, so the reverse import is a cycle. Decision 018.

Shared code in `transforms-python/src/ghost_employer/shared.py`.

---

## Generated (not version controlled)

| Path | Contents |
|---|---|
| `out/lca_fy{2024,2025,2026}.csv` | Narrowed LCA. 66,854 / 69,267 / 24,420 rows |
| `out/uscis_fy{2024,2025}.csv` | Narrowed USCIS |
| `out/bls_tx.csv` | 801 Texas SOC rows |
| `out/scrape_input.csv` | Registry worklist, 10,509 keys |
| `out/sos_cache.jsonl` | Raw registry responses. Append-only resume key |
| `out/scrape.log` | Scraper progress. Windowed rate, average parenthesized |
| `out/scrape.run1.log` | Archived log of the first run |
| `out/scrape.lock` | Held open by the running scraper. Kernel releases on death |
| `out/sos_results.csv` | Not yet created. Task 2.7 output |
