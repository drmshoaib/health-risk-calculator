"""Plain-English interpretation helpers."""

from __future__ import annotations

from health_risk.config import RISK_CATEGORIES
from health_risk.models import FactorContribution


def get_risk_category(score: float) -> dict[str, float | str]:
    """Return the configured category dictionary for a 0-100 score."""

    bounded_score = max(0.0, min(100.0, score))
    for category in RISK_CATEGORIES:
        if category["min"] <= bounded_score <= category["max"]:
            return category
    return RISK_CATEGORIES[-1]


def build_interpretation(
    category: str,
    top_drivers: tuple[FactorContribution, ...],
    protective_factors: tuple[FactorContribution, ...],
) -> str:
    """Build a safe, non-diagnostic interpretation for the result."""

    drivers = ", ".join(driver.factor.lower() for driver in top_drivers[:3])
    protective = ", ".join(factor.factor.lower() for factor in protective_factors[:2])

    if category == "Low":
        text = (
            "The model-estimated score sits in the low band. This does not mean "
            "no risk; it means fewer risk-factor points were present in this "
            "demonstration profile."
        )
    elif category == "Moderate":
        text = (
            "The model-estimated score sits in the moderate band. The result is "
            "best read as a prompt to review the main risk-factor domains, not "
            "as a clinical diagnosis."
        )
    elif category == "Elevated":
        text = (
            "The model-estimated score sits in the elevated band. Several "
            "risk-factor points are present, so the output may be useful as a "
            "structured conversation aid with a qualified clinician."
        )
    else:
        text = (
            "The model-estimated score sits in the high band. Discuss these "
            "results and any health concerns with a qualified clinician; this "
            "prototype cannot determine an individual's diagnosis or treatment."
        )

    if drivers:
        text += f" The largest model drivers in this run were {drivers}."
    if protective:
        text += f" Protective or lower-risk factors included {protective}."
    return text

