# Health Risk Calculator

## Explainable health-risk assessment prototype built with Streamlit

Health Risk Calculator is a client-facing portfolio prototype for transparent
lifestyle and cardiometabolic risk-factor assessment. It demonstrates Streamlit
UI development, deterministic risk-factor modelling, score decomposition,
scenario comparison, session history, and PDF/CSV report generation.

This project is for education, demonstration, and decision-support prototyping
only. It is not a medical device, is not for clinical use, and does not replace
a GP, clinician, pharmacist, or other qualified professional.

Live demo: [health-risk-calculator.streamlit.app](https://health-risk-calculator.streamlit.app)

## Executive Summary

The app turns a simple health profile into an explainable 0-100 demonstration
score. Every result includes factor-level contributions, modifiable and
non-modifiable drivers, a plain-English interpretation, uncertainty wording,
and exportable reports. The model is intentionally transparent: weights are
heuristic demonstration values held in code, not hidden coefficients or claims
of calibrated clinical prediction.

## Screenshots

![Overview page](assets/screenshots/overview.png)

Additional screenshots can be added under `assets/screenshots/`. See
`assets/screenshots/README.md` for suggested captures.

## Key Features

- Risk-factor assessment for demographic, body metric, lifestyle, and clinical
  risk-factor domains.
- Calculated BMI from height and weight.
- Transparent score decomposition with contribution charts.
- Modifiable versus non-modifiable factor grouping.
- Scenario explorer for model-estimated before/after comparisons.
- PDF report generation with profile summary, score, drivers, methodology, and
  disclaimer.
- CSV export containing inputs, outputs, model version, and contributions.
- Session history during a Streamlit run.
- Safe-use framing throughout the app, report, and documentation.

## App Workflow

```mermaid
flowchart LR
    A["User inputs"] --> B["Validation"]
    B --> C["Risk engine"]
    C --> D["Factor contribution analysis"]
    D --> E["Plain-English interpretation"]
    E --> F["Scenario explorer"]
    E --> G["PDF/CSV export"]
```

## Methodology

The model is a transparent heuristic point score. Positive points increase the
demonstration score and negative points represent protective or lower-risk
factors. The final score is bounded to 0-100 and assigned to one of four bands:
Low, Moderate, Elevated, or High.

BMI is calculated as:

```text
BMI = weight_kg / (height_m ** 2)
```

The cardiovascular structure is QRISK-inspired only in the broad sense that it
uses common cardiovascular risk-factor domains such as age, smoking, blood
pressure, cholesterol ratio, diabetes, and family history. This project does not
implement the official QRISK algorithm and does not estimate official 10-year
QRISK.

## Project Structure

```text
health-risk-calculator/
├── app.py
├── health_risk/
│   ├── __init__.py
│   ├── config.py
│   ├── interpretation.py
│   ├── models.py
│   ├── report_generator.py
│   ├── risk_engine.py
│   ├── utils.py
│   └── validation.py
├── tests/
├── assets/screenshots/
├── examples/
├── reports/
├── README.md
├── requirements.txt
├── pyproject.toml
├── LICENSE
├── CHANGELOG.md
└── CITATION.cff
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
```

## Running Locally

```bash
streamlit run app.py
```

## Testing

```bash
python -m pytest
```

## Safety and Intended Use

This tool is for educational and demonstration purposes only. It is not a
medical device, does not provide diagnosis or treatment advice, and does not
replace a qualified clinician. Users with symptoms or health concerns should
seek medical advice. Emergency symptoms require urgent medical attention.

## Limitations

- Heuristic weights are not calibrated against clinical outcome datasets.
- Results are not individual medical predictions or treatment guidance.
- The app does not include all variables used in validated cardiovascular risk
  models, such as deprivation, full medication history, or complete comorbidity
  coding.
- Scenario results are model-estimated changes and do not guarantee individual
  risk reduction.
- Broad categories simplify complex real-world factors and should be interpreted
  cautiously.

## Roadmap

- Add validated screenshots for the hosted app.
- Add optional synthetic demo datasets for population-level dashboard examples.
- Add model cards with versioned assumptions and changelog links.
- Add richer accessibility QA and Streamlit visual regression captures.
- Add optional deployment instructions for Streamlit Community Cloud.

## Author

Dr. Muhammad Shoaib
