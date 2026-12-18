---
name: openusd-instancer
description: >-
  Domain skill for authoring typed UsdGeom.PointInstancer prims. Drive many
  instances from one or more prototype prims with validated positions,
  protoIndices, orientations, scales, ids and invisibleIds arrays. Requires pxr.
license: MIT
compatibility: "Python 3.9+; dcc-mcp-core 0.22.2+; requires pxr (usd-core) OpenUSD runtime"
allowed-tools: Bash Read Write
metadata:
  dcc-mcp:
    dcc: openusd
    version: "0.1.0"
    layer: domain
    search-hint: "openusd usd point instancer instancing prototype forest vegetation scatter crowd debris instances positions protoIndices orientations scales ids invisibleIds typed author"
    tags: "openusd, usd, instancer, pointinstancer, instancing, prototype, scatter, vegetation, crowd"
    tools: tools.yaml
---

# OpenUSD Instancer

Author a typed `UsdGeom.PointInstancer` that renders many instances of a
prototype asset from a single copy of its geometry. Use it for vegetation,
debris, crowds and repeated props where a scene would otherwise contain
thousands of near-identical prims.

## `create_point_instancer`

```text
create_point_instancer(
    stage_file, prim_path, prototype_paths, positions, proto_indices,
    orientations=[], scales=[], ids=[], invisible_ids=[]
)
```

- `prototype_paths` lists absolute paths of prims that already exist in the
  stage; each is bound as a target of the `prototypes` relationship. Order
  defines the indices used by `proto_indices`.
- `positions` holds one `[x, y, z]` per instance; `proto_indices` selects the
  prototype for each instance. Both must have the same, non-zero length.
- `orientations` are per-instance `[real, i, j, k]` quaternions; `scales` are
  `[x, y, z]` triplets. Both are optional but must match the instance count.
- `ids` assign stable identifiers. `invisible_ids` lists instance **IDs** to
  hide: when `ids` is supplied each value must match one of them; otherwise
  values are 0-based instance indices. Both are optional integers.

Every input is validated before anything is written: per-instance arrays must
agree in length, `proto_indices` must stay within the prototype range,
`invisible_ids` must match an id (or an instance index when `ids` is omitted),
numeric values must be finite and within the stored type's range, and every
prototype prim must exist. Violations return a structured error with a stable
`error` code (for example `length_mismatch`, `proto_index_out_of_range`,
`invisible_id_out_of_range`, `prototype_missing`) instead of writing bad data.

Calling the tool again on the same `prim_path` redefines the instancer and
replaces its arrays: omitted optional arrays are cleared, so stored state
always matches the latest call. The `prototypes` relationship is set explicitly
so targets from weaker layers do not survive.

The result reports `instance_count`, `prototype_count`, `prototype_paths` and
`runtime: "pxr"`. Follow it with `openusd_validate__validate_stage` — the
validator already checks PointInstancer arrays and prototype targets on the
composed stage, closing the author/validate loop.

This tool requires the Pixar USD (`pxr`) runtime; in text-fallback mode it
returns a structured `requires_pxr` error and leaves the stage untouched.

中文：创建类型化 PointInstancer，将已有原型 prim 绑定为 prototype，并写入经过校验的
positions / protoIndices / orientations / scales / ids / invisibleIds 并行数组；输入不一致时
返回结构化错误，不会写入坏数据。需要 pxr 运行时。
