# 004: Feature transforms emit features only, never scores

**Date:** 2026-08-06
**Decided by:** autonomous
**Status:** applied to all three feature transforms, and to the conventions in `CLAUDE.md`

## Context

Three feature transforms (`employer_graph`, `employer_duplication`, `employer_behavior`) were
built in parallel. Each computes signals that will eventually contribute points to an
employer's risk score.

Each could plausibly have emitted its own sub-score.

## Decision

**None of them emit points, weights, tiers, or any composite intended as a score.** They emit
feature columns only. All scoring lives in a single future `employer_scored` transform.

## Rationale

The detection model's central property is that **every point traces to a named fact in a
government dataset**, and that a supervisor can read the reason rather than a probability.
That property survives only if the point assignment is in one readable place.

If three transforms each assign their own points, the scoring logic fragments across four
files, the weights become impossible to reason about jointly, and retuning a threshold means
finding every file that touched it. Given that thresholds are explicitly judgment calls to be
retuned against investigator feedback, that fragmentation would be expensive and permanent.

Three parallel agents inventing three independent scoring schemes would also have produced
incompatible scales with no way to combine them.

## Consequences

Composite features are still allowed and useful, as long as they are **descriptive rather
than normative**. `title_template_index` and `template_volume_index` are composites of
concentration, wage uniformity and cross-employer commonality, each 0 to 1. They describe a
shape; they do not assert risk.

Where a signal is only meaningful in conjunction with something in another transform, the
conjunction belongs in scoring. Worksite dispersion is the clear case: the pattern is
"scattered worksites **while** the entity is one strip-mall address," and the address half
lives in `employer_base` / `employer_network`. `employer_behavior` emits the dispersion half
normalized for volume and does not attempt the conjunction.

Consumers must respect the guard columns rather than reading raw features: `duplication_
evaluable`, `wage_variance_evaluable`, `component_reviewable`, `component_converged`.
