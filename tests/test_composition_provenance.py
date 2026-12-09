"""Read-only composition-diagnostic tools.

These tests build a minimal layered stage with pxr when it is available and
verify that the agent can explain which file authored a value and which file
decided a variant selection. The no-pxr boundary is verified independently by
forcing the runtime off, so the suite is meaningful in either environment.
"""

from __future__ import annotations

import importlib.util
import os
from pathlib import Path

import pytest

from dcc_mcp_openusd.runtime import (
    OpenUsdError,
    RuntimeInfo,
    detect_runtime,
    explain_attribute,
    explain_prim,
    why_not_visible,
)

_HAS_PXR = detect_runtime().has_pxr


@pytest.fixture
def force_no_pxr(monkeypatch):
    monkeypatch.setattr("dcc_mcp_openusd.runtime._RUNTIME_INFO", RuntimeInfo(has_pxr=False))


def _make_layered_stage(tmp_path):
    """Return (root_path, base_path, override_path) for a sublayer+variant stage.

    A base layer authors ``fbx:speed = 1.0`` and selects variant ``lod=high``
    whose opinion sets ``fbx:speed = 2.0``. A stronger sublayer on the root
    overrides the attribute to ``3.0``. The composed winner must be 3.0 from
    the sublayer, and the variant selection must be attributed to the base.
    """
    pxr = pytest.importorskip("pxr")
    Usd, Sdf = pxr.Usd, pxr.Sdf

    base = tmp_path / "base.usda"
    override = tmp_path / "override.usda"
    root = tmp_path / "scene.usda"

    base_stage = Usd.Stage.CreateNew(str(base))
    hero = base_stage.DefinePrim("/World/Hero", "Xform")
    hero.CreateAttribute("fbx:speed", Sdf.ValueTypeNames.Float).Set(1.0)
    variants = hero.GetVariantSets().AddVariantSet("lod")
    variants.AddVariant("high")
    variants.SetVariantSelection("high")
    with variants.GetVariantEditContext():
        hero.CreateAttribute("fbx:speed", Sdf.ValueTypeNames.Float).Set(2.0)
    base_stage.GetRootLayer().Save()

    override_stage = Usd.Stage.CreateNew(str(override))
    hero_override = override_stage.DefinePrim("/World/Hero", "Xform")
    hero_override.CreateAttribute("fbx:speed", Sdf.ValueTypeNames.Float).Set(3.0)
    override_stage.GetRootLayer().Save()

    root_stage = Usd.Stage.CreateNew(str(root))
    root_stage.GetRootLayer().subLayerPaths.insert(0, override.name)
    root_hero = root_stage.DefinePrim("/World/Hero", "Xform")
    root_hero.GetReferences().AddReference(base.name, "/World/Hero")
    root_stage.GetRootLayer().Save()
    return str(root), str(base), str(override)


@pytest.mark.skipif(_HAS_PXR, reason="pxr is available — no-pxr path cannot be tested")
class TestDiagnosticsPxrMissing:
    def test_explain_attribute_requires_pxr(self, tmp_path, force_no_pxr):
        stage = tmp_path / "scene.usda"
        stage.write_text("#usda 1.0\n", encoding="utf-8")
        with pytest.raises(OpenUsdError, match="pxr runtime"):
            explain_attribute(str(stage), "/World/Hero", "fbx:speed")

    def test_explain_prim_requires_pxr(self, tmp_path, force_no_pxr):
        stage = tmp_path / "scene.usda"
        stage.write_text("#usda 1.0\n", encoding="utf-8")
        with pytest.raises(OpenUsdError, match="pxr runtime"):
            explain_prim(str(stage), "/World/Hero")

    def test_why_not_visible_requires_pxr(self, tmp_path, force_no_pxr):
        stage = tmp_path / "scene.usda"
        stage.write_text("#usda 1.0\n", encoding="utf-8")
        with pytest.raises(OpenUsdError, match="pxr runtime"):
            why_not_visible(str(stage), "/World/Hero")


@pytest.mark.skipif(not _HAS_PXR, reason="pxr not available")
class TestDiagnosticsPxrAvailable:
    def test_explain_attribute_reports_ordered_winning_opinion(self, tmp_path):
        root, _base, override = _make_layered_stage(tmp_path)
        before = open(root, "rb").read()

        result = explain_attribute(root, "/World/Hero", "fbx:speed")

        assert result["runtime"] == "pxr"
        assert result["resolved_value"] == 3.0
        assert result["opinion_count"] >= 3
        assert result["winning_opinion"]["value"] == 3.0
        assert os.path.basename(result["winning_opinion"]["layer"]) == os.path.basename(override)
        # Strongest opinion first, all authored values captured.
        authored = [op["value"] for op in result["opinions"] if op["authored"]]
        assert authored[0] == 3.0
        assert 1.0 in authored and 2.0 in authored
        # The override that variants cannot beat is a variant opinion.
        assert any("lod=high" in op["path"] for op in result["opinions"])
        assert result["truncated"] is False
        assert open(root, "rb").read() == before, "diagnostics must not write the stage"

    def test_explain_attribute_default_value_winner_ignores_stronger_time_samples(self, tmp_path):
        """A stronger layer's time samples must not be named as the source of a
        default-time value that actually resolves from a weaker layer's default."""
        pxr = pytest.importorskip("pxr")
        Usd, Sdf = pxr.Usd, pxr.Sdf

        weak = tmp_path / "weak.usda"
        strong = tmp_path / "strong.usda"
        root = tmp_path / "scene.usda"

        weak_stage = Usd.Stage.CreateNew(str(weak))
        weak_prim = weak_stage.DefinePrim("/World/Obj", "Xform")
        weak_prim.CreateAttribute("speed", Sdf.ValueTypeNames.Float).Set(10.0)
        weak_stage.GetRootLayer().Save()

        # Stronger layer authors only a time sample at frame 1, no default.
        strong_stage = Usd.Stage.CreateNew(str(strong))
        strong_prim = strong_stage.DefinePrim("/World/Obj", "Xform")
        strong_prim.CreateAttribute("speed", Sdf.ValueTypeNames.Float).Set(20.0, 1.0)
        strong_stage.GetRootLayer().Save()

        root_stage = Usd.Stage.CreateNew(str(root))
        root_stage.DefinePrim("/World/Obj", "Xform")
        root_stage.GetRootLayer().subLayerPaths.insert(0, strong.name)
        root_stage.GetRootLayer().subLayerPaths.insert(1, weak.name)
        root_stage.GetRootLayer().Save()

        result = explain_attribute(str(root), "/World/Obj", "speed")

        assert result["resolved_value"] == 10.0
        # The default-time value resolves from the weaker layer's default, even
        # though the strongest spec carries only a time sample.
        assert result["winning_opinion"]["value"] == 10.0
        assert os.path.basename(result["winning_opinion"]["layer"]) == os.path.basename(weak)
        assert result["winning_opinion"]["authored"] is True
        # The stronger time-sample opinion is still reported in the ordered list.
        assert any(
            os.path.basename(op["layer"] or "") == os.path.basename(strong) and op["time_samples"]
            for op in result["opinions"]
        )

    def test_explain_attribute_time_sample_winner(self, tmp_path):
        """When the default-time value resolves from time samples, the winner
        must be a spec that actually carries time samples."""
        pxr = pytest.importorskip("pxr")
        Usd, Sdf = pxr.Usd, pxr.Sdf

        weak = tmp_path / "weak.usda"
        strong = tmp_path / "strong.usda"
        root = tmp_path / "scene.usda"

        weak_stage = Usd.Stage.CreateNew(str(weak))
        weak_prim = weak_stage.DefinePrim("/World/Obj", "Xform")
        weak_prim.CreateAttribute("speed", Sdf.ValueTypeNames.Float).Set(10.0)
        weak_stage.GetRootLayer().Save()

        # The stronger layer supplies both a default and an animated sample.
        strong_stage = Usd.Stage.CreateNew(str(strong))
        strong_prim = strong_stage.DefinePrim("/World/Obj", "Xform")
        strong_attr = strong_prim.CreateAttribute("speed", Sdf.ValueTypeNames.Float)
        strong_attr.Set(30.0)
        strong_attr.Set(20.0, 1.0)
        strong_stage.GetRootLayer().Save()

        root_stage = Usd.Stage.CreateNew(str(root))
        root_stage.DefinePrim("/World/Obj", "Xform")
        root_stage.GetRootLayer().subLayerPaths.insert(0, strong.name)
        root_stage.GetRootLayer().subLayerPaths.insert(1, weak.name)
        root_stage.GetRootLayer().Save()

        result = explain_attribute(str(root), "/World/Obj", "speed")

        assert result["resolved_value"] == 30.0
        assert result["winning_opinion"]["value"] == 30.0
        assert os.path.basename(result["winning_opinion"]["layer"]) == os.path.basename(strong)

    def test_explain_attribute_missing_attribute_is_an_error(self, tmp_path):
        root, _base, _override = _make_layered_stage(tmp_path)
        with pytest.raises(OpenUsdError, match="Attribute not found"):
            explain_attribute(root, "/World/Hero", "does_not_exist")

    def test_explain_attribute_missing_prim_is_an_error(self, tmp_path):
        root, _base, _override = _make_layered_stage(tmp_path)
        with pytest.raises(OpenUsdError, match="Prim not found"):
            explain_attribute(root, "/World/Unknown", "fbx:speed")

    def test_explain_attribute_truncates_bounded_opinions(self, tmp_path):
        root, _base, _override = _make_layered_stage(tmp_path)
        result = explain_attribute(root, "/World/Hero", "fbx:speed", max_opinions=1)
        assert result["opinion_count"] == 1
        assert result["truncated"] is True

    def test_explain_prim_reports_arcs_and_variant_contributor(self, tmp_path):
        root, base, _override = _make_layered_stage(tmp_path)
        result = explain_prim(root, "/World/Hero")

        assert result["runtime"] == "pxr"
        assert result["active"] is True
        arc_names = {arc["arc"] for arc in result["composition"]}
        assert "reference" in arc_names and "variant" in arc_names
        # The variant selection is attributed to the file that authored it.
        lod = next(v for v in result["variants"] if v["name"] == "lod")
        assert lod["selection"] == "high"
        assert os.path.basename(lod["selected_by"]) == os.path.basename(base)

    def test_explain_prim_truncates_bounded_arcs(self, tmp_path):
        root, _base, _override = _make_layered_stage(tmp_path)
        result = explain_prim(root, "/World/Hero", max_opinions=1)
        assert result["arc_count"] == 1
        assert result["truncated"] is True

    def test_why_not_visible_explains_invisible_prim(self, tmp_path):
        pxr = pytest.importorskip("pxr")
        Usd, Sdf = pxr.Usd, pxr.Sdf
        stage_file = tmp_path / "hidden.usda"
        stage = Usd.Stage.CreateNew(str(stage_file))
        prim = stage.DefinePrim("/World/Hidden", "Xform")
        prim.CreateAttribute("visibility", Sdf.ValueTypeNames.Token).Set("invisible")
        stage.GetRootLayer().Save()

        result = why_not_visible(str(stage_file), "/World/Hidden")

        assert result["visible"] is False
        assert any("invisible" in reason for reason in result["reasons"])
        assert result["details"]["visibility"] == "invisible"

    def test_why_not_visible_reports_visible_prim(self, tmp_path):
        root, _base, _override = _make_layered_stage(tmp_path)
        result = why_not_visible(root, "/World/Hero")
        assert result["visible"] is True
        assert result["reasons"] == []

    def _make_purpose_stage(self, tmp_path):
        """Build a hierarchy: a default-purpose root, a guide parent and a
        child that inherits guide because it authors no purpose of its own."""
        pxr = pytest.importorskip("pxr")
        Usd, UsdGeom = pxr.Usd, pxr.UsdGeom
        stage_file = tmp_path / "purposes.usda"
        stage = Usd.Stage.CreateNew(str(stage_file))
        stage.DefinePrim("/World/Root", "Xform")
        guide = stage.DefinePrim("/World/Root/Guide", "Xform")
        UsdGeom.Imageable(guide).CreatePurposeAttr().Set("guide")
        stage.DefinePrim("/World/Root/Guide/Child", "Xform")
        stage.GetRootLayer().Save()
        return str(stage_file)

    def test_explain_prim_reports_inherited_purpose(self, tmp_path):
        stage_file = self._make_purpose_stage(tmp_path)
        result = explain_prim(stage_file, "/World/Root/Guide/Child")
        assert result["purpose"] == "guide"

    def test_why_not_visible_honours_inherited_purpose(self, tmp_path):
        stage_file = self._make_purpose_stage(tmp_path)
        result = why_not_visible(stage_file, "/World/Root/Guide/Child")
        assert result["details"]["purpose"] == "guide"
        assert result["visible"] is False
        assert any("guide" in reason for reason in result["reasons"])

    @pytest.mark.parametrize("bad", [0, -1, True, "8"])
    def test_explain_attribute_rejects_invalid_max_opinions(self, tmp_path, bad):
        root, _base, _override = _make_layered_stage(tmp_path)
        with pytest.raises(OpenUsdError, match="max_opinions"):
            explain_attribute(root, "/World/Hero", "fbx:speed", max_opinions=bad)


def _load_script(name: str):
    scripts = Path(__file__).parents[1] / "src" / "dcc_mcp_openusd" / "skills" / "openusd-composition" / "scripts"
    path = scripts / (name + ".py")
    spec = importlib.util.spec_from_file_location("provenance_test_tool", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class TestDiagnosticScriptEnvelopes:
    """The agent-facing tool entry points must return clear success/error envelopes."""

    @pytest.mark.parametrize(
        "name,extra",
        [
            ("explain_attribute", {"attribute_name": "fbx:speed"}),
            ("explain_prim", {}),
            ("why_not_visible", {}),
        ],
    )
    def test_missing_stage_is_a_stable_error(self, tmp_path, name, extra, force_no_pxr):
        tool = _load_script(name)
        result = tool.main(stage_file=str(tmp_path / "absent.usda"), prim_path="/World/Hero", **extra)
        assert result["success"] is False
        assert result["error"] == name + "_failed"

    @pytest.mark.skipif(not _HAS_PXR, reason="pxr not available")
    def test_explain_attribute_script_reports_winner(self, tmp_path):
        root, _base, override = _make_layered_stage(tmp_path)
        tool = _load_script("explain_attribute")
        result = tool.main(stage_file=root, prim_path="/World/Hero", attribute_name="fbx:speed")
        assert result["success"] is True
        assert result["context"]["resolved_value"] == 3.0
        assert os.path.basename(result["context"]["winning_opinion"]["layer"]) == os.path.basename(override)
