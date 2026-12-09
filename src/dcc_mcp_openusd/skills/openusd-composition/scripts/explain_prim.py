"""Explain how composition arcs, variants and visibility build a prim."""

from __future__ import annotations

from dcc_mcp_core.skill import run_main, skill_entry, skill_error, skill_success, skill_warning

from dcc_mcp_openusd.runtime import OpenUsdError, explain_prim


@skill_entry
def main(**kwargs) -> dict:
    try:
        context = explain_prim(**kwargs)
    except OpenUsdError as exc:
        return skill_error(
            str(exc),
            "explain_prim_failed",
            prompt="Check the stage file and prim path, and that the pxr runtime is installed.",
        )
    message = "Prim {} composes {} arc(s)".format(context["prim_path"], context["arc_count"])
    if context["truncated"]:
        return skill_warning(
            message,
            warning="Composition arc list truncated at the requested limit.",
            prompt="Raise max_opinions to inspect more arcs.",
            **context,
        )
    return skill_success(message, **context)


if __name__ == "__main__":
    run_main(main)
