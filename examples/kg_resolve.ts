// Resolve a GTIN on the CPG Knowledge Graph over MCP.
// Walk: initialize -> notifications/initialized -> tools/call resolve_gtin(990832300082) -> print -> stop.
// The server is stateful: the Mcp-Session-Id from initialize rides on every later call.
// Runs on Node 24 as-is (node kg_resolve.ts). No dependencies. Live endpoint only.
const MCP = "https://mcp.cpgknowledgegraph.ai/mcp";
const GTIN = process.argv[2] ?? "990832300082";
const UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)";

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

const init = await mcp("initialize", { protocolVersion: "2025-06-18", capabilities: {}, clientInfo: { name: "cpg-knowledge-graph-kit", version: "1.0" } }, undefined, 1);
console.log("initialize:", init.msg?.result?.serverInfo, "session:", init.sid);
await mcp("notifications/initialized", {}, init.sid ?? undefined);
const res = await mcp("tools/call", { name: "resolve_gtin", arguments: { gtin: GTIN } }, init.sid ?? undefined, 2);
if (res.msg?.error) { console.log("error:", res.msg.error); process.exit(1); }
const r = res.msg!.result;
const data = r.structuredContent ?? JSON.parse(r.content[0].text);
console.log(`resolve_gtin(${GTIN}):`);
console.log(JSON.stringify(data, null, 2));
