# 013: a FEIN mismatch is not an absence from the registry

**Date:** 2026-08-11
**Status:** Applied at `bbc0c72`. Rebuilt and re-measured.

## How it was found

By running the **per-rule firing census** for the first time: one row per scoring rule, counting
how many employers it fires on. This is the check proposed after decisions 011 and 012 and never
built. It paid for itself immediately.

The census also produced the reassuring half. Counting employers whose entire score comes from
broad rules (firing on 400+ employers):

| Tier | n | broad-only |
|---|---|---|
| CRITICAL | 29 | **0** |
| HIGH | 90 | 3 |
| MEDIUM | 272 | 46 |

**Every CRITICAL case rests on at least one specific contradiction.** Inspecting the 46 weak
MEDIUM cases is what exposed this defect.

## The defect

`absent_from_registry` fired on `flag_sos_not_found`, which is 1 whenever the registry returned
usable evidence and did not confirm a match. That covers **two outcomes that are not the same
fact**, and they turn out to be perfectly separable:

| | `no_search_result` | `fein_mismatch` |
|---|---|---|
| employers | 1,203 | 674 |
| returned any registry search hit | **0** | **674 of 674** (13,875 hits) |
| carries `unconfirmed_candidate_name` | **0** | **674 of 674** |
| meaning | Registry holds no entity of this name | Entities of this name **exist**; none publishes a matching FEIN |

`no_search_result` is an absence. **`fein_mismatch` is an identity-confirmation failure**, and
for a large company a routine one: the Texas registration sits under a subsidiary or a parent,
so the FEIN on the LCA differs from the FEIN the state publishes.

**The weaker of the two was doing more work.** A `fein_mismatch` employer was 6.2 percent likely
to reach the queue against 3.0 percent for `no_search_result`, and **33 of the 42** above-LOW
`fein_mismatch` employers got there through this flag.

The false positives were conspicuous. Among the broad-only cases: **DNV GL USA, Inc.**, the
global certification and assurance firm, and **Chicago Bridge & Iron Company (Delaware)**.
Neither is a shell by any reading, and both sat at 44 to 49.

## Decision

1. `absent_from_registry` keeps 12 points and now requires `sos_outcome = 'no_search_result'`.
2. `fein_mismatch` becomes its own rule, **`registry_identity_unconfirmed`, at 4 points**. We
   cannot separate subsidiary structure from "the stated FEIN corresponds to no registered
   entity of this name", so it is weighted to break a tie and never to decide a tier. Same
   treatment as duplication, and for the same reason.
3. `sos_outcome` is coalesced to blank in `employer_scored`. Both rules compare it by equality
   and a null would make both comparisons null, so both would silently never fire.

**`flag_sos_not_found` in `employer_sos` is unchanged.** It correctly means "the registry
answered and did not confirm", and the QA row `employer_sos_not_found_ungated` still asserts it
cannot fire on a coverage gap. The distinction being drawn here is a *scoring* one and belongs
in the scoring transform, which is the only place points are assigned.

## The pattern, for the fourth time

Three states were collapsed into two, and the collapsed one was read in the direction that
manufactures a finding. Decision 011 was a null read as a worst-case value. Decision 012 was a
paid service read as a relationship. This is an identity gap read as non-existence.

**Every one of them was invisible to the QA gate**, which asserts nulls, domains, grain and
counts, and cannot see a rule firing for the wrong reason. The firing census is the check that
sees this class, and it found this one on its first run. **Build it as a `qa_checks` row with
expected bands per rule.**

## Measured after the rebuild, commit `bbc0c72`

| | Before | After |
|---|---|---|
| CRITICAL / HIGH / MEDIUM / LOW | 29 / 90 / 272 / 10,117 | **29 / 84 / 270 / 10,126** |
| above LOW | 391 | **383** |
| `qa_checks` | 52 PASS | **52 PASS** |

**8 employers left the queue and CRITICAL did not move at all**, which is the intended shape:
this rule was never load-bearing at the top, only in the weak tail.

Behaviour verified on named cases:

| Employer | Before | After | Rule now firing |
|---|---|---|---|
| DNV GL USA, Inc. | 49 | 41 | `registry_identity_unconfirmed (+4)` |
| Chicago Bridge & Iron | 44 | 36 | `registry_identity_unconfirmed (+4)` |
| GIGA CLOUD SERVICES INC | 49 | **49** | `absent_from_registry (+12)`, unchanged |

GIGA CLOUD is the control: its outcome is `no_search_result`, a genuine absence, so it keeps the
full 12. The rule now separates the two populations exactly as intended.

## Residual, and it is not fixed by this change

**Removing 8 points does not remove these employers from the queue.** DNV GL USA sits at 41 and
Chicago Bridge & Iron at 36. **Both remain MEDIUM**, because generic clusters alone reach 37:
address 12 plus phone 10 plus representation 10 plus dispersion 5.

That is the real shape of the remaining weakness. `representation_cluster` fires on 3,602
employers and `address_cluster` on 2,385, so three broad signals stack past the MEDIUM
threshold with nothing specific being true. **Two candidate fixes, neither yet chosen:**

- Require at least one specific signal to exceed MEDIUM, making broad signals amplifiers rather
  than primaries.
- Lower the broad cluster weights and re-calibrate the boundaries.

The first is more honest about what the score claims. Both need measuring before either is
picked, and both move the tier distribution, so decision 010 would need redoing.
