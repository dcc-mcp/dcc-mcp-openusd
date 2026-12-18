"""Create a typed, validated UsdGeom.PointInstancer (pxr-required)."""

from __future__ import annotations

from dcc_mcp_core.skill import run_main, skill_entry, skill_error, skill_success

from dcc_mcp_openusd.runtime import OpenUsdError, create_point_instancer


@skill_entry
def main(**kwargs) -> dict:
    try:
        context = create_point_instancer(**kwargs)
    except OpenUsdError as exc:
        return skill_error(
            str(exc),
            exc.code,
            prompt=(
                "Check the stage file and prim path, that every prototype prim exists, "
                "and that all per-instance arrays have the same length. "
                "PointInstancer authoring requires the pxr runtime (usd-core)."
            ),
        )
    return skill_success("Point instancer created", **context)


if __name__ == "__main__":
    run_main(main)
