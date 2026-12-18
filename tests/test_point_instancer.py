"""Offline coverage for typed PointInstancer authoring.

The mock suite forces a fake ``pxr`` runtime so creation, array writes,
prototype binding and error branches are verified without a commercial DCC
host. A pxr-backed suite additionally round-trips the authored layer through
the native validator when usd-core is installed.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from dcc_mcp_openusd.runtime import (
    OpenUsdError,
    RuntimeInfo,
    create_point_instancer,
    detect_runtime,
)

_HAS_PXR = detect_runtime().has_pxr

_SKILL_SCRIPT = (
    Path(__file__).parents[1]
    / "src"
    / "dcc_mcp_openusd"
    / "skills"
    / "openusd-instancer"
    / "scripts"
    / "create_point_instancer.py"
)


# ---------------------------------------------------------------------------
# Mock pxr: records every authoring call, no native runtime required.
# ---------------------------------------------------------------------------


class _Attr:
    """A stand-in for a USD attribute that records the last value set."""

    def __init__(self):
        self.value = None

    def Set(self, value):
        self.value = value
        return True

    def Get(self):
        return self.value

    def Clear(self):
        self.value = None
        return True


class _Rel:
    """A stand-in for the ``prototypes`` relationship."""

    def __init__(self):
        self.targets = []

    def SetTargets(self, paths):
        self.targets = [str(path) for path in paths]
        return True


class _InstancerPrim:
    """Minimal ``Usd.Prim`` stand-in exposing authored attributes by name."""

    def __init__(self, instancer):
        self.instancer = instancer

    def GetAttribute(self, name):
        return self.instancer.attrs.setdefault(name, _Attr())


class _Instancer:
    def __init__(self):
        self.attrs = {}
        self.rel = _Rel()

    def GetPrim(self):
        return _InstancerPrim(self)

    def CreatePositionsAttr(self):
        return self.attrs.setdefault("positions", _Attr())

    def CreateProtoIndicesAttr(self):
        return self.attrs.setdefault("protoIndices", _Attr())

    def CreateOrientationsAttr(self):
        return self.attrs.setdefault("orientations", _Attr())

    def CreateScalesAttr(self):
        return self.attrs.setdefault("scales", _Attr())

    def CreateIdsAttr(self):
        return self.attrs.setdefault("ids", _Attr())

    def CreateInvisibleIdsAttr(self):
        return self.attrs.setdefault("invisibleIds", _Attr())

    def GetPrototypesRel(self):
        return self.rel


class _Prim:
    def __init__(self, path):
        self.path = path

    def GetPath(self):
        return self.path


class _Stage:
    def __init__(self, existing_paths):
        self.existing = set(existing_paths)
        self.instancer = _Instancer()
        self.defined = None
        self.saved = False

    def GetPrimAtPath(self, path):
        return _Prim(str(path)) if str(path) in self.existing else None

    def GetRootLayer(self):
        return self

    def Save(self):
        self.saved = True


class _DefineProxy:
    def Define(self, stage, path):
        stage.defined = path
        return stage.instancer


class _UsdGeomModule:
    @property
    def PointInstancer(self):  # noqa: A003
        return _DefineProxy()


class _Gf:
    class Vec3f:
        def __init__(self, *values):
            self.values = tuple(values)

    class Quath:
        def __init__(self, *values):
            self.values = tuple(values)


class _Vt:
    class Vec3fArray(list):
        pass

    class QuathArray(list):
        pass

    class IntArray(list):
        pass

    class Int64Array(list):
        pass


class _Sdf:
    class Path:
        def __init__(self, value):
            self.value = value

        def __str__(self):
            return self.value


@pytest.fixture
def mock_pxr(monkeypatch, tmp_path):
    """Install a fake pxr package and force runtime detection to report it."""
    import sys
    import types

    stage = _Stage({"/World/ProtoA", "/World/ProtoB"})

    pxr = types.ModuleType("pxr")
    usdgeom = _UsdGeomModule()
    pxr.UsdGeom = usdgeom
    pxr.Gf = _Gf
    pxr.Vt = _Vt
    pxr.Sdf = _Sdf
    usd = types.ModuleType("pxr.Usd")
    usd.Stage = types.SimpleNamespace(Open=lambda _path: stage)
    pxr.Usd = usd

    monkeypatch.setitem(sys.modules, "pxr", pxr)
    monkeypatch.setitem(sys.modules, "pxr.Usd", usd)
    monkeypatch.setitem(sys.modules, "pxr.UsdGeom", usdgeom)
    monkeypatch.setitem(sys.modules, "pxr.Gf", _Gf)
    monkeypatch.setitem(sys.modules, "pxr.Vt", _Vt)
    monkeypatch.setitem(sys.modules, "pxr.Sdf", _Sdf)
    monkeypatch.setattr("dcc_mcp_openusd.runtime._RUNTIME_INFO", RuntimeInfo(has_pxr=True))

    stage_file = tmp_path / "scene.usda"
    stage_file.write_text("#usda 1.0\n", encoding="utf-8")
    return stage_file, stage


def _base_args(stage_file):
    return {
        "stage_file": str(stage_file),
        "prim_path": "/World/Forest",
        "prototype_paths": ["/World/ProtoA", "/World/ProtoB"],
        "positions": [[0, 0, 0], [1, 2, 3], [4, 5, 6]],
        "proto_indices": [0, 1, 0],
    }


class TestMockedAuthoring:
    def test_creates_instancer_binds_prototypes_and_writes_arrays(self, mock_pxr):
        stage_file, stage = mock_pxr
        result = create_point_instancer(
            **_base_args(stage_file),
            orientations=[[1, 0, 0, 0], [1, 0, 0, 0], [1, 0, 0, 0]],
            scales=[[1, 1, 1], [2, 2, 2], [3, 3, 3]],
            ids=[10, 11, 12],
            invisible_ids=[11],
        )

        assert result["runtime"] == "pxr"
        assert result["instance_count"] == 3
        assert result["prototype_count"] == 2
        assert stage.defined == "/World/Forest"
        assert stage.saved is True
        assert stage.instancer.rel.targets == ["/World/ProtoA", "/World/ProtoB"]
        assert len(stage.instancer.CreatePositionsAttr().Get()) == 3
        assert list(stage.instancer.CreateProtoIndicesAttr().Get()) == [0, 1, 0]
        assert len(stage.instancer.CreateOrientationsAttr().Get()) == 3
        assert len(stage.instancer.CreateScalesAttr().Get()) == 3
        assert list(stage.instancer.CreateIdsAttr().Get()) == [10, 11, 12]
        assert list(stage.instancer.CreateInvisibleIdsAttr().Get()) == [11]

    def test_invisible_ids_match_ids_not_positions(self, mock_pxr):
        """With explicit ids, USD masks by id value; a positional index is rejected."""
        stage_file, _stage = mock_pxr
        args = _base_args(stage_file)
        args.update(ids=[10, 11, 12], invisible_ids=[11])
        create_point_instancer(**args)  # a real id is accepted and hides that instance

        args["invisible_ids"] = [1]  # position 1, not an id -> rejected
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**args)
        assert exc.value.code == "invisible_id_out_of_range"

    def test_invisible_ids_use_index_range_when_ids_omitted(self, mock_pxr):
        stage_file, stage = mock_pxr
        create_point_instancer(**_base_args(stage_file), invisible_ids=[2])
        assert list(stage.instancer.CreateInvisibleIdsAttr().Get()) == [2]

    def test_omitted_optional_arrays_are_cleared_on_existing_instancer(self, mock_pxr):
        """Redefining the prim without optional arrays must not leave stale data."""
        stage_file, stage = mock_pxr
        create_point_instancer(
            **_base_args(stage_file),
            orientations=[[1, 0, 0, 0]] * 3,
            scales=[[1, 1, 1]] * 3,
            ids=[10, 11, 12],
            invisible_ids=[11],
        )
        create_point_instancer(
            stage_file=str(stage_file),
            prim_path="/World/Forest",
            prototype_paths=["/World/ProtoA"],
            positions=[[0, 0, 0]],
            proto_indices=[0],
        )
        assert stage.instancer.CreateOrientationsAttr().Get() is None
        assert stage.instancer.CreateScalesAttr().Get() is None
        assert stage.instancer.CreateIdsAttr().Get() is None
        assert stage.instancer.CreateInvisibleIdsAttr().Get() is None

    def test_oversized_integer_is_structured_error(self, mock_pxr):
        """A huge JSON int overflows float() but must still return invalid_array."""
        stage_file, stage = mock_pxr
        args = _base_args(stage_file)
        args["positions"] = [[10**400, 0, 0]]
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**args)
        assert exc.value.code == "invalid_array"
        assert stage.defined is None

    @pytest.mark.parametrize(
        "overrides",
        [
            {"positions": [[1e100, 0, 0]]},  # beyond float32 range -> inf in Gf.Vec3f
            {"scales": [[1e100, 1, 1]] * 3},
            {"orientations": [[1e10, 0, 0, 0]] * 3},  # beyond half precision -> inf in Gf.Quath
        ],
    )
    def test_out_of_range_finite_values_rejected(self, mock_pxr, overrides):
        stage_file, stage = mock_pxr
        args = _base_args(stage_file)
        args.update(overrides)
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**args)
        assert exc.value.code == "invalid_array"
        assert stage.defined is None

    @pytest.mark.parametrize(
        "overrides, code",
        [
            ({"proto_indices": [0, 1]}, "length_mismatch"),
            ({"orientations": [[1, 0, 0, 0]]}, "length_mismatch"),
            ({"scales": [[1, 1, 1]]}, "length_mismatch"),
            ({"ids": [1, 2]}, "length_mismatch"),
            ({"proto_indices": [0, 9, 0]}, "proto_index_out_of_range"),
            ({"invisible_ids": [5]}, "invisible_id_out_of_range"),
            ({"positions": []}, "empty_instances"),
            ({"prototype_paths": []}, "empty_prototypes"),
        ],
    )
    def test_validation_errors_are_structured_and_write_nothing(self, mock_pxr, overrides, code):
        stage_file, stage = mock_pxr
        args = _base_args(stage_file)
        args.update(overrides)
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**args)
        assert exc.value.code == code
        assert stage.defined is None
        assert stage.saved is False

    def test_missing_prototype_is_rejected(self, mock_pxr):
        stage_file, stage = mock_pxr
        args = _base_args(stage_file)
        args["prototype_paths"] = ["/World/ProtoA", "/World/Missing"]
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**args)
        assert exc.value.code == "prototype_missing"
        assert stage.saved is False

    def test_requires_pxr_when_runtime_absent(self, mock_pxr, monkeypatch):
        stage_file, stage = mock_pxr
        monkeypatch.setattr("dcc_mcp_openusd.runtime._RUNTIME_INFO", RuntimeInfo(has_pxr=False))
        with pytest.raises(OpenUsdError) as exc:
            create_point_instancer(**_base_args(stage_file))
        assert exc.value.code == "requires_pxr"
        assert stage.saved is False

    def test_skill_entry_returns_structured_error_envelope(self, mock_pxr):
        stage_file, _stage = mock_pxr
        spec = importlib.util.spec_from_file_location("instancer_tool", str(_SKILL_SCRIPT))
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        result = module.main(
            stage_file=str(stage_file),
            prim_path="/World/Forest",
            prototype_paths=["/World/ProtoA"],
            positions=[[0, 0, 0]],
            proto_indices=[0, 1],
        )
        assert result["success"] is False
        assert result["error"] == "length_mismatch"


@pytest.mark.skipif(not _HAS_PXR, reason="pxr not available")
class TestNativeRoundTrip:
    def test_authored_instancer_passes_native_validation(self, tmp_path):
        from dcc_mcp_openusd.runtime import create_stage, validate_stage

        stage_file = tmp_path / "scene.usda"
        create_stage(str(stage_file))
        from pxr import Usd

        stage = Usd.Stage.Open(str(stage_file))
        stage.DefinePrim("/World/ProtoA", "Xform")
        stage.DefinePrim("/World/ProtoB", "Xform")
        stage.GetRootLayer().Save()

        result = create_point_instancer(
            str(stage_file),
            "/World/Forest",
            prototype_paths=["/World/ProtoA", "/World/ProtoB"],
            positions=[[0, 0, 0], [1, 0, 0]],
            proto_indices=[0, 1],
            orientations=[[1, 0, 0, 0], [1, 0, 0, 0]],
            scales=[[1, 1, 1], [2, 2, 2]],
            ids=[7, 8],
            invisible_ids=[8],
        )
        assert result["runtime"] == "pxr"

        validation = validate_stage(str(stage_file))
        assert validation["success"] is True
        assert not any(issue["code"] == "INVALID_POINT_INSTANCER" for issue in validation.get("issues", []))
