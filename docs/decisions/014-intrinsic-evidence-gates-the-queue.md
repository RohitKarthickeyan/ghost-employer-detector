# 014: intrinsic evidence is required to enter the investigator queue

**Date:** 2026-08-11
**Status:** Committed `63030a7`, **building at time of writing. Results not yet verified.**

## Context

Decision 013 fixed `fein_mismatch` being scored as absence, and explicitly recorded that the
fix was insufficient: DNV GL USA fell from 49 to 41 and Chicago Bridge & Iron from 44 to 36,
and **both remained MEDIUM**, because relational signals alone reach 37.

## The measurement that decided it

An earlier cut of "specific versus broad" used **firing count**, which conflates *common* with
*not evidence*. `absent_from_registry` fires on 1,580 employers and is still intrinsic evidence
about that employer. Recut by **kind**:

| Kind | Meaning | Rules |
|---|---|---|
| **INTRINSIC** | This employer's own records are anomalous or self-contradictory | filed before registration, formed within 18 months, registry inactive, no right to transact, absent from registry, no officers, absent from USCIS hub, low conversion, wages at floor, wages below market, Level I on senior titles, burst, template filings, lottery ticket |
| **RELATIONAL** | This employer resembles or connects to others | address / phone / representation cluster, component zero adjudicated, shared officer, dispersed worksites |
| **CONTEXT** | Worth showing, never worth acting on alone | registry identity unconfirmed |

Employers above LOW with **no intrinsic evidence at all**:

| Tier | n | no intrinsic |
|---|---|---|
| CRITICAL | 29 | **0** |
| HIGH | 84 | 4 |
| MEDIUM | 270 | 37 |

**41 employers**, including DNV GL USA and Chicago Bridge & Iron. On the small track,
address 12 + phone 10 + representation 10 + dispersion 5 = 37, clearing MEDIUM's 35 with
nothing intrinsic true.

## Decision

**An employer with no INTRINSIC evidence is held at LOW regardless of its relational score.**

This is the system's own claim applied to itself. It exists to say that government records
contradict each other in ways hard to explain innocently. Sharing a building and a law firm
with other companies is not a contradiction, so it is not a reason to open a case.

Three implementation choices worth preserving:

1. **Kind is declared per rule and validated at build time.** `_apply` raises on an unknown
   kind. A rule added later cannot silently default to the permissive side, which is how the
   previous three defects all happened.
2. **CONTEXT does not open the gate.** `registry_identity_unconfirmed` is 4 points and is
   documented as a tie-breaker that must never decide a tier. Letting it satisfy the gate would
   make it decide one, which is exactly the DNV GL case.
3. **`risk_score` is unchanged by the gate.** The relational facts are real and the score still
   reports them; only the tier is held at LOW. `has_intrinsic_evidence` and
   `gated_out_no_intrinsic` make the demotion visible and auditable rather than silent. This
   preserves decision 010's property that scores stay comparable across builds while labels
   move.

## Consequence for any UI

**Sort the queue by tier first, then score.** A gated employer can carry a score of 41 while
sitting in LOW, and a score-first sort would place it above a genuine MEDIUM at 36.
`../reference/workshop-build-spec.md` needs this note.

## VERIFIED after the build, commit `63030a7`

Every prediction held exactly.

| | Before | Predicted | **Measured** |
|---|---|---|---|
| CRITICAL | 29 | 29 | **29** |
| HIGH | 84 | 80 | **80** |
| MEDIUM | 270 | 233 | **233** |
| LOW | 10,126 | 10,167 | **10,167** |
| `gated_out_no_intrinsic` | - | ~41 | **41** |
| `qa_checks` | 52 PASS | 52 PASS | **52 PASS** |

**`critical_count` held at 29 with `critical_small_track` at 13**, which was the test for an
intrinsic rule misclassified as relational. **`gate_leak` is 0**: no employer lacking intrinsic
evidence sits above LOW anywhere in the table. 342 employers above LOW, down from 383.

Decision 010's boundaries survive a fourth change without recalibration.

### Behaviour on named cases

| Employer | Score | Tier | Intrinsic | Why |
|---|---|---|---|---|
| Spray Engineering Devices | 84 | CRITICAL | 1 | Registry inactive, no right to transact, formed within 18 months |
| DIGITAL TECHNOLOGIES LLC | 73 | CRITICAL | 1 | Burst, low conversion, wages at and below floor |
| GIGA CLOUD SERVICES INC | 49 | **HIGH** | 1 | `absent_from_registry`, a genuine `no_search_result` |
| **DNV GL USA, Inc.** | 41 | **LOW** | **0** | Only relational plus a 4-point tie-breaker |
| **Chicago Bridge & Iron** | 36 | **LOW** | **0** | Same |

GIGA CLOUD is the control that proves the gate is not simply demoting everything with a large
cluster footprint: identical relational profile to DNV GL, but it carries one real absence, so
it stays in the queue. The gate separates evidence from resemblance rather than penalising size.

**Note the scores are unchanged.** DNV GL still reads 41 with its relational facts intact in
`score_reasons`; only the tier moved. That is the intended design and the reason the UI must
sort by tier before score.
