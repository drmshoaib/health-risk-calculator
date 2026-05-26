# Health Risk Calculator

[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/built%20with-Streamlit-ff4b4b.svg)](https://streamlit.io)
[![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)](#testing)
[![Model](https://img.shields.io/badge/model-v0.3.0--demo-blueviolet.svg)](#methodology)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**An explainable, transparent cardiometabolic risk-factor prototype built with Streamlit.**

> **Safety notice:** This tool is for educational and demonstration purposes only. It is **not** a medical device, does not diagnose or predict disease for any individual, and does not replace a GP, clinician, or any qualified healthcare professional. Users with symptoms or health concerns should seek qualified medical advice.

Live demo: [health-risk-calculator.streamlit.app](https://health-risk-calculator.streamlit.app)

---

## Table of Contents

1. [Overview](#overview)
2. [Who Is This For?](#who-is-this-for)
3. [Key Features](#key-features)
4. [App Walkthrough](#app-walkthrough)
5. [Screenshots](#screenshots)
6. [Methodology](#methodology)
   - [Score Formula](#score-formula)
   - [Factor Weights](#factor-weights)
   - [Continuous Factors](#continuous-factors)
   - [Risk Bands](#risk-bands)
   - [What the Score Is Not](#what-the-score-is-not)
7. [Tech Stack](#tech-stack)
8. [Project Structure](#project-structure)
9. [Quick Start](#quick-start)
10. [App Pages Reference](#app-pages-reference)
11. [Safety and Limitations](#safety-and-limitations)
12. [Professional Relevance](#professional-relevance)
13. [Roadmap](#roadmap)
14. [Citation](#citation)

---

## Overview

Health Risk Calculator turns a simple health profile into an explainable 0-100 **demonstration score**. The model is intentionally and completely transparent: every weight is a named constant in `health_risk/config.py`, every factor contribution is shown to the user, and every output carries safe-use framing and uncertainty wording.

The app covers four domain groups:

| Domain | Factors |
|--------|---------|
| **Demographic** | Age, sex, ethnicity/background |
| **Body metrics** | Height, weight - calculated BMI |
| **Lifestyle** | Smoking, physical activity, alcohol use, diet quality |
| **Clinical** | Diabetes status, systolic blood pressure, cholesterol/HDL ratio, family CVD history |

The cardiovascular structure is QRISK-**inspired** in the limited sense that it uses common cardiovascular risk-factor domains (age, smoking, blood pressure, cholesterol ratio, diabetes, family history). This project does **not** implement the official QRISK algorithm and does **not** estimate an official 10-year QRISK probability.

---

## Who Is This For?

| Audience | Value |
|----------|-------|
| **Computer science / data-science students** | See how a transparent deterministic model, input validation, and score decomposition are implemented in Python |
| **Healthcare informatics students** | Understand what goes into a cardiometabolic risk-factor model and why explainability matters |
| **Developers and software engineers** | Reference architecture for a Streamlit multi-page app with forms, session state, Plotly charts, and ReportLab PDF export |
| **Portfolio reviewers and recruiters** | Evaluate full-stack data-app development: modelling, validation, UI, testing, and documentation |
| **Decision-support researchers** | Prototype starting point for explainable-AI health applications |

---

## Key Features

| # | Feature | Description |
|---|---------|-------------|
| 1 | **Transparent scoring** | All weights are hard-coded constants in `config.py`; nothing is hidden |
| 2 | **BMI calculation** | Derived live from height and weight inputs |
| 3 | **12-factor model** | Demographic, body, lifestyle, and clinical domain coverage |
| 4 | **Factor contribution charts** | Horizontal bar chart showing every factor's signed point contribution |
| 5 | **Modifiable vs non-modifiable split** | Grouped bar distinguishing factors the user can act on |
| 6 | **Plain-English interpretation** | Auto-generated narrative summarising drivers and protective factors |
| 7 | **Scenario explorer** | Model-estimated before/after comparison for up to 4 lifestyle changes simultaneously |
| 8 | **PDF report** | Full A4 report: profile, score, top drivers, methodology note, and disclaimer |
| 9 | **CSV export** | Machine-readable flat file with all inputs, outputs, contributions, and model version |
| 10 | **Session history** | Every assessment within a session is appended and shown as a table |
| 11 | **Input validation** | Range checks and value constraints with clear error messaging |
| 12 | **Safe-use framing** | Disclaimer and uncertainty wording on every page and in every export |

---

## App Walkthrough

```
Step 1 --> Step 2 --> Step 3 --> Step 4 --> Step 5 --> Step 6 --> Step 7
Overview   Assess  Breakdown  Scenario   Export   Method    Limits
```

### Step 1 - Overview

Land on the **Overview** page to see what the app does and read the intended-use statement. A live snapshot of the current demonstration profile is shown immediately so you can see the interface before entering any data.

### Step 2 - Risk Assessment

Navigate to **Risk Assessment** in the sidebar. Fill in the four sections of the form:

- **Demographics:** age (18-84), sex, ethnicity/background
- **Body metrics:** height (cm) and weight (kg) - BMI is calculated automatically
- **Lifestyle:** smoking status, physical activity level, alcohol use, diet quality
- **Clinical:** diabetes status, systolic blood pressure (mmHg), cholesterol/HDL ratio, family CVD history

Click **Run Assessment** to score the profile. The result - score, risk band, top drivers, and a plain-English interpretation - appears directly below the form.

### Step 3 - Risk Factor Breakdown

Go to **Risk Factor Breakdown** for the full decomposition:

- A horizontal bar chart shows every factor's signed contribution (amber = risk-increasing, green = protective)
- A grouped bar chart separates modifiable from non-modifiable drivers
- A scrollable table lists each factor, its points, direction, and the model's plain-English explanation

### Step 4 - Scenario Explorer

Open **Scenario Explorer** to model a "what-if" intervention. You can simultaneously adjust:

- Smoking status (e.g., current smoker to never)
- Body weight
- Systolic blood pressure
- Physical activity level

Click **Compare Scenario** to see the model-estimated score change side by side. This is a deterministic model comparison, not a clinical prediction of individual benefit.

### Step 5 - Report & Export

Visit **Report & Export** to download:

- **PDF report** - A4 document with profile summary, score, band, top drivers, methodology note, and full disclaimer
- **CSV export** - flat file suitable for further analysis, including model version and all factor contributions

The session history table shows all assessments run in the current browser session.

### Step 6 - Methodology

Read **Methodology** for a plain-English explanation of the scoring approach, the BMI formula, the risk band thresholds, and a governance note about the heuristic weights.

### Step 7 - Limitations

The **Limitations** page restates the full disclaimer and lists what this model deliberately does not do (clinical calibration, deprivation coding, medication history, etc.).

---

## Screenshots

| Page | Screenshot |
|------|-----------|
| Overview | ![Overview page](assets/screenshots/overview.png) |

Additional screenshots can be added under `assets/screenshots/`. See `assets/screenshots/README.md` for the full capture list.

---

## Methodology

### Score Formula

The model is a **transparent additive point score**:

```
raw_score   = sum of all factor_points(profile)
final_score = clamp(raw_score, 0, 100)
```

Positive points increase the demonstration score. Negative points represent protective or lower-risk factors. The raw score can exceed 100 (heavily adverse profile) or fall below 0 (very protective profile); clamping keeps the display in range.

BMI is calculated as:

```
BMI = weight_kg / (height_m ** 2)
```

### Factor Weights

#### Categorical and Boolean factors

| Factor | Option | Points |
|--------|--------|--------|
| **Sex** | Female | 0 |
| | Male | +4 |
| | Other / not specified | +1 |
| **Ethnicity** | White / European | 0 |
| | South Asian | +4 |
| | Black | +2 |
| | Mixed / Other | +1.5 |
| | Prefer not to say | 0 |
| **Smoking** | Never | 0 |
| | Former | +5 |
| | Current < 10/day | +10 |
| | Current 10+/day | +16 |
| **Physical activity** | High | -4 |
| | Moderate | -2 |
| | Low | +6 |
| | Very low | +10 |
| **Alcohol use** | None or within guidance | 0 |
| | Above guidance | +4 |
| | Prefer not to say | +1 |
| **Diet quality** | Balanced | -2 |
| | Mixed | +2 |
| | Needs improvement | +5 |
| **Diabetes** | No | 0 |
| | Prediabetes | +6 |
| | Type 2 diabetes | +14 |
| | Type 1 diabetes | +16 |
| **Family CVD history** | Yes | +8 |
| | No | 0 |

### Continuous Factors

#### Age

```
age_points = min(max(age - 30, 0) * 0.45,  25)
```

- Ages 18-30 contribute 0 points.
- Each year above 30 adds 0.45 points, capped at 25 for age 85+.

#### BMI

| BMI range | Formula | Max points |
|-----------|---------|-----------|
| < 18.5 (underweight) | (18.5 - BMI) * 0.8 | 5 |
| 18.5 - 24.9 (healthy weight) | 0 | 0 |
| 25 - 29.9 (overweight) | (BMI - 25) * 1.4 | 7 |
| >= 30 (obese) | 7 + (BMI - 30) * 1.2 | 18 |

#### Systolic Blood Pressure

| Systolic BP (mmHg) | Points |
|--------------------|--------|
| < 110 | -1 |
| 110 - 119 | 0 |
| 120 - 129 | +2 |
| 130 - 139 | +5 |
| 140 - 159 | +10 |
| >= 160 | 16 + (BP - 160) * 0.1, max 22 |

#### Cholesterol / HDL Ratio

| Ratio | Points |
|-------|--------|
| < 3.0 | -2 |
| 3.0 - 4.0 | 0 |
| 4.0 - 5.5 | (ratio - 4.0) * 3.0 |
| 5.5 - 7.0 | 4.5 + (ratio - 5.5) * 3.5 |
| > 7.0 | 10 + (ratio - 7.0) * 1.3, max 14 |

### Risk Bands

| Band | Score range | Meaning |
|------|------------|---------|
| **Low** | 0 - 24.9 | Few risk-factor points in this demonstration model |
| **Moderate** | 25 - 44.9 | Some risk-factor points present and worth reviewing |
| **Elevated** | 45 - 64.9 | Several risk-factor points present in the model |
| **High** | 65 - 100 | Many risk-factor points present in the model |

### What the Score Is Not

| Claim | Correct? |
|-------|---------|
| A calibrated probability of cardiovascular disease | **No** - heuristic weights, not clinical calibration |
| The official QRISK3 algorithm | **No** - QRISK-inspired domain selection only |
| A personalised medical prediction | **No** - broad categories, no individual clinical data |
| A replacement for clinical assessment | **No** - educational and demonstration use only |
| A diagnosis or treatment recommendation | **No** - not a medical device |

---

## Tech Stack

| Tool | Version | Role |
|------|---------|------|
| **Python** | 3.9+ | Core language |
| **Streamlit** | >= 1.36 | Web UI framework, session state, sidebar, forms |
| **Plotly / Plotly Express** | >= 5.20 | Interactive contribution bar charts, scenario comparison |
| **Pandas** | >= 2.0 | Data frames for factor tables, session history, CSV export |
| **ReportLab** | >= 4.0 | PDF report generation (A4 layout, tables, disclaimer) |
| **pytest** | >= 8.0 | Unit and integration tests for engine, validation, models |

---

## Project Structure

```text
health-risk-calculator/
|
+-- app.py                        # Streamlit entry point -- UI, routing, charts
|
+-- health_risk/                  # Core library (importable without Streamlit)
|   +-- __init__.py
|   +-- config.py                 # All model weights, valid values, risk bands
|   +-- interpretation.py         # Plain-English interpretation builder
|   +-- models.py                 # HealthProfile, RiskAssessmentResult dataclasses
|   +-- report_generator.py       # PDF (ReportLab) and CSV export functions
|   +-- risk_engine.py            # score_profile() -- deterministic scoring engine
|   +-- utils.py                  # profile_to_dict, result_to_dict helpers
|   +-- validation.py             # Input validation, BMI calculation
|
+-- tests/                        # pytest test suite
|
+-- assets/
|   +-- screenshots/              # App screenshots for README
|
+-- examples/                     # Standalone usage examples
+-- reports/                      # Generated PDF/CSV output (gitignored)
|
+-- README.md
+-- requirements.txt              # streamlit, pandas, plotly, reportlab, pytest
+-- pyproject.toml
+-- LICENSE
+-- CHANGELOG.md
+-- CITATION.cff
```

---

## Quick Start

### 1. Clone and install

```bash
git clone https://github.com/drshoaib/health-risk-calculator.git
cd health-risk-calculator
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Run the app

```bash
streamlit run app.py
```

The app opens at `http://localhost:8501`.

### 3. Run the test suite

```bash
python -m pytest
```

### 4. Use the library directly (no Streamlit required)

```python
from health_risk.models import HealthProfile
from health_risk.risk_engine import score_profile

profile = HealthProfile(
    age=50,
    sex="Male",
    ethnicity="White / European",
    height_cm=178.0,
    weight_kg=90.0,
    smoking_status="Former",
    physical_activity="Low",
    alcohol_use="None or within low-risk guidance",
    diet_quality="Mixed",
    diabetes_status="No",
    systolic_bp=138,
    cholesterol_ratio=4.8,
    family_history=True,
    existing_cvd=False,
)

result = score_profile(profile)
print(f"Score: {result.normalised_score:.1f} / 100 -- {result.category}")
print(f"Top drivers: {[d.factor for d in result.top_drivers]}")
print(result.interpretation)
```

---

## App Pages Reference

| Sidebar page | Purpose | Key output |
|---|---|---|
| **Overview** | App introduction and current snapshot | Score card + how-to-use guide |
| **Risk Assessment** | Enter / update health profile | Score, band, drivers, interpretation |
| **Risk Factor Breakdown** | Full factor decomposition | Contribution charts + factor table |
| **Scenario Explorer** | What-if lifestyle intervention | Before/after score comparison |
| **Report & Export** | Download results | PDF report + CSV flat file |
| **Methodology** | Model explanation | Scoring rules, band thresholds |
| **Limitations** | Safety and scope | Full disclaimer, known gaps |

---

## Safety and Limitations

### What this tool IS

- An **educational and demonstration prototype** showing how transparent risk-factor models can be built in Python.
- A **software portfolio artefact** illustrating Streamlit, deterministic scoring, contribution analysis, and PDF export.
- A **starting point** for researchers and developers building explainable health-informatics tools.

### What this tool IS NOT

- A medical device.
- A clinically calibrated or validated risk prediction model.
- The official QRISK3 algorithm (or any other validated algorithm).
- A replacement for GP, clinician, pharmacist, or any qualified health professional assessment.
- Suitable for individual clinical decision-making.

### Known modelling limitations

| Limitation | Detail |
|-----------|--------|
| Heuristic weights | Not calibrated against clinical outcome datasets |
| Absent variables | No deprivation index, medication history, renal function, AF, or full comorbidity coding |
| Broad categories | Smoking, activity, diet simplified to 3-4 categories |
| No uncertainty propagation | The score is deterministic; no confidence intervals are produced |
| Scenario outputs | Model-estimated changes only; individual benefit not guaranteed |
| Population scope | Not validated for ages < 18 or > 84, pregnancy, or special clinical populations |

---

## Professional Relevance

| Skill demonstrated | How |
|-------------------|-----|
| Python software engineering | Modular package, dataclasses, type hints, docstrings |
| Data modelling | Transparent additive risk-factor model with full decomposition |
| Input validation | Range checks, enum constraints, clear error messages |
| Streamlit UI | Multi-page app, session state, forms, sidebar, layout columns |
| Data visualisation | Plotly bar charts, signed contribution charts, scenario comparison |
| Report generation | ReportLab A4 PDF with tables, conditional wording, disclaimer |
| Testing | pytest unit tests for engine, validation, and output types |
| Documentation | This README -- methodology, formulas, tables, safe-use framing |
| Ethical AI framing | Uncertainty wording, limitations, and disclaimer throughout |

---

## Roadmap

- [ ] Add validated screenshots for the hosted app.
- [ ] Add optional synthetic demo datasets for population-level dashboard examples.
- [ ] Add model cards with versioned assumptions and changelog links.
- [ ] Add richer accessibility QA and Streamlit visual regression captures.
- [ ] Add optional deployment instructions for Streamlit Community Cloud.
- [ ] Add radar chart for factor-domain overview.
- [ ] Support multiple profiles for side-by-side comparison.

---

## Citation

```bibtex
@software{shoaib2024healthriskcalculator,
  author    = {Shoaib, Muhammad},
  title     = {Health Risk Calculator: explainable cardiometabolic risk-factor prototype},
  year      = {2024},
  url       = {https://github.com/drshoaib/health-risk-calculator},
  version   = {0.3.0-demo},
  note      = {Educational and demonstration use only. Not a medical device.}
}
```

---

## Author

**Dr. Muhammad Shoaib**

*This project is for education, demonstration, and decision-support prototyping only. It is not a medical device, is not for clinical use, and does not replace a GP, clinician, pharmacist, or other qualified professional.*
