"""Published SCORE2 parameters and app-level configuration.

Every number in the "Published model" section is taken from the SCORE2 paper
and its supplementary methods:

    SCORE2 working group and ESC Cardiovascular Risk Collaboration.
    SCORE2 risk prediction algorithms: new models to estimate 10-year risk of
    cardiovascular disease in Europe. Eur Heart J 2021;42(25):2439-2454.
    doi:10.1093/eurheartj/ehab309

Do not edit those values. The reference tests in tests/test_reference_values.py
reproduce the worked example in Supplementary methods Table 4 of that paper.
"""

from __future__ import annotations

from dataclasses import dataclass

MODEL_NAME = "SCORE2"
MODEL_FULL_NAME = "SCORE2 10-year cardiovascular risk (European Society of Cardiology, 2021)"
MODEL_VERSION = "0.4.1"
MODEL_CITATION = (
    "SCORE2 working group and ESC Cardiovascular Risk Collaboration. SCORE2 risk "
    "prediction algorithms: new models to estimate 10-year risk of cardiovascular "
    "disease in Europe. Eur Heart J 2021;42(25):2439-2454."
)
MODEL_DOI_URL = "https://doi.org/10.1093/eurheartj/ehab309"
REPOSITORY_URL = "https://github.com/drmshoaib/health-risk-calculator"

OUTCOME_DESCRIPTION = "a heart attack or stroke, fatal or non-fatal, within 10 years"

INTENDED_USE = (
    "An educational guide to how the SCORE2 model estimates 10-year "
    "cardiovascular risk. It shows the published equation, the inputs it uses, "
    "and how each input moves the estimate."
)

DISCLAIMER_TEXT = (
    "This is an educational tool, not a medical device, and it is not a "
    "substitute for a clinical assessment. The estimate describes a group of "
    "people with similar measurements, not a prediction for one person. If you "
    "are concerned about your health, speak to a GP or another qualified "
    "clinician. Chest pain or signs of a stroke need emergency care."
)

SCOPE_NOTE = (
    "SCORE2 applies to people aged 40 to 69 with no previous cardiovascular "
    "disease and no diabetes. It is also not designed for people with chronic "
    "kidney disease or familial hypercholesterolaemia, who are assessed "
    "differently."
)

SCENARIO_NOTE = (
    "A scenario shows the estimate for a person who has those measurements. "
    "Someone who changes a risk factor does not acquire that risk at once, so "
    "treat the difference as a direction, not a promise."
)

# ---------------------------------------------------------------------------
# Published model
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Score2Coefficients:
    """Sex-specific log subdistribution hazard ratios and baseline survival.

    Main effects are per transformed unit: age per 5 years, systolic blood
    pressure per 20 mmHg, total cholesterol per 1 mmol/L, HDL cholesterol per
    0.5 mmol/L. Each ``*_age`` term is the interaction with transformed age.
    """

    age: float
    smoking: float
    sbp: float
    total_cholesterol: float
    hdl_cholesterol: float
    smoking_age: float
    sbp_age: float
    total_cholesterol_age: float
    hdl_cholesterol_age: float
    baseline_survival: float


COEFFICIENTS: dict[str, Score2Coefficients] = {
    "Male": Score2Coefficients(
        age=0.3742,
        smoking=0.6012,
        sbp=0.2777,
        total_cholesterol=0.1458,
        hdl_cholesterol=-0.2698,
        smoking_age=-0.0755,
        sbp_age=-0.0255,
        total_cholesterol_age=-0.0281,
        hdl_cholesterol_age=0.0426,
        baseline_survival=0.9605,
    ),
    "Female": Score2Coefficients(
        age=0.4648,
        smoking=0.7744,
        sbp=0.3131,
        total_cholesterol=0.1002,
        hdl_cholesterol=-0.2606,
        smoking_age=-0.1088,
        sbp_age=-0.0277,
        total_cholesterol_age=-0.0226,
        hdl_cholesterol_age=0.0613,
        baseline_survival=0.9776,
    ),
}

# Centring and scaling used by the published equation.
AGE_CENTRE, AGE_SCALE = 60.0, 5.0
SBP_CENTRE, SBP_SCALE = 120.0, 20.0
TOTAL_CHOLESTEROL_CENTRE, TOTAL_CHOLESTEROL_SCALE = 6.0, 1.0
HDL_CHOLESTEROL_CENTRE, HDL_CHOLESTEROL_SCALE = 1.3, 0.5

# Regional recalibration: risk = 1 - exp(-exp(scale1 + scale2 * ln(-ln(1 - r)))),
# where r is the uncalibrated 10-year risk. Values are (scale1, scale2).
CALIBRATION: dict[str, dict[str, tuple[float, float]]] = {
    "Low": {"Male": (-0.5699, 0.7476), "Female": (-0.7380, 0.7019)},
    "Moderate": {"Male": (-0.1565, 0.8009), "Female": (-0.3143, 0.7701)},
    "High": {"Male": (0.3207, 0.9360), "Female": (0.5710, 0.9369)},
    "Very high": {"Male": (0.5836, 0.8294), "Female": (0.9412, 0.8329)},
}

# ESC 2021 prevention guideline risk categories for apparently healthy people.
# Each entry: (lowest age, highest age, threshold for "High", threshold for "Very high").
RISK_THRESHOLDS: tuple[tuple[int, int, float, float], ...] = (
    (40, 49, 2.5, 7.5),
    (50, 69, 5.0, 10.0),
)

# ---------------------------------------------------------------------------
# App-level choices (not part of the published model)
# ---------------------------------------------------------------------------

VALID_SEX = ("Female", "Male")
VALID_REGIONS = tuple(CALIBRATION)
DEFAULT_REGION = "Low"

# SCORE2 assigns each country to a region by its cardiovascular mortality. The
# lists are those in the 2021 ESC prevention guideline (Eur Heart J
# 2021;42:3227, Figure 3), which uses the SCORE2 calibration above. Names are
# the common English ones.
REGION_COUNTRIES: dict[str, tuple[str, ...]] = {
    "Low": (
        "Belgium",
        "Denmark",
        "France",
        "Israel",
        "Luxembourg",
        "Netherlands",
        "Norway",
        "Spain",
        "Switzerland",
        "United Kingdom",
    ),
    "Moderate": (
        "Austria",
        "Cyprus",
        "Finland",
        "Germany",
        "Greece",
        "Iceland",
        "Ireland",
        "Italy",
        "Malta",
        "Portugal",
        "San Marino",
        "Slovenia",
        "Sweden",
    ),
    "High": (
        "Albania",
        "Bosnia and Herzegovina",
        "Croatia",
        "Czech Republic",
        "Estonia",
        "Hungary",
        "Kazakhstan",
        "Poland",
        "Slovakia",
        "Turkey",
    ),
    "Very high": (
        "Algeria",
        "Armenia",
        "Azerbaijan",
        "Belarus",
        "Bulgaria",
        "Egypt",
        "Georgia",
        "Kyrgyzstan",
        "Latvia",
        "Lebanon",
        "Libya",
        "Lithuania",
        "Moldova",
        "Montenegro",
        "Morocco",
        "North Macedonia",
        "Romania",
        "Russia",
        "Serbia",
        "Syria",
        "Tunisia",
        "Ukraine",
        "Uzbekistan",
    ),
}
LOW_RISK_COUNTRIES = REGION_COUNTRIES["Low"]
COUNTRY_REGIONS: dict[str, str] = {
    country: region for region, countries in REGION_COUNTRIES.items() for country in countries
}
COUNTRIES = tuple(sorted(COUNTRY_REGIONS))
DEFAULT_COUNTRY = "United Kingdom"
# Offered after the countries, for people who live somewhere SCORE2 does not cover.
OTHER_COUNTRY = "Another country"

REGION_LABELS = {
    "Low": "Low-risk region (includes the UK)",
    "Moderate": "Moderate-risk region",
    "High": "High-risk region",
    "Very high": "Very-high-risk region",
}
# How the page describes a country's group to the person answering.
REGION_GROUPS = {
    "Low": "low-risk",
    "Moderate": "moderate-risk",
    "High": "high-risk",
    "Very high": "very-high-risk",
}

AGE_RANGE = (40, 69)
SYSTOLIC_BP_RANGE = (80.0, 220.0)
TOTAL_CHOLESTEROL_RANGE = (2.0, 12.0)
HDL_CHOLESTEROL_RANGE = (0.4, 3.5)

# One mmol/L of cholesterol is 38.67 mg/dL.
CHOLESTEROL_MGDL_PER_MMOL = 38.67


@dataclass(frozen=True)
class ReferenceLevels:
    """Comparison levels for the "same age, reference levels" person.

    These levels are a choice made by this app, not part of SCORE2. HDL is set
    to the model's own centring value.
    """

    smoker: bool = False
    systolic_bp: float = 120.0
    total_cholesterol: float = 4.0
    hdl_cholesterol: float = 1.3


REFERENCE_LEVELS = ReferenceLevels()

RISK_CATEGORIES = (
    {
        "name": "Low to moderate",
        "color": "#0aac23",
        "description": (
            "Below the level at which the ESC guideline suggests considering "
            "treatment of risk factors for this age group."
        ),
    },
    {
        "name": "High",
        "color": "#f18a59",
        "description": (
            "In the range where the ESC guideline suggests that treatment of "
            "risk factors should be considered for this age group."
        ),
    },
    {
        "name": "Very high",
        "color": "#dc3c3d",
        "description": (
            "In the range where the ESC guideline generally recommends "
            "treatment of risk factors for this age group."
        ),
    },
)

RISK_CATEGORY_NAMES = tuple(str(category["name"]) for category in RISK_CATEGORIES)
