# Risk explanation: spec

`web/lib/explain.ts` generates it with Claude (`MODEL`, `PROMPT_VERSION`, `FIELDS`); the prompt
text is in `explanation-prompt.md` and is mirrored in code. Edit both and bump `PROMPT_VERSION`.

Continued in: `explanation-prompt.md` (prompt text, tests), `explanation-locality-poc.md`,
`explanation-graded-output.md`.

## What it does

Takes one employer row from `web/data/ghost.sqlite` and produces 4 to 6 sentences of prose plus
a "Put it simply" line. Above-LOW employers only. Cached per
`employer_id:data_version:prompt_version`; see `web/CONTEXT.md`.

**Scoring stays out of the LLM entirely.** The model never computes, adjusts, or second-guesses
`riskScore` or `riskTier`. It explains an already-computed score. Reproducibility and
auditability are the reason.

## Pass these fields into the prompt

The list is `FIELDS` in `web/lib/explain.ts` (sqlite `employer` columns, sent camelCased).
The notes below say why each non-obvious field is there.

**`avgWageAnnual` and `avgPrevailingAnnual` are the same defect as `shared_poc` was.**
`wages_at_prevailing_floor (+8)` and `wages_below_market (+8)` are already in `scoreReasons`
and the model had no figure behind either one, so it was being asked to narrate two wage rules
with no wage. On DIGITAL TECHNOLOGIES LLC the two averages are both exactly 86555, which is the
finding: the offered wage equals the prevailing wage on every filing. Pass the pair and let the
model observe they are equal. Do not pass a computed difference; the model should quote, not
arithmetic.

**Dispersion is only meaningful as a triple.** `distinctJobTitles` 16 against `filingCount` 17,
`distinctSoc` 7, `distinctWorksiteStates` 9. One of those alone says nothing; together they say
a 17-filing employer wrote a different job title almost every time, across seven occupational
groups and nine states. Instruct the model to read them together or it will pick one.

**`scoreReasons` is the highest-value input.** It already names every rule that fired and the
points it carried, so the model paraphrases a record instead of inferring from raw numbers.

**THE POC FIELDS ARE NOT OPTIONAL, and here is the failure if they are omitted.** `shared_poc
(+10)` now appears in `scoreReasons`. The prompt instructs the model to lead with specific
numbers and quote real figures. A model handed a rule name with no corresponding number will
supply one. Pass the three POC fields or remove `shared_poc` from the reasons string; do not
pass a rule the model cannot ground.

**Read the email and person degrees as a pair, and say which one fired.** They are not
redundant. In the Duncanville cluster every employer has `gatedPocEmailCluster = 1` while ten
of them share one contact person, so an explanation that says "shares a point of contact with
9 others" is right and one that says "shares a contact email" is wrong. Decision 015.

## Two guardrails added 2026-08-17

**CERTIFIED POSITIONS ARE NOT EMPLOYEES.** `filingCount` counts certified LCAs and the
positions behind them are certifications, not hires. Nothing in any of the four datasets records
employment. A model given "17 certified filings" will write "a 17-person company", and that
sentence quietly asserts the one thing the system exists to question. This bit the author of
decision 022 on the first pass, in prose, on the demo case.

**A LOCALITY OR CLUSTER COUNT IS NOT EVIDENCE ON ITS OWN.** Office towers, coworking floors and
office-park corridors legitimately host dozens of unrelated employers. Measured in `explanation-locality-poc.md`.

## Do NOT pass these, and know why

- **`ungatedMaxCluster`.** Pre-allowlist cluster size, meaningless without suppression context.
  One employer has 406 here against a gated value of 1. A model shown 406 will write about 406
  employers sharing an address. It is on the employer page so a human can challenge the allowlist;
  it is not evidence.
- **`h1bDependent`, `willfulViolator`.** Self-attested descriptors, measured **anti-correlated**
  with the target pattern: always-dependent employers show 0.060 zero-adjudication against a
  0.094 large-track baseline. They carry zero points. A model reads "H-1B dependent: Yes" as
  incriminating. It is not.
- **`sharedRegisteredAgent`, `registeredAgentDegree`.** Context only, zero points since
  2026-08-09. 222 of the 311 employers they flag sit on a commercial registered-agent service.
