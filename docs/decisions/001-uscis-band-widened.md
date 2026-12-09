# 001: Widen the `uscis_join_rate` QA band to 0.35-0.75

**Date:** 2026-08-06
**Decided by:** user, on the evidence below
**Status:** applied

## Context

The full-data run measured `uscis_join_rate` at 0.6738 against a band of 0.35-0.60. Eight of
nine QA checks passed; this was the only failure. The prior partial-data run had measured
0.713.

Changing a threshold to make a test pass is a classic way to hide a defect, so this needed
evidence that the join was healthy rather than a convenient reading.

## Decision

Widen the band to 0.35-0.75. Applied to `qa_checks.py` in commit
`edda4b6f04246527d7d8d2acd15450a830e1f470` and to `../reference/qa-gates.md`.

## Evidence

**99.5 percent FEIN corroboration.** Of the 7,081 employers matched into the hub, 7,047 have
an agreeing last-4 FEIN; only 34 disagree. An over-permissive name key would show a large
disagreeing tail. It does not. This check is independent of the name key being right, which
is what makes it load-bearing.

**The rate decomposes with the correct gradient:**

| Population | Employers | Matched | Rate |
|---|---|---|---|
| Aligned-window filer, large track (>= 10 filings) | 1,962 | 1,836 | 0.936 |
| Aligned-window filer, small track | 7,691 | 5,149 | 0.670 |
| FY2026-only filer, small track | 840 | 96 | 0.114 |
| FY2026-only filer, large track | 16 | 0 | 0.000 |

FY2026-only filers structurally cannot appear in an FY2024/FY2025 hub and match near zero,
exactly as they should. Large established filers match at 94 percent.

**A high rate is mechanically expected.** The hub counts all petition types including
continuations, amendments, and change-with-same-employer, not just new employment. Any Texas
employer with an existing H-1B workforce appears in it, and most LCA filers have workers
being extended. Two-thirds overlap is a plausible real population overlap.

**The original band was an a-priori estimate**, and the documented failure mode is the low
side: "below 0.20 means normalization broke." Nothing in the data indicates a defect on the
high side.

## Consequences

The diagnostic direction is now explicitly asymmetric. A rate **above** band warrants
inspecting the FEIN agreement tail. A rate **below 0.20** still means normalization broke and
every employer will look like a ghost.

Note the band is encoded twice in `qa_checks.py`, as a display string and as the numeric
comparison. Both were changed; changing one alone leaves the table displaying a band it is
not enforcing.
