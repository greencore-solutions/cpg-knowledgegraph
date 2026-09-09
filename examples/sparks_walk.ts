// Walk the six SPARKS dimensions for one GTIN.
// SPARKS resolves six dimensions: SKU, Pack, Amount, Region, Kernel, and Standard. The dimension definitions come
// from the standards beacon (mcp.cpgagentprotocols.ai, list_sparks_dimensions); the answer for each one comes from
// the CPG Knowledge Graph (mcp.cpgknowledgegraph.ai):
//   S SKU -> resolve_gtin · P Pack + A Amount -> resolve_sparks · R Region -> get_signal_chain ·
//   K Kernel -> get_kernel(brand, node) · S Standard -> list_sku_types
// Prints what each call returns, as served, and stops. Node 24, no dependencies. Live endpoints only.
// Usage: node sparks_walk.ts [GTIN] [BRAND] [NODE]   (defaults 990832300082, elyssah, IT)
const KG = "https://mcp.cpgknowledgegraph.ai/mcp";
const BEACON = "https://mcp.cpgagentprotocols.ai/mcp";
const UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)";
const GTIN = process.argv[2] ?? "990832300082";
const BRAND = process.argv[3] ?? "elyssah";
const NODE = process.argv[4] ?? "IT";

type Msg = { id?: number; result?: any; error?: any };

async function post(url: string, method: string, params: unknown, session?: string, id?: number): Promise<{ msg?: Msg; sid: string | null }> {
  const body: Record<string, unknown> = { jsonrpc: "2.0", method, params };
  if (id !== undefined) body.id = id;
  const headers: Record<string, string> = { "User-Agent": UA, "Content-Type": "application/json", Accept: "application/json, text/event-stream" };
  if (session) headers["Mcp-Session-Id"] = session;
  const r = await fetch(url, { method: "POST", headers, body: JSON.stringify(body) });
  const sid = r.headers.get("mcp-session-id");
  const raw = await r.text();
  if (id === undefined) return { sid };
  if (raw.trimStart().startsWith("{")) return { msg: JSON.parse(raw), sid };
  const msgs: Msg[] = raw.split("\n").filter((l) => l.startsWith("data:")).map((l) => JSON.parse(l.slice(5)));
  return { msg: msgs.find((m) => m.id === id) ?? msgs[msgs.length - 1], sid };
}

function unwrap(msg?: Msg): any {
  if (!msg) return { error: "no message" };
  if (msg.error) return { error: msg.error };
  const r = msg.result;
  if (r.structuredContent) return r.structuredContent;
  const text = r.content[0].text;
  try { return JSON.parse(text); } catch { return { text }; }
}

const dims = unwrap((await post(BEACON, "tools/call", { name: "list_sparks_dimensions", arguments: {} }, undefined, 1)).msg);
console.log("SPARKS dimensions (mcp.cpgagentprotocols.ai · list_sparks_dimensions):");
console.log(JSON.stringify(dims, null, 2).slice(0, 1600));

const init = await post(KG, "initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "cpg-knowledge-graph-kit", version: "1.0" } }, undefined, 1);
const sid = init.sid ?? undefined;
await post(KG, "notifications/initialized", {}, sid);
const steps: [string, string, Record<string, unknown>][] = [
  ["S · SKU", "resolve_gtin", { gtin: GTIN }],
  ["P · Pack + A · Amount", "resolve_sparks", { gtin: GTIN }],
  ["R · Region", "get_signal_chain", { gtin: GTIN }],
  ["K · Kernel", "get_kernel", { brand: BRAND, node: NODE }],
  ["S · Standard", "list_sku_types", {}],
];
let id = 2;
for (const [label, tool, args] of steps) {
  let data = unwrap((await post(KG, "tools/call", { name: tool, arguments: args }, sid, id++)).msg);
  if (tool === "list_sku_types" && data && Array.isArray(data.sku_types)) {
    const { sku_types, ...rest } = data;
    data = { ...rest, sku_types_first_5: sku_types.slice(0, 5) };
  }
  console.log(`\n${label}  ->  ${tool}(${JSON.stringify(args)})`);
  console.log(JSON.stringify(data, null, 2).slice(0, 1400));
}
