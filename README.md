# DCC Buddy for OpenUSD

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/dcc-buddy-openusd-dark.svg">
    <img src="docs/assets/dcc-mcp-openusd.svg" alt="DCC Buddy for OpenUSD" width="600">
  </picture>
</p>

## Scene gallery · 场景展示

Real renders of USD-authored scenes, from a stylized assembly study to an
architectural greenhouse. OpenUSD stores and composes the scene; Blender
imports it and produces the Cycles render.

| Garden Light · architectural study / 写实温室 | Seedlight · stylized assembly / 风格化装配 |
| --- | --- |
| ![Garden Light greenhouse with glass, brickwork and original procedural plants](docs/assets/gallery/garden-light.png) | ![Seedlight three-bay conservatory with amber foliage](docs/assets/gallery/seedlight-amber.png) |
| An approved still with typed UV/texture authoring and CC0 surface/environment assets. | The original modular study: native instances, relative references, a payload and foliage variants. |

Authoring combines typed DCC Buddy calls with explicit native `pxr` steps;
Blender supplies rendering and final look development. These stills do not
claim that every Blender shader node round-trips through USD.
[What was tested, runtime boundaries and image credits](docs/gallery.md).

两图均为真实 USD 场景的 Blender/Cycles 渲染：左为已认可的写实温室单帧，右为
早期 Seedlight 三联温室技术样例。OpenUSD 负责存储、组合与互换，Blender 负责
渲染及最终材质调整；原生 pxr 补足步骤不冒称 typed 接口能力。毛发、粒子、体积和
动力学已有小型数据验证，尚未作为动态渲染作品展示。图片来源与独立于代码许可的
[媒体权利说明](docs/gallery.md#artwork-rights)见详情。

<!-- dcc-mcp-coverage-pointer:start -->
<!-- Generated from dcc-mcp-catalog.yml by scripts/generate_adapter_pointer.py in dcc-mcp/dcc-mcp-core. Do not edit by hand. -->
## Part of the DCC Buddy host matrix

**dcc-mcp-openusd** — OpenUSD adapter and skills for DCC Buddy.

It is one of **49 host adapters** in the DCC Buddy catalog. Every adapter speaks the
same MCP protocol and builds on the same core runtime contract; each one exposes the
tools its own host needs on top of that.

- [All host adapters and install metadata](https://dcc-mcp.github.io/ecosystem)
- [Host matrix on the core README](https://github.com/dcc-mcp/dcc-mcp-core#readme)
- [Showcase](https://dcc-mcp.github.io/showcase)

This block is generated from the catalog entry in
[`dcc-mcp-catalog.yml`](https://github.com/dcc-mcp/dcc-mcp-core/blob/main/dcc-mcp-catalog.yml).
Re-run the generator after changing the catalog.
<!-- dcc-mcp-coverage-pointer:end -->

## Agent workflow

AI agents can use `dccmcp` for discovery and calls; the default local
profile may call an instance directly, while gateway routing is available.
IDE users may use the MCP endpoint. Prefer typed skills and tools over raw scripts.

### Install or update the CLI

`dccmcp` is the preferred control path for shell-capable agents.
The `dcc-mcp-cli` executable remains a compatibility alias. If `dccmcp` is
missing, even when an older `dcc-mcp-cli` exists, ask the user before
installing the latest official release:

```bash
# Linux/macOS
curl -fsSL https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-core/main/scripts/install-cli.sh | sh

# Windows PowerShell
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/dcc-mcp/dcc-mcp-core/main/scripts/install-cli.ps1 | iex"
```

Keep an official build current through the release manifest:

On Linux, standalone CLI 0.23.0 and 0.23.1 installations should first rerun
the official installer with their existing `--install-dir`; their updater can
remove executable permission.

```bash
dccmcp update check
dccmcp update
```

`update` checks, downloads, and stages the latest CLI. A later ordinary command
such as `dccmcp list` applies the staged update unless `--no-update-maintenance`
is set. Help, version, `update inspect`, and `update discover` leave it pending.
It does not update a running `dcc-mcp-server`; update that server in its own
environment.

```bash
dccmcp dcc-types
dccmcp list
dccmcp search --query "<task>" --dcc-type openusd
# Follow the returned next_step before calling the selected tool.
dccmcp call <tool-slug> --json '{"key":"value"}'
```

`dcc-types` reports release-catalog support; `list` reports live sessions. If a
search returns a `next_step`, follow it to load a skill, describe the tool, or call it as directed. For post-task improvement,
route task calls with `--require-gateway --agent-session-id <task-id>`, then
query `dccmcp stats --range 24h --session-id <task-id>`. Direct local MCP
calls are not included in gateway statistics. Pass the bounded evidence to
the `review_skill_improvement` prompt from `dcc-mcp-skills-creator`.


OpenUSD adapter and skills for the DCC Model Context Protocol ecosystem.

`dcc-mcp-openusd` runs a headless OpenUSD-oriented MCP server that can create
portable USD project folders, author simple stages, add references, validate
stages, and package USDZ-like archives. It is designed to plug into the
`dcc-mcp-core` gateway and skills-first workflow.

## Install

Follow the [wheel-first installation and lifecycle guide](install.md). The
adapter requires `dcc-mcp-core>=0.22.2`. After installing a trusted wheel, run:

```bash
dcc-mcp-openusd doctor --json
dcc-mcp-openusd verify --json
```

The base install operates in **text-fallback mode**: it reads and writes USDA
text without requiring the Pixar USD runtime. This mode is suitable for
lightweight agents, CI gates, and environments where native USD libraries
are unavailable.

For full OpenUSD runtime behavior, install the optional Pixar USD bindings:

```bash
python -m pip install --only-binary=:all: "dcc-mcp-openusd[openusd]"
```

Timeline interop (`openusd-timeline`) additionally needs OpenTimelineIO:

```bash
python -m pip install "dcc-mcp-openusd[timeline]"
```

The `[openusd]` extra pulls in `usd-core>=24.11` (the Pixar open-source USD
Python bindings, importable as `pxr`). With pxr installed, all stage
authoring, material binding, camera/light definition, time-sampled animation,
and composition-arc operations go through the native USD runtime.

### Runtime mode detection

```python
from dcc_mcp_openusd.runtime import detect_runtime

runtime = detect_runtime()
print(runtime.has_pxr)  # True when pxr is installed
print(runtime.version)  # API tuple label, for example "0.26.5"
```

Every public function returns a `"runtime"` field in its result dict —
`"pxr"` when the native runtime was used, `"text-fallback"` otherwise.

### Feature boundary

| Feature | Text-fallback | pxr runtime |
| --- | --- | --- |
| `create_stage`, `create_project` | USDA text | Native `Usd.Stage` |
| `list_stage`, `define_xform`, `define_prim` | USDA parse + insert | Native API |
| `add_reference`, `set_xform_ops` | USDA text | Native API |
| `validate_stage` | Root-layer rules (USDA parse) | Root-layer rules + composed VDB/instancer checks |
| `create_point_instancer` | — | Typed arrays with validation; requires pxr |
| `fix_reference_path` (report + rewrite) | USDA text | Shared readback |
| `suggest_material_bind` (suggest) | USDA parse | Shared readback |
| `snapshot_stage` | File copy | File copy |
| `package_usdz` | Unchecked root-only ZIP | Dependency preflight + native USDZ; fails on missing assets |
| Material binding (`UsdShade`) | — | Requires pxr |
| Camera / Light (`UsdGeomCamera`, `UsdLux`) | — | Requires pxr |
| Time-sampled animation | — | Requires pxr |
| Sublayer / payload composition | — | Requires pxr |
| OTIO timeline import / export / parity | — | Requires pxr + `opentimelineio` |

Advanced features that cannot be expressed through text-fallback raise
`OpenUsdError("... requires the Pixar USD (pxr) package. Install it with: pip install usd-core")`
when pxr is absent.

`validate_stage` shares its root-layer metadata, composition and material rules
across both runtimes. With `pxr`, it additionally validates connected OpenVDB
field dependencies and PointInstancer parallel arrays/prototype targets on the
composed stage, without loading payloads. Optional unrelated asset attributes
are not treated as required volume dependencies. The `native_checks` result
field reports `performed`, `unavailable`, or `failed`.

Native `package_usdz` requires all package dependencies to resolve and never
silently downgrades a failed native package to a root-only ZIP. Its result includes
`dependency_check`, `complete`, and `unresolved_assets`; text-fallback reports
`complete: null` and `dependency_check: "unavailable"`. See the
[validation and packaging boundaries (English / 中文)](docs/native-validation.md).
The registry is `dcc_mcp_openusd.runtime.VALIDATION_RULES`.

The result is a `ValidationResult`
(`{success, message, stage_file, issues, summary, next_steps}`): `summary` counts
issues per severity, and `next_steps` aggregates every issue's steps so an agent
can act without walking `issues`. Each issue is a `ValidationIssue`
(`{code, severity, message, location, strict_promoted, suggested_fix, next_steps}`)
whose `location` is a discriminated object —
`{"kind": "prim"|"layer"|"line", "path": …, "line": …, "label": …}` — so callers
tell a prim path from a layer or a line number by reading `kind` instead of
re-parsing brackets. `strict_promoted` marks issues that only became errors
because the run was strict. See
`dcc_mcp_openusd.validation` for the schema and
[`openusd-validate/SKILL.md`](src/dcc_mcp_openusd/skills/openusd-validate/SKILL.md)
for the agent-facing contract.

Issues point at the skill that can fix them: `UNRESOLVED_REFERENCE` suggests
`openusd_stage__fix_reference_path`, and `UNBOUND_MATERIAL` /
`DANGLING_MATERIAL_BINDING` suggest `openusd_material__suggest_material_bind`.
Both fix skills run on the shared facts, so they agree with the validator on
every runtime, and both read back what they write instead of claiming a fix
that did not happen. Reporting needs no pxr; applying a material binding does.

## Portable textured materials / 可移植纹理材质

`set_mesh_uvs` authors static indexed or non-indexed mesh texture coordinates.
`connect_preview_surface_texture` connects standard UV textures for color,
roughness, metalness, opacity, clearcoat, occlusion, and tangent-space normals.
Both require pxr and preserve relative texture asset paths. See the
[English / 中文 guide](docs/uv-textures.md) for typed arguments, layer behavior,
packaging, and renderer boundaries.

两个新 typed 工具支持网格 UV 和标准 Preview Surface 纹理连接；相对资源路径、
索引 UV 与保存重开均有原生测试。详细用法及限制见上述双语说明。

## Run

```bash
dcc-mcp-openusd
```

The instance uses an OS-assigned direct port. Connect through the stable local
gateway, or discover the exact direct URL with `dccmcp list`.

Daemon startup, explicit pidfiles, identity-verified platform-specific stop,
upgrade, and uninstall are documented in [install.md](install.md). Doctor and
verify never start the service or daemon.

## Bundled Skills

The package ships nine bundled skills:

| Skill | Purpose |
| --- | --- |
| `openusd-project` | Create self-contained project folders and snapshots. |
| `openusd-stage` | Create stages, list prims, define xforms, set xform ops, modify stage metadata, add references, and repair broken reference paths. |
| `openusd-instancer` | Create typed `UsdGeom.PointInstancer` prims with validated instance arrays and prototype targets (requires pxr). |
| `openusd-validate` | Validate stage invariants and package a USDZ-style archive. |
| `openusd-material` | Create UsdShadeMaterial prims, attach UsdPreviewSurface shaders, bind materials to geometry, and suggest missing bindings. |
| `openusd-light-camera` | Create cameras (UsdGeomCamera) and lights (DistantLight, SphereLight) with transforms. |
| `openusd-animation` | Set stage time codes and author translate/rotate/scale time samples. |
| `openusd-composition` | Add sublayers, payloads, variant sets, and variant selections for multi-layer scenes. |
| `openusd-timeline` | Import an OpenTimelineIO timeline into the stage time axis, export a stage back to OTIO, and assert round-trip parity. |

Agents should follow the normal DCC Buddy flow:

1. `search_skills(query="openusd stage")`
2. `load_skill("openusd-stage")`
3. Call a typed tool such as `openusd_stage__create_stage`
4. Validate with `openusd_validate__validate_stage`
5. Follow each issue's `suggested_fix` to repair the stage

## Scope

This repository is intentionally an adapter/domain-skill package, not a new
core USD engine. `dcc-mcp-core` remains the shared transport, gateway,
validation, telemetry, and skill-loading foundation. This package owns
OpenUSD-specific project semantics, stage authoring tools, validation policy,
and packaging workflows.

## Development

```bash
# Minimal setup (text-fallback, fast CI gate)
pip install -e ".[dev]"
pytest tests/ --ignore=tests/e2e

# Full setup (pxr runtime, material/light/animation/composition/timeline tests)
pip install -e ".[dev,openusd]"
pytest tests/e2e/ -v
ruff check src tests tools
python -m build
```

The CI matrix enforces both modes:
- **`test-minimal`** — no pxr, runs unit tests + contract test (text-fallback baseline)
- **`test-openusd`** — with pxr, runs the e2e golden-path suite

## Release

The repository uses `release-please`; PyPI publishing is wired through the
`pypi` GitHub environment.
