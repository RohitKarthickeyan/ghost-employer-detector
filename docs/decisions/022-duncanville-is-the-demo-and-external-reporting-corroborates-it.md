# 022. Duncanville is the demo case, and external reporting corroborates it

Date 2026-08-17. Asked to pick one employer to demo, verified against outside sources.

## Context

The docs already call the Duncanville cluster "the single most suspicious group in the dataset"
(decisions 015, 017, 018; `../progress/04-allowlist.md`). **What the docs did not record is that
this cluster matches a publicly reported H-1B lottery investigation.** That is a durable fact,
it changes how the demo should be framed, and it was one web search away the whole time.

## The external corroboration

Bloomberg's July 2024 investigation, "Thousands of US Work Visas Are Going to Middlemen Gaming
the System", named **Kandi Srinivasa Reddy** and **Cloud Big Data Technologies LLC**, which he
founded in 2013. Follow-on coverage reports a USCIS document identifying **13 related
companies**, thousands of lottery registrations across FY2020-FY2023, and 300-plus H-1B visas
obtained since 2020. USCIS said in August 2024 that it had opened fraud investigations. Reddy
denies wrongdoing and told Bloomberg he is only a registered agent for the companies.

- https://www.bloomberg.com/graphics/2024-staffing-firms-game-h1b-visa-lottery-system/
- https://www.business-standard.com/world-news/h-1b-visa-scam-explained-how-a-congress-leader-played-the-us-visa-lottery-124080200594_1.html
- https://www.visaverge.com/news/h-1b-scam-indian-american-kandi-srinivasa-reddys-role/

`CLOUD BIG DATA TECHNOLOGIES LLC` is in our data at `722 E WHEATLAND RD, DUNCANVILLE`, and
`SRINIVASA REDDY KANDI` is the `EMPLOYER_POC` on our filings. The identification is direct, not
inferred from name similarity.

**What our pipeline found independently, from DOL, USCIS and Texas SOS records only:**
**34 employers** across three street numbers on one road in Duncanville, **1,026 certified
LCAs**, one POC person on **10** of them. The public reporting says 13 companies.

**Corrected 2026-08-17: use 34 and 1,026, not 35 and 1,027.** The larger pair is a
`employer_city = DUNCANVILLE` count and it sweeps in `SC Military PLLC`, one filing on
N Cedar Ridge Drive, unrelated. The graph component is a third figure again, 32 and 996. All
four counts and which to quote where: `../reference/aip-logic-spec.md`.

## The demo pick: DIGITAL TECHNOLOGIES LLC

Rank 1 of 10,509, `risk_score` 73, CRITICAL. Chosen over the alternatives because it is the
system's own top output, so the demo is "here is the queue, here is number one," and because
every fact on the row is intrinsic rather than guilt-by-address.

| Fact | Value | Source |
|---|---|---|
| Certified LCAs / certified positions | 17 / 16 | `employer_base` |
| USCIS new-employment approvals FY24-25 | **0** (one amended petition, nothing else) | `clean_uscis` |
| `beh_burst_share` | **0.765**, 13 of 17 filings inside one 14-day window | `employer_behavior` |
| `pct_wage_at_floor` | **1.00**. Offered wage equals the prevailing wage on all 17, to the dollar | `lca_enriched`, verified row by row |
| `pct_below_market` | 0.706 against BLS median for the same SOC | `lca_enriched` |
| Distinct job titles / worksites / states | 16 / 16 / 9 | `employer_base` |
| Attorney or preparer | **none on any filing** | `employer_uscis` |
| State of formation | Wyoming, registered in TX as dba `DIGITECHNOL LLC` | `employer_sos` |
| Registered agent | `FUTURE PROPERTY GROUP HOLDINGS LLC`, at `611 ORIOLE BLVD APT 1101` | `employer_sos` |
| Officers | two, same surname as the POC president | `employer_sos` |

Occupations on those 17 filings include `ADJUNCT LECTURER` (SOC 25-1194) in Brooklyn,
`NETWORK ADMINISTRATOR` in San Jose, `SAP SUPPLY CHAIN ANALYST` in Solon OH, and
`SENIOR MAINFRAME ENGINEER` in Apex NC. A Duncanville LLC certified for 16 positions across
nine states and seven occupational groups, with 16 distinct job titles on 17 filings.

**Say "certified for 16 positions", never "a 16-person company".** `positions_full` is
`sum(positions_new_change)` on certified LCAs. It is a count of certifications, not of people,
and no dataset here records employment. The distinction is the entire premise of the project,
and it is exactly what the zero USCIS approvals call into question. Now a prompt guardrail in
`../reference/aip-logic-spec.md`.

### Facts in the data that no rule currently scores

Worth knowing for the demo narrative, and worth considering as features:

1. **Sequential Texas SOS file numbers.** `DIGITAL TECHNOLOGIES` is `0804940740`,
   `QUANTUM TECHNOLOGIES` is `0804940770`. Both Wyoming LLCs, both with a formation date of
   **2023-02-23**, same registered agent, same apartment.
2. **Near-consecutive FEINs across supposedly unrelated employers.** `35-2613385`,
   `35-2613403`, `35-2613510`, `35-2613563` are four different Wheatland Rd companies.
   Same shape in the `36-488...`, `37-186...` and `38-405...` blocks.
3. **Nebraska phone numbers.** Every Duncanville POC phone is `+1 308 ...`, in consecutive
   blocks (`308-675-77xx`, `308-737-20xx`). `3dtechnos.com` lists an office at
   `208 E 1ST ST, McCook, NE`, which is area code 308.
4. **One template website per LLC**, all auto-generated. `3dtechnos.com` carries the string
   "ETL tools area unit accustomed migrate", which is "are used to" run through an article
   spinner. `digitechnol.com` was indexed but returned 404 when fetched on 2026-08-17.

## Alternatives considered and rejected

Every CRITICAL scoring above or near DIGITAL TECHNOLOGIES was checked against public sources:

| Employer | Score | Verdict |
|---|---|---|
| `Spray Engineering Devices US Inc` | 72 | **False positive.** US arm of a 30-year-old Indian process-engineering firm, 100+ patents, 40 countries |
| `Vistra Retail Operations Company, LLC` | 71 | **False positive.** Vistra Corp subsidiary |
| `Beaconbold Inc.` | 71 | Ambiguous. Real website, 3 of 3 petitions approved FY2025. Not demo material |
| `Dell USA L.P.` / `DELL MARKETING L.P.` | 56 | **False positive.** Obviously |

`QUANTUM TECHNOLOGIES LLC` (61, same address) is the strongest runner-up and is the better pick
if a bigger volume reads better on screen: 30 LCAs for 29 positions, **30 distinct worksites in
19 states**, 86.7 percent out of state, `pct_wage_at_floor` 1.00 with mean wage and mean
prevailing wage identical at $78,487.37, and **zero new-employment approvals** in FY24-25.

## THE CLUSTER'S BIGGEST MONTH IS THE LAST FULL MONTH IN THE DATA

Measured 2026-08-17 on `lca_enriched`, filings by month for the Wheatland Rd employers:

| Month | Filings | Employers |
|---|---|---|
| 2024-10 through 2025-11 | 279 | |
| **2025-12** | **599** | **21** |
| 2026-01 | 0 | |
| 2026-02 | 1 | 1 |
| 2026-03 | 3 | 2 |

**599 certified LCAs in December 2025, 58 percent of the cluster's entire 1,026, in one month.**
Verified not to be a loading artifact: 599 rows, 599 distinct `CASE_NUMBER`, all from a single
source quarter. The window is 2025-12-09 to 2025-12-30, three weeks.

The shape inside that month is the part worth showing:

| Entities | Filings each | Wage at prevailing floor |
|---|---|---|
| **11** | **50 to 57** | 1.000 on ten of eleven, 0.965 on the other |
| 10 | exactly 1 | 1.000 |

Eleven entities each landing within seven filings of each other reads like a quota rather than
demand. The ten singletons are the near-dormant names, `4D`, `6G`, `CIVIC`, `DIGITAL TWINS`,
`METAVERSE`, `SANDBOX`, `FUTURE`, `TEXAS TECHNOLOGY GROUP`, and the two `AMERICAN TECHNOLOGY`
entities, each filing exactly one LCA in the same month.

**Employment start dates are one to two weeks after filing, not October 1, so this wave is not
cap-subject.** Whatever it is, it is not lottery preparation.

### Two things this forces the demo to say honestly

1. **DIGITAL TECHNOLOGIES LLC filed nothing in December 2025.** Its last filing is 2025-08-26.
   The queue's number one is not where the recent activity is. Pick the screen deliberately:
   the top of the queue and the most recent wave are different entities in the same network.
2. **The data ends 2026-03-25 and today is 2026-08-17, so there is a five-month blind spot.**
   The near-zero readings for February and March 2026 are real, but anything after March is
   simply absent. **Do not narrate the drop-off as the network winding down.** That is the
   decision 017 mistake in a new place: an absence past the edge of the window is not evidence.
   Refreshing FY2026 Q3 and Q4 from DOL would close it, and given that the last full month in
   the data is the largest on record, that refresh is the highest-value data work outstanding.

## DO NOT TELL THE LOTTERY STORY ON THE DIGITAL TECHNOLOGIES SCREEN

Measured 2026-08-17, `beh_pct_capfile`, the share of an employer's filings that are cap-subject
and therefore lottery-dependent:

| Employer | Filings | Cap-subject share |
|---|---|---|
| ROBOTICS TECHNOLOGIES LLC | 98 | 0.745 |
| QUANTUM TECHNOLOGIES LLC | 30 | 0.567 |
| 3D TECHNOLOGIES LLC | 28 | 0.536 |
| MACHINE LEARNING TECHNOLOGIES LLC | 31 | 0.516 |
| CLOUD BIG DATA TECHNOLOGIES LLC | 41 | 0.512 |
| ARTIFINT TECHNOLOGIES LLC | 69 | 0.507 |
| **DIGITAL TECHNOLOGIES LLC** | **17** | **0.059** |

**The demo employer is not a lottery player.** One of its 17 filings is cap-subject. The
publicly reported mechanism is multi-registration to game lottery odds, and DIGITAL
TECHNOLOGIES is doing something else: certifying positions at exactly the prevailing wage,
in a burst, across nine states, that produce no new-employment approvals.

So the two stories are adjacent, not the same, and the demo must keep them separate. The
correct framing is that the outside reporting corroborates **the network and the address**, not
this employer's individual conduct. If a screen showing lottery gaming is wanted, ROBOTICS
TECHNOLOGIES LLC at 0.745 is the honest one, and it scores 43 MEDIUM.

Related: `beh_lottery_ticket_pattern` is 0 on every employer in the cluster, including
CLOUD BIG DATA at 0.268 withdrawn and 3D at 0.250. **That is the rule working, not failing.**
It requires high withdrawal AND zero matched adjudications in conjunction, and both of those
employers do convert petitions (22 and 4). Withdrawal alone is unremarkable, which is exactly
what the transform comment says.

## Consequences

- **The demo claim must stay legally precise.** The public reporting is about **lottery
  multi-registration**, gaming the selection odds by entering one beneficiary through many
  related entities. That is not the same offense as selling sponsorship, and our own evidence
  (zero conversion, wage floor, dispersion) is adjacent to it rather than identical. Say
  "government records contradict each other and outside reporting reached the same address",
  not "this is the fraud we detected". See `../reference/limitations.md`.
- **Redact employer names in any public repo or demo recording**, per CLAUDE.md. The names here
  are fine because `docs/` is local and not version controlled.
- **`CLOUD BIG DATA TECHNOLOGIES LLC`, the entity actually named in the reporting, scores 25 and
  sits in LOW.** Its conversion ratio is 0.688 and 27 petitions were adjudicated, so it looks
  like a functioning company; the contradictions live in its satellites. This is a real and
  interesting property of the model, and it should be said out loud in the demo rather than
  hidden: the queue surfaces the shells, not the operating hub.
- Items 1 to 4 above are candidate features. Sequential SOS file numbers and near-consecutive
  FEINs are the two cheapest and are pure structured data we already hold.
