import { notFound } from "next/navigation";
import { getEmployer, getFilings } from "../../../lib/data";
import Explanation from "./Explanation";
import { explain } from "../../../lib/explain";

const v = (x: unknown) => (x == null || x === "" ? "" : String(x));
const money = (x: unknown) => (x == null ? "" : `$${Math.round(Number(x)).toLocaleString()}`);

export default async function EmployerPage({ params }: { params: Promise<{ id: string }> }) {
  const id = decodeURIComponent((await params).id);
  const e = getEmployer(id);
  if (!e) notFound();
  const filings = getFilings(id);
  const ex = e.risk_tier !== "LOW" ? await explain(e.employer_id) : null;
  const reasons = e.score_reasons ? e.score_reasons.split("; ") : [];
  const row = (label: string, value: unknown) => (
    <tr key={label}><th scope="row">{label}</th><td>{v(value)}</td></tr>
  );

  return (
    <main>
      <p className="back"><a href="/">Back to queue</a></p>
      <h1>{e.employer_name}</h1>
      <p className="lede">
        Government records about this employer contradict each other in the ways listed below.
        This is a prompt for human review, not a finding of wrongdoing.
      </p>

      <div className="grid">
        <section className="panel wide">
          <h2>Why this score</h2>
          <p><span className={`badge tier-${e.risk_tier}`}>{e.risk_tier}</span> <span className="score">score {e.risk_score}</span></p>
          {reasons.length ? (
            <ul>{reasons.map((r) => <li key={r}>{r.replace(/_/g, " ")}</li>)}</ul>
          ) : (
            <p>No scored rule fired.</p>
          )}
          {ex && <Explanation text={"text" in ex ? ex.text : null} />}
        </section>

        <section className="panel">
          <h2>Identity as filed on LCAs</h2>
          <table className="kv"><tbody>
            {row("Address", [e.employer_address, e.employer_city, e.employer_state, e.employer_zip].filter(Boolean).join(", "))}
            {row("NAICS", e.naics_code)}
            {row("Point of contact (as filed on LCAs)", [e.employer_poc_name, e.employer_poc_job_title].filter(Boolean).join(", "))}
          </tbody></table>
        </section>

        <section className="panel">
          <h2>Texas registry</h2>
          {e.sos_outcome === "fein_mismatch" ? (
            <p>Checked. Texas entities with this name were found, but none carries the federal employer ID
              (FEIN) on this employer&apos;s LCA filings, so no registry record is matched to it.</p>
          ) : e.sos_outcome === "no_search_result" ? (
            <p>Checked. A search of the Texas registry for this name returned no entities.</p>
          ) : e.sos_evidence_usable === 1 ? (
            <table className="kv"><tbody>
              {row("Legal entity name", e.legal_entity_name)}
              {row("Entity status", e.entity_status)}
              {row("Right to transact", e.right_to_transact)}
              {row("State of formation", e.state_of_formation)}
              {e.formation_date_reliable === 1
                ? row("Formation date", e.formation_date)
                : row("Registry date (not a reliable formation date)", e.formation_date)}
              {row("Registered agent", e.registered_agent)}
              {row("Officer count", e.officer_count)}
            </tbody></table>
          ) : (
            <p className="muted">The Texas registry did not return usable evidence for this employer.</p>
          )}
        </section>

        <section className="panel">
          <h2>USCIS</h2>
          {e.in_uscis_hub === 1 ? (
            <table className="kv"><tbody>
              {row("Petitions adjudicated", e.adjudicated_all)}
              {row("Petitions adjudicated, aligned window", e.adjudicated_matched)}
              {row("Conversion ratio (aligned adjudications / certified positions)", e.conversion_ratio == null ? "" : Number(e.conversion_ratio).toFixed(2))}
            </tbody></table>
          ) : (
            <p className="muted">No USCIS record for this employer.</p>
          )}
        </section>

        <section className="panel">
          <h2>Network</h2>
          <table className="kv"><tbody>
            {row("Address cluster, after multi-tenancy allowlist", e.gated_address_cluster)}
            {row("Phone cluster, after multi-tenancy allowlist", e.gated_phone_cluster)}
            {row("Representation cluster, after multi-tenancy allowlist", e.gated_representation_cluster)}
            {row("Point-of-contact cluster, after multi-tenancy allowlist", e.gated_poc_cluster)}
            {row("Largest cluster, before allowlist", e.ungated_max_cluster)}
          </tbody></table>
          {e.component_id ? (
            <p><a href={`/component/${encodeURIComponent(e.component_id)}?from=${encodeURIComponent(e.employer_id)}`}>View linked employers ({v(e.component_size)})</a></p>
          ) : (
            <p>Not linked to other employers.</p>
          )}
        </section>

        <section className="panel wide">
          <h2>LCA filings ({filings.length})</h2>
          {filings.length ? (
            <div className="scroll"><table>
              <thead><tr>
                <th>Case</th><th>Filed</th><th>Job title</th><th>SOC</th><th>Wage level</th><th className="num">Wage</th>
                <th className="num">Prevailing</th><th>Worksite</th><th>Law firm</th><th>Preparer</th>
              </tr></thead>
              <tbody>
                {filings.map((f) => (
                  <tr key={f.case_number}>
                    <td className="nowrap">{f.case_number}</td><td className="nowrap">{v(f.filing_date)}</td><td>{v(f.job_title)}</td><td className="nowrap">{v(f.soc_code)}</td>
                    <td>{v(f.pw_wage_level)}</td><td className="num">{money(f.wage_from_annual)}</td><td className="num">{money(f.prevailing_wage_annual)}</td>
                    <td>{[f.worksite_city, f.worksite_state].filter(Boolean).join(", ")}</td>
                    <td>{v(f.lawfirm_name)}</td><td>{v(f.preparer_business_name)}</td>
                  </tr>
                ))}
              </tbody>
            </table></div>
          ) : (
            <p className="muted">No usable evidence: no LCA filings for this employer in the window.</p>
          )}
        </section>
      </div>
    </main>
  );
}
