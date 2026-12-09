# Demo script

Written 2026-08-18. Every number below was queried live from `employer_objects` and `qa_checks`
on that date, not copied from the docs. Re-verify before presenting if anything rebuilds.

Target length **10 minutes**. A 5-minute cut is marked at the end.

**Redact employer names if this is recorded and published.** Live in-app names are fine, per
CLAUDE.md.

---

## Verified numbers, quote only these

| Fact | Value |
|---|---|
| Employers in scope | 10,509 |
| Certified LCA filings | 158,309 |
| Tiers | CRITICAL **23**, HIGH **62**, MEDIUM **162**, LOW **10,262** |
| The queue (above LOW) | **247** |
| QA checks | **72 of 72 PASS** |
| Rank 1 | `DIGITAL TECHNOLOGIES LLC`, Duncanville, score **73**, CRITICAL, 8 signals |
| Wheatland Rd, Duncanville | **34 employers, 1,026 certified LCAs**, 16 of them above LOW |
| One POC person | on **10** of those 34 companies |

**Do not say 35 and 1,027.** That is a city-wide count and it sweeps in an unrelated filer.

---

## Beat 1. The gap, 45 seconds

> Three federal and state agencies hold the records that would expose an H-1B ghost employer,
> and none of them can see the other two.
>
> The Department of Labor certifies a Labor Condition Application **by attestation**. Nobody
> visits. Nobody verifies the job exists. So a shell entity can hold a certified LCA for a job
> that was never real, and DOL's records will look completely clean.
>
> USCIS adjudicates one petition at a time. An officer opening a case cannot see that this same
> petitioner filed 34 others, or that eight other petitioners share its address, its phone
> number, and the name of the person who signed the form.
>
> The state business registry knows when the company was actually formed, and neither federal
> agency ever asks.
>
> The fraud does not hide inside any one record. It only exists in the space between them, and
> nobody joins them. That gap is the entire product.

## Beat 2. What the system claims, 30 seconds

Say this early and mean it. It is the credibility of the whole demo.

> This system **never asserts fraud**. That is not a legal disclaimer bolted on at the end, it
> is a design constraint that governs every transform and every string of UI copy.
>
> The only claim it supports is this: government records contradict each other in ways that are
> hard to explain innocently, and a human being should look.
>
> The output is a **review priority**, not a finding. There is deliberately no "confirmed fraud"
> button anywhere in this application. A reviewer refers a case onward. They do not adjudicate
> it in my tool.

## Beat 3. The data, 45 seconds

> Four sources, all public, all government.
>
> **DOL LCA disclosure data.** Three fiscal years, roughly 2.4 million rows nationally. One row
> per application. It carries the employer, the address, the phone, the job title, the wage,
> the worksite, the attorney, the preparer, and the employer's own named point of contact.
>
> **USCIS H-1B Employer Data Hub.** Employer by fiscal year, approvals and denials. This is the
> reality check: DOL says a job was certified, USCIS says whether a petition was ever actually
> filed and decided against it.
>
> **BLS Occupational Employment and Wage Statistics.** The Texas median wage for every
> occupation code, so an offered wage can be read against the real market and not just against
> the employer's own attestation.
>
> **The Texas Comptroller business registry.** Scraped for all 10,509 employers, no sampling.
> Entity status, right to transact, state of formation, registered agent, officers.
>
> Scope is Texas. 10,509 employers, 158,309 certified filings.

**If asked why Texas:** the registry has a usable public API and the pipeline needed a state
where entity resolution could be verified rather than assumed. The LCA, USCIS and BLS layer is
state-agnostic and scales to roughly 600,000 employers nationally with no change.

## Beat 4. How the pipeline works, 90 seconds

Show the lineage graph in Foundry while saying this. Five words: **narrow, enrich, collapse,
compare, score.**

> `clean_lca` narrows 2.4 million national rows to 158,309: Texas employer, H-1B, certified
> only.
>
> `lca_enriched` joins BLS and computes the per-filing flags. Still one row per filing.
>
> **Then the grain changes, exactly once, at `employer_base`.** 158,309 filings collapse to
> 10,509 employers. Grain is the number one source of bugs in a pipeline like this, so it is
> written in a comment at the top of every single transform, and it changes in exactly one
> place.
>
> Then four transforms run **in parallel off the same filing-grain input**, each producing
> exactly 10,509 rows.
>
> `employer_network` builds address, phone and representation clusters. `employer_uscis` left
> joins the federal hub. `employer_behavior` computes filing burst, withdrawal rate and
> attestation flags. `employer_duplication` computes the title and wage template features.
>
> `employer_graph` is the interesting one. Nodes are employers, addresses, phones, preparers,
> attorneys, officers and points of contact. Edges are shared attributes. It computes connected
> components, because the core idea here is **score the component, not the company**. One entity
> with four filings is unremarkable. The same entity as one of nine sharing a preparer and a
> formation quarter is not.
>
> `employer_sos` joins the registry. `employer_scored` assigns every point. `employer_objects`
> shapes it for the Ontology.

**One thing worth calling out if you have the time,** because it is the kind of detail that
separates a working pipeline from a demo:

> There are two time windows and they are not interchangeable. LCA counts against USCIS
> petitions must use FY2024 plus FY2025 only, because USCIS FY2026 data does not exist yet.
> Count three years of LCAs against two years of petitions and every recent filer looks like a
> ghost. The ranking silently becomes a proxy for filing recency. Each feature states its window
> in a comment.

## Beat 5. The scoring model, 60 seconds

> **This is rules, not machine learning, and that is a deliberate choice I will defend.**
>
> There is no labeled ground truth. No public list of confirmed fraudulent H-1B employers exists
> to train on. Anyone who tells you they trained a model on this data is training on a proxy.
>
> And "34 certified positions, zero matched petitions, incorporated four months after the first
> filing" is evidence a supervisor can act on in a way that "0.87" is not. **Every point traces
> to a named fact in a government dataset.**
>
> There is a **dual track**. Large employers, 10 or more filings, score on statistical pattern:
> burst, wage floor, conversion ratio. Small employers score on entity identity and network
> position: formed within 18 months of first filing, dissolved but still filing, an officer
> across three or more entities.
>
> That split exists because statistical rules with minimum-count gates are **structurally blind
> to small entities**, and small entities are exactly where this problem concentrates. A rule
> that needs 10 filings to fire will never see a one-filing shell.
>
> Two rules ignore the split entirely, because they are logical impossibilities rather than
> statistical patterns. Filing before you incorporated is 40 points on either track.

**Then say the part that matters most:**

> The language model is **nowhere near the score**. Scoring is one auditable transform.
> Reproducibility matters and nondeterminism buys nothing here.

## Beat 6. The guardrails, 60 seconds

This beat is what makes a technical audience believe the rest. Pick two, do not do all four.

> **Null is not a finding, and this is the single biggest risk in the system.** 36.6 percent of
> employers get no usable answer from the Texas registry, mostly because the registry publishes
> no FEIN for them. If the app renders that as a blank registry panel, a human reads "no record
> of this company exists", which is the strongest possible ghost signal, manufactured entirely
> out of a publication gap. So the UI shows an explicit coverage message, and the AI prompt
> names the three specific non-answers and forbids converting any absence into evidence.

> **The multi-tenancy allowlist.** A shared address is only suspicious if it is not an office
> building. One law firm here has 406 employers sharing it. Ungated, that is a 406-node hairball
> that would dominate the graph and every score attached to it. Gated, it contributes a cluster
> of one. Both numbers are on the object, side by side, labelled before and after, so a reviewer
> can see and challenge a suppression that already happened.

> **The intrinsic-evidence gate.** An employer with no intrinsic contradiction is held at LOW
> whatever its relational score, because sharing a building and a law firm with other companies
> is not by itself a contradiction. That means an employer can read a score of 41 and still sit
> in LOW. **So the queue sorts by tier first, then score.**

> **72 automated QA checks, all passing.** And the ones I am proudest of are not value checks,
> they are structural. One asserts the tier distribution in the Ontology-backing dataset matches
> the scoring dataset, because those two silently diverged for a day and nothing was red. One
> asserts every scoring rule has fired at least once, because a rule was found that had **never
> fired since the day it was written**, scoped to the wrong track, and all the checks were green
> the whole time. Checks that ask whether a value is right will not catch a pipeline that is
> failing structurally.


Continued: `demo-script-app.md` (beats 7-8), `demo-script-close.md` (beat 9, hazards, 5-minute cut).
