"""Typed data models for health-risk profiles and results."""

from __future__ import annotations

from dataclasses import dataclass

from health_risk.config import MODEL_NAME, MODEL_VERSION, UNCERTAINTY_NOTE


@dataclass(frozen=True)
class HealthProfile:
    """Input profile used by the demonstration model."""

    age: int
    sex: str
    ethnicity: str
    height_cm: float
    weight_kg: float
    smoking_status: str
    physical_activity: str
    alcohol_use: str
    diet_quality: str
    diabetes_status: str
    systolic_bp: int
    cholesterol_ratio: float
    family_history: bool
    existing_cvd: bool = False

    @property
    def bmi(self) -> float:
        """Body mass index in kg/m2."""

        height_m = self.height_cm / 100.0
        return self.weight_kg / (height_m**2)


@dataclass(frozen=True)
class FactorContribution:
    """Contribution from one model factor."""

    factor: str
    points: float
    modifiable: bool
    explanation: str

    @property
    def direction(self) -> str:
        """Classify the contribution direction for display."""

        if self.points < 0:
            return "protective"
        if self.points > 0:
            return "risk"
        return "neutral"


@dataclass(frozen=True)
class RiskAssessmentResult:
    """Structured output returned by the risk engine."""

    raw_score: float
    normalised_score: float
    category: str
    category_description: str
    factor_contributions: tuple[FactorContribution, ...]
    top_drivers: tuple[FactorContribution, ...]
    modifiable_drivers: tuple[FactorContribution, ...]
    protective_factors: tuple[FactorContribution, ...]
    interpretation: str
    warnings: tuple[str, ...]
    model_version: str = MODEL_VERSION
    model_name: str = MODEL_NAME
    confidence_note: str = UNCERTAINTY_NOTE


@dataclass(frozen=True)
class ScenarioComparison:
    """Baseline and scenario results for model-estimated comparison."""

    baseline_profile: HealthProfile
    scenario_profile: HealthProfile
    baseline_result: RiskAssessmentResult
    scenario_result: RiskAssessmentResult
    label: str = "Improved scenario"

    @property
    def delta_score(self) -> float:
        """Scenario score minus baseline score."""

        return self.scenario_result.normalised_score - self.baseline_result.normalised_score

