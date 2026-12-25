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
    COUNTRIES,
    COUNTRY_REGIONS,
    DEFAULT_COUNTRY,
    OTHER_COUNTRY,
    MODEL_CITATION,
    MODEL_DOI_URL,
    MODEL_VERSION,
    REFERENCE_LEVELS,
    REGION_GROUPS,
    REGION_LABELS,
    REPOSITORY_URL,
    RISK_CATEGORIES,
    SCENARIO_NOTE,
    SCOPE_NOTE,
    VALID_REGIONS,
    VALID_SEX,
)
from health_risk.models import HealthProfile, RiskAssessmentResult, ScenarioComparison
from health_risk.report_generator import generate_csv_export, generate_pdf_report
from health_risk.risk_engine import (
    compare_scenario,
    reference_profile,
    risk_by_age,
    score_profile,
    ten_year_risk,
)
from health_risk.validation import (
    applicability_issues,
    mgdl_to_mmol,
    mmol_to_mgdl,
    validate_profile,
)

st.set_page_config(
    page_title="Health Risk Calculator | Your 10-year heart and stroke risk",
    page_icon=":material/monitor_heart:",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# Chart colours. Series colours are separate from the status colours used for
# the risk category.
INK = "#0f1c33"
INK_SECONDARY = "#55627a"
GRID = "#e7e9ee"
AXIS = "#c2c7d0"
SERIES_YOU = "#257de0"
SERIES_REFERENCE = "#8a93a3"
CHART_FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

UNITS = ("mmol/L", "mg/dL")

# Slider limits for the form. They sit inside the engine's validation ranges.
SBP_LIMITS = (90, 200)
TOTAL_CHOLESTEROL_LIMITS = (2.5, 10.0)
HDL_CHOLESTEROL_LIMITS = (0.5, 3.0)

DEFAULT_INPUTS = {
    "age": 50,
    "sex": "Female",
    "smoking": "No",
    "sbp": 125,
    "tc": 5.2,
    "hdl": 1.4,
}

EXAMPLES = (
    {"label": "45, non-smoker", "age": 45, "sex": "Female", "smoking": "No", "sbp": 118, "tc": 4.8, "hdl": 1.6},
    {"label": "50, smoker", "age": 50, "sex": "Male", "smoking": "Yes", "sbp": 140, "tc": 6.3, "hdl": 1.4},
    {"label": "62, high blood pressure", "age": 62, "sex": "Male", "smoking": "No", "sbp": 158, "tc": 6.4, "hdl": 1.1},
)

NHS_LINKS = {
    "health_check": "https://www.nhs.uk/tests-and-treatments/nhs-health-check/",
    "smoking": "https://www.nhs.uk/better-health/quit-smoking/",
    "blood_pressure": "https://www.nhs.uk/conditions/high-blood-pressure/",
    "cholesterol": "https://www.nhs.uk/conditions/high-cholesterol/",
}

FACTOR_ICONS = {
    "Smoking": "smoking_rooms",
    "Systolic blood pressure": "monitor_heart",
    "Total cholesterol": "water_drop",
    "HDL cholesterol": "shield",
}

FACTOR_TITLES = {
    "Smoking": "Smoking",
    "Systolic blood pressure": "Blood pressure",
    "Total cholesterol": "Total cholesterol",
    "HDL cholesterol": "HDL cholesterol",
}

CATEGORY_MESSAGES = {
    "Low to moderate": (
        "This is in the low to moderate range for your age.",
        "Keeping your blood pressure and cholesterol in check, and not smoking, helps it stay there.",
    ),
    "High": (
        "This is in the high range for your age.",
        "It is worth talking to your GP or pharmacist, who can look at your full picture.",
    ),
    "Very high": (
        "This is in the very high range for your age.",
        "It is worth talking to your GP soon. They can look at your full picture and your options.",
    ),
}

CSS = """
<style>
:root {
  --navy: #0a1f44;
  --blue: #1b64be;
  --blue-bright: #3d8bf2;
  --ink: #0f1c33;
  --ink-2: #55627a;
  --line: rgba(15, 28, 51, 0.10);
  --tint: #f3f6fb;
  --card: #ffffff;
  --gutter: clamp(1.1rem, 6vw, 7.5rem);
  --shadow: 0 1px 2px rgba(15, 28, 51, 0.05), 0 12px 32px rgba(15, 28, 51, 0.08);
}

/* Page frame: full width, sections carry their own padding. */
.stApp { background: #ffffff; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] { max-width: 100%; padding: 0; }
[data-testid="stMain"] { scroll-behavior: smooth; }
#MainMenu, footer { visibility: hidden; }
.st-key-page { gap: 0; }
.st-key-sec_hero, .st-key-sec_check, .st-key-sec_factors, .st-key-sec_actions,
.st-key-sec_age, .st-key-sec_how, .st-key-sec_faq, .st-key-sec_footer {
  padding: clamp(2.5rem, 5vw, 4.5rem) var(--gutter);
}
.st-key-sec_check, .st-key-sec_actions, .st-key-sec_how { background: var(--tint); }

.ms {
  font-family: "Material Symbols Rounded"; font-weight: normal; font-style: normal;
  font-size: 24px; line-height: 1; letter-spacing: normal; text-transform: none;
  display: inline-block; white-space: nowrap; direction: ltr;
  font-feature-settings: "liga"; -webkit-font-smoothing: antialiased;
}

/* Hero. The top padding keeps the navigation below the toolbar that Streamlit Community Cloud
   lays over the top of the page; links under that toolbar cannot be clicked. */
.st-key-sec_hero {
  padding-top: 4.5rem;
  padding-bottom: clamp(3rem, 6vw, 5.5rem);
  color: #ffffff;
  background:
    url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 900 160' fill='none'%3E%3Cpath d='M0 100h250l22-14 18 14h40l16-78 22 140 20-62h50l22-18 24 18h376' stroke='white' stroke-opacity='0.16' stroke-width='3' stroke-linecap='round' stroke-linejoin='round'/%3E%3C/svg%3E") no-repeat right bottom / min(900px, 90%) auto,
    radial-gradient(900px 500px at 85% 0%, rgba(61, 139, 242, 0.55), transparent 60%),
    linear-gradient(135deg, #0a1f44 0%, #10336e 55%, #1b64be 100%);
}
.nav { display: flex; align-items: center; justify-content: space-between; gap: 1rem; }
.brand { display: flex; align-items: center; gap: 0.65rem; font-weight: 700; font-size: 1.12rem;
  letter-spacing: -0.01em; color: #ffffff; }
.brand-mark { width: 38px; height: 38px; border-radius: 11px; background: #ffffff;
  display: grid; place-items: center; color: var(--blue); }
.nav-links { display: flex; align-items: center; gap: 1.6rem; }
.nav-links a { color: rgba(255, 255, 255, 0.86); text-decoration: none; font-weight: 600; font-size: 0.98rem;
  white-space: nowrap; }
.nav-links a:hover { color: #ffffff; }
.nav-links a.nav-cta { background: rgba(255, 255, 255, 0.14); border: 1px solid rgba(255, 255, 255, 0.35);
  padding: 0.45rem 1rem; border-radius: 999px; color: #ffffff; }

.hero { display: grid; grid-template-columns: minmax(0, 1.25fr) minmax(0, 1fr); gap: clamp(2rem, 5vw, 5rem);
  align-items: center; margin-top: clamp(2.2rem, 5vw, 4.5rem); }
.hero-tag { display: inline-flex; align-items: center; gap: 0.5rem; background: rgba(255, 255, 255, 0.13);
  border: 1px solid rgba(255, 255, 255, 0.28); border-radius: 999px; padding: 0.38rem 0.95rem;
  font-size: 0.9rem; font-weight: 600; }
.hero h1 { color: #ffffff; font-size: clamp(2.3rem, 4.6vw, 4.1rem); line-height: 1.05; letter-spacing: -0.035em;
  font-weight: 800; margin: 1.1rem 0 1.1rem 0; padding: 0; max-width: 15em; }
.hero p.lead { color: rgba(255, 255, 255, 0.88); font-size: clamp(1.08rem, 1.5vw, 1.32rem); line-height: 1.55;
  margin: 0; max-width: 34em; }
.hero-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 1rem 1.4rem; margin-top: 1.9rem; }
a.cta { display: inline-flex; align-items: center; gap: 0.5rem; background: #ffffff; color: var(--navy);
  font-weight: 750; font-size: 1.08rem; padding: 0.9rem 1.6rem; border-radius: 999px; text-decoration: none;
  box-shadow: 0 10px 30px rgba(3, 12, 33, 0.35); }
a.cta:hover { background: #eaf2ff; color: var(--navy); }
a.ghost { color: #ffffff; font-weight: 650; text-decoration: none; border-bottom: 2px solid rgba(255, 255, 255, 0.45); }
.trust { display: flex; flex-wrap: wrap; gap: 0.6rem 1.6rem; margin-top: 2.2rem; color: rgba(255, 255, 255, 0.86);
  font-size: 0.95rem; }
.trust span { display: inline-flex; align-items: center; gap: 0.45rem; }
.trust .ms { font-size: 20px; color: #9cc6ff; }

.hero-panel { background: rgba(255, 255, 255, 0.10); border: 1px solid rgba(255, 255, 255, 0.24);
  border-radius: 24px; padding: clamp(1.3rem, 2.4vw, 2rem); backdrop-filter: blur(6px); }
.hero-panel .panel-title { font-size: 0.8rem; font-weight: 700; letter-spacing: 0.09em; text-transform: uppercase;
  color: #9cc6ff; margin-bottom: 0.9rem; }
.hero-item { display: flex; gap: 0.95rem; align-items: flex-start; padding: 0.85rem 0;
  border-top: 1px solid rgba(255, 255, 255, 0.16); }
.hero-item:first-of-type { border-top: 0; }
.hero-item .ms { background: #ffffff; color: var(--blue); border-radius: 12px; padding: 9px; font-size: 22px; }
.hero-item b { display: block; font-size: 1.08rem; color: #ffffff; }
.hero-item span.t { color: rgba(255, 255, 255, 0.8); font-size: 0.96rem; line-height: 1.45; }

/* Section headings */
.sec-head { max-width: 52rem; margin-bottom: 1.6rem; }
.eyebrow { color: var(--blue); font-weight: 750; font-size: 0.8rem; letter-spacing: 0.09em; text-transform: uppercase; }
.sec-head h2 { color: var(--ink); font-size: clamp(1.7rem, 3vw, 2.5rem); font-weight: 800; letter-spacing: -0.03em;
  line-height: 1.12; margin: 0.35rem 0 0.5rem 0; padding: 0; }
.sec-head p { color: var(--ink-2); font-size: 1.1rem; line-height: 1.55; margin: 0; }

/* Cards */
.st-key-inputs_card, .st-key-result_card, .st-key-age_card, .st-key-whatif_card {
  background: var(--card); border: 1px solid var(--line); border-radius: 22px;
  padding: clamp(1.2rem, 2vw, 1.9rem); box-shadow: var(--shadow);
}
.card-title { color: var(--ink); font-size: 1.2rem; font-weight: 750; margin: 0 0 0.15rem 0; }
.card-sub { color: var(--ink-2); font-size: 0.96rem; margin: 0; line-height: 1.5; }
.card-sub a, .hint a { color: var(--blue); font-weight: 600; text-decoration: none; }
.hint { color: var(--ink-2); font-size: 0.9rem; line-height: 1.5; margin: 0;
  background: var(--tint); border-radius: 12px; padding: 0.7rem 0.9rem; }
[data-testid="stWidgetLabel"] p { font-weight: 650; color: var(--ink); font-size: 1rem; }

/* Result */
.result-label { color: var(--ink-2); font-size: 0.8rem; font-weight: 750; letter-spacing: 0.09em; text-transform: uppercase; }
.result-row { display: flex; align-items: flex-end; flex-wrap: wrap; gap: 0.9rem; margin: 0.3rem 0 0.2rem 0; }
.result-value { color: var(--ink); font-size: clamp(3.6rem, 7vw, 5.4rem); font-weight: 800; line-height: 0.95;
  letter-spacing: -0.045em; }
.pill { display: inline-flex; align-items: center; gap: 0.5rem; border-radius: 999px; padding: 0.42rem 0.95rem;
  font-size: 0.95rem; font-weight: 750; color: var(--ink); margin-bottom: 0.6rem; }
.pill-dot { width: 11px; height: 11px; border-radius: 50%; }
.result-headline { color: var(--ink); font-size: 1.22rem; font-weight: 750; line-height: 1.35; margin: 0.9rem 0 0.3rem 0; }
.result-text { color: var(--ink-2); font-size: 1.02rem; line-height: 1.55; margin: 0 0 1rem 0; }
.people { display: grid; grid-template-columns: repeat(20, 1fr); gap: 5px; max-width: 460px; margin: 0.2rem 0 0.45rem 0; }
.person { aspect-ratio: 1; border-radius: 50%; background: #e3e8f0; }
.person.on { background: var(--blue); }
.people-caption { color: var(--ink-2); font-size: 0.86rem; margin: 0 0 1.1rem 0; }

.meter { position: relative; margin: 1.4rem 0 0.2rem 0; }
.meter-track { display: flex; gap: 2px; height: 12px; }
.meter-seg { height: 100%; }
.meter-seg:first-child { border-radius: 999px 0 0 999px; }
.meter-seg:last-child { border-radius: 0 999px 999px 0; }
.meter-pin { position: absolute; top: -7px; width: 5px; height: 26px; border-radius: 3px; background: var(--ink);
  box-shadow: 0 0 0 2px #ffffff; transform: translateX(-2px); }
.meter-scale { position: relative; height: 1.3rem; margin-top: 0.4rem; color: var(--ink-2); font-size: 0.8rem;
  font-variant-numeric: tabular-nums; }
.meter-scale span { position: absolute; transform: translateX(-50%); white-space: nowrap; }
.meter-scale span:first-child { transform: none; }
.meter-scale span:last-child { transform: translateX(-100%); }
.meter-legend { display: flex; flex-wrap: wrap; gap: 0.3rem 1rem; color: var(--ink-2); font-size: 0.84rem; margin: 0.3rem 0 0 0; }
.meter-legend i { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin-right: 0.35rem; }

.versus { margin-top: 1.4rem; border-top: 1px solid var(--line); padding-top: 1.1rem; }
.versus-row { display: grid; grid-template-columns: minmax(8.5rem, 1.1fr) 3fr auto; align-items: center; gap: 0.8rem;
  margin: 0.45rem 0; color: var(--ink); font-size: 0.95rem; }
.versus-row .bar { height: 12px; border-radius: 0 6px 6px 0; }
.versus-row b { font-variant-numeric: tabular-nums; font-size: 1.02rem; }
.versus-note { color: var(--ink-2); font-size: 0.86rem; margin: 0.5rem 0 0 0; line-height: 1.5; }
.next-step { display: flex; gap: 0.7rem; align-items: flex-start; background: var(--tint); border-radius: 14px;
  padding: 0.85rem 1rem; margin-top: 1.2rem; color: var(--ink); font-size: 0.98rem; line-height: 1.5; }
.next-step .ms { color: var(--blue); }
.fineprint { color: var(--ink-2); font-size: 0.84rem; line-height: 1.5; margin: 1rem 0 0 0; }
.notice { border: 1px solid var(--line); border-left: 4px solid var(--blue); border-radius: 12px;
  background: var(--tint); padding: 0.95rem 1.1rem; color: var(--ink); font-size: 1rem; line-height: 1.5; }
.notice strong { display: block; margin-bottom: 0.25rem; }

/* Factor and action cards */
.grid { display: grid; gap: 1rem; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); }
.fcard { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.25rem 1.3rem;
  box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 0.45rem; }
.fcard-top { display: flex; align-items: center; justify-content: space-between; gap: 0.6rem; }
.fcard .icon { width: 44px; height: 44px; border-radius: 13px; background: var(--tint); color: var(--blue);
  display: grid; place-items: center; }
.chip { border-radius: 999px; padding: 0.24rem 0.7rem; font-size: 0.8rem; font-weight: 750; white-space: nowrap; }
.chip.up { background: #fdecec; color: #a4262c; }
.chip.ok { background: #e7f6ea; color: #0b6b1f; }
.chip.base { background: var(--tint); color: var(--ink-2); }
.fcard .name { color: var(--ink-2); font-size: 0.92rem; font-weight: 650; margin-top: 0.3rem; }
.fcard .val { color: var(--ink); font-size: 1.75rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.1; }
.fcard .effect { color: var(--ink); font-size: 0.98rem; line-height: 1.45; }
.fcard .ideal { color: var(--ink-2); font-size: 0.86rem; }
.fbar { height: 8px; border-radius: 999px; background: #edf0f5; overflow: hidden; margin: 0.25rem 0 0.1rem 0; }
.fbar i { display: block; height: 100%; border-radius: 999px; }

.acard { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.3rem 1.35rem;
  box-shadow: var(--shadow); display: flex; flex-direction: column; gap: 0.5rem; }
.acard.total { background: var(--navy); color: #ffffff; border-color: var(--navy); }
.acard .icon { width: 44px; height: 44px; border-radius: 13px; background: #e7f6ea; color: #0b6b1f;
  display: grid; place-items: center; }
.acard.total .icon { background: rgba(255, 255, 255, 0.14); color: #ffffff; }
.acard .title { font-size: 1.15rem; font-weight: 750; color: var(--ink); margin-top: 0.3rem; }
.acard .detail { color: var(--ink-2); font-size: 0.93rem; line-height: 1.45; }
.acard .move { display: flex; align-items: baseline; gap: 0.55rem; font-variant-numeric: tabular-nums; margin-top: 0.2rem; }
.acard .move .from { color: var(--ink-2); font-size: 1.15rem; font-weight: 650; text-decoration: line-through; }
.acard .move .to { color: var(--ink); font-size: 2rem; font-weight: 800; letter-spacing: -0.02em; }
.acard .saving { color: #0b6b1f; font-weight: 750; font-size: 0.95rem; }
.acard a { color: var(--blue); font-weight: 650; text-decoration: none; font-size: 0.93rem; margin-top: auto; padding-top: 0.4rem; }
.acard.total .title, .acard.total .move .to { color: #ffffff; }
.acard.total .detail, .acard.total .move .from { color: rgba(255, 255, 255, 0.78); }
.acard.total .saving { color: #8fe3a2; }

.tile-row { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0.75rem; }
.tile { border: 1px solid var(--line); border-radius: 14px; padding: 0.85rem 1rem; background: #fbfcfe; }
.tile .label { color: var(--ink-2); font-size: 0.84rem; line-height: 1.35; }
.tile .value { color: var(--ink); font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em; margin-top: 0.2rem; }
.tile .note { color: var(--ink-2); font-size: 0.82rem; margin-top: 0.15rem; }

.side-note { background: var(--tint); border-radius: 20px; padding: 1.4rem 1.5rem; color: var(--ink); line-height: 1.55; }
.side-note h3 { font-size: 1.15rem; font-weight: 750; margin: 0 0 0.5rem 0; padding: 0; color: var(--ink); }
.side-note p { margin: 0 0 0.8rem 0; color: var(--ink-2); font-size: 0.98rem; }
.side-note table { width: 100%; border-collapse: collapse; font-size: 0.93rem; }
.side-note td, .side-note th { text-align: left; padding: 0.4rem 0.3rem; border-top: 1px solid var(--line); color: var(--ink); }
.side-note th { color: var(--ink-2); font-weight: 650; border-top: 0; }

.steps { display: grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap: 1rem; margin-bottom: 1.4rem; }
.step { background: #ffffff; border: 1px solid var(--line); border-radius: 20px; padding: 1.3rem 1.4rem; box-shadow: var(--shadow); }
.step .n { width: 36px; height: 36px; border-radius: 50%; background: var(--blue); color: #ffffff; font-weight: 800;
  display: grid; place-items: center; }
.step .t { color: var(--ink); font-weight: 750; font-size: 1.12rem; margin: 0.7rem 0 0.3rem 0; }
.step .d { color: var(--ink-2); font-size: 0.97rem; line-height: 1.5; }
.calc { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 0.75rem; margin: 0.4rem 0 1rem 0; }
.calc .v { color: var(--ink); font-size: 1.3rem; font-weight: 750; margin-top: 0.4rem; font-variant-numeric: tabular-nums; }
.sub-title { color: var(--ink); font-size: 1.05rem; font-weight: 750; margin: 0.6rem 0 0.2rem 0; }

/* Footer */
.st-key-sec_footer { background: var(--navy); color: rgba(255, 255, 255, 0.8); padding-top: 2.6rem; padding-bottom: 2.6rem; }
.footer { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 2fr); gap: 2rem; font-size: 0.92rem; line-height: 1.6; }
.footer .brand { margin-bottom: 0.6rem; }
.footer a { color: #9cc6ff; text-decoration: none; }
.footer .meta { margin-top: 0.7rem; color: rgba(255, 255, 255, 0.65); }

.stButton button, .stDownloadButton button { border-radius: 999px; font-weight: 650; }
[data-testid="stExpander"] details { border-radius: 16px; background: #ffffff; border: 1px solid var(--line); }
[data-testid="stExpander"] summary p { font-weight: 700; font-size: 1.04rem; color: var(--ink); }
.anchor { scroll-margin-top: 1rem; }
.example-note { display: flex; gap: 0.5rem; align-items: center; background: #fff7e6; color: #6b4a00;
  border-radius: 10px; padding: 0.5rem 0.75rem; font-size: 0.9rem; font-weight: 600; margin-bottom: 0.9rem; }
.example-note .ms { font-size: 20px; }
.mobile-bar { display: none; }

@media (min-width: 900px) {
  [data-testid="stColumn"]:has(.st-key-result_card) { position: sticky; top: 1.25rem; align-self: flex-start; }
}
@media (max-width: 900px) {
  .hero { grid-template-columns: 1fr; }
  .footer { grid-template-columns: 1fr; }
  .nav-links a.hide-sm { display: none; }
  .mobile-bar { display: flex; position: fixed; left: 0; right: 0; bottom: 0; z-index: 1000;
    align-items: center; justify-content: space-between; gap: 0.8rem; padding: 0.6rem 1.1rem;
    background: var(--navy); color: #ffffff; box-shadow: 0 -6px 20px rgba(3, 12, 33, 0.25); }
  .mobile-bar .mb-label { font-size: 0.72rem; letter-spacing: 0.08em; text-transform: uppercase;
    color: rgba(255, 255, 255, 0.7); display: block; }
  .mobile-bar b { font-size: 1.35rem; font-weight: 800; letter-spacing: -0.02em; }
  .mobile-bar .mb-cat { font-size: 0.85rem; color: rgba(255, 255, 255, 0.85); margin-left: 0.4rem; }
  .mobile-bar a { color: var(--navy); background: #ffffff; border-radius: 999px; padding: 0.4rem 0.9rem;
    font-weight: 700; font-size: 0.88rem; text-decoration: none; white-space: nowrap; }
  .st-key-sec_footer { padding-bottom: 6rem; }
}
@media (max-width: 640px) {
  .st-key-sec_hero { padding-top: 3.75rem; }
  .nav-links a.nav-cta { display: none; }
  .versus-row { grid-template-columns: 1fr auto; }
  .versus-row .bar-wrap { grid-column: 1 / -1; order: 3; }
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
    st.session_state.setdefault("country", DEFAULT_COUNTRY)
    st.session_state.setdefault("region", COUNTRY_REGIONS[DEFAULT_COUNTRY])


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


def icon(name: str) -> str:
    """Return a Material Symbols icon as an HTML span."""

    return f'<span class="ms" aria-hidden="true">{name}</span>'


def section_head(eyebrow: str, title: str, text: str, anchor: str = "") -> None:
    anchor_attr = f' id="{anchor}"' if anchor else ""
    st.html(
        f"""
        <div class="sec-head anchor"{anchor_attr}>
          <div class="eyebrow">{html.escape(eyebrow)}</div>
          <h2>{html.escape(title)}</h2>
          <p>{html.escape(text)}</p>
        </div>
        """
    )


# ---------------------------------------------------------------------------
# Hero
# ---------------------------------------------------------------------------


def render_hero() -> None:
    with st.container(key="sec_hero"):
        st.html(
            f"""
            <div class="nav">
              <div class="brand"><span class="brand-mark">{icon("monitor_heart")}</span>Health Risk Calculator</div>
              <div class="nav-links">
                <a class="hide-sm" href="#how">How it works</a>
                <a class="hide-sm" href="#faq">Questions</a>
                <a class="nav-cta" href="#check">Check my risk</a>
              </div>
            </div>
            <div class="hero">
              <div>
                <span class="hero-tag">Free &middot; About a minute &middot; No sign-up</span>
                <h1>What is your risk of a heart attack or stroke?</h1>
                <p class="lead">Answer six questions to see your risk over the next 10 years, what is
                driving it and what would bring it down.</p>
                <div class="hero-actions">
                  <a class="cta" href="#check">Check my risk {icon("arrow_downward")}</a>
                  <a class="ghost" href="#how">How it works</a>
                </div>
                <div class="trust">
                  <span>{icon("verified")}Uses SCORE2, the model in European cardiology guidelines</span>
                  <span>{icon("person")}For ages 40 to 69</span>
                  <span>{icon("lock")}Your answers are not stored</span>
                </div>
              </div>
              <div class="hero-panel">
                <div class="panel-title">What you will see</div>
                <div class="hero-item">{icon("favorite")}
                  <div><b>Your 10-year risk</b>
                  <span class="t">One clear percentage, and how it compares for your age.</span></div></div>
                <div class="hero-item">{icon("insights")}
                  <div><b>What is behind it</b>
                  <span class="t">How smoking, blood pressure and cholesterol each move your number.</span></div></div>
                <div class="hero-item">{icon("trending_down")}
                  <div><b>What would bring it down</b>
                  <span class="t">The difference each change would make, and where to get help.</span></div></div>
              </div>
            </div>
            """
        )


# ---------------------------------------------------------------------------
# Calculator
# ---------------------------------------------------------------------------


def render_inputs() -> HealthProfile:
    """Render the questions and return the profile they describe."""

    with st.container(key="inputs_card"):
        st.html(
            '<p class="card-title">Your details</p>'
            '<p class="card-sub">Your result updates as you answer. No numbers to hand? Try an example.</p>'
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

        left, right = st.columns(2, gap="medium")
        with left:
            age = st.slider("How old are you?", AGE_RANGE[0], AGE_RANGE[1], key="age")
        with right:
            sbp = st.slider(
                "Blood pressure (top number)",
                SBP_LIMITS[0],
                SBP_LIMITS[1],
                key="sbp",
                help="The higher of the two numbers in a reading, for example the 125 in 125/80.",
            )

        left, right = st.columns(2, gap="medium")
        with left:
            sex = st.radio(
                "Sex",
                VALID_SEX,
                key="sex",
                horizontal=True,
                help="The model has separate calculations for women and men.",
            )
        with right:
            smoking = st.radio(
                "Do you smoke?",
                ("No", "Yes"),
                key="smoking",
                horizontal=True,
                help="Choose No if you have stopped. The model counts former smokers as non-smokers.",
            )

        left, right = st.columns(2, gap="medium")
        with left:
            total_cholesterol = cholesterol_slider(
                "Total cholesterol",
                "tc",
                TOTAL_CHOLESTEROL_LIMITS,
                "Shown as total cholesterol on a blood test result.",
            )
        with right:
            hdl_cholesterol = cholesterol_slider(
                "HDL (good) cholesterol",
                "hdl",
                HDL_CHOLESTEROL_LIMITS,
                "Shown as HDL on a blood test result. A higher number is better.",
            )

        left, right = st.columns(2, gap="medium")
        with left:
            st.radio(
                "Cholesterol units",
                UNITS,
                key="unit",
                horizontal=True,
                on_change=_clear_cholesterol_widgets,
                help="UK blood tests use mmol/L. Many other countries use mg/dL.",
            )
        with right:
            country = st.selectbox(
                "Which country do you live in?",
                (*COUNTRIES, OTHER_COUNTRY),
                key="country",
                help=(
                    "Heart disease is more common in some countries than in others, and the "
                    "model adjusts for it. SCORE2 puts each country in one of four groups."
                ),
            )
            if country != OTHER_COUNTRY:
                st.caption(f"Country group in SCORE2: {REGION_GROUPS[COUNTRY_REGIONS[country]]}.")

        if country == OTHER_COUNTRY:
            st.html(
                '<p class="hint">SCORE2 was set up for the countries in the list. If yours is not '
                "there, choose the group that fits it best below, and read the result as a rough "
                "guide. A doctor can tell you which risk tool your country uses.</p>"
            )
            region = st.selectbox(
                "How common is heart disease in your country?",
                VALID_REGIONS,
                key="region",
                format_func=lambda name: REGION_LABELS[name],
                help=(
                    "The low-risk group includes the United Kingdom, France and Spain. The "
                    "moderate-risk group includes Germany, Italy and Sweden. The high-risk group "
                    "includes Poland, Hungary and Turkey. The very-high-risk group includes "
                    "Romania, Ukraine and Egypt."
                ),
            )
        else:
            region = COUNTRY_REGIONS[country]

        st.html(
            f'<p class="hint">Not sure of your blood pressure or cholesterol? A pharmacy can check your '
            f'blood pressure, and in England the free <a href="{NHS_LINKS["health_check"]}" target="_blank" '
            f'rel="noopener">NHS Health Check</a> for ages 40 to 74 measures both.</p>'
        )
        diabetes = st.checkbox("I have diabetes", key="diabetes")
        existing_cvd = st.checkbox(
            "I have had a heart attack, a stroke or another heart or circulation condition",
            key="existing_cvd",
        )

    return HealthProfile(
        age=int(age),
        sex=sex,
        smoker=smoking == "Yes",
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
    headline, advice = CATEGORY_MESSAGES[result.category]
    people = round(result.risk_percent) if result.risk_percent >= 0.5 else 0
    dots = "".join(
        f'<span class="person{" on" if index < people else ""}"></span>' for index in range(100)
    )
    if people == 0:
        frequency = "Fewer than 1 in 100 people with your numbers will have a heart attack or stroke in the next 10 years."
    else:
        frequency = (
            f"About {people} in 100 people with your numbers will have a heart attack or stroke "
            f"in the next 10 years. About {100 - people} will not."
        )
    widest = max(result.risk_percent, result.reference_risk_percent) * 1.08
    example_note = (
        f'<div class="example-note">{icon("info")}Example answers shown. Change them to see your own result.</div>'
        if showing_defaults()
        else ""
    )

    with st.container(key="result_card"):
        st.html(
            f"""
            {example_note}
            <div class="result-label anchor" id="result">Your 10-year risk</div>
            <div class="result-row">
              <div class="result-value">{result.risk_percent:.1f}%</div>
              <div class="pill" style="background:{colour}22;"><span class="pill-dot" style="background:{colour};"></span>
                {html.escape(result.category)} for age {profile.age}</div>
            </div>
            <p class="result-headline">{html.escape(headline)}</p>
            <p class="result-text">{html.escape(frequency)}</p>
            <div class="people" role="img" aria-label="{people} of 100 people highlighted">{dots}</div>
            <p class="people-caption">Each dot is one person. Blue dots have a heart attack or stroke within 10 years.</p>
            {meter_html(result)}
            <div class="versus">
              <div class="versus-row"><span>You</span>
                <span class="bar-wrap"><span class="bar" style="display:block; width:{result.risk_percent / widest * 100:.1f}%; background:var(--blue);"></span></span>
                <b>{result.risk_percent:.1f}%</b></div>
              <div class="versus-row"><span>Ideal levels at your age</span>
                <span class="bar-wrap"><span class="bar" style="display:block; width:{result.reference_risk_percent / widest * 100:.1f}%; background:#aab4c5;"></span></span>
                <b>{result.reference_risk_percent:.1f}%</b></div>
              <p class="versus-note">Ideal levels: a non-smoker with blood pressure {REFERENCE_LEVELS.systolic_bp:.0f}
              and total cholesterol {format_cholesterol(REFERENCE_LEVELS.total_cholesterol)}.</p>
            </div>
            <div class="next-step">{icon("arrow_circle_down")}<span>{html.escape(advice)}
              Scroll down to see what is behind your number.</span></div>
            <p class="fineprint">This is an estimate for people with similar answers to yours. It is not a
            diagnosis and does not replace advice from a clinician.</p>
            <div class="mobile-bar">
              <span><span class="mb-label">Your 10-year risk</span>
                <b>{result.risk_percent:.1f}%</b><span class="mb-cat">{html.escape(result.category)}</span></span>
              <a href="#result">See result</a>
            </div>
            """
        )


def showing_defaults() -> bool:
    """Return True while the form still holds the values it opened with."""

    for key, value in DEFAULT_INPUTS.items():
        current = st.session_state.get(key)
        if isinstance(value, float):
            if current is None or abs(float(current) - value) > 1e-6:
                return False
        elif current != value:
            return False
    return True


def render_not_applicable(issues: list[str], title: str) -> None:
    """Explain why no estimate is shown."""

    items = "".join(f"<p style='margin:0.5rem 0 0 0;'>{html.escape(issue)}</p>" for issue in issues)
    with st.container(key="result_card"):
        st.html(
            f"""
            <div class="result-label">Your 10-year risk</div>
            <div class="notice" style="margin-top:0.8rem;">
              <strong>{html.escape(title)}</strong>{items}
            </div>
            <p class="fineprint">Your GP can assess your risk in a way that takes this into account.
            {html.escape(SCOPE_NOTE)}</p>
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
             aria-label="Your risk is {result.risk_percent:.1f} per cent. High starts at {high:g} per cent and very high at {very_high:g} per cent for your age.">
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


# ---------------------------------------------------------------------------
# What is behind the number
# ---------------------------------------------------------------------------


def render_factors(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    section_head(
        "Your result explained",
        "What is behind your number",
        "How each of your answers compares with ideal levels, and how far it moves your risk.",
    )
    # Bars show each answer's points as a share of the larger of the two estimates.
    scale = max(result.risk_percent, result.reference_risk_percent)
    cards = [
        f"""
        <div class="fcard">
          <div class="fcard-top"><span class="icon">{icon("cake")}</span><span class="chip base">Starting point</span></div>
          <div class="name">Age and sex</div>
          <div class="val">{profile.age}, {"woman" if profile.sex == "Female" else "man"}</div>
          <div class="effect">Sets the baseline: {result.reference_risk_percent:.1f}% with ideal levels.</div>
          <div class="ideal">Risk rises with age for everyone.</div>
        </div>
        """
    ]
    for item in result.factor_contributions:
        cards.append(factor_card(profile, item, scale))
    st.html(f'<div class="grid">{"".join(cards)}</div>')


def factor_card(profile: HealthProfile, item, scale: float) -> str:
    """Return one card describing how an answer compares with the ideal level."""

    value, ideal = factor_labels(profile, item.factor)
    points = abs(item.risk_difference)
    amount = "less than 0.1" if points < 0.05 else f"about {points:.1f}"
    width = 0.0 if scale <= 0 else min(points / scale, 1.0) * 100.0

    if item.direction == "raises":
        chip_class, colour = "up", "#dc3c3d"
        chip = "Smoker" if item.factor == "Smoking" else ("Below ideal" if item.factor == "HDL cholesterol" else "Above ideal")
        effect = f"Adds {amount} points to your risk."
    elif item.direction == "lowers":
        chip_class, colour, chip = "ok", "#0aac23", "Better than ideal"
        effect = f"Takes {amount} points off your risk."
    else:
        chip_class, colour = "ok", "#0aac23"
        chip = "Non-smoker" if item.factor == "Smoking" else "At ideal"
        effect = "Not adding to your risk."

    icon_name = FACTOR_ICONS[item.factor]
    if item.factor == "Smoking" and not profile.smoker:
        icon_name = "smoke_free"
    return f"""
        <div class="fcard">
          <div class="fcard-top"><span class="icon">{icon(icon_name)}</span>
            <span class="chip {chip_class}">{chip}</span></div>
          <div class="name">{FACTOR_TITLES[item.factor]}</div>
          <div class="val">{html.escape(value)}</div>
          <div class="fbar"><i style="width:{width:.1f}%; background:{colour};"></i></div>
          <div class="effect">{effect}</div>
          <div class="ideal">Ideal: {html.escape(ideal)}</div>
        </div>
    """


def factor_labels(profile: HealthProfile, factor: str) -> tuple[str, str]:
    """Return (your value, ideal value) for display in the chosen units."""

    if factor == "Smoking":
        return ("Smoker" if profile.smoker else "Non-smoker", "non-smoker")
    if factor == "Systolic blood pressure":
        return (f"{profile.systolic_bp:.0f} mmHg", f"{REFERENCE_LEVELS.systolic_bp:.0f} mmHg")
    if factor == "Total cholesterol":
        return (
            format_cholesterol(profile.total_cholesterol),
            format_cholesterol(REFERENCE_LEVELS.total_cholesterol),
        )
    return (
        format_cholesterol(profile.hdl_cholesterol),
        format_cholesterol(REFERENCE_LEVELS.hdl_cholesterol),
    )


# ---------------------------------------------------------------------------
# What would bring it down
# ---------------------------------------------------------------------------


def suggested_changes(profile: HealthProfile) -> list[dict]:
    """Return the single-step changes worth showing for this profile."""

    changes: list[dict] = []
    if profile.smoker:
        changes.append(
            {
                "icon": "smoke_free",
                "title": "Stop smoking",
                "detail": "The estimate for a non-smoker with your other numbers.",
                "profile": replace(profile, smoker=False),
                "link": ("NHS help to quit smoking", NHS_LINKS["smoking"]),
                "apply": {"smoker": False},
            }
        )
    if profile.systolic_bp > REFERENCE_LEVELS.systolic_bp:
        target = max(REFERENCE_LEVELS.systolic_bp, profile.systolic_bp - 10.0)
        changes.append(
            {
                "icon": "monitor_heart",
                "title": f"Blood pressure down to {target:.0f}",
                "detail": f"{profile.systolic_bp - target:.0f} mmHg lower than your {profile.systolic_bp:.0f} now.",
                "profile": replace(profile, systolic_bp=target),
                "link": ("NHS advice on blood pressure", NHS_LINKS["blood_pressure"]),
                "apply": {"systolic_bp": target},
            }
        )
    if profile.total_cholesterol > REFERENCE_LEVELS.total_cholesterol:
        target = max(REFERENCE_LEVELS.total_cholesterol, profile.total_cholesterol - 1.0)
        if target > profile.hdl_cholesterol:
            changes.append(
                {
                    "icon": "water_drop",
                    "title": f"Cholesterol down to {format_cholesterol(target)}",
                    "detail": f"Lower than your {format_cholesterol(profile.total_cholesterol)} now.",
                    "profile": replace(profile, total_cholesterol=target),
                    "link": ("NHS advice on cholesterol", NHS_LINKS["cholesterol"]),
                    "apply": {"total_cholesterol": target},
                }
            )
    return [change for change in changes if not validate_profile(change["profile"])]


def render_actions(profile: HealthProfile, result: RiskAssessmentResult) -> ScenarioComparison | None:
    """Render the suggested changes and the free what-if; return any custom scenario."""

    section_head(
        "Your options",
        "What would bring it down",
        "The estimate for someone your age with each change. Your GP or pharmacist can help you decide what is realistic for you.",
    )
    changes = suggested_changes(profile)
    cards = []
    for change in changes:
        new_risk = ten_year_risk(change["profile"]) * 100.0
        label, url = change["link"]
        cards.append(
            f"""
            <div class="acard">
              <span class="icon">{icon(change["icon"])}</span>
              <div class="title">{html.escape(change["title"])}</div>
              <div class="detail">{html.escape(change["detail"])}</div>
              <div class="move"><span class="from">{result.risk_percent:.1f}%</span>
                <span class="to">{new_risk:.1f}%</span></div>
              <div class="saving">{result.risk_percent - new_risk:.1f} points lower</div>
              <a href="{url}" target="_blank" rel="noopener">{html.escape(label)} &rarr;</a>
            </div>
            """
        )
    if len(changes) > 1:
        combined = profile
        for change in changes:
            combined = replace(combined, **change["apply"])
        combined_risk = ten_year_risk(combined) * 100.0
        cards.append(
            f"""
            <div class="acard total">
              <span class="icon">{icon("done_all")}</span>
              <div class="title">All of these together</div>
              <div class="detail">The estimate with every change on this row.</div>
              <div class="move"><span class="from">{result.risk_percent:.1f}%</span>
                <span class="to">{combined_risk:.1f}%</span></div>
              <div class="saving">{result.risk_percent - combined_risk:.1f} points lower</div>
            </div>
            """
        )
    if cards:
        st.html(f'<div class="grid">{"".join(cards)}</div>')
    else:
        st.html(
            '<div class="notice"><strong>Nothing to change here</strong>'
            "You do not smoke, and your blood pressure and total cholesterol are at or better than "
            "the ideal levels used on this page.</div>"
        )
    st.html(f'<p class="fineprint">{html.escape(SCENARIO_NOTE)}</p>')

    with st.expander("Try your own changes", icon=":material/tune:"):
        scenario = render_scenario(profile, result)

    st.html('<p class="sub-title" style="margin-top:1.4rem;">Take your result with you</p>'
            '<p class="card-sub" style="margin-bottom:0.6rem;">A summary to keep or to show your GP or pharmacist.</p>')
    pdf_bytes, csv_text = build_exports(profile, scenario.scenario_profile if scenario else None)
    left, right, _ = st.columns([1, 1, 3])
    left.download_button(
        "Download PDF",
        data=pdf_bytes,
        file_name="my_heart_risk.pdf",
        mime="application/pdf",
        type="primary",
        icon=":material/download:",
        width="stretch",
    )
    right.download_button(
        "Download CSV",
        data=csv_text,
        file_name="my_heart_risk.csv",
        mime="text/csv",
        width="stretch",
    )
    return scenario


def render_scenario(profile: HealthProfile, result: RiskAssessmentResult) -> ScenarioComparison | None:
    """Render the free what-if controls and return the comparison if anything changed."""

    # Keys depend on the baseline so the controls reset when the answers change.
    token = abs(hash((profile, st.session_state["unit"])))
    controls, outcome = st.columns([1, 1], gap="large")

    with controls:
        if profile.smoker:
            scenario_smoker = not st.toggle("Stop smoking", key=f"sc_smoke_{token}")
        else:
            scenario_smoker = False
        scenario_sbp = st.slider(
            "Blood pressure (top number)",
            SBP_LIMITS[0],
            SBP_LIMITS[1],
            value=int(profile.systolic_bp),
            key=f"sc_sbp_{token}",
        )
        scenario_total = _scenario_cholesterol(
            "Total cholesterol", profile.total_cholesterol, TOTAL_CHOLESTEROL_LIMITS, f"sc_tc_{token}"
        )
        scenario_hdl = _scenario_cholesterol(
            "HDL (good) cholesterol", profile.hdl_cholesterol, HDL_CHOLESTEROL_LIMITS, f"sc_hdl_{token}"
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
                '<div class="notice"><strong>These numbers cannot be scored</strong>'
                + " ".join(html.escape(issue) for issue in issues)
                + "</div>"
            )
            return None

        comparison = compare_scenario(profile, scenario_profile)
        changed = scenario_profile != profile
        if not changed:
            delta_text, delta_note = "None yet", "Move a slider to compare."
        else:
            delta_text = f"{comparison.delta_risk:+.1f} points"
            delta_note = f"{comparison.scenario_result.category} for age {profile.age}"
        st.html(
            f"""
            <div class="tile-row">
              <div class="tile"><div class="label">Now</div>
                <div class="value">{result.risk_percent:.1f}%</div>
                <div class="note">{html.escape(result.category)} for age {profile.age}</div></div>
              <div class="tile"><div class="label">With your changes</div>
                <div class="value">{comparison.scenario_result.risk_percent:.1f}%</div>
                <div class="note">{html.escape(delta_note)}</div></div>
              <div class="tile"><div class="label">Difference</div>
                <div class="value">{delta_text}</div>
                <div class="note">Points of 10-year risk</div></div>
            </div>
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


# ---------------------------------------------------------------------------
# Age
# ---------------------------------------------------------------------------


def render_age(profile: HealthProfile) -> None:
    section_head(
        "The bigger picture",
        "How age changes the picture",
        "The same answers as yours at every age from 40 to 69.",
    )
    chart_column, note_column = st.columns([1.7, 1], gap="large")
    with chart_column:
        with st.container(key="age_card"):
            st.plotly_chart(age_chart(profile), width="stretch", theme=None, config={"displayModeBar": False})
    with note_column:
        st.html(
            """
            <div class="side-note">
              <h3>Why age matters so much</h3>
              <p>Age is the strongest factor in the model. Risk rises with age for everyone, which is why the
              same percentage means different things at 45 and at 65.</p>
              <p>European guidelines judge a result against the range for your age group:</p>
              <table>
                <tr><th>Age</th><th>High from</th><th>Very high from</th></tr>
                <tr><td>40 to 49</td><td>2.5%</td><td>7.5%</td></tr>
                <tr><td>50 to 69</td><td>5%</td><td>10%</td></tr>
              </table>
              <p style="margin:0.9rem 0 0 0;">The chart shows people of different ages today. It is not a forecast
              of your own risk as you get older.</p>
            </div>
            """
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
            name="Ideal levels",
            legendrank=2,
            mode="lines",
            line=dict(color=SERIES_REFERENCE, width=2),
            hovertemplate="%{y:.1f}%<extra>Ideal levels</extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=ages,
            y=own_risks,
            name="Your answers",
            legendrank=1,
            mode="lines",
            line=dict(color=SERIES_YOU, width=3),
            hovertemplate="%{y:.1f}%<extra>Your answers</extra>",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=[profile.age],
            y=[current],
            mode="markers",
            marker=dict(color=SERIES_YOU, size=13, line=dict(color="#ffffff", width=2)),
            hoverinfo="skip",
            showlegend=False,
        )
    )
    figure.add_annotation(
        x=profile.age,
        y=current,
        text=f"<b>You: {current:.1f}%</b>",
        showarrow=False,
        xanchor="right" if profile.age > 46 else "left",
        xshift=-10 if profile.age > 46 else 10,
        yshift=16,
        bgcolor="rgba(255,255,255,0.92)",
        borderpad=3,
        font=dict(color=INK, size=13),
    )
    figure.update_layout(
        height=400,
        margin=dict(l=48, r=16, t=40, b=48),
        font=dict(family=CHART_FONT, color=INK_SECONDARY, size=13),
        plot_bgcolor="#ffffff",
        paper_bgcolor="#ffffff",
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#ffffff", font=dict(family=CHART_FONT, color=INK)),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=INK)),
        xaxis=dict(title="Age", range=[39.5, 69.5], dtick=5, showgrid=False, linecolor=AXIS, fixedrange=True),
        yaxis=dict(range=[0, top], ticksuffix="%", gridcolor=GRID, zeroline=False, fixedrange=True),
    )
    return figure


# ---------------------------------------------------------------------------
# How it works, science, questions
# ---------------------------------------------------------------------------


def render_how(profile: HealthProfile | None, result: RiskAssessmentResult | None) -> None:
    section_head(
        "How it works",
        "A published model, shown in full",
        "The calculator uses SCORE2, developed from the health records of more than 670,000 people and "
        "adopted in European cardiology guidelines in 2021.",
        anchor="how",
    )
    st.html(
        """
        <div class="steps">
          <div class="step"><div class="n">1</div><div class="t">You answer six questions</div>
            <div class="d">Age, sex, smoking, blood pressure and two cholesterol numbers, plus where you live.</div></div>
          <div class="step"><div class="n">2</div><div class="t">The model works out your risk</div>
            <div class="d">It weighs each answer, then adjusts for how common heart disease is in your part of Europe.</div></div>
          <div class="step"><div class="n">3</div><div class="t">You see what moves it</div>
            <div class="d">Each answer is compared with an ideal level, so you can see where the risk comes from.</div></div>
        </div>
        """
    )
    if profile is not None and result is not None:
        with st.expander("The science: see the full calculation for your answers", icon=":material/calculate:"):
            render_method(profile, result)


def render_method(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    coefficients = COEFFICIENTS[profile.sex]
    scale1, scale2 = CALIBRATION[profile.region][profile.sex]
    age = (profile.age - AGE_CENTRE) / AGE_SCALE

    st.html(
        f"""
        <div class="calc">
          <div class="tile"><div class="label">Step 1 &middot; Linear predictor</div>
            <div class="v">{result.linear_predictor:+.3f}</div>
            <div class="note">Weighted sum of the inputs, using the equation for {"women" if profile.sex == "Female" else "men"}.</div></div>
          <div class="tile"><div class="label">Step 2 &middot; Risk before calibration</div>
            <div class="v">{result.uncalibrated_risk_percent:.2f}%</div>
            <div class="note">1 &minus; {coefficients.baseline_survival}<sup>exp(predictor)</sup></div></div>
          <div class="tile"><div class="label">Step 3 &middot; Regional calibration</div>
            <div class="v">{result.risk_percent:.2f}%</div>
            <div class="note">{html.escape(REGION_LABELS[profile.region])}: scales {scale1} and {scale2}.</div></div>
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
        f"The terms sum to the linear predictor, {result.linear_predictor:+.3f}. Cholesterol is in mmol/L."
    )

    st.html('<p class="sub-title">Each answer against the ideal level</p>')
    breakdown = pd.DataFrame(
        [
            {
                "Input": item.factor,
                "Your value": factor_labels(profile, item.factor)[0],
                "Ideal": factor_labels(profile, item.factor)[1],
                "Multiplier": f"× {item.hazard_multiplier:.2f}",
                "Risk with this at ideal": f"{item.risk_if_reference:.1f}%",
            }
            for item in result.factor_contributions
        ]
    )
    st.dataframe(breakdown, width="stretch", hide_index=True)
    st.caption(
        "The calibrated model is linear in the predictor on the complementary log-log scale, so each "
        "multiplier is an exact share of the gap to the ideal person and the multipliers combine by "
        "multiplication. The points shown on the cards move one answer at a time, so they do not add "
        "up exactly."
    )
    st.markdown(
        "SCORE2 was derived from 45 cohorts in 13 countries, covering 677,684 people and 30,121 "
        "cardiovascular events, and recalibrated to four European risk regions using national "
        f"mortality data. [{MODEL_CITATION}]({MODEL_DOI_URL})\n\n"
        f"The ideal person used for comparison is a non-smoker with systolic blood pressure "
        f"{REFERENCE_LEVELS.systolic_bp:.0f} mmHg, total cholesterol "
        f"{REFERENCE_LEVELS.total_cholesterol:.1f} mmol/L and HDL cholesterol "
        f"{REFERENCE_LEVELS.hdl_cholesterol:.1f} mmol/L. That choice belongs to this site and is not part of SCORE2."
    )


FAQS = (
    (
        "How accurate is this?",
        "It is an estimate for a large group of people with answers like yours, not a prediction for you "
        "personally. SCORE2 was built from the records of more than 670,000 people across Europe. It does "
        "not know your family history, ethnicity, weight or kidney health, all of which a clinician would "
        "also consider.",
    ),
    (
        "Is this the same as the QRISK score my GP uses?",
        "No. GPs in the UK use QRISK3, which asks for more information, such as family history, ethnicity "
        "and other conditions. The two were built from different data, so the numbers will differ.",
    ),
    (
        "I am under 40 or over 69. Can I use it?",
        "Not this version. SCORE2 covers ages 40 to 69. A separate model covers people aged 70 and over, "
        "and this site does not include it yet.",
    ),
    (
        "Why can't I get a result if I have diabetes or have had a heart attack or stroke?",
        "SCORE2 estimates the risk of a first event in people without diabetes. If either applies to you, "
        "your risk is assessed differently and your GP is the right person to ask.",
    ),
    (
        "Do you keep my answers?",
        "No. There is no account and nothing to sign up for. Your answers are sent to the server to work "
        "out your result while the page is open, and the app does not store them.",
    ),
    (
        "Is this medical advice?",
        "No. It is an educational tool. If your result worries you, or you have symptoms, speak to your GP "
        "or pharmacist. Chest pain or signs of a stroke need emergency care.",
    ),
)


def render_faq() -> None:
    section_head("Questions", "Common questions", "Short answers about the result and how to use it.", anchor="faq")
    left, right = st.columns(2, gap="medium")
    for index, (question, answer) in enumerate(FAQS):
        with (left if index % 2 == 0 else right).expander(question):
            st.write(answer)


def render_footer() -> None:
    with st.container(key="sec_footer"):
        st.html(
            f"""
            <div class="footer">
              <div>
                <div class="brand"><span class="brand-mark">{icon("monitor_heart")}</span>Health Risk Calculator</div>
                <div class="meta">Version {MODEL_VERSION} &middot;
                  <a href="{MODEL_DOI_URL}" target="_blank" rel="noopener">SCORE2 paper</a> &middot;
                  <a href="{REPOSITORY_URL}" target="_blank" rel="noopener">Source code</a></div>
              </div>
              <div>{html.escape(DISCLAIMER_TEXT)}</div>
            </div>
            """
        )


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False, max_entries=64)
def build_exports(profile: HealthProfile, scenario_profile: HealthProfile | None) -> tuple[bytes, str]:
    """Build the PDF and CSV for a profile and an optional scenario."""

    result = score_profile(profile)
    scenario = compare_scenario(profile, scenario_profile) if scenario_profile is not None else None
    return (
        generate_pdf_report(profile, result, scenario),
        generate_csv_export(profile, result, scenario),
    )


def category_colour(category_name: str) -> str:
    for category in RISK_CATEGORIES:
        if category["name"] == category_name:
            return str(category["color"])
    return INK_SECONDARY


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------


def main() -> None:
    initialise_state()
    st.html(CSS)

    with st.container(key="page"):
        render_hero()

        profile: HealthProfile
        result: RiskAssessmentResult | None = None
        with st.container(key="sec_check"):
            section_head(
                "Check your risk",
                "Tell us about you",
                "Six questions. It takes about a minute, and your result appears alongside as you go.",
                anchor="check",
            )
            form_column, result_column = st.columns([1.25, 1], gap="large")
            with form_column:
                profile = render_inputs()

            input_issues = validate_profile(profile)
            scope_issues = applicability_issues(profile)
            with result_column:
                if input_issues:
                    render_not_applicable(input_issues, "These numbers cannot be scored")
                elif scope_issues:
                    render_not_applicable(scope_issues, "This calculator is not the right tool for you")
                else:
                    result = score_profile(profile)
                    render_result(profile, result)

        if result is not None:
            with st.container(key="sec_factors"):
                render_factors(profile, result)
            with st.container(key="sec_actions"):
                render_actions(profile, result)
            with st.container(key="sec_age"):
                render_age(profile)

        with st.container(key="sec_how"):
            render_how(profile if result is not None else None, result)
        with st.container(key="sec_faq"):
            render_faq()
        render_footer()


if __name__ == "__main__":
    main()
