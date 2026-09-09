// One banner/retailer lookup on the CPG Knowledge Graph.
// Walk: initialize -> find_retailers(node) -> check_eligibility(gtin, banner, country) -> print -> stop.
// Node 24, no dependencies. Live endpoint only.
// Usage: node retailer_lookup.ts [NODE] [BANNER] [GTIN]   (defaults IT, Aldi, 990832300082)
const MCP = "https://mcp.cpgknowledgegraph.ai/mcp";
const UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)";
const NODE = process.argv[2] ?? "IT";
const BANNER = process.argv[3] ?? "Aldi";
const GTIN = process.argv[4] ?? "990832300082";

type Msg = { id?: number; result?: any; error?: any };

async function mcp(method: string, params: unknown, session?: string, id?: number): Promise<{ msg?: Msg; sid: string | null }> {
  const body: Record<string, unknown> = { jsonrpc: "2.0", method, params };
  if (id !== undefined) body.id = id;
  const headers: Record<string, string> = { "User-Agent": UA, "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
  if (session) headers["Mcp-Session-Id"] = session;
  const r = await fetch(MCP, { method: "POST", headers, body: JSON.stringify(body) });
  const sid = r.headers.get("mcp-session-id");
  const raw = await r.text();
  if (id === undefined) return { sid };
  if (raw.trimStart().startsWith("{")) return { msg: JSON.parse(raw), sid };
  const msgs: Msg[] = raw.split("\n").filter((l) => l.startsWith("data:")).map((l) => JSON.parse(l.slice(5)));
  return { msg: msgs.find((m) => m.id === id) ?? msgs[msgs.length - 1], sid };
}

async function call(name: string, args: Record<string, unknown>, sid: string | undefined, id: number): Promise<any> {
  const { msg } = await mcp("tools/call", { name, arguments: args }, sid, id);
  if (!msg || msg.error) { console.log(`error from ${name}:`, msg?.error); process.exit(1); }
  return msg.result.structuredContent ?? JSON.parse(msg.result.content[0].text);
}

const init = await mcp("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "cpg-knowledge-graph-kit", version: "1.0" } }, undefined, 1);
const sid = init.sid ?? undefined;
await mcp("notifications/initialized", {}, sid);

const found = await call("find_retailers", { node: NODE, parent_banner: BANNER, limit: 5 }, sid, 2);
console.log(`find_retailers(node=${NODE}, parent_banner=${BANNER}): match_count=${found.match_count} returned=${found.returned}`);
for (const row of found.results ?? []) console.log("  -", row.retailer_id, "|", row.retailer_name, "|", row.country, "|", row.website);

const elig = await call("check_eligibility", { gtin: GTIN, banner: BANNER, country_iso: NODE }, sid, 3);
console.log(`check_eligibility(gtin=${GTIN}, banner=${BANNER}, country=${NODE}):`);
console.log(JSON.stringify(elig, null, 2));
