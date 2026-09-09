#!/usr/bin/env python3
"""One banner/retailer lookup on the CPG Knowledge Graph.

Walk: initialize -> find_retailers(node) -> check_eligibility(gtin, banner, country) -> print -> stop.
Standard library only. Live endpoint only.
Usage: python retailer_lookup.py [NODE] [BANNER] [GTIN]   (defaults IT, Aldi, 990832300082)
"""
import json, sys, urllib.request

MCP = "https://mcp.cpgknowledgegraph.ai/mcp"
UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)"
NODE = sys.argv[1] if len(sys.argv) > 1 else "IT"
BANNER = sys.argv[2] if len(sys.argv) > 2 else "Aldi"
GTIN = sys.argv[3] if len(sys.argv) > 3 else "990832300082"


def mcp(method, params=None, session=None, req_id=None):
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    if req_id is not None:
        msg["id"] = req_id
    headers = {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        headers["Mcp-Session-Id"] = session
    with urllib.request.urlopen(urllib.request.Request(MCP, data=json.dumps(msg).encode("utf-8"), headers=headers), timeout=90) as r:
        raw = r.read().decode("utf-8")
        sid = r.headers.get("Mcp-Session-Id")
    if req_id is None:
        return None, sid
    if raw.lstrip().startswith("{"):
        return json.loads(raw), sid
    msgs = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith("data:")]
    return next((m for m in msgs if m.get("id") == req_id), msgs[-1]), sid


def call(name, args, sid, req_id):
    msg, _ = mcp("tools/call", {"name": name, "arguments": args}, session=sid, req_id=req_id)
    if "error" in msg:
        raise SystemExit("error from %s: %s" % (name, msg["error"]))
    r = msg["result"]
    return r.get("structuredContent") or json.loads(r["content"][0]["text"])


init, sid = mcp("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "cpg-knowledge-graph-kit", "version": "1.0"}}, req_id=1)
mcp("notifications/initialized", {}, session=sid)

found = call("find_retailers", {"node": NODE, "parent_banner": BANNER, "limit": 5}, sid, 2)
print("find_retailers(node=%s, parent_banner=%s): match_count=%s returned=%s" % (NODE, BANNER, found.get("match_count"), found.get("returned")))
for row in found.get("results", []):
    print("  -", row.get("retailer_id"), "|", row.get("retailer_name"), "|", row.get("country"), "|", row.get("website"))

elig = call("check_eligibility", {"gtin": GTIN, "banner": BANNER, "country_iso": NODE}, sid, 3)
print("check_eligibility(gtin=%s, banner=%s, country=%s):" % (GTIN, BANNER, NODE))
print(json.dumps(elig, indent=2, ensure_ascii=False))
