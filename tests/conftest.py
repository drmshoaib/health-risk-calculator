from __future__ import annotations

import pytest

from health_risk.models import HealthProfile


@pytest.fixture
def valid_profile() -> HealthProfile:
    """The worked example from the SCORE2 paper, for a man in a low-risk region."""

    return HealthProfile(
        age=50,
        sex="Male",
        smoker=True,
        systolic_bp=140.0,
        total_cholesterol=6.3,
        hdl_cholesterol=1.4,
        region="Low",
    )
