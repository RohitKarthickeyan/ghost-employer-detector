# QA gates

Build this before any UI, not after. It is the difference between catching a broken join and
demoing one.

Module: `pipeline/qa.py` (`qa_checks`). Grain is one check per row, columns
`check_name, value, expected, result`.

| Check | Expectation | If it fails |
|---|---|---|
| `lca_rows` | 120k-200k | State filter or union is wrong |
| `lca_null_filing_date` | 0 | Date parsing, or `BEGIN_DATE` used instead of `RECEIVED_DATE` |
| `lca_unknown_wage_unit` | 0 | DOL added a unit value |
| `bls_join_rate` | > 0.90 | SOC formatting drifted; sample unmatched keys |
| `uscis_join_rate` | 0.35-0.85 | **Below 0.20 means normalization broke**, not that employers lack petitions |
| `employer_rows` | 10k-16k | Grain collapse is wrong |
| `ambiguous_name_keys` | small | Two real companies collapsed into one key |
| `lca_quarters_per_fy` | 4 for FY2024, FY2025 | A quarterly file is missing |
| `employer_grain_preserved` | equals `employer_base` | Fan-out |

**The last two are the ones that tell you whether you have a working system or a nicely
rendered broken one.**

**Live count: 52 rows, 52 PASS**, as of commit `df29390`. The table above is the Slice 1 core;
the groups below are the rest. If a count in this file disagrees with the dataset, the dataset
is right - read `qa_checks` rather than trusting this line.

### Feature transforms, 3 rows each for `employer_graph` / `employer_duplication` / `employer_behavior`

`_rows` equals `employer_base`, `_feature_columns` at or above a floor, `_null_feature_cells`
zero. **The floors exist because the column list is derived from the schema**, so a collapsed
list would sweep nothing and report a clean zero. `MIN_FEATURE_COLUMNS` in `qa_checks.py` holds
them; `employer_graph` 39 is enumerated from its join chain and was confirmed by measurement.

### `employer_network`, 4 rows

Swept on the explicit `NETWORK_FEATURES` list, not the schema, because this transform passes
`employer_base` through and those columns are legitimately null.
`employer_network_max_cluster_lt_1` is checked separately from the null sweep because the two
catch different edits and neither catches both. Detail in `../progress/01-pipeline.md`.

### `multitenancy_allowlist`, 13 rows, all prefixed `allowlist_`

Grain is one row per `(attr_slot, attr_value)`, so none of the employer-grain checks apply.
Specified and explained in `../progress/04-allowlist.md`, including the one substitution.

**`allowlist_curated_entry_stale` is the sharpest row in the file.** The allowlist is the only
place in this pipeline where an error is invisible: every other false positive reaches the
queue and gets dismissed, but a wrong or vanished allowlist entry silently deletes a case.
A curated `attr_value` that stops matching the data leaves no trace except this row.

`allowlist_declined_entries` pins the `review_candidate` count to the literal
`ALLOWLIST_DECLINED = 13`. **Adding a decline without bumping it fails the build, which is
intended** - the count falling silently is a hand-reviewed decision dropping out.

### `employer_sos`, 7 rows

Employer-grain but swept on a named list for the same reason as `employer_network`. Two rows
carry the contracts that make the dataset safe to score: `employer_sos_not_found_ungated`
(a registry coverage gap must never render as "this company does not exist") and
`employer_sos_date_flag_unguarded` (decision 006). Detail in
`../progress/05-registry-resolution.md`.

### `employer_scored`, 8 rows

The original build plan's four acceptance conditions, now enforced rather than checked by hand:
`null_risk_score` 0, `score_gt_100` 0, `critical_count` in 5-150, `critical_small_track` > 0.

**`critical_small_track` is the row that says whether the dual track is real.** Small entities
are where the fraud lives and statistical rules with minimum-count gates are structurally blind
to them, which is the entire reason for the split. Zero small-track employers in CRITICAL means
the split bought nothing.

Four more guard the guards: `employer_scored_rows`, `score_negative`, `risk_tier_domain`
(closed set, no "ring" tier and no "fraud" tier) and **`score_unexplained`**, which asserts
every non-zero score carries a non-empty `score_reasons`. Points awarded by something outside
the rule table is what makes a score unauditable, and it is invisible in the score itself.

**`CRITICAL_BAND` is a queue-size specification, not a measurement**, and the tier boundaries
in `employer_scored.py` were calibrated against it (decision 010). The two move together. If
`critical_count` fails after a rule or point change, re-measure the cutoff table in
`../progress/06-scoring.md` rather than widening the band.

Also enforce build-blocking `Check` / `expectations`: primary key on
`employer_base.employer_name_key`, non-null on `clean_lca.filing_date`, primary key on
`clean_lca.CASE_NUMBER`.

---

## Notes on individual checks

### `uscis_join_rate`

**The diagnostic direction is the low side.** A rate above band warrants inspecting the FEIN
agreement tail. A rate below 0.20 means normalization broke and every employer will look like
a ghost.

Band was widened from 0.35-0.60 to 0.35-0.75, then to 0.35-0.85 for the FY2024-FY2026 window
(decision 030; `allowlist_total` upper went 2400 to 2800 there too). See
`docs/decisions/001-uscis-band-widened.md`.

When encoding a band, note it appears **twice** in `qa_checks.py`: as a literal display
string and as the numeric comparison producing `result`. Change both or the table displays a
band it is not enforcing.

### `lca_quarters_per_fy`

**Must group on `source_file_fy`, not the derived `fy`.** Grouping on the derived value was a
real bug and made the check pass vacuously.

### `ambiguous_name_keys`

Defined as keys with `distinct_fein_last4 > 1`. Expect it to rise with filing volume: it went
10 to 57 (0.54 percent of employers) when the data tripled. That is more genuine collisions
surfacing, not a regression. It is the check `limitations.md` relies on to identify known
name-key collisions.

### Checks not yet implemented

`null_risk_score`, `score_gt_100`, `critical_count` and `critical_small_track` all depend on
`employer_scored`, which does not exist yet. They are stubbed not-applicable.

The three feature transforms have **no QA checks yet**. They need: row count equals
`employer_base`, zero nulls in every feature column, and `component_converged` all 1. This
was deliberately deferred because three parallel agents would have collided editing one
shared file.
