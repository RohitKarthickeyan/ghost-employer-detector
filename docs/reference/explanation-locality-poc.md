# Risk explanation: locality rollup and POC lookup

Split from `explanation-spec.md`.

## The locality rollup: wanted, NOT built, and dangerous if built naively

Requested 2026-08-17: the note should be able to say that this employer sits among **34
employers holding 1,026 certified LCAs across three street numbers on one road in Duncanville**.
Nothing on the employer row can support that sentence today. `componentSize` is 32 and
`gatedAddressCluster` is 17; neither is 34, and the model must never be allowed to assemble a
figure it was not given.

**Reconcile the number before anyone quotes it.** Four different counts describe this cluster
and they are all defensible:

| Count | Definition | Value |
|---|---|---|
| City | `employer_city = DUNCANVILLE` | 35 employers, 1,027 LCAs |
| Street | house number and directional stripped from `employer_address` | **34 employers, 1,026 LCAs** |
| Graph component | `component_id = 3D TECHNOLOGIES` | 32 employers, 996 LCAs |
| One address | `gated_address_cluster` at 722 E Wheatland Rd | 17 employers |

The city figure is wrong for this purpose: it sweeps in `SC Military PLLC`, one filing on
N Cedar Ridge Drive, which has nothing to do with the cluster. **Use the street figure, 34 and
1,026.** Do not quote 35 and 1,027 anywhere.

### A raw locality count is a false-positive generator, and here is the measurement

Street-level rollup over all 10,509 employers, house number and directional prefix stripped,
streets with 15 or more employers:

| Street | City | Employers | LCAs | Distinct addresses | NAICS sectors | Share with no counsel |
|---|---|---|---|---|---|---|
| **WHEATLAND RD** | **DUNCANVILLE** | **34** | **1,026** | **4** | **1** | **1.000** |
| LEGACY DRIVE | Plano | 39 | 1,443 | 12 | 10 | 0.103 |
| NORTH CENTRAL EXPRESSWAY | Dallas | 23 | 1,058 | 10 | 7 | 0.087 |
| PRESTON RD | Dallas | 46 | 645 | 16 | 7 | 0.652 |
| WALNUT HILL LN | Irving | 29 | 713 | 8 | 3 | 0.414 |

Statewide baseline for "no attorney, no preparer, no law firm on any filing": **0.1189**.

**Legacy Drive Plano outranks Duncanville on both raw numbers and is an ordinary office
corridor.** Ship `locality_employers` and `locality_filings` on their own and the model writes
the identical incriminating sentence about Plano. Trap 11 in a new place, this time in the
narrative layer instead of the score.

What separates them is not size. It is **four street numbers, one NAICS sector, and not one of
1,026 filings naming an attorney or a preparer.** Any locality feature must emit the
discriminators alongside the counts:

```
locality_employers, locality_filings, locality_distinct_addresses,
locality_naics_sectors, locality_share_no_counsel
```

### Cost, if it is built

- **`componentFilings` is nearly free.** `employer_graph` already computes it (996 here) beside
  `component_size`. Carry it through `employer_scored`, `employer_objects` and the sqlite export.
  It answers a weaker version of the question with no new normalization risk.
- **The street key is a new transform and a new trap.** Stripping the house number is easy;
  the directional prefix is not. `E WHEATLAND RD` and `W WHEATLAND RD` are one road and split
  into 16 and 18 unless the directional is stripped too, and stripping it merges genuinely
  different roads elsewhere. The 4 distinct addresses above are really 3: one row is
  `559 W WHEATLAND RD` with a trailing space. **That is trap 13 live, in the key that would
  ground the sentence.** Normalize through the shared function, never a local regex, and
  census the key distribution before wiring it to anything. Decision 018 is the precedent.

Until it is built, the note must not mention the road. `componentSize` and
`gatedAddressCluster` are what the model has, and they are enough for beat 2.

## Point of contact: shown on the page, never named in the prose

The model gets POC counts (`gatedPocPersonCluster`, `gatedPocEmailCluster`) and never the name. It
says "shares its named point of contact with 9 other employers" and stops. The employer page shows
**who** (`employer_poc_name`, `employer_poc_job_title`), read straight from the record with no
model in between (decision 027). Same split as scoring: facts in the data, the model only
paraphrases. A person's name beside a risk score in generated prose is the output most easily
screenshotted out of context. Change the split only deliberately, in a decision file.

The POC is not a beneficiary: it is the employer's own named contact, self-reported on a public
federal form, so the hard constraint does not bar showing it. `poc_distinct_persons` can be 2, so
the page shows the most recent filing's contact (`pipeline/poc.py`, ordered sort, trap 6).
