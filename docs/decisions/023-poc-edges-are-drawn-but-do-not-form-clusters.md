# 023 - POC edges are drawn but do not form clusters, and the edge transform had silently diverged

Date: 2026-08-17. Commit `6d6b3fc`.

## The bug, found by a feature request

Asked to show companies sharing a point of contact in the Connected Employers tab and in the
graph, the first check was whether POC edges existed at all. **Zero of 5,294 edges carried a
`poc` link type.**

`employer_graph.py` holds **three** transforms, and they derive attributes independently:

| Line | Transform | Attribute source |
|---|---|---|
| 351 | `employer_graph` | `_attribute_values(lca).unionByName(poc_attribute_values(poc, lca))` |
| 681 | `employer_edges` | `_attribute_values(lca)` **only** |
| 780 | `graph_hub_attributes` | `_attribute_values(lca)` only |

Decision 018 wired POC into the graph and changed only `compute`. From that moment components
were the connected closure of one edge set while the drawn edges were another.

**Measured damage: 530 employers sat in a multi-employer component with no drawn edge at all.**
They render as isolated dots beside a cluster they demonstrably belong to.

**The docstring on `employer_edges` predicted this exactly**, and had done since it was
written: *"Built from the same three helpers as LAYER B, in the same order, so the two cannot
drift. If the rule changes in `compute` and not here, component_edge_count stops matching the
number of rows drawn and the mismatch is visible immediately."* It was neither visible nor
noticed, because nothing compares them and no check covers this dataset.

## Decision 1: the edge transform unions POC, so the two derivations agree

One line. `employer_edges` takes `raw_lca_poc` and unions `poc_attribute_values`. Isolated
employers in multi-employer components: **530 to 0**.

## Decision 2: a shared point of contact draws an edge at ANY degree, as a third tier

`POC_MAX_EDGE_DEGREE = 3` from decision 018 exists to stop the graph percolating. It works, and
it also means the Duncanville finding is invisible: one person is the declared point of contact
for **10** employers there, far above the cap, so not one of those links was drawn.

**This is safe here in a way it was not in `compute`, and the distinction is the whole
decision.** `employer_edges` READS components, it does not compute them. `POC_MAX_EDGE_DEGREE`
still governs `compute`, so what forms a cluster is unchanged and nothing can percolate. A POC
edge here adds a line to a picture.

New `edge_tier` value **`contact`**: the pair names the same person as its own point of
contact, on a value too common to be exclusive. Weaker than corroborated, stronger than
nothing, and deliberately distinguishable so the picture does not flatten the three.

## Decision 3: the no-spanning invariant is enforced rather than assumed

It used to hold by construction. A contact edge breaks it, because a POC value above the cap
joins a pair that never formed a cluster.

**MEASURED on `poc_person` at degree 4 to 25: 783 pairs, 462 inside one component, 321 crossing
two.** The 321 are **dropped**. Keeping them would put a `component_id` on an edge whose other
end is elsewhere, and the UI fetches a component's edges by that one indexed filter, so a
spanning edge would drag a foreign employer into the picture with no explanation.

Both endpoints are now joined and compared, where one used to be sufficient.

**Drawing a link inside a cluster is a different claim from using it to build one, and only the
first is supported here.**

## Result

| | Before | **After** |
|---|---|---|
| Edges | 5,294 | **6,505** |
| corroborated | ~1,600 | **3,681** |
| exclusive | ~3,690 | **2,691** |
| contact | n/a | **133** |
| Edges carrying `poc` | **0** | **4,221** |
| Employers isolated inside a component | **530** | **0** |

## Two consequences a future session must not trip over

**`componentEdgeCount` and the edge dataset now disagree, on purpose.** They sum to 6,019 and
6,505 respectively. `componentEdgeCount` counts the edges that FORMED the cluster;
`employer_edges` also carries POC edges above the cluster-forming cap, drawn but not used to
build components. Both are correct for their own purpose. **A UI panel showing one beside a
count of the other will visibly disagree by 486.** Label them differently or show one.

**"corroborated" is now a materially more common label.** It went from roughly 1,600 edges to
3,681, because POC is a third independent family and a pair sharing an address and a point of
contact is genuinely corroborated where it used to be a single-family pair. This is the design
working, but anyone comparing edge-tier distributions across builds before and after 2026-08-17
is comparing two different definitions.

## The coverage gap this exposed, and a correction

Decision 021 and the commit that followed described `lca_filing_objects` as "the only dataset
with no QA coverage at all". **That was wrong.** `employer_edges` also has none, and it backs
the `EmployerEdge` object type, so it is ontology-facing too. Had any check covered it, the
530-isolated-employer divergence would have surfaced the day it was introduced instead of
being found by a feature request two days later.

**Not built.** The obvious rows are: every employer in a component of size > 1 appears in at
least one edge, no edge spans two components, and `edge_tier` is one of the three defined
values. The first of those is the one that would have caught this.
