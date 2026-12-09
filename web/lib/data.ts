import { DatabaseSync } from "node:sqlite";
import path from "node:path";

export const TIERS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"] as const;
export type Tier = (typeof TIERS)[number];

export type Employer = {
  employer_id: string;
  employer_name: string;
  employer_city: string | null;
  naics_sector: string | null;
  risk_tier: Tier;
  risk_score: number;
  score_reasons: string | null;
  signal_count: number;
  track: "large" | "small";
  filing_count: number;
  conversion_ratio: number | null;
  component_id: string | null;
  [col: string]: unknown;
};
export type Filing = { case_number: string; employer_id: string; filing_date: string | null; [col: string]: unknown };
export type Edge = {
  edge_id: string;
  component_id: string;
  component_reviewable: number;
  component_drawable: number;
  src: string;
  dst: string;
  edge_tier: string;
  link_types: string;
  link_types_list: string[];
  families: string;
  n_families: number;
  n_shared_values: number;
  min_attr_degree: number;
};
export type QueueFilters = {
  tiers?: string[];
  track?: string;
  naics?: string;
  city?: string;
  minScore?: number;
  maxScore?: number;
};

const db = new DatabaseSync(path.join(process.cwd(), "data", "ghost.sqlite"), { readOnly: true });
const all = <T>(sql: string, ...p: (string | number)[]) => db.prepare(sql).all(...p) as T[];
const edge = (r: Edge): Edge => ({ ...r, link_types_list: JSON.parse(r.link_types_list as unknown as string) });
const TIER_ORDER = `case risk_tier ${TIERS.map((t, i) => `when '${t}' then ${i}`).join(" ")} end`;

export function getQueue(f: QueueFilters = {}): Employer[] {
  const tiers = f.tiers?.length ? f.tiers : TIERS.slice(0, 3);
  const where = [`risk_tier in (${tiers.map(() => "?").join(",")})`];
  const p: (string | number)[] = [...tiers];
  if (f.track) where.push("track = ?"), p.push(f.track);
  if (f.naics) where.push("naics_sector = ?"), p.push(f.naics);
  if (f.city) where.push("upper(employer_city) = upper(?)"), p.push(f.city.trim());
  if (f.minScore != null) where.push("risk_score >= ?"), p.push(f.minScore);
  if (f.maxScore != null) where.push("risk_score <= ?"), p.push(f.maxScore);
  return all<Employer>(`select * from employer where ${where.join(" and ")} order by ${TIER_ORDER}, risk_score desc, employer_name`, ...p);
}

export function getTierCounts(): Record<Tier, number> {
  const c = Object.fromEntries(TIERS.map((t) => [t, 0])) as Record<Tier, number>;
  for (const r of all<{ risk_tier: Tier; n: number }>("select risk_tier, count(*) n from employer group by 1")) c[r.risk_tier] = r.n;
  return c;
}

export const getEmployer = (id: string) => all<Employer>("select * from employer where employer_id = ?", id)[0];

export const getFilings = (id: string) =>
  all<Filing>("select * from lca_filing where employer_id = ? order by filing_date desc, case_number", id);

export function getComponent(id: string) {
  return {
    members: all<Employer>(`select * from employer where component_id = ? order by ${TIER_ORDER}, risk_score desc`, id),
    edges: all<Edge>("select * from employer_edge where component_id = ?", id).map(edge),
  };
}

export const getPocLinked = (id: string, linkType: string) =>
  all<Edge & { peer_id: string }>(
    `select *, case when src = ? then dst else src end peer_id from employer_edge
     where (src = ? or dst = ?) and exists (select 1 from json_each(link_types_list) where value = ?)`,
    id, id, id, linkType,
  ).map((r) => ({ ...edge(r), peer_id: r.peer_id }));

export const getMeta = () => Object.fromEntries(all<{ key: string; value: string }>("select key, value from meta").map((r) => [r.key, r.value]));

export const getSectors = () => all<{ s: string }>("select distinct naics_sector s from employer where naics_sector is not null order by 1").map((r) => r.s);
