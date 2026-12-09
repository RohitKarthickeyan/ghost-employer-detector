# GRAIN: employer_graph one row per employer (equals employer_base); employer_edges one
# unordered pair, src < dst; graph_hub_attributes one (link_type, attr_slot, attr_value).
# Features only, no scores. Ported from foundry-repo origin/master employer_graph.py.
import polars as pl

MAX_SHARED_ATTRIBUTE_DEGREE = 25
EXCLUSIVE_ATTRIBUTE_DEGREE = 3
MAX_COMPONENT_SIZE = 25
MAX_DRAWABLE_COMPONENT_SIZE = 60
MIN_DRAWABLE_CORROBORATED_SHARE = 0.5
MIN_HUB_REPORT_DEGREE = 5
POC_FAMILY = "poc"
POC_MAX_EDGE_DEGREE = EXCLUSIVE_ATTRIBUTE_DEGREE  # decision 018
FAMILY = {"address": "physical", "phone": "physical", "preparer": "representation",
          "attorney": "representation", "lawfirm": "representation", "poc": POC_FAMILY}
LINK_TYPES = list(FAMILY)
JUNK_COMPACT = [
    "", "NA", "NONE", "NULL", "NOTAPPLICABLE", "NOTAPPLICABLENA", "UNKNOWN", "NIL",
    "SAME", "SAMEASABOVE", "SELF", "NOAGENT", "NOATTORNEY", "NOPREPARER",
    "0", "00", "000", "X", "XX", "XXX", "XXXX", "TBD", "TEST",
]
WS = r"[ \t\n\x0B\f\r]"  # Java \s is ASCII-only; Rust \s would also eat NBSP


def _compact(c):
    return pl.col(c).fill_null("").str.to_uppercase().str.replace_all("[^A-Z0-9]", "")


def _norm_text(c):
    return pl.col(c).fill_null("").str.to_uppercase().str.replace_all(f"{WS}+", " ").str.strip_chars(" ")


def _not_junk(c, min_len):
    norm = _norm_text(c)
    return pl.when((norm.str.len_chars() >= min_len) & ~_compact(c).is_in(JUNK_COMPACT)).then(norm)


def _phone_key(c):
    digits = pl.col(c).fill_null("").str.replace_all("[^0-9]", "")
    last10 = digits.str.slice(-10)
    filler = last10.str.split("").list.n_unique() == 1
    return pl.when((digits.str.len_chars() >= 10) & ~filler & ~last10.str.starts_with("000")).then(last10)


def _email_key(c):
    norm = _norm_text(c)
    return pl.when(norm.str.contains(f"^[^@ \t\n\x0B\f\r]+@[^@ \t\n\x0B\f\r]+\\.[^@ \t\n\x0B\f\r]+$")).then(norm)


def _person_key(last, first):
    l, f = _not_junk(last, 2), _not_junk(first, 1)
    return pl.when(l.is_not_null()).then(pl.concat_str([l, f.fill_null("")], separator="|"))


def _address_key(addr, city, zip_):
    a = _not_junk(addr, 5)
    zip5 = pl.col(zip_).fill_null("").str.replace_all("[^0-9]", "").str.slice(0, 5)
    return pl.when(a.is_not_null()).then(pl.concat_str([a, _norm_text(city), zip5], separator="|"))


def attribute_slots():
    return [
        ("address", "employer_address", _address_key("EMPLOYER_ADDRESS1", "EMPLOYER_CITY", "EMPLOYER_POSTAL_CODE")),
        ("phone", "employer_phone", _phone_key("EMPLOYER_PHONE")),
        ("preparer", "preparer_email", _email_key("PREPARER_EMAIL")),
        ("preparer", "preparer_person", _person_key("PREPARER_LAST_NAME", "PREPARER_FIRST_NAME")),
        ("preparer", "preparer_business", _not_junk("PREPARER_BUSINESS_NAME", 3)),
        ("attorney", "attorney_email", _email_key("AGENT_ATTORNEY_EMAIL_ADDRESS")),
        ("attorney", "attorney_person", _person_key("AGENT_ATTORNEY_LAST_NAME", "AGENT_ATTORNEY_FIRST_NAME")),
        ("lawfirm", "lawfirm_name", _not_junk("LAWFIRM_NAME_BUSINESS_NAME", 3)),
    ]


def poc_slots():
    return [
        ("poc", "poc_email", _email_key("EMPLOYER_POC_EMAIL")),
        ("poc", "poc_person", _person_key("EMPLOYER_POC_LAST_NAME", "EMPLOYER_POC_FIRST_NAME")),
        ("poc", "poc_phone", _phone_key("EMPLOYER_POC_PHONE")),
        ("poc", "poc_address", _address_key("EMPLOYER_POC_ADDRESS1", "EMPLOYER_POC_CITY", "EMPLOYER_POC_POSTAL_CODE")),
    ]


def _melt(df, slots, *keep):
    return pl.concat([
        df.select(*keep, link_type=pl.lit(lt), attr_slot=pl.lit(slot), attr_value=expr,
                  family=pl.lit(FAMILY[lt])).filter(pl.col("attr_value").is_not_null())
        for lt, slot, expr in slots
    ])


def attribute_values(lca):
    """(employer, link_type, attr_slot, attr_value, family), distinct, from ALL filings (trap 6)."""
    return _melt(lca.filter(pl.col("employer_name_key").str.strip_chars(" ") != ""),
                 attribute_slots(), "employer_name_key").unique()


def poc_attribute_values(poc, lca):
    joined = poc.join(lca.select("CASE_NUMBER", "employer_name_key"), on="CASE_NUMBER")
    return _melt(joined.filter(pl.col("employer_name_key").str.strip_chars(" ") != ""),
                 poc_slots(), "employer_name_key").unique()


def filing_attributes(lca):
    """CASE_NUMBER x (attr_slot, attr_value), same keys as attribute_values."""
    return _melt(lca, attribute_slots(), "CASE_NUMBER").select("CASE_NUMBER", "attr_slot", "attr_value").unique()


def _with_degree(attrs):
    return attrs.with_columns(
        attr_degree=pl.col("employer_name_key").n_unique().over("link_type", "attr_slot", "attr_value"))


def _shared_pairs(attrs_deg):
    k = ["link_type", "attr_slot", "attr_value"]
    left = attrs_deg.filter(pl.col("attr_degree") <= MAX_SHARED_ATTRIBUTE_DEGREE).rename({"employer_name_key": "src"})
    right = attrs_deg.select(*k, dst="employer_name_key")
    return left.join(right, on=k).filter(pl.col("src") < pl.col("dst"))


def _pair_agg(pairs, **extra):
    return pairs.group_by("src", "dst").agg(
        n_families=pl.col("family").n_unique(),
        has_exclusive=(pl.col("attr_degree") <= EXCLUSIVE_ATTRIBUTE_DEGREE).any(),
        n_shared_values=pl.col("attr_value").n_unique(),
        min_attr_degree=pl.col("attr_degree").min(),
        **extra,
    )


def _components(nodes, edges):
    """Union-find; component_id is the minimum key, as converged min-label propagation gives."""
    parent = {}

    def find(x):
        while parent.get(x, x) != x:
            parent[x] = parent.get(parent[x], parent[x])
            x = parent[x]
        return x

    for a, b in edges.select("src", "dst").iter_rows():
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)
    return nodes.with_columns(
        component_id=pl.col("employer_name_key").map_elements(find, return_dtype=pl.String),
        component_converged=pl.lit(1, pl.Int32))


def _flag(cond):
    return pl.when(cond).then(1).otherwise(0).cast(pl.Int32)


def employer_graph(lca, emp, poc):
    nodes = emp.select(
        "employer_name_key",
        n_filings=pl.col("filing_count").fill_null(0),
        n_positions_full=pl.col("positions_full").fill_null(0),
        n_positions_aligned=pl.col("positions_aligned").fill_null(0),
        n_adjudicated=pl.col("adjudicated_matched").fill_null(0),
        n_in_hub=pl.col("in_uscis_hub").fill_null(0),
        r_no_suite=pl.col("pct_no_suite_token").fill_null(0),
        s_naics=pl.col("naics_sector").fill_null(""),
        d_first=pl.col("first_filing_date"),
        d_last=pl.col("last_filing_date"),
        is_small_track=_flag(pl.col("track") == "small"),
    )
    attrs = _with_degree(pl.concat([attribute_values(lca), poc_attribute_values(poc, lca)])).filter(
        (pl.col("family") != POC_FAMILY) | (pl.col("attr_degree") <= POC_MAX_EDGE_DEGREE))
    shared = _shared_pairs(attrs)

    # Layer A: one-hop peers over every shared value under the degree cap, not just edges.
    peers = pl.concat([
        shared.select(employer_name_key="src", peer="dst", link_type="link_type", family="family"),
        shared.select(employer_name_key="dst", peer="src", link_type="link_type", family="family"),
    ]).unique()
    peer_counts = peers.group_by("employer_name_key").agg(
        peer_count_any=pl.col("peer").n_unique(),
        **{f"peer_count_{lt}": pl.col("peer").filter(pl.col("link_type") == lt).n_unique() for lt in LINK_TYPES},
        peer_count_physical=pl.col("peer").filter(pl.col("family") == "physical").n_unique(),
        peer_count_representation=pl.col("peer").filter(pl.col("family") == "representation").n_unique(),
    )
    peer_profile = (
        peers.select("employer_name_key", "peer").unique()
        .join(nodes.select(peer="employer_name_key", p_small="is_small_track", p_suite="r_no_suite",
                           p_hub="n_in_hub", p_adj="n_adjudicated"), on="peer", how="left")
        .group_by("employer_name_key").agg(
            peer_small_track_count=pl.col("p_small").fill_null(0).sum(),
            peer_pct_no_suite_token=pl.col("p_suite").fill_null(0).mean(),
            peer_absent_from_uscis_count=(pl.col("p_hub").fill_null(0) == 0).sum(),
            peer_adjudicated_total=pl.col("p_adj").fill_null(0).sum(),
        )
    )

    # Layer B: corroborated across families, or one exclusive value.
    edges = _pair_agg(shared).filter((pl.col("n_families") >= 2) | pl.col("has_exclusive")).with_columns(
        edge_tier=pl.when(pl.col("n_families") >= 2).then(pl.lit("corroborated")).otherwise(pl.lit("exclusive")))
    edge_attrs = shared.join(edges.select("src", "dst"), on=["src", "dst"])
    component_of = _components(nodes.select("employer_name_key"), edges)
    comp = component_of.select("employer_name_key", "component_id")

    comp_agg = component_of.join(nodes, on="employer_name_key").group_by("component_id").agg(
        component_size=pl.len(),
        component_filings=pl.col("n_filings").sum(),
        component_positions_full=pl.col("n_positions_full").sum(),
        component_positions_aligned=pl.col("n_positions_aligned").sum(),
        component_adjudicated=pl.col("n_adjudicated").sum(),
        component_small_track_count=pl.col("is_small_track").sum(),
        component_absent_from_uscis_count=(pl.col("n_in_hub") == 0).sum(),
        component_pct_no_suite_token=pl.col("r_no_suite").mean(),
        component_distinct_naics_sector=pl.col("s_naics").filter(pl.col("s_naics") != "").n_unique(),
        component_first_filing_date=pl.col("d_first").min(),
        component_last_filing_date=pl.col("d_last").max(),
    )
    edge_side = pl.concat([
        edge_attrs.select(employer_name_key=c, link_type="link_type", attr_slot="attr_slot", attr_value="attr_value")
        for c in ("src", "dst")
    ]).unique().join(comp, on="employer_name_key")
    comp_links = edge_side.group_by("component_id").agg(
        component_edge_types=pl.col("link_type").unique().sort().str.join(","),
        component_link_type_count=pl.col("link_type").n_unique(),
        **{f"component_distinct_{lt}": pl.col("attr_value").filter(pl.col("link_type") == lt).n_unique()
           for lt in LINK_TYPES},
    )
    comp_edge_counts = edges.join(comp.rename({"employer_name_key": "src"}), on="src").group_by("component_id").agg(
        component_edge_count=pl.len(),
        component_corroborated_edges=(pl.col("edge_tier") == "corroborated").sum(),
        component_exclusive_edges=(pl.col("edge_tier") == "exclusive").sum(),
    )

    zero = (["component_edge_count", "component_corroborated_edges", "component_exclusive_edges",
             "component_link_type_count", "peer_count_any", "peer_count_physical", "peer_count_representation",
             "peer_small_track_count", "peer_absent_from_uscis_count", "peer_adjudicated_total"]
            + [f"component_distinct_{lt}" for lt in LINK_TYPES] + [f"peer_count_{lt}" for lt in LINK_TYPES])
    out = (component_of.join(comp_agg, on="component_id", how="left")
           .join(comp_links, on="component_id", how="left")
           .join(comp_edge_counts, on="component_id", how="left")
           .join(peer_counts, on="employer_name_key", how="left")
           .join(peer_profile, on="employer_name_key", how="left")
           .with_columns(*(pl.col(c).fill_null(0) for c in zero),
                         peer_pct_no_suite_token=pl.col("peer_pct_no_suite_token").fill_null(0.0),
                         component_edge_types=pl.col("component_edge_types").fill_null("")))
    size = pl.col("component_size")
    out = out.with_columns(
        component_is_singleton=_flag(size == 1),
        component_oversized=_flag(size > MAX_COMPONENT_SIZE),
        component_reviewable=_flag((size > 1) & (size <= MAX_COMPONENT_SIZE)),
        component_pct_small_track=pl.col("component_small_track_count") / size,
        component_representation_values=pl.sum_horizontal(
            f"component_distinct_{lt}" for lt in LINK_TYPES if FAMILY[lt] == "representation"),
        component_pct_corroborated_edges=pl.when(pl.col("component_edge_count") > 0).then(
            pl.col("component_corroborated_edges") / pl.col("component_edge_count")).otherwise(0.0),
    )
    # Drawable is not reviewable: an oversized component with no facilitator may still be drawn.
    return out.with_columns(component_drawable=_flag((size > 1) & (
        (size <= MAX_COMPONENT_SIZE)
        | ((size <= MAX_DRAWABLE_COMPONENT_SIZE) & (pl.col("component_representation_values") == 0)
           & (pl.col("component_pct_corroborated_edges") >= MIN_DRAWABLE_CORROBORATED_SHARE)))))


def employer_edges(lca, graph, poc):
    """Edges for drawing. POC at any degree <= 25 draws a `contact` edge but forms no component
    (decision 023), so edges spanning two components are dropped."""
    pairs = _shared_pairs(_with_degree(pl.concat([attribute_values(lca), poc_attribute_values(poc, lca)])))
    kept = _pair_agg(
        pairs,
        has_poc=(pl.col("family") == POC_FAMILY).any(),
        link_types_list=pl.col("link_type").unique().sort(),
        families=pl.col("family").unique().sort().str.join(","),
    ).filter((pl.col("n_families") >= 2) | pl.col("has_exclusive") | pl.col("has_poc")).with_columns(
        edge_tier=pl.when(pl.col("n_families") >= 2).then(pl.lit("corroborated"))
        .when(pl.col("has_exclusive")).then(pl.lit("exclusive")).otherwise(pl.lit("contact")),
        edge_id=pl.concat_str(["src", "dst"], separator="::"),
        link_types=pl.col("link_types_list").list.join(","),
    )
    comp = graph.select("employer_name_key", "component_id", "component_reviewable", "component_drawable")
    return (kept.join(comp.rename({"employer_name_key": "src"}), on="src", how="left")
            .join(comp.select(dst="employer_name_key", _dst_component_id="component_id"), on="dst", how="left")
            .filter(pl.col("component_id") == pl.col("_dst_component_id"))
            .select("edge_id", "component_id", "component_reviewable", "component_drawable", "src", "dst",
                    "edge_tier", "link_types", "link_types_list", "families", "n_families", "n_shared_values",
                    "min_attr_degree"))


def graph_hub_attributes(lca):
    """Trap 11 review table: values held by >= MIN_HUB_REPORT_DEGREE employers."""
    return (attribute_values(lca).group_by("link_type", "attr_slot", "attr_value").agg(
        employer_count=pl.col("employer_name_key").n_unique(),
        member_sample=pl.col("employer_name_key").unique().sort().head(20).str.join("; "))
        .filter(pl.col("employer_count") >= MIN_HUB_REPORT_DEGREE)
        .with_columns(excluded_from_graph=_flag(pl.col("employer_count") > MAX_SHARED_ATTRIBUTE_DEGREE),
                      exclusive_tier_eligible=_flag(pl.col("employer_count") <= EXCLUSIVE_ATTRIBUTE_DEGREE))
        .sort(pl.col("employer_count"), "link_type", "attr_value", descending=[True, False, False]))
