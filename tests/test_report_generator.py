from __future__ import annotations

import csv
import io
from dataclasses import replace

from health_risk.report_generator import generate_csv_export, generate_pdf_report
from health_risk.risk_engine import compare_scenario, score_profile

TIMESTAMP = "2026-12-25 12:00:00 UTC"


def test_pdf_report_is_generated(valid_profile) -> None:
    result = score_profile(valid_profile)
    pdf_bytes = generate_pdf_report(valid_profile, result, generated_at=TIMESTAMP)

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
    assert b"not a medical device" in pdf_bytes
    assert b"SCORE2" in pdf_bytes


def test_pdf_report_includes_a_scenario(valid_profile) -> None:
    comparison = compare_scenario(valid_profile, replace(valid_profile, smoker=False))
    pdf_bytes = generate_pdf_report(
        valid_profile, comparison.baseline_result, comparison, generated_at=TIMESTAMP
    )

    assert b"Scenario estimate" in pdf_bytes


def test_csv_export_contains_inputs_estimate_and_terms(valid_profile) -> None:
    comparison = compare_scenario(valid_profile, replace(valid_profile, smoker=False))
    result = comparison.baseline_result
    csv_text = generate_csv_export(valid_profile, result, comparison, generated_at=TIMESTAMP)
    row = next(csv.DictReader(io.StringIO(csv_text)))

    assert row["age"] == "50"
    assert row["total_cholesterol"] == "6.3"
    assert float(row["risk_percent"]) == round(result.risk_percent, 2)
    assert row["category"] == result.category
    assert row["model_name"] == "SCORE2"
    assert float(row["log_hazard_smoking"]) > 0
    assert float(row["risk_if_reference_hdl_cholesterol"]) > 0
    assert float(row["scenario_delta"]) < 0
