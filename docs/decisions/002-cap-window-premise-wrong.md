# 002: Drop the March cap-registration anchor, keep the burst signal

**Date:** 2026-08-06
**Decided by:** autonomous, on measurement
**Status:** applied to `../reference/detection-model.md`

## Context

The original spec described a scenario as: cap registration runs early March, so "an employer
whose entire annual volume lands in a two-week pre-registration window, every year, is not
staffing a business."

Building it required knowing where filings actually land. They were measured first.

## The measurement

Monthly share of filings, complete fiscal years (FY2024 / FY2025), on `RECEIVED_DATE`:

| Jan | Feb | Mar | Apr | May | Jun | Jul | Aug | Sep | Oct | Nov | Dec |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 5.0/5.4 | 5.8/5.9 | 6.9/6.8 | 12.4/12.4 | 18.6/15.7 | 17.2/17.1 | 6.3/6.7 | 6.6/6.4 | 6.7/7.6 | 6.7/6.4 | 4.0/4.6 | 3.6/5.2 |

**The filing peak is April to June, 46.7 percent of volume.** Feb 1 to Mar 20 is a 10.5
percent baseline, statistically indistinguishable from January.

The reason is structural: **the March registration requires no LCA**, while the April to June
cap petition window does.

Of 3,978 employers with 3+ complete-FY filings: 113 at >= 50 percent pre-registration
concentration, 65 at >= 60 percent, 11 at >= 80 percent, and **only 3 that repeat it in both
years.** The annual-repetition variant is dead at that sample size.

## Decision

**The premise is wrong; the signal is right.** Keep burst detection, drop the calendar
anchor. Measure max filings in any 14-day window as a share of the year.

## Why this is better, not just different

Against a 9.4 percent large-track zero-adjudication baseline:

| Burst share | Employers | Zero-adjudication |
|---|---|---|
| >= 0.7 | 85 | 36.5 percent |
| >= 0.9 | 39 | 38.5 percent |
| == 1.0 | 20 | 50.0 percent |

**A 5.3x lift, and the strongest single discriminator measured across all four behaviour
families.** The calendar-anchored variant is marginal by comparison (2x at n=65).

## Consequences

`beh_prereg_repeats_annually` is still emitted, as originally specified, but is too sparse to
rank on and should not carry weight.

The lift figure inherits the confounded-proxy caveat in `../reference/limitations.md`. It
survives the size control, which is why it is still the recommendation.

Trap 1 was confirmed live in the same measurement: `BEGIN_DATE` puts 48,657 of 158,309
filings in October against roughly 9,000 for a typical month. Anything built on it would fire
on nearly every legitimate filer.
