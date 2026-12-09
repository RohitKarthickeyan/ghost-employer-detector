# Architecture

Pipeline shape: **narrow, enrich, collapse, compare, score.**

```
raw lca (3 FY, ~2.4M national)
  -> clean_lca          filter TX employer + H-1B + certified   158,309   [filing grain]
  -> lca_enriched       join BLS, compute per-filing flags      158,309   [filing grain]
  === GRAIN CHANGE ===
  -> employer_base      collapse to employer                     10,509   [employer grain]
  -> employer_network   address / phone / preparer clusters      10,509
  -> employer_uscis     left join USCIS hub                      10,509
  -> employer_graph        components + graph_hub_attributes     10,509
  -> employer_duplication  title / SOC / wage template features  10,509
  -> employer_behavior     burst, withdrawal, attestation        10,509
  === MANUAL BREAK: registry scrape ===
  -> employer_sos       join registry
  -> employer_scored    flags, points, tier, explanation inputs
  -> employer_objects   app projection, exported to web/data/ghost.sqlite
```

---

## Grain

**Grain is the number one source of bugs.** It changes exactly once, at `employer_base`.
Write the grain in a comment at the top of every transform.

Most failures in pipelines like this are an employer-level statistic computed at filing
grain, or a filing-level table joined to an employer-level one silently fanning out rows.

The three feature transforms are **parallel collapses of the same filing-grain input**, not
additional grain changes. Each must emit exactly `employer_base`'s row count. The cheapest
guard is to anchor on a selected key list from `employer_base` and left join the aggregate,
which makes row-count equality structural rather than argued.

---

## Temporal alignment

Two count windows, and they are not interchangeable.

```
aligned = FY2024 + FY2025 + FY2026    -> the ONLY valid denominator against USCIS
full    = FY2024 + FY2025 + FY2026    -> anything computed from LCA alone
```

The two coincide since decision 029 but stay separate names: counting LCAs over more years
than USCIS covers drags every ratio down by whatever was filed in the extra year. Employers who filed recently look fraudulent, employers who stopped look
clean, and the ranking becomes a confident proxy for filing recency.

**One place for the window:** `pipeline/io.py` `ALIGNED_FY` and `USCIS_WINDOW_END`. `employer_behavior` keeps COMPLETE_FY (years with
all four LCA quarters) as a separate name, equal to ALIGNED today; a partial LCA year inflates
every seasonal share, so split them again if one is added.

State in a comment which window each feature uses.

---

## Units

One LCA can cover many workers via `TOTAL_WORKER_POSITIONS`. USCIS counts are per worker.
Comparing filing counts to petition counts compares different units.

Use **positions**, restricted to `NEW_EMPLOYMENT + CHANGE_EMPLOYER`, and put **adjudicated**
petitions (approvals + denials) on top rather than approvals alone.

A ghost has neither approvals nor denials. A real company with visa problems has plenty of
denials.

---

## Where the grain collapse happens locally

`prep/build_scrape_input.py` groups the narrowed CSVs on `employer_name_key` to build the
registry worklist. That is a **worklist, not a feature table**, and it does not move the
pipeline's single grain change, which happens in `pipeline/base.py` (`employer_base`).

It is useful as an independent check: it produced 10,509 keys from the same data that
`employer_base` collapsed to 10,509 rows, in a different language.

