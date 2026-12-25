"""Risk categories and plain-English wording."""

from __future__ import annotations

from typing import Sequence

from health_risk.config import RISK_CATEGORIES, RISK_THRESHOLDS
from health_risk.models import FactorContribution


def get_risk_category(age: int, risk_percent: float) -> dict[str, float | str]:
    """Return the ESC 2021 risk category for an age and a 10-year risk.

    The returned dictionary holds the category's name, colour and description
    together with the two thresholds, ``high`` and ``very_high``, that apply
    at this age.
    """

    high, very_high = thresholds_for_age(age)
    if risk_percent < high:
        category = RISK_CATEGORIES[0]
    elif risk_percent < very_high:
        category = RISK_CATEGORIES[1]
    else:
        category = RISK_CATEGORIES[2]
    return {**category, "high": high, "very_high": very_high}


def thresholds_for_age(age: int) -> tuple[float, float]:
    """Return the (high, very high) thresholds in per cent for an age."""

    for lowest, highest, high, very_high in RISK_THRESHOLDS:
        if lowest <= age <= highest:
            return high, very_high
    raise ValueError(f"No SCORE2 risk thresholds are defined for age {age}.")


def natural_frequency(risk_percent: float) -> str:
    """Express a risk as a count out of 100 people."""

    if risk_percent < 0.5:
        return "Fewer than 1 in 100"
    count = round(risk_percent)
    return f"About {count} in 100"


def build_interpretation(
    age: int,
    risk_percent: float,
    reference_risk_percent: float,
    category: str,
    contributions: Sequence[FactorContribution],
) -> str:
    """Summarise a result in plain English."""

    high, very_high = thresholds_for_age(age)
    text = (
        f"{natural_frequency(risk_percent)} people with these measurements would be "
        "expected to have a heart attack or stroke in the next 10 years. "
    )

    if category == "Low to moderate":
        text += (
            f"At this age the ESC guideline treats a risk below {high:g}% as low to moderate."
        )
    elif category == "High":
        text += (
            f"At this age the ESC guideline treats a risk from {high:g}% to under "
            f"{very_high:g}% as high."
        )
    else:
        text += (
            f"At this age the ESC guideline treats a risk of {very_high:g}% or more as very high."
        )

    text += (
        f" A person of the same age and sex at the reference levels has an "
        f"estimate of {reference_risk_percent:.1f}%."
    )

    raising = sorted(
        (item for item in contributions if item.direction == "raises"),
        key=lambda item: item.log_hazard,
        reverse=True,
    )
    if raising:
        text += f" The largest contribution above that comes from {_in_sentence(raising[0].factor)}."
    return text


def _in_sentence(factor: str) -> str:
    """Lower-case a factor name for use mid-sentence, keeping acronyms."""

    return factor if factor.startswith("HDL") else factor[0].lower() + factor[1:]
