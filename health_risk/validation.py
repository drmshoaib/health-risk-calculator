"""Input validation and applicability checks for SCORE2 profiles."""

from __future__ import annotations

import math

from health_risk.config import (
    AGE_RANGE,
    CHOLESTEROL_MGDL_PER_MMOL,
    HDL_CHOLESTEROL_RANGE,
    SYSTOLIC_BP_RANGE,
    TOTAL_CHOLESTEROL_RANGE,
    VALID_REGIONS,
    VALID_SEX,
)
from health_risk.models import HealthProfile


def mgdl_to_mmol(value_mgdl: float) -> float:
    """Convert a cholesterol value from mg/dL to mmol/L."""

    return value_mgdl / CHOLESTEROL_MGDL_PER_MMOL


def mmol_to_mgdl(value_mmol: float) -> float:
    """Convert a cholesterol value from mmol/L to mg/dL."""

    return value_mmol * CHOLESTEROL_MGDL_PER_MMOL


def validate_profile(profile: HealthProfile) -> list[str]:
    """Return messages for inputs outside the range the app accepts.

    An empty list means every input is within range.
    """

    issues: list[str] = []

    if not _in_range(profile.age, AGE_RANGE):
        issues.append(f"Age must be between {AGE_RANGE[0]} and {AGE_RANGE[1]} years.")
    if profile.sex not in VALID_SEX:
        issues.append("Sex must be Female or Male; SCORE2 has one equation for each.")
    if profile.region not in VALID_REGIONS:
        issues.append("Region must be one of: " + ", ".join(VALID_REGIONS) + ".")
    if not _in_range(profile.systolic_bp, SYSTOLIC_BP_RANGE):
        issues.append(
            "Systolic blood pressure must be between "
            f"{SYSTOLIC_BP_RANGE[0]:.0f} and {SYSTOLIC_BP_RANGE[1]:.0f} mmHg."
        )
    if not _in_range(profile.total_cholesterol, TOTAL_CHOLESTEROL_RANGE):
        issues.append(
            "Total cholesterol must be between "
            f"{TOTAL_CHOLESTEROL_RANGE[0]:.1f} and {TOTAL_CHOLESTEROL_RANGE[1]:.1f} mmol/L."
        )
    if not _in_range(profile.hdl_cholesterol, HDL_CHOLESTEROL_RANGE):
        issues.append(
            "HDL cholesterol must be between "
            f"{HDL_CHOLESTEROL_RANGE[0]:.1f} and {HDL_CHOLESTEROL_RANGE[1]:.1f} mmol/L."
        )
    if not issues and profile.hdl_cholesterol >= profile.total_cholesterol:
        issues.append("HDL cholesterol must be lower than total cholesterol.")

    return issues


def applicability_issues(profile: HealthProfile) -> list[str]:
    """Return reasons why SCORE2 does not apply to this profile."""

    issues: list[str] = []
    if profile.existing_cvd:
        issues.append(
            "SCORE2 estimates the risk of a first cardiovascular event. It does "
            "not apply to people who already have cardiovascular disease."
        )
    if profile.diabetes:
        issues.append(
            "SCORE2 was not designed for people with diabetes. A separate "
            "model, SCORE2-Diabetes, covers type 2 diabetes."
        )
    return issues


def assert_valid_profile(profile: HealthProfile) -> None:
    """Raise ValueError if a profile is out of range or outside the model's scope."""

    issues = validate_profile(profile) + applicability_issues(profile)
    if issues:
        raise ValueError(" ".join(issues))


def _in_range(value: float, bounds: tuple[float, float]) -> bool:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return False
    return math.isfinite(number) and bounds[0] <= number <= bounds[1]
