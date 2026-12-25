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
    """Return a serialisable profile dictionary."""

    data = asdict(profile)
    data["non_hdl_cholesterol"] = round(profile.non_hdl_cholesterol, 2)
    return data


def result_to_dict(result: RiskAssessmentResult) -> dict[str, Any]:
    """Return a serialisable summary of a result."""

    return {
        "risk_percent": round(result.risk_percent, 2),
        "uncalibrated_risk_percent": round(result.uncalibrated_risk_percent, 2),
        "reference_risk_percent": round(result.reference_risk_percent, 2),
        "relative_risk": round(result.relative_risk, 2),
        "category": result.category,
        "model_name": result.model_name,
        "model_version": result.model_version,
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
