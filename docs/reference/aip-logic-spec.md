# AIP Logic risk explanation: build spec (Phase G)

**AIP Logic is authored in the browser.** There is no MCP tool for it, though it is inside AI
FDE's "functions editing (Logic, TypeScript, Python)" capability. Everything below the line is
written to be pasted whole into AI FDE, and is self-contained because AI FDE starts with
minimal context.

**Prerequisite, satisfied 2026-08-09:** `set-employer-risk-explanation`
(`ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856`) is merged to main and
modifies `Employer.risk_explanation` and nothing else.

Companion document: `workshop-build-spec.md`, the investigator application.

---

Continued in: `aip-logic-prompt.md` (prompt text, tests, live function), `aip-logic-locality-poc.md`,
`aip-logic-graded-output.md`. The Foundry AI FDE paste block is in `../archive/foundry/aip-fde-paste-block.md`.

# Build the risk explanation in AIP Logic

## What this system is

It cross-references four government datasets that nobody joins, and turns Texas H-1B sponsoring
employers into a prioritized investigator queue. DOL certifies labor condition applications by
attestation, so an entity can hold a certified LCA for a job that does not exist. USCIS
adjudicates one petition at a time and cannot see the petitioner's other 34, or the eight other
petitioners sharing its preparer and address.

10,509 employers, 158,309 certified filings, Texas only. **Tiers as of 2026-08-16: CRITICAL 41,
HIGH 97, MEDIUM 258, LOW 10,113.**

## What to build

An **AIP Logic function** that takes one `Employer` object, produces 4 to 6 sentences of prose,
and writes it to `risk_explanation` using the existing action `set-employer-risk-explanation`.

| Thing | Identifier |
|---|---|
| Ontology | `ri.ontology.main.ontology.51e8b567-0956-4f25-a783-f85fd277882a` |
| Employer object type | `ngciab20.employer`, API name `Employer` |
| Write-back action | `set-employer-risk-explanation` (`ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856`) |
| Target property | `risk_explanation` / `riskExplanation`, edit-only |

**Scoring stays out of the LLM entirely.** The model never computes, adjusts, or second-guesses
`riskScore` or `riskTier`. It explains an already-computed score. Reproducibility and
auditability are the reason, and the action is deliberately scoped so it cannot write a score
even if asked to.

`risk_explanation` is edit-only, so it lives in the ontology rather than the backing dataset and
a reviewer's correction survives the next dataset rebuild. That is why it was provisioned that
way.

## Pass these fields into the prompt

`employerName`, `employerCity`, `naicsSector`, `track`, `filingCount`, `riskScore`, `riskTier`,
**`scoreReasons`**, `inUscisHub`, `adjudicatedAll`, `conversionRatio`, `sosOutcome`,
`sosEvidenceUsable`, `formationDateReliable`, `entityStatus`, `rightToTransact`, `officerCount`,
`gatedAddressCluster`, `gatedPhoneCluster`, `gatedRepresentationCluster`, `componentSize`,
`componentReviewable`, **`gatedPocCluster`, `gatedPocEmailCluster`, `gatedPocPersonCluster`**,
plus the dispersion and wage fields added 2026-08-17: **`distinctSoc`, `distinctJobTitles`,
`distinctWorksiteStates`, `avgWageAnnual`, `avgPrevailingAnnual`, `componentZeroAdjudicated`**.

**All six of those were already mapped on `Employer` and simply were not being passed.** No
build, no proposal, no ontology change. Verified against the live object type 2026-08-17.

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
office-park corridors legitimately host dozens of unrelated employers. See the table above.

## Do NOT pass these, and know why

- **`ungatedMaxCluster`.** Pre-allowlist cluster size, meaningless without suppression context.
  One employer has 406 here against a gated value of 1. A model shown 406 will write about 406
  employers sharing an address. It exists on the object so a human can challenge the allowlist;
  it is not evidence.
- **`h1bDependent`, `willfulViolator`.** Self-attested descriptors, measured **anti-correlated**
  with the target pattern: always-dependent employers show 0.060 zero-adjudication against a
  0.094 large-track baseline. They carry zero points. A model reads "H-1B dependent: Yes" as
  incriminating. It is not.
- **`sharedRegisteredAgent`, `registeredAgentDegree`.** Context only, zero points since
  2026-08-09. 222 of the 311 employers they flag sit on a commercial registered-agent service.
