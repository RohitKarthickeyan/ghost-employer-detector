# Ghost Employer Web App: Master Plan

> **For agentic workers:** this is the planner's map, not a step-level plan. Each sub-task below
> gets its own step-level plan written by a planning agent (superpowers:writing-plans), saved as
> `docs/superpowers/plans/2026-12-09-<phase>-<task>.md`, then executed per "Execution loop".

**Goal:** Port the Foundry pipeline to local Python, ingest the complete FY2026 data, and ship a
locally runnable Next.js investigator app with cached Claude risk explanations.

**Architecture:** A local Python package (`pipeline/`, polars/duckdb) reproduces the Foundry
transforms and `qa_checks`, then exports one read-only data artifact. A Next.js app (`web/`)
reads that artifact and serves three views plus a Claude explanation route with a file cache.

**Tech Stack:** Python 3.12, polars 1.43, duckdb (to install), pytest. Node 24, Next.js,
TypeScript, Anthropic SDK. Playwright MCP for end-to-end verification.

**Spec:** `docs/superpowers/specs/2026-12-09-web-app-design.md` (approved 2026-12-09).

## Global Constraints

- Texas only. Hosting target is local; Vercel later, not in this plan.
- Every transform carries its grain in a top comment; grain changes once, at `employer_base`.
- Feature modules emit features only; points, weights and tiers live only in scoring.
- Every flag is 0 or 1 at creation, never null (trap 3).
- One normalization module, imported: `prep/normalize.py` (`employer_name_key`,
  `has_suite_token`, `annualize_wage`, `soc_base`, `naics_sector`, `fein_last4`). Never copied.
- Read `docs/reference/traps.md` before any transform work. All 16 traps apply.
- No individual beneficiary analysis. POC person names may be shown (decision 027); worker names
  never.
- Every user-facing explanation frames findings as contradicting records, never fraud.
- Claude API key only in root `.env` (`ANTHROPIC_API_KEY`, gitignored, created 2026-12-09). Never committed, never printed. `web/` loads it from the repo root.
- Explanations only for employers above LOW. Cache key
  `{employer_id}:{data_version}:{prompt_version}`. Local file cache; Upstash at Vercel time.
- `tests/`, `CLAUDE.md`, `docs/progress/`, `.claude/` gitignored. No `.github/workflows/`;
  `.git/hooks/pre-push` runs the fast suite. No push without user approval.
- No em-dashes in prose. Minimal comments.

## Review Focus

1. **Silent fraud-shaped bugs in the port** (null to 0, comma counts, fan-out joins): every trap
   gets a regression test in the task that ports the code it guards.
2. **An employer with no registry, no USCIS row, or no filings in a window**: renders as
   "no usable evidence", never blank or 0. Tested in Phase 4 detail view and Phase 1 scoring.
3. **Null conversion ratio** displays empty, never `0.00`; scores as undefined (trap 14).
4. **Component view on the demo employer** (`componentReviewable = 0`, `componentDrawable = 1`):
   must open. Edges traversed from both sides (27 POC-linked for Duncanville on old data).
5. **Claude failure or missing key**: detail page still renders with a clear "explanation
   unavailable" state; nothing cached on failure.

---

## Repository layout

Project root becomes the git repo. Gitignored additionally: `Data/`, `out/` (except the
committed registry cache and curated allowlist, see Phase 2), `foundry-repo/`.

```
pipeline/            Python package, one module per Foundry dataset, same names
  io.py              raw readers for out/*.csv, artifact writer
  clean.py           clean_lca, clean_uscis, clean_bls
  enrich.py          lca_enriched
  base.py            employer_base (grain change)
  network.py, uscis.py, graph.py, duplication.py, behavior.py, poc.py,
  allowlist.py, sos.py, scored.py, objects.py
  qa.py              qa_checks
  run.py             orchestrates all, writes artifact; `python -m pipeline.run`
prep/                existing narrowing, normalize.py, scraper (reused)
web/                 Next.js app
tests/               pytest + fixtures (gitignored)
```

Module boundaries may merge or split when a planning agent finds a better seam; the
`Produces` names below are the contract.

---

## Execution loop (per sub-task)

Orchestrated by a Workflow script, at most 2 sub-tasks per workflow (under 10 agents).

1. **Plan** agent: writing-plans for the sub-task, reading only the files listed under
   "Context".
2. **Build** agent: executing-plans + test-driven-development, ponytail full.
3. **Simplify** agent: ponytail-review on the sub-task's diff, apply cuts, tests still pass.
4. **Verify** agent (fresh): verification-before-completion against "Done when". Fail returns to
   Build once with the report; second fail stops the workflow and reports to the planner.
5. Commit on pass.

### Context management (file-based, maintained continuously)

- **Root `CLAUDE.md` is the index** every agent reads first: project basics plus a "where
  everything is" table pointing to each folder's `CONTEXT.md`, the reference docs, and the
  active plan. It holds pointers, never content.
- **Every code folder has a `CONTEXT.md`**: purpose, import boundaries, one line per file, and
  which `docs/reference/` files matter for work there. Build agents update it in the same
  commit as any file add, rename or delete. Verify agents fail the sub-task if it is stale.
- **Agent prompts name their context explicitly**: root `CLAUDE.md`, the folder `CONTEXT.md`,
  and the sub-task's "Context to load" files. No agent scans the tree or reads `docs/` whole.
- **No context file exceeds 200 lines** (`CLAUDE.md`, `CONTEXT.md`, `docs/**/*.md`, plans).
  Over the limit: split by topic or prune finished detail. Enforced by `tests/fast/test_context_size.py`
  in the pre-push hook.
- **Planner refreshes the index after every sub-task**: new folders and files linked, stale
  entries (Foundry-era stack, superseded Workshop specs) removed or marked superseded, so
  `CLAUDE.md` always describes the repo as it is.

After each phase: ponytail-audit, prune tests, and (from Phase 4) maintain-verification-skill.
The planner alone rewrites `docs/progress/00-status.md` and the phase progress file after every
sub-task, pruning completed detail to one line with its proof.

---

---

Phases 0-6 with sub-tasks and "Done when": `2026-12-09-master-plan-phases.md`.
