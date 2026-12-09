# Ghost Employer Detection Engine

An investigator tool that cross-references four public government datasets about Texas H-1B
sponsoring employers and turns 12,323 employers into a prioritized review queue of a few hundred.
Each employer in the queue arrives with the specific records that contradict each other, already
assembled.

## Why it matters

The Department of Labor certifies labor condition applications by attestation, so a shell company
can hold a certified application for a job that does not exist. USCIS adjudicates one petition at a
time and cannot see that the same address, phone number or contact person appears across dozens of
other petitioners. Each agency sees its own slice. Joining the Department of Labor, USCIS, Bureau of
Labor Statistics and Texas business registry records gives the cross-agency view that none of them
has alone, and points a human reviewer at the employers worth a closer look.

## Features

- **Review queue** sorted by risk tier and score, with filters and a plain-language list of the
  records that contradict for each employer.
- **Employer detail** covering filings, Texas registry status, USCIS outcomes and network clusters.
- **Claude explanations** that summarize why an employer was flagged and what to verify first.
- **Linked-group graph** showing employers that share addresses, phones, contacts or filing agents,
  filterable by relation type, with a focus view of any one employer's direct links.
- **QA gates** on every pipeline run, so a broken join cannot quietly look like a signal.

## Stack

- **Pipeline:** Python 3.12, polars, duckdb. Builds a single SQLite artifact (`web/data/ghost.sqlite`).
- **App:** Next.js and TypeScript on Node 24 (`node:sqlite`), deployed on Vercel.
- **Explanations:** Claude Sonnet through the Anthropic SDK, with prompt caching.

## Run locally

```
cd web
npm install
npm run dev
```

Set `ANTHROPIC_API_KEY` in a root `.env` for explanations. To rebuild the database from raw data,
run `python -m pipeline.run` from the repo root.
