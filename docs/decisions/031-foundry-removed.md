# 031: Foundry removed

Date 2026-12-09.

## Context

Decision 025 moved the system off Palantir Foundry and kept the Foundry build "archived, not
deleted" as the parity target until the local port matched it. Master plan task 6.3, authorized
by the user 2026-12-09, removes it once 6.2 passed.

## Evidence

- Last parity run 2026-12-09 (`python -m pipeline.parity --old`): 5 of 5 datasets OK against
  `out/foundry_snapshot/`, except the `expected` strings of the two qa rows rebased by decision
  030. Values and results matched.
- `foundry-repo/` was clean with no unpushed commits; its remote keeps the full history.
- The local system reads nothing Foundry produced: inputs are `out/*.csv` (`pipeline/io.py`),
  output is `web/data/ghost.sqlite`, explanations come from `web/lib/explain.ts`.

## Decision

Delete `foundry-repo/`, `out/foundry_snapshot/`, `out/old_inputs/`, the parity harness
(`pipeline/parity.py`, `--old`, `prep/test_fixture_parity.py`), `docs/archive/foundry/`, the
Foundry-only reference docs (`workshop-build-spec.md`, `workshop-build-tasks.md`), `PLAN.md`,
progress file `08-app-and-explanation.md`, and the `palantir-mcp` entry in `.mcp.json`.
Supersedes decision 025's "archived, not deleted".

Facts the local system still relies on moved first: investigator view rules to
`docs/reference/app-views.md`; the explanation docs renamed `aip-logic-*` to `explanation-*`
with Foundry identifiers stripped; `project-map.md` reduced to file paths.

## Consequences

No parity target remains: the pipeline's correctness now rests on `tests/` and the 72 qa gates.
Foundry RIDs and commit hashes in `docs/progress/` and older decisions are history and no longer
resolvable locally. Reinstating Foundry would mean recloning the transforms repo from its remote.

## Addendum, same day

`git fetch` from the Foundry remote failed with "Authentication failed" (token expired
2026-08-11) just before deletion, so the remote history is reachable only with a new Foundry token.
The local checkout had 0 changed files and 0 commits ahead of its remote-tracking refs.
`prep/test_fixture_parity.py` was untracked; it was deleted from disk.
