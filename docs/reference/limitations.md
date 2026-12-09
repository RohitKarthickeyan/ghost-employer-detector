# Limitations

State these in any writeup, demo, or user-facing surface.

---

**Name matching is imperfect.** DBA variants, misspellings, post-merger renames. A null
conversion ratio can mean a failed join or an absence of petitions, and **the two are not
distinguishable from the data**. `ambiguous_name_keys` (distinct FEIN last-4 > 1 on one key)
identifies known collisions but not misses.

**Registry coverage may be partial and biased.** If only a stratified queue gets looked up,
officer-network counts undercount and small-track scenarios are unavailable outside that set.
An unqueried employer scores low by default. **That is a coverage gap, not a clean result.**

The current scrape covers all 10,509 employers rather than a stratified subset, so this
limitation is inactive for this dataset. It applies again the moment anyone scopes a partial
queue.

**Zero adjudication is a confounded validation proxy.** With no labeled ground truth, the
only way to test whether a new signal discriminates is to check it against hub absence or a
zero conversion ratio. But that proxy is contaminated by exactly the failure in the first
bullet: an employer missing from the hub may have no petitions, or may simply have failed to
join. Large employers join more reliably, so **any signal correlated with size will look
artificially good or artificially bad** against this proxy.

Signals that appear *anti*-correlated with ghost-ness (self-attested dependency, worksite
dispersion) are partly measuring "big enough to join." Treat proxy-validated lift as
directional, never as accuracy.

**One wage snapshot across multiple years.** Mitigated by restricting wage-gap signal to
FY2025+ filings, not eliminated.

**State-level wages lose metro granularity.** Austin and DFW real wages exceed the Texas
median, so legitimate employers there look like they underpay.

**Address parsing is heuristic.** No suite token correlates with residential use but does not
establish it.

**Conversion ratios are timing-sensitive** even inside the aligned window.

**Multi-tenancy allowlisting is a human step that has not happened.** `graph_hub_attributes`
exists to support it, but until someone reviews the top clusters, address and phone clusters
should not carry scoring weight.

**The output is investigative prioritization, not an accusation.** CRITICAL means the public
record contains contradictions worth a human examining. That is the honest claim and the only
one the data supports.
