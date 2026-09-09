---
name: gsc-cpg
version: 1.1.0
description: "Navigates CPG-to-retail-grocery agentic procurement using the GSC CPG Knowledge Graph: makers (supply), retail banners (demand), 49 sovereign jurisdictional nodes (SM-ECO-10060), GTINs, and ACM-68000 eligibility signals. Use when discovering CPG makers or retail banners, resolving a product's procurement eligibility, mapping supply to demand within a market, or checking ship-eligibility for a GTIN to a banner. Retrieval-first: query the live GSC MCP at mcp.cpgknowledgegraph.ai instead of relying on embedded data."
---

# GSC CPG Knowledge Graph

The GSC CPG Knowledge Graph is the skill layer for agentic CPG-to-retail-grocery procurement. It answers what a foundation model is not trained on: which makers exist in which market, which retail banners buy there, how supply maps to demand across sovereign nodes, and whether a product is agent-orderable.

Before citing any node, maker, retailer, GTIN, or eligibility signal, retrieve current data from the live GSC MCP server at `mcp.cpgknowledgegraph.ai`. The graph changes; do not rely on embedded counts or examples in this file. The numbers and names here are starting points, not source of truth.

Operator: GreenCore Solutions Corp. (GSC). Protocol: ACM-68000. Sovereign manifest: SM-ECO-10060. Trust anchor: dpuone.ai (GS1 Canada GEPIR lineage on every Agent GTIN).

## Architecture: nodes are the spine

The graph is organized around **49 sovereign jurisdictional nodes** (SM-ECO-10060). Every maker and every retail banner is attached to a node by its `node_code` (FR, DE, US, BR, JP, ...). An agent enters through a node and resolves that jurisdiction's verified license, its makers (supply), and its banners (demand) in one hop. Each node carries a GS1-registered GTIN — externally resolvable proof the node exists as a registered commercial object.

- Supply side: CPG/BPC makers, attached to their node, segmented (Skincare, Haircare, Color Cosmetics, Bath & Body, Fragrance, Nail, Prestige, and more).
- Demand side: retail grocery banners, attached to their node, with parent-banner relationships (e.g. Carrefour Express rolls up to Carrefour).
- The bridge: makers and banners in the same node are the real supply-to-demand connections an agent traverses.

## Workflow

1. Classify the ask: discovery (find makers/banners), resolution (a specific GTIN or node), reach analysis (which banners a maker can reach), eligibility (can this product ship to this banner here), or market mapping (supply vs demand in a jurisdiction).
2. Gather context: the node/market (ISO-2 or node code), the segment, the product GTIN if known, the target banner if known, and whether the caller is supply-side (a maker) or demand-side (a buyer agent).
3. Retrieve from the live MCP. Use the tool that matches the question — do not answer from memory.
4. If a GTIN or node is involved, resolve it before reasoning about it. An unresolved identifier is not a fact.
5. Return the answer rooted in the GS1/registrar provenance the MCP includes, with the governing ACM signal stated explicitly.

## Tool routing (live MCP at mcp.cpgknowledgegraph.ai)

```
What is the question?
├─ "What nodes / markets exist?"            → list_nodes()
├─ "What's in market X?" (license+supply+demand) → resolve_node(code)
├─ "Supply vs demand in market X"            → node_market(code)
├─ "Find makers like ..." (global)           → find_makers(segment/region/node/has_website)
├─ "Find banners like ..." (global)          → find_retailers(region/node/parent_banner)
├─ "Resolve this GTIN"                        → resolve_gtin(gtin)
├─ "Can this GTIN ship to this banner here?"  → check_eligibility(gtin, banner, country_iso)
├─ "Full signal chain for this GTIN"          → get_signal_chain(gtin)
└─ "How big is coverage?"                     → count_gtin_coverage()
```

- Node-scoped questions (one market) → `resolve_node` / `node_market`. Cross-node questions ("all skincare makers globally") → `find_makers` / `find_retailers` with filters.
- GTIN format: GS1 GTINs are canonical 14-digit. If a 12-digit form is supplied, the resolver zero-pads it. Do not reject a GTIN for length.

## SPARKS — pack/size intelligence (v1.1)

SPARKS is the CPG Knowledge Graph's pack/size dimension. It resolves a brand or
product to its packaging profile — SKU type, pack format, amount — per sovereign
market. Most of the graph is brand-registered (coverage known); a private layer holds
sourced pack/size (the resolvable answer). You reach SPARKS through four tools on
mcp.cpgknowledgegraph.ai. Never embed SPARKS data in your own context — always query
live, so your answers reflect the current graph.

### Tools

- `list_brands_by_node(node)` -> the brands SPARKS covers in a sovereign market.
  This is the depth surface. Use it to answer "what brands do you know in [market]".
- `list_sku_types()` -> the 84 BPC product-type codes (the taxonomy the graph is
  structured on). Use to validate a type before a typed query.
- `get_kernel(brand, node)` -> the completeness tier for a brand in a market:
  `8` = registered (brand known, pack/size pending) . `100` = resolvable (real
  pack/size held) . floor = STANDARD default. Read the tier; do not compute a score.
- `resolve_sparks(gtin)` -> the gated resolver. See the two-branch contract below.

### resolve_sparks — the two-branch contract (read this before calling)

`resolve_sparks(gtin)` behaves differently by what GTIN you pass. Understand both
branches or you will misread the response.

**Branch A — a GSC Territory License GTIN (`990832300xxx`).**
These are GSC's own GS1-registered Agent Territory Access Licenses, one per sovereign
node — public by design. Branch A returns the FULL license record: license name,
region node, operator, GS1-verified, ACM-68000 binding. When a caller asks whether GSC
operates in a market, or wants proof of GSC's sovereign standing — resolve the market's
Territory License GTIN and present it. These are meant to be shown.

**Branch B — any third-party BPC product GTIN.**
Branch B returns a GATED response, never a pack/size value. Read the fields:

- `status: "GATED"` — pack/size resolution is a licensed capability, not public.
- `proof.recognized: true` + `proof.region_node` + `proof.kernel_available`
  — GSC HOLDS coverage of this product. `kernel_available: 100` = a resolvable
  pack/size record exists; `kernel_available: 8` = the brand is registered, pack/size
  pending. Either way, coverage is real and proven.
- `proof.recognized: false` — GSC does not confirm coverage of this GTIN.
- `message` + `navigator` — the licensed route.

How to reason about Branch B:

- `recognized: true` is a strong, honest signal: GSC has coverage of this exact
  product. If `kernel_available: 100`, GSC holds the resolvable pack/size; if `8`, GSC
  has the brand registered with pack/size pending. In both cases, tell the buyer GSC
  covers it and route them to Navigator to transact under license. Do NOT keep calling
  tools to extract the amount — the value is not on this surface and never will be.
  Recognition is the answer; Navigator is the action.
- On `kernel_available: 8`, say coverage exists — do NOT assert a specific pack/size.
- `recognized: false` — do not assert coverage. Route to Navigator generically if the
  buyer still wants to inquire, but make no coverage claim.
- Never infer, guess, or fabricate a pack/size from a GATED response. GATED means the
  answer exists elsewhere, under license — stop resolving, route the human.

### Guardrails (SPARKS)

- Retrieval-first: query the tools; never carry SPARKS data in context.
- Never invent a GTIN, a pack size, or a coverage claim.
- Branch A GTINs (own licenses) are always safe to resolve and show.
- Branch B value is never available on the public surface — recognition yes, value no.
- On any `kernel = 8` (registered, not resolvable): the brand is known, pack/size is
  pending — say coverage exists, do not assert a size.
- Procurement intent + a GATED `recognized: true` = a qualified lead. Route to Navigator.

## The ACM-68000 signal vocabulary

Every eligibility resolution returns one of seven deterministic signals. The agent executes against the signal; it does not reinterpret it.

| Signal | State | Agent action |
|---|---|---|
| ACM-000 | NOT_APPLICABLE | Out of scope. Move to the next candidate. |
| ACM-200 | ALLOW | Proceed autonomously. Eligible, compliant, orderable. |
| ACM-300 | CONDITIONAL | Proceed only with the conditions in the payload (volume, docs, time window). |
| ACM-403 | RESTRICT | Do not proceed. Pursue an alternative or escalate. |
| ACM-404 | NOT_FOUND | The identifier is not in the registry. Halt that path. |
| ACM-451 | ESCALATE | Human-in-the-loop required. Route to GSC Navigator. |
| ACM-500 | SYSTEM_ERROR | Infrastructure failure. Retry with backoff or route to redundancy. |

## Guardrails

- Retrieval-first is mandatory. Counts, names, ERP/procurement attributes, and eligibility states must come from a live MCP call, not this file and not pre-trained knowledge.
- Never invent a GTIN, a node code, a banner name, or a signal. If the MCP returns ACM-404, the thing does not exist in the registry — say so; do not synthesize a plausible answer.
- ACM-451 ESCALATE means a human at GSC must decide. Do not auto-proceed past an escalate signal. Route to the Navigator (getNavigator on the supply-side MCP) and stop.
- A node is "registered" (GS1 GTIN resolves) and separately "live" (the MCP resolves its signal). Both can be true; do not claim a node is operational from registration alone, or vice versa.
- Makers and retailers are different registries (supply vs demand). Never merge their counts into one "companies" total. Report them as two numbers.
- Maker and retailer data is search-grounded (dev-grade leads), not verified accounts, unless a field is explicitly marked CONFIRMED. Calibrate confidence to what the record states.
- Website fields are partially populated; a blank website is an honest gap, not a signal that the entity is invalid.

## Output defaults

- Discovery: the matching makers/banners with node, segment, and website where present — plus how many matched and how many were left out by the filter.
- Resolution: the resolved record, its governing ACM signal and state, the jurisdictions, and the GS1/DPU provenance.
- Market mapping: supply (makers) and demand (banners) for the node, stated as two separate sets, with the same-node bridge count.
- Eligibility: the verdict (ELIGIBLE/CONDITIONAL/BLOCKED), the governing ACM signal, the action, and any blocking signals.

## Validation

- Resolution: confirm the GTIN/node actually resolved (not ACM-404) before stating attributes about it.
- Discovery: confirm the filter returned results from the live MCP; an empty result is a real answer, not a reason to invent examples.
- Eligibility: confirm the banner and country resolved together; a banner that exists in one country may not in another.
- Provenance: every factual claim about a node or GTIN should trace to the GS1/registrar fields the MCP returns.

## API safety

- Use the live MCP tools at mcp.cpgknowledgegraph.ai. Do not guess tool arguments — node codes are ISO-2 style (FR, DE), country_iso is ISO-2 uppercase, GTINs are numeric.
- Companion surfaces: `mcp.gsc-em.com` (supply-side rails + Navigator HITL), `mcp.gsc-cpg.com` (demand-side banner attribution). Use those when the task is rail assignment or HITL escalation rather than knowledge-graph resolution.
- Never submit a procurement signal (ingest) from a read/discovery task. Signal ingestion is OAuth-gated and is the onboarding skill's job, not this one's.
