# 030: QA bands rebased for the FY2024-FY2026 window

Date 2026-12-09.

## Context

Phase 2.4 ran the pipeline on the aligned FY2024-FY2026 window (decision 029). 70 of 72 qa
rows passed. Two band checks failed: `uscis_join_rate` 0.755 (band 0.35-0.75) and
`allowlist_total` 2,462 (band 1400-2400). The plan said stop and report; the user then directed
"complete the rest of the plan", so the call was made here.

## Evidence

- Employers grew 10,509 to 12,323 (+17%) with the new window.
- `allowlist_total` as a share of employers: 2,071 / 10,509 = 19.7% old, 2,462 / 12,323 = 20.0%
  new. Same share; the count rose with volume, no rule went degenerate.
- `uscis_join_rate` rose 0.674 to 0.755 because the window now includes FY2026 hub rows, so
  more employers have a petition in window. The diagnostic side is the low one (normalization
  break). The high side warrants the FEIN tail: `fein_agrees = 0` is 40 of 9,305 joined (0.43%),
  old 34 of 7,081 (0.48%). No sign of false joins.

## Decision

`uscis_join_rate` band 0.35-0.85. `allowlist_total` band 1400-2800 (upper scaled by the
employer growth). Both changed in `pipeline/qa.py` (display string and comparison).

## Consequences

`python -m pipeline.parity --old` now differs from the snapshot on the `expected` string of these
two qa rows only; values and results still match. Tiers and scores are unaffected (qa does not
feed scoring).
