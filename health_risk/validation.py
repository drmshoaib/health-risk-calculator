"""Input validation helpers for health-risk profiles."""

from __future__ import annotations

import math

from health_risk.config import (
    AGE_RANGE,
    BMI_RANGE,
    CHOLESTEROL_RATIO_RANGE,
    HEIGHT_CM_RANGE,
    SYSTOLIC_BP_RANGE,
    VALID_ALCOHOL_USE,
    VALID_DIABETES_STATUS,
    VALID_DIET_QUALITY,
    VALID_ETHNICITY,
    VALID_PHYSICAL_ACTIVITY,
    VALID_SEX,
    VALID_SMOKING_STATUS,
    WEIGHT_KG_RANGE,
)
from health_risk.models import HealthProfile


def calculate_bmi(height_cm: float, weight_kg: float) -> float:
    """Calculate BMI from height in centimetres and weight in kilograms."""

    if height_cm <= 0:
        raise ValueError("Height must be greater than zero.")
    height_m = height_cm / 100.0
    return weight_kg / (height_m**2)


def validate_profile(profile: HealthProfile) -> list[str]:
    """Return validation messages for an input profile.

    An empty list means the profile is plausible for this demonstration model.
    """

    issues: list[str] = []

    if not _in_range(profile.age, AGE_RANGE):
        issues.append(f"Age must be between {AGE_RANGE[0]} and {AGE_RANGE[1]} years.")
    if profile.sex not in VALID_SEX:
        issues.append("Sex is not a supported category.")
    if profile.ethnicity not in VALID_ETHNICITY:
        issues.append("Ethnicity/background is not a supported category.")
    if not _in_range(profile.height_cm, HEIGHT_CM_RANGE):
        issues.append(
            f"Height must be between {HEIGHT_CM_RANGE[0]:.0f} and {HEIGHT_CM_RANGE[1]:.0f} cm."
        )
    if not _in_range(profile.weight_kg, WEIGHT_KG_RANGE):
        issues.append(
            f"Weight must be between {WEIGHT_KG_RANGE[0]:.0f} and {WEIGHT_KG_RANGE[1]:.0f} kg."
        )
    if profile.smoking_status not in VALID_SMOKING_STATUS:
        issues.append("Smoking status is not a supported category.")
    if profile.physical_activity not in VALID_PHYSICAL_ACTIVITY:
        issues.append("Physical activity is not a supported category.")
    if profile.alcohol_use not in VALID_ALCOHOL_USE:
        issues.append("Alcohol use is not a supported category.")
    if profile.diet_quality not in VALID_DIET_QUALITY:
        issues.append("Diet quality is not a supported category.")
    if profile.diabetes_status not in VALID_DIABETES_STATUS:
        issues.append("Diabetes status is not a supported category.")
    if not _in_range(profile.systolic_bp, SYSTOLIC_BP_RANGE):
        issues.append(
            "Systolic blood pressure must be between "
            f"{SYSTOLIC_BP_RANGE[0]} and {SYSTOLIC_BP_RANGE[1]} mmHg."
        )
    if not _in_range(profile.cholesterol_ratio, CHOLESTEROL_RATIO_RANGE):
        issues.append(
            "Cholesterol/HDL ratio must be between "
            f"{CHOLESTEROL_RATIO_RANGE[0]} and {CHOLESTEROL_RATIO_RANGE[1]}."
        )

    if not issues:
        bmi = calculate_bmi(profile.height_cm, profile.weight_kg)
        if not _in_range(bmi, BMI_RANGE):
            issues.append(
                f"Calculated BMI of {bmi:.1f} is outside the supported range "
                f"({BMI_RANGE[0]:.0f} to {BMI_RANGE[1]:.0f})."
            )

    return issues


def assert_valid_profile(profile: HealthProfile) -> None:
    """Raise ValueError if a profile is invalid."""

    issues = validate_profile(profile)
    if issues:
        raise ValueError(" ".join(issues))


def _in_range(value: float, bounds: tuple[float, float] | tuple[int, int]) -> bool:
    return math.isfinite(float(value)) and bounds[0] <= value <= bounds[1]

