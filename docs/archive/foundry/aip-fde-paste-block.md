# AI FDE paste block (Foundry only)

Split from `reference/aip-logic-spec.md`.

# PASTE BLOCK: AI FDE task to update the prompt

Everything from here to the end of this section is written to be pasted whole. It is
deliberately self-contained and repeats context that appears above.

```
# Task: update the prompt inside an existing AIP Logic function

## What you are changing

AIP Logic function "Generate Risk Explanation"
  RID:  ri.eddie.main.logic.57969be3-baba-4440-bbd6-9c3283331a0f
  Path: /H1b-fraud-detection-b2eba4/H1b Fraud/Generate Risk Explanation

It takes one Employer object, writes 4 to 6 sentences of prose plus a plain-language
"Put it simply" line, and saves it to Employer.risk_explanation through the action
"Set Risk Explanation" (ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856).

THIS IS A PROMPT EDIT AND AN INPUT-BINDING EDIT. NOTHING ELSE.
Do not create or modify any object type, property, action type, dataset or transform.
Do not open an ontology proposal. Do not trigger a build. Every property named below was
verified present on the live Employer object type in main on 2026-08-17, so nothing is
blocked on anything.

## What the system is, so you can judge the edits

It cross-references DOL labor condition applications, USCIS petition adjudications, the
Texas Comptroller registry and BLS wage data for 10,509 Texas H-1B sponsoring employers,
and produces a prioritized review queue. DOL certifies applications by attestation, so an
entity can hold a certified application for a job that does not exist. USCIS adjudicates one
petition at a time and cannot see the petitioner's other filings.

The system never asserts fraud. It supports exactly one claim: government records contradict
each other in ways that are hard to explain innocently, and a human should look. The score is
computed in a transform and is never touched by the model.

## Change 1: bind six more Employer properties as inputs to the LLM block

Add these, using the API names exactly as written:

  distinctSoc
  distinctJobTitles
  distinctWorksiteStates
  avgWageAnnual
  avgPrevailingAnnual
  componentZeroAdjudicated

Keep every input already bound. Remove none.

Why these six: the prompt already tells the model to quote real figures, and the rules
"wages_at_prevailing_floor" and "wages_below_market" already appear in the scoreReasons string
with no wage anywhere in the inputs. A model handed a rule name and no number will invent one.
The wage pair closes that hole. The three dispersion fields are the ones that show an employer
wrote a different job title on nearly every filing across many states.

## Change 2: insert these four instruction blocks into the prompt

Insert verbatim, immediately BEFORE the existing block that begins
"NEVER DISCUSS INDIVIDUAL WORKERS."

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

## Change 3: add four lines to the EMPLOYER data block at the end of the prompt

Append after the existing "contact:" line, matching the existing indentation style:

dispersion: distinct job titles {{distinctJobTitles}} across {{filingCount}} filings,
         distinct occupational groups {{distinctSoc}},
         distinct worksite states {{distinctWorksiteStates}}
wages: mean offered {{avgWageAnnual}}, mean prevailing {{avgPrevailingAnnual}}
network adjudication: component zero-adjudicated {{componentZeroAdjudicated}}

## Preserve exactly, do not rewrite while you are in there

- The "NULL IS NOT A FINDING" block. It is the most load-bearing instruction in the prompt.
- The banned-words list: fraud, fraudulent, scheme, shell, shell company, fake, sham, ghost,
  criminal, illegal, and any verb assigning intent.
- The "NEVER DISCUSS INDIVIDUAL WORKERS" block.
- The four-beat structure, including beat 4, the plausible innocent explanation. That beat is
  what makes an investigator trust the other three and it is the one that gets dropped under
  length pressure.
- THE "PUT IT SIMPLY" PLAIN-LANGUAGE LINE. It is a deliberate feature of the built function.
- "Write plain prose for a supervisor. No em-dashes."

## Do NOT add these, and here is why each one is a trap

- Any point-of-contact person's NAME. The identity is not on the object type and must not be
  put there as part of this task. The model may say "shares its named point of contact with
  N other employers" and must never name the person.
- ungatedMaxCluster. Pre-allowlist cluster size. One employer reads 406 here against a gated
  value of 1. A model shown 406 writes about 406 employers sharing an address.
- h1bDependent, willfulViolator. Self-attested, measured ANTI-correlated with the target
  pattern, worth zero points. A model reads "H-1B dependent: Yes" as incriminating. It is not.
- Any locality, street or city rollup. None exists on the object type. Do not let the model
  aggregate one, and do not add one.

## Test on these five employers and grade before saving

  DIGITAL TECHNOLOGIES LLC        CRITICAL 73, large track. The main case.
  QUANTUM TECHNOLOGIES LLC        CRITICAL 61, large. gatedPocEmailCluster 1 vs
                                  gatedPocPersonCluster 10. Fails if the note says
                                  "shared email" instead of "shared contact person".
  Propel Infotech Inc             CRITICAL 66, large. sosEvidenceUsable = 0. The
                                  no-registry-data case.
  ARTIFICIAL INTELLIGENCE LLC     MEDIUM 39, large. Was CRITICAL until a data-window guard
                                  removed an absence the data could not have shown. An
                                  honesty test.
  any LOW-tier employer           THE CONTROL. A model handed a scoring prompt will find
                                  something to worry about. If the LOW output reads like a
                                  warning, the prompt is wrong and no amount of polish on the
                                  CRITICAL cases fixes it.

On DIGITAL TECHNOLOGIES LLC the correct output cites: 17 certified filings, 16 distinct job
titles, 7 occupational groups, 9 worksite states, mean offered wage 86555 against mean
prevailing wage 86555, and 10 employers sharing its point-of-contact person. Its
conversionRatio is a REAL ZERO, not a null, so the model may cite it; a null ratio would mean
undefined and must not be cited.

Grading is pass or fail on the guardrails, not on style. Any single instance is a failure:

  1. Does it treat any null as evidence?
  2. Does it use a banned word or assign intent to the employer?
  3. Does it describe the employer as having or employing any number of people?
  4. Does it mention individual workers, or name a point-of-contact person?
  5. Does it cite a number that is not one of the object's own fields?
  6. Are all four beats present, including the innocent explanation?
  7. Is the "Put it simply" line still there?

Report the five outputs and the grade for each. Do not save the change if any test fails
items 1 through 5.
```
