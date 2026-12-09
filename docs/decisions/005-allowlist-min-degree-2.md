# 005: The allowlist floors at degree 2, not 5

Date 2026-08-08. Phase B.

## Context

`graph_hub_attributes` reports attribute values at degree >= 5. The obvious default was to
build the multi-tenancy allowlist over the same population, since that is the table Phase B was
written to review.

## Decision

`ALLOWLIST_MIN_DEGREE = 2`. The allowlist evaluates every shared attribute value held by two or
more employers, not just those at degree 5 and above.

## Evidence

`EXCLUSIVE_ATTRIBUTE_DEGREE = 3` means a single uncorroborated attribute at degree 3 or below is
an edge on its own, the strongest tier in the graph.

**698 values at degree 2 or 3 are paralegals and associates at firms that are themselves already
allowlisted**, each holding two or three clients. At a floor of 5 every one of them survives as
an exclusive-tier edge, welding together clients whose only real connection is that the same
firm assigned them the same staff member.

Measured effect of dropping the floor to 2, holding everything else constant: largest component
goes from 103 to 44, components over 25 from 12 to 3, employers in oversized components from 609
to 103.

**Most of that improvement comes from the low-degree band, which the degree-5 floor cannot
see at all.**

## Consequences

- The allowlist table is 8,312 rows rather than roughly 2,400. Still small.
- `graph_hub_attributes` remains a degree-5 **review** table and is correct as such. It is not
  the right input for the allowlist and should not be repurposed as one.
- A future session tempted to align the two floors "for consistency" would silently restore
  3,632 exclusive-tier edges. Do not.

## Related

The 103-employer component that survives at 44 is held together by small firms under the degree
cap (Sidley Austin 6, Baker and Hostetler 10, Jethmalani and Nallaseth 9, Goel and Anderson 4).
That residue is a threshold question for `EXCLUSIVE_ATTRIBUTE_DEGREE` itself, not something the
allowlist can or should fix. See `../progress/04-allowlist.md`.
