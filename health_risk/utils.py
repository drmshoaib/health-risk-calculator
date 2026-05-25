"""Utility helpers shared by the app and export modules."""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from health_risk.models import HealthProfile, RiskAssessmentResult


def utc_timestamp() -> str:
    """Return a compact UTC timestamp for reports and filenames."""

    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def profile_to_dict(profile: HealthProfile) -> dict[str, Any]:
    """Return a serialisable profile dictionary with calculated BMI."""

    data = asdict(profile)
    data["bmi"] = round(profile.bmi, 1)
    return data


def result_to_dict(result: RiskAssessmentResult) -> dict[str, Any]:
    """Return a serialisable summary of a risk result."""

    return {
        "raw_score": result.raw_score,
        "normalised_score": result.normalised_score,
        "category": result.category,
        "model_version": result.model_version,
        "top_drivers": ", ".join(driver.factor for driver in result.top_drivers),
    }


def safe_report_path(output_dir: str | Path, filename: str) -> Path:
    """Resolve a report filename inside a target directory."""

    directory = Path(output_dir).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name
    path = (directory / safe_name).resolve()
    if path.parent != directory:
        raise ValueError("Report path must stay inside the output directory.")
    return path

