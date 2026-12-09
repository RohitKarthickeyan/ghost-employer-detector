# 003: Build the coordination extensions before scoring and the ontology

**Date:** 2026-08-06
**Decided by:** autonomous
**Status:** applied, three transforms built

## Context

The original build order put the coordination extensions last, at step 12, after scoring, the
ontology, AIP Logic and Workshop.

At the point of decision, the registry scrape had roughly 8 hours left. Everything in build
steps 6 and 7 (`employer_sos`, the small-track identity scenarios, `employer_scored`) depends
on registry data.

## Decision

Pull the extensions forward and build them while the scrape runs.

## Rationale

The registry gates **4 of 17 scenarios** plus one join. It does not gate:

- the entire large track (9 scenarios)
- small-track residential address, address cluster, phone cluster, NAICS mismatch
- every coordination signal: preparer clustering, connected components, duplication, burst
  timing, withdrawal rate, self-attested flags, worksite dispersion

The spec itself calls preparer clustering "probably the single strongest ring signal" and
connected components "a redesign of the scoring unit." All of it runs off `clean_lca`, which
was already built and passing QA.

So the highest-value remaining work was also the only substantial work that needed no
registry data. Leaving it until step 12 would have meant idling through the scrape.

## Consequences

This is a **sequencing change, not a scope change.** Nothing was added or dropped.

`employer_scored` now has more inputs available when it is written, which is strictly better
than retrofitting the coordination features into a scoring transform that was designed
without them.

The three transforms were built by three parallel agents, each writing exactly one new file
and none committing, because concurrent pushes to the transforms repo would race on
non-fast-forward. One commit and one build cycle covered all three. QA coverage was
deliberately deferred for the same reason: three agents editing `qa_checks.py` would have
collided. That deferral is now the top item in `../progress/00-status.md`.
