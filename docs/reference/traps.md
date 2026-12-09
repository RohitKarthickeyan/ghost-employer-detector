# Traps

Fifteen known bugs. All of these were real. Do not reintroduce them.

Loaded every session because reintroducing any one of them is expensive and several fail
silently in ways that look like the fraud signal.

---

### 1. `BEGIN_DATE` is not the filing date

It is the employment start date, October 1 by statute for cap-subject petitions. Confirmed
live: `BEGIN_DATE` puts 48,657 of 158,309 filings in October against roughly 9,000 for a
typical month. Burst detection on it fires on nearly every legitimate filer, and
pre-incorporation comparison against it produces false negatives on the highest-weighted
flag.

**Use `RECEIVED_DATE`.** It is named `filing_date` in `clean_lca`.

### 2. Filter on `EMPLOYER_STATE`, not `WORKSITE_STATE`

The USCIS hub is keyed on employer state. Filtering LCA on worksite state compares mismatched
populations and corrupts every conversion ratio. Worksite-out-of-state becomes its own signal
instead.

### 3. Null flags poison sums

In Spark a single null makes the whole sum null. Every employer without registry data has
nulls, so they silently drop out of the ranking while the dashboard still looks fine.

**Every flag returns 0, never null.** QA asserts zero null scores.

### 4. `Bi-Weekly` exists as a wage unit

Missing it means a $3,800 bi-weekly wage reads as $3,800/year, a guaranteed false positive.

Full map: `Year 1`, `Hour 2080`, `Week 52`, `Bi-Weekly 26`, `Month 12`. Count unknown units
and surface them in QA.

### 5. Name normalization must be byte-identical in three places

LCA clean, USCIS clean, and the registry scraper. One shared function, unit-tested.

A drifting key returns nulls for everyone, and **nulls look exactly like "no petitions,"
which is the fraud signal**. A drifting regex manufactures fraud.

### 6. No `F.first()` on address

Nondeterministic. Compute address heuristics at filing grain and aggregate as proportions.
Display address comes from the most recent filing via an ordered window.

### 7. Suite tokens need word boundaries

Unanchored `STE` matches WESTERN, `UNIT` matches UNITED, `FL ` matches FLOWER MOUND.

### 8. `dropDuplicates` is nondeterministic

Cases appear in two annual files; an arbitrary keep makes the fiscal-year tag
nondeterministic and corrupts the alignment split. **Use an ordered window.**

Real magnitude: 160,541 raw rows hold 158,309 distinct `CASE_NUMBER`, so 2,232 rows are
cross-file repeats.

### 9. NAICS needs explicit 2-char sector extraction

Arrives as 2 to 6 characters, inconsistent width, sometimes typed as int with leading zeros
eaten.

### 10. Stratify the registry queue

Applies whenever you are not scraping the full universe. Statistical scenarios have
minimum-count gates, so ranking by preliminary score fills the queue with large staffing
firms and the small shells the system exists to catch never get looked up. Rank within track
separately and force-include cluster members.

Currently moot: the active scrape covers all 10,509 employers. It applies again the moment
anyone scopes a partial queue.

### 11. Multi-tenant addresses

Office towers and registered-agent services legitimately host hundreds of employers. Review
the top clusters and allowlist the real buildings, or every WeWork tenant gets flagged.

Measured in Texas: the largest shared employer address holds 26 employers and the largest
shared phone 20, so the physical family is mild. The representation family is not: there is a
191-employer preparer inbox, a 395-employer attorney, and a 406-employer law firm. Those are
the values that weld a shared-attribute graph shut.

### 12. LCA `SOC_CODE` is O\*NET-SOC; BLS `OCC_CODE` is base SOC

Joining them raw gives a **0.38 percent** match rate. LCA publishes `15-1252.00`, BLS
publishes `15-1252`. Strip from the first `.` onward via `soc_base()` and it goes to
**99.08 percent**.

Several O\*NET codes legitimately roll up to one SOC (`15-1299.08` and `15-1299.09` both give
`15-1299`); that is correct, since BLS only publishes at the 6-digit level.

This is what `bls_join_rate` exists to catch, and **it fails silently**: every wage comparison
simply returns null.

---

### 13. A count of name keys is not a count of companies

`countDistinct("employer_name_key")` answers "how many keys," and it is routinely read as "how
many companies." **Misspellings make those two numbers differ**, and always in the direction
that inflates.

Found in `multitenancy_allowlist`, where `brand_members` counted 4 subsidiaries at one Frisco
address that were really MYTHRI CONSULTING LLC plus three typos of its own name (`LLCC`,
`CONSUTING`, `ONSULTING`), all on one phone, all self-prepared. `brand_share` cleared its 0.60
floor on the typos and the address was allowlisted, deleting the cluster edge for two unrelated
staffing companies sharing it. Full case in `../decisions/007-brand-members-counts-name-keys.md`.

**This fails silently and in the fraud-favouring direction.** Any per-key count used as an
entity count has the same defect: `brand_exclusivity`, and anything Phase D builds on distinct
key counts. Ask whether a name variant would be counted twice before trusting one.

Note the shape is not only about typos. Street-name typos split a value the other way: a
`JON HICKMAN` misspelling moved one key onto a different normalized address, so the same
address reads as 6 keys or 10 depending on which side of normalization you count.

---

### 14. Coalescing null to 0 is safe for `>=` rules and dangerous for `<=` rules

Trap 3 says every flag is 0 and never null. That is right for flags, and it quietly becomes
wrong when applied to the **measurement** a threshold rule reads. **The direction of the
comparison decides which.**

- `x >= high_threshold`: a coalesced null becomes 0.0, far below the threshold, so a missing
  measurement awards **no points**. Conservative and correct.
- `x <= low_threshold`: a coalesced null becomes 0.0, below the threshold, so a missing
  measurement awards **maximum points**. A coverage gap rendered as a confident finding.

Found in `employer_scored`, where `conversion_ratio` was coalesced to 0.0 and the rule read
`in_uscis_hub == 1 AND conversion_ratio <= 0.25`. **1,332 employers are in the USCIS hub and
still carry a null ratio**, because there are no aligned positions to divide by. All 1,332
were scored as though they had the worst possible conversion ratio. 4,760 employers have a
null ratio and 169 have a real zero, so the two are genuinely different facts.

Fix: do not coalesce the measurement; put an explicit `isNotNull()` in the rule so a null
yields no points. `../decisions/011-null-conversion-ratio-scored-as-worst.md`

**The two calls look identical at the call site**, which is why this is a trap rather than a
mistake. Before adding any `<=` rule, check whether its input can be null.

---

### 15. A rule scoped to the wrong track is unreachable, silent, and scores nothing

`lottery_ticket_withdrawals` sat in `_large_track_rules()` while **all 17 employers** whose
`beh_lottery_ticket_pattern` is 1 are small track, 3 to 8 filings. Its condition was true and
its track gate false on every one, so it scored zero points from the day it was written until
2026-08-17.

**Nothing failed.** No exception, no null, no domain violation, no count out of band. All 56
checks were green, because every one of them asked whether a value was right and none asked
whether a rule existed.

The same silence covers a rule conditioned on a column that is always null, a rule shadowed by
an earlier condition, and a rule left behind by a refactor that renamed the column it reads.

**`scored_rules_never_fired` in `qa_checks` is the guard**, comparing rule names found in
`score_reasons` against `all_rule_names()` imported from `employer_scored`. Add a rule and it
is covered automatically. `../decisions/021-a-rule-that-never-fired-and-the-check-that-found-it.md`

**Before scoping any rule to a track, check where its population actually lives.** Decision 009
is the same mistake in the other direction.

### 16. USCIS counts of 1,000 or more carry a thousands comma and coerce to 0

The hub export writes `"2,466"`. `prep/narrow_uscis.py` parses with
`pd.to_numeric(errors="coerce").fillna(0)`, so every count of 1,000 or more became **0**, not
an error. Found 2026-11-18, **still unfixed in prep and in everything built from it**. In the
2026-08-05 export it hits 6 rows in FY2024/FY2025, all large legitimate filers: INFOSYS LIMITED
FY2024 `new_employment_approval` 0 against a source 2,466 (`adjudicated_matched` 258, should be
2,724); COGNIZANT TECHNOLOGY SOLUTIONS US FY2024 0 against 2,126; plus continuation,
change-with-same-employer and amended counts for Infosys, Cognizant and ORACLE AMERICA INC. The
effect is a depressed conversion ratio on exactly the biggest employers. **Strip commas before
numeric conversion.** `Data/USCIS/Employer Information 2026-11-18.csv` already has them stripped.

---

## The failure modes that look like success

Worth stating separately because they are why this file loads every session.

**Nulls read as fraud.** Traps 3, 5 and 12 all produce nulls rather than errors. A null
conversion ratio is indistinguishable from "no petitions," which is exactly the ghost signal.
A broken join renders as a confident finding.

**Grain errors read as volume.** An employer-level statistic computed at filing grain, or a
filing-level table joined to an employer-level one, fans out rows silently. Row counts land
in plausible bands and the dashboard looks fine.
