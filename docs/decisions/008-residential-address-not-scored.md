# 008: the residential-address signal is not scored

**Date:** 2026-08-08
**Status:** Signal dropped from `employer_scored`. Root fix identified, not done.

## Context

`detection-model.md` lists **residential address** as a scoring signal on *both* tracks, and
it is one of the more intuitive ones: an employer sponsoring H-1B workers from a house is
worth a look. The available feature is `pct_no_suite_token`, the share of an employer's
filings whose address carries no suite or unit token.

## Measurement

Taken against the built `employer_base`, 2026-08-08:

| | n | share |
|---|---|---|
| `pct_no_suite_token = 1` | **9,619** | **91.5 percent** |
| mixed, between 0 and 1 | 374 | 3.6 percent |
| `pct_no_suite_token = 0` | 516 | 4.9 percent |

Median 1.0. p10 and p25 are both 1.0. Mean is **0.937 in the large track and 0.937 in the
small track**, identical to three decimals.

## The column does not measure what its name suggests

`EMPLOYER_ADDRESS2` is not in `prep/narrow_lca.py`'s `KEEP` list. Suite and unit numbers are
conventionally typed into that second line, so they are absent from the data entirely except
where a filer happened to type the suite inline in `ADDRESS1`.

`pct_no_suite_token` therefore measures **which line the filer typed the suite on**, not
whether the address is residential. The two tracks agreeing to three decimals is the tell: a
real residential signal would differ sharply between one-person entities and large employers.

This is the same gap that made `rule_office_building` uncomputable in the allowlist work,
where suite counts had to be read out of `Data/LCA/*.xlsx` by hand and pasted into
`CURATED_REVIEW` as literals.

## Decision

**Not scored.** A rule firing on 91.5 percent of the population adds a near-constant to every
score. That is worse than contributing nothing: it compresses the ranking the score exists to
produce and pushes the whole distribution toward the tier thresholds, so the thresholds then
get retuned to compensate for a signal carrying no information.

The column is still emitted upstream and still available. Nothing was deleted.

## What would fix it

Add `EMPLOYER_ADDRESS2` to `prep/narrow_lca.py`'s `KEEP`, re-narrow the nine LCA files,
re-upload `raw_lca_fy*`, and rebuild. Then `pct_no_suite_token` becomes real, and
`rule_office_building` in `multitenancy_allowlist` becomes computable for the first time,
which would replace 30 hand-curated entries with a rule.

**Not done here** because it is a re-ingest of the whole LCA layer and Phase D is scoring, not
ingest. It is the single highest-value ingest change outstanding.

## Consequences

- `employer_scored` has no residential-address rule on either track. The absence is written
  into the transform next to the rule lists, not left to be inferred.
- `component_pct_no_suite_token` and `peer_pct_no_suite_token` in `employer_graph` inherit the
  same defect. They are emitted but nothing scores them, which is now correct rather than
  accidental.
- Anything user-facing must not claim residential-address detection. `limitations.md` needs
  this if a demo or writeup goes out before the re-ingest.
