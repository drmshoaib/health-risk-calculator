from __future__ import annotations

import math
from dataclasses import replace

from health_risk.config import RISK_CATEGORY_NAMES
from health_risk.risk_engine import score_profile


def test_risk_score_output_is_structured(valid_profile) -> None:
    result = score_profile(valid_profile)

    assert math.isfinite(result.raw_score)
    assert 0 <= result.normalised_score <= 100
    assert result.category in RISK_CATEGORY_NAMES
    assert result.factor_contributions
    assert all(isinstance(item.points, float) for item in result.factor_contributions)


def test_smoker_score_is_not_lower_than_non_smoker(valid_profile) -> None:
    non_smoker = score_profile(replace(valid_profile, smoking_status="Never"))
    smoker = score_profile(replace(valid_profile, smoking_status="Current (10+/day)"))

    assert smoker.normalised_score >= non_smoker.normalised_score


def test_diabetes_score_is_not_lower_than_non_diabetic(valid_profile) -> None:
    no_diabetes = score_profile(replace(valid_profile, diabetes_status="No"))
    diabetes = score_profile(replace(valid_profile, diabetes_status="Type 2 diabetes"))

    assert diabetes.normalised_score >= no_diabetes.normalised_score


def test_higher_bmi_does_not_reduce_score(valid_profile) -> None:
    lower_bmi = score_profile(replace(valid_profile, weight_kg=70.0))
    higher_bmi = score_profile(replace(valid_profile, weight_kg=100.0))

    assert higher_bmi.normalised_score >= lower_bmi.normalised_score


def test_higher_systolic_bp_does_not_reduce_score(valid_profile) -> None:
    lower_bp = score_profile(replace(valid_profile, systolic_bp=118))
    higher_bp = score_profile(replace(valid_profile, systolic_bp=155))

    assert higher_bp.normalised_score >= lower_bp.normalised_score

