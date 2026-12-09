# GRAIN: one shared attribute value, (attr_slot, attr_value). Not employer grain.
# Gates only (allowlisted, suppresses_*), never points. Trap 11; trap 13 is why the curated
# declines below exist. Ported from foundry-repo multitenancy_allowlist.py, which holds the
# full reasoning and measurements behind each constant and curated note.
import polars as pl

from pipeline.graph import (MAX_SHARED_ATTRIBUTE_DEGREE, POC_FAMILY, attribute_values,
                            filing_attributes, poc_attribute_values)

ALLOWLIST_MIN_DEGREE = 2
FIRM_NAME_SLOTS = ["lawfirm_name", "preparer_business"]
PRACTICE_AGENT_COOCCURRENCE = 0.90
BRAND_MIN_SHARE = 0.60
BRAND_MIN_EXCLUSIVITY = 0.50
BRAND_MIN_MEMBERS = 3
BRAND_MIN_TOKEN_CHARS = 3

GI, RC = "genuine_infrastructure", "review_candidate"
# (attr_slot, attr_value, class, verdict, distinct_suites, note); review_candidate is a hard override.
CURATED_REVIEW = [
    ("employer_address", "5005 W ROYAL LN|IRVING|75063", "office_building", GI, 32,
     "25 employers across 32 distinct suite numbers in the 100-300 range; small-suite "
     "office park on the Irving corridor, each tenant its own leased office"),
    ("employer_address", "5005 W ROYAL LANE|IRVING|75063", "office_building", GI, 20,
     "same building as 5005 W ROYAL LN, spelling variant; 15 employers, 20 suites"),
    ("employer_address", "2300 VALLEY VIEW LN|IRVING|75062", "office_building", GI, 25,
     "20 employers, 25 distinct suites spread over floors 2 to 10"),
    ("employer_address", "1333 CORPORATE DR|IRVING|75038", "office_building", GI, 18,
     "18 employers, 18 distinct suites, one each"),
    ("employer_address", "1300 W WALNUT HILL LN|IRVING|75038", "office_building", GI, 23,
     "15 employers, 23 distinct suites"),
    ("employer_address", "1303 W WALNUT HILL LN|IRVING|75038", "office_building", GI, 18,
     "13 employers, 18 distinct suites"),
    ("employer_address", "1200 W WALNUT HILL LN|IRVING|75038", "office_building", GI, 14,
     "13 employers, 14 distinct suites on floors 10 to 38; multi-storey tower"),
    ("employer_address", "12100 FORD RD|FARMERS BRANCH|75234", "office_building", GI, 16,
     "14 employers, 16 distinct suites in two lettered wings"),
    ("employer_address", "4425 W AIRPORT FWY|IRVING|75062", "office_building", GI, 17,
     "14 employers, 17 distinct suites over five floors"),
    ("employer_address", "8105 RASOR BLVD|PLANO|75024", "office_building", GI, 16,
     "14 employers, 16 distinct suites"),
    ("employer_address", "8105 RASOR BOULEVARD|PLANO|75024", "office_building", GI, 13,
     "same building as 8105 RASOR BLVD, spelling variant; 11 employers, 13 suites"),
    ("employer_address", "2727 LYNDON B JOHNSON FWY|FARMERS BRANCH|75234", "office_building", GI, 16,
     "13 employers, 16 distinct suites over nine floors"),
    ("employer_address", "2727 LBJ FREEWAY|FARMERS BRANCH|75234", "office_building", GI, 12,
     "same building as 2727 LYNDON B JOHNSON FWY, abbreviated variant; 12 employers, "
     "12 suites"),
    ("employer_address", "1500 S DAIRY ASHFORD RD|HOUSTON|77077", "office_building", GI, 13,
     "13 employers, 13 distinct suites, one each"),
    ("employer_address", "6201 BONHOMME RD|HOUSTON|77036", "office_building", GI, 15,
     "11 employers, 15 distinct suites across the north and south wings"),
    ("employer_address", "4100 SPRING VALLEY RD|DALLAS|75244", "office_building", GI, 13,
     "11 employers, 13 distinct suites"),
    ("employer_address", "8751 COLLIN MCKINNEY PKWY|MCKINNEY|75070", "office_building", GI, 10,
     "11 employers, 10 distinct suites over six floors"),
    ("employer_address", "5851 LEGACY CIRCLE|PLANO|75024", "office_building", GI, 8,
     "11 employers, 8 distinct suites and floors at Shops at Legacy"),
    ("employer_address", "7950 LEGACY DRIVE|PLANO|75024", "office_building", GI, 11,
     "12 employers, 11 distinct suites, 6 NAICS sectors, no representation value shared "
     "by more than a quarter of the tenants"),
    ("employer_address", "5700 TENNYSON PARKWAY|PLANO|75024", "office_building", GI, 12,
     "17 employers, 12 distinct suites and floors, 4 NAICS sectors, most concentrated "
     "law firm covers 3 of 17"),
    ("employer_address", "11801 DOMAIN BLVD|AUSTIN|78758", "office_building", GI, 0,
     "9 employers, 6 NAICS sectors, no representation value on more than 1 of them; "
     "Domain campus tower"),
    ("employer_address", "1200 SMITH STREET|HOUSTON|77002", "office_building", GI, 0,
     "8 employers, 6 NAICS sectors, downtown Houston tower"),
    ("employer_address", "24 GREENWAY PLAZA|HOUSTON|77046", "office_building", GI, 0,
     "8 employers, 5 NAICS sectors, Greenway Plaza tower"),
    ("employer_address", "2700 POST OAK BLVD|HOUSTON|77056", "office_building", GI, 0,
     "6 employers, 4 NAICS sectors, Galleria tower"),
    ("employer_address", "1606 HEADWAY CIRCLE|AUSTIN|78754", "office_building", GI, 0,
     "7 employers, 4 NAICS sectors, most concentrated representation value covers 1"),
    ("employer_address", "6671 SOUTHWEST FWY|HOUSTON|77074", "office_building", GI, 0,
     "8 employers, 4 NAICS sectors, no shared representation"),
    ("employer_address", "5900 BALCONES DRIVE|AUSTIN|78731", "virtual_office", GI, 18,
     "26 employers, 18 distinct suites whose numbers run to 8164, 13174, 21036 and "
     "25553 in a low-rise building; mailbox numbering, not suites. 8 NAICS sectors and "
     "25 different law firms and preparers across 26 employers, so no shared facilitator"),
    ("employer_address", "5900 BALCONES DR|AUSTIN|78731", "virtual_office", GI, 11,
     "same provider as 5900 BALCONES DRIVE, abbreviated variant; 12 employers, mailbox "
     "numbers to 15077"),
    ("employer_address", "7460 WARREN PARKWAY|FRISCO|75034", "virtual_office", GI, 8,
     "13 employers all in SUITE 100, distinguished only by mailbox numbers written into "
     "the suite field (SUITE 100 - #3978, SUITE 100/6153, OFFICE #173); serviced-office "
     "provider"),
    ("employer_address", "7460 WARREN PKWY|FRISCO|75034", "virtual_office", GI, 4,
     "same provider as 7460 WARREN PARKWAY, abbreviated variant; 13 employers, all "
     "SUITE 100"),
    ("employer_address", "722 E WHEATLAND RD|DUNCANVILLE|75116", "", RC, 10,
     "17 employers in consecutively odd-numbered suites 101 through 119 of one "
     "strip building; 100 percent NAICS 54; every filing carries NO attorney and NO "
     "preparer, so there is no representation diversity to argue multi-tenancy from; "
     "entity names are a buzzword series (ROBOTICS, AUGMENTED REALITY, MACHINE "
     "INTELLIGENCE, RPA, QUANTUM, 3D, BLOCKCHAIN, METAVERSE TECHNOLOGIES LLC). "
     "Government records contradict the multi-tenancy reading; a human should look"),
    ("employer_address", "559 W WHEATLAND RD|DUNCANVILLE|75116", "", RC, 7,
     "13 employers in suites 101 through 113 of a second building on the adjacent "
     "street, same 100 percent NAICS 54, same absence of any attorney or preparer, and "
     "the same buzzword naming series including the 121-filing employer that also "
     "appears at 722 E WHEATLAND RD. Reviewed together with it"),
    ("employer_address", "2601 LITTLE ELM PKWY|LITTLE ELM|75068", "", RC, 18,
     "17 employers, 100 percent NAICS 54, ZERO of them file only once and the median is "
     "21 filings, at a small-town address whose suite numbers run to four digits. High "
     "representation diversity argues for multi-tenancy, the filing density argues "
     "against. Not allowlisted on an unresolved conflict"),
    ("employer_address", "7300 STATE HIGHWAY 121|MCKINNEY|75070", "", RC, 3,
     "18 employers, but the 8 raw suite strings collapse to 3 real suites and 14 of the "
     "18 are in SUITE 300 alone. Shared-suite occupancy, not a building. Representation "
     "is highly diverse (18 employers, 18 law firms), which argues against coordination, "
     "so this is a candidate rather than a finding"),
    ("employer_address", "320 DECKER DRIVE|IRVING|75062", "", RC, 8,
     "14 employers but only 8 carry any suite at all and one is a private mailbox "
     "(PMB. #1). Insufficient evidence of separate tenancies to allowlist"),
    ("employer_address", "6010 W SPRING CREEK PKWY|PLANO|75024", "", RC, 8,
     "11 employers, only 6 carry a suite. Insufficient evidence of separate tenancies"),
    ("employer_address", "2591 DALLAS PARKWAY|FRISCO|75034", "", RC, 1,
     "12 employers, every one in SUITE 300. One suite is not multi-tenancy"),
    ("employer_address", "6800 WEISKOPF AVE|MCKINNEY|75070", "", RC, 2,
     "12 employers across only 2 real suites (130 and 150)"),
    ("employer_address", "6800 WEISKOPF AVENUE|MCKINNEY|75070", "", RC, 1,
     "spelling variant of 6800 WEISKOPF AVE; 11 employers, SUITE 150 only"),
    ("employer_address", "6136 FRISCO SQUARE BLVD|FRISCO|75034", "", RC, 3,
     "13 employers, effectively SUITE 400 with a mailbox number written inside it "
     "(SUITE 400, #428). Reads as a serviced office but the evidence is thinner than at "
     "7460 WARREN PARKWAY, so it is not allowlisted"),
    ("employer_phone", "9494879500", "", RC, 0,
     "11 healthcare entities on one phone, 9 of which file exactly once, all "
     "represented by a single attorney, named as a nature-word series (Tree City, Sweet "
     "Bay, Canary Bend, Powderhorn Mountain Healthcare). One-entity-per-facility is a "
     "normal structure in skilled nursing AND a normal shell structure, and LCA alone "
     "cannot separate them. Not allowlisted"),
    # Trap 13: corporate_family fired on name-key typos (decision 007).
    ("employer_address", "8668 JOHN HICKMAN PARKWAY|FRISCO|75034", "", RC, 0,
     "rule_corporate_family allowlisted this on brand_share 0.667, but the 4 MYTHRI-token "
     "keys are ONE company plus 3 misspellings of its own name (MYTHRI CONSULTING LLC at "
     "152 filings, plus LLCC, CONSUTING and ONSULTING at 1 filing each, all on one phone "
     "and all self-prepared). It contributes one occupant, not four. The other 2 "
     "occupants are unrelated NAICS 54 staffing companies whose cluster edge the "
     "allowlist would delete as collateral. The wider address, before normalization "
     "splits the JON HICKMAN typo off, carries 10 keys: 5 MYTHRI variants plus Siri Data "
     "Analytics, TECHNOVERA, QCENTRIO, TECHSARA and Bython Media, 100 percent NAICS 54, "
     "most with no attorney and no preparer. That is the 722 E WHEATLAND RD shape, which "
     "was declined. Declined for the same reason"),
    ("employer_phone", "6265314594", "", RC, 0,
     "rule_corporate_family allowlisted this on brand_share 1.0, but WEST is a direction, "
     "not a brand. The 4 employers are West Lake Distro (Addison), West Ocean Distro and "
     "West Ocean Inc (Richardson) and West Sea Inc (Houston): three cities, four distinct "
     "street addresses, NO shared address at all, joined only by a single phone whose 626 "
     "area code is Los Angeles County. A corporate family that shares a switchboard "
     "shares a building; this one shares nothing else. Declined"),
]

COLUMNS = ["allowlist_key", "link_type", "attr_slot", "attr_value", "family", "employer_count",
           "allowlisted", "allowlist_class", "allowlist_basis", "review_verdict", "allowlist_reason",
           "rule_volume_practice", "rule_practice_agent", "rule_corporate_family",
           "suppresses_cluster_signal", "suppresses_graph_edge", "firm_cooccurrence", "value_filings",
           "brand_token", "brand_members", "brand_statewide_employers", "brand_share", "brand_exclusivity",
           "curated_distinct_suites", "curated_entry_stale"]


def _flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def _s(c):
    return (pl.col(c) if isinstance(c, str) else c).cast(pl.String)


def multitenancy_allowlist(lca, poc):
    key = ["attr_slot", "attr_value"]
    attrs = pl.concat([attribute_values(lca), poc_attribute_values(poc, lca)])
    deg = (attrs.group_by("link_type", *key, "family").agg(employer_count=pl.col("employer_name_key").n_unique())
           .filter(pl.col("employer_count") >= ALLOWLIST_MIN_DEGREE))
    rep = pl.col("family") == "representation"
    over_cap = pl.col("employer_count") > MAX_SHARED_ATTRIBUTE_DEGREE

    # Practice agent: share of the value's filings that also name a volume firm on the same row.
    firm_values = deg.filter(rep & over_cap & pl.col("attr_slot").is_in(FIRM_NAME_SLOTS)).select(key)
    fa = filing_attributes(lca)
    firm_cases = fa.join(firm_values, on=key).select("CASE_NUMBER").unique()
    cooc = (fa.with_columns(firm=pl.col("CASE_NUMBER").is_in(firm_cases["CASE_NUMBER"].implode()).cast(pl.Int64))
            .group_by(key).agg(value_filings=pl.len(), value_filings_with_firm=pl.col("firm").sum())
            .with_columns(firm_cooccurrence=pl.col("value_filings_with_firm") / pl.col("value_filings")))

    # Corporate family: modal leading name token. Counts name keys (trap 13), so typos inflate it.
    tokens = (lca.select("employer_name_key").unique()
              .filter(pl.col("employer_name_key").fill_null("").str.strip_chars(" ") != "")
              .with_columns(brand_token=pl.col("employer_name_key").str.split(" ").list.first()))
    statewide = tokens.group_by("brand_token").agg(brand_statewide_employers=pl.len())
    brand = (attrs.select(*key, "employer_name_key").unique().join(tokens, on="employer_name_key")
             .group_by(*key, "brand_token").agg(brand_members=pl.len())
             .sort("brand_members", "brand_token", descending=[True, False])
             .unique(key, keep="first").join(statewide, on="brand_token"))

    curated = pl.DataFrame(CURATED_REVIEW, orient="row", schema={
        "attr_slot": pl.String, "attr_value": pl.String, "curated_class": pl.String,
        "curated_verdict": pl.String, "curated_distinct_suites": pl.Int32, "curated_note": pl.String})

    b = (deg.join(cooc, on=key, how="left").join(brand, on=key, how="left").join(curated, on=key, how="left")
         .with_columns(pl.col("value_filings", "value_filings_with_firm", "brand_members",
                              "brand_statewide_employers", "curated_distinct_suites").fill_null(0),
                       pl.col("firm_cooccurrence").fill_null(0.0),
                       pl.col("brand_token", "curated_class", "curated_verdict", "curated_note").fill_null(""))
         .with_columns(brand_share=pl.col("brand_members") / pl.col("employer_count"),
                       brand_exclusivity=pl.when(pl.col("brand_statewide_employers") > 0)
                       .then(pl.col("brand_members") / pl.col("brand_statewide_employers")).otherwise(0.0)))
    b = b.with_columns(
        rule_volume_practice=_flag(rep & over_cap),
        rule_practice_agent=_flag(rep & ~over_cap & (pl.col("firm_cooccurrence") >= PRACTICE_AGENT_COOCCURRENCE)),
        rule_corporate_family=_flag(
            pl.col("family").is_in(["physical", POC_FAMILY])
            & (pl.col("brand_share") >= BRAND_MIN_SHARE) & (pl.col("brand_exclusivity") >= BRAND_MIN_EXCLUSIVITY)
            & (pl.col("brand_members") >= BRAND_MIN_MEMBERS)
            & (pl.col("brand_token").str.len_chars() >= BRAND_MIN_TOKEN_CHARS)),
        curated_allowlisted=_flag(pl.col("curated_verdict") == GI),
        curated_declined=_flag(pl.col("curated_verdict") == RC),
    )
    rule_any = pl.max_horizontal("rule_volume_practice", "rule_practice_agent", "rule_corporate_family",
                                 "curated_allowlisted") == 1
    b = b.with_columns(allowlisted=_flag((pl.col("curated_declined") == 0) & rule_any))
    b = b.with_columns(
        allowlist_class=pl.when(pl.col("curated_declined") == 1).then(pl.lit(""))
        .when(pl.col("curated_allowlisted") == 1).then(pl.col("curated_class"))
        .when(pl.col("rule_corporate_family") == 1).then(pl.lit("corporate_family"))
        .when(pl.col("rule_volume_practice") == 1).then(pl.lit("volume_practice"))
        .when(pl.col("rule_practice_agent") == 1).then(pl.lit("practice_agent")).otherwise(pl.lit("")),
        allowlist_basis=pl.when(pl.col("allowlisted") == 0).then(pl.lit(""))
        .when(pl.col("curated_allowlisted") == 1).then(pl.lit("curated")).otherwise(pl.lit("rule")),
        review_verdict=pl.when(pl.col("curated_verdict") != "").then(pl.col("curated_verdict"))
        .when(pl.col("allowlisted") == 1).then(pl.lit(GI)).otherwise(pl.lit("unreviewed")),
        allowlist_reason=pl.when(pl.col("curated_note") != "").then(pl.col("curated_note"))
        .when(pl.col("rule_corporate_family") == 1).then(pl.concat_str(
            pl.lit("corporate family: "), _s("brand_members"), pl.lit(" of "), _s("employer_count"),
            pl.lit(" employers here open with the name token "), pl.col("brand_token"), pl.lit(", which "),
            _s("brand_statewide_employers"),
            pl.lit(" Texas employers carry in total. One economic entity, so the shared address or phone "
                   "is a restatement, not a link")))
        .when(pl.col("rule_volume_practice") == 1).then(pl.concat_str(
            pl.lit("volume representation practice: held by "), _s("employer_count"),
            pl.lit(f" employers, above the graph degree cap of {MAX_SHARED_ATTRIBUTE_DEGREE}. Every value "
                   "inspected in this degree band is a law practice or an immigration attorney. A client "
                   "book is not a ring")))
        .when(pl.col("rule_practice_agent") == 1).then(pl.concat_str(
            pl.lit("agent of an allowlisted practice: "), _s((pl.col("firm_cooccurrence") * 100).round(1)),
            pl.lit(" percent of this value's "), _s("value_filings"),
            pl.lit(" filings name an allowlisted volume practice on the same row")))
        .otherwise(pl.lit("")),
    )
    # corporate_family suppresses the cluster only; the edge between subsidiaries is real.
    b = b.with_columns(
        suppresses_cluster_signal=pl.col("allowlisted"),
        suppresses_graph_edge=_flag((pl.col("allowlisted") == 1) & (pl.col("allowlist_class") != "corporate_family")),
        allowlist_key=pl.concat_str(key, separator="::"),
        curated_entry_stale=pl.lit(0, pl.Int32),
    )
    # Curated entries that no longer match data stay visible, never silently dropped.
    stale = curated.join(deg.select(key), on=key, how="anti").select(
        allowlist_key=pl.concat_str(key, separator="::"), link_type=pl.lit(""), attr_slot="attr_slot",
        attr_value="attr_value", family=pl.lit(""), employer_count=pl.lit(0, pl.UInt32),
        allowlisted=pl.lit(0, pl.Int32), allowlist_class=pl.lit(""), allowlist_basis=pl.lit(""),
        review_verdict=pl.lit("stale_curated_entry"),
        allowlist_reason=pl.lit("curated entry no longer matches any value in clean_lca: ") + pl.col("curated_note"),
        **{c: pl.lit(0, pl.Int32) for c in ("rule_volume_practice", "rule_practice_agent", "rule_corporate_family",
                                            "suppresses_cluster_signal", "suppresses_graph_edge")},
        firm_cooccurrence=pl.lit(0.0), value_filings=pl.lit(0, pl.UInt32), brand_token=pl.lit(""),
        brand_members=pl.lit(0, pl.UInt32), brand_statewide_employers=pl.lit(0, pl.UInt32),
        brand_share=pl.lit(0.0), brand_exclusivity=pl.lit(0.0),
        curated_distinct_suites="curated_distinct_suites", curated_entry_stale=pl.lit(1, pl.Int32),
    )
    return pl.concat([b.select(COLUMNS), stale.select(COLUMNS)], how="vertical_relaxed")
