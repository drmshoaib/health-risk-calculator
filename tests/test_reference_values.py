"""Reference values from the SCORE2 paper.

Supplementary methods Table 4 of the SCORE2 paper (Eur Heart J 2021;42:2439)
works through a 50-year-old current smoker without diabetes, with systolic
blood pressure 140 mmHg, total cholesterol 6.3 mmol/L and HDL cholesterol
1.4 mmol/L, in each risk region. The expected risks below are those published
values, which the CRAN package RiskScorescvd also uses as its reference test.
"""

from __future__ import annotations

import pytest

from health_risk.config import CALIBRATION, COEFFICIENTS
from health_risk.models import HealthProfile
from health_risk.risk_engine import score_profile, uncalibrated_risk

PUBLISHED_RISKS = [
    ("Low", "Male", 6.3),
    ("Low", "Female", 4.3),
    ("Moderate", "Male", 8.1),
    ("Moderate", "Female", 5.2),
    ("High", "Male", 8.8),
    ("High", "Female", 7.1),
    ("Very high", "Male", 15.1),
    ("Very high", "Female", 14.1),
]


@pytest.mark.parametrize(("region", "sex", "expected"), PUBLISHED_RISKS)
def test_worked_example_matches_published_risk(region: str, sex: str, expected: float) -> None:
    profile = HealthProfile(
        age=50,
        sex=sex,
        smoker=True,
        systolic_bp=140.0,
        total_cholesterol=6.3,
        hdl_cholesterol=1.4,
        region=region,
    )

    assert round(score_profile(profile).risk_percent, 1) == expected


@pytest.mark.parametrize("sex", ["Male", "Female"])
def test_person_at_centring_values_has_baseline_risk(sex: str) -> None:
    """At age 60, SBP 120, cholesterol 6.0 and HDL 1.3 the linear predictor is zero."""

    profile = HealthProfile(
        age=60,
        sex=sex,
        smoker=False,
        systolic_bp=120.0,
        total_cholesterol=6.0,
        hdl_cholesterol=1.3,
    )

    assert uncalibrated_risk(profile) == pytest.approx(1.0 - COEFFICIENTS[sex].baseline_survival)


def test_published_parameters_are_unchanged() -> None:
    """Guard against accidental edits to the published values."""

    male, female = COEFFICIENTS["Male"], COEFFICIENTS["Female"]

    assert (male.age, male.smoking, male.sbp) == (0.3742, 0.6012, 0.2777)
    assert (male.total_cholesterol, male.hdl_cholesterol) == (0.1458, -0.2698)
    assert (male.smoking_age, male.sbp_age) == (-0.0755, -0.0255)
    assert (male.total_cholesterol_age, male.hdl_cholesterol_age) == (-0.0281, 0.0426)
    assert male.baseline_survival == 0.9605

    assert (female.age, female.smoking, female.sbp) == (0.4648, 0.7744, 0.3131)
    assert (female.total_cholesterol, female.hdl_cholesterol) == (0.1002, -0.2606)
    assert (female.smoking_age, female.sbp_age) == (-0.1088, -0.0277)
    assert (female.total_cholesterol_age, female.hdl_cholesterol_age) == (-0.0226, 0.0613)
    assert female.baseline_survival == 0.9776

    assert CALIBRATION == {
        "Low": {"Male": (-0.5699, 0.7476), "Female": (-0.7380, 0.7019)},
        "Moderate": {"Male": (-0.1565, 0.8009), "Female": (-0.3143, 0.7701)},
        "High": {"Male": (0.3207, 0.9360), "Female": (0.5710, 0.9369)},
        "Very high": {"Male": (0.5836, 0.8294), "Female": (0.9412, 0.8329)},
    }
