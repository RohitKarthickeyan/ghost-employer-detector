# Demo script: close, hazards, 5-minute cut

Split from `demo-script.md`.

## Beat 9. Limitations and close, 45 seconds

Say these unprompted. Volunteering limitations is more persuasive than surviving them.

> **Name matching is imperfect.** DBA variants and post-merger renames mean a null conversion
> ratio can be a failed join or a genuine absence of petitions, and the data cannot distinguish
> those two.
>
> **Zero adjudication is a confounded validation proxy.** With no ground truth, the only way to
> test a new signal is against hub absence, which is contaminated by that same join problem. Any
> signal correlated with employer size will look artificially good. I treat lift as directional
> and never as accuracy.
>
> **State-level wages lose metro granularity.** Austin and Dallas real wages exceed the Texas
> median, so legitimate employers there look like they underpay.

Close on the reframe. It is the strongest forward-looking idea in the project:

> A batch investigator queue is inherently post-hoc. It runs after the visas issue and after the
> money changes hands.
>
> The higher-leverage version of this is the **same pipeline, a different consumer**: a
> petitioner risk profile surfaced to a USCIS officer **at adjudication**, so the person deciding
> the case can see the cross-case context they are structurally prevented from seeing today.
>
> The pipeline does not change. Only who reads it does.

---

## Live hazards, read before presenting

1. **Tab 3 must gate on `componentDrawable`, not `componentReviewable`.** The demo employer is
   `reviewable = 0`, `drawable = 1`. Gate on the wrong one and the tab closes for no reason.
   Corrected 2026-08-18; the earlier version of this script had it backwards.
2. **Rank 20 (Spray Engineering) is a known false positive.** Address it before the audience does.
3. **The AI explanation may not mention the cluster or the POC.** Whether the prompt edit in
   `aip-logic-spec.md` has been applied to the live function is not verifiable from here. **Read
   the generated paragraph on screen during rehearsal.** If it cites a rule with no number, or
   says anything about the other employers beyond how many share an attribute, do not read it
   aloud. Talk over the screen instead.
4. **The reveal depends on a live Google search.** Rehearse it, and take a screenshot as backup.
   Search results move.
5. **Do not say "16-person company" or any employee count.** See beat 7.
5b. **NEVER call Duncanville dormant, quiet, or wound down. Re-measured 2026-12-09.** Outside
   December 2025 (599), the cluster's peak month is **June, three years running: 59 filings in
   June 2024, 70 in June 2025, 98 in June 2026.** Jan-Feb-Mar reads 1, 1, 5 in 2024, 0, 1, 2 in
   2025 and 0, 1, 3 in 2026: **the same lull precedes every June.** Any recency claim anchored to
   a window edge measures seasonality and reports it as activity. This is decision
   002 (the filing peak is April to June) and decision 017 (absence past the window edge is not
   evidence) arriving together, and it is easy to walk into: it was walked into on 2026-08-23
   while comparing Duncanville to the Slesha cluster.
   **The honest framing:** June 2026 came in at 98, so the December 2025 wave was not a finale.
   The data ends September 2026; nothing after that is evidence either way.
6. **Do not tell the lottery story on this employer's screen.** Beat 8 handles this.
7. **`foundry-repo` local clone is 4 commits behind origin** as of 2026-08-18, and
   `employer_objects` carries a `component_drawable` column that does not exist in the local
   checkout. If you plan to show transform source code on screen, `git pull` first or you will
   be showing code that is not what built the data.

---

## The 5-minute cut

Beats 1, 2, 7 and 8 only.

Open with the gap between the three agencies. State the claim the system makes and does not
make. Show the queue: 12,323 to 262, and `scoreReasons` in the row. Open the demo employer, and
give exactly three facts: **17 certifications against zero matched petitions, offered wage equal
to prevailing wage to the dollar on all 17, and 16 job titles across 9 states**. Say the
certifications-are-not-employees correction. Then the reveal, including the discipline beat about
lottery registration, which is not optional even in the short version.

Cut beats 4, 5, 6 and 9 entirely. If asked how it works, one sentence: **four government
datasets, one grain change, a rules engine where every point traces to a named fact, and a
language model that writes prose and is structurally unable to touch the score.**
