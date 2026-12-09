# 009: logical impossibilities are scored on both tracks

**Date:** 2026-08-08
**Status:** Applied in `employer_scored`. One rule affected.

## Context

`detection-model.md` splits scoring into two tracks and lists **filed before incorporation
(40 points)** under the small track only, describing it as "a logical impossibility rather
than a statistical pattern".

## Why the track split exists

Stated in the same document: "Small entities are where the fraud lives, and statistical rules
with minimum-count gates are structurally blind to them." The split is a response to a
property of **statistical** rules. A burst share needs enough filings to be meaningful; a
conversion ratio needs a denominator.

A contradiction between two government records has no minimum count. It does not become less
contradictory above ten filings.

## Measurement

Of the 5 employers where `flag_filed_before_sos_registration` fires:

| Employer | Track | Filings | Days LCA before registration |
|---|---|---|---|
| STAFFWORXS LLC | **large** | **38** | 15 |
| AG Fintax LLC | small | 1 | 772 |
| Q Trade International Corp | small | 1 | 167 |
| KVISTA LLC | small | 1 | 192 |
| VKAAS LLC | small | 2 | 48 |

As specified, **STAFFWORXS LLC would score 0 for this rule**: an employer with 38 certified
filings whose first LCA predates its own registration by 15 days. That is the single hardest
fact the system holds about it, and the track split would have discarded it.

## Decision

`filed_before_registration` moves to a new `_both_track_rules()` block that ignores the track
split. It is the only rule in that block, and the block exists so the distinction is
structural rather than a special case buried in a condition.

The remaining registry rules (`registry_inactive`, `no_right_to_transact`,
`absent_from_registry`, `no_officers_on_record`) stay small-track as specified. They are
arguably in the same category, but the same reasoning does not force it: a dissolved entity
still filing is strange at any size, yet at large-employer scale it is far more often a
corporate reorganisation than a shell. **Left as specified rather than changed on an argument
with no measurement behind it.** That is the difference between this decision and a rewrite of
the model.

## Consequences

- `common_points` and `common_reasons` are emitted alongside the per-track columns, so it
  stays visible on the row which block awarded what.
- One large-track employer gains 40 points. Whether that moves it into CRITICAL depends on its
  other signals and is reported in `06-scoring.md`.
- If a future session adds another impossibility rule (a filing dated after a dissolution, an
  entity whose FEIN belongs to a different company), it belongs in `_both_track_rules()`. The
  block is the place to put it and the docstring says so.
