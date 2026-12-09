# 010: tier boundaries calibrated to the distribution, points left alone

**Date:** 2026-08-08
**Status:** Applied. `detection-model.md` updated to match.

## Context

`detection-model.md` specifies **CRITICAL 80+, HIGH 60+, MEDIUM 35+, LOW below**. `PLAN.md`
gives the acceptance condition for Phase D: `critical_count` between 5 and 150, and
`critical_small_track` greater than 0.

The first build of `employer_scored` satisfied neither headline number:

| | |
|---|---|
| rows | 10,509, matching `employer_base` |
| `null_risk_score` | 0 |
| `score_gt_100` | 0, and 0 rows hit the cap at all |
| max score | 84 |
| p99 | 44 small track, 54 large track |
| **CRITICAL at 80+** | **1** |

One employer in a queue is not a queue.

## Diagnosis

The scale is real but compressed. Even the worst-scoring employers trip six or seven rules,
not twelve, so the achievable range is roughly 0 to 85 rather than 0 to 100. Nothing is
broken: no nulls, no fan-out, no rule failing to fire. The distribution is simply narrower than
the tier boundaries assumed.

Measured counts at each candidate cutoff:

| Cutoff | Employers | of which small track |
|---|---|---|
| 45 | 121 | 74 |
| 50 | 53 | 23 |
| 55 | **32** | **16** |
| 60 | 13 | 5 |
| 65 | 4 | 2 |
| 80 | 1 | 1 |

**Every cutoff from 45 to 65 satisfies PLAN.md's 5-150 band.** So this was a calibration
choice, not a defect to be fixed.

## The two options, and why one is not acceptable

**Inflate the point values until the histogram reaches 80.** Rejected. Point values are the
only thing tying a score to a named fact with a stated weight, and they were set against
measured lifts (burst 5.3x, conversion p10, the Level I p95 tail). Raising them to move a
histogram is curve-fitting against no ground truth, and it would quietly destroy the property
this transform exists to protect. It would also make every recorded justification wrong
without making any of them false in a way a reader could detect.

**Move the tier boundaries.** Accepted. The boundaries were always CHOSEN, with nothing
measured behind 80/60/35. A tier boundary answers "how many cases go in the top queue", which
is a triage policy input, not an empirical claim about employers. And `PLAN.md` already states
the intended queue size, so calibrating to it is fitting to the specification rather than to
taste.

## Decision

**CRITICAL 55, HIGH 45, MEDIUM unchanged at 35.**

- 55 gives 32 CRITICAL, a first-pass queue a small team can actually work, and **16 of the 32
  are small track**, which is the population the dual track exists to reach.
- 35 is unchanged and selects 395 employers, which is the "prioritized investigator queue of a
  few hundred" in the project statement.

## Consequences

- `detection-model.md` updated, since it is the durable spec and two copies of a threshold
  means one is wrong within a week.
- **The boundaries are now distribution-dependent.** If the point values change, or a rule is
  added, or the data is re-ingested with `EMPLOYER_ADDRESS2` (decision 008), the distribution
  moves and these boundaries must be re-measured. The cutoff table above is the tool for that;
  rerun it rather than guessing.
- `risk_score` remains a plain sum of points capped at 100, so it stays auditable and directly
  comparable across builds even as the boundaries move. **Scores are stable; only the labels
  on them are calibrated.** A stored score from an earlier build can be re-tiered without
  recomputation.
- Nothing here says a CRITICAL employer did anything wrong. The tier is review priority.
