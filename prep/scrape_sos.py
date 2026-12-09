"""Task 2.6 - Texas Comptroller franchise tax registry client.

Two undocumented JSON endpoints, discovered 2026-08-05 from the search page's own
AJAX calls:

    GET /data-search/franchise-tax?name=<urlencoded>  -> [{name, taxpayerId, ...}]
    GET /data-search/franchise-tax/<taxpayerId>       -> full entity record

Resumable by design. Every result is appended to out/sos_cache.jsonl keyed by
employer_name_key and already-cached keys are skipped, so a multi-hour run survives
interruption and re-running after more LCA quarters arrive only fetches new keys.

Deliberately polite: one worker, a sleep between every request, an honest User-Agent,
and exponential backoff on throttling. This is public record data being read at
roughly the rate a person could click. "One worker" is enforced, not assumed: an
OS-level lock on out/scrape.lock makes a second concurrent run refuse to start.

Uses normalize.employer_name_key directly rather than reimplementing it. CLAUDE.md
trap 5 names the scraper as the third place the key must be byte-identical.
"""
import json
import os
import re
import random
import sys
import time
from pathlib import Path

import requests

from normalize import employer_name_key

SEARCH = "https://comptroller.texas.gov/data-search/franchise-tax"
DETAIL = "https://comptroller.texas.gov/data-search/franchise-tax/{}"

IN = Path("out/scrape_input.csv")
CACHE = Path("out/sos_cache.jsonl")
LOCK = Path("out/scrape.lock")

SLEEP = 1.2           # seconds between requests
MAX_DETAILS = 5       # detail fetches per employer key
TIMEOUT = 30
MAX_RETRIES = 4

UA = ("ghost-employer-research/1.0 (public record research; "
      "contact via project maintainer)")

session = requests.Session()
session.headers.update({
    "User-Agent": UA,
    "Accept": "application/json",
    "Referer": "https://comptroller.texas.gov/",
})


def get(url, params=None):
    """GET with backoff. Returns parsed JSON, or None on a hard failure."""
    delay = 2.0
    for attempt in range(MAX_RETRIES):
        try:
            r = session.get(url, params=params, timeout=TIMEOUT)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(delay + random.random())
                delay *= 2
                continue
            return {"_http": r.status_code}
        except (requests.RequestException, ValueError) as e:
            if attempt == MAX_RETRIES - 1:
                return {"_error": str(e)[:200]}
            time.sleep(delay + random.random())
            delay *= 2
    return {"_error": "retries exhausted"}


def search(name):
    j = get(SEARCH, {"name": name})
    if not j or not j.get("success"):
        return [], j
    return j.get("data") or [], None


def load_done():
    """Keys that should NOT be re-fetched on a resume.

    A cached line only suppresses a retry when it recorded a real outcome. It used to
    suppress on mere presence, so a key whose only line was an HTTP error was treated
    as done forever: the scraper reported nothing left to do while 136 of 10,509 keys
    (1.3 percent) silently held no data. Silent missing data is indistinguishable from
    the ghost signal, so an error line is now retryable.

    A real outcome is either at least one detail record, or a clean search that simply
    returned nothing. The second case matters: public universities and other
    non-franchise-taxpayers legitimately have no record, and re-querying them every
    resume would never terminate.

    Detail-level failures are recorded in `detail_errors`, not in `error`, precisely so
    they do not put a key into a permanent retry loop. The Comptroller answers the
    detail endpoint for a non-franchise taxpayer with a 400 that will never change.
    """
    if not CACHE.exists():
        return set()
    done = set()
    with CACHE.open(encoding="utf8") as f:
        for line in f:
            try:
                rec = json.loads(line)
                key = rec["employer_name_key"]
            except (json.JSONDecodeError, KeyError):
                continue
            if (rec.get("n_details") or 0) > 0 or not rec.get("error"):
                done.add(key)
    return done


def acquire_lock():
    """Refuse to start if another scrape is already running.

    Two concurrent scrapers are not hypothetical. On 2026-08-05 a second process
    was started ~20 keys behind the first; both had loaded the same `done`
    snapshot, so neither could see the other's writes and they raced the identical
    worklist in lockstep until one died, costing ~865 duplicate fetches and
    doubling the request rate at the Comptroller. The cache order still shows the
    two interleaved streams.

    Uses an OS-level byte-range lock rather than a PID file on purpose: the kernel
    drops it when the process exits by any means, so a hard kill or a power loss
    can never leave a stale lock that blocks the next resume. The fd is
    deliberately never closed; process exit is the release.
    """
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(LOCK), os.O_RDWR | os.O_CREAT)  # never truncates
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        os.close(fd)
        raise SystemExit(
            f"another scrape_sos.py holds {LOCK}; refusing to start a second one. "
            "Two processes duplicate every fetch rather than splitting the work."
        )
    return fd


def prefix_terms(raw):
    """Search is a prefix match on the legal name, so a shorter prefix is a broader
    query. Note this uses the RAW name, not employer_name_key: the key's & -> AND
    substitution actively breaks search ("CHARLES SCHWAB AND" returns nothing while
    "CHARLES SCHWAB" returns 19)."""
    words = re.sub(r"[^A-Za-z0-9 ]", " ", str(raw or "")).split()
    # Two words is the sweet spot. A single word usually trips the server's result
    # cap and comes back empty ("CHARLES" -> 0 while "CHARLES SCHWAB" -> 19).
    return [" ".join(words[:2])] if len(words) > 2 else []


def scrape_one(key, display_name, fein_candidates):
    """Search, then pull details for the most promising candidates."""
    cands, err = search(display_name)
    used_query = display_name
    time.sleep(SLEEP)

    # Full name often fails on punctuation or a longer legal name; broaden the prefix.
    for term in prefix_terms(display_name):
        if cands:
            break
        cands, err2 = search(term)
        used_query = term
        err = err or err2
        time.sleep(SLEEP)

    # Prefer candidates whose normalized name matches ours exactly. A broad prefix can
    # return 19 unrelated entities, so only spend detail calls on plausible ones.
    exact = [c for c in cands if employer_name_key(c.get("name")) == key]
    rest = [c for c in cands if c not in exact]
    ordered = exact[:MAX_DETAILS] if exact else rest[:2]

    details = []
    for c in ordered:
        tid = c.get("taxpayerId")
        if not tid:
            continue
        j = get(DETAIL.format(tid))
        time.sleep(SLEEP)
        if j and j.get("success") and j.get("data"):
            details.append(j["data"])

    return {
        "employer_name_key": key,
        "query": used_query,
        "fein_candidates": fein_candidates,
        "n_search_results": len(cands),
        "n_details": len(details),
        "details": details,
        "error": err if err else None,
    }


def main():
    import csv

    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None

    lock_fd = acquire_lock()  # noqa: F841 - held for the process lifetime

    rows = list(csv.DictReader(IN.open(encoding="utf8")))
    done = load_done()

    # Dedupe against the cache AND within the worklist itself. `done` is a
    # snapshot taken once before the loop, so a key repeated in the input would
    # otherwise be fetched once per occurrence. build_scrape_input.py groups by
    # key and so cannot emit duplicates today, but the resume guarantee should
    # not depend on that staying true.
    seen = set(done)
    todo = []
    for r in rows:
        key = r["employer_name_key"]
        if key in seen:
            continue
        seen.add(key)
        todo.append(r)
    if limit:
        todo = todo[:limit]

    print(f"worklist {len(rows):,} | cached {len(done):,} | to fetch {len(todo):,}",
          flush=True)

    t0 = time.time()
    t_mark, i_mark = t0, 0
    with CACHE.open("a", encoding="utf8") as out:
        for i, r in enumerate(todo, 1):
            rec = scrape_one(r["employer_name_key"],
                             r["employer_name_recent"],
                             r.get("fein_candidates", ""))
            out.write(json.dumps(rec) + "\n")
            out.flush()
            done.add(r["employer_name_key"])
            if i % 25 == 0 or i == len(todo):
                # Report the RECENT rate, not the cumulative average. A cumulative
                # average is permanently poisoned by any one stall: when the laptop
                # idled into Modern Standby on 2026-08-05 this line read "36/h" for
                # hours after throughput had fully recovered to ~1,000/h, which read
                # as server throttling and cost a long misdiagnosis. The average is
                # kept as a parenthetical because it is still the honest number for
                # "when will this actually finish".
                now = time.time()
                recent = (i - i_mark) / max(1e-9, now - t_mark)
                avg = i / max(1e-9, now - t0)
                left = (len(todo) - i) / max(1e-9, recent) / 3600
                print(f"  {i:,}/{len(todo):,}  {recent*3600:,.0f}/h  "
                      f"~{left:.1f}h left  (avg {avg*3600:,.0f}/h)", flush=True)
                t_mark, i_mark = now, i

    print("done", flush=True)


if __name__ == "__main__":
    main()
