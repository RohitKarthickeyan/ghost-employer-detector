# Registry scraper

Split from `registry-api.md`.

## Scraper

`prep/scrape_sos.py`. Uses the same normalization as the transforms by importing
`prep/normalize.py` directly, per trap 5.

The scraper writes only the raw cache, `out/sos_cache.jsonl`. Resolution is a separate step,
`prep/resolve_sos.py`, which emits `out/sos_results.csv`, one row per worklist key, 10,509
rows, no nulls anywhere.

**Registry attributes**, populated **only** on a FEIN-confirmed match: `legal_entity_name`,
`dba_name`, `formation_date`, `entity_status`, `right_to_transact`, `state_of_formation`,
`sos_file_number`, `fei_number`, `taxpayer_id`, `registered_agent`, `registered_address`,
`officer_count`, `officer_name`, `officer_names`, `formation_date_reliable`,
`formation_date_reliable_reason`. An unconfirmed candidate's name goes to
`unconfirmed_candidate_name` instead, never into these columns: a different company's
formation date reaching `formation_date` feeds the 40-point flag a fact about someone else.

**Coverage state**, populated on every row: `sos_checked`, `sos_matched`, `sos_outcome`,
`sos_evidence_usable`, `sos_fein_published`, `sos_fein_via_taxpayer_id`,
`sos_name_only_candidate`, `sos_search_results`, `sos_details_retrieved`,
`sos_detail_refused`, `sos_candidate_count`, `sos_error`.

### `sos_outcome`, and why one boolean is not enough

| Outcome | `sos_evidence_usable` | Meaning |
|---|---|---|
| `fein_confirmed` | 1 | a franchise taxpayer carries this employer's FEIN |
| `fein_mismatch` | 1 | the registry published FEINs for the candidates and none is this employer's |
| `no_search_result` | 1 | the name search returned nothing at all |
| `no_fein_published` | **0** | entities found, registry publishes no FEIN for any of them |
| `no_franchise_detail` | **0** | entities found, the detail endpoint refuses all of them |
| `search_error` | **0** | every search attempt errored |
| `not_checked` | **0** | set in the transform for a left-join miss only |

`sos_evidence_usable = 0` is the column that keeps a coverage gap from being read as
"this employer does not exist", which is the strongest ghost signal in the system.
**Every registry-derived point must gate on it.**

### Operating it

```
PYTHONPATH=prep python prep/scrape_sos.py     # skips keys already in out/sos_cache.jsonl
```

Roughly 1,000 keys/hour. The full 10,509-key worklist is about 10 to 11 hours. Killing it
mid-write leaves one truncated line; `load_done` skips unparseable lines and those keys are
simply re-fetched.

**`load_done` used to count an error line as done**, so a key whose only cached record was an
error was never retried on resume and the scraper reported nothing left to do while 136 of
10,509 keys (1.3 percent) silently held no data. **Fixed 2026-08-08.** A line now suppresses
a retry only when it has at least one detail record or recorded no error at all. Verified
against the real `out/` cache: `worklist 10,509 | cached 10,373 | to fetch 136`.

Because of that fix, a **detail-level** failure must be written to `detail_errors` and not to
`error`. The detail endpoint's "not set up for Franchise Tax" 400 is permanent, and putting
it in `error` would make the key retryable on every resume forever.

`prep/refetch_sos.py` selects keys **by outcome** rather than by absence from the cache, which
is the only way to reach a key whose cache line is present but empty. It writes
`out/refetch_report.csv`, one row per key with its before and after state.

**Only one instance may run.** Two started ~20 keys apart each loaded their own `done`
snapshot, could not see each other's writes, and raced the same list in lockstep, producing
865 duplicate fetches. The cache signature is an interleaved `26, 27, 26, 27` position
stream; a duplicated worklist would give `26, 26, 27, 27` instead.

`scrape_sos.py` takes an **OS byte-range lock** (`msvcrt.locking`, `fcntl.flock` on POSIX)
rather than a PID file, deliberately: the kernel releases it on process death by any means,
so a hard kill or power loss cannot leave a stale lock blocking an overnight resume.

**The progress rate is windowed, not cumulative.** A cumulative average stays poisoned for
hours after a stall and once caused a misdiagnosis of server throttling.

**This machine sleeps and that stalls long runs.** Modern Standby throttles rather than
freezes, so the counter creeps instead of stopping dead, which reads like rate limiting.
Balanced scheme is 30 min idle on AC, 5 min on battery. A long run needs a
`SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED)` holder for the scraper's
lifetime; omit `ES_DISPLAY_REQUIRED` so the screen still blanks. **Check Kernel-Power 507
events before blaming the server.**

---

## Why the manual break exists

The pipeline is a batch job, not a place for tens of thousands of outbound HTTP calls. So the
registry lookup runs separately (`prep/scrape_sos.py`, `prep/resolve_sos.py`) and the pipeline
reads `out/sos_results.csv`. In production this would be a scheduled connector doing the
identical thing.
