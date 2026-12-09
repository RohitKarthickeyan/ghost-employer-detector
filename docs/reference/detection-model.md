# Detection model

## Rules, not a model

No labeled ground truth of confirmed fraudulent employers exists to train on. And "34
certified positions, 2 adjudicated petitions, incorporated 4 months after the first filing"
is evidence a supervisor can act on in a way that "0.87" is not.

**Every point traces to a named fact in a government dataset.** Thresholds are judgment calls
to be retuned against investigator feedback.

**Keep scoring out of the LLM entirely.** Reproducibility and auditability matter and
nondeterminism buys nothing.

**Feature transforms emit features only.** No points, weights, or tiers outside the single
scoring transform. Otherwise the scoring logic fragments across files and the "every point
traces to a fact" property quietly dies.

---

## Dual track

Small entities are where the fraud lives, and statistical rules with minimum-count gates are
structurally blind to them.

- **Large employers (>= 10 filings)** score on statistical pattern.
- **Small employers** score on entity identity and network position.

**Large track:** address cluster, wages at exact prevailing floor, below-market wages, Level I
on senior titles, filing burst, low conversion ratio, absent from USCIS hub.

**Small track:** address cluster, formed within 18 months of first filing, dissolved but
filing, officer across 3+ entities, phone cluster.

**Both tracks:** filed before incorporation, 40 points. A logical impossibility rather than a
statistical pattern, so it does not respect the track split; the split exists because
*statistical* rules are blind to small entities. `../decisions/009-impossibility-rules-ignore-the-track-split.md`

**Removed from both lists, and why:**

- **Residential address.** Not scored. The available feature `pct_no_suite_token` is 1.0 for
  9,619 of 10,509 employers and identical to three decimals across both tracks, because
  `EMPLOYER_ADDRESS2` is not carried through `prep/narrow_lca.py`. It measures which address
  line the suite was typed on. `../decisions/008-residential-address-not-scored.md`
- **NAICS mismatch.** No feature exists and none was approximated. Still worth building.

**Both date-based small-track scenarios must be gated on `formation_date_reliable`.** The
registry's `effectiveSosRegistrationDate` is effective registration, not original formation,
and it resets on re-registration. Without the guard the 40-point flag fires on established
companies. See `registry-api.md`.

Score sums to 0-100. Tiers: **CRITICAL 55+, HIGH 45+, MEDIUM 35+, LOW below.**

**Calibrated 2026-08-08, previously 80/60/35.** The built distribution maxes at 84 with p99 of
44 (small) and 54 (large), so 80+ selected one employer against the original plan's 5-150 band. The
boundaries moved rather than the point values, because points are what tie a score to a named
fact and a tier boundary is a triage decision about queue size.
**These are distribution-dependent: re-measure them whenever points, rules or the ingest
change.** `../decisions/010-tier-boundaries-calibrated.md`

QA must assert `critical_small_track > 0`. If it is zero the dual track is decorative and the
small-employer design is not working.

---

## Coordination signals

The scheme is coordinated by design, and scoring companies one at a time misses it.

### Preparer and attorney clustering

These schemes have a facilitator who sets up the entities, drafts the filings, and collects
the fees. **Twelve employers at residential addresses sharing one preparer email is a much
harder fact than twelve sharing an address**, because an address could be a coincidence of
geography and a preparer cannot.

Keyed on `PREPARER_EMAIL`, `PREPARER_BUSINESS_NAME`, `AGENT_ATTORNEY_EMAIL_ADDRESS`,
`LAWFIRM_NAME_BUSINESS_NAME`.

### Connected components

Nodes: employers, addresses, phones, preparers, attorneys, officers, registered agents.
Edges: shared attributes. **Score the component, not the company.** A single shell with four
filings is unremarkable alone and damning as one of nine entities sharing a preparer and a
formation quarter.

Attorney, lawfirm and preparer are **one family**: the same relationship seen through three
columns, so corroboration between them is not corroboration at all.

Multi-tenancy is the dominant risk here. See trap 11 and
`docs/progress/03-feature-transforms.md` for the measured degree thresholds.

### Filing burst

Max filings in any 14-day window as a share of the year.

**Do not anchor this to the March cap registration window.** The filing peak is April to
June, because registration requires no LCA while the cap petition does. Burst detection is
right; the calendar anchor was wrong. See `docs/decisions/002`.

Strongest single discriminator measured so far: 5.3x lift on zero-adjudication.

### Withdrawal rate

File the LCA to support a registration, don't get selected, withdraw. High
`Certified-Withdrawn` against near-zero adjudicated petitions means LCAs are being used as
lottery tickets.

Narrow and high-precision: fires on 17 employers, 64.7 percent of which are absent from the
hub entirely. **A flag, not a ranking dimension.**

### Title and wage duplication

Twenty filings, one distinct title, four SOC codes is a template, not an org chart.
Deterministic string and numeric features only, no LLM and no embeddings requiring an
external service.

**Entropy alone cannot separate templates from specialists.** The low-entropy tail mixes IT
staffing firms with hospitalist physician groups, school districts, and university postdoc
programmes. **Cross-employer commonality separates them**: specialists file titles almost
nobody else files, while the staffing pattern files titles hundreds of other Texas employers
also file.

Beware the size confound: distinct titles divided by filings is largely a size measure.
Threshold the concentration measures, not the ratios.

Measured flat against the available proxy. Weight modestly, never score alone. See
`docs/progress/03-feature-transforms.md`.

### Self-attested flags

`H_1B_DEPENDENT` and `WILLFUL_VIOLATOR`. Dependency means H-1B workers exceed a threshold
share of the workforce, which is the body-shop profile and triggers recruitment obligations
shells routinely ignore.

**Descriptors only.** Measured anti-correlated with ghost-ness: body shops do file petitions.
Do not assign points to dependency on its own.

### Worksite dispersion

`SECONDARY_ENTITY`, `TOTAL_WORKSITE_LOCATIONS`, `WORKSITE_WORKERS`, worksite state versus
employer state.

Benching means placement at a client site, or nowhere. The pattern is filings scattered
across many worksites in many states **while the entity is one strip-mall address**.

**Conjunction input only.** Standalone, dispersion ranks legitimate staffing firms. The
address half of the conjunction lives in `employer_base` / `employer_network`, so the
conjunction belongs in the scoring transform.

---

## Longer-horizon extensions

- **National scope.** Drop the state filter, ~600k employers. Registry verification stays
  limited to states with usable bulk data; the LCA/USCIS/BLS layer needs no registry.
- **Time as a dimension.** Ghost entities have a lifecycle: incorporate, file, extract,
  dissolve, typically 18 to 36 months. Cohort survival curves by formation year catch them
  mid-cycle rather than after.
- **Adjacent datasets.** PPP loan data first: shell entities that took PPP money and now
  sponsor H-1B is a checkable overlap, and PPP fraud has a large public forfeiture record
  that approximates ground truth. Then PERM, H-2B, USASpending, SEC EDGAR.
- **Agentic investigation loop.** An agent runs the checks a human analyst would (does the
  website exist, when was the domain registered, does the address geocode to a residential
  parcel, court records) and writes a cited memo. A human dispositions it, the disposition is
  written back as an Action, and after enough dispositions there is supervised training data,
  which this domain entirely lacks.
- **Deployment reframing.** A batch investigator queue is post-hoc, after visas issue and
  money changes hands. The higher-leverage consumer is a petitioner risk profile surfaced
  **at adjudication**, so an officer opening a case sees the cross-case context they
  structurally cannot access. Same pipeline, different consumer.
