from __future__ import annotations

from dataclasses import replace

import pytest

from health_risk.validation import (
    applicability_issues,
    mgdl_to_mmol,
    mmol_to_mgdl,
    validate_profile,
)


def test_worked_example_is_valid(valid_profile) -> None:
    assert validate_profile(valid_profile) == []
    assert applicability_issues(valid_profile) == []


@pytest.mark.parametrize(
    ("change", "fragment"),
    [
        ({"age": 39}, "Age must be"),
        ({"age": 70}, "Age must be"),
        ({"sex": "Other"}, "Sex must be"),
        ({"region": "Unknown"}, "Region must be"),
        ({"systolic_bp": 60.0}, "Systolic blood pressure"),
        ({"total_cholesterol": 20.0}, "Total cholesterol"),
        ({"hdl_cholesterol": 0.1}, "HDL cholesterol must be between"),
        ({"systolic_bp": float("nan")}, "Systolic blood pressure"),
    ],
)
def test_out_of_range_inputs_are_reported(valid_profile, change, fragment) -> None:
    issues = validate_profile(replace(valid_profile, **change))

    assert any(fragment in issue for issue in issues)


def test_hdl_must_be_below_total_cholesterol(valid_profile) -> None:
    issues = validate_profile(replace(valid_profile, total_cholesterol=2.5, hdl_cholesterol=2.6))

    assert issues == ["HDL cholesterol must be lower than total cholesterol."]


def test_diabetes_and_existing_cvd_are_outside_the_model(valid_profile) -> None:
    assert len(applicability_issues(replace(valid_profile, diabetes=True))) == 1
    assert len(applicability_issues(replace(valid_profile, existing_cvd=True))) == 1
    assert len(applicability_issues(replace(valid_profile, diabetes=True, existing_cvd=True))) == 2


def test_cholesterol_unit_conversion_round_trips() -> None:
    assert mgdl_to_mmol(193.35) == pytest.approx(5.0)
    assert mmol_to_mgdl(mgdl_to_mmol(240.0)) == pytest.approx(240.0)
