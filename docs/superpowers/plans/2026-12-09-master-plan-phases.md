# Master Plan: Phases

Constraints, execution loop and context rules: `2026-12-09-master-plan.md`.

## Phase 0: Foundation

**0.1 Foundry snapshot.** Export via palantir MCP every dataset `employer_objects`,
`lca_filing_objects`, `employer_edges` and `qa_checks` produce, plus `employer_scored`, to
`out/foundry_snapshot/<dataset>.parquet`. Record row counts.
- Context: `docs/reference/project-map.md`, `docs/archive/foundry/foundry-ops.md`.
- Done when: 5 parquet files exist; row counts 10,509 / 158,309 / 6,505 / qa rows / 10,509;
  `qa_checks` all PASS in the snapshot; tier counts 23 / 62 / 161 / 10,263.

**0.2 Repo and skeleton.** `git init` at root, `.gitignore`, pre-push hook running
`pytest -x -q tests/fast`, `pipeline/` package with `io.py` reading `out/*.csv` into polars,
`pyproject.toml` (polars, duckdb, pytest), `web/` not yet. `CONTEXT.md` per new folder.
Bring every context file under 200 lines (11 today: `aip-logic-spec.md` 646, `00-status.md` 477,
`demo-script.md` 430, `06-scoring.md` 427, `04-allowlist.md` 329, `foundry-ops.md` 317,
`workshop-build-spec.md` 310, `registry-api.md` 246, `05-registry-resolution.md` 243,
`07-ontology.md` 225, the master plan, now split): split by topic, archive Foundry-only material under
`docs/archive/foundry/` (not loaded, not indexed except one pointer), prune finished detail. Rewrite root `CLAUDE.md`
for the new stack: session protocol kept, Foundry stack and Foundry-only rules marked as
reference implementation, "where everything is" gains `pipeline/`, `web/`, the plans and specs.
- Done when: `python -m pipeline.run --dry` lists inputs found; pre-push hook runs; nothing in
  `Data/`, `out/`, `.env*` is tracked.

## Phase 1: Pipeline port (old inputs)

Each port task: read the Foundry source, port it, test on tiny fixtures, and compare its output
to the snapshot where the snapshot has that dataset (otherwise to the downstream comparison in
1.8). Workflows: {1.1, 1.2}, {1.3, 1.4}, {1.5, 1.6}, {1.7, 1.8}, {1.9}.

| Task | Ports | Produces | Context to load |
|---|---|---|---|
| 1.1 | `clean_lca`, `clean_uscis`, `clean_bls`, `lca_enriched` | `clean_*`, `lca_enriched` frames | traps 1, 2, 4, 9, 12, 16; `data-sources.md`, `normalization.md` |
| 1.2 | `employer_base`, `employer_uscis`, `employer_network` | employer-grain frames, 10,509 rows | traps 3, 5, 6, 7, 8; `architecture.md` |
| 1.3 | `multitenancy_allowlist` (incl. curated entries) | allowlist frame | trap 11, 13; `04-allowlist.md` |
| 1.4 | `employer_graph`, `graph_hub_attributes`, `employer_edges` | components, edges (6,505) | decisions 018, 023; trap 11 |
| 1.5 | `employer_duplication`, `employer_behavior` | feature frames | `03-feature-transforms.md`; windows in `architecture.md` |
| 1.6 | `employer_poc`, `employer_sos` | POC and registry frames | decisions 015, 016; `registry-api.md`; trap 10 |
| 1.7 | `employer_scored` | scores, tiers, `score_reasons` | `detection-model.md`; traps 14, 15; decisions 010-017, 020 |
| 1.8 | `employer_objects`, `lca_filing_objects` + `qa.py` (`qa_checks`) | final frames, qa table | `qa-gates.md` |
| 1.9 | Parity: `pipeline/parity.py` diffing run output vs snapshot | parity report | snapshot from 0.1 |

- Done when (phase): on old inputs, `python -m pipeline.run` finishes in under 5 minutes; every
  qa row PASS; parity diff empty on all 5 datasets or each difference explained in a new
  decision file; Duncanville rank 1 at 73. Every trap has a regression test.

## Phase 2: New data

**2.1 Windows decision.** Write decision 029: aligned window becomes FY2024 to FY2026 (both
sources complete), retiring "Exclude USCIS FY2026". Update `data-sources.md`, `architecture.md`.
- Done when: decision file exists; reference docs agree; window constants changed in one place.

**2.2 Re-narrow.** Fix trap 16 in `prep/narrow_uscis.py`; rebuild `out/lca_fy2026.csv` from the
four quarterly files (quarterly file trap, `data-sources.md`), `out/uscis_fy2026.csv`,
`out/lca_poc.csv`.
- Done when: trap 16 test passes; FY2026 LCA spans Oct 2025 to Sep 2026; TX USCIS rows
  7,444 / 6,881 / 7,429 by FY.

**2.3 Registry top-up.** Run `prep/scrape_sos.py` on keys missing from `out/sos_cache.jsonl`
(background, resumable), then `resolve_sos.py`.
- Done when: 100% of employer keys have a cache entry; coverage check from
  `02-registry-scrape.md` passes; `out/sos_cache.jsonl` and the curated allowlist entries are
  un-ignored and committed.

**2.4 Re-run and measure.** Full run on new inputs. Thresholds unchanged.
- Done when: all qa PASS; tier shift table (old vs new) written to
  `docs/progress/10-new-data.md`; Duncanville re-checked; any qa band failure (e.g.
  `critical_count` outside 5-150) stops and reports to the planner, no recalibration.

## Phase 3: Data artifact

**3.1 Export.** `pipeline/export.py` writes `web/data/ghost.sqlite` (or the format the plan
agent picks, per spec "left to builder") with tables `employer`, `lca_filing`, `employer_edge`,
`qa_check`, `meta(data_version)`. `data_version` = hash of inputs plus pipeline code.
- Done when: artifact under 100 MB; row counts match the run; reading it needs no Python.

## Phase 4: Web app

Workflows: {4.1, 4.2}, {4.3, 4.4}.

**4.1 Scaffold and data layer.** Next.js + TypeScript in `web/`, read-only data access module
with typed queries `getQueue(filters)`, `getEmployer(id)`, `getFilings(id)`,
`getComponent(id)`, `getPocLinked(id, linkType)`.
- Done when: route tests pass for each query; `getPocLinked(<Duncanville id>, "poc")` returns
  both edge directions.

**4.2 Queue view.** Spec from `workshop-build-tasks.md` Tab 1: tier-then-score sort, default
above LOW, readable `scoreReasons`, filters, tier count cards, small track visible.
- Done when: page renders the full queue locally; sort and filters tested.

**4.3 Employer detail.** Workshop Tab 2: registry section gated on `sosEvidenceUsable`, score
reasons as list, USCIS with null ratio empty, network gated vs ungated, filings table, POC names
labelled as filed.
- Done when: Duncanville and a `sosEvidenceUsable = 0` employer both render correctly.

**4.4 Component view.** Gated on `componentDrawable`; table, header, node-link graph from edges
(both directions, gated values only); node click opens detail.
- Done when: Duncanville component opens and draws; a multi-tenancy component shows the
  not-workable message.

**4.5 Verification skill.** Agent reads `~/.claude/skills/create-verification-skill/SKILL.md`
and follows it to produce `.claude/skills/verify-ghost-app/` driving Playwright MCP.
- Done when: the skill launches the app and exercises all three views with evidence.

## Phase 5: Claude explanation

**5.1 Explanation route.** `web/app/api/explain/[id]` calling the Anthropic SDK with the prompt,
guardrails and inputs ported from `aip-logic-spec.md` (incl. the PASTE BLOCK fields, now `docs/archive/foundry/aip-fde-paste-block.md` and the
"Put it simply" line). Prompt caching: explicit `cache_control` breakpoint on the system block (not top-level auto-caching, which marks the last block), 5-minute TTL, employer data after it; verify via `usage.cache_read_input_tokens`. A `warm` script pre-generates all above-LOW explanations in one run, first call alone then the rest (an entry is readable only once the first response starts). File cache at `web/.cache/explanations/`. Above-LOW only. Regenerate
behind `ALLOW_REGENERATE` env flag plus a rate limit. Missing key or API error: no cache write,
UI shows "explanation unavailable".
- Model: `claude-sonnet-5-5` only, for the route, the warm script and every test call (user directive 2026-12-09).
- Context: `aip-logic-spec.md`, `aip-logic-prompt.md`, decision 027; claude-api skill for SDK.
- Done when: mocked tests prove generate once, cache hit on repeat, version change misses,
  LOW refused, failure not cached; one real call on Duncanville graded against the spec's
  checklist.

## Phase 6: Finish

**6.1 README and local run.** One-command setup: install, run pipeline (or use committed
artifact), `npm run dev`. Where to download raw data.
- Done when: a fresh agent, given only the README, runs the app locally.

**6.2 Final verification.** maintain-verification-skill pass, full test suite, ponytail-audit,
whole-repo review (requesting-code-review), demo script numbers re-verified against the new
data and `docs/reference/demo-script.md` updated.
- Done when: all green, review findings fixed or recorded, status board says "runs locally".

**6.3 Remove Foundry.** Last task, after 6.2 passes. User authorized 2026-12-09. Delete
`foundry-repo/` (its remote keeps the history), `out/foundry_snapshot/`, `docs/archive/foundry/`,
Foundry-only docs and progress files, Foundry references in `CLAUDE.md`, `CONTEXT.md` files and
reference docs, and the `palantir-mcp` entry in `.mcp.json`. Keep decisions (append-only) and any
fact the local system still relies on, moved into the matching reference doc first. Write a
decision file recording the removal; it supersedes decision 025's "archived, not deleted".
- Done when: `grep -ri "foundry\|palantir"` outside `docs/decisions/` returns nothing
  load-bearing; tests and verification skill still pass; README run still works.
