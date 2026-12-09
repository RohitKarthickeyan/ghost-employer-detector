import { getQueue } from "../lib/data.ts";
import { explain } from "../lib/explain.ts";

// npm run warm -- [--dry] [--limit N]
const args = process.argv.slice(2);
const limit = args.includes("--limit") ? Number(args[args.indexOf("--limit") + 1]) : Infinity;
const ids = getQueue().map((e) => e.employer_id).slice(0, limit);
console.log(`${ids.length} above-LOW employers`);
if (args.includes("--dry")) process.exit(0);

const run = async (id: string) => {
  const r = await explain(id);
  console.log(id, "error" in r ? r.error : r.cached ? "cached" : JSON.stringify(r.usage));
};
// First call alone so its cache entry exists before the rest read it.
if (ids.length) await run(ids[0]);
const queue = ids.slice(1);
await Promise.all(Array.from({ length: 4 }, async () => {
  for (let id; (id = queue.shift()); ) await run(id);
}));
