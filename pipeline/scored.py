# GRAIN: employer; one row per employer_name_key, equals employer_base.
# The only place points, weights and tiers live (decision 004). Ported from foundry-repo origin/master
# employer_scored.py; measurements behind each constant are in that file and decisions 008-017, 020.
import polars as pl

from pipeline.graph import MAX_SHARED_ATTRIBUTE_DEGREE, attribute_values, poc_attribute_values

USCIS_WINDOW_END = pl.date(2025, 9, 30)  # bump whenever USCIS data is refreshed
BURST_HIGH = 0.70  # measured, large track only
BURST_EXTREME = 0.90
LOW_CONVERSION = 0.25  # measured: below large-track p10
BELOW_MARKET_SHARE = 0.50
LEVEL1_SENIOR_SHARE = 0.25
WAGE_AT_FLOOR_SHARE = 0.90  # chosen
WAGE_ABOVE_MARKET_CREDIT = -10  # chosen, the only negative weight
CLUSTER_MIN_PHYSICAL = 3
CLUSTER_MIN_REPRESENTATION = 5
CLUSTER_MIN_POC = 3  # decision 015
SHARED_OFFICER_MIN = 3  # decision 012
SHARED_OFFICER_MAX = MAX_SHARED_ATTRIBUTE_DEGREE
COMPONENT_MIN_SIZE = 3
DISPERSION_MIN_STATES = 3  # conjunction input only
TEMPLATE_INDEX = 0.60
FORMED_WITHIN_DAYS = 548  # 18 months
INTRINSIC, RELATIONAL, CONTEXT, EXCULPATORY = "intrinsic", "relational", "context", "exculpatory"
REQUIRE_INTRINSIC_FOR_QUEUE = True
TIER_CRITICAL, TIER_HIGH, TIER_MEDIUM = 55, 45, 35  # decision 010

c = pl.col


def _large_track_rules():
    return [
        ("burst_extreme", 20, INTRINSIC, c("beh_burst_share") >= BURST_EXTREME),
        ("burst_high", 12, INTRINSIC, (c("beh_burst_share") >= BURST_HIGH) & (c("beh_burst_share") < BURST_EXTREME)),
        ("absent_from_uscis_hub", 15, INTRINSIC,
         (c("in_uscis_hub") == 0) & c("first_filing_date").is_not_null() & (c("first_filing_date") <= USCIS_WINDOW_END)),
        # is_not_null is trap 14: a null ratio is undefined, not the worst ratio (decision 011).
        ("low_conversion_ratio", 12, INTRINSIC,
         (c("in_uscis_hub") == 1) & c("conversion_ratio").is_not_null() & (c("conversion_ratio") <= LOW_CONVERSION)),
        ("wages_at_prevailing_floor", 8, INTRINSIC, c("pct_wage_at_floor") >= WAGE_AT_FLOOR_SHARE),
        ("wages_below_market", 8, INTRINSIC, c("pct_below_market") >= BELOW_MARKET_SHARE),
        ("level1_on_senior_titles", 8, INTRINSIC, c("pct_level1_senior_title") >= LEVEL1_SENIOR_SHARE),
        ("address_cluster", 10, RELATIONAL, c("gated_address_cluster") >= CLUSTER_MIN_PHYSICAL),
        ("phone_cluster", 8, RELATIONAL, c("gated_phone_cluster") >= CLUSTER_MIN_PHYSICAL),
        ("representation_cluster", 8, RELATIONAL, c("gated_representation_cluster") >= CLUSTER_MIN_REPRESENTATION),
        ("component_zero_adjudicated", 10, RELATIONAL, c("component_zero_adjudicated") == 1),
        ("shared_poc", 10, RELATIONAL, c("gated_poc_cluster") >= CLUSTER_MIN_POC),
        ("template_filings", 5, INTRINSIC,
         (c("duplication_evaluable") == 1) & (c("title_template_index") >= TEMPLATE_INDEX)),
        ("dispersed_worksites_with_cluster", 5, RELATIONAL, c("dispersion_conjunction") == 1),
    ]


def _both_track_rules():
    # Contradictions, not statistical patterns, so they ignore the track split (decision 009, trap 15).
    return [
        ("filed_before_registration", 40, INTRINSIC, c("flag_filed_before_sos_registration") == 1),
        ("lottery_ticket_withdrawals", 8, INTRINSIC, c("beh_lottery_ticket_pattern") == 1),
        # pct_bls_matched > 0 stops missing BLS coverage earning the credit (trap 14 backwards).
        ("wages_above_market", WAGE_ABOVE_MARKET_CREDIT, EXCULPATORY,
         (c("pct_bls_matched") > 0.0) & (c("pct_wage_at_floor") == 0.0) & (c("pct_below_market") == 0.0)),
    ]


def _small_track_rules():
    return [
        ("formed_within_18m_of_first_filing", 15, INTRINSIC, c("formed_within_18m") == 1),
        ("registry_inactive", 15, INTRINSIC, c("flag_sos_inactive") == 1),
        ("no_right_to_transact", 12, INTRINSIC, (c("flag_no_right_to_transact") == 1) & (c("flag_sos_inactive") == 0)),
        ("absent_from_registry", 12, INTRINSIC,
         (c("flag_sos_not_found") == 1) & (c("sos_outcome") == "no_search_result")),  # decision 013
        ("registry_identity_unconfirmed", 4, CONTEXT, (c("flag_sos_not_found") == 1) & (c("sos_outcome") == "fein_mismatch")),
        ("no_officers_on_record", 8, INTRINSIC, c("flag_no_officers_on_record") == 1),
        ("address_cluster", 12, RELATIONAL, c("gated_address_cluster") >= CLUSTER_MIN_PHYSICAL),
        ("phone_cluster", 10, RELATIONAL, c("gated_phone_cluster") >= CLUSTER_MIN_PHYSICAL),
        ("representation_cluster", 10, RELATIONAL, c("gated_representation_cluster") >= CLUSTER_MIN_REPRESENTATION),
        ("component_zero_adjudicated", 12, RELATIONAL, c("component_zero_adjudicated") == 1),
        ("shared_officer", 10, RELATIONAL, c("shared_officer") == 1),
        ("shared_poc", 10, RELATIONAL, c("gated_poc_cluster") >= CLUSTER_MIN_POC),
        ("dispersed_worksites_with_cluster", 5, RELATIONAL, c("dispersion_conjunction") == 1),
    ]


TRACKS = [("large", _large_track_rules), ("small", _small_track_rules), ("common", _both_track_rules)]


def all_rule_names():
    return {name for _, rules in TRACKS for name, *_ in rules()}


def _flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def _apply(prefix, rules):
    on = pl.lit(True) if prefix == "common" else c("track") == prefix
    for name, _, kind, _ in rules:
        if kind not in (INTRINSIC, RELATIONAL, CONTEXT, EXCULPATORY):
            raise ValueError(f"rule {name!r} has unknown evidence kind {kind!r}")
    hit = [(name, pts, kind, on & cond.fill_null(False)) for name, pts, kind, cond in rules]
    return [
        pl.sum_horizontal(pl.when(h).then(pts).otherwise(0) for _, pts, _, h in hit).cast(pl.Int32).alias(f"{prefix}_points"),
        pl.sum_horizontal(pl.when(h).then(pts).otherwise(0) for _, pts, k, h in hit if k == INTRINSIC)
        .cast(pl.Int32).alias(f"{prefix}_intrinsic"),
        pl.concat_str([pl.when(h).then(pl.lit(f"{n} ({p:+d})")) for n, p, _, h in hit], separator="; ", ignore_nulls=True)
        .fill_null("").alias(f"{prefix}_reasons"),
    ]


ZERO_INT = ["in_uscis_hub", "beh_lottery_ticket_pattern", "duplication_evaluable", "sos_evidence_usable",
            "formation_date_reliable", "flag_sos_not_found", "flag_sos_inactive", "flag_no_right_to_transact",
            "flag_no_officers_on_record", "flag_filed_before_sos_registration", "shared_officer",
            "component_reviewable", "component_converged", "component_size", "component_adjudicated",
            "distinct_worksite_states"]
# Coalesce to 0.0 only for >= rules and the guarded credit; conversion_ratio stays null (trap 14).
ZERO_FLOAT = ["beh_burst_share", "title_template_index", "pct_wage_at_floor", "pct_below_market",
              "pct_level1_senior_title", "pct_bls_matched"]
ONE = ["gated_address_cluster", "gated_phone_cluster", "gated_representation_cluster", "gated_poc_cluster"]


def score(df):
    """Rules, points and tiers on the assembled feature frame."""
    df = df.with_columns(
        *(c(x).fill_null(0) for x in ZERO_INT), *(c(x).fill_null(0.0) for x in ZERO_FLOAT),
        *(c(x).fill_null(1) for x in ONE), c("sos_outcome").fill_null(""),
    ).with_columns(
        component_zero_adjudicated=_flag((c("component_reviewable") == 1) & (c("component_converged") == 1)
                                         & (c("component_size") >= COMPONENT_MIN_SIZE) & (c("component_adjudicated") == 0)),
        formed_within_18m=_flag((c("formation_date_reliable") == 1)
                                & (c("first_filing_date") - c("formation_date")).dt.total_days()
                                .is_between(0, FORMED_WITHIN_DAYS).fill_null(False)),
        dispersion_conjunction=_flag((c("distinct_worksite_states") >= DISPERSION_MIN_STATES)
                                     & ((c("gated_address_cluster") >= CLUSTER_MIN_PHYSICAL)
                                        | (c("gated_phone_cluster") >= CLUSTER_MIN_PHYSICAL))),
    )
    df = df.with_columns(*(e for p, rules in TRACKS for e in _apply(p, rules())))
    reasons = [pl.when(c(f"{p}_reasons") != "").then(c(f"{p}_reasons")) for p in ("common", "large", "small")]
    df = df.with_columns(
        raw_points=(c("large_points") + c("small_points") + c("common_points")).cast(pl.Int32),
        intrinsic_points=(c("large_intrinsic") + c("small_intrinsic") + c("common_intrinsic")).cast(pl.Int32),
        score_reasons=pl.concat_str(reasons, separator="; ", ignore_nulls=True).fill_null(""),
    ).with_columns(
        risk_score=c("raw_points").clip(0, 100),
        score_capped=_flag(c("raw_points") > 100),
        has_intrinsic_evidence=_flag(c("intrinsic_points") > 0),
    )
    return df.with_columns(
        # Queue gate first: no intrinsic evidence, no case, whatever the relational score.
        risk_tier=pl.when(REQUIRE_INTRINSIC_FOR_QUEUE & (c("has_intrinsic_evidence") == 0)).then(pl.lit("LOW"))
        .when(c("risk_score") >= TIER_CRITICAL).then(pl.lit("CRITICAL"))
        .when(c("risk_score") >= TIER_HIGH).then(pl.lit("HIGH"))
        .when(c("risk_score") >= TIER_MEDIUM).then(pl.lit("MEDIUM")).otherwise(pl.lit("LOW")),
        gated_out_no_intrinsic=_flag((c("has_intrinsic_evidence") == 0) & (c("risk_score") >= TIER_MEDIUM)),
        signal_count=pl.when(c("score_reasons") == "").then(0)
        .otherwise(c("score_reasons").str.split("; ").list.len()).cast(pl.Int32),
    )


def _gate(av, allow):
    # Allowlisted values count as degree 1, not dropped, so the employer keeps its row (trap 11).
    return av.join(allow.select("attr_slot", "attr_value", "employer_count", "allowlisted"),
                   on=["attr_slot", "attr_value"], how="left").with_columns(
        degree=c("employer_count").fill_null(1).cast(pl.Int64), allowed=c("allowlisted").fill_null(0),
    ).with_columns(open_degree=pl.when(c("allowed") == 0).then(c("degree")).otherwise(1))


def _max_open(cond):
    return pl.when(cond).then(c("open_degree")).otherwise(1).max()


def _degree(sos, key, out):
    return sos.filter(c(key).is_not_null() & (c(key).str.strip_chars(" ") != "")).group_by(key).agg(
        c("employer_name_key").n_unique().cast(pl.Int64).alias(out))


def _shared(deg):
    return _flag((deg >= SHARED_OFFICER_MIN) & (deg <= SHARED_OFFICER_MAX))


def employer_scored(base, usc, graph, beh, dup, sos, allow, lca, poc, pocf):
    gated = _gate(attribute_values(lca), allow).group_by("employer_name_key").agg(
        gated_address_cluster=_max_open(c("attr_slot") == "employer_address"),
        gated_phone_cluster=_max_open(c("attr_slot") == "employer_phone"),
        gated_representation_cluster=_max_open(c("family") == "representation"),
        ungated_max_cluster=c("degree").max(),
    )
    # MAX of email and person, never the sum: two views of one relationship (decision 015).
    gated_poc = _gate(poc_attribute_values(poc, lca), allow).group_by("employer_name_key").agg(
        gated_poc_cluster=_max_open(c("attr_slot").is_in(["poc_email", "poc_person"])),
        gated_poc_email_cluster=_max_open(c("attr_slot") == "poc_email"),
        gated_poc_person_cluster=_max_open(c("attr_slot") == "poc_person"),
        ungated_poc_cluster=c("degree").max(),
    )
    officers = (sos.filter(c("sos_officer_key_list").is_not_null() & (c("sos_officer_key_list").str.strip_chars(" ") != ""))
                .select("employer_name_key", officer=c("sos_officer_key_list").str.split("|")).explode("officer", empty_as_null=False)
                .filter(c("officer").str.strip_chars(" ") != ""))
    officer = (officers.join(_degree(officers, "officer", "officer_degree"), on="officer", how="left")
               .group_by("employer_name_key").agg(max_officer_degree=c("officer_degree").max())
               .with_columns(shared_officer=_shared(c("max_officer_degree"))))
    # Registered agent: context only, zero points (decision 012).
    agent = sos.select("employer_name_key", "sos_registered_agent_key").join(
        _degree(sos, "sos_registered_agent_key", "agent_degree"), on="sos_registered_agent_key", how="left").select(
        "employer_name_key", shared_registered_agent=_shared(c("agent_degree")),
        registered_agent_degree=c("agent_degree").fill_null(0))

    df = (
        base.select("employer_name_key", "employer_name", "employer_city", "employer_state", "naics_sector", "track",
                    "filing_count", "first_filing_date", "pct_wage_at_floor", "pct_below_market",
                    "pct_level1_senior_title", "pct_bls_matched", "distinct_worksite_states", "h1b_dependent",
                    "willful_violator")
        .join(usc.select("employer_name_key", "in_uscis_hub", "conversion_ratio", "adjudicated_all",
                         "adjudicated_matched"), on="employer_name_key", how="left")
        .join(graph.select("employer_name_key", "component_id", "component_size", "component_reviewable",
                           "component_drawable", "component_converged", "component_adjudicated"),
              on="employer_name_key", how="left")
        .join(beh.select("employer_name_key", "beh_burst_share", "beh_lottery_ticket_pattern", "beh_pct_dependent"),
              on="employer_name_key", how="left")
        .join(dup.select("employer_name_key", "duplication_evaluable", "title_template_index"),
              on="employer_name_key", how="left")
        .join(sos.select("employer_name_key", "sos_evidence_usable", "formation_date_reliable", "formation_date",
                         "sos_outcome", "flag_sos_not_found", "flag_sos_inactive", "flag_no_right_to_transact",
                         "flag_no_officers_on_record", "flag_filed_before_sos_registration"),
              on="employer_name_key", how="left")
        .join(gated, on="employer_name_key", how="left")
        .join(gated_poc, on="employer_name_key", how="left")
        .join(pocf.select("employer_name_key", "poc_distinct_persons", "poc_address_differs_from_employer"),
              on="employer_name_key", how="left")
        .join(officer, on="employer_name_key", how="left")
        .join(agent, on="employer_name_key", how="left")
        .with_columns(
            *(c(x).fill_null(1) for x in ["ungated_max_cluster", "gated_poc_email_cluster", "gated_poc_person_cluster",
                                          "ungated_poc_cluster"]),
            *(c(x).fill_null(0) for x in ["poc_distinct_persons", "poc_address_differs_from_employer",
                                          "max_officer_degree", "shared_registered_agent",
                                          "registered_agent_degree", "component_drawable"]),
        )
    )
    return score(df).select(
        "employer_name_key", "employer_name", "employer_city", "employer_state", "naics_sector", "track",
        "filing_count", "risk_score", "risk_tier", "score_reasons", "signal_count", "score_capped",
        "large_points", "small_points", "common_points", "raw_points",
        "intrinsic_points", "has_intrinsic_evidence", "gated_out_no_intrinsic",
        "gated_address_cluster", "gated_phone_cluster", "gated_representation_cluster", "ungated_max_cluster",
        "gated_poc_cluster", "gated_poc_email_cluster", "gated_poc_person_cluster", "ungated_poc_cluster",
        "poc_distinct_persons", "poc_address_differs_from_employer", "first_filing_date",
        "component_id", "component_size", "component_reviewable", "component_drawable", "component_zero_adjudicated",
        "shared_officer", "max_officer_degree", "shared_registered_agent", "registered_agent_degree",
        "formed_within_18m", "dispersion_conjunction",
        "in_uscis_hub", "conversion_ratio", "adjudicated_all", "adjudicated_matched",
        "sos_outcome", "sos_evidence_usable", "formation_date_reliable",
        "h1b_dependent", "willful_violator", "beh_pct_dependent",
    )
