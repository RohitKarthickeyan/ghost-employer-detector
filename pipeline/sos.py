# GRAIN: employer; row count equals employer_base. Texas registry, FEIN-confirmed match applied upstream in prep.
# Null is not false: sos_checked=0 (never looked up) and sos_evidence_usable=0 (no answer) are never evidence.
# Flags 0, never null (trap 3); dates stay null when absent.
import polars as pl

INT_COLUMNS = [
    "sos_checked", "sos_matched", "sos_evidence_usable", "sos_fein_published", "sos_fein_via_taxpayer_id",
    "sos_name_only_candidate", "sos_search_results", "sos_details_retrieved", "sos_detail_refused",
    "sos_candidate_count", "formation_date_reliable", "officer_count",
]
STRING_COLUMNS = [
    "sos_outcome", "sos_error", "unconfirmed_candidate_name", "legal_entity_name", "dba_name",
    "formation_date_reliable_reason", "entity_status", "right_to_transact", "state_of_formation",
    "sos_file_number", "fei_number", "taxpayer_id", "registered_agent", "registered_address",
    "officer_name", "officer_names",
]
ACTIVE_STATUS = "ACTIVE"


def _flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def _text(c):
    return c.fill_null("").str.to_uppercase().str.strip_chars(" ")


def employer_sos(base, sos):
    c = pl.col
    # No dedupe: a duplicated upload must fan out and fail the grain check, not be hidden (trap 8).
    resolved = sos.select(
        "employer_name_key",
        *[c(x).cast(pl.Int32, strict=False) for x in INT_COLUMNS],
        *STRING_COLUMNS,
        formation_date=c("formation_date").str.to_date("%Y-%m-%d", strict=False),
    )
    df = base.join(resolved, on="employer_name_key", how="left").with_columns(
        *[c(x).fill_null(0) for x in INT_COLUMNS], *[c(x).fill_null("") for x in STRING_COLUMNS])
    assert df.height == base.height, "employer_sos fanned out: duplicate employer_name_key in sos_results"

    matched = c("sos_matched") == 1
    days = (c("formation_date") - c("first_filing_date")).dt.total_days()
    days = pl.when(matched & c("formation_date").is_not_null()).then(days)
    return df.with_columns(
        sos_outcome=pl.when((c("sos_checked") == 0) | (c("sos_outcome") == "")).then(pl.lit("not_checked")).otherwise(c("sos_outcome")),
        flag_sos_not_found=_flag((c("sos_matched") == 0) & (c("sos_evidence_usable") == 1)),
        flag_sos_inactive=_flag(matched & (c("entity_status") != "") & (_text(c("entity_status")) != ACTIVE_STATUS)),
        flag_no_right_to_transact=_flag(matched & (c("right_to_transact") != "") & (_text(c("right_to_transact")) != ACTIVE_STATUS)),
        flag_no_officers_on_record=_flag(matched & (c("officer_count") == 0)),
        days_lca_before_sos_registration=days,
        # the 40-point scenario fires only on a reliable formation date
        flag_filed_before_sos_registration=_flag(matched & (c("formation_date_reliable") == 1) & (days > 0)),
        sos_date_contradiction_unguarded=_flag(matched & (c("formation_date_reliable") == 0) & (days > 0)),
        sos_registered_agent_key=pl.when(matched & (c("registered_agent") != "")).then(_text(c("registered_agent"))),
        sos_officer_key_list=pl.when(matched & (c("officer_names") != "")).then(c("officer_names")),
    )
