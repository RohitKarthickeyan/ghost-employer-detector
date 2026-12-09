# Risk explanation: locality rollup and POC lookup

Split from `aip-logic-spec.md`.

## The locality rollup: wanted, NOT built, and dangerous if built naively

Requested 2026-08-17: the note should be able to say that this employer sits among **34
employers holding 1,026 certified LCAs across three street numbers on one road in Duncanville**.
Nothing on `Employer` can support that sentence today. `componentSize` is 32 and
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
  `component_size`. Carry it through `employer_scored` and `employer_objects`, add one property.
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

## Can AIP look up the point of contact? Not today, and here is exactly why

Asked 2026-08-17. **No.** AIP Logic's tools are `Apply actions`, `Call function`,
`Query objects` and `Calculator`, and `Query objects` reads **the Ontology, not datasets**.
There is no dataset-SQL tool in Logic; that is AIP Analyst, a different product. So the POC name
has to be in the ontology or Logic cannot see it.

It is not, in any of three places:

| Where the POC name could live | State |
|---|---|
| `raw_lca_poc` | Has the name, is a **dataset**, unreachable from Logic |
| `employer_poc` | Reachable in principle but holds **counts only**, no name column |
| `lca_filing_objects` / `LcaFiling` | **No POC columns at all.** Verified against the schema |
| `Employer` | `pocDistinctPersons`, `gatedPocPersonCluster`. Counts, no identity |

So the model can be told the number 10 and can never be told who, which is the correct current
behaviour but is an accident rather than a decision.

### Three routes, ascending cost

1. **Two properties on `Employer`.** `poc_person_name` and `poc_person_employer_count`, emitted
   by `employer_poc`, carried through `employer_scored` and `employer_objects`, one ontology
   proposal. No tool call needed, the model just receives a field. Cheapest and it answers the
   demo question directly. **Watch the tie-break:** `poc_distinct_persons` is 2 on
   DIGITAL TECHNOLOGIES LLC, so "the" POC is ambiguous and picking one needs an ordered window,
   never `F.first()`. Trap 6.
2. **POC columns on `LcaFiling`.** Filing grain is the honest grain, since the POC is a
   per-case field and can change between filings. `raw_lca_poc` is keyed on `CASE_NUMBER` so
   the join is exact and cheap. Logic can then search-around `Employer` to `LcaFiling` with the
   `Query objects` tool, and Workshop gets it for free.
3. **A `PointOfContact` object type at person grain, linked to `Employer`.** The clique becomes
   a navigable link instead of an integer, which is also what the cluster graph widget in
   `workshop-build-spec.md` needs. Most work, most payoff.

### The judgment call, which is not a technical one

**Recommendation: put the POC identity in the ontology, keep it out of the generated prose.**

The POC is not a beneficiary, so CLAUDE.md's hard constraint does not bar it: it is the
employer's own named contact, employer-grain, self-reported on a public federal form. The
investigative value is real and it is the single strongest link in the Duncanville case.

But a language model naming a private individual beside a risk score is a different liability
shape from naming a company, and it is the one output most easily screenshotted out of context.
CLAUDE.md already requires redacting employer names in any public repo or demo recording, and a
person's name is strictly more sensitive than that.

So: the AIP note says "shares its named point of contact with 9 other employers" and stops. The
Workshop panel shows **who**, read straight from the record with no model in between. Same
division the system already uses for scoring, where facts live in the ontology and the model
only paraphrases. If that split is ever changed, it should be changed deliberately and in a
decision file, not by adding a field to a prompt.
