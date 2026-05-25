"""Transparent deterministic risk-factor scoring engine."""

from __future__ import annotations

from health_risk.config import (
    ALCOHOL_POINTS,
    DIABETES_POINTS,
    DIET_POINTS,
    ETHNICITY_POINTS,
    FAMILY_HISTORY_POINTS,
    PHYSICAL_ACTIVITY_POINTS,
    SEX_POINTS,
    SMOKING_POINTS,
)
from health_risk.interpretation import build_interpretation, get_risk_category
from health_risk.models import FactorContribution, HealthProfile, RiskAssessmentResult
from health_risk.validation import assert_valid_profile, calculate_bmi


def score_profile(profile: HealthProfile) -> RiskAssessmentResult:
    """Score a health profile using transparent heuristic weights.

    The score is a demonstration-only point score, not a calibrated probability.
    Positive points increase the demonstration risk score. Negative points
    represent protective or lower-risk factors in the model.
    """

    assert_valid_profile(profile)
    bmi = calculate_bmi(profile.height_cm, profile.weight_kg)

    contributions = [
        _contribution(
            "Age",
            _age_points(profile.age),
            False,
            "Age is a non-modifiable background risk factor in many population models.",
        ),
        _contribution(
            "Sex",
            SEX_POINTS[profile.sex],
            False,
            "Sex is included as a broad demographic model input, not as a diagnosis.",
        ),
        _contribution(
            "Ethnicity/background",
            ETHNICITY_POINTS[profile.ethnicity],
            False,
            "This optional domain acts as a simplified demographic proxy and is not personalised.",
        ),
        _contribution(
            "BMI",
            _bmi_points(bmi),
            True,
            "BMI is a simplified body-size measure derived from height and weight.",
        ),
        _contribution(
            "Smoking",
            SMOKING_POINTS[profile.smoking_status],
            True,
            "Smoking status is a modifiable lifestyle-related risk-factor domain.",
        ),
        _contribution(
            "Physical activity",
            PHYSICAL_ACTIVITY_POINTS[profile.physical_activity],
            True,
            "Activity level is included because it is associated with cardiometabolic health.",
        ),
        _contribution(
            "Alcohol use",
            ALCOHOL_POINTS[profile.alcohol_use],
            True,
            "Alcohol use is represented only as a broad behavioural domain.",
        ),
        _contribution(
            "Diet quality",
            DIET_POINTS[profile.diet_quality],
            True,
            "Diet quality is represented as a broad pattern, not a nutritional assessment.",
        ),
        _contribution(
            "Diabetes status",
            DIABETES_POINTS[profile.diabetes_status],
            True,
            "Diabetes status is associated with cardiometabolic risk and should be clinically interpreted.",
        ),
        _contribution(
            "Systolic blood pressure",
            _systolic_bp_points(profile.systolic_bp),
            True,
            "Systolic blood pressure is included as a continuous clinical risk-factor domain.",
        ),
        _contribution(
            "Cholesterol/HDL ratio",
            _cholesterol_ratio_points(profile.cholesterol_ratio),
            True,
            "The cholesterol/HDL ratio is a simplified lipid marker used in many risk discussions.",
        ),
        _contribution(
            "Family history",
            FAMILY_HISTORY_POINTS if profile.family_history else 0.0,
            False,
            "Family history is a non-modifiable background risk-factor domain.",
        ),
    ]

    raw_score = sum(item.points for item in contributions)
    normalised_score = max(0.0, min(100.0, raw_score))
    category = get_risk_category(normalised_score)

    positive = tuple(
        sorted(
            (item for item in contributions if item.points > 0),
            key=lambda item: item.points,
            reverse=True,
        )
    )
    modifiable = tuple(item for item in positive if item.modifiable)
    protective = tuple(sorted((item for item in contributions if item.points < 0), key=lambda item: item.points))

    warnings: list[str] = []
    if profile.existing_cvd:
        warnings.append(
            "Existing cardiovascular disease was selected. Primary-prevention risk scores "
            "are not designed to replace individual clinical review for established disease."
        )

    interpretation = build_interpretation(category["name"], positive, protective)

    return RiskAssessmentResult(
        raw_score=round(raw_score, 2),
        normalised_score=round(normalised_score, 2),
        category=str(category["name"]),
        category_description=str(category["description"]),
        factor_contributions=tuple(contributions),
        top_drivers=positive[:5],
        modifiable_drivers=modifiable[:5],
        protective_factors=protective,
        interpretation=interpretation,
        warnings=tuple(warnings),
    )


def _contribution(
    factor: str,
    points: float,
    modifiable: bool,
    explanation: str,
) -> FactorContribution:
    return FactorContribution(
        factor=factor,
        points=round(points, 2),
        modifiable=modifiable,
        explanation=explanation,
    )


def _age_points(age: int) -> float:
    return min(max(age - 30, 0) * 0.45, 25.0)


def _bmi_points(bmi: float) -> float:
    if bmi < 18.5:
        return min((18.5 - bmi) * 0.8, 5.0)
    if bmi < 25:
        return 0.0
    if bmi < 30:
        return (bmi - 25) * 1.4
    return min(7.0 + (bmi - 30) * 1.2, 18.0)


def _systolic_bp_points(systolic_bp: int) -> float:
    if systolic_bp < 110:
        return -1.0
    if systolic_bp < 120:
        return 0.0
    if systolic_bp < 130:
        return 2.0
    if systolic_bp < 140:
        return 5.0
    if systolic_bp < 160:
        return 10.0
    return min(16.0 + (systolic_bp - 160) * 0.1, 22.0)


def _cholesterol_ratio_points(cholesterol_ratio: float) -> float:
    if cholesterol_ratio < 3.0:
        return -2.0
    if cholesterol_ratio <= 4.0:
        return 0.0
    if cholesterol_ratio <= 5.5:
        return (cholesterol_ratio - 4.0) * 3.0
    if cholesterol_ratio <= 7.0:
        return 4.5 + (cholesterol_ratio - 5.5) * 3.5
    return min(10.0 + (cholesterol_ratio - 7.0) * 1.3, 14.0)

