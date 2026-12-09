import { notFound } from "next/navigation";
import { getComponent } from "../../../lib/data";
import LinkFilter from "./LinkFilter";

const TIER_COLOR: Record<string, string> = { CRITICAL: "#a40000", HIGH: "#b35300", MEDIUM: "#d4b106", LOW: "#9aa0a8" };
const S = 880, C = S / 2, R = 240;
const LINK_LABEL: Record<string, string> = {
  address: "Address", phone: "Phone", poc: "Point of contact", attorney: "Attorney", lawfirm: "Law firm", preparer: "Preparer",
};
const short = (n: string) => {
  const t = n.replace(/[,.]/g, "").replace(/\s+(LLC|INC|CORP|CORPORATION|LTD|LP|PLLC|CO)$/i, "");
  return t.length > 24 ? t.slice(0, 23) + "\u2026" : t;
};

export default async function ComponentPage({ params, searchParams }: {
  params: Promise<{ id: string }>; searchParams: Promise<{ from?: string; link?: string | string[] }>;
}) {
  const id = decodeURIComponent((await params).id);
  const sp = await searchParams;
  const from = sp.from;
  const links = (Array.isArray(sp.link) ? sp.link : sp.link ? [sp.link] : []).filter(Boolean);
  const linkQs = links.map((t) => `link=${encodeURIComponent(t)}`).join("&");
  const linkWords = links.map((t) => (LINK_LABEL[t] ?? t).toLowerCase()).join(" or ");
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

  const typeCount = new Map<string, number>();
  for (const e of edges) for (const t of e.link_types_list) typeCount.set(t, (typeCount.get(t) ?? 0) + 1);
  const options = [...typeCount].sort((a, b) => b[1] - a[1])
    .map(([t, n]): [string, string] => [t, `${LINK_LABEL[t] ?? t} (${n} links)`]);
  const shownEdges = links.length ? edges.filter((e) => links.some((t) => e.link_types_list.includes(t))) : edges;
  const linked = new Set(shownEdges.flatMap((e) => [e.src, e.dst]));
  const shown = links.length ? members.filter((m) => linked.has(m.employer_id)) : members;

  // ponytail: circular layout with radial labels, readable to about 40 members; force layout if larger groups get drawn
  const pos = new Map(shown.map((m, i) => {
    const a = (2 * Math.PI * i) / shown.length - Math.PI / 2;
    return [m.employer_id, { i, a, x: C + R * Math.cos(a), y: C + R * Math.sin(a) }];
  }));
  const here = from ? pos.get(from)?.i : undefined;
  const shared = new Map<string, string[]>();
  for (const e of shownEdges) {
    if (e.src === from) shared.set(e.dst, e.link_types_list);
    else if (e.dst === from) shared.set(e.src, e.link_types_list);
  }
  const rows = here == null ? shown : shown.filter((m) => m.employer_id === from || shared.has(m.employer_id));
  const by = links.length ? ` by ${linkWords}` : "";
  const focusHref = (eid: string) =>
    `/component/${encodeURIComponent(id)}?from=${encodeURIComponent(eid)}${linkQs ? `&${linkQs}` : ""}`;
  const allHref = `/component/${encodeURIComponent(id)}${linkQs ? `?${linkQs}` : ""}`;
  const clearHref = `/component/${encodeURIComponent(id)}${from ? `?from=${encodeURIComponent(from)}` : ""}`;
  // Hovering node i highlights edges classed e<i>; the origin employer's edges show until something is hovered.
  const css = shown.map((_, i) => `.graph svg:has(#n${i}:hover) line.e${i}{opacity:1;stroke:#2457c5;stroke-width:1.6}`).join("")
    + (here == null ? "" : `.graph svg:not(:has(a:hover)) line.e${here}{stroke:#2457c5;stroke-width:1.4}`);
  const maxF = Math.max(...shown.map((m) => m.filing_count), 1);

  return (
    <main>
      <p className="back"><a href="/">Back to queue</a></p>
      <h1>Linked group {id}</h1>
      <p className="lede">
        These employers share filing attributes after the multi-tenancy allowlist. Shared records are
        a reason to review the group together, not evidence of wrongdoing.
      </p>
      <table className="kv" style={{ maxWidth: 520 }}><tbody>
        <tr><th scope="row">Employers</th><td>{String(h.component_size ?? members.length)}</td></tr>
        <tr><th scope="row">Linked by</th><td>{String(h.component_edge_types ?? "").replace(/,/g, ", ")}</td></tr>
        <tr><th scope="row">Link type count</th><td>{String(h.component_link_type_count ?? "")}</td></tr>
        <tr><th scope="row">Employers with zero USCIS adjudications</th><td>{String(h.component_zero_adjudicated ?? "")}</td></tr>
      </tbody></table>
      {h.component_reviewable !== 1 && (
        <p>This group is larger than a workable review set; it is drawn for context only.</p>
      )}

      <LinkFilter options={options} value={links} from={from} clearHref={clearHref} />
      <p className="muted">
        {links.length
          ? `${shown.length} of ${members.length} employers linked by ${linkWords} (${shownEdges.length} links).`
          : `${members.length} employers, ${edges.length} links, all relation types.`}
      </p>

      <div className="graph">
        <style>{css}</style>
        <svg width={S} height={S} viewBox={`0 0 ${S} ${S}`} role="img" aria-label="Employers linked by shared filing attributes">
          {shownEdges.map((e) => {
            const a = pos.get(e.src), b = pos.get(e.dst);
            return a && b && (
              <line key={e.edge_id} className={`e${a.i} e${b.i}`} x1={a.x} y1={a.y} x2={b.x} y2={b.y}>
                <title>{e.link_types_list.join(", ")}</title>
              </line>
            );
          })}
          {shown.map((m) => {
            const p = pos.get(m.employer_id)!;
            const r = 5 + 13 * Math.sqrt(m.filing_count / maxF);
            const deg = (p.a * 180) / Math.PI, left = Math.cos(p.a) < 0;
            const lx = C + (R + r + 6) * Math.cos(p.a), ly = C + (R + r + 6) * Math.sin(p.a);
            return [
              <a key={m.employer_id} id={`n${p.i}`} href={focusHref(m.employer_id)}>
                <circle className={p.i === here ? "here" : undefined} cx={p.x} cy={p.y} r={r} fill={TIER_COLOR[m.risk_tier]} />
                <title>{`${m.employer_name} (${m.risk_tier}, score ${m.risk_score}, ${m.filing_count} filings)`}</title>
              </a>,
              <text key={`t${m.employer_id}`} className={p.i === here ? "here" : undefined} x={lx} y={ly} dy="0.35em"
                textAnchor={left ? "end" : "start"} transform={`rotate(${left ? deg + 180 : deg} ${lx} ${ly})`}>
                {short(m.employer_name)}
              </text>,
            ];
          })}
        </svg>
        <div className="panel">
          <h2>Reading the graph</h2>
          <ul className="legend">
            {Object.entries(TIER_COLOR).map(([t, c]) => <li key={t}><i style={{ background: c }} />{t}</li>)}
          </ul>
          <p className="muted">Node size is filing count. A line means two employers share a filing attribute:
            address, phone, point of contact, attorney, law firm or preparer. Hover a node to show its links; click it to list its links in the
            table below. Names in the table open the employer.</p>
          {here != null && <p className="muted">Outlined: the employer in focus.</p>}
        </div>
      </div>

      {here == null ? (
        <h2>All {shown.length} employers in the graph</h2>
      ) : (
        <h2>{shown[here].employer_name} and the {shared.size} employers linked to it{by}{" "}
          <small className="muted">(<a href={allHref}>show all {shown.length} in the graph</a>)</small></h2>
      )}
      <table>
        <thead><tr><th>Employer</th>{here != null && <th>Shared with it</th>}<th>City</th><th>Tier</th><th>Score</th><th>Filings</th><th>USCIS adjudicated</th><th>First filing</th></tr></thead>
        <tbody>
          {rows.map((m) => (
            <tr key={m.employer_id}>
              <td><a href={href(m.employer_id)}>{m.employer_name}</a></td>
              {here != null && <td>{m.employer_id === from ? "(this employer)" : (shared.get(m.employer_id) ?? []).map((t) => LINK_LABEL[t] ?? t).join(", ")}</td>}
              <td>{m.employer_city}</td>
              <td><span className={`badge tier-${m.risk_tier}`}>{m.risk_tier}</span></td>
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
