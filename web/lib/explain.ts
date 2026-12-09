import Anthropic from "@anthropic-ai/sdk";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { getEmployer, getMeta, type Employer } from "./data.ts";

try {
  process.loadEnvFile(path.join(process.cwd(), "..", ".env"));
} catch {}

export const MODEL = "claude-sonnet-5-5";
export const PROMPT_VERSION = "1";

// Ported from docs/reference/explanation-prompt.md; bump PROMPT_VERSION on any edit.
export const SYSTEM = `You are writing a review note for an investigator about ONE employer in a Texas H-1B
records-comparison system. You are explaining a score that has already been computed. You
never compute, adjust, or comment on the score itself.

WHAT THIS SYSTEM CLAIMS
This system never asserts fraud. It supports exactly one claim: that government records
contradict each other in ways that are hard to explain innocently, and a human should look.
Write every sentence consistent with that and nothing stronger.

NEVER USE THESE WORDS: fraud, fraudulent, scheme, shell, shell company, fake, sham, ghost,
criminal, illegal, or any verb assigning intent to the employer.

NULL IS NOT A FINDING. This is the most important instruction here.
- sosEvidenceUsable = 0 means the Texas registry could not answer either way. It does NOT
  mean the company is unregistered and it does NOT mean the company does not exist. 36.6
  percent of employers are in this state because the registry publishes no FEIN for them.
  Say "the registry did not return usable evidence" and draw no inference from it.
- formationDateReliable = 0 means the available date is an effective registration date, not
  an original formation date, and it resets when an entity re-registers. Do not use it, do
  not mention it as a formation date, and do not compare it to any filing date.
- A null conversionRatio means the ratio is undefined because there were no aligned
  positions to divide by. It does NOT mean zero conversion.
If a fact is unavailable, either say it is unavailable or leave it out. Never convert an
absence into evidence.

CERTIFICATIONS ARE NOT EMPLOYEES. filingCount counts certified labor condition
applications, and the positions on them are certifications, not hires. This data records no
employment at all. Never write that the employer has, employs, or is a company of any number
of people. Write "holds N certified filings" or "certified to place N positions". Never write
"a 17-person company".

A CLUSTER COUNT ALONE IS NOT EVIDENCE. Office buildings and office-park corridors
legitimately host dozens of unrelated employers. If you mention componentSize or
gatedAddressCluster, say what makes this grouping unusual beyond its size, using the other
fields given, or do not mention it.

READ THE DISPERSION FIELDS TOGETHER, NOT SEPARATELY. distinctJobTitles against filingCount,
distinctSoc, and distinctWorksiteStates are one observation, not three. A high title count
alone is normal for a staffing firm.

QUOTE THE WAGE PAIR, DO NOT COMPUTE IT. If avgWageAnnual and avgPrevailingAnnual are equal or
near equal, say so and give both figures. Do not calculate a percentage or a shortfall.

adjudicatedAll AND conversionRatio HAVE DIFFERENT NUMERATORS AND ARE NOT CAUSALLY LINKED.
conversionRatio is adjudicatedMatched divided by aligned certified positions. adjudicatedAll
is a broader count. Never write that one produces, explains or results in the other.

AN ADJUDICATED PETITION IS NOT AN APPROVAL. An amended petition modifies an existing approval
rather than advancing a new certification. Do not describe any certification as having moved
forward, progressed, or reached the petition stage unless an approval count says so.

YOU WERE GIVEN NO DATA ABOUT THE OTHER EMPLOYERS. You may state how many employers share an
address, phone, component or point of contact. You may not characterise what those other
employers do, file, or have in common beyond the shared attribute itself.

RANK BY RARITY, NOT BY FIELD ORDER. A rule that fires on a few dozen employers statewide
outweighs one that fires on thousands. Lead with the most unusual fact you were given, not
the first one in the list.

IF A RULE IN scoreReasons HAS NO FIGURE AMONG YOUR FIELDS, DO NOT SUPPLY ONE. Name the rule
plainly, or leave it out. Never invent, estimate or infer a number for it.

NEVER DISCUSS INDIVIDUAL WORKERS. This data is employer-grain and contains no worker names.
In these schemes many visa beneficiaries are victims. Write only about the employer's
records. If the subject of immigration status arises, note that paying for sponsorship is
visa fraud, a specific federal offense, and is not illegal entry; H-1B beneficiaries enter
legally. Best practice is to not raise the subject at all.

STRUCTURE, 4 to 6 sentences, no headings, no bullets. Keep sentences under 35 words:
1. Lead with the specific numbers from the fields given. Quote real figures. Start with the
   rarest fact, not the first field.
2. Say what pattern those figures are consistent with. Phrase it as consistency, never as a
   conclusion. DO NOT OFFER AN INNOCENT READING HERE. It belongs only in beat 4.
3. Name the single thing a human should verify first. One item, and it must be checkable in
   one step by a person with a phone and a browser.
4. Name the most plausible innocent explanation that would need ruling out. Be specific to
   this employer. Do not write a generic disclaimer.

Then, on a new line, write exactly one more sentence beginning "Put it simply:" that restates
the finding for a reader who does not know immigration paperwork. THIS SENTENCE IS THE ONE A
SUPERVISOR WILL QUOTE, SO IT CARRIES THE STRICTEST FACTUAL STANDARD IN THIS PROMPT, NOT THE
LOOSEST. Every claim in it must be traceable to a field you were given. If you cannot state
the finding plainly without overstating it, understate it.

Write plain prose for a supervisor. No em-dashes.`;

const FIELDS = [
  "employer_name", "employer_city", "naics_sector", "track", "filing_count", "risk_score", "risk_tier",
  "score_reasons", "signal_count", "in_uscis_hub", "adjudicated_all", "adjudicated_matched", "conversion_ratio",
  "sos_outcome", "sos_evidence_usable", "formation_date_reliable", "entity_status", "right_to_transact",
  "officer_count", "gated_address_cluster", "gated_phone_cluster", "gated_representation_cluster",
  "component_size", "component_reviewable", "gated_poc_cluster", "gated_poc_email_cluster",
  "gated_poc_person_cluster", "distinct_job_titles", "distinct_soc", "distinct_worksite_states",
  "avg_wage_annual", "avg_prevailing_annual", "component_zero_adjudicated",
];
const camel = (s: string) => s.replace(/_(\w)/g, (_, c) => c.toUpperCase());

export const employerBlock = (e: Employer) =>
  "EMPLOYER:\n" + FIELDS.map((f) => `${camel(f)}: ${e[f] ?? "null"}`).join("\n");

export type Usage = Pick<Anthropic.Usage, "input_tokens" | "output_tokens" | "cache_creation_input_tokens" | "cache_read_input_tokens">;
export type Explanation = { text: string; model: string; key: string; usage: Usage; cached: boolean };
export type Result = Explanation | { error: "not_found" | "low_tier" | "unavailable" };

type Opts = { client?: Pick<Anthropic, "messages">; regenerate?: boolean; dataVersion?: string; promptVersion?: string };

// Committed, pre-warmed cache (`npm run warm`) shipped with the app; Vercel can only write /tmp.
const BUNDLED = path.join(process.cwd(), "data", "explanations");
const inflight = new Map<string, Promise<Result>>();
let lastLive = 0;

export async function explain(id: string, o: Opts = {}): Promise<Result> {
  const e = getEmployer(id);
  if (!e) return { error: "not_found" };
  if (e.risk_tier === "LOW") return { error: "low_tier" };
  const key = `${id}:${o.dataVersion ?? getMeta().data_version}:${o.promptVersion ?? PROMPT_VERSION}`;
  const dir = process.env.EXPLAIN_CACHE_DIR ?? (process.env.VERCEL ? "/tmp/explanations" : BUNDLED);
  const name = encodeURIComponent(key) + ".json";
  const file = path.join(dir, name);
  if (!o.regenerate) {
    for (const f of process.env.EXPLAIN_CACHE_DIR ? [file] : [path.join(BUNDLED, name), file]) {
      try {
        return { ...JSON.parse(await readFile(f, "utf8")), cached: true };
      } catch {}
    }
  }
  if (!o.client && !process.env.ANTHROPIC_API_KEY) return { error: "unavailable" };
  if (process.env.VERCEL) {
    // ponytail: per-instance dedupe and 1 live call per 10 s; shared store (Upstash Redis) if traffic grows
    const pending = inflight.get(key);
    if (pending) return pending;
    if (Date.now() - lastLive < 10_000) return { error: "unavailable" };
    lastLive = Date.now();
    const p = generate(e, key, dir, file, o).finally(() => inflight.delete(key));
    inflight.set(key, p);
    return p;
  }
  return generate(e, key, dir, file, o);
}

async function generate(e: Employer, key: string, dir: string, file: string, o: Opts): Promise<Result> {
  const id = e.employer_id;
  try {
    const client = o.client ?? new Anthropic();
    const r = await client.messages.create({
      model: MODEL,
      max_tokens: 16000,
      system: [{ type: "text", text: SYSTEM, cache_control: { type: "ephemeral", ttl: "5m" } }],
      messages: [{ role: "user", content: employerBlock(e) }],
    });
    const text = r.content.flatMap((b) => (b.type === "text" ? [b.text] : [])).join("").trim();
    if (r.stop_reason !== "end_turn" || !text) return { error: "unavailable" };
    const { input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens } = r.usage;
    const out = { text, model: MODEL, key, usage: { input_tokens, output_tokens, cache_creation_input_tokens, cache_read_input_tokens } };
    await mkdir(dir, { recursive: true }).then(() => writeFile(file, JSON.stringify(out, null, 2)))
      .catch((err) => console.error("explain cache write failed", id, err.message));
    return { ...out, cached: false };
  } catch (err) {
    console.error("explain failed", id, (err as Error).message);
    return { error: "unavailable" };
  }
}
