from __future__ import annotations

import pytest

from health_risk.models import HealthProfile


@pytest.fixture
def valid_profile() -> HealthProfile:
    return HealthProfile(
        age=50,
        sex="Female",
        ethnicity="White / European",
        height_cm=170.0,
        weight_kg=76.0,
        smoking_status="Never",
        physical_activity="Moderate",
        alcohol_use="None or within low-risk guidance",
        diet_quality="Mixed",
        diabetes_status="No",
        systolic_bp=124,
        cholesterol_ratio=4.2,
        family_history=False,
        existing_cvd=False,
    )
