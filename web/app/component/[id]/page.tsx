import { notFound } from "next/navigation";
import { getComponent } from "../../../lib/data";

const TIER_COLOR: Record<string, string> = { CRITICAL: "#a40000", HIGH: "#b35300", MEDIUM: "#c9a800", LOW: "#888" };
const S = 560, C = S / 2, R = S / 2 - 50;

export default async function ComponentPage({ params }: { params: Promise<{ id: string }> }) {
  const id = decodeURIComponent((await params).id);
  const { members, edges } = getComponent(id);
  if (!members.length) notFound();
  const h = members[0];
  const href = (eid: string) => `/employer/${encodeURIComponent(eid)}`;

  if (h.component_drawable !== 1) {
    return (
      <main>
        <p><a href="/">Back to queue</a></p>
        <h1>Linked group {id}</h1>
        <p>This component is a multi-tenancy artifact and is not a workable group.</p>
      </main>
    );
  }

  // ponytail: circular layout, fine for the 2 to 25 drawable sizes; force layout if larger groups get drawn
  const pos = new Map(members.map((m, i) => {
    const a = (2 * Math.PI * i) / members.length;
    return [m.employer_id, { x: C + R * Math.cos(a), y: C + R * Math.sin(a) }];
  }));
  const maxF = Math.max(...members.map((m) => m.filing_count), 1);

  return (
    <main>
      <p><a href="/">Back to queue</a></p>
      <h1>Linked group {id}</h1>
      <p className="lede">
        These employers share filing attributes after the multi-tenancy allowlist. Shared records are
        a reason to review the group together, not evidence of wrongdoing.
      </p>
      <table className="kv"><tbody>
        <tr><th scope="row">Employers</th><td>{String(h.component_size ?? members.length)}</td></tr>
        <tr><th scope="row">Linked by</th><td>{String(h.component_edge_types ?? "").replace(/,/g, ", ")}</td></tr>
        <tr><th scope="row">Link type count</th><td>{String(h.component_link_type_count ?? "")}</td></tr>
        <tr><th scope="row">Employers with zero USCIS adjudications</th><td>{String(h.component_zero_adjudicated ?? "")}</td></tr>
      </tbody></table>
      {h.component_reviewable !== 1 && (
        <p>This group is larger than a workable review set; it is drawn for context only.</p>
      )}

      <svg width={S} height={S} viewBox={`0 0 ${S} ${S}`} role="img" aria-label="Employers linked by shared filing attributes">
        {edges.map((e) => {
          const a = pos.get(e.src), b = pos.get(e.dst);
          return a && b && (
            <line key={e.edge_id} x1={a.x} y1={a.y} x2={b.x} y2={b.y} stroke="#bbb">
              <title>{e.link_types_list.join(", ")}</title>
            </line>
          );
        })}
        {members.map((m) => {
          const p = pos.get(m.employer_id)!;
          return (
            <a key={m.employer_id} href={href(m.employer_id)}>
              <circle cx={p.x} cy={p.y} r={5 + 15 * Math.sqrt(m.filing_count / maxF)} fill={TIER_COLOR[m.risk_tier]} />
              <title>{`${m.employer_name} (${m.risk_tier}, ${m.filing_count} filings)`}</title>
            </a>
          );
        })}
      </svg>

      <table>
        <thead><tr><th>Employer</th><th>City</th><th>Tier</th><th>Score</th><th>Filings</th><th>USCIS adjudicated</th><th>First filing</th></tr></thead>
        <tbody>
          {members.map((m) => (
            <tr key={m.employer_id}>
              <td><a href={href(m.employer_id)}>{m.employer_name}</a></td>
              <td>{m.employer_city}</td>
              <td className={`tier-${m.risk_tier}`}>{m.risk_tier}</td>
              <td>{m.risk_score}</td>
              <td>{m.filing_count}</td>
              <td>{String(m.adjudicated_all ?? "")}</td>
              <td>{String(m.first_filing_date ?? "")}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
