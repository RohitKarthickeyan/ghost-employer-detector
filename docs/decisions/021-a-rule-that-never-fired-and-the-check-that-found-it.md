# 021 - A scoring rule that never fired, and the class of check that finds them

Date: 2026-08-17. Commit `bdfa4e3`.

## What was wrong

`lottery_ticket_withdrawals`, worth 8 INTRINSIC points, **had scored zero points since the day
it was written.**

`beh_lottery_ticket_pattern = 1` on **17 employers**. Every one is small track, with 3 to 8
filings. The rule sat in `_large_track_rules()`, so its condition was true and its track gate
was false on all 17 simultaneously.

**Nothing failed.** No exception, no null, no domain violation, no count out of band. All 56
checks were green. Every check in `qa_checks` examined values, and this is a defect in
*reachability*: no value was wrong, a rule simply did not exist in practice.

## Why the rule was wrong, not the data

This is `../decisions/009-filed-before-registration-both-tracks.md` in reverse.

Decision 009 moved `filed_before_registration` **off** the small track, because STAFFWORXS is
large track with 38 filings and an LCA certified 15 days before the entity registered, and
scoping the rule to small entities would have scored it zero for the single hardest fact the
system held about it. The reasoning was that the dual track exists because statistical rules
with minimum-count gates are structurally blind to small entities, **not** because a
contradiction stops being a contradiction above ten filings.

The identical argument applies here and points the same way. Filing a burst of applications and
then withdrawing them is a behavioural contradiction, not a statistical pattern that needs
volume. `employer_behavior` already applies its own qualifying gates before setting the flag.

**Decision: moved to `_both_track_rules()`.**

## The general failure, and the check for it

Every check in this file until now asked "is this value right". None asked "does this rule
exist". A rule can be:

- scoped to a track its population never occupies, which is this case
- conditioned on a column that is always null or always coalesced past the threshold
- shadowed by an earlier condition
- left behind by a refactor that renamed the column it reads

All four are invisible to value checks, and all four produce a score that looks entirely
reasonable without the rule in it.

**`scored_rules_never_fired`** compares the rule names present in `score_reasons` against
`all_rule_names()`, imported from `employer_scored` so the audit cannot drift from what it
audits. It found this bug on its first run.

Two further structural checks landed with it:

- **`pipeline_key_agreement`**, the `employer_name_key` sets across `employer_base`,
  `employer_scored` and `employer_objects`. **Sets, not row counts:** a layer that drops one
  employer and duplicates another keeps its count and fails this.
- **`employer_poc` coverage**, the fourth feature transform, which had no QA at all. Adds
  rows, a column floor and a null sweep.

## Result

| | Before | **After** |
|---|---|---|
| `qa_checks` | 56 of 56 | **61 of 61 PASS** |
| `scored_rules_never_fired` | not measured | **0** |
| `lottery_ticket_withdrawals` fires on | **0** | **17** |
| CRITICAL | 23 | **23** |
| Above LOW | 246 | **247** |

`QUANTUM TECHNOLOGIES LLC` unchanged at 61.

The tier movement is one employer, which is the correct size: 17 employers gained 8 intrinsic
points each, and for most that was not enough to change a tier. The value of the fix is not the
movement, it is that a documented signal is no longer silently absent.

## Consequences

- **Three of the four failures found on 2026-08-16 and 2026-08-17 were invisible to QA**: the
  `employer_scored` / `employer_objects` split state, the percolated graph, and this dead rule.
  All three now have guards. The pattern connecting them is that `qa_checks` was built to
  validate values and the pipeline fails structurally.
- **Add a rule, and the census covers it automatically.** `all_rule_names()` is derived from
  the rule lists, so a new rule that cannot fire will fail the check without anybody
  remembering to add one.
- The remaining structural gap is **freshness**. `objects_tier_matches_scored` catches a stale
  `employer_objects` whose tier distribution differs, but not one that happens to match. A
  content hash or transaction comparison would close it. Not built.
- Worth adding to `../reference/traps.md` as a numbered trap: **a rule scoped to the wrong
  track is unreachable and silent.** Not added yet.
