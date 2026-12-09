# Workshop build spec, written to be pasted into AI FDE

Everything below the line is the prompt. It is self-contained on purpose: AI FDE starts with
minimal context, so nothing here assumes knowledge of this repo.

Paste it whole. If you want to split it, the natural break is after Task 1, since Task 1 is an
ontology change needing a proposal approval and Tasks 2 onward do not.

---

# Build the Ghost Employer investigator application in Workshop

## What this system is

It cross-references four government datasets that nobody joins, and turns Texas H-1B sponsoring
employers into a prioritized investigator queue. DOL certifies labor condition applications by
attestation, so an entity can hold a certified LCA for a job that does not exist. USCIS
adjudicates one petition at a time and cannot see the petitioner's other 34, or the eight other
petitioners sharing its preparer and address. The gap this fills is the absence of a
cross-case, cross-agency view.

10,509 employers, 158,309 certified filings, Texas only.

**The system never asserts fraud. This is not a disclaimer, it is a design constraint that
governs every label you write.** The only claim it supports is that government records
contradict each other in ways that are hard to explain innocently, and a human should look.
`riskTier` is a **review priority**, never a finding. Do not write UI copy containing the words
fraud, fraudulent, scheme, shell, fake, sham, ghost, criminal, or illegal. Do not add a column,
badge, or header that reads as an accusation.

Two more hard constraints:

- **No individual worker analysis anywhere.** The data is employer-grain and contains zero
  beneficiary names. In these schemes many beneficiaries are victims. Job title, SOC code and
  wage are attributes of a certified position, not of a person. Do not build any view, filter,
  or aggregation that is about workers.
- **Redact employer names in any public demo recording or public repo.** Names in the live app
  are fine.

## Where everything already is

Foundry host `rk.usw-16.palantirfoundry.com`, project `/H1b-fraud-detection-b2eba4/H1b Fraud`
(`ri.compass.main.folder.eb9d8876-6bea-4ca6-bf03-6c68ae43450e`).

Ontology `ri.ontology.main.ontology.51e8b567-0956-4f25-a783-f85fd277882a`.

| Entity | ID / API name | RID |
|---|---|---|
| Employer object | `ngciab20.employer` / `Employer` | `ri.ontology.main.object-type.0e0e3915-51ae-40b0-975b-3da61b55ebfb` |
| LCA Filing object | `ngciab20.lca-filing` / `LcaFiling` | `ri.ontology.main.object-type.e565deeb-3010-4693-91b0-5ec94a5d3f52` |
| Employer to filing link | `ngciab20.employer-to-lca-filing-link` | `ri.ontology.main.relation.69cc1bf3-feec-48b5-952a-86913c81bd60` |
| Set Risk Explanation action | `set-employer-risk-explanation` | `ri.actions.main.action-type.dc5760c8-db10-48bd-bd56-d85b22441856` |

Link traversals: from an Employer, `lcaFilings`; from a filing, `employer`. `Employer` PK is
`employerId`; `LcaFiling` PK is `caseNumber` with foreign key `employerId`.

Backing datasets, if you need to check a number against source:

| Dataset | RID |
|---|---|
| `employer_objects` | `ri.foundry.main.dataset.e79a3a3e-6f78-4cdc-94e9-9e3b767c2809` |
| `lca_filing_objects` | `ri.foundry.main.dataset.a67f0dce-07c5-4fcf-adeb-d6ca52529585` |
| `employer_scored` | `ri.foundry.main.dataset.f8962826-f8cf-427a-9422-5695c4e33fbe` |
| `multitenancy_allowlist` | `ri.foundry.main.dataset.c6327a03-c579-4a77-a154-899e4a65de34` |
| `qa_checks` (52 rows, all PASS) | `ri.foundry.main.dataset.581f79e5-9ca0-4a50-90b3-3447cbb76971` |

Transforms live in a separate repo, `ri.stemma.main.repository.3d1af080-0823-4025-9a7a-0bec59ad15bb`.
**Do not modify the transforms.** The scoring logic is deliberately in one auditable place and
is not a UI concern.

## The data you will be displaying

### Tier distribution, verified from the ontology

| Tier | Employers | of which small track |
|---|---|---|
| CRITICAL | 29 | 13 |
| HIGH | 80 | 50 |
| MEDIUM | 233 | 140 |
| LOW | 10,167 | 8,328 |

**342 employers above LOW**, every one carrying at least one intrinsic contradiction. That is the queue. Thresholds are CRITICAL 55+, HIGH 45+,
MEDIUM 35+, calibrated to the built distribution rather than chosen. Verify against the
ontology before trusting these numbers; they moved twice on 2026-08-09.

### The dual track

`track` is `large` (10+ certified filings) or `small`. Large employers score on statistical
pattern; small employers score on entity identity and network position. **The split exists
because statistical rules with minimum-count gates are structurally blind to small entities,
which is where the problem concentrates.** Half of CRITICAL is small track, and that is the
system working. Never build a view that filters small employers out by default.

### `scoreReasons` is the most important property in the app

It is a semicolon-separated list of every rule that fired and the points it carried:

```
filed_before_registration (+40); address_cluster (+12); component_zero_adjudicated (+12)
```

This is what makes a score auditable instead of a number to be trusted. **It must be visible in
the queue row itself, not hidden behind a click.** An investigator should be able to dismiss a
case without opening it.

### Fields that are dangerous to display naively

You must handle these correctly or the app will manufacture findings out of missing data. This
is the single most important section here.

| Property | The trap |
|---|---|
| `sosEvidenceUsable` | `0` means the Texas registry **could not answer either way**, which is 36.6 percent of employers, mostly because the registry publishes no FEIN for them. It does **not** mean the company is unregistered or does not exist. Never render a blank registry section as "not found" |
| `formationDateReliable` | `0` means the date is an **effective registration date**, not an original formation date, and it resets on re-registration. When `0`, either hide `formationDate` or label it explicitly as effective registration. Do not let a user compare it to a filing date |
| `conversionRatio` | Nullable **on purpose**. Null means the ratio is undefined because there were no aligned positions to divide by. It is not zero. 4,760 employers are null and 169 are genuinely 0. **Render null as an empty cell, never as 0.00** |
| `componentReviewable` | `0` means the component is a multi-tenancy artifact, not a workable group. Do not offer component navigation when this is `0` |
| `ungatedMaxCluster` | The raw cluster size **before** the multi-tenancy allowlist. One employer has 406 here and a gated cluster of 1. Show it only beside the gated values and labelled as pre-allowlist. Never sort or filter on it |
| `h1bDependent`, `willfulViolator` | Self-attested descriptors measured **anti-correlated** with the target pattern. They carry zero points. Show them neutrally; never style them as warnings |

### Property reference

**Employer** — identity: `employerId`, `employerName`, `employerAddress`, `employerCity`,
`employerState`, `employerZip`, `naicsSector`, `naicsCode`.
Queue: `riskScore`, `riskTier`, `scoreReasons`, `signalCount`, `track`.
Volume: `filingCount`, `distinctCases`, `firstFilingDate`, `lastFilingDate`, `distinctSoc`,
`distinctJobTitles`, `distinctWorksiteStates`, `avgWageAnnual`, `avgPrevailingAnnual`.
USCIS: `inUscisHub`, `adjudicatedAll`, `conversionRatio`.
Registry: `sosOutcome`, `sosEvidenceUsable`, `formationDateReliable`, `legalEntityName`,
`entityStatus`, `rightToTransact`, `stateOfFormation`, `formationDate`, `registeredAgent`,
`officerCount`, `sosFileNumber`.
Network: `componentId`, `componentSize`, `componentReviewable`, `componentZeroAdjudicated`,
`componentEdgeTypes`, `componentLinkTypeCount`, `peerCountAny`, `gatedAddressCluster`,
`gatedPhoneCluster`, `gatedRepresentationCluster`, `ungatedMaxCluster`,
`sharedOfficer`, `maxOfficerDegree` (add in Task 1), `sharedRegisteredAgent`,
`registeredAgentDegree` (context only, zero points).
Narrative: `riskExplanation` (edit-only, written by the action above).

**LcaFiling** — `caseNumber`, `employerId`, `caseStatus`, `visaClass`, `filingDate`,
`decidedDate`, `employmentStartDate`, `fy`, `jobTitle`, `socCode`, `socBase`, `socTitle`,
`pwWageLevel`, `wageFromAnnual`, `prevailingWageAnnual`, `knownWageUnit`, `wageUnitOfPay`,
`positionsTotal`, `nNewEmployment`, `nChangeEmployer`, `fullTimePosition`, `worksiteCity`,
`worksiteState`, `nWorksiteLocations`, `nWorksiteWorkers`, `secondaryEntity`,
`secondaryEntityName`, `attorneyEmail`, `lawfirmName`, `preparerEmail`,
`preparerBusinessName`, `h1bDependent`, `willfulViolator`, `sourceFileFy`,
`sourceFileQuarter`.

**Use `filingDate` for anything time-based.** It is the DOL received date. Do **not** use
`employmentStartDate`: it is October 1 by statute for cap-subject petitions, and 48,657 of the
158,309 filings land in a single October if you chart on it.

---


Continued: `workshop-build-tasks.md` (view requirements per tab, widget, verification).
