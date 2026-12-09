# Risk explanation: first graded output

Split from `aip-logic-spec.md`.

## First graded output, DIGITAL TECHNOLOGIES LLC, 2026-08-17

**Passes all seven guardrail checks.** No null treated as evidence, no banned word, no headcount
claim, no worker or contact person named, all four beats present, "Put it simply" intact. Every
count it quotes was verified against the datasets: 17 filings, 9 states, 16 titles, 7
occupational groups, wage pair both 86555, address cluster 17, phone cluster 3, 9 other
employers on the point of contact. The POC sentence says "point of contact" and not "email",
which is the decision 015 test.

**THE FUNCTION HAS AN OBJECT QUERY TOOL AND IS USING IT.** The note names real job titles
(`ADJUNCT LECTURER`, `SAP SUPPLY CHAIN ANALYST`) and real worksite cities (Boston, Seattle,
San Jose, Irving, Plano) that are **not** passed as inputs and exist only on `LcaFiling`. All
of them check out against `lca_enriched`, so it is retrieving filings through the
`Employer` to `LcaFiling` link, not inventing them.

**This changes the answer to "can AIP look up the point of contact".** The tool is already
bound and already traverses to filings. Route 2 above, POC columns on `LcaFiling`, would be
reachable by the existing function with no new tool wiring. Route 1 is no longer the cheapest
route, only the cheapest schema change.

### Three accuracy defects, all the same root cause

`adjudicatedAll` is 1 and `conversionRatio` is 0.0, and they have **different numerators**.
`conversion_ratio` is `adjudicated_matched / positions_aligned` = 0 / 16. `adjudicated_all` is
1. The single adjudication is an **amended petition**: `approvals` 0, `denials` 0,
`amended_approval` 1. The model was given both numbers, was not told they are unrelated, and
built a causal chain between them.

| Defect | What it wrote | What is true |
|---|---|---|
| Invented causation | "Only 1 petition adjudicated ... **producing** a conversion ratio of 0.0" | The ratio is 0.0 because `adjudicated_matched` is 0. If `adjudicated_all` were the numerator it would be 0.0625 |
| Wrong in the most quotable line | "**only one of those ever moved forward** to the next step" | **None** did. Zero new-employment and zero change-of-employer approvals. The one adjudication is an amended petition, which modifies an existing approval and is not one of these 17 |
| Unsupported inference | "many other companies **doing the same thing**" | Nothing given to the model establishes what the other 16 employers at that address file. Guilt by association, stated as fact |

**Fixes, in order of value:**

1. **Bind `adjudicatedMatched`** and add: "adjudicatedAll and conversionRatio have different
   numerators and are not causally linked. conversionRatio is adjudicatedMatched divided by
   aligned certified positions. Never write that one produces the other."
2. Add: "An adjudicated petition is not necessarily an approval, and an amended petition
   modifies an existing approval rather than advancing a new certification. Do not describe
   any certification as having moved forward unless an approval count says so."
3. Add to the cluster guardrail: "You may state how many employers share an attribute. You may
   not characterise what those other employers do. You were given no data about them."

**The "Put it simply" line needs the tightest factual guard in the prompt, not the loosest.**
It is the sentence a supervisor quotes, and it is where the one clear error landed. Beat 4's
hedging discipline does not currently extend to it.

### The bigger problem: emphasis does not track rarity, and half of that is the pipeline's fault

The note reports 7 of the 8 rules in `scoreReasons` and gives them roughly inverse weight to how
rare they are. Firing counts from the census above:

| Rule, rarest first | Employers | How the note treated it |
|---|---|---|
| `burst_high` | **46** | **Omitted entirely.** 12 points, tied largest contributor |
| `wages_below_market` | 137 | One clause |
| `low_conversion_ratio` | 159 | Prominent, correctly |
| `wages_at_prevailing_floor` | 432 | **The longest passage in the note** |
| `phone_cluster` | 466 | Sentence |
| `shared_poc` | 760 | Prominent, correctly |
| `dispersed_worksites_with_cluster` | 910 | Prominent |
| `address_cluster` | **2,385** | Prominent |

**Two of the three rarest facts about this employer were not available to the model.**

1. **Burst.** 13 of 17 filings inside one 14-day window. `beh_burst_share` is not bound, and is
   not on `Employer`, `employer_objects` or `employer_scored`. It exists only on
   `employer_behavior`. Third instance of the ungrounded-rule-name defect, after `shared_poc`
   and the wage rules, and the only one needing a transform change rather than a binding.
2. **Wage level.** 17 of 17 filings at `PW_WAGE_LEVEL = I`, which puts this employer in the top
   **1.8 percent** of employers with 10 or more filings. No feature exists for it and nothing is
   passed. See `../progress/06-scoring.md`.

So the wage passage is not simply over-long. **It describes the ordinary half of the wage story
because the rare half was never computed.** Paying exactly the prevailing wage is unremarkable;
setting that wage at entry level on every filing including two senior-titled ones is not, and
the two only mean something together. The model had no way to say so.

**Prompt fixes:**

- "Rank what you report by how unusual it is, not by the order the fields appear. A rule firing
  on a few dozen employers statewide outweighs one firing on thousands."
- "Do not offer an innocent reading before you have stated the finding. The innocent explanation
  belongs only in the final beat." The note opens with "consistent with a staffing or consulting
  model", which defuses the finding before making it, then repeats it correctly as beat 4.
- Beat 3 asks the reader to check "USCIS case records against the specific job titles and
  worksites", which is not something an investigator can do quickly. Add: "the item to verify
  must be checkable in one step by a person with a phone and a browser."

**Pipeline fixes**, which no prompt edit can substitute for: put `beh_burst_share` and a
`pct_wage_level_1` feature on `Employer`.

### Style, not a guardrail failure

Six sentences, but semicolon-chained to roughly 90 words each. The spec asks for prose a
supervisor reads. Worth a length instruction on the analytical paragraph, not a rewrite.

## Running it

Trigger per-employer from Workshop to begin with. If it is ever batched, scope it to CRITICAL
and HIGH: 119 employers, the population anyone will actually read, versus 10,509.
