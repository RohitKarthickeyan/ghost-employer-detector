# Data sources

| Source | Grain | Notes |
|---|---|---|
| DOL LCA disclosure | One LCA application | Quarterly files. All four quarters per FY required. FY2024 to FY2026 complete in `Data/LCA/` |
| USCIS H-1B Employer Data Hub | Employer x fiscal year | FY2024 to FY2026 (2026-11-18 export, through FY2026 Q4) |
| BLS OEWS | State x SOC | May 2025 state file, Texas rows |
| Texas Comptroller | Entity | JSON API, see `registry-api.md` |

## Lottery registrations are NOT in any source here, and cannot be

Asked 2026-08-17. The published reporting on the Duncanville network rests on **H-1B lottery
registration** data: how many times each employer entered the lottery, and how often the same
beneficiary was entered by several employers. **None of the four sources above contains
registrations.** USCIS publishes adjudicated petitions, which is the Employer Data Hub we
already have. It does not publish registrations at all, which is why Bloomberg sued DHS under
FOIA to obtain them.

**Candidate source, evaluated but NOT ingested:**
`github.com/BloombergGraphics/2024-h1b-immigration-data`. USCIS-produced, released Apache 2.0,
FY2021 to FY2024, **one row per registration**. A June 2025 update added an un-redacted case
number, which joins directly to `clean_lca` on `CASE_NUMBER`.

**If it is ever ingested, aggregate it to employer grain at ingest and never carry a
beneficiary key downstream.** Registrations per employer per fiscal year, and
registration-to-selection ratios, are worker-side signals **in aggregate**, which CLAUDE.md
puts in scope and calls among the strongest available. The same-beneficiary-across-employers
analysis is a different thing and is barred by the hard constraint: it requires matching
individuals across employers. It is also already published, so cite it rather than re-derive
it.

**Aligned window is FY2024 to FY2026** (decision 029). Use only complete hub years: a partial
recent year depresses every recent filer's ratio, because adjudication lags filing.

**DOL and BLS return 403 to scripted download**, including on direct file URLs with browser
headers. A real browser works: on 2026-11-18 a `playwright-core` script driving installed Edge
(`channel: 'msedge'`, headed) loaded `dol.gov/agencies/eta/foreign-labor/performance`, then
fetched `dol.gov/media/LCA_Disclosure_Data_FY2026_Q{n}.xlsx` with `context.request.get`, all
200. Playwright MCP could not, because it needs Chrome and installing Chrome needs admin. USCIS
is fetchable.

BLS filter: `AREA_TYPE = 2`, `PRIM_STATE = TX`, `I_GROUP = cross-industry`,
`O_GROUP = detailed`.

---

## Quarterly file trap

**Quarterly LCA files are quarter-scoped, not cumulative.** Verified across all eight
FY2024/FY2025 files: each file's `DECISION_DATE` range falls strictly inside its own quarter
with no bleed, so concatenating four quarters per FY does not double count.

**FY2026: the old cumulative Q2 file is superseded.** `LCA_Dislclosure_Data_FY2026_Q2.xlsx`
(typo in DOL's name) spanned Oct 2025 through Mar 2026, 210,387 rows. DOL has since published
quarter-scoped FY2026 Q1 to Q4 (downloaded 2026-11-18): 82,477 / 121,912 / 230,263 / 119,207
rows, 9,632 / 15,177 / 27,333 / 13,464 TX, 98 columns each, identical to the old file. Each
`DECISION_DATE` range sits strictly inside its quarter and all six `CASE_NUMBER` pairs overlap
zero. **Never combine the old file with the new ones.** 5,998 of its case numbers are absent from
new Q1+Q2 and all 5,998 reappear in new Q3 or Q4: a case is filed under its latest decision, so
a later status change moves it forward. Use the four new files only. The old file was deleted
2026-11-18 because `narrow_lca.py` globs every xlsx and would have double counted. Field diff
before deleting: all 210,387 cases matched; 3,830 changed `Certified` to `Certified - Withdrawn`;
`WORKSITE_COUNTY` was blank in about 94 percent of old rows and is populated in the new files.
Foundry and `out/lca_fy2026.csv` were still built from the old file.
Rebuilt 2026-12-09 from the four new files: TX + H-1B + certified 9,207 / 14,632 / 26,348 / 12,903,
63,090 rows, zero duplicate `CASE_NUMBER`, `DECISION_DATE` 2025-10-01 to 2026-09-30.

Corroborated by `CASE_NUMBER` overlap: FY2024 is exactly zero across all six quarter pairs;
FY2025 has 1,731 duplicates (0.29 percent), all involving Q1. Cumulative files would overlap
near 100 percent.

**Why this matters more than it looks.** Using one quarter as the aligned-window denominator
against twelve months of USCIS petitions depresses every conversion ratio roughly fourfold,
and **every employer looks like a ghost**. Confirm the decision-month spread of any newly
downloaded file before trusting it.

**Expect a Q3 volume spike**, roughly 30k TX rows against 11k in other quarters, both fiscal
years. Genuine cap-season seasonality: LCAs certified April through June support the April
cap filing window. Not duplication.

**Row counts mislead.** Sheets are padded with blank rows. FY2024 Q4 declares 598,832 rows in
its `dimension` attribute but holds 120,897 populated rows. Count rows with data.

---

## LCA columns

Core: `CASE_NUMBER`, `CASE_STATUS`, `VISA_CLASS`, `RECEIVED_DATE`, `BEGIN_DATE`, `SOC_CODE`,
`JOB_TITLE`, `EMPLOYER_NAME`, `EMPLOYER_ADDRESS1`, `EMPLOYER_CITY`, `EMPLOYER_STATE`,
`EMPLOYER_POSTAL_CODE`, `EMPLOYER_PHONE`, `NAICS_CODE`, `TOTAL_WORKER_POSITIONS`,
`NEW_EMPLOYMENT`, `CHANGE_EMPLOYER`, `WAGE_RATE_OF_PAY_FROM`, `WAGE_UNIT_OF_PAY`,
`PREVAILING_WAGE`, `PW_UNIT_OF_PAY`, `PW_WAGE_LEVEL`, `WORKSITE_STATE`, `WORKSITE_ADDRESS1`.

**Employer point of contact, 14 columns, all from the same LCA workbooks:**
`EMPLOYER_POC_FIRST_NAME`, `_MIDDLE_NAME`, `_LAST_NAME`, `_JOB_TITLE`, `_EMAIL`, `_PHONE`,
`_PHONE_EXT`, `_ADDRESS1`, `_ADDRESS2`, `_CITY`, `_STATE`, `_PROVINCE`, `_POSTAL_CODE`,
`_COUNTRY`. Narrowed by `prep/narrow_lca_poc.py` into `raw_lca_poc` and aggregated into
`employer_poc`.

**These are DOL, not a fourth agency.** The POC block is Section C of Form ETA-9035/9035E, so
it is the employer describing itself on its own application. That makes the POC link family
**self-reported and non-independent**: it is a strong link because a person cannot be POC for
ten unrelated companies by accident, but it corroborates nothing about the employer from
outside DOL. The independent cross-checks remain USCIS adjudications and the Texas Comptroller
registry. Say so in any writeup that presents the POC clique as evidence.

High value for coordination signals: `AGENT_ATTORNEY_LAST_NAME`, `AGENT_ATTORNEY_FIRST_NAME`,
`LAWFIRM_NAME_BUSINESS_NAME`, `AGENT_ATTORNEY_EMAIL_ADDRESS`, `PREPARER_LAST_NAME`,
`PREPARER_EMAIL`, `PREPARER_BUSINESS_NAME`, `AGENT_REPRESENTING_EMPLOYER`, `H_1B_DEPENDENT`,
`WILLFUL_VIOLATOR`, `SECONDARY_ENTITY`, `TOTAL_WORKSITE_LOCATIONS`, `EMPLOYER_FEIN`,
`WORKSITE_WORKERS`, `TRADE_NAME_DBA`.

### Column names that bite

- There is **no `AGENT_ATTORNEY_NAME`**. It is `_LAST_NAME` / `_FIRST_NAME` / `_MIDDLE_NAME`.
- The dependency flag is `H_1B_DEPENDENT`, not `H1B_DEPENDENT`, **and not
  `H-1B_DEPENDENT`, which is how FY2025 Q1 alone spells it.**
- **There is no free-text job description column** anywhere in the release. Verified across
  all 98 columns. The only role text is `JOB_TITLE` plus `SOC_CODE` / `SOC_TITLE`.

### `EMPLOYER_FEIN` is the highest-value underused column

LCA carries the full FEIN, the USCIS hub carries its last four digits, and the Comptroller
registry carries the full number. That makes it a deterministic identifier across all three
sources and the only real defence against the name-matching limitation in `limitations.md`.

---

## Ingestion rules

- **Read every column as string.** Foundry and pandas both type the same column differently
  across fiscal years, and the union then fails or coerces silently.
- **Convert xlsx to CSV before upload.** Foundry's xlsx parser is slow on 800k-row sheets and
  inconsistent across files.
- BLS uses `*` for suppressed and `#` for above-ceiling. Both force numeric columns to
  string. Filter before casting.
- **Never use a positional union across fiscal years.** DOL adds and renames fields. Always
  `unionByName(allowMissingColumns=True)`. FY2024 has 97 columns, FY2025 and FY2026 have 98;
  the addition is `LAWFIRM_BUSINESS_FEIN`.
- **Schema drift is intra-year, not just per-year.** FY2025 **Q1** has 97 columns and lacks
  `LAWFIRM_BUSINESS_FEIN`; it appears from Q2 onward. So the column exists in
  `lca_fy2025.csv` but is null for the 11,688 Q1 rows. Null there means "not published that
  quarter," not "no law firm."
- **A column-count check does not catch renames.** FY2025 Q1's hyphenated `H-1B_DEPENDENT`
  was silently dropped and the diagonal concat backfilled null for every Q1 row, which
  downstream reads as "not dependent" rather than "not read". `narrow_lca.py` now carries a
  `COLUMN_ALIASES` map applied at read time. **Diff column names across files, not counts.**

### USCIS specifics

- The export is **UTF-16 encoded and TAB separated** despite its `.csv` extension. Reading it
  as UTF-8 CSV produces garbage.
- Headers carry trailing whitespace (`'Fiscal Year   '`).
- It is **already filtered to Texas**.
- Its `Tax ID` column holds **only the last four digits** of the FEIN. Too coarse to join on,
  sufficient to disambiguate.
- Approvals and denials are split across six petition types. Some rows have blank employer
  names and must be dropped.

Because the LCA denominator is restricted to `NEW_EMPLOYMENT + CHANGE_EMPLOYER` positions,
the numerator must match:

```
adjudicated_matched = New Employment Approval + New Employment Denial
                    + Change of Employer Approval + Change of Employer Denial
```

Compute `adjudicated_all` across all six types too, but the primary ratio uses the matched
pair.

Hub methodology:
https://www.uscis.gov/tools/reports-and-studies/h-1b-employer-data-hub/understanding-our-h-1b-employer-data-hub

**Empty quoted fields are null.** `out/*.csv` holds `""` fields that Foundry's Spark ingest reads
as null. `pipeline/io.py` reads with `null_values=[""]` to match; without it `lca_filing_objects`
showed ~100k mismatches on `secondary_entity_name`, `attorney_email`, `lawfirm_name`, `preparer_business_name`.
