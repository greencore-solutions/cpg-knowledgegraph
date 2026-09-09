#!/usr/bin/env python3
"""Walk the six SPARKS dimensions for one GTIN.

SPARKS resolves six dimensions: SKU, Pack, Amount, Region, Kernel, and Standard. The dimension
definitions come from the standards beacon (mcp.cpgagentprotocols.ai, list_sparks_dimensions); the
answer for each one comes from the CPG Knowledge Graph (mcp.cpgknowledgegraph.ai):

  S  SKU       resolve_gtin        the product the GTIN resolves to and its readiness signal
  P  Pack      resolve_sparks      the two-branch SPARKS resolver (pack/size is gated for third-party GTINs)
  A  Amount    resolve_sparks      same call; the amount rides with the pack record when one is held
  R  Region    get_signal_chain    the ACM-68000 chain the GTIN carries across the sovereign manifest
  K  Kernel    get_kernel          the completeness tier of a brand in one market (brand + node)
  S  Standard  list_sku_types      the standing product-type taxonomy the graph is structured on

Prints what each call returns, as served, and stops. Standard library only. Live endpoints only.
Usage: python sparks_walk.py [GTIN] [BRAND] [NODE]   (defaults 990832300082, elyssah, IT)
"""
import json, sys, urllib.request

KG = "https://mcp.cpgknowledgegraph.ai/mcp"
BEACON = "https://mcp.cpgagentprotocols.ai/mcp"
UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)"
GTIN = sys.argv[1] if len(sys.argv) > 1 else "990832300082"
BRAND = sys.argv[2] if len(sys.argv) > 2 else "elyssah"
NODE = sys.argv[3] if len(sys.argv) > 3 else "IT"


def post(url, method, params=None, session=None, req_id=None):
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    if req_id is not None:
        msg["id"] = req_id
    headers = {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        headers["Mcp-Session-Id"] = session
    with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps(msg).encode("utf-8"), headers=headers), timeout=90) as r:
        raw = r.read().decode("utf-8")
        sid = r.headers.get("Mcp-Session-Id")
    if req_id is None:
        return None, sid
    if raw.lstrip().startswith("{"):
        return json.loads(raw), sid
    msgs = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith("data:")]
    return next((m for m in msgs if m.get("id") == req_id), msgs[-1]), sid


def unwrap(msg):
    if "error" in msg:
        return {"error": msg["error"]}
    r = msg["result"]
    if r.get("structuredContent"):
        return r["structuredContent"]
    text = r["content"][0]["text"]
    try:
        return json.loads(text)
    except ValueError:
        return {"text": text}


# the definitions, from the standards beacon
dims, _ = post(BEACON, "tools/call", {"name": "list_sparks_dimensions", "arguments": {}}, req_id=1)
dims = unwrap(dims)
print("SPARKS dimensions (mcp.cpgagentprotocols.ai · list_sparks_dimensions):")
print(json.dumps(dims, indent=2, ensure_ascii=False)[:1600])

# the answers, from the graph
init, sid = post(KG, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "cpg-knowledge-graph-kit", "version": "1.0"}}, req_id=1)
post(KG, "notifications/initialized", {}, session=sid)
steps = [
    ("S · SKU", "resolve_gtin", {"gtin": GTIN}),
    ("P · Pack + A · Amount", "resolve_sparks", {"gtin": GTIN}),
    ("R · Region", "get_signal_chain", {"gtin": GTIN}),
    ("K · Kernel", "get_kernel", {"brand": BRAND, "node": NODE}),
    ("S · Standard", "list_sku_types", {}),
]
for i, (label, tool, args) in enumerate(steps, 2):
    msg, _ = post(KG, "tools/call", {"name": tool, "arguments": args}, session=sid, req_id=i)
    data = unwrap(msg)
    if tool == "list_sku_types" and isinstance(data, dict) and "sku_types" in data:
        data = {k: v for k, v in data.items() if k != "sku_types"} | {"sku_types_first_5": data["sku_types"][:5]}
    print("\n%s  →  %s(%s)" % (label, tool, json.dumps(args)))
    print(json.dumps(data, indent=2, ensure_ascii=False)[:1400])
