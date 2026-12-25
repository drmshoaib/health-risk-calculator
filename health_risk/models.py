"""Typed data models for SCORE2 profiles and results."""

from __future__ import annotations

import math
from dataclasses import dataclass

from health_risk.config import DEFAULT_REGION, MODEL_NAME, MODEL_VERSION


@dataclass(frozen=True)
class HealthProfile:
    """Inputs to SCORE2.

    Cholesterol values are in mmol/L and blood pressure in mmHg. ``diabetes``
    and ``existing_cvd`` are screening answers: SCORE2 does not apply when
    either is true.
    """

    age: int
    sex: str
    smoker: bool
    systolic_bp: float
    total_cholesterol: float
    hdl_cholesterol: float
    region: str = DEFAULT_REGION
    diabetes: bool = False
    existing_cvd: bool = False

    @property
    def non_hdl_cholesterol(self) -> float:
        """Total minus HDL cholesterol in mmol/L."""

        return self.total_cholesterol - self.hdl_cholesterol


@dataclass(frozen=True)
class FactorContribution:
    """How one risk factor moves the estimate away from the reference person.

    ``log_hazard`` is the factor's term on the model's linear scale after
    regional calibration. The terms of all factors add up exactly to the
    difference between the profile and the reference person on that scale.
    ``risk_if_reference`` is the 10-year risk, in per cent, with this factor
    alone set to its reference level.
    """

    factor: str
    value_label: str
    reference_label: str
    log_hazard: float
    risk_if_reference: float
    risk_difference: float
    explanation: str

    @property
    def hazard_multiplier(self) -> float:
        """Multiplier this factor applies to the cumulative hazard."""

        return math.exp(self.log_hazard)

    @property
    def direction(self) -> str:
        """Classify the contribution for display."""

        if self.log_hazard > 1e-9:
            return "raises"
        if self.log_hazard < -1e-9:
            return "lowers"
        return "neutral"


@dataclass(frozen=True)
class RiskAssessmentResult:
    """Output of the SCORE2 engine. Risks are in per cent."""

    risk_percent: float
    uncalibrated_risk_percent: float
    reference_risk_percent: float
    linear_predictor: float
    category: str
    category_description: str
    category_thresholds: tuple[float, float]
    factor_contributions: tuple[FactorContribution, ...]
    interpretation: str
    model_name: str = MODEL_NAME
    model_version: str = MODEL_VERSION

    @property
    def relative_risk(self) -> float:
        """Risk relative to a person of the same age and sex at reference levels."""

        return self.risk_percent / self.reference_risk_percent

    @property
    def top_drivers(self) -> tuple[FactorContribution, ...]:
        """Factors that raise the estimate, largest first."""

        raising = (item for item in self.factor_contributions if item.direction == "raises")
        return tuple(sorted(raising, key=lambda item: item.log_hazard, reverse=True))

    @property
    def protective_factors(self) -> tuple[FactorContribution, ...]:
        """Factors that lower the estimate, largest effect first."""

        lowering = (item for item in self.factor_contributions if item.direction == "lowers")
        return tuple(sorted(lowering, key=lambda item: item.log_hazard))


@dataclass(frozen=True)
class ScenarioComparison:
    """A profile and a changed version of it, both scored."""

    baseline_profile: HealthProfile
    scenario_profile: HealthProfile
    baseline_result: RiskAssessmentResult
    scenario_result: RiskAssessmentResult
    label: str = "Scenario"

    @property
    def delta_risk(self) -> float:
        """Scenario risk minus baseline risk, in percentage points."""

        return self.scenario_result.risk_percent - self.baseline_result.risk_percent
