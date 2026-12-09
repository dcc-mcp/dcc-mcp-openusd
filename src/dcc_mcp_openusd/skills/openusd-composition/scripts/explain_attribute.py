"""Explain which layers contribute to an attribute's composed value."""

from __future__ import annotations

from dcc_mcp_core.skill import run_main, skill_entry, skill_error, skill_success, skill_warning

from dcc_mcp_openusd.runtime import OpenUsdError, explain_attribute


@skill_entry
def main(**kwargs) -> dict:
    try:
        context = explain_attribute(**kwargs)
    except OpenUsdError as exc:
        return skill_error(
            str(exc),
            "explain_attribute_failed",
            prompt="Check the stage file, prim path and attribute name, and that the pxr runtime is installed.",
        )
    message = "Attribute {}.{} has {} opinion(s)".format(
        context["prim_path"], context["attribute_name"], context["opinion_count"]
    )
    if context["truncated"]:
        return skill_warning(
            message,
            warning="Opinion list truncated at the requested limit.",
            prompt="Raise max_opinions to inspect more opinions.",
            **context,
        )
    winner = context.get("winning_opinion")
    prompt = (
        "The winning opinion comes from {}.".format(winner["layer"])
        if winner and winner.get("layer")
        else "No layer authors a value; the attribute resolves to its fallback."
    )
    return skill_success(message, prompt=prompt, **context)


if __name__ == "__main__":
    run_main(main)
