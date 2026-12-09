# 017 - Absence from the USCIS hub is only evidence for employers that could have appeared in it

Date: 2026-08-16. Built and verified at commit `314a042`.

## Context

`absent_from_uscis_hub` awards 15 INTRINSIC points on `in_uscis_hub == 0`. It is one of the
strongest rules in the system and one of only two that can put a small employer in the queue
on its own.

The USCIS hub is built from FY2024 and FY2025 employer data. The federal fiscal year ends
September 30, so the hub cannot contain a petition for an employer whose first LCA postdates
2025-09-30. For those employers the flag was not measuring anything about the employer. It
was measuring the edge of the dataset.

Found 2026-08-16 while assembling a demo case, not by a QA check.

## Decision

Guard the rule on `first_filing_date <= USCIS_WINDOW_END`, a new constant set to
`2025-09-30`. `isNotNull` is explicit, so a missing filing date yields no points rather than
free points.

**This is a floor, not a complete fix, and the code says so.** A petition follows its LCA by
weeks or months, so an employer whose first filing lands in the last weeks of the window is
still only partly exposed and can be absent for reasons the data guarantees. Tightening it
needs a measured LCA-to-petition lag and there is no ground truth for one yet. The floor
removes the cases that are unambiguous.

**The constant must be bumped whenever USCIS data is refreshed.** A stale value silently
suppresses a real signal, which is the quiet direction of this failure, so the comment on the
constant says this in capitals.

## Evidence

Measured before the fix: **10 employers above LOW carried the flag despite a first filing
after the window closed**, 3 CRITICAL and 7 HIGH. Statewide, **606 employers** are absent from
the hub with a first filing after 2025-09-30.

Three of the ten were in the Duncanville cluster, the single most suspicious group in the
dataset, which is what makes this worth recording rather than just fixing: the flag was
inflating exactly the employers a demo would have pointed at. `ARTIFICIAL INTELLIGENCE LLC`
and `AUGMENTED REALITY TECHNOLOGIES LLC` were CRITICAL 64 and are now HIGH 49.

After the fix, in the built dataset:

- employers scoring `absent_from_uscis_hub` with a first filing after the window: **0**
- the same, above LOW: **0**
- `qa_checks`: **52 of 52 PASS**

## Relationship to trap 14

Trap 14 is about coalescing a null measurement to zero and having a `<=` rule read it as the
worst possible value. This is the same failure one layer out. Nothing is null here and nothing
is coalesced. The employer genuinely is absent from the hub. The defect is that the absence
was **structurally guaranteed** by the data window and was still scored as an observation
about the employer.

The generalizable rule, and the reason this is a decision rather than a bug fix: **before
scoring an absence, ask whether the subject was ever in a position to be present.** Trap 14
asks whether the measurement exists; this asks whether the measurement was possible. Both
render a coverage gap as a confident finding, which is the failure the whole pipeline is
built to avoid.

## Consequences

- `first_filing_date` is now emitted on `employer_scored` so the guard is auditable from the
  row and so `qa_checks` can assert it. **No QA row asserts it yet**; the regression check
  belongs in `qa_checks` and is the obvious next addition.
- Tier movement from this decision is entangled with decision 016, which landed in the same
  build. Net across both: 29/80/233/10,167 became 42/97/253/10,117. This decision pushes
  down and 016 pushes up.
- `trap 14` in `../reference/traps.md` should eventually carry a pointer to this as its
  sibling case. Not added yet.
