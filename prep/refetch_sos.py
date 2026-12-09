"""Phase C step 1 - targeted re-fetch of the keys a normal resume cannot reach.

Two groups, 372 keys, selected by OUTCOME rather than by absence from the cache:

  136  best cache line carries an HTTP error and produced no detail record
  236  search returned candidates but every detail call failed

The first group is the `load_done` defect: any cached line counted as done, so an error
line suppressed its own retry forever and 1.3 percent of the universe silently held no
registry data. `load_done` is fixed now, but a fix only helps the first group, and only
if someone reruns the scraper. This script closes both groups in one pass and reports the
outcome of every key.

WHAT THE TWO ERRORS ACTUALLY WERE, probed live 2026-08-08
---------------------------------------------------------
Neither was throttling and neither was transient. Both are deterministic properties of
the endpoint, so a plain retry of the identical query would have reproduced them exactly.

  HTTP 400 = the `name` query exceeded 50 characters. Bisected: 50 chars returns 200,
             51 returns 400. Every one of the 24 400s is a long legal name.
  HTTP 413 = the prefix matched too many entities. "University of", "Texas A" and "W M"
             all 413 while "Texas A&M University" returns 36 rows. The server is saying
             the response would be too large, not that the request was.

So the old ladder ran the wrong direction. It queried the full name, and on failure fell
back to a SHORTER two-word prefix, which is broader and therefore more likely to 413. The
ladder here goes longest-first, skipping any prefix over the 50-char limit, and stops
descending at the first 413 because every shorter prefix is broader still.

WHY THE 236 HAD NO DETAIL, probed live
--------------------------------------
The detail endpoint answers with HTTP 400 and
`{"success": false, "error": "Taxpayer Number N is not set up for Franchise Tax"}`.
The entity is in the Comptroller's taxpayer index but is not a franchise taxpayer, which
is what a public university or a government body looks like here. That will never change,
so it is recorded as a resolved outcome in `detail_errors` and NOT in `error`: putting it
in `error` would make the key permanently retryable under the new `load_done` and the
scraper would loop on it every resume.

It is still worth the pass, because the old candidate ranking only ever spent detail
calls on the first two rows when no name matched exactly, and "Texas A&M University"
returns 36 rows.

Run:
    PYTHONPATH=prep python prep/refetch_sos.py            # all 372
    PYTHONPATH=prep python prep/refetch_sos.py --limit 5  # smoke test
"""
import argparse
import collections
import ctypes
import json
import re
import sys
import time
from pathlib import Path

import requests

from normalize import employer_name_key
from scrape_sos import (CACHE, DETAIL, IN, SLEEP, TIMEOUT, acquire_lock,
                        search, session)

# The `name` query 400s above this. Bisected against the live endpoint: 50 -> 200,
# 51 -> 400. Prefixes longer than this are skipped, not truncated mid-word.
MAX_QUERY_LEN = 50

# Detail calls per key. Higher than the scraper's 5 because a 36-row university search
# is exactly the case this pass exists to work through, but still bounded.
MAX_DETAILS = 6

# Candidates to try when nothing about them is promising. Cheap insurance, and the
# reason the original run found anything at all for the ambiguous names.
MAX_LONGSHOTS = 2


# ------------------------------------------------------------------ cache classification

def load_cache():
    """key -> list of records. Unparseable lines are skipped, as in the scraper."""
    recs = collections.defaultdict(list)
    with CACHE.open(encoding="utf8") as f:
        for line in f:
            try:
                rec = json.loads(line)
                recs[rec["employer_name_key"]].append(rec)
            except (json.JSONDecodeError, KeyError):
                continue
    return recs


def best_line(rows):
    """The most informative line for a key. A key can hold several lines: the two-process
    incident duplicated 865 of them, and this pass appends another for every key it
    touches. Rank by what was actually retrieved, so a later empty line can never mask an
    earlier successful one."""
    return max(rows, key=lambda r: ((r.get("n_details") or 0),
                                    (r.get("n_search_results") or 0),
                                    0 if r.get("error") else 1))


def classify(rows):
    b = best_line(rows)
    if (b.get("n_details") or 0) > 0:
        return "have_detail"
    if b.get("error"):
        return "error_no_detail"
    if (b.get("n_search_results") or 0) > 0:
        return "searchhit_no_detail"
    return "clean_nomatch"


# ------------------------------------------------------------------------- query ladder

def query_ladder(raw):
    """Search queries to try, most specific first.

    Longest-first is the whole point. The full legal name is the most selective query;
    each step drops a trailing word and broadens the prefix match. Descending stops at
    the first 413 (see module docstring) because everything below it is broader.

    Prefixes over MAX_QUERY_LEN are skipped rather than cut, since a mid-word cut is
    still a valid prefix query but a far worse one, and the next shorter whole-word
    prefix is usually under the limit anyway.
    """
    # `&` is kept: the endpoint handles it, and it is the employer_name_key's "&" -> "AND"
    # substitution, not the ampersand itself, that breaks search.
    words = re.sub(r"[^A-Za-z0-9& ]", " ", str(raw or "")).split()
    out = []
    for n in range(len(words), 1, -1):
        q = " ".join(words[:n])
        if len(q) <= MAX_QUERY_LEN and q not in out:
            out.append(q)
    if not out and words:
        out.append(words[0][:MAX_QUERY_LEN])

    # Search is a prefix match on the LEGAL name, and the registry keeps the leading
    # article that LCA drops: "THE UNIVERSITY OF TEXAS AT AUSTIN" is not reachable from
    # "University of Texas...". One extra query, tried only after the plain ladder.
    if out and not out[0].upper().startswith("THE "):
        the = "The " + out[0]
        if len(the) <= MAX_QUERY_LEN:
            out.append(the)
    return out


def run_ladder(queries):
    """Walk the ladder until something comes back. Returns (candidates, query, errors)."""
    errors = []
    last = ""
    for q in queries:
        last = q
        cands, err = search(q)
        time.sleep(SLEEP)
        if err:
            errors.append({"query": q, "err": err})
            # 413 means the prefix is too broad. Every remaining rung is shorter, so
            # broader, so guaranteed to 413 as well. Stop rather than burn the requests.
            if isinstance(err, dict) and err.get("_http") == 413:
                break
            continue
        if cands:
            return cands, q, errors
    # `last` is the query actually attempted last, not the last rung of the ladder: a 413
    # breaks out early, and reporting an unsent query would misdescribe the outcome.
    return [], last, errors


# -------------------------------------------------------------------- candidate ranking

def fein_from_taxpayer_id(tid):
    """The Texas taxpayer number embeds the FEIN when the Comptroller has one.

    11 digits: a leading source digit, then 9 digits, then a check digit. When the source
    digit is 1 those 9 digits ARE the FEIN, verified on 2,613 of 2,616 detail records
    whose taxpayerId starts with 1. A leading 3 is a Comptroller-assigned number and the
    middle 9 digits are meaningless, so it is not returned.

    This lets a search row be ranked against the LCA FEIN before spending a detail call,
    which is what makes a 36-row university search tractable.
    """
    digits = re.sub(r"\D", "", str(tid or ""))
    if len(digits) == 11 and digits[0] == "1":
        return digits[1:10]
    return ""


def rank_candidates(cands, key, feins):
    """FEIN-implied first, then exact normalized name, then a couple of long shots.

    Ordering only. It decides where the detail calls go, never whether something matched;
    the match rule stays FEIN-confirmed and is applied at resolve time.
    """
    def ident(c):
        return (c.get("taxpayerId"), c.get("name"))

    fein_hit, exact, rest = [], [], []
    for c in cands:
        if feins and fein_from_taxpayer_id(c.get("taxpayerId")) in feins:
            fein_hit.append(c)
        elif employer_name_key(c.get("name")) == key:
            exact.append(c)
        else:
            rest.append(c)

    ordered, seen = [], set()
    for c in fein_hit + exact + rest[:MAX_LONGSHOTS]:
        if ident(c) in seen:
            continue
        seen.add(ident(c))
        ordered.append(c)
    return ordered[:MAX_DETAILS]


def detail_get(tid):
    """Detail fetch that keeps the server's own explanation.

    scrape_sos.get collapses any non-200 to {"_http": code}, which throws away the body.
    That body is the load-bearing part here: a 400 carrying "Taxpayer Number N is not set
    up for Franchise Tax" is a permanent, resolved fact about the entity, while a 500 or a
    timeout is a transient failure worth another pass. Same distinction, opposite
    handling, and the status code alone cannot tell them apart.
    """
    try:
        r = session.get(DETAIL.format(tid), timeout=TIMEOUT)
    except requests.RequestException as e:
        return None, str(e)[:160]
    try:
        j = r.json()
    except ValueError:
        return None, f"http {r.status_code}, unparseable body"
    if r.status_code == 200 and j.get("success") and j.get("data"):
        return j["data"], None
    return None, f"http {r.status_code}: {str(j.get('error') or j)[:140]}"


def fetch_details(ordered):
    """Detail records, plus the failures. A failure here is a resolved fact about the
    taxpayer, not a transient error, so the two are returned separately and the caller
    keeps them out of `error`."""
    details, failures = [], []
    for c in ordered:
        tid = c.get("taxpayerId")
        if not tid:
            continue
        data, err = detail_get(tid)
        time.sleep(SLEEP)
        if data:
            details.append(data)
        else:
            failures.append({"taxpayerId": tid, "name": c.get("name"), "error": err})
    return details, failures


def refetch_one(key, display_name, fein_candidates):
    feins = {re.sub(r"\D", "", p) for p in str(fein_candidates or "").split("|")}
    feins.discard("")

    cands, used_query, search_errors = run_ladder(query_ladder(display_name))
    ordered = rank_candidates(cands, key, feins)
    details, detail_errors = fetch_details(ordered)

    return {
        "employer_name_key": key,
        "query": used_query,
        "fein_candidates": fein_candidates,
        "n_search_results": len(cands),
        "n_details": len(details),
        "details": details,
        # The search rows themselves, which the original scraper discarded. Small, and
        # they carry the taxpayerId, which embeds the FEIN when it starts with 1. That is
        # the only handle on a key whose candidates the detail endpoint refuses: without
        # it, "in the registry but not a franchise taxpayer" is indistinguishable from
        # "in the registry under a different FEIN".
        "candidates": [{"taxpayerId": c.get("taxpayerId"), "name": c.get("name")}
                       for c in cands],
        # `error` stays null whenever the search itself completed, even if every detail
        # call failed. A non-null error makes the key permanently retryable under the
        # fixed load_done, and "not set up for Franchise Tax" is a permanent answer.
        "error": (search_errors[0]["err"] if search_errors and not cands else None),
        "search_errors": search_errors or None,
        "detail_errors": detail_errors or None,
        "refetch": True,
    }


# -------------------------------------------------------------------------------- driver

def keep_awake():
    """Hold the machine out of Modern Standby for this process's lifetime.

    ~372 keys at roughly 1,000/h is about 25 minutes, and the balanced scheme idles out
    at 30 on AC, so this run sits right on the boundary. Modern Standby throttles rather
    than freezes, so a stall reads as server rate limiting and has already cost one long
    misdiagnosis on this project. ES_DISPLAY_REQUIRED is deliberately omitted so the
    screen still blanks.
    """
    if sys.platform != "win32":
        return
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED = 0x80000000, 0x00000001
    try:
        ctypes.windll.kernel32.SetThreadExecutionState(
            ES_CONTINUOUS | ES_SYSTEM_REQUIRED)
    except Exception as e:                       # noqa: BLE001 - never fatal
        print(f"  keep-awake unavailable: {e}", flush=True)


def main():
    import csv

    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--groups", default="error_no_detail,searchhit_no_detail")
    ap.add_argument("--report", default="out/refetch_report.csv")
    args = ap.parse_args()
    groups = set(args.groups.split(","))

    lock_fd = acquire_lock()   # noqa: F841 - held for the process lifetime
    keep_awake()

    recs = load_cache()
    before = {k: classify(rows) for k, rows in recs.items()}
    counts = collections.Counter(before.values())
    print("cache before: " + " | ".join(f"{k} {v:,}" for k, v in sorted(counts.items())),
          flush=True)

    worklist = {r["employer_name_key"]: r
                for r in csv.DictReader(IN.open(encoding="utf8"))}
    todo = [k for k in worklist if before.get(k) in groups]
    if args.limit:
        todo = todo[:args.limit]
    print(f"re-fetching {len(todo):,} keys ({sorted(groups)})", flush=True)

    results = []
    t0 = time.time()
    with CACHE.open("a", encoding="utf8") as out:
        for i, key in enumerate(todo, 1):
            row = worklist[key]
            rec = refetch_one(key, row["employer_name_recent"],
                              row.get("fein_candidates", ""))
            out.write(json.dumps(rec) + "\n")
            out.flush()

            after = classify([rec])
            results.append({
                "employer_name_key": key,
                "group_before": before.get(key, ""),
                "outcome_after": after,
                "query": rec["query"],
                "n_search_results": rec["n_search_results"],
                "n_details": rec["n_details"],
                "detail_error": (rec["detail_errors"][0]["error"]
                                 if rec["detail_errors"] else ""),
                "search_error": (json.dumps(rec["search_errors"][0]["err"])
                                 if rec["search_errors"] else ""),
            })
            if i % 25 == 0 or i == len(todo):
                rate = i / max(1e-9, time.time() - t0) * 3600
                print(f"  {i:,}/{len(todo):,}  {rate:,.0f}/h", flush=True)

    Path(args.report).parent.mkdir(parents=True, exist_ok=True)
    with open(args.report, "w", encoding="utf8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(results[0].keys()) if results else
                           ["employer_name_key"])
        w.writeheader()
        w.writerows(results)

    moved = collections.Counter((r["group_before"], r["outcome_after"])
                                for r in results)
    print("\noutcome of every re-fetched key:")
    for (b, a), n in sorted(moved.items(), key=lambda x: -x[1]):
        print(f"  {n:>5,}  {b} -> {a}")
    print(f"\nwrote {args.report}")


if __name__ == "__main__":
    main()
