import { getQueue, getTierCounts, getMeta, getSectors, TIERS } from "@/lib/data";

type SP = Record<string, string | string[] | undefined>;
const list = (v: SP[string]) => (v == null ? [] : Array.isArray(v) ? v : [v]).filter(Boolean);
const num = (v: SP[string]) => (typeof v === "string" && v !== "" && !isNaN(+v) ? +v : undefined);
const str = (v: SP[string]) => (typeof v === "string" && v ? v : undefined);
const reasons = (s: string | null) => (s ? s.split("; ").map((r) => r.replace(/_/g, " ")) : []);

export default async function Queue({ searchParams }: { searchParams: Promise<SP> }) {
  const sp = await searchParams;
  const tiers = list(sp.tier);
  const rows = getQueue({ tiers, track: str(sp.track), naics: str(sp.naics), city: str(sp.city), minScore: num(sp.min), maxScore: num(sp.max) });
  const counts = getTierCounts();
  const meta = getMeta();
  const shown = tiers.length ? tiers : TIERS.slice(0, 3);

  return (
    <main>
      <h1>Investigator queue</h1>
      <p className="lede">
        Texas H-1B employers whose government records contradict each other in ways that are hard to
        explain innocently. A place in this queue means a human should look. It is not a finding of
        fraud or wrongdoing.
      </p>
      <div className="cards">
        {TIERS.map((t) => (
          <a key={t} href={`/?tier=${t}`} className={`card tier-${t}`}>
            <b>{counts[t]}</b> {t}
          </a>
        ))}
      </div>
      <form className="filters">
        <fieldset>
          <legend>Tier</legend>
          {TIERS.map((t) => (
            <label key={t}><input type="checkbox" name="tier" value={t} defaultChecked={shown.includes(t)} /> {t}</label>
          ))}
        </fieldset>
        <label>Track <select name="track" defaultValue={str(sp.track) ?? ""}>
          <option value="">any</option><option value="large">large</option><option value="small">small</option>
        </select></label>
        <label>NAICS sector <select name="naics" defaultValue={str(sp.naics) ?? ""}>
          <option value="">any</option>
          {getSectors().map((s) => <option key={s}>{s}</option>)}
        </select></label>
        <label>City <input name="city" defaultValue={str(sp.city)} /></label>
        <label>Score <input name="min" type="number" defaultValue={str(sp.min)} placeholder="min" /> to{" "}
          <input name="max" type="number" defaultValue={str(sp.max)} placeholder="max" /></label>
        <button>Apply</button> <a href="/">Reset</a>
      </form>
      <p>{rows.length} employers shown. Data version {meta.data_version}.</p>
      <table>
        <thead>
          <tr><th>Employer</th><th>City</th><th>Tier</th><th>Score</th><th>Track</th><th>Filings</th><th>Signals</th><th>USCIS conversion</th><th>Records that contradict</th></tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.employer_id}>
              <td><a href={`/employer/${encodeURIComponent(r.employer_id)}`}>{r.employer_name}</a></td>
              <td>{r.employer_city}</td>
              <td className={`tier-${r.risk_tier}`}>{r.risk_tier}</td>
              <td>{r.risk_score}</td>
              <td>{r.track}</td>
              <td>{r.filing_count}</td>
              <td>{r.signal_count}</td>
              <td>{r.conversion_ratio == null ? "" : r.conversion_ratio.toFixed(2)}</td>
              <td><ul className="reasons">{reasons(r.score_reasons).map((x) => <li key={x}>{x}</li>)}</ul></td>
            </tr>
          ))}
        </tbody>
      </table>
    </main>
  );
}
