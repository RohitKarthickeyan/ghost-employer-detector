# 025: Move off Foundry to a custom web app

Date: 2026-12-09

## Context

The pipeline, scoring and ontology run in Palantir Foundry, with Workshop as the investigator UI
and AIP Logic for the risk explanation. Workshop modules cannot be authored by an agent, and the
Component tab and connected-employers table were stuck as browser-only work since 2026-08-18.
The user has weighed a port since 2026-11-18.

## Decision

The user decided on 2026-12-09 to move off Foundry to a custom web app, so the project can be
showcased.

## Consequences

- Foundry transforms in `foundry-repo/` become the reference implementation to port, not the
  live system. Workshop tasks in `00-status.md` are superseded.
- The FY2026 re-ingest happens in the new local pipeline, not via Foundry upload.
- Stack, scope and hosting are not yet decided; see the design produced after this decision.
- Employer names may be shown publicly; see decision 026.
- The risk explanation will call the Claude API directly, replacing AIP Logic.
