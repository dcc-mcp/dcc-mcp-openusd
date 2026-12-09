"""Report why a prim is hidden by composition, visibility or purpose."""

from __future__ import annotations

from dcc_mcp_core.skill import run_main, skill_entry, skill_error, skill_success

from dcc_mcp_openusd.runtime import OpenUsdError, why_not_visible


@skill_entry
def main(**kwargs) -> dict:
    try:
        context = why_not_visible(**kwargs)
    except OpenUsdError as exc:
        return skill_error(
            str(exc),
            "why_not_visible_failed",
            prompt="Check the stage file and prim path, and that the pxr runtime is installed.",
        )
    if context["visible"]:
        message = "Prim {} is visible".format(context["prim_path"])
        prompt = "No visibility or purpose opinion hides this prim."
    else:
        message = "Prim {} is not visible: {}".format(context["prim_path"], "; ".join(context["reasons"]))
        prompt = "Use explain_prim to inspect the arcs and selections that contribute to this result."
    return skill_success(message, prompt=prompt, **context)


if __name__ == "__main__":
    run_main(main)
