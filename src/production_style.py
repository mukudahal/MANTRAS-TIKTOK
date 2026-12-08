"""Global fail-closed transition to cinematic 3D v2.

The historical renderer and direct platform publisher are not acceptable
fallbacks. No environment flag can bypass this transition. Replace the
hold with a tested evidence-based production adapter before release.
"""


class RetiredProductionPath(RuntimeError):
    pass


def reject_legacy(route: str) -> None:
    raise RetiredProductionPath(
        f"{route} is retired for all devotional posts. "
        "Cinematic 3D v2, approved owner voice, no subtitles/footer, "
        "source verification and Buffer-only delivery are mandatory."
    )
