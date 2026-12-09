# 012: shared officer replaces shared registered agent as the scored link

**Date:** 2026-08-09
**Status:** Applied at `1e8bac1`. Registered-agent columns retained, unscored.

## Context

`employer_scored` shipped a `shared_registered_agent` rule worth 10 points on the small track,
degree-capped at `MAX_SHARED_ATTRIBUTE_DEGREE = 25` on the reasoning that this is trap 11 and a
cap is how trap 11 is handled.

Reading the top of the queue afterwards showed TEKNOMITE LLC at rank 3, carrying 10 points for
sharing UNITED STATES CORPORATION AGENTS, INC. That is a commercial registered-agent service.

## Why the cap could not work

**Commercial agent services fragment across name spellings, and each variant lands under the
cap.** The cap removed the obvious ones (C T CORPORATION SYSTEM 586, CSC 345 and 157) and left
a 3-25 band that is the same industry:

| Agent key | Employers |
|---|---|
| CORPORATION SERVICE COMPANY | 22 |
| UNITED AGENT GROUP INC. | 21 |
| NORTHWEST REGISTERED AGENT, LLC. | 20 |
| BUSINESS FILINGS INCORPORATED | 17 |
| REPUBLIC REGISTERED AGENT LLC | 17 |
| UNITED STATES CORPORATION AGENTS, INC. | 17 |
| **CT CORP SYSTEM** | **7** |

That last row is **trap 13 defeating trap 11's fix**: a third spelling of the 586-employer
`C T CORPORATION SYSTEM`, small enough to pass. Any threshold on a key that is really one
entity under several spellings is defeated the same way.

**Measured: 222 of the 311 employers in the band sit on a commercial agent service**, by
conservative name match. 228 were scored for it. Sharing Northwest Registered Agent is about as
informative as sharing a bank.

## Why officer is the right instrument, and was always the specified one

`detection-model.md` says **"officer across 3+ entities"**. Registered agent was my proxy for
it, chosen because `sos_registered_agent_key` was a single tidy column while officers arrive as
a pipe-separated list. The proxy was worse than the thing it stood in for.

The distributions are not close, and the reason is structural: **a natural person can only be an
officer of so many companies. A commercial agent service has no such limit.**

| Degree | Officers | Employer slots |
|---|---|---|
| 1 | 13,646 | 13,646 |
| 2 | 682 | 1,364 |
| 3-5 | 137 | 463 |
| 6-25 | 12 | 105 |
| **26+** | **0** | **0** |

**Nothing exceeds the cap at all**, against 5 agent keys covering 1,356 employers. The top of
the officer distribution is entirely natural persons: KEITH KRUGER 15, MICHAEL KRAWITZ 14,
DAVID BUCHANAN 10, SATEESH REDDY MALE 9.

Fires on **223 employers via 149 officers**, of which only **3 rows** look corporate rather
than personal.

## Decision

1. `shared_officer` replaces `shared_registered_agent` as the scored rule, same 10 points, same
   small track. Floor 3 from detection-model.md's wording; the cap is retained as a guard even
   though nothing reaches it, because a registry refresh could introduce one.
2. **Officer degree collapses to employer grain by MAX, not sum.** An employer with two officers
   who each control 3 entities is not twice as linked as one with a single such officer, and
   summing would make large boards look like rings.
3. **The registered-agent columns are retained and carry zero points.** Knowing an employer uses
   CT Corporation is useful context on a review screen, and dropping the columns would break the
   ontology datasource mapping that already points at them. Context, not evidence.

## Measured after the rebuild, commit `1e8bac1`

| | Before | After |
|---|---|---|
| employers flagged by the agent rule | 311 | 311, **but scored on 0** |
| employers scored for `shared_registered_agent` | 228 | **0** |
| employers flagged `shared_officer` | - | **223** |
| employers scored for `shared_officer` (small track) | - | **141** |
| max officer degree observed | - | **15**, against a cap of 25 |
| CRITICAL / HIGH / MEDIUM / LOW | 32 / 88 / 272 / 10,117 | **29 / 90 / 272 / 10,118** |
| `critical_count` (band 5-150) | 32 | **29** |
| `critical_small_track` (must be > 0) | 16 | **13** |
| `qa_checks` | 52 PASS | **52 PASS** |

**The decision 010 tier boundaries survive unchanged** and did not need recalibrating.

**The ranking corrected where it should.** TEKNOMITE LLC was rank 3 in the state, holding 10 of
its 72 points for sharing UNITED STATES CORPORATION AGENTS, INC. It has dropped out of the top
five. Its registry facts are unchanged and it remains a legitimate candidate; it is simply no
longer third on the strength of using a filing service.

The new top five is **three-fifths one building**: DIGITAL TECHNOLOGIES, ARTIFICIAL
INTELLIGENCE and AUGMENTED REALITY TECHNOLOGIES all file from 722 E WHEATLAND RD, Duncanville,
the address a human independently declined to allowlist in Phase B. A hand review and an
automated score reaching the same place by different routes is the strongest corroboration
available in a system with no ground truth.

## Consequences

- 228 employers lost 10 points; 223 gained 10 on a better basis. The sets overlap only partly,
  so the ranking moved more than the net tier counts suggest.
- `employer_objects` and therefore the `Employer` object type gain `shared_officer` and
  `max_officer_degree`. **The ontology does not map them yet**; that is Task 1 of
  `../reference/workshop-build-spec.md`. Until then they exist in the dataset and not on the
  object.
- The AI FDE spec's "known data caveat" about `shared_registered_agent` is now stale and has
  been rewritten.

## The generalisable lesson

**A degree cap assumes the key identifies one thing.** Where the key is a free-text name, one
real-world entity can occupy several keys and defeat any threshold. Trap 13 and trap 11
compound: dedupe the key first, or pick a link type whose degree is bounded by something real,
as officer count is bounded by how many boards a person can sit on.
