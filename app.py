"""Streamlit front end for the Health Risk Calculator (SCORE2)."""

from __future__ import annotations

import html
import math
from dataclasses import replace

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from health_risk.config import (
    AGE_CENTRE,
    AGE_RANGE,
    AGE_SCALE,
    CALIBRATION,
    COEFFICIENTS,
    DISCLAIMER_TEXT,
    LOW_RISK_COUNTRIES,
    MODEL_CITATION,
    MODEL_DOI_URL,
    MODEL_VERSION,
    REFERENCE_LEVELS,
    REGION_LABELS,
    REPOSITORY_URL,
    RISK_CATEGORIES,
    SCENARIO_NOTE,
    SCOPE_NOTE,
    VALID_REGIONS,
    VALID_SEX,
)
from health_risk.interpretation import natural_frequency
from health_risk.models import HealthProfile, RiskAssessmentResult, ScenarioComparison
from health_risk.report_generator import generate_csv_export, generate_pdf_report
from health_risk.risk_engine import (
    compare_scenario,
    reference_profile,
    risk_by_age,
    score_profile,
)
from health_risk.validation import (
    applicability_issues,
    mgdl_to_mmol,
    mmol_to_mgdl,
    validate_profile,
)

st.set_page_config(
    page_title="Health Risk Calculator | 10-year heart and stroke risk",
    page_icon=":material/monitor_heart:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Chart colours. Series and polarity colours are separate from the status
# colours used for the risk category.
INK = "#14213d"
INK_SECONDARY = "#5b6678"
GRID = "#e7e9ee"
AXIS = "#c2c7d0"
SERIES_YOU = "#257de0"
SERIES_REFERENCE = "#8a93a3"
RAISES = "#ec4647"
LOWERS = "#257de0"
CHART_FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

UNITS = ("mmol/L", "mg/dL")

# Slider limits for the form. They sit inside the engine's validation ranges.
SBP_LIMITS = (90, 200)
TOTAL_CHOLESTEROL_LIMITS = (2.5, 10.0)
HDL_CHOLESTEROL_LIMITS = (0.5, 3.0)

DEFAULT_INPUTS = {
    "age": 50,
    "sex": "Female",
    "smoking": "Non-smoker",
    "sbp": 125,
    "tc": 5.2,
    "hdl": 1.4,
}

EXAMPLES = (
    {
        "label": "Non-smoker, 45",
        "age": 45,
        "sex": "Female",
        "smoking": "Non-smoker",
        "sbp": 118,
        "tc": 4.8,
        "hdl": 1.6,
    },
    {
        "label": "Smoker, 50",
        "age": 50,
        "sex": "Male",
        "smoking": "Smoker",
        "sbp": 140,
        "tc": 6.3,
        "hdl": 1.4,
    },
    {
        "label": "High BP, 62",
        "age": 62,
        "sex": "Male",
        "smoking": "Non-smoker",
        "sbp": 158,
        "tc": 6.4,
        "hdl": 1.1,
    },
)

CSS = """
<style>
:root {
  --ink: #14213d;
  --ink-2: #5b6678;
  --line: rgba(20, 33, 61, 0.10);
  --brand: #1b64be;
  --brand-dark: #0e3d7e;
  --page: #f5f7fb;
  --card: #ffffff;
}
.stApp { background: var(--page); }
[data-testid="stHeader"] { background: transparent; height: 0; }
[data-testid="stMainBlockContainer"] {
  max-width: 1160px;
  padding: 1.25rem 1.5rem 2.5rem 1.5rem;
}
#MainMenu, footer { visibility: hidden; }

.topbar { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand { display: flex; align-items: center; gap: 0.6rem; font-weight: 700; color: var(--ink);
  font-size: 1.05rem; letter-spacing: -0.01em; }
.brand-mark { width: 34px; height: 34px; border-radius: 10px; background-color: var(--brand);
  background-repeat: no-repeat; background-position: center; background-size: 20px 20px;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'%3E%3Cpath d='M12 20.5s-7.5-4.4-7.5-10.1A4.4 4.4 0 0 1 12 7.6a4.4 4.4 0 0 1 7.5 2.8c0 5.7-7.5 10.1-7.5 10.1Z' fill='white'/%3E%3Cpath d='M6.5 12.5h3l1.5-2.6 2 4.6 1.4-2h3' stroke='%231b64be' stroke-width='1.6' fill='none' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E"); }
.topbar a { color: var(--ink-2); text-decoration: none; font-size: 0.92rem; font-weight: 600; }
.topbar a:hover { color: var(--brand); }

.hero { padding: 2.6rem 0 1.6rem 0; max-width: 760px; }
.eyebrow { color: var(--brand); font-weight: 700; font-size: 0.8rem; letter-spacing: 0.08em;
  text-transform: uppercase; margin-bottom: 0.7rem; }
.hero h1 { color: var(--ink); font-size: clamp(2rem, 4.4vw, 3rem); line-height: 1.08;
  letter-spacing: -0.03em; font-weight: 800; margin: 0 0 0.9rem 0; padding: 0; }
.hero p { color: var(--ink-2); font-size: 1.12rem; line-height: 1.55; margin: 0; }
.chips { display: flex; flex-wrap: wrap; gap: 0.5rem; margin-top: 1.3rem; }
.chip { background: #ffffff; border: 1px solid var(--line); color: var(--ink);
  border-radius: 999px; padding: 0.34rem 0.8rem; font-size: 0.84rem; font-weight: 600; }

.st-key-inputs_card, .st-key-result_card, .st-key-explain_card {
  background: var(--card);
  border: 1px solid var(--line);
  border-radius: 18px;
  padding: 1.5rem 1.6rem;
  box-shadow: 0 1px 2px rgba(20, 33, 61, 0.04), 0 10px 30px rgba(20, 33, 61, 0.06);
}
.st-key-explain_card { margin-top: 0.5rem; }
.card-title { color: var(--ink); font-size: 1.15rem; font-weight: 700; margin: 0 0 0.15rem 0; }
.card-sub { color: var(--ink-2); font-size: 0.93rem; margin: 0; }
.field-group { color: var(--ink-2); font-size: 0.78rem; font-weight: 700; letter-spacing: 0.07em;
  text-transform: uppercase; margin: 0.4rem 0 0 0; }

.result-label { color: var(--ink-2); font-size: 0.78rem; font-weight: 700; letter-spacing: 0.07em;
  text-transform: uppercase; }
.result-row { display: flex; align-items: flex-end; flex-wrap: wrap; gap: 0.9rem; margin: 0.35rem 0 0.2rem 0; }
.result-value { color: var(--ink); font-size: clamp(3.2rem, 7vw, 4.4rem); font-weight: 800;
  line-height: 1; letter-spacing: -0.04em; }
.pill { display: inline-flex; align-items: center; gap: 0.45rem; border-radius: 999px;
  padding: 0.36rem 0.8rem; font-size: 0.9rem; font-weight: 700; color: var(--ink);
  border: 1px solid var(--line); background: #f7f8fb; margin-bottom: 0.55rem; }
.pill-dot { width: 10px; height: 10px; border-radius: 50%; }
.result-text { color: var(--ink); font-size: 1.02rem; line-height: 1.5; margin: 0.7rem 0 0.9rem 0; }

.people { display: grid; grid-template-columns: repeat(20, 1fr); gap: 5px; max-width: 420px;
  margin: 0.2rem 0 0.4rem 0; }
.person { aspect-ratio: 1; border-radius: 50%; background: #e3e7ee; }
.person.on { background: var(--brand); }
.people-caption { color: var(--ink-2); font-size: 0.84rem; margin: 0 0 1rem 0; }

.meter { position: relative; margin: 1.5rem 0 0.2rem 0; }
.meter-track { display: flex; gap: 2px; height: 10px; }
.meter-seg { height: 100%; }
.meter-seg:first-child { border-radius: 999px 0 0 999px; }
.meter-seg:last-child { border-radius: 0 999px 999px 0; }
.meter-pin { position: absolute; top: -7px; width: 4px; height: 24px; border-radius: 2px;
  background: var(--ink); box-shadow: 0 0 0 2px #ffffff; transform: translateX(-2px); }
.meter-scale { position: relative; height: 1.3rem; margin-top: 0.4rem; color: var(--ink-2);
  font-size: 0.78rem; font-variant-numeric: tabular-nums; }
.meter-scale span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
.meter-scale span:first-child { transform: none; }
.meter-scale span:last-child { transform: translateX(-100%); }
.meter-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; color: var(--ink-2); font-size: 0.82rem;
  margin: 0.3rem 0 0 0; }
.meter-legend i { display: inline-block; width: 9px; height: 9px; border-radius: 50%;
  margin-right: 0.35rem; }

.compare { display: grid; grid-template-columns: 1fr 1fr; gap: 0.75rem; margin-top: 1.2rem; }
.tile { border: 1px solid var(--line); border-radius: 14px; padding: 0.85rem 1rem; background: #fbfcfe; }
.tile .label { color: var(--ink-2); font-size: 0.82rem; line-height: 1.35; }
.tile .value { color: var(--ink); font-size: 1.5rem; font-weight: 750; letter-spacing: -0.02em;
  margin-top: 0.2rem; }
.tile .note { color: var(--ink-2); font-size: 0.8rem; margin-top: 0.15rem; }
.fineprint { color: var(--ink-2); font-size: 0.82rem; line-height: 1.5; margin: 1.1rem 0 0 0; }

.notice { border: 1px solid var(--line); border-left: 4px solid var(--brand); border-radius: 12px;
  background: #f7f9fd; padding: 0.95rem 1.1rem; color: var(--ink); font-size: 0.96rem; line-height: 1.5; }
.notice strong { display: block; margin-bottom: 0.25rem; }

.section-title { color: var(--ink); font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em;
  margin: 2.4rem 0 0.2rem 0; }
.section-sub { color: var(--ink-2); font-size: 1rem; margin: 0 0 0.9rem 0; }
.chart-title { color: var(--ink); font-size: 1.02rem; font-weight: 700; margin: 0.2rem 0 0.1rem 0; }
.chart-sub { color: var(--ink-2); font-size: 0.9rem; margin: 0 0 0.2rem 0; line-height: 1.45; }

.steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.75rem;
  margin: 0.4rem 0 1rem 0; }
.step { border: 1px solid var(--line); border-radius: 14px; padding: 0.9rem 1rem; background: #fbfcfe; }
.step .n { color: var(--brand); font-weight: 800; font-size: 0.8rem; letter-spacing: 0.06em; }
.step .t { color: var(--ink); font-weight: 700; margin: 0.15rem 0; }
.step .d { color: var(--ink-2); font-size: 0.88rem; line-height: 1.45; }
.step .v { color: var(--ink); font-size: 1.3rem; font-weight: 750; margin-top: 0.4rem;
  font-variant-numeric: tabular-nums; }

.footer { border-top: 1px solid var(--line); margin-top: 2.5rem; padding-top: 1.2rem;
  color: var(--ink-2); font-size: 0.84rem; line-height: 1.55; }
.footer a { color: var(--brand); text-decoration: none; }
.footer .meta { margin-top: 0.6rem; }

[data-testid="stTabs"] button[role="tab"] p { font-size: 0.98rem; font-weight: 650; }
.stButton button, .stDownloadButton button { border-radius: 999px; font-weight: 650; }

@media (min-width: 641px) {
  [data-testid="stColumn"]:has(.st-key-result_card) { position: sticky; top: 1.25rem; align-self: flex-start; }
}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding: 1rem 0.9rem 2rem 0.9rem; }
  .hero { padding: 1.6rem 0 1.1rem 0; }
  .st-key-inputs_card, .st-key-result_card, .st-key-explain_card { padding: 1.1rem 1rem; border-radius: 16px; }
  .compare { grid-template-columns: 1fr; }
  .topbar a.hide-sm { display: none; }
}
</style>
"""

# ---------------------------------------------------------------------------
# State
# ---------------------------------------------------------------------------


def initialise_state() -> None:
    """Seed session state on first load."""

    for key, value in DEFAULT_INPUTS.items():
        st.session_state.setdefault(key, value)
    st.session_state.setdefault("unit", UNITS[0])
    st.session_state.setdefault("region", VALID_REGIONS[0])


def load_example(example: dict) -> None:
    """Copy an example profile into the form."""

    for key in DEFAULT_INPUTS:
        st.session_state[key] = example[key]
    st.session_state["diabetes"] = False
    st.session_state["existing_cvd"] = False
    _clear_cholesterol_widgets()


def _clear_cholesterol_widgets() -> None:
    """Drop the cholesterol sliders so they re-seed from the stored mmol/L values."""

    for name in ("tc", "hdl"):
        for unit in UNITS:
            st.session_state.pop(f"{name}_widget_{unit}", None)


def cholesterol_slider(
    label: str,
    name: str,
    limits: tuple[float, float],
    help_text: str,
) -> float:
    """Render a cholesterol slider in the chosen unit and return mmol/L.

    The value is stored in mmol/L under ``name``. The slider has one widget
    key per unit, seeded from the stored value.
    """

    unit = st.session_state["unit"]
    widget_key = f"{name}_widget_{unit}"
    low, high = limits

    if unit == "mmol/L":
        if widget_key not in st.session_state:
            st.session_state[widget_key] = round(min(max(st.session_state[name], low), high), 1)
        value = st.slider(
            f"{label} (mmol/L)", low, high, step=0.1, format="%.1f", key=widget_key, help=help_text
        )
        mmol = float(value)
    else:
        low_mg, high_mg = math.ceil(mmol_to_mgdl(low)), math.floor(mmol_to_mgdl(high))
        if widget_key not in st.session_state:
            seeded = round(mmol_to_mgdl(st.session_state[name]))
            st.session_state[widget_key] = min(max(seeded, low_mg), high_mg)
        value = st.slider(
            f"{label} (mg/dL)", low_mg, high_mg, step=1, key=widget_key, help=help_text
        )
        mmol = mgdl_to_mmol(float(value))

    st.session_state[name] = mmol
    return mmol


def format_cholesterol(mmol: float) -> str:
    """Format a cholesterol value in the chosen unit."""

    if st.session_state["unit"] == "mg/dL":
        return f"{mmol_to_mgdl(mmol):.0f} mg/dL"
    return f"{mmol:.1f} mmol/L"


# ---------------------------------------------------------------------------
# Page sections
# ---------------------------------------------------------------------------


def render_header() -> None:
    st.html(
        f"""
        <div class="topbar">
          <div class="brand"><span class="brand-mark"></span>Health Risk Calculator</div>
          <div style="display:flex; gap:1.3rem;">
            <a class="hide-sm" href="{MODEL_DOI_URL}" target="_blank" rel="noopener">The SCORE2 paper</a>
            <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">Source code</a>
          </div>
        </div>
        <div class="hero">
          <div class="eyebrow">10-year heart and stroke risk</div>
          <h1>See the estimate, and what moves it.</h1>
          <p>Enter six measurements. The calculator applies SCORE2, the model that European
          cardiology guidelines use for people aged 40 to 69, and shows how each number
          changes the result.</p>
          <div class="chips">
            <span class="chip">SCORE2, European Society of Cardiology 2021</span>
            <span class="chip">Checked against the published worked examples</span>
            <span class="chip">No account. Inputs are not saved.</span>
          </div>
        </div>
        """
    )


def render_inputs() -> HealthProfile:
    """Render the input form and return the profile it describes."""

    with st.container(key="inputs_card"):
        st.html(
            '<p class="card-title">Your measurements</p>'
            '<p class="card-sub">The result updates as you change them. '
            "Start from an example if you do not have your numbers to hand.</p>"
        )
        example_columns = st.columns(len(EXAMPLES))
        for column, example in zip(example_columns, EXAMPLES):
            column.button(
                example["label"],
                key=f"example_{example['label']}",
                on_click=load_example,
                args=(example,),
                width="stretch",
            )

        st.html('<p class="field-group">About you</p>')
        age = st.slider("Age", AGE_RANGE[0], AGE_RANGE[1], key="age")
        left, right = st.columns(2)
        with left:
            sex = st.radio(
                "Sex",
                VALID_SEX,
                key="sex",
                horizontal=True,
                help="SCORE2 has separate equations for women and men.",
            )
        with right:
            smoking = st.radio(
                "Smoking now",
                ("Non-smoker", "Smoker"),
                key="smoking",
                horizontal=True,
                help="SCORE2 compares current smokers with everyone else, so former smokers count as non-smokers.",
            )

        st.html('<p class="field-group">Blood pressure and cholesterol</p>')
        sbp = st.slider(
            "Systolic blood pressure (mmHg)",
            SBP_LIMITS[0],
            SBP_LIMITS[1],
            key="sbp",
            help="The upper of the two blood-pressure numbers, for example the 125 in 125/80.",
        )
        st.radio(
            "Cholesterol units",
            UNITS,
            key="unit",
            horizontal=True,
            on_change=_clear_cholesterol_widgets,
            help="UK laboratories report mmol/L. Many other countries report mg/dL.",
        )
        left, right = st.columns(2)
        with left:
            total_cholesterol = cholesterol_slider(
                "Total cholesterol",
                "tc",
                TOTAL_CHOLESTEROL_LIMITS,
                "Listed as total cholesterol on a lipid test result.",
            )
        with right:
            hdl_cholesterol = cholesterol_slider(
                "HDL cholesterol",
                "hdl",
                HDL_CHOLESTEROL_LIMITS,
                "Listed as HDL on a lipid test result. Higher values lower the estimate.",
            )

        st.html('<p class="field-group">Where you live</p>')
        region = st.selectbox(
            "Risk region",
            VALID_REGIONS,
            key="region",
            format_func=lambda name: REGION_LABELS[name],
            help=(
                "SCORE2 is calibrated to four groups of countries by their rate of "
                "cardiovascular death. The low-risk region is "
                + ", ".join(LOW_RISK_COUNTRIES)
                + ". The SCORE2 paper lists the region for every other country."
            ),
        )

        st.html('<p class="field-group">Does either of these apply?</p>')
        diabetes = st.checkbox("Diabetes", key="diabetes")
        existing_cvd = st.checkbox(
            "A previous heart attack, stroke or other cardiovascular disease",
            key="existing_cvd",
        )

    return HealthProfile(
        age=int(age),
        sex=sex,
        smoker=smoking == "Smoker",
        systolic_bp=float(sbp),
        total_cholesterol=float(total_cholesterol),
        hdl_cholesterol=float(hdl_cholesterol),
        region=region,
        diabetes=bool(diabetes),
        existing_cvd=bool(existing_cvd),
    )


def render_result(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    """Render the headline estimate."""

    colour = category_colour(result.category)
    people = round(result.risk_percent) if result.risk_percent >= 0.5 else 0
    dots = "".join(
        f'<span class="person{" on" if index < people else ""}"></span>' for index in range(100)
    )
    frequency = natural_frequency(result.risk_percent).lower()

    with st.container(key="result_card"):
        st.html(
            f"""
            <div class="result-label">Estimated 10-year risk</div>
            <div class="result-row">
              <div class="result-value">{result.risk_percent:.1f}%</div>
              <div class="pill"><span class="pill-dot" style="background:{colour};"></span>
                {html.escape(result.category)} for age {profile.age}</div>
            </div>
            <p class="result-text">Of 100 people with these measurements, {frequency} would be
            expected to have a heart attack or stroke in the next 10 years.</p>
            <div class="people" role="img"
                 aria-label="{people} of 100 people highlighted">{dots}</div>
            <p class="people-caption">Each dot is one person. Highlighted dots have an event within 10 years.</p>
            {meter_html(result)}
            <div class="compare">
              <div class="tile">
                <div class="label">Same age and sex, at reference levels</div>
                <div class="value">{result.reference_risk_percent:.1f}%</div>
                <div class="note">Non-smoker, {REFERENCE_LEVELS.systolic_bp:.0f} mmHg,
                  cholesterol {format_cholesterol(REFERENCE_LEVELS.total_cholesterol)}</div>
              </div>
              <div class="tile">
                <div class="label">This estimate compared with that reference</div>
                <div class="value">{result.relative_risk:.1f} times</div>
                <div class="note">{html.escape(relative_note(result))}</div>
              </div>
            </div>
            <p class="fineprint">An educational estimate for a group of similar people. It is not a
            diagnosis and does not replace a clinical assessment.</p>
            """
        )


def render_not_applicable(issues: list[str], title: str) -> None:
    """Explain why no estimate is shown."""

    items = "".join(f"<p style='margin:0.5rem 0 0 0;'>{html.escape(issue)}</p>" for issue in issues)
    with st.container(key="result_card"):
        st.html(
            f"""
            <div class="result-label">Estimated 10-year risk</div>
            <div class="notice" style="margin-top:0.8rem;">
              <strong>{html.escape(title)}</strong>{items}
            </div>
            <p class="fineprint">{html.escape(SCOPE_NOTE)}</p>
            """
        )


def meter_html(result: RiskAssessmentResult) -> str:
    """Return a three-segment scale showing where the estimate sits for this age."""

    high, very_high = result.category_thresholds
    scale_max = 2.0 * very_high
    position = min(result.risk_percent, scale_max) / scale_max * 100.0
    widths = (high, very_high - high, scale_max - very_high)
    segments = "".join(
        f'<div class="meter-seg" style="flex:{width}; background:{category["color"]};"></div>'
        for width, category in zip(widths, RISK_CATEGORIES)
    )
    legend = "".join(
        f'<span><i style="background:{category["color"]};"></i>{category["name"]}</span>'
        for category in RISK_CATEGORIES
    )
    return f"""
        <div class="meter" role="img"
             aria-label="Estimate {result.risk_percent:.1f} per cent. High from {high:g} per cent, very high from {very_high:g} per cent at this age.">
          <div class="meter-track">{segments}</div>
          <div class="meter-pin" style="left:{position:.2f}%;"></div>
        </div>
        <div class="meter-scale">
          <span style="left:0;">0%</span>
          <span style="left:{high / scale_max * 100:.2f}%;">{high:g}%</span>
          <span style="left:{very_high / scale_max * 100:.2f}%;">{very_high:g}%</span>
          <span style="left:100%;">{scale_max:g}%+</span>
        </div>
        <div class="meter-legend">{legend}</div>
    """


def relative_note(result: RiskAssessmentResult) -> str:
    drivers = result.top_drivers
    if not drivers:
        return "No input sits above its reference level."
    name = drivers[0].factor
    if not name.startswith("HDL"):
        name = name[0].lower() + name[1:]
    return f"Largest contribution: {name}"


def render_drivers(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    st.html(
        '<p class="chart-title">What each input adds to the estimate</p>'
        '<p class="chart-sub">Percentage points gained or lost when one input alone is moved to its '
        "reference level. Red bars raise the estimate and blue bars lower it.</p>"
    )
    st.plotly_chart(drivers_chart(result), width="stretch", theme=None, config={"displayModeBar": False})

    value_labels = {
        "Smoking": ("Current smoker" if profile.smoker else "Non-smoker", "Non-smoker"),
        "Systolic blood pressure": (
            f"{profile.systolic_bp:.0f} mmHg",
            f"{REFERENCE_LEVELS.systolic_bp:.0f} mmHg",
        ),
        "Total cholesterol": (
            format_cholesterol(profile.total_cholesterol),
            format_cholesterol(REFERENCE_LEVELS.total_cholesterol),
        ),
        "HDL cholesterol": (
            format_cholesterol(profile.hdl_cholesterol),
            format_cholesterol(REFERENCE_LEVELS.hdl_cholesterol),
        ),
    }
    table = pd.DataFrame(
        [
            {
                "Input": item.factor,
                "Your value": value_labels[item.factor][0],
                "Reference": value_labels[item.factor][1],
                "Multiplier": f"× {item.hazard_multiplier:.2f}",
                "Estimate with this at reference": f"{item.risk_if_reference:.1f}%",
            }
            for item in result.factor_contributions
        ]
    )
    st.dataframe(table, width="stretch", hide_index=True)
    st.caption(
        "The multipliers act on the underlying hazard and combine by multiplication, which is "
        "why the percentage points in the chart do not add up exactly to the gap between the "
        "estimate and the reference. Age and sex set the starting point and are the same for both."
    )


def drivers_chart(result: RiskAssessmentResult) -> go.Figure:
    """Signed bar per input. Names sit above the bars so the chart fits a phone."""

    items = sorted(result.factor_contributions, key=lambda item: item.risk_difference)
    values = [item.risk_difference for item in items]
    span = max(max(values), 0.0) - min(min(values), 0.0)
    span = max(span, 1.0)
    figure = go.Figure(
        go.Bar(
            x=values,
            y=[item.factor for item in items],
            orientation="h",
            width=0.34,
            marker=dict(
                color=[RAISES if value > 0 else LOWERS for value in values],
                cornerradius=4,
            ),
            text=[f"{value:+.1f}" for value in values],
            textposition="outside",
            textfont=dict(color=INK, size=13),
            cliponaxis=False,
            customdata=[[item.value_label, item.reference_label, item.risk_if_reference] for item in items],
            hovertemplate=(
                "<b>%{y}</b><br>%{customdata[0]} against %{customdata[1]}<br>"
                "%{x:+.2f} percentage points<br>"
                "Estimate at reference: %{customdata[2]:.1f}%<extra></extra>"
            ),
        )
    )
    for item in items:
        figure.add_annotation(
            xref="paper",
            x=0,
            y=item.factor,
            text=item.factor,
            showarrow=False,
            xanchor="left",
            yshift=22,
            bgcolor="#ffffff",
            borderpad=1,
            font=dict(color=INK, size=13),
        )
    figure.update_layout(
        height=64 * len(items) + 70,
        margin=dict(l=4, r=16, t=16, b=48),
        font=dict(family=CHART_FONT, color=INK_SECONDARY, size=13),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        showlegend=False,
        hoverlabel=dict(bgcolor="#ffffff", font=dict(family=CHART_FONT, color=INK)),
        xaxis=dict(
            title="Percentage points",
            range=[min(min(values), 0.0) - 0.16 * span, max(max(values), 0.0) + 0.16 * span],
            gridcolor=GRID,
            zeroline=True,
            zerolinecolor=AXIS,
            zerolinewidth=1,
            fixedrange=True,
        ),
        yaxis=dict(showticklabels=False, fixedrange=True),
    )
    return figure


def render_scenario(profile: HealthProfile, result: RiskAssessmentResult) -> ScenarioComparison | None:
    """Render the what-if controls and return the comparison if anything changed."""

    st.html(
        '<p class="chart-title">Change an input and compare</p>'
        '<p class="chart-sub">Set the levels you want to compare with. The sliders start at the '
        "current measurements.</p>"
    )
    # Keys depend on the baseline so the controls reset when the measurements change.
    token = abs(hash((profile, st.session_state["unit"])))
    controls, outcome = st.columns([1, 1], gap="large")

    with controls:
        if profile.smoker:
            scenario_smoker = not st.toggle("Stop smoking", key=f"sc_smoke_{token}")
        else:
            scenario_smoker = False
            st.caption("Smoking is already set to non-smoker.")
        scenario_sbp = st.slider(
            "Systolic blood pressure (mmHg)",
            SBP_LIMITS[0],
            SBP_LIMITS[1],
            value=int(profile.systolic_bp),
            key=f"sc_sbp_{token}",
        )
        scenario_total = _scenario_cholesterol(
            "Total cholesterol", profile.total_cholesterol, TOTAL_CHOLESTEROL_LIMITS, f"sc_tc_{token}"
        )
        scenario_hdl = _scenario_cholesterol(
            "HDL cholesterol", profile.hdl_cholesterol, HDL_CHOLESTEROL_LIMITS, f"sc_hdl_{token}"
        )

    scenario_profile = replace(
        profile,
        smoker=scenario_smoker,
        systolic_bp=float(scenario_sbp),
        total_cholesterol=scenario_total,
        hdl_cholesterol=scenario_hdl,
    )
    issues = validate_profile(scenario_profile)

    with outcome:
        if issues:
            st.html(
                '<div class="notice"><strong>This scenario cannot be scored</strong>'
                + " ".join(html.escape(issue) for issue in issues)
                + "</div>"
            )
            return None

        comparison = compare_scenario(profile, scenario_profile)
        changed = scenario_profile != profile
        delta = comparison.delta_risk
        if not changed:
            delta_text, delta_note = "No change", "Move a control to see the difference."
        else:
            delta_text = f"{delta:+.1f} points"
            delta_note = (
                f"{comparison.scenario_result.category} for age {profile.age}"
                if comparison.scenario_result.category != result.category
                else f"Still {result.category.lower()} for age {profile.age}"
            )
        st.html(
            f"""
            <div class="compare" style="margin-top:0;">
              <div class="tile"><div class="label">Current estimate</div>
                <div class="value">{result.risk_percent:.1f}%</div>
                <div class="note">{html.escape(result.category)} for age {profile.age}</div></div>
              <div class="tile"><div class="label">Scenario estimate</div>
                <div class="value">{comparison.scenario_result.risk_percent:.1f}%</div>
                <div class="note">{html.escape(delta_note)}</div></div>
            </div>
            <div class="tile" style="margin-top:0.75rem;">
              <div class="label">Difference</div>
              <div class="value">{delta_text}</div>
              <div class="note">Percentage points of 10-year risk</div>
            </div>
            <p class="fineprint">{html.escape(SCENARIO_NOTE)}</p>
            """
        )
    return comparison if changed else None


def _scenario_cholesterol(label: str, mmol: float, limits: tuple[float, float], key: str) -> float:
    """Render a scenario cholesterol slider in the chosen unit and return mmol/L."""

    low, high = limits
    if st.session_state["unit"] == "mmol/L":
        start = round(min(max(mmol, low), high), 1)
        return float(
            st.slider(f"{label} (mmol/L)", low, high, value=start, step=0.1, format="%.1f", key=key)
        )
    low_mg, high_mg = math.ceil(mmol_to_mgdl(low)), math.floor(mmol_to_mgdl(high))
    start_mg = min(max(round(mmol_to_mgdl(mmol)), low_mg), high_mg)
    value = st.slider(f"{label} (mg/dL)", low_mg, high_mg, value=start_mg, step=1, key=key)
    # Leave the value untouched until the slider moves, so an unchanged scenario equals the baseline.
    return mmol if value == start_mg else mgdl_to_mmol(float(value))


def render_age_curve(profile: HealthProfile) -> None:
    st.html(
        '<p class="chart-title">10-year risk for the same measurements at every age from 40 to 69</p>'
        '<p class="chart-sub">Age is the strongest input. The dashed lines are the ESC category '
        "thresholds, which step up at age 50.</p>"
    )
    st.plotly_chart(age_chart(profile), width="stretch", theme=None, config={"displayModeBar": False})
    st.caption(
        "Each point is the estimate for a person of that age with these measurements today. "
        "It is not a forecast of how one person's risk will change as they grow older."
    )


def age_chart(profile: HealthProfile) -> go.Figure:
    own = risk_by_age(profile)
    reference = risk_by_age(reference_profile(profile))
    ages = [age for age, _ in own]
    own_risks = [risk for _, risk in own]
    reference_risks = [risk for _, risk in reference]
    current = dict(own)[profile.age]
    top = max(max(own_risks), 11.0) * 1.1

    figure = go.Figure()
    for name, levels in (("High", (2.5, 5.0)), ("Very high", (7.5, 10.0))):
        figure.add_trace(
            go.Scatter(
                x=[40, 50, 69],
                y=[levels[0], levels[1], levels[1]],
                mode="lines",
                line=dict(color=INK_SECONDARY, width=1.5, dash="dash", shape="hv"),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        figure.add_annotation(
            x=69,
            y=levels[1],
            text=f"{name} from {levels[1]:g}%",
            showarrow=False,
            xanchor="right",
            yanchor="bottom",
            yshift=2,
            bgcolor="rgba(255,255,255,0.85)",
            font=dict(color=INK_SECONDARY, size=12),
        )
    figure.add_trace(
        go.Scatter(
            x=ages,
            y=reference_risks,
            name="Reference levels",
            legendrank=2,
            mode="lines",
            line=dict(color=SERIES_REFERENCE, width=2),
            hovertemplate="%{y:.1f}%<extra>Reference levels</extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=ages,
            y=own_risks,
            name="These measurements",
            legendrank=1,
            mode="lines",
            line=dict(color=SERIES_YOU, width=2),
            hovertemplate="%{y:.1f}%<extra>These measurements</extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[profile.age],
            y=[current],
            mode="markers",
            marker=dict(color=SERIES_YOU, size=12, line=dict(color="#ffffff", width=2)),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    figure.add_annotation(
        x=profile.age,
        y=current,
        text=f"<b>{current:.1f}%</b> at {profile.age}",
        showarrow=False,
        xanchor="right" if profile.age > 46 else "left",
        xshift=-10 if profile.age > 46 else 10,
        yshift=16,
        bgcolor="rgba(255,255,255,0.92)",
        borderpad=3,
        font=dict(color=INK, size=13),
    )
    figure.update_layout(
        height=380,
        margin=dict(l=48, r=16, t=40, b=48),
        font=dict(family=CHART_FONT, color=INK_SECONDARY, size=13),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#ffffff", font=dict(family=CHART_FONT, color=INK)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=INK)),
        xaxis=dict(
            title="Age",
            range=[39.5, 69.5],
            dtick=5,
            showgrid=False,
            linecolor=AXIS,
            fixedrange=True,
        ),
        yaxis=dict(
            range=[0, top],
            ticksuffix="%",
            gridcolor=GRID,
            zeroline=False,
            fixedrange=True,
        ),
    )
    return figure


def render_method(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    coefficients = COEFFICIENTS[profile.sex]
    scale1, scale2 = CALIBRATION[profile.region][profile.sex]
    age = (profile.age - AGE_CENTRE) / AGE_SCALE

    st.html(
        '<p class="chart-title">The calculation for these measurements</p>'
        '<p class="chart-sub">SCORE2 combines the inputs into one number, converts it to a 10-year '
        "risk, then adjusts that risk to the rate of cardiovascular disease in the region.</p>"
        f"""
        <div class="steps">
          <div class="step"><div class="n">STEP 1</div><div class="t">Linear predictor</div>
            <div class="d">Weighted sum of the inputs, using the equation for {"women" if profile.sex == "Female" else "men"}.</div>
            <div class="v">{result.linear_predictor:+.3f}</div></div>
          <div class="step"><div class="n">STEP 2</div><div class="t">Risk before calibration</div>
            <div class="d">1 &minus; {coefficients.baseline_survival}<sup>exp(predictor)</sup></div>
            <div class="v">{result.uncalibrated_risk_percent:.2f}%</div></div>
          <div class="step"><div class="n">STEP 3</div><div class="t">Regional calibration</div>
            <div class="d">{html.escape(REGION_LABELS[profile.region])}: scales {scale1} and {scale2}.</div>
            <div class="v">{result.risk_percent:.2f}%</div></div>
        </div>
        """
    )

    st.latex(
        r"\mathrm{lp} = \beta_{\mathrm{age}}\,a + \sum_i \left(\beta_i + \beta_{i,\mathrm{age}}\,a\right) x_i,"
        r"\qquad a = \frac{\mathrm{age} - 60}{5}"
    )
    st.latex(
        r"r_{\mathrm{uncal}} = 1 - S_0^{\exp(\mathrm{lp})},\qquad "
        r"r = 1 - \exp\!\left[-\exp\!\left(s_1 + s_2 \ln\!\left(-\ln\left(1 - r_{\mathrm{uncal}}\right)\right)\right)\right]"
    )

    rows = [
        ("Age", "(age − 60) / 5", age, coefficients.age, 0.0),
        ("Smoking", "1 if current smoker", 1.0 if profile.smoker else 0.0, coefficients.smoking, coefficients.smoking_age),
        ("Systolic blood pressure", "(SBP − 120) / 20", (profile.systolic_bp - 120.0) / 20.0, coefficients.sbp, coefficients.sbp_age),
        ("Total cholesterol", "TC − 6", profile.total_cholesterol - 6.0, coefficients.total_cholesterol, coefficients.total_cholesterol_age),
        ("HDL cholesterol", "(HDL − 1.3) / 0.5", (profile.hdl_cholesterol - 1.3) / 0.5, coefficients.hdl_cholesterol, coefficients.hdl_cholesterol_age),
    ]
    working = pd.DataFrame(
        [
            {
                "Input": name,
                "Transformed as": transform,
                "x": f"{value:+.2f}",
                "β": f"{beta:+.4f}",
                "β with age": f"{interaction:+.4f}" if name != "Age" else "not used",
                "Term": f"{(beta + interaction * age) * value:+.4f}",
            }
            for name, transform, value, beta, interaction in rows
        ]
    )
    st.dataframe(working, width="stretch", hide_index=True)
    st.caption(
        f"The terms sum to the linear predictor, {result.linear_predictor:+.3f}. Cholesterol is in mmol/L. "
        "Because the calibrated model is linear in the predictor on the complementary log-log scale, "
        "each input's term is an exact additive share of the difference from the reference person."
    )

    st.html('<p class="chart-title" style="margin-top:1.2rem;">Where the model comes from</p>')
    st.markdown(
        "SCORE2 was derived from 45 cohorts in 13 countries, covering 677,684 people and 30,121 "
        "cardiovascular events, and recalibrated to four European risk regions using national "
        "mortality data. It estimates the 10-year risk of a first fatal or non-fatal heart attack "
        f"or stroke. [{MODEL_CITATION}]({MODEL_DOI_URL})"
    )
    st.html('<p class="chart-title" style="margin-top:1.2rem;">What it does not cover</p>')
    st.markdown(
        f"{SCOPE_NOTE} The equation does not use family history, ethnicity, body weight or kidney "
        "function. Clinicians weigh those separately when they interpret a score.\n\n"
        f"The reference person used for comparison on this page is a non-smoker with systolic blood "
        f"pressure {REFERENCE_LEVELS.systolic_bp:.0f} mmHg, total cholesterol "
        f"{REFERENCE_LEVELS.total_cholesterol:.1f} mmol/L and HDL cholesterol "
        f"{REFERENCE_LEVELS.hdl_cholesterol:.1f} mmol/L. That choice belongs to this app and is not part of SCORE2."
    )


@st.cache_data(show_spinner=False, max_entries=64)
def build_exports(profile: HealthProfile, scenario_profile: HealthProfile | None) -> tuple[bytes, str]:
    """Build the PDF and CSV for a profile and an optional scenario."""

    result = score_profile(profile)
    scenario = compare_scenario(profile, scenario_profile) if scenario_profile is not None else None
    return (
        generate_pdf_report(profile, result, scenario),
        generate_csv_export(profile, result, scenario),
    )


def render_downloads(profile: HealthProfile, scenario: ScenarioComparison | None) -> None:
    st.html(
        '<p class="chart-title">Keep a copy</p>'
        '<p class="chart-sub">The PDF holds the inputs, the estimate, the contribution of each input and '
        "any scenario set on the previous tab. The CSV holds the same values in one row.</p>"
    )
    pdf_bytes, csv_text = build_exports(profile, scenario.scenario_profile if scenario else None)
    left, right, _ = st.columns([1, 1, 2])
    left.download_button(
        "Download PDF",
        data=pdf_bytes,
        file_name="score2_estimate.pdf",
        mime="application/pdf",
        type="primary",
        width="stretch",
    )
    right.download_button(
        "Download CSV",
        data=csv_text,
        file_name="score2_estimate.csv",
        mime="text/csv",
        width="stretch",
    )


def render_footer() -> None:
    st.html(
        f"""
        <div class="footer">
          {html.escape(DISCLAIMER_TEXT)}
          <div class="meta">Version {MODEL_VERSION} ·
            <a href="{MODEL_DOI_URL}" target="_blank" rel="noopener">SCORE2 paper</a> ·
            <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">Source code (MIT licence)</a>
          </div>
        </div>
        """
    )


def category_colour(category_name: str) -> str:
    for category in RISK_CATEGORIES:
        if category["name"] == category_name:
            return str(category["color"])
    return INK_SECONDARY


def main() -> None:
    initialise_state()
    st.html(CSS)
    render_header()

    form_column, result_column = st.columns([1, 1], gap="large")
    with form_column:
        profile = render_inputs()

    input_issues = validate_profile(profile)
    scope_issues = applicability_issues(profile)

    with result_column:
        if input_issues:
            render_not_applicable(input_issues, "These measurements cannot be scored")
        elif scope_issues:
            render_not_applicable(scope_issues, "SCORE2 does not apply to this profile")
        else:
            result = score_profile(profile)
            render_result(profile, result)

    if not input_issues and not scope_issues:
        st.html(
            '<p class="section-title">Understand the estimate</p>'
            '<p class="section-sub">Where it comes from, what changes it, and how it was calculated.</p>'
        )
        with st.container(key="explain_card"):
            drivers_tab, scenario_tab, age_tab, method_tab, download_tab = st.tabs(
                ["What drives it", "What if", "Across ages", "How it works", "Download"]
            )
            with drivers_tab:
                render_drivers(profile, result)
            with scenario_tab:
                scenario = render_scenario(profile, result)
            with age_tab:
                render_age_curve(profile)
            with method_tab:
                render_method(profile, result)
            with download_tab:
                render_downloads(profile, scenario)

    render_footer()


if __name__ == "__main__":
    main()
