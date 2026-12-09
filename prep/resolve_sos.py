"""Phase C step 2 and 3 - resolve out/sos_cache.jsonl to out/sos_results.csv.

One row per employer_name_key in the worklist. Every key gets a row, including the ones
the registry had nothing for, because the difference between "checked and not found" and
"never checked" has to survive into the pipeline rather than being reconstructed there.

THE MATCH RULE IS FEIN-CONFIRMED ONLY
-------------------------------------
A registry candidate matches only when its `feiNumber` equals an LCA `EMPLOYER_FEIN`.
Name-only matching would manufacture signal rather than merely miss it, and the cache
shows why in hard numbers: 257 keys have a candidate whose normalized name is byte
identical to the LCA employer and whose published FEIN is a different company. 'X' ->
'X CORP.' (registry 73-0973516, LCA 20-8913779) is not a formatting problem, it is two
different companies with the same name.

Both sides are reduced to digits before comparing. LCA publishes `13-3924155` and the
registry publishes `133924155`, so a raw string comparison matches ZERO rows out of
10,509 while the digit comparison matches 4,782. That is the near-zero failure the task
warns about, and it is why match_fein() is one function used on both sides.

REGISTRY ATTRIBUTES ARE EMITTED ONLY FOR CONFIRMED MATCHES
----------------------------------------------------------
When the FEIN does not confirm, every registry column stays blank and the candidate name
goes into `unconfirmed_candidate_name` instead. An unconfirmed entity's formation date
sitting in `formation_date` would be read downstream as this employer's formation date,
and the 40-point flag is framed as a logical impossibility, so it cannot be fed a date
belonging to a different company.

formation_date_reliable: see FORMATION_DATE_RELIABLE below. The short version is that the
guard named in the plan does not work and this file implements a different one, measured.

Run:
    PYTHONPATH=prep python prep/resolve_sos.py
"""
import bisect
import collections
import csv
import json
import re
import statistics
import sys

from normalize import employer_name_key

CACHE = "out/sos_cache.jsonl"
WORKLIST = "out/scrape_input.csv"
OUT = "out/sos_results.csv"

# --------------------------------------------------------------------------------------
# FORMATION_DATE_RELIABLE
#
# The plan says: false when a low sosFileNumber pairs with a recent
# effectiveSosRegistrationDate, since that indicates re-registration. Measured against
# the real cache, THAT RULE FIRES ON NOTHING, and shipping it would leave the 40-point
# flag believing it was guarded.
#
# Evidence. Grouping the 10,064 detail records that carry both fields by the year of the
# effective date and taking the 08-series file-number range per year:
#
#     2009  min 800983435 .. max 801211856
#     2015  min 802124912 .. max 802362097
#     2020  min 803471710 .. max 803883834
#     2026  min 806308878 .. max 806710155
#
# Adjacent years barely overlap and no year ever reaches back into an earlier band. Zero
# of 10,064 records pair a low file number with a recent date. The reason is mechanical:
# Texas issues a NEW file number when an entity re-registers, so the file number and the
# effective date always agree and cannot contradict each other.
#
# Confirmed on the exact case the reference doc cites. DELL TECHNOLOGIES INC., fetched
# live 2026-08-08: effectiveSosRegistrationDate 06/26/2026 with sosFileNumber 0806671479,
# which sits inside the 2026 band. Dell is a decades-old company and the file number
# guard does not flag it, because the file number is brand new too.
#
# So the guard has to key on evidence that the entity existed BEFORE the registration
# date. Five such signals exist in the record. Measured against the 106 employers whose
# unguarded 40-point flag would fire (first LCA filing earlier than the registration
# date), the combined rule suppresses 101 and leaves 5:
#
#     A foreign state of formation      59 of 106      36.0 pct of all dated rows
#     D taxpayer number older than date 41 of 106       4.1 pct
#     E pre-2005 taxpayer numbering     30 of 106       6.6 pct
#     B report year predates date        3 of 106       0.1 pct
#     C officer year predates date       3 of 106       0.1 pct
#     ANY                              101 of 106      40.8 pct
#
# The 5 survivors are STAFFWORXS, VKAAS, KVISTA, Q TRADE INTERNATIONAL and AG FINTAX:
# small Texas-formed entities with brand-new taxpayer numbers consistent with their
# registration dates. That is the population the flag exists for. The suppressed set is
# Tesla, Ryan, Daikin, Sunoco GP, Auctane and their peers.
#
# The 40.8 pct cost is dominated by A, and A is not a heuristic. For a Delaware entity
# the Texas date is a foreign qualification date; the formation date is simply not in
# this dataset, and claiming otherwise is the failure mode the flag is most exposed to.
# --------------------------------------------------------------------------------------

# Year from which a taxpayer number beginning with 1 is anachronistic. The Comptroller
# derived taxpayer numbers from the FEIN (leading 1) until roughly 2005 and has assigned
# them (leading 3) since. Measured share of leading-1 numbers by registration era:
# 2000s 71.0 pct, 2005s 34.9 pct, 2010s 11.0 pct, 2015s 4.8 pct, 2020s 3.1 pct. 2010 is
# the conservative end of the transition: by then the convention had clearly changed, so
# a leading-1 number on a 2010-or-later registration means the entity was already a
# Comptroller taxpayer under the older scheme.
LEGACY_TAXPAYER_ID_ERA_END = 2010

# Years by which the taxpayer number's implied registration year may lag the SOS date
# before the date is treated as a re-registration. The reference curve is the median
# leading-3 taxpayer number per registration year, which is tight: the background
# residual is +0.4 years at both the median and the 75th percentile. 2 years is well
# outside the noise and still flags 4.1 pct of dated rows, against 4.55 pct at the same
# threshold across all leading-3 records.
MAX_TAXPAYER_ID_LAG_YEARS = 2

# Minimum records a registration year needs before its median taxpayer number is used as
# a reference point. Below this the median is noise.
MIN_CURVE_SUPPORT = 50


# --------------------------------------------------------------------------------------
# Parsing helpers. Every one of these is null-safe and returns a value, never None, for
# the flag columns. Trap 3 starts here rather than in the transform: a null written into
# the CSV becomes a null column in the pipeline and poisons the score sum.
# --------------------------------------------------------------------------------------

def fein_digits(value):
    """Digits of an FEIN, or "". The whole join depends on this being applied to BOTH
    sides. LCA publishes 13-3924155 and the registry publishes 133924155."""
    digits = re.sub(r"\D", "", str(value or ""))
    return digits if len(digits) == 9 else ""


def lca_feins(records):
    """Every FEIN the LCA showed for this key. 57 of 10,509 keys carry two."""
    out = set()
    for rec in records:
        for part in str(rec.get("fein_candidates") or "").split("|"):
            d = fein_digits(part)
            if d:
                out.add(d)
    return out


def iso_date(value):
    """MM/DD/YYYY -> YYYY-MM-DD. Returns "" for anything else.

    The registry writes the literal string NOT REGISTERED into both this field and
    sosFileNumber for entities that are franchise taxpayers without an SOS registration,
    664 records in this cache. Parsed naively that is a date-shaped hole.
    """
    m = re.match(r"^(\d{2})/(\d{2})/(\d{4})$", str(value or "").strip())
    return f"{m.group(3)}-{m.group(1)}-{m.group(2)}" if m else ""


def year_of(iso):
    return int(iso[:4]) if iso else 0


def clean(value):
    """Trimmed single-spaced text, "" for null. stateOfFormation arrives as ' TX' with a
    leading space on every single record."""
    return re.sub(r"\s+", " ", str(value or "")).strip()


def officer_years(detail):
    return [int(o["AGNT_ACTV_YR"]) for o in (detail.get("officerInfo") or [])
            if str(o.get("AGNT_ACTV_YR") or "").isdigit()]


def officer_names(detail):
    """Sorted distinct officer names. Sorted, not first-seen: the officer-across-entities
    scenario keys on these, and a nondeterministic order would make the key unstable."""
    return sorted({clean(o.get("AGNT_NM")) for o in (detail.get("officerInfo") or [])
                   if clean(o.get("AGNT_NM"))})


def registered_address(detail):
    parts = [clean(detail.get(f"registeredOfficeAddress{p}"))
             for p in ("Street", "City", "State", "Zip")]
    return ", ".join(p for p in parts if p)


# --------------------------------------------------------------------------------------
# Taxpayer-number age reference curve
# --------------------------------------------------------------------------------------

def build_taxpayer_curve(details):
    """Median leading-3 taxpayer number per registration year, as a monotone curve.

    Comptroller-assigned taxpayer numbers are issued sequentially at first registration
    WITH THE COMPTROLLER, which is a different event from SOS registration. When the two
    disagree by years the entity was already a Texas taxpayer, which is exactly the
    re-registration the file number cannot see.
    """
    by_year = collections.defaultdict(list)
    for d in details:
        tid = str(d.get("taxpayerId") or "")
        y = year_of(iso_date(d.get("effectiveSosRegistrationDate")))
        if y and len(tid) == 11 and tid[0] == "3":
            by_year[y].append(int(tid))
    pts = sorted((statistics.median(v), y) for y, v in by_year.items()
                 if len(v) >= MIN_CURVE_SUPPORT)
    return [p[0] for p in pts], [p[1] for p in pts]


def implied_year(curve, tid):
    """Registration year implied by a leading-3 taxpayer number, or 0."""
    xs, ys = curve
    if not xs or len(tid) != 11 or tid[0] != "3":
        return 0
    t = int(tid)
    i = bisect.bisect_left(xs, t)
    if i <= 0:
        return ys[0]
    if i >= len(xs):
        return ys[-1]
    frac = (t - xs[i - 1]) / max(1, xs[i] - xs[i - 1])
    return ys[i - 1] + frac * (ys[i] - ys[i - 1])


def formation_date_reliability(detail, curve):
    """(reliable, reason). reliable is 1 or 0, never null.

    0 means "this date is not usable as a formation date", NOT "this employer is old".
    Downstream must gate the date-based scenarios on it rather than inverting it into a
    signal of its own.
    """
    reg = iso_date(detail.get("effectiveSosRegistrationDate"))
    if not reg:
        return 0, "no_registration_date"

    reg_year = year_of(reg)
    state = clean(detail.get("stateOfFormation")).upper()
    tid = str(detail.get("taxpayerId") or "")
    report_year = clean(detail.get("reportYear"))
    report_year = int(report_year) if report_year.isdigit() else 0
    oy = officer_years(detail)

    reasons = []
    if state and state != "TX":
        # A foreign entity's Texas date is a qualification date. The formation date is
        # held by the state of formation and is not in this dataset at all.
        reasons.append("foreign_state_of_formation")
    if report_year and report_year < reg_year:
        reasons.append("report_year_predates_registration")
    if oy and min(oy) < reg_year:
        reasons.append("officer_year_predates_registration")
    if len(tid) == 11 and tid[0] == "1" and reg_year >= LEGACY_TAXPAYER_ID_ERA_END:
        reasons.append("legacy_taxpayer_number")
    imp = implied_year(curve, tid)
    if imp and reg_year - imp > MAX_TAXPAYER_ID_LAG_YEARS:
        reasons.append("taxpayer_number_predates_registration")

    return (0, "|".join(reasons)) if reasons else (1, "")


# --------------------------------------------------------------------------------------
# Per-key resolution
# --------------------------------------------------------------------------------------

def fein_from_taxpayer_id(tid):
    """The 9 digits a leading-1 taxpayer number embeds. Verified on 2,702 of 2,706
    leading-1 detail records. Not used by the match rule, only reported alongside it, so
    that a candidate the detail endpoint refuses to describe can still be recognised
    without loosening the rule."""
    digits = re.sub(r"\D", "", str(tid or ""))
    return digits[1:10] if len(digits) == 11 and digits[0] == "1" else ""


def resolve_key(key, records, curve):
    details = []
    n_search = n_detail_fail = 0
    search_error = ""
    for rec in records:
        details.extend(rec.get("details") or [])
        n_search = max(n_search, rec.get("n_search_results") or 0)
        n_detail_fail += len(rec.get("detail_errors") or [])
        if rec.get("error") and not search_error:
            search_error = json.dumps(rec["error"])[:120]

    # A key is only UNANSWERED if every attempt errored. 20 of the 136 error-only keys
    # were re-fetched cleanly to a genuine zero-result search, and their original error
    # line must not keep them classified as unanswered: "the registry has no franchise
    # taxpayer by this name" is a finding, and demoting it to a coverage gap throws away
    # evidence in the safe-looking direction.
    all_attempts_errored = bool(records) and all(r.get("error") for r in records)

    # Deterministic: several cache lines can describe the same taxpayer, and the two
    # concurrent scrapers on 2026-08-05 guaranteed duplicates for 865 keys.
    seen, uniq = set(), []
    for d in details:
        tid = str(d.get("taxpayerId") or "")
        if tid in seen:
            continue
        seen.add(tid)
        uniq.append(d)
    uniq.sort(key=lambda d: str(d.get("taxpayerId") or ""))

    feins = lca_feins(records)
    confirmed = [d for d in uniq if fein_digits(d.get("feiNumber"))
                 and fein_digits(d.get("feiNumber")) in feins]
    # One FEIN can carry several taxpayer records, typically a legacy leading-1 number and
    # a current leading-3 one, and only some of them hold an SOS registration. Prefer the
    # informative one, then the active one, then the lowest taxpayer number. The last term
    # is what makes this deterministic: without it the choice would depend on cache order,
    # which two concurrent scrapers already made unstable once.
    confirmed.sort(key=lambda d: (
        0 if iso_date(d.get("effectiveSosRegistrationDate")) else 1,
        0 if clean(d.get("sosRegistrationStatus")).upper() == "ACTIVE" else 1,
        str(d.get("taxpayerId") or ""),
    ))
    any_fein_published = any(fein_digits(d.get("feiNumber")) for d in uniq)
    name_match = [d for d in uniq if employer_name_key(d.get("name")) == key]

    row = blank_row(key)
    row["sos_checked"] = 1
    row["sos_search_results"] = n_search
    row["sos_details_retrieved"] = len(uniq)
    row["sos_detail_refused"] = n_detail_fail
    row["sos_error"] = search_error
    row["sos_name_only_candidate"] = 1 if (name_match and not confirmed) else 0
    row["sos_fein_published"] = 1 if any_fein_published else 0

    if confirmed:
        d = confirmed[0]
        reliable, reason = formation_date_reliability(d, curve)
        names = officer_names(d)
        row.update({
            "sos_matched": 1,
            "sos_outcome": "fein_confirmed",
            "sos_evidence_usable": 1,
            "legal_entity_name": clean(d.get("name")),
            "dba_name": clean(d.get("dbaName")),
            "formation_date": iso_date(d.get("effectiveSosRegistrationDate")),
            "formation_date_reliable": reliable,
            "formation_date_reliable_reason": reason,
            "entity_status": clean(d.get("sosRegistrationStatus")),
            "right_to_transact": clean(d.get("rightToTransactTX")),
            "state_of_formation": clean(d.get("stateOfFormation")),
            "sos_file_number": clean(d.get("sosFileNumber")),
            "fei_number": fein_digits(d.get("feiNumber")),
            "taxpayer_id": clean(d.get("taxpayerId")),
            "registered_agent": clean(d.get("registeredAgentName")),
            "registered_address": registered_address(d),
            "officer_count": len(names),
            "officer_name": names[0] if names else "",
            "officer_names": "|".join(names),
            "sos_candidate_count": len(uniq),
        })
        return row

    # Not confirmed. Which kind of not-confirmed is the whole point of this block.
    if uniq and any_fein_published:
        row["sos_outcome"] = "fein_mismatch"
        row["sos_evidence_usable"] = 1
    elif uniq:
        row["sos_outcome"] = "no_fein_published"
        row["sos_evidence_usable"] = 0
    elif n_search > 0:
        row["sos_outcome"] = "no_franchise_detail"
        row["sos_evidence_usable"] = 0
    elif all_attempts_errored:
        row["sos_outcome"] = "search_error"
        row["sos_evidence_usable"] = 0
    else:
        row["sos_outcome"] = "no_search_result"
        row["sos_evidence_usable"] = 1

    row["sos_candidate_count"] = len(uniq)
    # Context for an investigator, kept out of the registry columns on purpose: an
    # unconfirmed entity's attributes must never be read as this employer's.
    if name_match:
        row["unconfirmed_candidate_name"] = clean(name_match[0].get("name"))
    elif uniq:
        row["unconfirmed_candidate_name"] = clean(uniq[0].get("name"))

    # A leading-1 taxpayer number embeds the FEIN even when the detail endpoint refuses
    # the record, which is the only handle on the keys whose candidates are not franchise
    # taxpayers. Reported separately; it does NOT set sos_matched, because the rule is
    # defined on feiNumber and loosening it silently is exactly how a precision rule
    # stops being one.
    #
    # `candidates` only exists on records written by refetch_sos.py. The original scraper
    # discarded the search rows, so this is empty for most keys and is a lower bound.
    if feins:
        for rec in records:
            for c in (rec.get("candidates") or []) + (rec.get("details") or []):
                if fein_from_taxpayer_id(c.get("taxpayerId")) in feins:
                    row["sos_fein_via_taxpayer_id"] = 1
    return row


COLUMNS = [
    "employer_name_key",
    # state, and the distinction that must survive into the pipeline
    "sos_checked", "sos_matched", "sos_outcome", "sos_evidence_usable",
    "sos_fein_published", "sos_fein_via_taxpayer_id", "sos_name_only_candidate",
    "sos_search_results", "sos_details_retrieved", "sos_detail_refused",
    "sos_candidate_count", "sos_error", "unconfirmed_candidate_name",
    # registry attributes, populated only when FEIN-confirmed
    "legal_entity_name", "dba_name", "formation_date", "formation_date_reliable",
    "formation_date_reliable_reason", "entity_status", "right_to_transact",
    "state_of_formation", "sos_file_number", "fei_number", "taxpayer_id",
    "registered_agent", "registered_address", "officer_count", "officer_name",
    "officer_names",
]

INT_COLUMNS = {"sos_checked", "sos_matched", "sos_evidence_usable", "sos_fein_published",
               "sos_fein_via_taxpayer_id", "sos_name_only_candidate",
               "sos_search_results", "sos_details_retrieved", "sos_detail_refused",
               "sos_candidate_count", "formation_date_reliable", "officer_count"}


def blank_row(key):
    """Every column present, every flag 0, every text column "". Never None.

    A None here becomes an empty CSV cell, which the pipeline reads as null, which makes the
    score sum null for that employer and drops it silently out of the ranking (trap 3).
    The zeros are set at creation, not patched afterwards.
    """
    row = {c: 0 if c in INT_COLUMNS else "" for c in COLUMNS}
    row["employer_name_key"] = key
    return row


def main():
    worklist = [r["employer_name_key"]
                for r in csv.DictReader(open(WORKLIST, encoding="utf8"))]

    records = collections.defaultdict(list)
    all_details = []
    unparseable = 0
    with open(CACHE, encoding="utf8") as f:
        for line in f:
            try:
                rec = json.loads(line)
                records[rec["employer_name_key"]].append(rec)
            except (json.JSONDecodeError, KeyError):
                unparseable += 1
                continue
            all_details.extend(rec.get("details") or [])

    curve = build_taxpayer_curve(all_details)
    print(f"worklist {len(worklist):,} | cached keys {len(records):,} | "
          f"detail records {len(all_details):,} | unparseable lines {unparseable}")
    print(f"taxpayer-number reference curve: {len(curve[0])} year points")

    rows = []
    for key in worklist:
        recs = records.get(key)
        rows.append(resolve_key(key, recs, curve) if recs else blank_row(key))

    assert len({r["employer_name_key"] for r in rows}) == len(rows), "duplicate key"
    assert len(rows) == len(worklist), "row count moved"

    with open(OUT, "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)

    report(rows)
    print(f"\nwrote {OUT}: {len(rows):,} rows")


def report(rows):
    n = len(rows)
    out = collections.Counter(r["sos_outcome"] for r in rows)
    print(f"\noutcome, one row per employer (n={n:,})")
    for k, v in out.most_common():
        print(f"  {v:>6,}  {100*v/n:5.1f} pct  {k or '(never checked)'}")

    m = sum(r["sos_matched"] for r in rows)
    print(f"\nFEIN-confirmed match rate: {m:,} / {n:,} = {100*m/n:.1f} pct")
    usable = sum(r["sos_evidence_usable"] for r in rows)
    print(f"evidence usable (match or non-match is a real finding): "
          f"{usable:,} ({100*usable/n:.1f} pct)")
    print(f"coverage gap (must NOT be read as absence): "
          f"{n-usable:,} ({100*(n-usable)/n:.1f} pct)")

    dated = [r for r in rows if r["formation_date"]]
    rel = sum(r["formation_date_reliable"] for r in dated)
    print(f"\nformation_date present on {len(dated):,} matched rows")
    print(f"  formation_date_reliable = 1: {rel:,} ({100*rel/max(1,len(dated)):.1f} pct)")
    print(f"  formation_date_reliable = 0: {len(dated)-rel:,} "
          f"({100*(len(dated)-rel)/max(1,len(dated)):.1f} pct)")
    reasons = collections.Counter()
    for r in dated:
        for x in (r["formation_date_reliable_reason"] or "").split("|"):
            if x:
                reasons[x] += 1
    for k, v in reasons.most_common():
        print(f"      {v:>6,}  {k}")

    nulls = [c for c in COLUMNS if any(rows[i][c] is None for i in range(n))]
    print(f"\nnull cells in any column: {nulls or 'none'}")


if __name__ == "__main__":
    sys.exit(main())
