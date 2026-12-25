"""Health Risk Calculator package.

An implementation of the SCORE2 10-year cardiovascular risk model (European
Society of Cardiology, 2021) with an exact decomposition of each estimate. It
is an educational tool and is not intended for diagnosis or treatment.
"""

from health_risk.config import MODEL_NAME, MODEL_VERSION
from health_risk.models import (
    FactorContribution,
    HealthProfile,
    RiskAssessmentResult,
    ScenarioComparison,
)
from health_risk.risk_engine import (
    compare_scenario,
    factor_contributions,
    reference_profile,
    risk_by_age,
    score_profile,
    ten_year_risk,
)
from health_risk.validation import applicability_issues, validate_profile

__all__ = [
    "FactorContribution",
    "HealthProfile",
    "MODEL_NAME",
    "MODEL_VERSION",
    "RiskAssessmentResult",
    "ScenarioComparison",
    "applicability_issues",
    "compare_scenario",
    "factor_contributions",
    "reference_profile",
    "risk_by_age",
    "score_profile",
    "ten_year_risk",
    "validate_profile",
]
