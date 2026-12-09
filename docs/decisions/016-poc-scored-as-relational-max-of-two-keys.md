# 016 - The POC family is scored as one RELATIONAL rule reading the max of two keys

Date: 2026-08-16. Built and verified at commit `314a042`.

## Context

Decision 015 established the POC family and built `employer_poc`, deliberately unconsumed by
scoring until an allowlist existed. This decision covers the allowlist and the scoring rule.

## Decision

**1. The POC allowlist is `rule_corporate_family`, and nothing else.**

`multitenancy_allowlist` gains a third family rather than a second allowlist table. The only
rule that fires on it is the corporate-family rule already used for the physical family. That
is not a shortcut: the innocent case for a shared POC is sixteen Conduent subsidiaries naming
one immigration inbox, which is one economic entity, so counting the inbox as fifteen links
restates a single fact. That is exactly what the rule already says about a shared address.

`rule_volume_practice` is effectively inert here, and the measurement says why. In the
representation family one law firm holds 406 employers. In the POC family, of 4,138 values at
degree 2 or more, **exactly one exceeds the degree cap of 25**, and it is an address at 27.
Every email, person and phone value tops out at 21. A point of contact is a named employee;
a law firm is a business with a client book. There is no infrastructure tail to cut.

**2. The scored rule reads the MAX of the email and person degrees, not the sum.**

`shared_poc`, 10 points, both tracks, threshold 3. Summing would pay twice for one
relationship, which is the same error `employer_graph` avoids by putting attorney, lawfirm
and preparer in a single family. The threshold matches `SHARED_OFFICER_MIN` rather than
`CLUSTER_MIN_REPRESENTATION`, because a POC is a named person and the officer rule is the
closer analogue.

**3. It is RELATIONAL, so it cannot open the queue gate.**

Naming the same contact as three other companies connects them; connection is not a
contradiction. The rule raises the score of an employer that already has intrinsic evidence
and does nothing for one that does not. This is what bounded the tier movement below.

**4. `poc_phone` and `poc_address` are produced and allowlisted but NOT scored.**

They exist so the family is complete and so a future graph link family can use them. Adding
them to the scored max would change what the rule means without a measurement behind it.

## Evidence

Built table, 2026-08-16.

Allowlist, by slot:

| Slot | Values at degree >= 2 | Allowlisted | Max degree |
|---|---|---|---|
| `poc_address` | 1,611 | 38 | **27** |
| `poc_person` | 1,027 | 42 | 21 |
| `poc_phone` | 836 | 47 | 21 |
| `poc_email` | 664 | 43 | 21 |

Allowlist total went 1,848 to **2,018**, inside the 1400-2400 QA band. The top of what the
rule removes is Conduent, Christus Health, Jacobs, ExxonMobil and Shell. Gating works: the
largest ungated POC cluster is 27 and the largest **gated** one is **14**.

`shared_poc` fires on **760 employers**: 27 CRITICAL, 37 HIGH, 54 MEDIUM, 642 LOW.

**Decision 015's finding is now visible on the row.** Every Duncanville employer reads
`gated_poc_email_cluster = 1` against `gated_poc_person_cluster` of 10, 3 or 2. Had the rule
been built on email as `09-data-enrichment.md` recommended, it would have scored the entire
cluster zero.

## Consequences

**Tiers moved, and this was expected and accepted.** Combined with decision 017, which lands
in the same build:

| Tier | Before | After |
|---|---|---|
| CRITICAL | 29 | **42** |
| HIGH | 80 | **97** |
| MEDIUM | 233 | **253** |
| LOW | 10,167 | **10,117** |
| Above LOW | 342 | **392** |
| `critical_small_track` | 13 | **20** |

`qa_checks` is **52 of 52 PASS**. `critical_count` 42 sits inside the 5-150 band, so decision
010's tier boundaries did not need recalibrating.

**The pre-build estimate in the code was wrong and was corrected rather than left standing.**
It predicted 85 allowlisted POC values and "nothing above the cap, largest 21", both measured
on the email and person slots alone. The built numbers are 170 and one value at 27. Corrected
at commit `b85fe43`, comments only.

**Two employers now score 59 and sit at LOW**, `ARTIFICIAL INTELLIGENCE TECHNOLOGIES LLC` and
`DATA SCIENCE TECHNOLOGIES LLC`, because every signal they carry is RELATIONAL and the queue
gate holds them. That is the gate working as designed, and it is the UI consequence already
recorded: sort by tier first, then score.
