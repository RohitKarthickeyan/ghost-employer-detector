# 024. A DBA suffix breaks the USCIS name key and manufactures hub absence

Date 2026-08-23. Found while vetting a second demo cluster, by checking a candidate against a
public source and getting an answer the pipeline disagreed with.

## The finding

`Vak IT Systems Inc` scores **48 HIGH**, and 15 of those points are `absent_from_uscis_hub`.
It is not absent. It has 18 matched adjudications across FY2024 and FY2025.

The hub carries it under two names that our key does not match:

| Source | Name | `employer_name_key` | `tax_id_last4` |
|---|---|---|---|
| LCA | `Vak IT Systems Inc` | `VAK IT SYSTEMS` | |
| USCIS | `VAK IT SYSTEMS INC DBA VTEAM IT` | `VAK IT SYSTEMS DBA VTEAM IT` | 1684 |
| USCIS | `VTEAM IT` | `VTEAM IT` | 1684 |

`prep/normalize` strips corporate suffixes. **It does not split on ` DBA `**, so the trade name
survives inside the key and the join misses.

Corroborated externally: the company trades as VTeam IT, and public trackers report 8 of 8 FY2025
petitions approved. **Remove the 15 points and it drops from 48 HIGH to 33 LOW.**

## Why this matters more than one employer

`absent_from_uscis_hub` is 15 points, the second largest award in the system, and it is
INTRINSIC, so it **opens the queue gate**. An employer with no other intrinsic evidence reaches
the queue on this rule alone. A join miss therefore does not just inflate a score, it can create
a queue entry from nothing.

This is `limitations.md`'s name-matching caveat firing in the live queue rather than in theory:
"a null conversion ratio can mean a failed join or an absence of petitions, and the two are not
distinguishable from the data." They were distinguishable here, by one web search.

Decision 017 already guarded this rule on the data window, which removed absences that were
impossible by construction. **This is the other half: absences that are artifacts of the key.**

## Decision

**Do not patch the demo around it. Fix the key, and measure the blast radius first.**

Two steps, in order:

1. **Count the damage before changing anything.** How many employers scoring
   `absent_from_uscis_hub` have a hub row whose key starts with their key followed by ` DBA `,
   or whose `tax_id_last4` matches their FEIN last four. That number decides whether this is one
   employer or a systematic hole.
2. **Split the key on ` DBA ` at normalization** and keep the left side, in the one shared
   normalization function, never a copy. See trap 5.

**`EMPLOYER_FEIN` is the real fix and this is the third time it has come up.**
`data-sources.md` already calls it "the highest-value underused column": LCA carries the full
FEIN, the hub carries its last four, the registry carries the full number. The USCIS row here
carries `1684` and would have resolved this deterministically with no string matching at all.
A DBA split is a patch on a class of failure that a FEIN join closes properly.

## Consequences

- **`Vak IT Systems Inc` must not be shown as suspicious in any demo.** It converts petitions.
- **Any employer scoring `absent_from_uscis_hub` is now suspect until its FEIN is checked.**
  That rule fires on enough of the queue to matter, and nothing currently distinguishes a real
  absence from a key miss.
- Nothing in `qa_checks` can see this. Every check asks whether a value is right; this is a join
  that silently matched nothing, which is the same failure family as decision 021's rule that
  never fired. **A coverage check on the USCIS join rate would catch it**: what share of
  employers with 10+ certified positions have no hub row at all, tracked over time.
- The rule is otherwise working. Do not weaken or remove it on the strength of one false
  positive; fix the identifier it depends on.
