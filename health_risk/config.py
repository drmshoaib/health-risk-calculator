"""Configuration for the transparent demonstration risk model."""

from __future__ import annotations

MODEL_NAME = "Health Risk Calculator: transparent cardiometabolic prototype"
MODEL_VERSION = "0.3.0-demo"

INTENDED_USE = (
    "Educational and demonstration use only. This prototype illustrates "
    "transparent risk-factor modelling, explainable scoring, and report export."
)

DISCLAIMER_TEXT = (
    "This tool is not a medical device and is not for clinical use. It does not "
    "diagnose, treat, prevent, or predict disease for an individual person. It "
    "does not replace a GP, clinician, pharmacist, or other qualified health "
    "professional. Users with symptoms, health concerns, or questions about "
    "their individual risk should seek medical advice. Emergency symptoms "
    "require urgent medical attention."
)

UNCERTAINTY_NOTE = (
    "The score is a deterministic, heuristic demonstration score. It is not "
    "calibrated to clinical outcome data and should not be interpreted as an "
    "absolute probability of disease."
)

QRISK_INSPIRATION_NOTE = (
    "The cardiovascular section is QRISK-inspired in the limited sense that it "
    "uses common cardiovascular risk-factor domains such as age, smoking, blood "
    "pressure, cholesterol ratio, diabetes, and family history. It is not the "
    "official QRISK algorithm and does not estimate official 10-year QRISK."
)

VALID_SEX = ("Female", "Male", "Other / not specified")
VALID_ETHNICITY = (
    "White / European",
    "South Asian",
    "Black",
    "Mixed / Other",
    "Prefer not to say",
)
VALID_SMOKING_STATUS = (
    "Never",
    "Former",
    "Current (<10/day)",
    "Current (10+/day)",
)
VALID_DIABETES_STATUS = (
    "No",
    "Prediabetes",
    "Type 2 diabetes",
    "Type 1 diabetes",
)
VALID_PHYSICAL_ACTIVITY = ("High", "Moderate", "Low", "Very low")
VALID_ALCOHOL_USE = (
    "None or within low-risk guidance",
    "Above low-risk guidance",
    "Prefer not to say",
)
VALID_DIET_QUALITY = ("Balanced", "Mixed", "Needs improvement")

AGE_RANGE = (18, 84)
HEIGHT_CM_RANGE = (120.0, 220.0)
WEIGHT_KG_RANGE = (35.0, 250.0)
BMI_RANGE = (14.0, 70.0)
SYSTOLIC_BP_RANGE = (80, 240)
CHOLESTEROL_RATIO_RANGE = (1.5, 10.0)

RISK_CATEGORIES = (
    {
        "name": "Low",
        "min": 0.0,
        "max": 24.999,
        "color": "#2f7d5c",
        "description": "Few risk-factor points in this demonstration model.",
    },
    {
        "name": "Moderate",
        "min": 25.0,
        "max": 44.999,
        "color": "#946200",
        "description": "Some risk-factor points are present and worth reviewing.",
    },
    {
        "name": "Elevated",
        "min": 45.0,
        "max": 64.999,
        "color": "#b45309",
        "description": "Several risk-factor points are present in the model.",
    },
    {
        "name": "High",
        "min": 65.0,
        "max": 100.0,
        "color": "#b42318",
        "description": "Many risk-factor points are present in the model.",
    },
)

RISK_CATEGORY_NAMES = tuple(category["name"] for category in RISK_CATEGORIES)

SEX_POINTS = {
    "Female": 0.0,
    "Male": 4.0,
    "Other / not specified": 1.0,
}

ETHNICITY_POINTS = {
    "White / European": 0.0,
    "South Asian": 4.0,
    "Black": 2.0,
    "Mixed / Other": 1.5,
    "Prefer not to say": 0.0,
}

SMOKING_POINTS = {
    "Never": 0.0,
    "Former": 5.0,
    "Current (<10/day)": 10.0,
    "Current (10+/day)": 16.0,
}

DIABETES_POINTS = {
    "No": 0.0,
    "Prediabetes": 6.0,
    "Type 2 diabetes": 14.0,
    "Type 1 diabetes": 16.0,
}

PHYSICAL_ACTIVITY_POINTS = {
    "High": -4.0,
    "Moderate": -2.0,
    "Low": 6.0,
    "Very low": 10.0,
}

ALCOHOL_POINTS = {
    "None or within low-risk guidance": 0.0,
    "Above low-risk guidance": 4.0,
    "Prefer not to say": 1.0,
}

DIET_POINTS = {
    "Balanced": -2.0,
    "Mixed": 2.0,
    "Needs improvement": 5.0,
}

FAMILY_HISTORY_POINTS = 8.0

