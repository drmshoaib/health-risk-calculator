"""PDF and CSV report generation for the health-risk prototype."""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime
from pathlib import Path
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from health_risk.config import DISCLAIMER_TEXT, MODEL_VERSION, QRISK_INSPIRATION_NOTE
from health_risk.models import HealthProfile, RiskAssessmentResult, ScenarioComparison
from health_risk.utils import profile_to_dict, result_to_dict, safe_report_path, utc_timestamp


def generate_pdf_report(
    profile: HealthProfile,
    result: RiskAssessmentResult,
    scenario: ScenarioComparison | None = None,
    generated_at: str | None = None,
) -> bytes:
    """Generate a professional PDF report and return it as bytes."""

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=1.5 * cm,
        leftMargin=1.5 * cm,
        topMargin=1.4 * cm,
        bottomMargin=1.4 * cm,
        title="Health Risk Calculator Report",
        pageCompression=0,
    )
    styles = _styles()
    story: list = []

    story.append(Paragraph("Health Risk Calculator Report", styles["Title"]))
    story.append(
        Paragraph(
            "Explainable Streamlit prototype for transparent lifestyle and "
            "cardiometabolic risk-factor assessment.",
            styles["Subtitle"],
        )
    )
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"Generated: {_escape(generated_at or utc_timestamp())}", styles["Normal"]))
    story.append(Paragraph(f"Model version: {_escape(MODEL_VERSION)}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Profile Summary", styles["Heading2"]))
    story.append(_key_value_table(_profile_rows(profile), widths=[6.0 * cm, 10.0 * cm]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Risk Summary", styles["Heading2"]))
    story.append(
        _key_value_table(
            [
                ("Score", f"{result.normalised_score:.1f} / 100"),
                ("Category", result.category),
                ("Category meaning", result.category_description),
                ("Uncertainty note", result.confidence_note),
            ],
            widths=[6.0 * cm, 10.0 * cm],
        )
    )
    story.append(Spacer(1, 12))

    story.append(Paragraph("Risk Factor Contributions", styles["Heading2"]))
    story.append(_contribution_table(result.factor_contributions))
    story.append(Spacer(1, 12))

    if scenario is not None:
        story.append(Paragraph("Scenario Comparison", styles["Heading2"]))
        delta = scenario.delta_score
        story.append(
            _key_value_table(
                [
                    ("Scenario label", scenario.label),
                    ("Baseline score", f"{scenario.baseline_result.normalised_score:.1f} / 100"),
                    ("Scenario score", f"{scenario.scenario_result.normalised_score:.1f} / 100"),
                    ("Model-estimated change", f"{delta:+.1f} points"),
                ],
                widths=[6.0 * cm, 10.0 * cm],
            )
        )
        story.append(Spacer(1, 12))

    story.append(Paragraph("Interpretation", styles["Heading2"]))
    story.append(Paragraph(_escape(result.interpretation), styles["Body"]))
    if result.warnings:
        story.append(Spacer(1, 6))
        for warning in result.warnings:
            story.append(Paragraph(f"Warning: {_escape(warning)}", styles["Warning"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Methodology and Limitations", styles["Heading2"]))
    story.append(Paragraph(_escape(QRISK_INSPIRATION_NOTE), styles["Body"]))
    story.append(Paragraph(_escape(DISCLAIMER_TEXT), styles["Body"]))

    doc.build(story)
    return buffer.getvalue()


def write_pdf_report(
    profile: HealthProfile,
    result: RiskAssessmentResult,
    output_dir: str | Path = "reports",
    filename: str = "risk_report.pdf",
    scenario: ScenarioComparison | None = None,
    generated_at: str | None = None,
) -> Path:
    """Write a PDF report into a controlled output directory."""

    path = safe_report_path(output_dir, filename)
    path.write_bytes(generate_pdf_report(profile, result, scenario, generated_at))
    return path


def generate_csv_export(
    profile: HealthProfile,
    result: RiskAssessmentResult,
    scenario: ScenarioComparison | None = None,
    generated_at: str | None = None,
) -> str:
    """Generate a one-row CSV export containing inputs, outputs, and contributions."""

    row = {
        "generated_at": generated_at or utc_timestamp(),
        **profile_to_dict(profile),
        **result_to_dict(result),
        "interpretation": result.interpretation,
        "warnings": " | ".join(result.warnings),
    }

    for contribution in result.factor_contributions:
        key = "contribution_" + _slug(contribution.factor)
        row[key] = contribution.points

    if scenario is not None:
        row["scenario_label"] = scenario.label
        row["scenario_score"] = scenario.scenario_result.normalised_score
        row["scenario_delta"] = scenario.delta_score

    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(row.keys()))
    writer.writeheader()
    writer.writerow(row)
    return output.getvalue()


def _styles() -> dict[str, ParagraphStyle]:
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            name="Subtitle",
            parent=styles["Normal"],
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#334155"),
        )
    )
    styles.add(
        ParagraphStyle(
            name="Body",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
        )
    )
    styles.add(
        ParagraphStyle(
            name="Warning",
            parent=styles["Normal"],
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#9a3412"),
        )
    )
    return styles


def _profile_rows(profile: HealthProfile) -> list[tuple[str, str]]:
    return [
        ("Age", str(profile.age)),
        ("Sex", profile.sex),
        ("Ethnicity/background", profile.ethnicity),
        ("Height", f"{profile.height_cm:.1f} cm"),
        ("Weight", f"{profile.weight_kg:.1f} kg"),
        ("Calculated BMI", f"{profile.bmi:.1f} kg/m2"),
        ("Smoking status", profile.smoking_status),
        ("Physical activity", profile.physical_activity),
        ("Alcohol use", profile.alcohol_use),
        ("Diet quality", profile.diet_quality),
        ("Diabetes status", profile.diabetes_status),
        ("Systolic blood pressure", f"{profile.systolic_bp} mmHg"),
        ("Cholesterol/HDL ratio", f"{profile.cholesterol_ratio:.1f}"),
        ("Family history", "Yes" if profile.family_history else "No"),
        ("Existing cardiovascular disease selected", "Yes" if profile.existing_cvd else "No"),
    ]


def _key_value_table(rows: list[tuple[str, str]], widths: list[float]) -> Table:
    table = Table([[Paragraph(_escape(k), _cell_style(True)), Paragraph(_escape(v), _cell_style())] for k, v in rows], colWidths=widths)
    table.setStyle(_base_table_style())
    return table


def _contribution_table(contributions: Iterable) -> Table:
    rows = [["Factor", "Points", "Type", "Explanation"]]
    for item in contributions:
        rows.append(
            [
                Paragraph(_escape(item.factor), _cell_style(True)),
                f"{item.points:+.1f}",
                "Modifiable" if item.modifiable else "Non-modifiable",
                Paragraph(_escape(item.explanation), _cell_style()),
            ]
        )
    table = Table(rows, colWidths=[3.8 * cm, 2.0 * cm, 3.0 * cm, 7.2 * cm], repeatRows=1)
    table.setStyle(_base_table_style(header=True))
    return table


def _base_table_style(header: bool = False) -> TableStyle:
    commands = [
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    return TableStyle(commands)


def _cell_style(bold: bool = False) -> ParagraphStyle:
    font_name = "Helvetica-Bold" if bold else "Helvetica"
    return ParagraphStyle(name=f"Cell{font_name}", fontName=font_name, fontSize=8, leading=10)


def _escape(value: object) -> str:
    return html.escape(str(value), quote=True)


def _slug(value: str) -> str:
    return "".join(character.lower() if character.isalnum() else "_" for character in value).strip("_")
