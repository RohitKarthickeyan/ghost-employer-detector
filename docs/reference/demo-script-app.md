# Demo script: beats 7-8

Split from `demo-script.md`.

## Beat 7. The application, 3 minutes

Workshop module: **Ghost Employer Investigator**,
`ri.workshop.main.module.93b13a60-9cad-41f0-898b-cc699a7026c8`.

### Tab 1, the Investigator Queue

> This is the whole thesis in one screen. 12,323 employers reduced to **262**.
>
> 27 CRITICAL, 58 HIGH, 177 MEDIUM.
>
> And the most important column is not the score. It is **`scoreReasons`**, right there in the
> row. Every rule that fired and the points it carried. An investigator can dismiss a case
> without ever opening it, and that is what makes this a queue and not a black box.

Filter to CRITICAL. **Point at the clustering without having engineered it:**

> Look at the top ten. Nine of them are the same city, and I never told the system that
> Duncanville was interesting. It got there from addresses, phone numbers and shared points of
> contact.

**Be honest about rank 20 before anyone asks.** `Spray Engineering Devices US Inc` scores 60, CRITICAL:

> Rank twenty is a false positive and I know it is. It is the US arm of a 30-year-old Indian
> process-engineering firm with a hundred patents. One filing, an inactive registry status, and
> a shared address put it here. A prioritization system that produces zero false positives in
> the CRITICAL tier has a threshold set too high to be useful, and the cost of this one is
> that somebody spends four minutes on Google.

### Tab 2, Employer Detail

Click `DIGITAL TECHNOLOGIES LLC`.

> Score 73. Eight independent contradictions. 17 certified filings.
>
> **Identity as filed, beside the registry's version.** Registered in Texas as a **Wyoming** LLC.
> Registered agent is another LLC. Two officers on record.
>
> Note what the app is **not** doing: it is showing a formation date but explicitly labelling it
> an effective registration date, because that value resets when an entity re-registers. It is
> not a formation date and the UI will not let you compare it to a filing date.
>
> **USCIS.** In the hub. One adjudicated petition. Matched to new employment or change of
> employer: **zero**. Conversion ratio zero.
>
> That is the central contradiction. DOL certified 17 applications, 16 of them for new employment. The
> agency that actually decides whether a worker may be hired shows no corresponding
> new-employment petition at all.
>
> **Wages.** Mean offered wage **$86,555**. Mean prevailing wage **$86,555**. Identical to the
> dollar, on all 17 filings.
>
> **Dispersion.** 16 distinct job titles across 17 filings. 7 occupational groups. **9 states.**
> Adjunct lecturer in Brooklyn. Network administrator in San Jose. SAP supply chain analyst in
> Ohio. Senior mainframe engineer in North Carolina.
>
> **Network.** 17 employers at this address after the allowlist. 3 sharing the phone. And **10
> sharing this employer's own named point of contact**, one person, on ten companies.
>
> **The filings table** is the evidence. Every case number, date, title, wage and worksite behind
> the score, one click from the number.

**Say the correction out loud. It is the strongest credibility moment in the demo:**

> One thing I want to be precise about, because it is the entire premise of the project.
> **This is not a 16-person company. I have no idea how many people work here and neither does
> any dataset in this pipeline.** Certified positions are certifications. Not hires, not
> employees. Nothing here records employment. That distinction is exactly what the zero USCIS
> petitions calls into question, and if I blurred it I would be asserting the very thing the
> system is designed not to assert.

### Tab 3, the Component

**Gate this tab on `componentDrawable`, NOT on `componentReviewable`.** Corrected 2026-08-18.
`DIGITAL TECHNOLOGIES LLC` is `componentReviewable = 0` at component size 31, but
`componentDrawable = 1`. The two flags exist precisely to separate these questions: reviewable
gates **scoring**, drawable gates **the picture**. An oversized component stays drawable when no
attorney, law firm or preparer value holds it together and corroborated edges are the majority,
because the shared-facilitator explanation does not apply to it.

Gate on reviewable and the tab closes on the demo employer for no good reason. This distinction
is worth 15 seconds on stage:

> This component is 31 employers, which is over the threshold where I let a component carry
> points, because groups that large are usually a law firm's client list. So it scores nothing
> here. But it is still safe to *look* at, because nothing shared by an attorney or a preparer is
> holding it together. Those are two different questions and the system answers them separately.

**The connected-employers table is the strongest single screen in the demo.** From the selected
employer, traverse `edgesAsSource` and `edgesAsTarget`, union them, filter `linkTypesList` on one
attribute type, then traverse back to Employer. Filtered to `poc` on the demo employer it returns
**26 employers**, 25 of them also sharing the address, all 25 `corroborated`.

`CLOUD BIG DATA TECHNOLOGIES LLC`, the company Bloomberg actually named, is a row in that table.

**Say 26 and 10 are answering different questions, or do not put them on screen together.**
`gatedPocPersonCluster` is 10: how many employers name the *same* person. The 26 is how many are
POC-linked at all, across every point of contact on every filing. `employerPocName` shows only
the most recent one, and this employer has two. A screen showing 26 beside a panel reading 10
contradicts itself, and that is exactly what a sharp reviewer catches.

### The AI explanation

> The narrative on the detail page is written by an **AIP Logic** function, and it is worth
> saying exactly what it is allowed to do.
>
> It writes prose. That is all. The action it calls can reach **exactly one property**,
> `risk_explanation`. It structurally cannot touch the score or the tier. A language model
> writes the summary and never assigns a point.
>
> The prompt is mostly guardrails. It is forbidden nine specific words including fraud, scheme
> and shell. It is told which fields mean "we could not find out" as opposed to "there is
> nothing there". It is required to name the single thing a human should check first, and to
> name the most plausible innocent explanation that would need ruling out. And it ends with one
> plain-language line, because the person who acts on this is not necessarily the person who
> understands immigration paperwork.

## Beat 8. The reveal, 90 seconds

**Set it up before you search. The setup is the demo, not the search result.**

> Everything you have seen came from three government datasets and a state registry. The
> pipeline has never read a news article. It does not know what a news article is.
>
> It ranked this employer seventh out of 12,323 on arithmetic, and the six above it share its road.
>
> Now. This is the employer's own named point of contact, from Section C of the Department of
> Labor form. The employer wrote this name themselves. It is on 10 of the 34 companies on this
> road.

Copy `SRINIVASA REDDY KANDI` from the screen. Search it.

Bloomberg, July 2024: "Thousands of US Work Visas Are Going to Middlemen Gaming the System."
USCIS confirmed in August 2024 that it had opened fraud investigations. Reddy denies wrongdoing
and told Bloomberg he is only a registered agent for the companies.

> The reporting names 13 related companies.
>
> **This pipeline found 34 on one road, holding 1,145 certified labor condition applications.**

**Now the discipline beat. Do not skip it. It is worth more than the reveal.**

> I want to be careful about what this does and does not prove, because it would be easy to
> overclaim here and the whole system is built not to.
>
> The published reporting is about **lottery multi-registration**, entering the same beneficiary
> through many related entities to multiply the odds of selection. **That is not what this
> employer's row shows.** One of its 17 filings is even cap-subject. It is not a lottery filer.
>
> What the outside reporting corroborates is **the network and the address**, not this specific
> company's conduct. And that is the honest version, so that is the version I say.
>
> There is also something in the data the reporting does not cover. The largest month in this
> cluster's entire history is **December 2025**, well after that investigation was published.
> 599 certified applications in three weeks, 52 percent of everything the cluster has ever
> filed, across 21 entities, eleven of which filed between 50 and 57 each.
>
> And it did not stop there: June 2026 brought 98 more, from four entities. My data ends in
> September 2026, so I cannot tell you what happened after. Absence past the edge of the window
> is not evidence of anything.

**Then land it:**

> The point is not that I found a case that was already in the newspaper. The point is that the
> case that was in the newspaper is **the one case where I can check my own work**, and the
> system independently put that road at the top of the queue from public records alone.
>
> There are 245 employers in this queue off that road. Nobody has written about those.
