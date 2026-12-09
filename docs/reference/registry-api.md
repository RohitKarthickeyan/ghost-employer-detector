# Texas Comptroller registry

## It is a JSON API, not a web form

Two undocumented endpoints, taken from the search page's own AJAX calls. No CAPTCHA, no
login, no HTML parsing.

```
GET https://comptroller.texas.gov/data-search/franchise-tax?name=<urlencoded>
    -> {success, data: [{name, taxpayerId, mailingAddressZip}]}

GET https://comptroller.texas.gov/data-search/franchise-tax/<taxpayerId>
    -> {success, data: {taxpayerId, feiNumber, name, dbaName, mailingAddress*,
                        rightToTransactTX, stateOfFormation, sosRegistrationStatus,
                        effectiveSosRegistrationDate, sosFileNumber,
                        registeredAgentName, registeredOfficeAddress*, officerInfo[]}}
```

**`feiNumber` is the full 9-digit FEIN.** That is what makes FEIN-confirmed matching possible
and is the only real defence against the name-matching limitation.

**`officerInfo` is populated** (27 entries for AT&T, 5 for Whataburger), which makes the
"officer across 3+ entities" scenario viable. It is also **empty on 15.5 percent** of detail
records, always the same records whose `reportYear` is empty: an entity that has not yet
filed a franchise tax report has neither.

**`feiNumber` is null on 41 percent of detail records** (4,447 of 10,728). It is published
when `taxpayerId` begins with 1 and almost never when it begins with 3. So a FEIN-confirmed
non-match is often "the registry does not publish a FEIN for this entity" rather than "this
entity is not registered", and the two must not be collapsed.

**`taxpayerId` is 11 digits and encodes its own history.** A leading 1 means the number was
derived from the FEIN, and digits 2 to 10 **are** the FEIN, verified on 2,702 of 2,706 such
records. A leading 3 means the Comptroller assigned it, sequentially, at first registration
with the Comptroller. The convention changed around 2005: leading-1 numbers are 71 percent of
registrations in the 2000s, 11 percent in the 2010s and 3 percent in the 2020s.

`stateOfFormation` arrives with a leading space on every record (`" TX"`).
`sosFileNumber` and `effectiveSosRegistrationDate` both carry the literal string
`NOT REGISTERED` on 664 records.

---

## Querying it

**Search is a prefix match on legal name, and `employer_name_key` is the wrong query.** The
key's `&` to `AND` substitution breaks it: `CHARLES SCHWAB AND` returns nothing while
`CHARLES SCHWAB` returns 19.

### The two error codes are deterministic, not transient

Both were diagnosed live on 2026-08-08. Retrying an identical query reproduces them exactly,
so backoff does not help and only a different query does.

| Code | Meaning | Fix |
|---|---|---|
| **400** | the `name` parameter is longer than **50 characters** | use a shorter whole-word prefix |
| **413** | the prefix matched too many entities | use a **longer**, more specific prefix |

The 50 is exact, bisected: 50 characters returns 200, 51 returns 400.

413 is the response being too large, not the request. `University of`, `Texas A` and `W M`
all 413 while `Texas A&M University` returns 36 rows.

**So the ladder runs longest-first.** Query the full name, then drop trailing words one at a
time, skipping any prefix over 50 characters, and **stop descending at the first 413**
because every shorter prefix is broader still. The original scraper fell back to a shorter
two-word prefix on failure, which is exactly backwards, and that is what produced the 136
error-only keys.

The registry keeps leading articles that LCA drops, so `THE UNIVERSITY OF TEXAS AT AUSTIN` is
not reachable from `University of Texas...`. Worth one extra `The ` query.

### The detail endpoint refuses non-franchise taxpayers

`GET /franchise-tax/<taxpayerId>` answers HTTP 400 with
`{"success": false, "error": "Taxpayer Number N is not set up for Franchise Tax"}` for
entities in the taxpayer index that are not franchise taxpayers. Public universities and
government bodies look like this. **It is permanent**, so record it as a resolved outcome and
not as an error, or the key becomes retryable forever.

---

## Match rule: FEIN-confirmed only

A candidate counts as a match **only when its `feiNumber` equals the LCA `EMPLOYER_FEIN`**.

Name-only matching here would manufacture fraud signal rather than merely miss it, so
precision wins. Retain all candidates per key so the rule can be retuned without re-scraping.

Public universities and other non-franchise-taxpayers legitimately return no match. That is
`sos_matched = False`, **not a failure**, and it must stay distinguishable from
never-queried.

---

## `effectiveSosRegistrationDate` is NOT the formation date

It is the *effective registration* date. Re-registration, conversion, merger, or
reinstatement resets it.

| Entity | Date | Reality |
|---|---|---|
| AT&T Inc. | 10/02/1992 | plausible |
| American Airlines | 06/13/1934 | plausible |
| Whataburger Unit 266 Inc | 02/13/2004 | plausible |
| **Dell Technologies Inc.** | **06/26/2026** | **decades old** |

Fed unguarded into the 40-point "filed before incorporation" scenario, **Dell scores 40
points**. That flag is framed as a logical impossibility rather than a statistical pattern,
so a false positive there is especially damaging. Measured on the resolved cache, the
unguarded flag fires on **106 of 4,519** dated employers, among them Tesla, Ryan, Daikin,
Sunoco GP and Auctane.

### The `sosFileNumber` guard does not work. Do not reinstate it.

The obvious guard is that `sosFileNumber` is roughly sequential, so a low file number with a
recent effective date means re-registration. **Measured, it fires on zero of 10,064 records.**
Texas issues a **new** file number when an entity re-registers, so the file number and the
effective date always agree and cannot contradict each other. The 08-series bands per
registration year barely overlap and never reach back:

| Year | file-number range |
|---|---|
| 2009 | 800983435 to 801211856 |
| 2015 | 802124912 to 802362097 |
| 2020 | 803471710 to 803883834 |
| 2026 | 806308878 to 806710155 |

Dell Technologies Inc., fetched live 2026-08-08, holds `0806671479` with effective date
06/26/2026. Both are 2026. The file number guard does not flag the one case it was invented
for. Shipping it would have left the 40-point flag believing it was guarded.

### What does work: evidence the entity existed before the date

`formation_date_reliable` is 0 when any of these holds. Counts are against the 106 employers
whose unguarded flag would fire, and against all 4,519 dated rows:

| Signal | of 106 | of 4,519 |
|---|---|---|
| `stateOfFormation` is not TX (the date is a foreign qualification, not a formation) | 59 | 36.0 pct |
| `taxpayerId` implies a registration year more than 2 years earlier | 41 | 4.1 pct |
| `taxpayerId` starts with 1 and the date is 2010 or later (pre-2005 numbering) | 30 | 6.6 pct |
| `reportYear` predates the registration year | 3 | 0.1 pct |
| an officer `AGNT_ACTV_YR` predates the registration year | 3 | 0.1 pct |
| **any of the above** | **101** | **40.8 pct** |

Five survive: STAFFWORXS, VKAAS, KVISTA, Q TRADE INTERNATIONAL and AG FINTAX, all small
Texas-formed entities whose taxpayer numbers agree with their registration dates. That is the
population the flag exists for.

Carry the guard as an explicit `formation_date_reliable` boolean with its
`formation_date_reliable_reason`, and gate both date-based small-track scenarios on it. The
unguarded contradiction is still emitted as `sos_date_contradiction_unguarded` so it stays
reviewable, and it must never carry points.

---


Continued: `registry-scraper.md`.
