# 007: brand_members counts name keys, not economic entities

**Date:** 2026-08-08
**Status:** Two hard-override declines applied. Rule fix deferred to Phase D.

## Context

`00-status.md` listed "review the `corporate_family` soft tail" as a cheap prerequisite before
Phase D consumes the allowlist. The concern on record was generic leading tokens (WEST, BUREAU,
REAL, SCOTT) clearing `BRAND_MIN_EXCLUSIVITY = 0.50`.

The review found the generic-token concern was mostly unfounded, and a different, worse defect
underneath it.

## What the soft tail actually was

Of the four flagged tokens, two are real corporate families and the rule got them right:

| Token | Members | Verdict |
|---|---|---|
| SCOTT | Scott & White Memorial Hospital, Scott & White Clinic, Temple | Real. Baylor Scott & White campus |
| BUREAU | Bureau Veritas Holdings / Certification NA / North America / Inspection & Insurance, Houston | Real |
| HUDSON | Hudson Advisors, Hudson Americas, Hudson Homes Management, Dallas | Real |
| OCCUPATIONAL | Occupational Health Centers of CA / KS / Southwest / WA, all c/o Concentra | Real. Same shape as Apogee |

**Token length is not the discriminator and must not be used as one.** The four-character
tokens are CEVA, TTEC, REAL and WEST. Raising `BRAND_MIN_TOKEN_CHARS` to 5 would kill CEVA
Logistics and TTEC Holdings to catch two entries.

## The actual defect

`brand_members` is `countDistinct("employer_name_key")` over keys whose leading token matches
the modal token. **It counts name keys. It does not count economic entities.**

Six misspellings of one company therefore read as six subsidiaries, and both derived ratios
inherit the inflation:

- `brand_share` = brand_members / employer_count, so misspellings push a value over the 0.60
  floor that a single real occupant never would.
- `brand_exclusivity` = brand_members / brand_statewide_employers, where misspellings inflate
  the numerator and the denominator together.

### The case that exposed it: 8668 JOHN HICKMAN PARKWAY, FRISCO

The allowlist row reads `brand_share = 0.667`, "4 of 6 employers here open with the name token
MYTHRI ... One economic entity, so the shared address is a restatement, not a link."

The four are:

| Key | Filings | Phone | Preparer |
|---|---|---|---|
| MYTHRI CONSULTING LLC | 152 | 9724308881 | self |
| MYTHRI CONSULTING LLCC | 1 | 9724308881 | self |
| MYTHRI CONSUTING LLC | 1 | 9724308881 | self |
| MYTHRI ONSULTING LLC | 1 | 9724308881 | self |

One company and three typos of its own name. It contributes **one** occupant, not four. The
sentence in `allowlist_reason` is true of the four keys and false of the address.

The remaining two occupants are unrelated. Querying the raw address rather than the normalized
value shows the full picture, because a `JON HICKMAN` street typo splits one more key off:

MYTHRI (5 variants), Siri Data Analytics LLC (25 filings), TECHNOVERA INC (22), QCENTRIO
TECHNOLOGIES LLC (20), TECHSARA SOLUTIONS INC (9), Bython Media INC (1). Ten keys, **100
percent NAICS 54**, most carrying no attorney and no preparer.

That is the same shape as `722 E WHEATLAND RD|DUNCANVILLE|75116`, which a human already
declined. Here a rule allowlisted it, and it did so on the strength of typos.

### The second decline: WEST, phone 6265314594

`brand_share = 1.0`, so it is not a soft-tail case by the recorded metric at all. WEST is a
direction, not a brand. The four employers are West Lake Distro (Addison), West Ocean Distro
and West Ocean Inc (Richardson) and West Sea Inc (Houston): **three cities, four distinct
street addresses, no shared address whatsoever**, joined only by one phone whose 626 area code
is Los Angeles County.

A corporate family that shares a switchboard shares a building. This one shares nothing else.

## Decision

1. Both values added to `CURATED_REVIEW` as `review_candidate`, which is a hard override:
   `allowlisted` stays 0 no matter what any rule says, now or after a retune.
2. **The rule itself is not changed in this session.** The correct fix is to collapse
   near-duplicate name keys before counting `brand_members`, which needs an edit-distance or
   shared-phone collapse inside the transform and would change every `brand_*` figure in
   `04-allowlist.md`. That is Phase D work, done once, with a re-measure.
3. `employer_phone 9724308881` stays allowlisted and this is correct. All six keys sharing it
   are MYTHRI plus its own misspellings, so that phone genuinely is a restatement of one
   entity. The address was the wrong entry, not the phone.
4. `employer_phone 5122981899` (REAL) stays allowlisted. Same generic-token weakness as WEST,
   but the three entities are co-located and total 4 filings, so it cannot reach an
   investigator queue either way. Recorded in the transform so the next review does not redo
   the work.

## Why declining is the safe direction

**The allowlist is the only place in this pipeline where an error is invisible.** Every other
false positive lands in the queue and an investigator dismisses it in a minute. A wrong
allowlist entry silently deletes a case that would otherwise have surfaced, and nothing
downstream can tell it apart from a cluster that was never there.

So marginal entries get declined, not accepted. Declining accuses nobody; it only leaves the
cluster's signal switched on.

## Consequences

- 69 rule-allowlisted `corporate_family` values become 67. Two values return to scoreable.
- `employer_duplication` does **not** cover the MYTHRI relationship and cannot: it is a
  per-employer transform, and all three typo keys have `duplication_evaluable = 0` because
  they hold one filing each. The graph was the only place that cluster was visible.
- **A near-duplicate employer name signal does not exist anywhere in the pipeline.** One
  employer filing under four spellings is invisible to every current transform. Whether that
  is worth building is a Phase D question, not settled here.
- New trap recorded in `../reference/traps.md`: a count of name keys read as a count of
  companies.
