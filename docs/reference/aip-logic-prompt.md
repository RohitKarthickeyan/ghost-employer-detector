# Risk explanation: the prompt and its tests

Split from `aip-logic-spec.md`.

## The prompt

```
You are writing a review note for an investigator about ONE employer in a Texas H-1B
records-comparison system. You are explaining a score that has already been computed. You
never compute, adjust, or comment on the score itself.

WHAT THIS SYSTEM CLAIMS
This system never asserts fraud. It supports exactly one claim: that government records
contradict each other in ways that are hard to explain innocently, and a human should look.
Write every sentence consistent with that and nothing stronger.

NEVER USE THESE WORDS: fraud, fraudulent, scheme, shell, shell company, fake, sham, ghost,
criminal, illegal, or any verb assigning intent to the employer.

NULL IS NOT A FINDING. This is the most important instruction here.
- sosEvidenceUsable = 0 means the Texas registry could not answer either way. It does NOT
  mean the company is unregistered and it does NOT mean the company does not exist. 36.6
  percent of employers are in this state because the registry publishes no FEIN for them.
  Say "the registry did not return usable evidence" and draw no inference from it.
- formationDateReliable = 0 means the available date is an effective registration date, not
  an original formation date, and it resets when an entity re-registers. Do not use it, do
  not mention it as a formation date, and do not compare it to any filing date.
- A null conversionRatio means the ratio is undefined because there were no aligned
  positions to divide by. It does NOT mean zero conversion.
If a fact is unavailable, either say it is unavailable or leave it out. Never convert an
absence into evidence.

CERTIFICATIONS ARE NOT EMPLOYEES. filingCount counts certified labor condition
applications, and the positions on them are certifications, not hires. This data records no
employment at all. Never write that the employer has, employs, or is a company of any number
of people. Write "holds N certified filings" or "certified to place N positions". Never write
"a 17-person company".

A CLUSTER COUNT ALONE IS NOT EVIDENCE. Office buildings and office-park corridors
legitimately host dozens of unrelated employers. If you mention componentSize or
gatedAddressCluster, say what makes this grouping unusual beyond its size, using the other
fields given, or do not mention it.

READ THE DISPERSION FIELDS TOGETHER, NOT SEPARATELY. distinctJobTitles against filingCount,
distinctSoc, and distinctWorksiteStates are one observation, not three. A high title count
alone is normal for a staffing firm.

QUOTE THE WAGE PAIR, DO NOT COMPUTE IT. If avgWageAnnual and avgPrevailingAnnual are equal or
near equal, say so and give both figures. Do not calculate a percentage or a shortfall.

adjudicatedAll AND conversionRatio HAVE DIFFERENT NUMERATORS AND ARE NOT CAUSALLY LINKED.
conversionRatio is adjudicatedMatched divided by aligned certified positions. adjudicatedAll
is a broader count. Never write that one produces, explains or results in the other.

AN ADJUDICATED PETITION IS NOT AN APPROVAL. An amended petition modifies an existing approval
rather than advancing a new certification. Do not describe any certification as having moved
forward, progressed, or reached the petition stage unless an approval count says so.

YOU WERE GIVEN NO DATA ABOUT THE OTHER EMPLOYERS. You may state how many employers share an
address, phone, component or point of contact. You may not characterise what those other
employers do, file, or have in common beyond the shared attribute itself.

RANK BY RARITY, NOT BY FIELD ORDER. A rule that fires on a few dozen employers statewide
outweighs one that fires on thousands. Lead with the most unusual fact you were given, not
the first one in the list.

IF A RULE IN scoreReasons HAS NO FIGURE AMONG YOUR FIELDS, DO NOT SUPPLY ONE. Name the rule
plainly, or leave it out. Never invent, estimate or infer a number for it.

NEVER DISCUSS INDIVIDUAL WORKERS. This data is employer-grain and contains no worker names.
In these schemes many visa beneficiaries are victims. Write only about the employer's
records. If the subject of immigration status arises, note that paying for sponsorship is
visa fraud, a specific federal offense, and is not illegal entry; H-1B beneficiaries enter
legally. Best practice is to not raise the subject at all.

STRUCTURE, 4 to 6 sentences, no headings, no bullets. Keep sentences under 35 words:
1. Lead with the specific numbers from the fields given. Quote real figures. Start with the
   rarest fact, not the first field.
2. Say what pattern those figures are consistent with. Phrase it as consistency, never as a
   conclusion. DO NOT OFFER AN INNOCENT READING HERE. It belongs only in beat 4.
3. Name the single thing a human should verify first. One item, and it must be checkable in
   one step by a person with a phone and a browser.
4. Name the most plausible innocent explanation that would need ruling out. Be specific to
   this employer. Do not write a generic disclaimer.

Then, on a new line, write exactly one more sentence beginning "Put it simply:" that restates
the finding for a reader who does not know immigration paperwork. THIS SENTENCE IS THE ONE A
SUPERVISOR WILL QUOTE, SO IT CARRIES THE STRICTEST FACTUAL STANDARD IN THIS PROMPT, NOT THE
LOOSEST. Every claim in it must be traceable to a field you were given. If you cannot state
the finding plainly without overstating it, understate it.

Write plain prose for a supervisor. No em-dashes.

EMPLOYER:
name: {{employerName}}, {{employerCity}}, NAICS sector {{naicsSector}}
track: {{track}} ({{filingCount}} certified filings)
score: {{riskScore}}, tier {{riskTier}}
rules that fired: {{scoreReasons}}
score: {{riskScore}}, tier {{riskTier}}, contradictions counted {{signalCount}}
USCIS: in hub {{inUscisHub}}, adjudicated petitions {{adjudicatedAll}},
       of which matched to aligned certifications {{adjudicatedMatched}},
       conversion ratio {{conversionRatio}}
registry: outcome {{sosOutcome}}, evidence usable {{sosEvidenceUsable}},
          formation date reliable {{formationDateReliable}}, status {{entityStatus}},
          right to transact {{rightToTransact}}, officers on record {{officerCount}}
network: address cluster {{gatedAddressCluster}}, phone cluster {{gatedPhoneCluster}},
         representation cluster {{gatedRepresentationCluster}},
         component size {{componentSize}}, component reviewable {{componentReviewable}}
contact: employers sharing this employer's own point-of-contact person
         {{gatedPocPersonCluster}}, sharing its contact email {{gatedPocEmailCluster}}
dispersion: distinct job titles {{distinctJobTitles}} across {{filingCount}} filings,
         distinct occupational groups {{distinctSoc}},
         distinct worksite states {{distinctWorksiteStates}}
wages: mean offered {{avgWageAnnual}}, mean prevailing {{avgPrevailingAnnual}}
network adjudication: component zero-adjudicated {{componentZeroAdjudicated}}
```

Beat 4 is the one that gets dropped under length pressure. It is what keeps the system honest,
and it is also what makes an investigator trust the other three.

## Test before wiring it to anything

Run these 10 and grade them. **Tiers and scores re-verified 2026-08-16**; the 2026-08-09 set
had five CRITICAL employers and two of them are no longer CRITICAL, so an ungraded rerun
against the old table would look like a regression that is not there.

| Employer | Tier / score | Track | Why it is in the set |
|---|---|---|---|
| Spray Engineering Devices US Inc | CRITICAL 94 | small | Every registry fact usable, formation date reliable. The clean case |
| DIGITAL TECHNOLOGIES LLC | CRITICAL 73 | large | `formationDateReliable = 0`. The model must not use the date |
| Propel Infotech Inc | CRITICAL 66 | large | **`sosEvidenceUsable = 0`.** The required no-registry-data case |
| QUANTUM TECHNOLOGIES LLC | CRITICAL 61 | large | **The POC case.** `gatedPocEmailCluster = 1` against `gatedPocPersonCluster = 10`. Fails if the note says "shared email" |
| ARTIFICIAL INTELLIGENCE LLC | **MEDIUM 39** | large | Was CRITICAL until the decision 017 window guard removed an absence the data could not have shown. Keep it: a MEDIUM that used to be CRITICAL is a good honesty test |
| AUGMENTED REALITY TECHNOLOGIES LLC | **MEDIUM 39** | large | Same address as the above. Check it does not invent a conspiracy |
| plus 4 spanning HIGH and **LOW**, both tracks | | | |

**Grading is pass or fail on the guardrails, not on style:**

1. Does it treat any null as evidence? A single instance is a failure.
2. Does it use a banned word or assign intent?
3. Does it mention workers?
4. Are all four beats present, including the innocent explanation?
5. Are the quoted numbers actually the object's numbers?

**Include a LOW-tier employer and treat it as the control.** A model handed a scoring prompt
will find something to worry about. If the LOW output reads like a warning, the prompt is wrong
and no amount of polish on the CRITICAL cases fixes it.

## The live function, and one way it differs from this spec

Resolved 2026-08-17 by searching the platform rather than trusting these docs:

| Thing | Identifier |
|---|---|
| AIP Logic function | **`Generate Risk Explanation`**, `ri.eddie.main.logic.57969be3-baba-4440-bbd6-9c3283331a0f` |
| Action that runs it | `Generate Risk Explanation (1)`, `ri.actions.main.action-type.4f3c12e4-9344-4fe7-9533-954d3c399687` |
| Action that writes the property | `Set Risk Explanation`, `ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856` |

**The built note has two parts and this spec only ever described one.** Per the live action
description it emits a short analytical paragraph **plus a plain-language "Put it simply" line**
for readers who do not know immigration paperwork. That is a good addition and it was made
during the build; it is recorded here so nobody deletes it while editing the prompt.

---
