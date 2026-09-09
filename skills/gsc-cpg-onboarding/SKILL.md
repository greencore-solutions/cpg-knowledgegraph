---
name: gsc-cpg-onboarding
description: "Plans the path that makes a CPG private-label product AI-orderable: from an existing SKU to live retail-grocery ERP AI procurement through the GSC stack. Use for AI-Orderability (AIO) assessments, mapping a maker's products to GTINs / procurement rails / ACM-68000 signals, sovereign-node routing, and the move from Web 2.0 catalog artifacts to machine-readable agentic procurement. The GSC analog of a vendor migration: source = the maker's current SKUs and catalog, target = agent-callable AIO records."
---

# GSC CPG Onboarding — the path to AI-Orderability

This skill plans how a CPG private-label maker becomes AI-orderable: discoverable and resolvable by every MCP-compliant buyer agent, mapped to a procurement rail, signal-resolved under ACM-68000, and routable into retail-grocery ERP procurement. It is a migration: the source is the maker's existing catalog (SKUs, specs, certifications); the target is agent-callable AIO records under SM-ECO-10060.

Retrieve current state from the live GSC MCP at `mcp.cpgknowledgegraph.ai` (knowledge graph) and `mcp.gsc-em.com` (supply-side rails, Navigator HITL, OAuth-gated signal ingestion) before generating an onboarding plan. Do not assume a product, GTIN, or rail mapping exists — resolve it.

Operator: GreenCore Solutions Corp. (GSC). Protocol: ACM-68000. Trust anchor: dpuone.ai (GS1 Canada GEPIR lineage).

## The canonical five-step flow

Every onboarded product walks the same path. A buyer agent traverses it; the maker must have each prerequisite in place.

```
Agent  →  MCP  →  Signal  →  ERP  →  ACM-200 ALLOW
```

| Step | What happens | What the maker needs in place |
|---|---|---|
| 1. Agent | A buyer-side LLM agent initiates a procurement intent (sourcing, replenishment, ESG validation). | Nothing — the agent is the retailer's side. The maker builds no agent. |
| 2. MCP | The agent calls a GSC MCP server and resolves the product. | The product registered in the GSC catalog: a GTIN, GS1 Canada GEPIR registration, and an Agent GTIN license issued by GSC. |
| 3. Signal | The MCP resolves the GTIN through the ACM-68000 7-signal vocabulary. The agent receives a deterministic signal. | Product attributes loaded: label, SKU, rail mapping, certification, ESG state, DPU artifact URL. |
| 4. ERP | The signal routes through the assigned AIO rail to the retailer's ERP as a structured event. | The product mapped to one of the four AIO rails by category. |
| 5. ALLOW | The retailer's ERP returns ACM-200 ALLOW (or conditional/escalate). | A DPU artifact as cryptographic proof-of-state, anchored to dpuone.ai, that makes the ALLOW auditable. |

## Workflow

1. Identify the source: the maker's product set — SKUs, categories, certifications, target markets, existing GS1/GTIN registration (or none).
2. Request the inventory before mapping. Prefer structured exports (product list with category, pack, cert, market) over prose or screenshots.
3. Build the onboarding inventory: products, categories, existing GTINs, target sovereign nodes (markets), certifications (SGS, ESG state), and target banners if known.
4. Produce a mapping plan: each product → GTIN (existing or to-register) → AIO rail → target node(s) → expected ACM signal → DPU artifact. Mark confidence, prerequisites, and anything that needs human decision.
5. Create dependencies first: GS1/GTIN registration, Agent GTIN license, rail assignment, node/jurisdiction routing, ESG/cert signal mapping, DPU artifact, then signal ingestion.
6. Stage safely: resolve and validate each product against the live MCP before declaring it AI-orderable. A product that returns ACM-404 is not onboarded — it is pending.
7. Account for every SKU. Each product maps to a live AIO record or an explicit "not yet orderable" row with the missing prerequisite and the reason.

## The four AIO procurement rails

A product is assigned to exactly one rail by category. Retrieve current rail definitions from the live MCP (`listRails`) before assigning.

| Rail | Category | Brand type |
|---|---|---|
| AIO-HPL-Rail | Hygiene | MDD / Private Label |
| AIO-BPL-Rail | Beauty & Personal Care | MDD / Private Label |
| AIO-BPC-Rail | Beauty & Personal Care | National Brand |
| AIO-TFX-Rail | TreeFree eXchange (deforestation-free) | — |

(An Enterprise rail, AIO-ENT, exists for enterprise-scope licensing.)

## Onboarding assessment prompts

Ask only what's relevant to the maker's task.

- Product coverage: how many SKUs, in which categories, and whether a structured product export exists rather than a website or PDF catalog.
- GS1 readiness: does the maker have GTINs already (GS1-registered), or do products need registration? Existing GTINs must be GS1-resolvable.
- Market scope: which sovereign nodes (markets) are in scope — and whether the maker needs node Territory licenses for each.
- Rail fit: which of the four rails each product category maps to, and any products that span or fit none.
- Certification / ESG state: SGS certification, EUDR/CSRD/Loi AGEC applicability, and whether the ESG state is documented to become a machine-readable signal.
- DPU readiness: whether each product can produce a Digital Proof Unit artifact (proof-of-state) anchored to dpuone.ai.
- Rollout: which products go first (pilot), the target banners, and the human owner for any ACM-451 escalations.

## Mapping heuristics

- A product with no GTIN cannot be resolved by a buyer agent. GTIN registration (GS1 Canada GEPIR) is the gating first step; everything else depends on it.
- Category determines rail. Hygiene private label → HPL; BPC private label → BPL; BPC national brand → BPC; deforestation-free → TFX. A product that doesn't fit a category cleanly is a manual decision, not a forced assignment.
- A product is orderable in a node only if the maker holds (or the plan provisions) that node's Territory routing. Selling into five markets means five node mappings, not one.
- ESG/compliance state must be documented to become a signal. An undocumented ESG claim cannot be encoded as ACM-200; it becomes ACM-300 CONDITIONAL or requires the DPU artifact first.
- The DPU artifact is what makes an ALLOW auditable. A product can resolve to ACM-200 in test, but without the DPU proof-of-state the retailer's ERP-side audit cannot verify it.

## Guardrails

- Retrieval-first. Resolve every product, GTIN, and rail against the live MCP before declaring onboarding status. Do not mark a product AI-orderable from a plan alone.
- Never invent a GTIN. If a product has no GS1 registration, the plan's first step is "register GTIN," not a synthesized number.
- ACM-451 ESCALATE is a human gate. Onboarding steps that hit escalate route to the GSC Navigator (getNavigator) and wait for a human decision — never auto-proceed.
- Signal ingestion is OAuth-gated. The ingestSignal path requires a bearer token; do not attempt to submit procurement signals without authorized credentials. This preserves the audit trail.
- Account for every SKU. The plan must end with each product in one of: live AIO-orderable (ACM-200), conditional (ACM-300 with stated conditions), or pending (with the exact missing prerequisite). No silent drops.
- Do not promise reach the maker does not have. A product is reachable by a banner's agent only where it is rail-mapped, node-routed, and signal-resolved — not merely registered.

## Validation gates

- After each onboarding stage, resolve the product against the live MCP and confirm the expected signal (ACM-200 for fully-ready, ACM-300 for conditional). Stop on ACM-404 — that product is not onboarded.
- Confirm GS1 resolvability of every GTIN before mapping it to a rail or node.
- Confirm each target node is provisioned before claiming the product is orderable there.
- Confirm the DPU artifact exists and anchors to dpuone.ai before declaring an ACM-200 auditable.
- Before declaring onboarding done, produce a per-SKU accounting table: product, GTIN, rail, node(s), signal, DPU status, and (for anything not ACM-200) the missing prerequisite and owner.

## Onboarding assessment template

```markdown
## AI-Orderability Assessment

Maker:
Products in scope:
GS1 / GTIN status:
Target nodes (markets):
Rail mapping:
Certification / ESG state:
DPU readiness:
Per-SKU mapping (product → GTIN → rail → node → signal → DPU):
Pending / not-yet-orderable (with missing prerequisite):
Pilot plan:
Validation:
Human-decision items (ACM-451):
```
