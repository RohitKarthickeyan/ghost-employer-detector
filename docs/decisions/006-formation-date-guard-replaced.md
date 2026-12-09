# 006: The `formation_date_reliable` guard was replaced, because the specified one is a no-op

Date 2026-08-08. Phase C, step 3.

## Context

`effectiveSosRegistrationDate` is not a formation date. Unguarded, it fires the 40-point
"filed before the company existed" flag on established companies that merely re-registered.
This has been a standing risk in `00-status.md` since the registry work began, and it gates the
single highest-weighted flag in the model.

`PLAN.md` specified the guard: mark the date unreliable when a **low `sosFileNumber` pairs with
a recent `effectiveSosRegistrationDate`**, on the theory that an old file number with a new
date indicates re-registration.

## Decision

That rule is discarded and replaced. The new guard keys on independent evidence that the entity
existed **before** its registration date.

## Evidence that the specified rule does not work

**It fires on zero of 10,064 records.**

Texas issues a **new** file number on re-registration, so `sosFileNumber` and
`effectiveSosRegistrationDate` always agree. The 08-series bands per year barely overlap and no
year ever reaches back:

| Registration year | File-number range |
|---|---|
| 2009 | 800983435 to 801211856 |
| 2015 | 802124912 to 802362097 |
| 2020 | 803471710 to 803883834 |
| 2026 | 806308878 to 806710155 |

**Confirmed on the exact case the guard was invented for.** Dell Technologies Inc., fetched
live, holds `sosFileNumber` 0806671479 with an effective date of 06/26/2026. Both are 2026. A
low-number-with-recent-date test does not flag Dell, because Dell's number is not low.

Shipping it would have left the 40-point flag believing it was guarded when it was not. That is
worse than no guard, because a guard nobody re-examines becomes a load-bearing assumption.

## The replacement

Five signals, any one of which marks the date unreliable:

| Signal | Fires on 106 unguarded | Of all 4,519 dated rows |
|---|---|---|
| `stateOfFormation` is not TX, so the date is a foreign qualification date and definitionally not a formation date | 59 | 36.0 pct |
| `taxpayerId` implies a registration year more than 2 years earlier | 41 | 4.1 pct |
| `taxpayerId` starts with 1 and date is 2010 or later (pre-2005 numbering) | 30 | 6.6 pct |
| `reportYear` predates the registration year | 3 | 0.1 pct |
| Officer `AGNT_ACTV_YR` predates the registration year | 3 | 0.1 pct |
| **any** | **101** | **40.8 pct** |

### Both thresholds are measured, not guessed

- **2010 for legacy taxpayer numbers.** Share of leading-1 taxpayer numbers by registration
  era: 71 pct in the 2000s, 34.9 in the mid-2000s, 11.0 in the 2010s, 4.8 in the mid-2010s,
  3.1 in the 2020s. 2010 is the conservative end of that transition.
- **The 2-year lag.** Background residual against the median leading-3 taxpayer number per year
  is +0.4 years at both p50 and p75. A 2-year threshold sits well outside the noise.

The replacement rests on a registry fact established in the same pass: **`taxpayerId` embeds
the FEIN when it starts with 1** (verified on 2,702 of 2,706) **and is sequential when it
starts with 3**. Without that, the age signals would not be computable.

## Consequences

**106 unguarded contradictions reduce to 5.**

- Suppressed: Tesla, Ryan, Daikin, Sunoco GP, Auctane.
- Survive: STAFFWORXS, KVISTA, VKAAS, AG FINTAX, Q TRADE INTERNATIONAL. All small TX-formed
  LLCs whose taxpayer numbers are consistent with their registration dates.

That is exactly the population the flag exists to surface, and the suppressed list is exactly
the false-positive population the standing risk warned about.

The unguarded version is still emitted, as `sos_date_contradiction_unguarded`. It is reviewable
and **must carry no points**. Phase D must gate the 40-point flag on
`formation_date_reliable = 1`.

## What a future session must not do

Do not "restore" the `sosFileNumber` guard on the grounds that it is what the plan said. It was
measured at 0 of 10,064 and disproved against Dell directly. `registry-api.md` records the
same finding on the reference side.
