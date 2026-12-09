# Ghost Employer Detection Engine

An investigator tool that cross-references four public government datasets about Texas H-1B
sponsoring employers and turns 12,323 employers into a prioritized review queue of a few hundred.
Each employer in the queue arrives with the specific records that contradict each other, already
assembled.

**Live:** https://ghost-employer-detector.vercel.app/

## Inspiration

This project was inspired by the 2024 Bloomberg investigation, ["Thousands of US Work Visas Are
Going to Middlemen Gaming the System"](https://www.bloomberg.com/graphics/2024-staffing-firms-game-h1b-visa-lottery-system/).
Bloomberg found staffing middlemen entering the same workers into the H-1B lottery through
networks of related companies to multiply their odds, and obtained the registration data only by
suing DHS. One cluster it reported, a group of companies registered to a single road in
Duncanville, Texas, is the top of this tool's queue.

## Why it matters

**What USCIS changed.** For fiscal year 2025, USCIS moved the lottery to beneficiary-centric
selection: each worker is entered once, no matter how many employers register them. Eligible
registrations fell from 758,994 to 470,342 (39 percent), and registrations per worker dropped
from 1.70 to 1.06, which USCIS credited to the new process and its fraud investigations. For
fiscal year 2027, a final rule weighted the lottery by the wage level offered, giving higher-paid
positions more entries.

**What is still broken.** Both fixes act on the lottery, not on the employer. The Department of
Labor still certifies labor condition applications by attestation, so a company with no real
office or job can hold certified filings. USCIS still adjudicates one petition at a time and cannot
see that the same address, phone number or contact person appears across dozens of other
petitioners. A wage-weighted lottery also rewards a high wage stated on paper, and the offered
wage is self-reported at registration.

**Why it costs.** Every slot taken by a paper employer is one a legitimate employer did not get.
Workers placed through these middlemen often give up a percentage of their earnings to the
staffing company, when there is a real job at all, and those who pay for sponsorship to a company
with no job behind it can lose status through no fault of their own. Certified wages pinned to the
prevailing floor also pull pay down for everyone in the same occupation.

This tool joins Department of Labor, USCIS, Bureau of Labor Statistics and Texas business registry
records to give the cross-agency view no single agency has, and points a human reviewer at the
employers whose records contradict each other.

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
