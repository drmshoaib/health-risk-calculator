"""SCORE2 10-year cardiovascular risk engine.

For a person with transformed age ``a = (age - 60) / 5`` and transformed risk
factors ``x_i``, the published model is

    lp      = b_age * a + sum_i (b_i + b_i_age * a) * x_i
    r_uncal = 1 - S0 ** exp(lp)
    r       = 1 - exp(-exp(scale1 + scale2 * ln(-ln(1 - r_uncal))))

with sex-specific coefficients ``b`` and baseline survival ``S0``, and
region- and sex-specific ``scale1`` and ``scale2``. Because
``ln(-ln(1 - r_uncal)) = ln(-ln S0) + lp``, the calibrated model is linear in
``lp`` on the complementary log-log scale:

    cloglog(r) = scale1 + scale2 * (ln(-ln S0) + lp).

Each factor's term ``scale2 * (b_i + b_i_age * a) * (x_i - x_i_ref)`` is
therefore an exact additive share of the difference between a profile and a
reference person of the same age, sex and region.
"""

from __future__ import annotations

import math
from dataclasses import replace
from typing import Iterable

from health_risk.config import (
    AGE_CENTRE,
    AGE_RANGE,
    AGE_SCALE,
    CALIBRATION,
    COEFFICIENTS,
    HDL_CHOLESTEROL_CENTRE,
    HDL_CHOLESTEROL_SCALE,
    REFERENCE_LEVELS,
    SBP_CENTRE,
    SBP_SCALE,
    TOTAL_CHOLESTEROL_CENTRE,
    TOTAL_CHOLESTEROL_SCALE,
)
from health_risk.interpretation import build_interpretation, get_risk_category
from health_risk.models import (
    FactorContribution,
    HealthProfile,
    RiskAssessmentResult,
    ScenarioComparison,
)
from health_risk.validation import assert_valid_profile

_FACTOR_EXPLANATIONS = {
    "Smoking": (
        "Current smoking raises the estimate. The model compares current "
        "smokers with everyone else, so former smokers count as non-smokers."
    ),
    "Systolic blood pressure": (
        "The upper blood-pressure reading. Each 20 mmHg above the reference "
        "raises the estimate, and more so at younger ages."
    ),
    "Total cholesterol": (
        "All cholesterol carried in the blood. Higher values raise the estimate."
    ),
    "HDL cholesterol": (
        "The fraction of cholesterol carried by high-density lipoprotein. "
        "Higher values lower the estimate."
    ),
}


def score_profile(profile: HealthProfile) -> RiskAssessmentResult:
    """Score a profile with SCORE2 and explain the result.

    Raises ValueError if an input is out of range or the model does not apply
    (existing cardiovascular disease or diabetes).
    """

    assert_valid_profile(profile)

    risk = ten_year_risk(profile) * 100.0
    reference_risk = ten_year_risk(reference_profile(profile)) * 100.0
    contributions = factor_contributions(profile)
    category = get_risk_category(profile.age, risk)

    return RiskAssessmentResult(
        risk_percent=risk,
        uncalibrated_risk_percent=uncalibrated_risk(profile) * 100.0,
        reference_risk_percent=reference_risk,
        linear_predictor=linear_predictor(profile),
        category=str(category["name"]),
        category_description=str(category["description"]),
        category_thresholds=(float(category["high"]), float(category["very_high"])),
        factor_contributions=contributions,
        interpretation=build_interpretation(
            profile.age, risk, reference_risk, str(category["name"]), contributions
        ),
    )


def linear_predictor(profile: HealthProfile) -> float:
    """Return the SCORE2 linear predictor (log subdistribution hazard ratio)."""

    coefficients = COEFFICIENTS[profile.sex]
    age = _transformed_age(profile.age)
    return coefficients.age * age + sum(
        slope * value for slope, value in _factor_terms(profile).values()
    )


def uncalibrated_risk(profile: HealthProfile) -> float:
    """Return the 10-year risk before regional recalibration, as a fraction."""

    survival = COEFFICIENTS[profile.sex].baseline_survival
    return 1.0 - survival ** math.exp(linear_predictor(profile))


def ten_year_risk(profile: HealthProfile) -> float:
    """Return the region-calibrated 10-year risk, as a fraction."""

    return -math.expm1(-math.exp(_calibrated_cloglog(profile)))


def reference_profile(profile: HealthProfile) -> HealthProfile:
    """Return a person of the same age, sex and region at reference levels."""

    return replace(
        profile,
        smoker=REFERENCE_LEVELS.smoker,
        systolic_bp=REFERENCE_LEVELS.systolic_bp,
        total_cholesterol=REFERENCE_LEVELS.total_cholesterol,
        hdl_cholesterol=REFERENCE_LEVELS.hdl_cholesterol,
    )


def factor_contributions(profile: HealthProfile) -> tuple[FactorContribution, ...]:
    """Decompose the estimate relative to the reference person.

    The ``log_hazard`` terms sum exactly to
    ``cloglog(risk) - cloglog(reference risk)``.
    """

    _, scale2 = CALIBRATION[profile.region][profile.sex]
    reference = reference_profile(profile)
    own_terms = _factor_terms(profile)
    reference_terms = _factor_terms(reference)
    risk = ten_year_risk(profile) * 100.0

    single_resets = {
        "Smoking": replace(profile, smoker=reference.smoker),
        "Systolic blood pressure": replace(profile, systolic_bp=reference.systolic_bp),
        "Total cholesterol": replace(profile, total_cholesterol=reference.total_cholesterol),
        "HDL cholesterol": replace(profile, hdl_cholesterol=reference.hdl_cholesterol),
    }
    labels = {
        "Smoking": (_smoking_label(profile.smoker), _smoking_label(reference.smoker)),
        "Systolic blood pressure": (
            f"{profile.systolic_bp:.0f} mmHg",
            f"{reference.systolic_bp:.0f} mmHg",
        ),
        "Total cholesterol": (
            f"{profile.total_cholesterol:.1f} mmol/L",
            f"{reference.total_cholesterol:.1f} mmol/L",
        ),
        "HDL cholesterol": (
            f"{profile.hdl_cholesterol:.1f} mmol/L",
            f"{reference.hdl_cholesterol:.1f} mmol/L",
        ),
    }

    contributions = []
    for factor, (slope, value) in own_terms.items():
        _, reference_value = reference_terms[factor]
        risk_if_reference = ten_year_risk(single_resets[factor]) * 100.0
        contributions.append(
            FactorContribution(
                factor=factor,
                value_label=labels[factor][0],
                reference_label=labels[factor][1],
                log_hazard=scale2 * slope * (value - reference_value),
                risk_if_reference=risk_if_reference,
                risk_difference=risk - risk_if_reference,
                explanation=_FACTOR_EXPLANATIONS[factor],
            )
        )
    return tuple(contributions)


def risk_by_age(
    profile: HealthProfile,
    ages: Iterable[int] | None = None,
) -> list[tuple[int, float]]:
    """Return (age, 10-year risk in per cent) with the other inputs held fixed."""

    if ages is None:
        ages = range(AGE_RANGE[0], AGE_RANGE[1] + 1)
    return [(age, ten_year_risk(replace(profile, age=age)) * 100.0) for age in ages]


def compare_scenario(
    profile: HealthProfile,
    scenario_profile: HealthProfile,
    label: str = "Scenario",
) -> ScenarioComparison:
    """Score a profile and a changed version of it."""

    return ScenarioComparison(
        baseline_profile=profile,
        scenario_profile=scenario_profile,
        baseline_result=score_profile(profile),
        scenario_result=score_profile(scenario_profile),
        label=label,
    )


def _transformed_age(age: float) -> float:
    return (age - AGE_CENTRE) / AGE_SCALE


def _factor_terms(profile: HealthProfile) -> dict[str, tuple[float, float]]:
    """Return {factor: (age-specific slope, transformed value)}."""

    coefficients = COEFFICIENTS[profile.sex]
    age = _transformed_age(profile.age)
    return {
        "Smoking": (
            coefficients.smoking + coefficients.smoking_age * age,
            1.0 if profile.smoker else 0.0,
        ),
        "Systolic blood pressure": (
            coefficients.sbp + coefficients.sbp_age * age,
            (profile.systolic_bp - SBP_CENTRE) / SBP_SCALE,
        ),
        "Total cholesterol": (
            coefficients.total_cholesterol + coefficients.total_cholesterol_age * age,
            (profile.total_cholesterol - TOTAL_CHOLESTEROL_CENTRE) / TOTAL_CHOLESTEROL_SCALE,
        ),
        "HDL cholesterol": (
            coefficients.hdl_cholesterol + coefficients.hdl_cholesterol_age * age,
            (profile.hdl_cholesterol - HDL_CHOLESTEROL_CENTRE) / HDL_CHOLESTEROL_SCALE,
        ),
    }


def _calibrated_cloglog(profile: HealthProfile) -> float:
    """Return cloglog of the calibrated risk: scale1 + scale2 * (ln(-ln S0) + lp)."""

    scale1, scale2 = CALIBRATION[profile.region][profile.sex]
    survival = COEFFICIENTS[profile.sex].baseline_survival
    return scale1 + scale2 * (math.log(-math.log(survival)) + linear_predictor(profile))


def _smoking_label(smoker: bool) -> str:
    return "Current smoker" if smoker else "Non-smoker"
