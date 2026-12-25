from __future__ import annotations

from dataclasses import replace

import pytest

from health_risk.interpretation import get_risk_category, natural_frequency, thresholds_for_age
from health_risk.risk_engine import score_profile


@pytest.mark.parametrize(
    ("age", "risk", "expected"),
    [
        (45, 2.4, "Low to moderate"),
        (45, 2.5, "High"),
        (45, 7.4, "High"),
        (45, 7.5, "Very high"),
        (50, 4.9, "Low to moderate"),
        (50, 5.0, "High"),
        (69, 9.9, "High"),
        (69, 10.0, "Very high"),
    ],
)
def test_esc_categories_use_age_specific_thresholds(age: int, risk: float, expected: str) -> None:
    assert get_risk_category(age, risk)["name"] == expected


def test_thresholds_change_at_fifty() -> None:
    assert thresholds_for_age(49) == (2.5, 7.5)
    assert thresholds_for_age(50) == (5.0, 10.0)


def test_thresholds_are_undefined_outside_the_model_range() -> None:
    with pytest.raises(ValueError):
        thresholds_for_age(70)


def test_natural_frequency_wording() -> None:
    assert natural_frequency(0.3) == "Fewer than 1 in 100"
    assert natural_frequency(6.3) == "About 6 in 100"


def test_interpretation_states_the_frequency_band_and_driver(valid_profile) -> None:
    text = score_profile(valid_profile).interpretation

    assert "About 6 in 100" in text
    assert "as high" in text
    assert "smoking" in text


def test_interpretation_names_no_driver_at_reference_levels(valid_profile) -> None:
    profile = replace(
        valid_profile, smoker=False, systolic_bp=120.0, total_cholesterol=4.0, hdl_cholesterol=1.3
    )

    assert "largest contribution" not in score_profile(profile).interpretation
