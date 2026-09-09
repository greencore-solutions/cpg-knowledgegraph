#!/usr/bin/env python3
"""Resolve a GTIN on the CPG Knowledge Graph over MCP.

Walk: initialize -> notifications/initialized -> tools/call resolve_gtin(990832300082) -> print -> stop.
The server is stateful: the Mcp-Session-Id from initialize rides on every later call.
Standard library only. Live endpoint only.
"""
import json, sys, urllib.request

MCP = "https://mcp.cpgknowledgegraph.ai/mcp"
GTIN = sys.argv[1] if len(sys.argv) > 1 else "990832300082"
UA = "cpg-knowledge-graph-kit/1.0 (+https://github.com/greencore-solutions/cpg-knowledge-graph)"


def mcp(method, params=None, session=None, req_id=None):
    msg = {"jsonrpc": "2.0", "method": method}
    if params is not None:
        msg["params"] = params
    if req_id is not None:
        msg["id"] = req_id
    headers = {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
    if session:
        headers["Mcp-Session-Id"] = session
    req = urllib.request.Request(MCP, data=json.dumps(msg).encode("utf-8"), headers=headers)
    with urllib.request.urlopen(req, timeout=90) as r:
        raw = r.read().decode("utf-8")
        sid = r.headers.get("Mcp-Session-Id")
    if req_id is None:
        return None, sid
    if raw.lstrip().startswith("{"):
        return json.loads(raw), sid
    msgs = [json.loads(l[5:]) for l in raw.splitlines() if l.startswith("data:")]
    return next((m for m in msgs if m.get("id") == req_id), msgs[-1]), sid


init, sid = mcp("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                               "clientInfo": {"name": "cpg-knowledge-graph-kit", "version": "1.0"}}, req_id=1)
print("initialize:", init["result"]["serverInfo"], "session:", sid)
mcp("notifications/initialized", {}, session=sid)
res, _ = mcp("tools/call", {"name": "resolve_gtin", "arguments": {"gtin": GTIN}}, session=sid, req_id=2)
if "error" in res:
    print("error:", res["error"])
    raise SystemExit(1)
r = res["result"]
data = r.get("structuredContent") or json.loads(r["content"][0]["text"])
print("resolve_gtin(%s):" % GTIN)
print(json.dumps(data, indent=2, ensure_ascii=False))
