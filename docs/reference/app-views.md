# Investigator app: view requirements

What each screen in `web/app/` must do, and the fields that manufacture findings if displayed
naively. File list in `web/CONTEXT.md`. UI copy never contains fraud, fraudulent, scheme, shell,
fake, sham, ghost, criminal or illegal; `risk_tier` is a review priority, never a finding.

## Queue, `/`

- **Sort by tier first, then score.** The intrinsic-evidence gate (decision 014) holds an employer
  with no intrinsic contradiction at LOW whatever its score, so a score-first sort puts a
  deliberately excluded employer above a genuine MEDIUM.
- Default filter is above-LOW. Filters: tier, track, NAICS sector, city, score range.
- `score_reasons` readable in the row, never truncated: an investigator should be able to dismiss
  a case without opening it.
- Never hide the small track by default. Statistical rules with minimum-count gates are blind to
  small entities, which is where the problem concentrates.

## Employer detail, `/employer/[id]`

Identity as filed beside the registry's version; why this score (`score_reasons` one rule per
line, plus the explanation, `explanation-spec.md`); USCIS; network; the filings table.

## Linked group, `/component/[id]`

Members table plus node-link graph. **Gate on `component_drawable`, not `component_reviewable`**:
reviewable gates scoring, drawable gates the picture (`demo-script-close.md` hazard 1). Draw from
gated values only.

## Fields that are dangerous to display naively

| Field | Rule |
|---|---|
| `sos_evidence_usable` | `0` means the registry could not answer either way, not that the company is unregistered. Show "did not return usable evidence", never blank fields |
| `formation_date_reliable` | `0` means an effective registration date that resets on re-registration. Label it so; never compare it to a filing date |
| `conversion_ratio` | Null means undefined (no aligned positions), not zero. Render empty, never `0.00` |
| `ungated_max_cluster` | Pre-allowlist size. Show only beside the gated values, labelled before allowlist. Never sort, filter or draw on it |
| `h1b_dependent`, `willful_violator` | Self-attested, measured anti-correlated with the target pattern, zero points. Never style as warnings |
| `registered_agent` | Context only, zero points since 2026-08-09 (decision 012). Plain identity attribute, never a signal |
| `employment_start_date` | October 1 by statute for cap-subject filings. Use `filing_date` for anything time-based |
