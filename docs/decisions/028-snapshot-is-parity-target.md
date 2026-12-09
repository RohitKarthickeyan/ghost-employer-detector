# 028: Foundry snapshot is the parity target

**Context.** Plan Phase 0.1 expected tiers 23 / 62 / 161 / 10,263. The 2026-12-09 export of
`employer_scored` and `employer_objects` gives CRITICAL 23 / HIGH 62 / MEDIUM 162 / LOW 10,262.
Row counts and all 72 `qa_checks` PASS match; both datasets agree with each other.

**Decision.** Treat `out/foundry_snapshot/` as truth for Phase 1 parity. The 161 figure in docs is stale.

**Consequences.** Phase 1 targets 162 / 10,262. Plan 2.1's "decision 028" becomes 029.
