# GRAIN: one row per check (check_name, value, expected, result). Ported from foundry-repo origin/master
# qa_checks.py; gate meanings in docs/reference/qa-gates.md. A zero count only passes alongside a nonzero
# row count and the expected column count, because an empty frame reports zero nulls.
import polars as pl

from pipeline.allowlist import ALLOWLIST_MIN_DEGREE
from pipeline.graph import MAX_COMPONENT_SIZE
from pipeline.io import ALIGNED_FY, USCIS_WINDOW_END
from pipeline.scored import all_rule_names

KEY = "employer_name_key"
MIN_FEATURE_COLUMNS = {"employer_graph": 39, "employer_duplication": 27, "employer_behavior": 26, "employer_poc": 8}
NETWORK_FEATURES = ["address_cluster_size", "phone_cluster_size", "preparer_cluster_size", "preparer_firm_cluster_size",
                    "attorney_cluster_size", "lawfirm_cluster_size", "max_cluster_size", "in_any_cluster"]
SOS_GUARANTEED_INT = ["sos_checked", "sos_matched", "sos_evidence_usable", "sos_fein_published",
                      "sos_fein_via_taxpayer_id", "sos_name_only_candidate", "sos_search_results",
                      "sos_details_retrieved", "sos_detail_refused", "sos_candidate_count", "formation_date_reliable",
                      "officer_count"]
SOS_FLAGS = ["flag_sos_not_found", "flag_sos_inactive", "flag_no_right_to_transact", "flag_no_officers_on_record",
             "flag_filed_before_sos_registration", "sos_date_contradiction_unguarded"]
CRITICAL_BAND = (5, 150)
MIN_CRITICAL_SMALL_TRACK = 1
RISK_TIERS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"]
MAX_OVERSIZED_SHARE = 0.15
MIN_REVIEWABLE_EMPLOYERS = 4425
ALLOWLIST_DECLINED = 13
ALLOWLIST_MIN_COLUMNS = 25

c = pl.col


def _row(name, value, expected, passed):
    return (name, float(value) if value is not None else None, expected, "PASS" if passed else "FAIL")


def _null_cells(df, cols):
    return int(df.select(pl.sum_horizontal(c(x).null_count() for x in cols)).item()) if cols else None


def _n(df, cond):
    return df.filter(cond).height


def _sum(df, expr):
    return int(df.select(expr.cast(pl.Int64).sum()).item() or 0)


def qa_checks(f):
    lca, enr, base, usc, net = f["clean_lca"], f["lca_enriched"], f["employer_base"], f["employer_uscis"], f["employer_network"]
    graph, hub, allow, sos = f["employer_graph"], f["graph_hub_attributes"], f["multitenancy_allowlist"], f["employer_sos"]
    scored, objects, filings, edges = f["employer_scored"], f["employer_objects"], f["lca_filing_objects"], f["employer_edges"]

    lca_rows = lca.height
    null_filing = _n(lca, c("filing_date").is_null())
    unknown_unit = _n(lca, c("known_wage_unit") == 0)
    bls_rate = enr["bls_matched"].cast(pl.Float64).mean()
    employer_rows = base.height
    uscis_rate = _n(usc, c("in_uscis_hub") == 1) / employer_rows if employer_rows else None
    ambiguous = _n(base, c("distinct_fein_last4") > 1)
    quarters = (lca.filter(c("source_file_fy").is_in([str(y) for y in ALIGNED_FY])).group_by("source_file_fy")
                .agg(q=c("source_file_quarter").n_unique())["q"].min())

    feature_rows = []
    for name in MIN_FEATURE_COLUMNS:
        df = f[name]
        cols = [x for x in df.columns if x != KEY]
        floor, nulls = MIN_FEATURE_COLUMNS[name], _null_cells(df, cols)
        feature_rows += [
            _row(f"{name}_rows", df.height, str(employer_rows), df.height == employer_rows),
            _row(f"{name}_feature_columns", len(cols), f">={floor}", len(cols) >= floor),
            _row(f"{name}_null_feature_cells", nulls, "0", df.height > 0 and len(cols) >= floor and nulls == 0),
        ]

    graph_rows = graph.height
    unconverged = _n(graph, c("component_converged").fill_null(0) != 1)
    oversized_share = _n(graph, c("component_size") > MAX_COMPONENT_SIZE) / graph_rows if graph_rows else 0.0
    reviewable = _n(graph, c("component_reviewable").fill_null(0) == 1)

    net_cols = [x for x in NETWORK_FEATURES if x in net.columns]
    net_nulls = _null_cells(net, net_cols)
    net_bad_max = (_n(net, c("max_cluster_size").is_null() | (c("max_cluster_size") < 1))
                   if "max_cluster_size" in net.columns else None)

    allow_rows, allow_cols = allow.height, allow.columns
    allow_nulls = _null_cells(allow, allow_cols)
    stale = _sum(allow, c("curated_entry_stale"))
    verdict, allowed, family, deg = c("review_verdict"), c("allowlisted"), c("family"), c("employer_count")
    keys = allow["allowlist_key"].n_unique()
    n_allow = _sum(allow, allowed)
    min_degree = allow["employer_count"].min()
    bad_flag = _n(allow, ~allowed.is_in([0, 1]))
    bad_verdict = _n(allow, ~verdict.is_in(["genuine_infrastructure", "review_candidate", "unreviewed"]))
    declined = _n(allow, verdict == "review_candidate")
    override_lost = _n(allow, (verdict == "review_candidate") & (allowed == 1))
    unexplained = _n(allow, (allowed == 1) & ((c("allowlist_class").fill_null("") == "")
                                              | (c("allowlist_reason").fill_null("") == "")))
    big_physical_by_rule = _n(allow, (family == "physical") & (deg > 25) & (allowed == 1) & (c("allowlist_basis") == "rule"))
    big_repr = _n(allow, (family == "representation") & (deg > 25))
    big_repr_open = _n(allow, (family == "representation") & (deg > 25) & (allowed == 0))

    sos_rows = sos.height
    sos_cols = [x for x in SOS_GUARANTEED_INT + SOS_FLAGS if x in sos.columns]
    sos_nulls = _null_cells(sos, sos_cols)
    sos_expected_cols = len(SOS_GUARANTEED_INT) + len(SOS_FLAGS)
    unres = _n(sos, c("sos_outcome") == "not_checked")
    sos_match_rate = sos["sos_matched"].cast(pl.Float64).mean()
    ungated = _n(sos, (c("flag_sos_not_found") == 1) & (c("sos_evidence_usable") == 0))
    unguarded = _n(sos, (c("flag_filed_before_sos_registration") == 1) & (c("formation_date_reliable") == 0))

    scored_rows = scored.height
    null_score = scored["risk_score"].null_count()
    over_100, negative = _n(scored, c("risk_score") > 100), _n(scored, c("risk_score") < 0)
    critical = _n(scored, c("risk_tier") == "CRITICAL")
    crit_small = _n(scored, (c("risk_tier") == "CRITICAL") & (c("track") == "small"))
    bad_tier = _n(scored, ~c("risk_tier").is_in(RISK_TIERS))
    unexplained_score = _n(scored, (c("risk_score") > 0) & (c("score_reasons").fill_null("") == ""))

    tiers = lambda df, n: df.group_by("risk_tier").agg(pl.len().alias(n))
    tier_mismatch = _n(tiers(scored, "s").join(tiers(objects, "o"), on="risk_tier", how="full", coalesce=True),
                       c("s").fill_null(-1) != c("o").fill_null(-1))

    edge_rows = edges.height
    edge_pk_distinct = edges["edge_id"].n_unique()
    members = pl.concat([edges.select(c("src").alias(KEY)), edges.select(c("dst").alias(KEY))]).unique()
    isolated = graph.filter(c("component_size") > 1).select(KEY).join(members, on=KEY, how="anti").height
    orphan_endpoints = members.join(graph.select(KEY), on=KEY, how="anti").height
    comp = graph.select(KEY, "component_id")
    spanning = _n(edges.select("src", "dst")
                  .join(comp.rename({KEY: "src", "component_id": "cs"}), on="src")
                  .join(comp.rename({KEY: "dst", "component_id": "cd"}), on="dst"), c("cs") != c("cd"))
    edge_bad_tier = _n(edges, ~c("edge_tier").fill_null("").is_in(["corroborated", "exclusive", "contact"]))

    filing_rows = filings.height
    filing_pk_distinct = filings["case_number"].n_unique()
    filing_orphans = filings.select("employer_id").unique().join(objects.select("employer_id"), on="employer_id",
                                                                 how="anti").height
    filing_null_cells = _null_cells(filings, ["case_number", "employer_id", "filing_date", "fy"])

    cmp = lambda df, k, p: df.select(c(k).alias(KEY), c("risk_score").alias(f"{p}score"),
                                     c("risk_tier").alias(f"{p}tier"), c("score_reasons").fill_null("").alias(f"{p}reasons"))
    content_drift = _n(cmp(scored, KEY, "s_").join(cmp(objects, "employer_id", "o_"), on=KEY, how="full", coalesce=True),
                       c("o_score").is_null() | c("s_score").is_null() | (c("o_score") != c("s_score"))
                       | (c("o_tier") != c("s_tier")) | (c("o_reasons") != c("s_reasons")))

    fired = set(scored.filter(c("score_reasons").fill_null("") != "")
                .select(c("score_reasons").str.split("; ").explode(empty_as_null=False).str.extract(r"^([a-z0-9_]+)", 1))
                .to_series().drop_nulls())
    never_fired = len(all_rule_names() - fired)
    key_sets = [set(base[KEY]), set(scored[KEY]), set(objects["employer_id"])]
    key_disagreement = len(set.union(*key_sets)) - len(set.intersection(*key_sets))
    absence_after_window = _n(scored, c("score_reasons").str.contains("absent_from_uscis_hub")
                              & c("first_filing_date").is_not_null() & (c("first_filing_date") > USCIS_WINDOW_END))

    rows = [
        _row("lca_rows", lca_rows, "120000-200000", 120000 <= lca_rows <= 200000),
        _row("lca_null_filing_date", null_filing, "0", null_filing == 0),
        _row("lca_unknown_wage_unit", unknown_unit, "0", unknown_unit == 0),
        _row("bls_join_rate", bls_rate, ">0.90", (bls_rate or 0) > 0.90),
        _row("uscis_join_rate", uscis_rate, "0.35-0.85", uscis_rate is not None and 0.35 <= uscis_rate <= 0.85),
        _row("employer_rows", employer_rows, "10000-16000", 10000 <= employer_rows <= 16000),
        _row("ambiguous_name_keys", ambiguous, "small", ambiguous < employer_rows * 0.02),
        _row("lca_quarters_per_fy", quarters, "4", (quarters or 0) == 4),
        _row("employer_grain_preserved", usc.height, str(employer_rows), usc.height == employer_rows),
        _row("employer_network_rows", net.height, str(employer_rows), net.height == employer_rows),
        _row("employer_network_feature_columns", len(net_cols), str(len(NETWORK_FEATURES)),
             len(net_cols) == len(NETWORK_FEATURES)),
        _row("employer_network_null_feature_cells", net_nulls, "0",
             net.height > 0 and len(net_cols) == len(NETWORK_FEATURES) and net_nulls == 0),
        _row("employer_network_max_cluster_lt_1", net_bad_max, "0", net.height > 0 and net_bad_max == 0),
        _row("graph_component_unconverged", unconverged, "0", graph_rows > 0 and unconverged == 0),
        _row("graph_oversized_share", round(oversized_share, 4), f"<={MAX_OVERSIZED_SHARE}",
             graph_rows > 0 and oversized_share <= MAX_OVERSIZED_SHARE),
        _row("graph_reviewable_floor", reviewable, f">={MIN_REVIEWABLE_EMPLOYERS}",
             graph_rows > 0 and reviewable >= MIN_REVIEWABLE_EMPLOYERS),
        _row("graph_hub_attribute_rows", hub.height, ">0", hub.height > 0),
        _row("allowlist_curated_entry_stale", stale, "0", allow_rows > 0 and stale == 0),
        _row("allowlist_rows", allow_rows, ">0", allow_rows > 0),
        _row("allowlist_columns", len(allow_cols), f">={ALLOWLIST_MIN_COLUMNS}", len(allow_cols) >= ALLOWLIST_MIN_COLUMNS),
        _row("allowlist_key_distinct", keys, str(allow_rows), allow_rows > 0 and keys == allow_rows),
        _row("allowlist_null_cells", allow_nulls, "0",
             allow_rows > 0 and len(allow_cols) >= ALLOWLIST_MIN_COLUMNS and allow_nulls == 0),
        _row("allowlist_min_degree", min_degree, f">={ALLOWLIST_MIN_DEGREE}",
             allow_rows > 0 and (min_degree or 0) >= ALLOWLIST_MIN_DEGREE),
        _row("allowlist_domain_violations", bad_flag + bad_verdict, "0",
             allow_rows > 0 and bad_flag == 0 and bad_verdict == 0),
        _row("allowlist_declined_entries", declined, str(ALLOWLIST_DECLINED), declined == ALLOWLIST_DECLINED),
        _row("allowlist_override_lost", override_lost, "0", declined == ALLOWLIST_DECLINED and override_lost == 0),
        _row("allowlist_entries_unexplained", unexplained, "0", n_allow > 0 and unexplained == 0),
        _row("allowlist_total", n_allow, "1400-2800", 1400 <= n_allow <= 2800),
        _row("allowlist_big_practice_open", big_repr_open, "0", big_repr > 0 and big_repr_open == 0),
        _row("allowlist_big_physical_by_rule", big_physical_by_rule, "0", allow_rows > 0 and big_physical_by_rule == 0),
        _row("employer_sos_rows", sos_rows, str(employer_rows), sos_rows == employer_rows),
        _row("employer_sos_guaranteed_columns", len(sos_cols), str(sos_expected_cols), len(sos_cols) == sos_expected_cols),
        _row("employer_sos_null_guaranteed_cells", sos_nulls, "0",
             sos_rows > 0 and len(sos_cols) == sos_expected_cols and sos_nulls == 0),
        _row("employer_sos_unresolved", unres, "0", sos_rows > 0 and unres == 0),
        _row("employer_sos_not_found_ungated", ungated, "0", sos_rows > 0 and ungated == 0),
        _row("employer_sos_date_flag_unguarded", unguarded, "0", sos_rows > 0 and unguarded == 0),
        _row("employer_sos_match_rate", sos_match_rate, "0.35-0.55",
             sos_match_rate is not None and 0.35 <= sos_match_rate <= 0.55),
        _row("employer_scored_rows", scored_rows, str(employer_rows), scored_rows == employer_rows),
        _row("null_risk_score", null_score, "0", scored_rows > 0 and null_score == 0),
        _row("score_gt_100", over_100, "0", scored_rows > 0 and over_100 == 0),
        _row("score_negative", negative, "0", scored_rows > 0 and negative == 0),
        _row("risk_tier_domain", bad_tier, "0", scored_rows > 0 and bad_tier == 0),
        _row("score_unexplained", unexplained_score, "0", scored_rows > 0 and unexplained_score == 0),
        _row("critical_count", critical, f"{CRITICAL_BAND[0]}-{CRITICAL_BAND[1]}",
             CRITICAL_BAND[0] <= critical <= CRITICAL_BAND[1]),
        _row("critical_small_track", crit_small, f">={MIN_CRITICAL_SMALL_TRACK}", crit_small >= MIN_CRITICAL_SMALL_TRACK),
        _row("objects_tier_matches_scored", tier_mismatch, "0", scored_rows > 0 and tier_mismatch == 0),
        _row("objects_content_matches_scored", content_drift, "0", scored_rows > 0 and content_drift == 0),
        _row("employer_edges_rows", edge_rows, ">0", edge_rows > 0),
        _row("employer_edges_pk_distinct", edge_pk_distinct, str(edge_rows), edge_rows > 0 and edge_pk_distinct == edge_rows),
        _row("employer_edges_isolated_in_component", isolated, "0", edge_rows > 0 and isolated == 0),
        _row("employer_edges_orphan_endpoints", orphan_endpoints, "0", edge_rows > 0 and orphan_endpoints == 0),
        _row("employer_edges_spanning_components", spanning, "0", edge_rows > 0 and spanning == 0),
        _row("employer_edges_tier_domain", edge_bad_tier, "0", edge_rows > 0 and edge_bad_tier == 0),
        _row("lca_filing_objects_rows", filing_rows, str(lca_rows), filing_rows == lca_rows),
        _row("lca_filing_objects_pk_distinct", filing_pk_distinct, str(filing_rows),
             filing_rows > 0 and filing_pk_distinct == filing_rows),
        _row("lca_filing_objects_orphans", filing_orphans, "0", filing_rows > 0 and filing_orphans == 0),
        _row("lca_filing_objects_null_key_cells", filing_null_cells, "0", filing_rows > 0 and filing_null_cells == 0),
        _row("scored_uscis_absence_after_window", absence_after_window, "0", scored_rows > 0 and absence_after_window == 0),
        _row("scored_rules_never_fired", never_fired, "0", scored_rows > 0 and never_fired == 0),
        _row("pipeline_key_agreement", key_disagreement, "0", scored_rows > 0 and key_disagreement == 0),
    ] + feature_rows
    return pl.DataFrame(rows, schema={"check_name": pl.String, "value": pl.Float64, "expected": pl.String,
                                      "result": pl.String}, orient="row")
