# Ontology (Phase F)

> **RECONCILED AGAINST THE LIVE ONTOLOGY 2026-08-16.** Most of this file below was written on
> 2026-08-08 and several of its claims had gone stale without anyone noticing, including two
> in its own "Not done" section. Read this block before anything under it.
>
> **What is actually true now, from `view_foundry_object_type`:**
>
> - **`Employer` carries 56 properties, not the 52 stated below.** A proposal opened
>   2026-08-16 takes it to **62** by adding the six point-of-contact properties.
> - **Three action types exist.** The "No Action types" claim below is wrong:
>   `set-employer-risk-explanation`, `generate-employer-risk-explanation` and
>   `set-employer-disposition` are all live.
> - **The `conversionRatio` description defect below is FIXED.** The shipped description is now
>   the corrected text this file recommends. Do not "fix" it again.
> - **Phase G is BUILT AND RUNNING**, confirmed by the user 2026-08-16. The "explicitly
>   deferred, do not start" instruction at the bottom of this file is obsolete.
> - **Three entities exist that this file never mentions:** an `Edge` object type
>   (`ri.ontology.main.object-type.16d849b1-d43c-477e-8ed8-74cdaaa5c162`) with
>   `employer-edge-source` and `employer-edge-target` links to `Employer`, plus the
>   `review_disposition` and `review_note` edit-only properties.
> - **Current tiers are 41 / 97 / 258 / 10,113**, not the 32 / 88 / 272 / 10,117 below.
>
> **Open proposal, needs UI approval:**
> `ri.branch..proposal.c1459639-3817-42fb-b09d-a17602c293f3` on branch
> `ri.branch..branch.8bb8dfc0-f9f2-4ccd-a38d-b25cb6189579`.
>
> **The method lesson.** Every one of these drifted because the file was written from what a
> session did rather than from what the ontology holds, and nothing re-reads it. The ontology
> is the only source of truth about the ontology; this file is a narrative and ages badly.

**Status: MERGED TO MAIN 2026-08-08.** Proposal
`ri.branch..proposal.94372710-8c62-46de-bc37-6901364172a6` is **DEPLOYED**. Backing datasets
built and verified at commit `b8641ab`; scores rebuilt at `eb553e5`.

Ontology version moved `00000027-36bb-e0f3-473b-e706013798ea` to
`00000027-36c6-8bfc-1ed0-5ed333c75673`. 2 object types CREATED, 1 link type CREATED, 0 action
types.

| Entity | RID |
|---|---|
| `Employer` (`ngciab20.employer`) | `ri.ontology.main.object-type.0e0e3915-51ae-40b0-975b-3da61b55ebfb` |
| `LcaFiling` (`ngciab20.lca-filing`) | `ri.ontology.main.object-type.e565deeb-3010-4693-91b0-5ec94a5d3f52` |
| `employerLcaFiling` link | `ri.ontology.main.relation.69cc1bf3-feec-48b5-952a-86913c81bd60` |
| Global branch (now merged) | `ri.branch..branch.fae3cb10-0357-4fc2-9877-7d391d4e06be` |

**Verified in the main ontology, not just from the proposal status.** `view_foundry_object_type`
on `ngciab20.employer` returns all 52 properties, the datasource mapped to `employer_objects`,
`risk_explanation` correctly typed `editOnly`, and the link associated with `lcaFilings` and
`employer` traversals.

**The merge could not be done from a session.** `create_global_proposal` opens it and approval
is a UI action. The only other proposal tool is `close_global_proposal`, which **closes without
merging and cannot be undone** - it is the wrong tool and must never be used to "finish" this.

### Objects are indexed and queryable, confirmed 2026-08-08

| Aggregation | Result |
|---|---|
| `Employer` count | **10,509** |
| `Employer` grouped by `riskTier` | CRITICAL 32, HIGH 88, MEDIUM 272, LOW 10,117 |
| `LcaFiling` count | **158,309** |

Every figure matches the backing datasets exactly, so the object layer and the dataset layer
agree and either can be quoted.

**Immediately after the merge, the same aggregations returned 409 Conflict.** A newly merged
object type has to be indexed into the object store first; the definition existing is not the
same as the objects being searchable. It cleared on its own within minutes. **Do not read that
409 as a broken mapping**, and do not go re-creating object types over it. Wait, then re-check
with a plain `count`.

**A cold start needs the branch RID or this work is invisible.** It is in
`../reference/project-map.md` and repeated here:
`ri.branch..branch.fae3cb10-0357-4fc2-9877-7d391d4e06be`

---

## The `globalBranchRid` trap, confirmed live

`PLAN.md` warned that ontology object creation needs a `globalBranchRid` and that the default
is an ontology branch, not a global branch. Confirmed exactly:

| | |
|---|---|
| Ontology `defaultBranchRid` | `ri.ontology.main.branch.2566631c-...` |
| What the MCP tools require | `ri.branch..branch.{UUID}` (note the **empty middle segment**) |

The two are not interchangeable and the ontology's own default **will not work**. A global
branch was created with `create_global_branch`.

**Consequence a future session must know: object types created on a global branch are not
visible in the main ontology.** Workshop reads the main ontology by default, so Phase H needs
either a merged global proposal or a Workshop app pinned to the branch.

## The IDs are namespaced on creation, and the ones you asked for are not the ones you get

Every create returned a different id than the one requested:

| Requested | Actual |
|---|---|
| `employer` | **`ngciab20.employer`** |
| `lca-filing` | **`ngciab20.lca-filing`** |
| `employer-to-lca-filing-link` | **`ngciab20.employer-to-lca-filing-link`** |

The link type had to reference the namespaced object ids, not the requested ones. Link relation
RID: `ri.ontology.main.relation.69cc1bf3-feec-48b5-952a-86913c81bd60`.

---

## What was created

### `Employer`, PK `employer_id`, title `employer_name`

52 properties from `employer_objects`, 51 column-mapped plus one **edit-only**:
`risk_explanation`, which is where Phase G's AIP Logic paragraph is written back and where a
reviewer edits it. Edit-only means it lives in the ontology and not in the dataset, so a
rebuild cannot silently erase a human's edit.

`employer_id` is `employer_name_key` unchanged, carried as its own column so the ontology
primary key is a contract that survives an internal rename.

### `LcaFiling`, PK `case_number`, title `job_title`

35 properties from `lca_filing_objects`. **This is the only place the grain is not employer**,
and that is the point: an investigator looking at a scored employer needs to read the
individual certified applications behind the score.

### `employerLcaFiling`, ONE_TO_MANY

Left `ngciab20.employer.employer_id`, right `ngciab20.lca-filing.employer_id`.

---

## Verified after build

| | Measured |
|---|---|
| `employer_objects` rows / distinct `employer_id` | 10,509 / 10,509 |
| null `employer_name` | 0 |
| null `risk_tier` | 0 |
| `lca_filing_objects` rows / distinct `case_number` | 158,309 / 158,309 |
| distinct `employer_id` in filings | 10,509 |
| **filings with no employer** | **0** |

Zero orphan filings means the link resolves for every filing, so no LCA can appear in the
ontology detached from the employer that filed it.

---

## The bug this phase found in Phase D

A verification query on `employer_objects` returned `null_conversion = 0`, which contradicted
the docstring I had just written claiming the null was preserved. Chasing that contradiction
found **1,332 employers being scored as having the worst possible conversion ratio when the
ratio is undefined**. Full account in `../decisions/011-null-conversion-ratio-scored-as-worst.md`
and trap 14.

Worth recording as a method, not just an incident: **the bug was found by a claim in a
docstring disagreeing with a number, and all 52 QA rows were green throughout.** QA asserts
nulls, domains, grain and counts. None of it can see a rule awarding points for the wrong
reason.

---

## FIXED 2026-08-16. Known defect in the shipped ontology: one property description was wrong

**This section is history. The live description is now the corrected text at the bottom of
it.** Verified by reading the object type, not by finding a commit that claims to have done it.
Kept because the reasoning is worth preserving and because a future session that finds only the
old wording somewhere else should know which version is right.

`Employer.conversionRatio` carries the description **"NULL means no petitions were adjudicated,
which is NOT a ratio of zero."** The second half is right and the first half is **wrong**. It
was written before decision 011, and the measurement there contradicts it: **1,332 employers
are in the USCIS hub, so petitions exist, and still have a null ratio** because there are no
aligned positions to divide by. Null means the ratio is *undefined*, not that no petitions were
adjudicated.

**Not fixed in this session, deliberately.** Editing a property description needs a new global
branch and a second proposal-and-approval cycle, and the description already carries the load-
bearing half (null is not zero). **Fold it into the next ontology change**, which will be the
Phase G write-back Action type, since that needs a branch anyway.

Correct text to use: *"Adjudicated petitions per certified position. NULL means the ratio is
undefined, because there are no aligned positions to divide by. That is not a ratio of zero and
not an absence of petitions."*

## Not done, as of 2026-08-08. Two of these are now DONE; see the block at the top

- ~~**No Action types.**~~ **DONE.** Three exist: `set-employer-risk-explanation`,
  `generate-employer-risk-explanation`, `set-employer-disposition`.
- **No SDK version generated.** Still true. `create_or_update_ontology_sdk_version` was never
  run. Needed only for an OSDK app or a custom Workshop widget.
- **Stretch objects not built:** ~~`Officer`, `Preparer`, `Component`.~~ Partly overtaken: an
  `Edge` object type now exists with source and target links to `Employer`. `Officer`,
  `Preparer` and `Component` are still unbuilt. `component_id` is carried as a property on
  `Employer`, so a `Component` object is a later grouping rather than new computation.

---

## Next, corrected 2026-08-16

1. **Approve the open proposal** `ri.branch..proposal.c1459639-3817-42fb-b09d-a17602c293f3`,
   which adds the six POC properties. UI action; no MCP tool can merge it. Expect a 409 on
   object aggregations for a few minutes afterwards while indexing runs, exactly as happened
   on 2026-08-08. That is not a broken mapping.
2. **Add the POC fields to the AIP Logic prompt**, or remove `shared_poc` from
   `score_reasons`. Phase G is live and currently sees that rule name with no number behind it
   under a prompt instructing it to quote real figures. `../reference/aip-logic-spec.md`
   carries the exact block to paste. Browser-only.
3. **Re-read this file against the live ontology before trusting it.** Four claims in it went
   stale in eight days without anything failing.

## The operational trap found doing the 2026-08-16 change

`create_or_update_foundry_object_type` **replaces the datasource wholesale**. Supplying only
the new properties and only their mappings fails with
`ObjectTypeDatasourceWithoutPrimaryKeyColumn`, and supplying new properties against the full
mapping fails with a property/mapping mismatch. Adding six properties therefore required
restating all 62 property definitions and all 62 mappings.

**Diff the branch before opening the proposal.** Property count, the edit-only mappings, the
non-nullable fields and the long-text flags are all things a transcription slip would silently
drop, and the branch is the last place to catch it. Recorded in `../reference/foundry-ops.md`.
