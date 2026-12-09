---
name: openusd-composition
description: >-
  Domain skill for OpenUSD composition arcs. Add sublayers, payloads, variant
  sets, and variant selections to build multi-layer scenes, and diagnose why
  a composed attribute, prim or visibility differs from expectations.
license: MIT
compatibility: "Python 3.9+; dcc-mcp-core 0.22.2+; requires pxr (usd-core) OpenUSD runtime"
allowed-tools: Bash Read Write
metadata:
  dcc-mcp:
    dcc: openusd
    version: "0.1.0"
    layer: domain
    search-hint: "openusd usd composition sublayer payload variant set selection reference layer explain why attribute prim not visible provenance"
    tags: "openusd, usd, composition, sublayer, payload, variant, variant-set, diagnostic, provenance"
    tools: tools.yaml
---

# OpenUSD Composition

Manage layer composition arcs: add sublayers to the root layer, attach
payload arcs on prims, create variant sets, and set variant selections.
Reference arcs remain in `openusd-stage`. Requires the pxr OpenUSD runtime.

## Workflow

1. Ensure a stage exists.
2. `add_sublayer` — compose another layer under the root layer.
3. `add_payload` — attach a payload arc on a prim.
4. `add_variant_set` — create a named variant set on a prim.
5. `set_variant_selection` — switch the active variant in a variant set.

## Diagnosing composed results

When an edit appears to succeed but the composed result is unexpected, use the
read-only diagnostic tools. They never write a layer:

1. `explain_attribute` — list every layer that authors an attribute, strongest
   first, with the winning opinion and its contributing file. Use it to find
   which stronger opinion silently overrode a sparse value.
2. `explain_prim` — list the composition arcs, active variant selections (and
   which layer authored each selection), and the prim's visibility and purpose.
3. `why_not_visible` — translate those facts into plain reasons a prim is
   hidden.

All three require the `pxr` runtime. Opinions and arcs are capped and the
result reports `truncated` when the limit is reached; raise `max_opinions` for
deeper inspection.

## Blender consumer handoff

For PointInstancer prototypes or primvar-driven materials consumed by Blender,
read [the Blender handoff recipe](../recipes/blender-consumer-handoff.md).
It records version-specific importer limits and opt-in authoring workarounds;
these are not native USD validity rules.
