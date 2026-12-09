# 011: a null conversion ratio was being scored as the worst possible ratio

**Date:** 2026-08-08
**Status:** Fixed in `employer_scored`. Trap 14 recorded. Scores rebuilt.

## How it was found

Not by a QA check. `employer_objects` was built for the ontology, and a verification query
returned `null_conversion = 0` on 10,509 rows. That contradicted the docstring I had just
written in that file, which claimed numbers are not coalesced so a null `conversion_ratio`
stays meaningful. Chasing the contradiction found the bug one layer up.

**Every QA row was green while this was wrong**, and would have stayed green. The 52 checks
assert nulls, domains, grain and counts. None of them can see a rule awarding points for the
wrong reason.

## The defect

`employer_scored` coalesced `conversion_ratio` to 0.0 in its trap-3 block, alongside a dozen
other measurements. The rule reads:

```
in_uscis_hub == 1  AND  conversion_ratio <= 0.25
```

Measured in `employer_uscis`:

| | n |
|---|---|
| `conversion_ratio` null | 4,760 |
| `conversion_ratio` genuinely 0 | 169 |
| **in the hub AND null ratio** | **1,332** |

Those 1,332 employers are in the USCIS hub and still have no computable ratio, because there
are no aligned positions to divide by. Coalescing turned every one of them into 0.0, which is
below the 0.25 threshold, so **all 1,332 were awarded 12 points for having the worst possible
conversion ratio when the truth is that the ratio is undefined.**

A low conversion ratio is one of the system's core claims: certified positions that never
became petitions. Manufacturing it from a missing denominator is the precise failure the whole
pipeline exists to avoid.

## The generalization, which matters more than the instance

**The direction of the comparison decides whether coalescing to 0 is a trap-3 fix or a trap-3
cause, and the two look identical at the call site.**

- `x >= high_threshold`: coalesced null is far below the threshold, so a missing measurement
  awards **no points**. Conservative.
- `x <= low_threshold`: coalesced null is below the threshold, so a missing measurement awards
  **maximum points**. A coverage gap rendered as a confident finding.

Audited every other `_zerod` caller in the file: `beh_burst_share`, `title_template_index`,
`pct_wage_at_floor`, `pct_below_market`, `pct_level1_senior_title`. **All five are `>=` rules,
so all five are safe.** `conversion_ratio` was the only `<=` rule in the transform, which is
why it was the only bug.

Recorded as **trap 14**, and the `_zerod` docstring now states the rule at the place someone
would reuse it.

## Decision

1. `conversion_ratio` is no longer coalesced in `employer_scored`. Null stays null.
2. The rule carries an explicit `isNotNull()`, so a null yields no points rather than maximum
   points. `F.when` on a null condition already falls through to `otherwise`, so the flag
   remains 0 and never null: trap 3 still holds for the flag, which is what trap 3 is about.
3. The nullable value flows through to `employer_objects` and the ontology, so a reviewer sees
   an empty cell rather than a confident `0.00`. **`in_uscis_hub` does not rescue this on its
   own**, because 1,332 of the affected employers are in the hub.

## Measured after the fix, commit `eb553e5`

| | Before | After |
|---|---|---|
| employers firing `low_conversion_ratio` | 1,491 | **159** |
| null `conversion_ratio` in `employer_scored` | 0 | **4,760** |
| null ratio AND scored for low conversion | 1,332 | **0** |
| CRITICAL / HIGH / MEDIUM / LOW | 32 / 89 / 274 / 10,114 | 32 / **88** / **272** / **10,117** |

**The rule was 89 percent false-firing**, and only 3 employers changed tier. Both halves matter.
Most of the 1,332 were deep in LOW, so 12 spurious points never moved them across a boundary,
which is exactly why the queue-size gate stayed green and why the tier counts looked healthy
while a core claim was being manufactured on 1,332 employers.

**A defect can be enormous in the ranking and nearly invisible in the tier counts.** Anything
that validates this system by looking at tier distribution alone will miss this class of bug.

`critical_count` is still 32 and `critical_small_track` still 16, so the decision 010
boundaries survive the rebuild unchanged and did not need recalibrating.

## Consequences

- 1,332 employers lost 12 points each. Tier counts moved by 3, and the calibrated boundaries
  from decision 010 were re-checked against the rebuilt distribution rather than assumed.
- The `Employer` object type's `conversionRatio` description states what null means, since the
  UI is where this misreads most easily.
- **`critical_count` is a queue-size check and would not have caught this.** A rule that awards
  points too readily inflates the middle of the distribution, and the boundaries were
  calibrated on that inflated distribution, so the two errors partly cancelled and the gate
  stayed green. Calibration cannot validate correctness.
