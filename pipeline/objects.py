# GRAIN: employer_objects one row per employer_id (= employer_name_key); lca_filing_objects one row per
# CASE_NUMBER, a projection of clean_lca with no aggregation. Ontology-backing; no beneficiary data.
# Ported from foundry-repo origin/master employer_objects.py, lca_filing_objects.py.
import polars as pl

c = pl.col
BLANK_TO_EMPTY = ["legal_entity_name", "entity_status", "right_to_transact", "state_of_formation", "registered_agent",
                  "sos_file_number", "employer_address", "employer_zip", "naics_code", "component_edge_types",
                  "employer_poc_name", "employer_poc_job_title"]


def employer_objects(scored, base, sos, graph, poc):
    k = "employer_name_key"
    df = (scored
          .join(base.select(k, "employer_address", "employer_zip", "naics_code", "distinct_cases", "last_filing_date",
                            "distinct_soc", "distinct_job_titles", "distinct_worksite_states", "avg_wage_annual",
                            "avg_prevailing_annual"),
                on=k, how="left")
          .join(sos.select(k, "legal_entity_name", "entity_status", "right_to_transact", "state_of_formation",
                           "formation_date", "registered_agent", "officer_count", "sos_file_number"), on=k, how="left")
          .join(graph.select(k, "component_edge_types", "component_link_type_count", "peer_count_any"), on=k, how="left")
          .join(poc.select(k, "employer_poc_name", "employer_poc_job_title", "employer_poc_as_of_date"), on=k, how="left")
          .with_columns(c(x).fill_null("") for x in BLANK_TO_EMPTY))
    return df.select(
        c(k).alias("employer_id"), k,
        "employer_name", "employer_address", "employer_city", "employer_state", "employer_zip", "naics_sector",
        "naics_code", "employer_poc_name", "employer_poc_job_title", "employer_poc_as_of_date",
        "risk_score", "risk_tier", "score_reasons", "signal_count", "track",
        "filing_count", "distinct_cases", "first_filing_date", "last_filing_date", "distinct_soc",
        "distinct_job_titles", "distinct_worksite_states", "avg_wage_annual", "avg_prevailing_annual",
        "in_uscis_hub", "conversion_ratio", "adjudicated_all", "adjudicated_matched",
        "sos_outcome", "sos_evidence_usable", "formation_date_reliable", "legal_entity_name", "entity_status",
        "right_to_transact", "state_of_formation", "formation_date", "registered_agent", "officer_count",
        "sos_file_number",
        "component_id", "component_size", "component_reviewable", "component_drawable", "component_zero_adjudicated",
        "component_edge_types", "component_link_type_count", "peer_count_any",
        "gated_address_cluster", "gated_phone_cluster", "gated_representation_cluster", "ungated_max_cluster",
        "shared_officer", "max_officer_degree", "shared_registered_agent", "registered_agent_degree",
        "gated_poc_cluster", "gated_poc_email_cluster", "gated_poc_person_cluster", "ungated_poc_cluster",
        "poc_distinct_persons", "poc_address_differs_from_employer",
        "h1b_dependent", "willful_violator",
    )


def _trimmed(x):
    t = c(x).str.strip_chars(" ")
    return pl.when(t.str.len_chars() > 0).then(t)


def lca_filing_objects(lca, poc):
    name = pl.concat_str([_trimmed(f"EMPLOYER_POC_{p}_NAME") for p in ("FIRST", "MIDDLE", "LAST")],
                         separator=" ", ignore_nulls=True)
    by_case = poc.select("CASE_NUMBER", employer_poc_name=pl.when(name.str.len_chars() > 0).then(name),
                         employer_poc_job_title=_trimmed("EMPLOYER_POC_JOB_TITLE"))
    return lca.join(by_case, on="CASE_NUMBER", how="left").select(
        c("CASE_NUMBER").alias("case_number"), c("employer_name_key").alias("employer_id"),
        c("CASE_STATUS").alias("case_status"), c("VISA_CLASS").alias("visa_class"),
        "filing_date", "decided_date", "employment_start_date", "fy",
        c("JOB_TITLE").alias("job_title"), c("SOC_CODE").alias("soc_code"), "soc_base",
        c("SOC_TITLE").alias("soc_title"), c("PW_WAGE_LEVEL").alias("pw_wage_level"),
        "wage_from_annual", "prevailing_wage_annual", "known_wage_unit", c("WAGE_UNIT_OF_PAY").alias("wage_unit_of_pay"),
        "positions_total", "n_new_employment", "n_change_employer", c("FULL_TIME_POSITION").alias("full_time_position"),
        c("WORKSITE_CITY").alias("worksite_city"), c("WORKSITE_STATE").alias("worksite_state"),
        "n_worksite_locations", "n_worksite_workers", c("SECONDARY_ENTITY").alias("secondary_entity"),
        c("SECONDARY_ENTITY_BUSINESS_NAME").alias("secondary_entity_name"),
        "employer_poc_name", "employer_poc_job_title",
        c("AGENT_ATTORNEY_EMAIL_ADDRESS").alias("attorney_email"), c("LAWFIRM_NAME_BUSINESS_NAME").alias("lawfirm_name"),
        c("PREPARER_EMAIL").alias("preparer_email"), c("PREPARER_BUSINESS_NAME").alias("preparer_business_name"),
        c("H_1B_DEPENDENT").alias("h1b_dependent"), c("WILLFUL_VIOLATOR").alias("willful_violator"),
        "source_file_fy", "source_file_quarter",
    )
