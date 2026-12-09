# 019 - BRAND_MIN_TOKEN_CHARS lowered to 3, because DNV is an initialism and a brand

Date: 2026-08-16. Commit `f3bc791`.

## Context

`rule_corporate_family` in `multitenancy_allowlist` suppresses a shared attribute when the
employers holding it are one economic entity: twelve subsidiaries of one company at one address
are a restatement, not twelve links. It fires on four conditions, and `BRAND_MIN_TOKEN_CHARS`
was set to 4 with the comment "so initialisms and articles cannot become a brand".

Decision 016 extended this rule to the new POC family, which is what exposed the problem. A
rule that had been quietly under-firing on the physical family became visible once it also
governed the point-of-contact family.

## What was wrong

Eight DNV entities share `HOUIMMIGRATION@DNV.COM`, a corporate immigration inbox. Each scored
`shared_poc (+10)`, and **`DNV GL Noble Denton USA, LLC` reached CRITICAL 69, inside the top
ten of the investigator queue.** That is precisely the trap 11 false positive the allowlist
exists to prevent.

The value cleared every substantive test and failed only on token length:

| Condition | Threshold | DNV | |
|---|---|---|---|
| `brand_share` | >= 0.60 | 0.875 | pass |
| `brand_exclusivity` | >= 0.50 | 0.875 | pass |
| `brand_members` | >= 3 | 7 | pass |
| **token length** | **>= 4** | **3** | **FAIL** |

`JANITH.TRUESDELL@SHELL.COM` has the same shape at degree 9, `brand_share` 0.889 and
`brand_exclusivity` 1.0, and **is** allowlisted. The only difference is that SHELL has five
letters and DNV has three.

**The comment conflated two things.** "Initialism" and "not a brand" are not the same claim.
DNV is Det Norske Veritas; KBR is Kellogg Brown and Root; NTT is Nippon Telegraph and
Telephone. Being an initialism is what a great many real brands are.

## Decision

`BRAND_MIN_TOKEN_CHARS = 3`.

**The guard against a generic three-letter opener was never this constant.** It is
`BRAND_MIN_EXCLUSIVITY`, which requires that half of every Texas employer whose name starts
with that token sits in this one cluster. An article or a common word cannot clear that. The
length floor was a proxy for a job another threshold already does properly, and it was
suppressing real corporate families to do it.

## Evidence

Measured on the built allowlist before the change: lowering to 3 allowlists **53 further
values covering 256 employer slots**, 13 in the physical family and 40 in POC. The tokens are
**KBR, DNV, NTT, SCI, IDG, HNI, RRC, UES, IES, ACE, AIR**. Every one is a real corporate
initialism.

## The measured result, and a prediction that was wrong

**`DNV GL Noble Denton USA, LLC` went CRITICAL 69 to MEDIUM 37 and left the queue entirely.**

The prediction before the build was 69 to 59, staying CRITICAL, on the reasoning that it would
lose only the 10 relational points from `shared_poc` while keeping `registry_inactive` and
`no_right_to_transact`. It lost **32**: `shared_poc` 10, `address_cluster` 12 and
`phone_cluster` 10.

The error is instructive. The prediction counted only the POC family, but the same measurement
that justified this change had already recorded that **13 physical values** would be
allowlisted alongside the 40 POC ones. DNV's subsidiaries share an address and a phone for
exactly the reason they share an inbox: they are one company. Suppressing one family and not
the other would have been the incoherent outcome. The fix was more correct than the reasoning
that proposed it, which is luck rather than rigour and is why it is written down here.

Final tiers **40 / 95 / 257 / 10,117**, 392 above LOW, `critical_small_track` 19,
`qa_checks` 56 of 56 PASS, `allowlist_total` 2,071 against a 1400-2400 band.

## Consequences

- This is a **pre-existing weakness in a rule reused by decision 016**, not new code. It had
  been under-suppressing the physical family since the allowlist was built; nobody saw it
  because no scored rule depended on those particular values until POC arrived.
- **Worth generalizing:** a threshold that exists as a proxy for another threshold's job is a
  liability. `BRAND_MIN_TOKEN_CHARS` was guarding against generic tokens, which
  `BRAND_MIN_EXCLUSIVITY` already does directly and better.
- Trap 13 is still live and now matters more, because `brand_members` counts name keys rather
  than economic entities and this rule governs three families instead of two. A misspelling
  inflates `brand_share` and `brand_exclusivity` in the direction that allowlists too much.
  `../decisions/007-brand-members-counts-name-keys.md`
- The two hard curated overrides from decision 007 are unaffected: a `review_candidate` verdict
  beats any rule, now and after any future retune.
