# dcc-mcp-openusd Skills

Bundled OpenUSD skills are intentionally small and progressive:

- `openusd-project`: project folder lifecycle and snapshots.
- `openusd-stage`: stage authoring and inspection, including indexed mesh UVs.
- `openusd-instancer`: typed `UsdGeom.PointInstancer` authoring with validated instance arrays and prototype targets.
- `openusd-validate`: validation and USDZ-style packaging.
- `openusd-material`: material authoring (UsdShadeMaterial, UsdPreviewSurface), portable UV texture networks, and binding.
- `openusd-light-camera`: camera (UsdGeomCamera) and light (DistantLight, SphereLight) creation with transforms.
- `openusd-animation`: stage time codes and translate/rotate/scale time samples.
- `openusd-composition`: sublayers, payloads, variant sets, and variant selections for multi-layer scenes, plus read-only composition-provenance diagnostics (`explain_attribute`, `explain_prim`, `why_not_visible`).
- `openusd-timeline`: OpenTimelineIO interop — import an OTIO timeline into the stage time axis, export it back, and assert round-trip parity (`opentimelineio` required).

Load only the skill needed for the current task, then follow the declared
`next-tools` hints.
