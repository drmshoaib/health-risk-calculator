from __future__ import annotations

from dataclasses import replace

from health_risk.risk_engine import score_profile


def test_high_risk_interpretation_uses_clinician_discussion_wording(valid_profile) -> None:
    high_profile = replace(
        valid_profile,
        age=78,
        sex="Male",
        ethnicity="South Asian",
        weight_kg=120.0,
        smoking_status="Current (10+/day)",
        physical_activity="Very low",
        diabetes_status="Type 2 diabetes",
        systolic_bp=178,
        cholesterol_ratio=7.8,
        family_history=True,
    )

    result = score_profile(high_profile)

    assert result.category == "High"
    assert "qualified clinician" in result.interpretation.lower()


def test_low_risk_interpretation_does_not_overstate_safety(valid_profile) -> None:
    low_profile = replace(
        valid_profile,
        age=32,
        weight_kg=65.0,
        physical_activity="High",
        diet_quality="Balanced",
        systolic_bp=112,
        cholesterol_ratio=2.8,
    )

    result = score_profile(low_profile)

    assert result.category == "Low"
    assert "does not mean no risk" in result.interpretation.lower()

