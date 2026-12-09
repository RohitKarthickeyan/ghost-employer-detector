# 020 - Records may now argue for an employer, and one registry lapse is scored once

Date: 2026-08-16. Commit `a076d64`.

## Context

`Spray Engineering Devices US Inc` held the highest score in the dataset at **94**, and its
record does not support that. One filing. One worksite. One state. `secondary_entity = No`, so
the worker is at the employer's own site rather than placed at a client. Wage $110,000 with
`pct_wage_at_floor` 0.00 and `pct_below_market` 0.00, which is among the cleanest wage records
of any employer in the system. Texas-formed, FEIN-confirmed, registered agent a named natural
person, registered 237 days **before** its LCA.

Its 94 came from being young and behind on franchise tax.

Two separate defects produced that, and both are general.

## Defect 1: one administrative event scored twice

`registry_inactive` (15) and `no_right_to_transact` (12) both fired. For Spray, and for most
employers, these are one event described twice: the franchise tax lapses, Texas ends the right
to transact, and the entity status becomes INACTIVE. 27 points for a single fact.

**Measured before changing it, and the measurement changed the fix.** The flags are NOT
redundant:

| `flag_sos_inactive` | `flag_no_right_to_transact` | Employers |
|---|---|---|
| 1 | 1 | 264 |
| 1 | 0 | **145** |
| 0 | 1 | **53** |

Deleting either rule would lose real signal from 198 employers. **Decision: make the second
conditional rather than delete it.** `no_right_to_transact` now fires only when
`flag_sos_inactive == 0`, so it scores when it adds a fact the first rule did not. 264
employers lose 12 points; 198 keep everything they had.

## Defect 2: nothing in the system could argue for an employer

Every rule could only add. That is not neutrality, it is a ratchet. An employer paying above
market on every filing, at one worksite, in one state, was scored identically to one paying the
floor across twenty states.

**Decision: a new `EXCULPATORY` evidence kind, and the first negative rule.**

`wages_above_market`, **-10**, fires when not one filing sits at the prevailing floor and not
one is below the BLS market rate. The ghost thesis rests on wage extraction; an employer paying
above market on every filing is contradicting that thesis with its own records, and until now
had no way to say so.

Three constraints make it safe:

**The BLS guard is trap 14 running backwards.** Both wage shares are coalesced to 0.0 and this
rule tests for `== 0`, so without requiring `pct_bls_matched > 0` the **178 employers with no
BLS match** would satisfy both conditions on missing data and collect the credit for free. A
measurement gap must not become an exoneration any more than decision 011 let one become an
accusation. This is the same trap as 14, in the opposite direction, and it is the reason that
trap is stated as being about the direction of the comparison rather than about nulls.

**Exculpatory points are excluded from `intrinsic_points`.** The kind changes a score, never
queue eligibility. It can neither open the gate nor close it.

**`risk_score` is floored at 0 as well as capped at 100.** `score_negative` became reachable
the moment a rule could subtract.

## Result

| | Before | **After** |
|---|---|---|
| CRITICAL | 40 | **23** |
| HIGH | 95 | **62** |
| MEDIUM | 257 | **161** |
| LOW | 10,117 | **10,263** |
| Above LOW | 392 | **246** |
| `critical_small_track` | 19 | **3** |
| `qa_checks` | 56 PASS | **56 PASS** |
| Negative scores | n/a | **0** |

`Spray Engineering Devices US Inc` 94 to **72**, still CRITICAL.
`QUANTUM TECHNOLOGIES LLC` unchanged at 61; it pays at the floor, so it earns no credit.
`wages_above_market` fires on **4,155 employers**, almost all already LOW.

## The consequence that needs a human decision

**`critical_small_track` fell from 19 to 3.** It passes QA, whose floor is 1, and 23 CRITICAL
sits inside the 5-150 band, so nothing is red. But the dual track exists specifically so small
entities can reach the queue, and 3 of 23 is a much thinner showing than 19 of 40.

The honest reading is that a large share of small-track CRITICALs were reaching that tier on
the 27-point double count, which means they were never as strong as they looked. That is the
fix working. But it also means **decision 010's tier boundaries were calibrated against a
distribution that no longer exists**, and 55 / 45 / 35 may now be too high rather than the
scores being too low.

**Not recalibrated here, deliberately.** Moving boundaries in the same change that moved the
distribution makes both unattributable, and the tiers had already moved four times on this
date. Recalibrate as its own pass, against a fresh percentile measurement, with the queue-size
target from `PLAN.md` as the input.

## Consequences

- **The queue is 246 employers, down from 392.** Still "a few hundred", which is `PLAN.md`'s
  stated target, and the reduction is concentrated in cases that were double counted.
- `EXCULPATORY` is a kind, not a one-off. Other exculpatory facts exist and are unbuilt:
  single worksite, own-site work rather than client placement, and a long unbroken filing
  history with adjudications. Each needs its own measurement before it earns a weight.
- **No exculpatory rule may ever be gated on an absence.** `wages_above_market` requires
  positive BLS coverage. Any future one must require positive evidence of the exculpating
  fact, never the absence of an incriminating one, or a coverage gap becomes an acquittal.
