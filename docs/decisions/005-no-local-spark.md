# 005: Prototype in polars or duckdb, never local Spark

**Date:** 2026-08-06
**Decided by:** autonomous, after a measured failure
**Status:** applied as a standing rule in `CLAUDE.md`

## Context

Transform logic should be validated before a Foundry build, because a build cycle is a poor
debugging loop. The instruction given to three parallel agents was "validate locally first"
without specifying a tool.

Two agents used polars and finished in reasonable time. One used local Spark to validate
connected components.

## What happened

The local Spark job ran for **20 minutes** holding a **3 GB JVM**, while its Python driver
accumulated under 2 CPU-seconds waiting on it. It was killed without producing a result.

Meanwhile the actual Foundry build of all three transforms, including that same connected
components job, completed in about 90 seconds on real infrastructure.

The irony worth recording: connected components is the workload that most needs a cluster, so
local Spark was the **least** valuable place to validate it, not the most.

## Decision

**Prototype in polars or duckdb against `out/*.csv`. Never local Spark on this machine.**

The narrowed CSVs are the same data the transforms consume (66,854 / 69,267 / 24,420 rows,
already TX + H-1B + certified), so a polars prototype exercises the real distributions.

## Rationale

Local prototyping exists to catch **logic errors and distribution surprises**: a threshold
that flags everything, a ratio that turns out to measure size, a join that collapses. polars
answers all of those in seconds.

It does not exist to catch **Spark-specific execution problems**, and it cannot: the local
environment has no cluster, no proper Hadoop layer, and a JVM startup cost that dominates.
The Foundry build is the only honest test of the Spark path, and it is cheap.

## Consequences

Accept that a transform's first real Spark execution is the Foundry build. Two of the three
transforms shipped that way and both built clean on the first attempt.

The one Spark-specific risk worth guarding in code rather than testing locally is a
non-terminating loop. `employer_graph` handles this with a hard
`MAX_LABEL_PROPAGATION_ITERATIONS = 40` cap that emits `component_converged = 0` rather than
raising. Measured longest path was 18, and the built dataset came back converged for all
10,509 employers.

Note also that a subagent blocked on a long local job burns tokens polling. If a local
prototype has not produced a result in a few minutes, kill it rather than waiting.
