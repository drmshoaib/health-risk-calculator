from __future__ import annotations

import csv
import io

from health_risk.config import DISCLAIMER_TEXT
from health_risk.report_generator import generate_csv_export, generate_pdf_report
from health_risk.risk_engine import score_profile


def test_pdf_generation_smoke_test(valid_profile) -> None:
    result = score_profile(valid_profile)
    pdf_bytes = generate_pdf_report(valid_profile, result, generated_at="2026-05-25 12:00:00 UTC")

    assert pdf_bytes.startswith(b"%PDF")
    assert len(pdf_bytes) > 1000
    assert b"not a medical device" in pdf_bytes


def test_csv_export_contains_key_columns(valid_profile) -> None:
    result = score_profile(valid_profile)
    csv_text = generate_csv_export(valid_profile, result, generated_at="2026-05-25 12:00:00 UTC")
    row = next(csv.DictReader(io.StringIO(csv_text)))

    assert row["age"] == str(valid_profile.age)
    assert row["normalised_score"]
    assert row["category"] == result.category
    assert row["model_version"] == result.model_version
    assert row["contribution_bmi"]
    assert DISCLAIMER_TEXT.split(".")[0] not in row["interpretation"]
