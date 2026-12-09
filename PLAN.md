# Forward build plan

**This file is what is left to do.** For what is already built, see `docs/progress/`.
For why something was decided, see `docs/decisions/`.

Slice 1 (ingest through the QA gate) and the three coordination feature transforms are done.

---

## Slice 2: registry, scoring, ontology

### Phase A - QA coverage for the feature transforms

**Code written and pushed 2026-08-08 at `b190aba`. Not built.** Remaining: build and read the
gate. State in `docs/progress/03-feature-transforms.md`.

Add to `qa_checks.py`:

- `employer_graph`, `employer_duplication`, `employer_behavior` row counts each equal
  `employer_base`
- zero nulls in every feature column across all three
- `component_converged` is 1 for all rows
- `graph_hub_attributes` row count is non-zero (an empty hub table would silently mean no
  multi-tenancy filtering happened)

**Done when:** built, all new checks pass, and a deliberately broken input makes one fail.

### Phase B - multi-tenancy allowlist

**Code written and pushed 2026-08-08 at `b190aba`. Not built.** Top 20 clusters classified and
the ten QA checks it needs are specified but not yet added. State in
`docs/progress/04-allowlist.md`.

Review `graph_hub_attributes` (2,393 rows, 2,049 distinct attribute values). Separate genuine
office towers, registered-agent services and large law firms from plausible rings. Emit an
allowlist the scoring transform can consume.

Trap 11. Until this exists, address and phone clusters must not carry scoring weight.

**Done when:** allowlist exists, and the top 20 clusters by size are each classified.

### Phase C - registry resolution

**Steps 1 to 4 done locally and verified 2026-08-08. Blocked on: uploading `raw_sos_results`,
which needs Foundry tooling.** `employer_sos.py` is written but deliberately uncommitted until
its input exists. State in `docs/progress/05-registry-resolution.md`.

**Step 2 of the original text below is superseded:** the specified `formation_date_reliable`
rule was measured at 0 of 10,064 and replaced. See
`docs/decisions/006-formation-date-guard-replaced.md`. Do not restore it.

1. Resolve each cached key by the **FEIN-confirmed rule** into `out/sos_results.csv`. A
   candidate matches only when its `feiNumber` equals the LCA `EMPLOYER_FEIN`.
2. Implement `formation_date_reliable`: false when a low `sosFileNumber` pairs with a recent
   `effectiveSosRegistrationDate`, indicating re-registration rather than new formation.
3. Upload as `raw_sos_results`, all columns string.
4. Build `employer_sos`, left joining onto `employer_base`.

**Done when:** built, row count equals `employer_base`, and both the match rate and the
`formation_date_reliable` distribution are reported. Both are load-bearing: the first says
whether FEIN-confirmed matching is viable at all, the second gates the 40-point flag.

See `docs/reference/registry-api.md`.

### Phase D - `employer_scored`

**Blocked on: Phase C.**

Dual track per `docs/reference/detection-model.md`. Large track on statistical pattern, small
track on entity identity and network position. Score 0-100, tiers CRITICAL 80+, HIGH 60+,
MEDIUM 35+, LOW below.

Incorporate the new features, respecting the measured verdicts in
`docs/progress/03-feature-transforms.md`:

- **burst timing carries weight** (5.3x lift, strongest measured)
- **duplication does not carry weight alone** (measured flat)
- **self-attested flags are descriptors**, not points
- **worksite dispersion is a conjunction input only**, paired with the address signal
- gate on `component_reviewable`, `component_converged`, `duplication_evaluable`,
  `wage_variance_evaluable`, and `formation_date_reliable`

Every flag returns 0, never null (trap 3). Score is the only place points are assigned
(decision 004).

**Done when:** built, `null_risk_score` is 0, `score_gt_100` is 0, `critical_count` is 5-150,
and **`critical_small_track` is greater than 0**. That last one is the test of whether the
dual track is real or decorative.

### Phase E - QA again

Enable the score-dependent checks in `docs/reference/qa-gates.md`. Read the results.

### Phase F - ontology

`Employer` (PK `employer_id`), `LCA_Filing` (PK `CASE_NUMBER`, FK to employer). Stretch:
`Officer`, `Preparer`, and a `Component` object so the graph can be addressed semantically.

Note ontology object creation needs a `globalBranchRid`; the default is an ontology branch,
not a global branch.

### Phase G - AIP Logic risk explanation

Takes an `Employer`, writes back a paragraph as an editable property.

Two constraints that matter more than the wording:

- **Null means "not checked," not "does not exist."** Without an explicit instruction the
  model reads a missing formation date as evidence the company is fake, turning a documented
  coverage gap into a fabricated finding.
- **State contradictions without asserting fraud.** Name the specific numbers, say what
  pattern they are consistent with, name the single thing a human should verify first, and
  name the most plausible innocent explanation that would need ruling out.

Test on 10 employers spanning all four tiers and both tracks, including at least one with no
registry data, before wiring to the UI.

**Scoring stays out of the LLM entirely.**

### Phase H - Workshop

Investigator queue view, employer detail view, component view. Optional OSDK React app for
the cluster graph, which Workshop cannot draw.

---

## Deferred, in rough priority order

- **Cross-employer duplication among preparer-linked entities.** The duplication features and
  the component membership now both exist at employer grain, so this is a join rather than
  new computation. Stronger than either signal alone.
- **National scope.** Drop the state filter, roughly 600k employers. Registry verification
  stays limited to states with usable bulk data; the LCA/USCIS/BLS layer needs no registry.
- **Time as a dimension.** Cohort survival curves by formation year, to catch entities
  mid-lifecycle rather than after.
- **PPP loan overlap.** Shell entities that took PPP money and now sponsor H-1B is a
  checkable overlap, and PPP fraud has a large public forfeiture record that approximates the
  ground truth this domain otherwise lacks.
- **Agentic investigation loop**, with dispositions written back as Actions to build
  supervised training data.
