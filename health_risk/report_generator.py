"""PDF and CSV report generation for SCORE2 results."""

from __future__ import annotations

import csv
import html
import io
from pathlib import Path
from typing import Iterable

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import CondPageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from health_risk.config import (
    DISCLAIMER_TEXT,
    MODEL_CITATION,
    MODEL_FULL_NAME,
    MODEL_VERSION,
    REFERENCE_LEVELS,
    REGION_LABELS,
    SCENARIO_NOTE,
    SCOPE_NOTE,
)
from health_risk.models import HealthProfile, RiskAssessmentResult, ScenarioComparison
from health_risk.utils import profile_to_dict, result_to_dict, safe_report_path, utc_timestamp


def generate_pdf_report(
    profile: HealthProfile,
    result: RiskAssessmentResult,
    scenario: ScenarioComparison | None = None,
    generated_at: str | None = None,
) -> bytes:
    """Generate an A4 PDF report and return it as bytes."""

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
    story.append(Paragraph(_escape(MODEL_FULL_NAME), styles["Subtitle"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph(f"Generated: {_escape(generated_at or utc_timestamp())}", styles["Normal"]))
    story.append(Paragraph(f"App version: {_escape(MODEL_VERSION)}", styles["Normal"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("Inputs", styles["Heading2"]))
    story.append(_key_value_table(_profile_rows(profile), widths=[6.0 * cm, 10.0 * cm]))
    story.append(Spacer(1, 12))

    high, very_high = result.category_thresholds
    story.append(Paragraph("Estimate", styles["Heading2"]))
    story.append(
        _key_value_table(
            [
                ("10-year risk", f"{result.risk_percent:.1f}%"),
                ("ESC 2021 category", result.category),
                (
                    "Category thresholds at this age",
                    f"High from {high:g}%, very high from {very_high:g}%",
                ),
                (
                    "Same age and sex at reference levels",
                    f"{result.reference_risk_percent:.1f}%",
                ),
                ("Ratio to reference", f"{result.relative_risk:.1f} times"),
                ("Risk before regional calibration", f"{result.uncalibrated_risk_percent:.1f}%"),
            ],
            widths=[6.0 * cm, 10.0 * cm],
        )
    )
    story.append(Spacer(1, 6))
    story.append(Paragraph(_escape(result.interpretation), styles["Body"]))
    story.append(Spacer(1, 12))

    story.append(Paragraph("What moves the estimate", styles["Heading2"]))
    story.append(
        Paragraph(
            _escape(
                "Each row compares one input with its reference level: non-smoker, "
                f"systolic {REFERENCE_LEVELS.systolic_bp:.0f} mmHg, total cholesterol "
                f"{REFERENCE_LEVELS.total_cholesterol:.1f} mmol/L and HDL cholesterol "
                f"{REFERENCE_LEVELS.hdl_cholesterol:.1f} mmol/L."
            ),
            styles["Body"],
        )
    )
    story.append(Spacer(1, 4))
    story.append(_contribution_table(result.factor_contributions))
    story.append(Spacer(1, 12))

    if scenario is not None:
        story.append(Paragraph("Scenario", styles["Heading2"]))
        changed = scenario.scenario_profile
        story.append(
            _key_value_table(
                [
                    ("Smoking", "Current smoker" if changed.smoker else "Non-smoker"),
                    ("Systolic blood pressure", f"{changed.systolic_bp:.0f} mmHg"),
                    ("Total cholesterol", f"{changed.total_cholesterol:.1f} mmol/L"),
                    ("HDL cholesterol", f"{changed.hdl_cholesterol:.1f} mmol/L"),
                    ("Current estimate", f"{scenario.baseline_result.risk_percent:.1f}%"),
                    ("Scenario estimate", f"{scenario.scenario_result.risk_percent:.1f}%"),
                    ("Difference", f"{scenario.delta_risk:+.1f} percentage points"),
                ],
                widths=[6.0 * cm, 10.0 * cm],
            )
        )
        story.append(Spacer(1, 4))
        story.append(Paragraph(_escape(SCENARIO_NOTE), styles["Body"]))
        story.append(Spacer(1, 12))

    story.append(CondPageBreak(5.0 * cm))
    story.append(Paragraph("About this estimate", styles["Heading2"]))
    story.append(Paragraph(_escape(SCOPE_NOTE), styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(_escape(DISCLAIMER_TEXT), styles["Body"]))
    story.append(Spacer(1, 4))
    story.append(Paragraph(_escape("Source: " + MODEL_CITATION), styles["Body"]))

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
    """Generate a one-row CSV export of inputs, the estimate and factor terms."""

    row = {
        "generated_at": generated_at or utc_timestamp(),
        **profile_to_dict(profile),
        **result_to_dict(result),
        "interpretation": result.interpretation,
    }

    for contribution in result.factor_contributions:
        key = _slug(contribution.factor)
        row[f"log_hazard_{key}"] = round(contribution.log_hazard, 4)
        row[f"risk_if_reference_{key}"] = round(contribution.risk_if_reference, 2)

    if scenario is not None:
        row["scenario_risk_percent"] = round(scenario.scenario_result.risk_percent, 2)
        row["scenario_delta"] = round(scenario.delta_risk, 2)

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
        ("Smoking", "Current smoker" if profile.smoker else "Non-smoker"),
        ("Systolic blood pressure", f"{profile.systolic_bp:.0f} mmHg"),
        ("Total cholesterol", f"{profile.total_cholesterol:.1f} mmol/L"),
        ("HDL cholesterol", f"{profile.hdl_cholesterol:.1f} mmol/L"),
        ("Non-HDL cholesterol", f"{profile.non_hdl_cholesterol:.1f} mmol/L"),
        ("Region", REGION_LABELS[profile.region]),
    ]


def _key_value_table(rows: list[tuple[str, str]], widths: list[float]) -> Table:
    table = Table([[Paragraph(_escape(k), _cell_style(True)), Paragraph(_escape(v), _cell_style())] for k, v in rows], colWidths=widths)
    table.setStyle(_base_table_style())
    return table


def _contribution_table(contributions: Iterable) -> Table:
    rows = [["Input", "Value", "Reference", "Multiplier", "Estimate at reference"]]
    for item in contributions:
        rows.append(
            [
                Paragraph(_escape(item.factor), _cell_style(True)),
                Paragraph(_escape(item.value_label), _cell_style()),
                Paragraph(_escape(item.reference_label), _cell_style()),
                f"x {item.hazard_multiplier:.2f}",
                f"{item.risk_if_reference:.1f}%",
            ]
        )
    table = Table(
        rows,
        colWidths=[4.2 * cm, 3.2 * cm, 3.0 * cm, 2.4 * cm, 3.2 * cm],
        repeatRows=1,
    )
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
                ("FONTSIZE", (0, 0), (-1, -1), 8),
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
