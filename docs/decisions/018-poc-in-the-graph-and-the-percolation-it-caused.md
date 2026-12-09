# 018 - POC is a third graph family, capped at degree 3, after it percolated the graph

Date: 2026-08-16. Built and verified at commit `76e7283`.

## Context

Decisions 015 and 016 built the POC family and scored it, but deliberately kept it out of
`employer_graph._attribute_slots()` so no component measurement would move. The graph
therefore did not know about POC at all: `shared_poc` scored, and `component_id` was
unchanged.

The observation that prompted this: adding a third family should widen the graph, because the
edge rule is `n_families >= 2 OR has_exclusive`. A pair sharing only an address at degree 10
gets no edge today; add a shared POC and it becomes corroborated.

Measured before building, on allowlist-surviving POC values: **2,100 employer pairs** share
one, of which **1,275 were already in the same component** and **825 were not**. 427
employers who were singletons would gain a peer.

## What happened

**The first build percolated the graph.** POC entered at `MAX_SHARED_ATTRIBUTE_DEGREE` like
every other family:

| | Baseline | POC uncapped |
|---|---|---|
| Largest component | 103 | **2,449** |
| Employers in components > 25 | 609 | **2,673** |
| Reviewable employers | 4,425 | **3,680** |
| Unconverged | 0 | 0 |
| `qa_checks` | 52 PASS | **52 PASS** |

Nearly a quarter of Texas in one component, every component signal built on it meaningless,
label propagation converging perfectly, and **every check green**, because nothing in
`qa_checks` looked at component structure.

**Cause.** Pairs grow as the square of a value's degree, so the tail dominates. Of the
non-allowlisted POC values, **3,466 at degree 2-3 generate 4,738 pairs, while 191 at degree
6-25 generate 7,001**. Half the edges came from 1.4 percent of the values, each a clique
fusing every component it touched. The pre-build estimate counted pairs but not their
concentration, which is why it did not predict this.

**Contributing factor worth recording:** `employer_graph` does not consume
`multitenancy_allowlist`. Gating happens in `employer_scored`. So the corporate immigration
inboxes allowlisted in decision 016 still formed graph edges. Every family has this property
and it is mitigated by `MAX_SHARED_ATTRIBUTE_DEGREE = 25`, but POC degrees top out at 27, so
that cap barely bit.

## Decision

**1. `POC_MAX_EDGE_DEGREE = EXCLUSIVE_ATTRIBUTE_DEGREE` (3).** Applied after degree is
computed and before any pair forms, so a high-degree POC value contributes nothing to the
graph rather than being dropped later at edge selection. Same judgment the graph already
makes elsewhere: a shared attribute means "these specific parties are connected" only while
it is rare.

**This gives up the Duncanville clique in the graph.** One person is POC for 10 employers
there, above the cap, so those edges are not drawn. **The signal is not lost**:
`employer_scored.shared_poc` reads gated POC degree directly and is not degree-capped, so the
cluster still scores and `QUANTUM TECHNOLOGIES LLC` holds CRITICAL 61. Structure and evidence
are separate jobs, and the graph's job is to stay reviewable.

**2. The POC slot definitions moved from `employer_poc` to `employer_graph`.** They cannot
live in `employer_poc` once the graph consumes them, because `employer_poc` already imports
the key helpers from `employer_graph` and the reverse import is a cycle. All four consumers
now read one definition.

**3. `poc` is its own `FAMILY` value and must never be folded into `representation`.**
Attorney, lawfirm and preparer are one family because agreement between them is not
corroboration. A POC agreeing with an attorney **is** corroboration.

## Result

| | Baseline | Uncapped | **Capped** |
|---|---|---|---|
| Largest component | 103 | 2,449 | **293** |
| Employers in components > 25 | 609 | 2,673 | **867** |
| Reviewable employers | 4,425 | 3,680 | **4,697** |
| `qa_checks` | 52 of 52 | 52 of 52 | **54 of 54** |

**Reviewability ends up better than before POC existed.** Tiers went 42/97/253/10,117 to
**41 / 97 / 258 / 10,113**.

## The QA guards, and why the first version of them was wrong

Two rows were added so this cannot recur silently. The first version capped the largest
component at a guessed 250 and **failed at 293**.

Inspecting that component is what showed the guess was measuring the wrong thing. Component
`1AND8` holds 293 employers, all six link types, 78 distinct addresses, and **5,107
adjudicated petitions**. It is an ordinary business ecosystem, and `component_zero_adjudicated`
can never fire on it. An absolute size cap cannot distinguish that from a collapsed graph.

Replaced with what percolation actually does, both measured against the pre-POC baseline:

- **`graph_oversized_share`**, share of employers in components over 25, `<= 0.15`. Reads
  0.0825. The percolated build read 0.254.
- **`graph_reviewable_floor`**, reviewable employers, `>= 4425`. Reads 4,697. The percolated
  build read 3,680.

Recorded here rather than quietly re-numbered, because changing an assertion that has just
failed is the one edit that most needs its reasoning visible.

## Consequences

- **Three failures were invisible to QA today**: the `employer_scored` / `employer_objects`
  split state, this percolation, and the mis-specified ceiling. The first two now have
  guards. The pattern is that `qa_checks` sits **beside** `employer_scored` rather than at
  the end of the pipeline, and checks values rather than structure. That is a bigger issue
  than any individual row and is not addressed.
- `employer_graph` still does not consume the allowlist. The POC degree cap works around it
  rather than fixing it.
- The 825 cross-component POC links measured before the build are now mostly **not** drawn,
  since the high-degree values that carried them are capped out. The corroboration half, 1,275
  pairs already inside components, is what survived and is what improved reviewability.
