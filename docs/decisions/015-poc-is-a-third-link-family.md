# 015 - The employer point of contact is a third link family, and the person key carries the signal, not the email

Date: 2026-08-16.

## Context

`prep/narrow_lca.py` kept 57 of 98 LCA columns and discarded the entire `EMPLOYER_POC_*`
block. `09-data-enrichment.md` measured it as the highest-value discard and recommended
building it first, keying on **email**, on the reasoning that POC names are free text and
will carry misspellings (trap 13), so email is the safer key.

The block was extracted and uploaded on 2026-08-16 to test that recommendation.

## Decision

Three decisions, one of which reverses the enrichment doc.

**1. POC is loaded as a sidecar dataset, not by editing `narrow_lca.py`'s `KEEP`.**

Adding the columns to `raw_lca_fy*` requires re-uploading all three raw datasets and a full
rebuild, which re-measures component sizes, the allowlist, and the tier calibration. A demo
was scheduled. `raw_lca_poc` is keyed on `CASE_NUMBER` and joins 1:1 to `clean_lca`, so it
adds the data with zero effect on any existing dataset. Folding it into `KEEP` remains the
right end state.

**2. POC is a separate link family, not new slots in `employer_graph`.**

Same reason plus a real one: adding slots to `_attribute_slots()` changes every component
measurement in the pipeline. `employer_poc` is a standalone feature transform. When the POC
family is eventually merged into the graph, `FAMILY` gets a third value alongside `physical`
and `representation`, and it must NOT be folded into `representation`. Attorney, lawfirm and
preparer are one family because agreement between them is not corroboration. A POC agreeing
with an attorney **is** corroboration, because the relationships are independent.

**3. The person key is load-bearing. The email key alone would have found nothing.**

This reverses `09-data-enrichment.md`.

## Evidence

Measured against `raw_lca_poc` joined to `clean_lca`, 2026-08-16.

Texas-wide, the email key works: **665 POC emails are shared by more than one employer,
covering 1,788 employers.**

In the Duncanville cluster, the single most suspicious group in the dataset, it finds
**nothing**. All 35 employers carry their own POC email on their own domain, each a
truncation of the company name in an identical style: `h1b@digitechnol.com`,
`h1b@quantechno.com`, `h1b@machinele.com`, `h1b@roboticstechno.com`. Thirty-five entities,
thirty-five domains, every email slot degree 1.

The person key finds this in the same 35 employers:

| POC person | Employers | Filings | Distinct emails |
|---|---|---|---|
| SRINIVASA REDDY KANDI | **10** | 123 | **10** |
| KISHTA REDDY KANDI | 3 | 66 | 3 |
| SAI MOUNA REDDY KANDI | 3 | 31 | 3 |
| ROHITH REDDY MUSKU | 3 | 55 | 3 |
| ANKITH REDDY CHILUKURI | 3 | 61 | 3 |
| MANISH REDDY KANDI | 2 | 34 | 2 |

Twenty-two people for thirty-five companies. One person is the declared federal point of
contact for ten of them, under ten different email addresses, titled PRESIDENT on each.

`MANISH REDDY KANDI` is independently listed by the Texas Comptroller as an officer of
`DIGITAL TECHNOLOGIES LLC` (see `employer_sos`). DOL filings and the state registry name the
same people, which is the cross-agency corroboration the project exists to produce.

**The generalization:** an email address is cheap to vary per entity and a name is not,
because the name has to match the person who answers the phone. Where an operator is
deliberately compartmentalizing, the email key is the one that gets defeated. Trap 13 still
applies to the person key and misspellings will still split it, but splitting understates a
cluster, whereas the email key here understated it to zero.

## Consequences

- `employer_poc` emits **both** `poc_peer_count_email` and `poc_peer_count_person`, and any
  scoring rule built on this family must read the person count or it will miss the case the
  family was built for.
- **This family needs an allowlist before it can carry weight**, exactly like
  `representation`. The largest POC email covers **72 employers across 25 cities** and its
  value is the literal string `n/a`. `JUNK_COMPACT` already collapses that, and `_email_key`
  rejects it for lacking an `@`, so it is handled, but it is a warning about the shape.
  Below it sit real corporate immigration inboxes: Conduent 16 and 15, Christus Health 17,
  Jacobs 10, ExxonMobil 9, Shell 9. Those are legitimate and would need the same treatment
  `multitenancy_allowlist` gives law firms.
- **`employer_poc` is built but not consumed.** No scoring rule reads it. Wiring it into
  `employer_scored` requires the allowlist above first, or it repeats trap 11.
- The audit in `09-data-enrichment.md` listed 6 POC columns. **There are 14.** The extras are
  `ADDRESS2`, `CITY`, `STATE`, `POSTAL_CODE`, `COUNTRY`, `PROVINCE`, `PHONE_EXT`. Note that
  `EMPLOYER_POC_ADDRESS2` is 100 percent populated while the employer-side
  `EMPLOYER_ADDRESS2` that decision 008 waits on is 56.7 percent.
- Row counts: 160,541 pre-dedupe, **158,309 distinct cases**, matching `clean_lca` exactly
  and matching trap 8's stated figures. `09-data-enrichment.md` cites 163,128 TX certified
  rows; that figure disagrees with both trap 8 and this extraction and should be treated as
  the stale one.
