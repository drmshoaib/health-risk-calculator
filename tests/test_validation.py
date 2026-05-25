from __future__ import annotations

from dataclasses import replace

from health_risk.risk_engine import score_profile
from health_risk.validation import calculate_bmi, validate_profile


def test_bmi_calculation_known_value() -> None:
    bmi = calculate_bmi(height_cm=170.0, weight_kg=72.25)

    assert round(bmi, 1) == 25.0


def test_plausible_input_passes(valid_profile) -> None:
    assert validate_profile(valid_profile) == []
    assert score_profile(valid_profile).normalised_score >= 0


def test_invalid_age_fails(valid_profile) -> None:
    issues = validate_profile(replace(valid_profile, age=10))

    assert any("Age must be" in issue for issue in issues)


def test_invalid_height_fails(valid_profile) -> None:
    issues = validate_profile(replace(valid_profile, height_cm=90.0))

    assert any("Height must be" in issue for issue in issues)


def test_invalid_weight_fails(valid_profile) -> None:
    issues = validate_profile(replace(valid_profile, weight_kg=20.0))

    assert any("Weight must be" in issue for issue in issues)


def test_invalid_categorical_value_fails(valid_profile) -> None:
    issues = validate_profile(replace(valid_profile, smoking_status="Sometimes"))

    assert any("Smoking status" in issue for issue in issues)

