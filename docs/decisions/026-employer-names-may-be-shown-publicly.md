# 026: Employer names may be shown publicly

Date: 2026-12-09

## Context

`CLAUDE.md` required redacting employer names in any public repo or demo recording. The move to
a custom web app for showcasing (decision 025) made that rule bite: the Duncanville demo case
(decision 022) rests on the names matching public Bloomberg reporting.

## Decision

The user removed the redaction rule on 2026-12-09. Employer names may be shown, including in a
public app, repo or recording.

## Consequences

- Decision 025's "redact employer names" consequence is superseded.
- The "never asserts fraud" framing now carries the weight redaction used to: every named
  employer is presented as contradicting records for a human to review, never as an accusation.
- The no-individual-beneficiary rule is unchanged. POC names are employer contacts, not
  beneficiaries, but treat displaying them as a separate call.
