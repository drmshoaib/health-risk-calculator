"""Health Risk Calculator package.

This package contains the deterministic demonstration model used by the
Streamlit app. It is not a clinical risk engine and is not intended for
diagnosis, treatment, or medical-device use.
"""

from health_risk.config import MODEL_NAME, MODEL_VERSION
from health_risk.models import FactorContribution, HealthProfile, RiskAssessmentResult
from health_risk.risk_engine import score_profile
from health_risk.validation import calculate_bmi, validate_profile

__all__ = [
    "FactorContribution",
    "HealthProfile",
    "MODEL_NAME",
    "MODEL_VERSION",
    "RiskAssessmentResult",
    "calculate_bmi",
    "score_profile",
    "validate_profile",
]
