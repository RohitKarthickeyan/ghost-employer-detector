# Workshop build: tasks and view requirements

Split from `workshop-build-spec.md`.

# Tasks

## Task 1: two ontology changes, one proposal

Do these together in one global branch so there is one approval.

**1a. Fix a wrong property description.** `Employer.conversionRatio` currently reads
"Adjudicated petitions per certified position. NULL means no petitions were adjudicated, which
is NOT a ratio of zero." The second half is right; **the first half is false**. 1,332 employers
are in the USCIS hub, so petitions exist, and still have a null ratio because there are no
aligned positions to divide by. Replace with:

> Adjudicated petitions per certified position. NULL means the ratio is undefined, because
> there are no aligned positions to divide by. That is not a ratio of zero and not an absence
> of petitions.

**1b. Add reviewer disposition, so the queue is a workflow and not a report.** Add two
**edit-only** properties to `Employer` (edit-only so a dataset rebuild cannot erase a human's
work):

- `review_disposition`, string. Allowed values: `unreviewed`, `in_review`, `referred`,
  `dismissed`, `needs_more_data`. Default `unreviewed`.
  **There is deliberately no "confirmed fraud" value.** A reviewer refers a case; they do not
  adjudicate it in this tool.
- `review_note`, long text.

Then add one Action type, `set-employer-disposition`, taking an Employer reference plus those
two fields and modifying only those two. **It must not be able to touch `riskScore` or
`riskTier`**, which are computed in the `employer_scored` transform and are the only auditable
place points are assigned.

Open a global branch proposal for review. Note that ontology object and action ids get
namespaced on creation (`employer` became `ngciab20.employer`), so reference the returned ids.

## Task 2: the Workshop module

One module, three tabs.

### Tab 1: Investigator Queue

The default landing view and the product's whole thesis: 10,509 employers reduced to a few
hundred, each arriving with its contradictions already assembled.

**Sort by `riskTier` FIRST, then `riskScore`.** A score-first sort is wrong here. An employer
can carry a score of 41 and still sit in LOW, because the queue gate holds any employer with no
intrinsic evidence at LOW whatever its relational score. Sorting on score alone puts a
deliberately excluded employer above a genuine MEDIUM. The properties `hasIntrinsicEvidence`
and `gatedOutNoIntrinsic` explain the demotion and are worth surfacing on the detail view.

- Object table over `Employer`, **default filtered to `riskTier` in CRITICAL, HIGH, MEDIUM**
  (395 rows), sorted by `riskScore` descending.
- Columns: `employerName`, `employerCity`, `riskTier`, `riskScore`, `track`, `filingCount`,
  `signalCount`, **`scoreReasons`**, `review_disposition`.
- `scoreReasons` must be readable in the row. Give it real width or wrap it. Do not truncate it
  to an ellipsis at 30 characters; it is the reason the row exists.
- Filters: `riskTier`, `track`, `naicsSector`, `employerCity`, `review_disposition`, and a
  numeric range on `riskScore`.
- Metric cards across the top: count by tier, and a count of `review_disposition = unreviewed`
  so the queue reads as work remaining.
- Row click opens Tab 2.
- **Do not default-sort or filter in a way that hides the small track.** Half of CRITICAL is
  small track and those employers have low filing counts by definition.

### Tab 2: Employer Detail

Selected employer from the queue. Sections:

1. **Identity as filed**, and beside it the registry's version: `legalEntityName`,
   `entityStatus`, `rightToTransact`, `stateOfFormation`, `registeredAgent`, `officerCount`.
   **Gate this whole section on `sosEvidenceUsable`.** When it is `0`, show "The Texas registry
   did not return usable evidence for this employer" instead of blank fields. Blank reads as
   absence and absence is exactly what must not be inferred.
2. **Why this score.** `riskScore`, `riskTier`, and `scoreReasons` rendered as a list, one rule
   per line, each with its points. Plus `riskExplanation`, which is the narrative written by
   AIP Logic and editable in place via `set-employer-risk-explanation`.
3. **USCIS.** `inUscisHub`, `adjudicatedAll`, `conversionRatio`. Null conversion ratio renders
   empty, never `0.00`.
4. **Network.** `gatedAddressCluster`, `gatedPhoneCluster`, `gatedRepresentationCluster`, each
   labelled "after multi-tenancy allowlist", with `ungatedMaxCluster` shown once beside them
   labelled "before allowlist". A large gap between them is suppression that already happened
   and a reviewer should be able to see and challenge it.
5. **The filings.** Table of linked `LcaFiling` via `lcaFilings`: `caseNumber`, `filingDate`,
   `jobTitle`, `socCode`, `pwWageLevel`, `wageFromAnnual`, `prevailingWageAnnual`,
   `worksiteCity`, `worksiteState`, `lawfirmName`, `preparerBusinessName`. Sort by
   `filingDate` descending. This is the evidence behind the score and an investigator will
   spend most of their time here.
6. **Disposition.** The `set-employer-disposition` action form.

### Tab 3: Component

The "score the component, not the company" idea. A single entity with four filings is
unremarkable; the same entity as one of nine sharing a preparer and a formation quarter is not.

**There is no `Component` object type.** `componentId` is a string property on `Employer`, so
build this as an `Employer` object set filtered to the selected `componentId`.

- Table of every employer in the component: `employerName`, `employerCity`, `riskTier`,
  `riskScore`, `filingCount`, `adjudicatedAll`, `firstFilingDate`.
- Header showing `componentSize`, `componentEdgeTypes` (which attribute types link the
  component), `componentLinkTypeCount`, and `componentZeroAdjudicated`.
- **Only reachable when `componentReviewable = 1`.** When `0`, show "This component is a
  multi-tenancy artifact and is not a workable group." Components above 25 employers are
  shared-facilitator artifacts, not rings.
- If you want a `Component` object type instead, that is a reasonable improvement, but it is
  a new object grouped on `componentId` and is a bigger change than it looks. Ask first.

## Task 3: cluster graph custom widget

**Workshop cannot draw a node-link graph, and this is the most persuasive artifact the system
produces.** Nine entities sharing a preparer and a formation quarter is far more legible as a
picture than as a table.

Build a Workshop **custom widget** using OSDK React and embed it in Tab 3.

- Nodes are employers in the selected component, sized by `filingCount`, coloured by
  `riskTier`.
- Edges come from shared attributes. `componentEdgeTypes` names which types are present.
- Clicking a node selects that employer and drives Tab 2.
- Keep it legible at the real sizes: components run 2 to 25 employers in the reviewable range.

**Use the gated cluster values, never `ungatedMaxCluster`.** A graph drawn on ungated values
shows a 406-employer hairball that is one law firm's client list, which is a false positive the
allowlist already removed. Reintroducing it in the visualization would undo the work.

## Task 4: verify before declaring done

Check these against the ontology, not against the spec:

1. `Employer` count is 10,509 and `LcaFiling` is 158,309.
2. Tier counts are 29 / 80 / 233 / 10,167.
2b. **DNV GL USA, Inc. reads LOW** despite a score of 41. If it appears in the queue, the sort
    or filter is on score rather than tier.
3. An employer with `sosEvidenceUsable = 0` shows the coverage-gap message, not blanks. Try
   **Propel Infotech Inc**.
4. An employer with null `conversionRatio` shows empty, not `0.00`.
5. An employer with `formationDateReliable = 0` does not present its date as a formation date.
   Try **DIGITAL TECHNOLOGIES LLC**.
6. A CRITICAL small-track employer with 1 filing appears in the default queue. Try
   **Spray Engineering Devices US Inc**, score 84.
7. No UI string anywhere accuses anyone.

## Two properties exist in the data but not yet on the object type

`employer_objects` now emits **`shared_officer`** and **`max_officer_degree`**, and the
`Employer` object type does not map them yet. **Add them in Task 1**, both integers, alongside
the other ontology changes:

- `shared_officer` (`sharedOfficer`): 1 when a natural person is an officer of 3 to 25 of these
  employers. This is common control and it is a **scored** signal worth 10 points on the small
  track.
- `max_officer_degree` (`maxOfficerDegree`): the largest number of employers any one of this
  employer's officers is an officer of.

**`sharedRegisteredAgent` and `registeredAgentDegree` are context only and carry zero points.**
They were scored until 2026-08-09 and were withdrawn: 222 of the 311 employers they flagged sit
on a commercial registered-agent service such as CT Corporation or Northwest Registered Agent.
Shared officer replaced them. In the UI, show the agent as a plain identity attribute in the
registry section and **never style it as a signal**. Do not build filters on it.
