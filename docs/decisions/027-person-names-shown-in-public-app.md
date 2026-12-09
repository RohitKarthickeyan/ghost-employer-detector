# 027: Employer contact names are shown in the public app

Date: 2026-12-09

## Context

Decision 026 allowed employer names publicly and left employer point-of-contact (POC) person
names as a separate call. The Duncanville demo's POC president is named in the 2024 Bloomberg
reporting, which also states his companies were not criminally charged and his lawyer disputes
the claims. Claude recommended showing counts only; the user decided otherwise.

## Decision

The public app shows employer POC person names as filed on LCAs.

## Consequences

- Every screen showing a person name keeps the contradiction framing: these are names as filed
  in public government records, linked to employers whose records disagree, never an accusation.
- The no-individual-beneficiary rule is unchanged. POC names are employer contacts; no worker
  name is ever displayed, matched or inferred.
- The Claude explanation may name POCs only as they appear in the input record, and inherits the
  "never asserts fraud" guardrails from `docs/reference/aip-logic-spec.md`.
