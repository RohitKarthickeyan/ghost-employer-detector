import { explain, type Result } from "@/lib/explain.ts";

const STATUS = { not_found: 404, low_tier: 422, unavailable: 503 } as const;
const json = (r: Result) => Response.json(r, { status: "error" in r ? STATUS[r.error] : 200 });
type Ctx = { params: Promise<{ id: string }> };

export async function GET(_: Request, { params }: Ctx) {
  return json(await explain(decodeURIComponent((await params).id)));
}

// ponytail: one global in-process limit, per-IP if this is ever exposed beyond a demo
let last = 0;
export async function POST(_: Request, { params }: Ctx) {
  if (process.env.ALLOW_REGENERATE !== "1") return Response.json({ error: "disabled" }, { status: 403 });
  if (Date.now() - last < 60_000) return Response.json({ error: "rate_limited" }, { status: 429 });
  last = Date.now();
  return json(await explain(decodeURIComponent((await params).id), { regenerate: true }));
}
