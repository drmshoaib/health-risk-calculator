# Health Risk Calculator

[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/)
[![Tests](https://github.com/drmshoaib/health-risk-calculator/actions/workflows/tests.yml/badge.svg)](https://github.com/drmshoaib/health-risk-calculator/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A calculator for 10-year cardiovascular risk that shows its working. It applies SCORE2, the model the European Society of Cardiology adopted in 2021 for people aged 40 to 69, and explains how each input moves the estimate.

Live demo: [health-risk-calculator.streamlit.app](https://health-risk-calculator.streamlit.app)

![The top of the page](assets/screenshots/overview.png)

![The questions and the result for the worked example from the SCORE2 paper](assets/screenshots/calculator.png)

> This is an educational tool. It is not a medical device and does not replace a clinical assessment. The estimate describes a group of people with similar measurements, not a prediction for one person.

## What it does

The app asks six questions: age, sex, current smoking, systolic blood pressure, total cholesterol and HDL cholesterol, plus the country, from which it takes the SCORE2 risk region. It returns the 10-year risk of a first fatal or non-fatal heart attack or stroke, and then:

- places the estimate in the ESC 2021 category for the person's age;
- compares it with a person of the same age and sex at ideal levels;
- shows how many percentage points each answer adds or removes;
- shows the estimate after stopping smoking, a 10 mmHg lower blood pressure and a 1 mmol/L lower cholesterol, with links to NHS advice;
- lets the user set their own changes and compare the two estimates;
- plots the estimate for the same answers at every age from 40 to 69;
- lays out the calculation step by step, with the published coefficients;
- exports the result as a PDF or CSV.

The page is written for the public. The equations and working sit behind a "The science" expander. Cholesterol can be entered in mmol/L or mg/dL. The app holds answers in the server session while the page is open and does not store them.

## The model

SCORE2 is a sex-specific competing-risk model derived from 45 cohorts in 13 countries (677,684 people, 30,121 cardiovascular events) and recalibrated to four European risk regions.

> SCORE2 working group and ESC Cardiovascular Risk Collaboration. SCORE2 risk prediction algorithms: new models to estimate 10-year risk of cardiovascular disease in Europe. *Eur Heart J* 2021;42(25):2439-2454. [doi:10.1093/eurheartj/ehab309](https://doi.org/10.1093/eurheartj/ehab309)

With transformed age `a = (age - 60) / 5` and transformed risk factors `x_i`:

```text
lp      = b_age * a + sum_i (b_i + b_i_age * a) * x_i
r_uncal = 1 - S0 ^ exp(lp)
r       = 1 - exp(-exp(scale1 + scale2 * ln(-ln(1 - r_uncal))))
```

| Input | Transformation | b (men) | b with age (men) | b (women) | b with age (women) |
|---|---|---|---|---|---|
| Age | (age - 60) / 5 | 0.3742 | | 0.4648 | |
| Current smoking | 1 or 0 | 0.6012 | -0.0755 | 0.7744 | -0.1088 |
| Systolic blood pressure | (SBP - 120) / 20 | 0.2777 | -0.0255 | 0.3131 | -0.0277 |
| Total cholesterol (mmol/L) | TC - 6 | 0.1458 | -0.0281 | 0.1002 | -0.0226 |
| HDL cholesterol (mmol/L) | (HDL - 1.3) / 0.5 | -0.2698 | 0.0426 | -0.2606 | 0.0613 |

Baseline 10-year survival `S0` is 0.9605 for men and 0.9776 for women.

| Region | scale1, scale2 (men) | scale1, scale2 (women) |
|---|---|---|
| Low | -0.5699, 0.7476 | -0.7380, 0.7019 |
| Moderate | -0.1565, 0.8009 | -0.3143, 0.7701 |
| High | 0.3207, 0.9360 | 0.5710, 0.9369 |
| Very high | 0.5836, 0.8294 | 0.9412, 0.8329 |

The low-risk region includes the United Kingdom. The app asks for the country and looks up its region from the lists in the ESC 2021 prevention guideline (56 countries, in `health_risk/config.py`). For a country outside those lists it asks for the region directly.

The ESC 2021 prevention guideline reads the result against age-specific thresholds:

| Age | Low to moderate | High | Very high |
|---|---|---|---|
| 40 to 49 | below 2.5% | 2.5% to under 7.5% | 7.5% or more |
| 50 to 69 | below 5% | 5% to under 10% | 10% or more |

All of these values live in [`health_risk/config.py`](health_risk/config.py).

### How the breakdown works

Since `ln(-ln(1 - r_uncal)) = ln(-ln S0) + lp`, the calibrated model is linear in the predictor on the complementary log-log scale:

```text
cloglog(r) = scale1 + scale2 * (ln(-ln S0) + lp)
```

For a reference person of the same age, sex and region, each input therefore contributes the term

```text
c_i = scale2 * (b_i + b_i_age * a) * (x_i - x_i_ref)
```

and the terms sum exactly to `cloglog(r) - cloglog(r_ref)`. `exp(c_i)` is the multiplier the app reports for each input. The app also reports the estimate with one input alone moved to its reference level, which is easier to read but does not add up exactly.

The reference person is a non-smoker with systolic blood pressure 120 mmHg, total cholesterol 4.0 mmol/L and HDL cholesterol 1.3 mmol/L, the model's centring value for HDL. This choice belongs to the app and is not part of SCORE2; it is set in `REFERENCE_LEVELS`. The page calls these the ideal levels.

## Verification

Supplementary methods Table 4 of the SCORE2 paper works through a 50-year-old current smoker with systolic blood pressure 140 mmHg, total cholesterol 6.3 mmol/L and HDL cholesterol 1.4 mmol/L. The engine reproduces all eight published risks:

| Region | Men | Women |
|---|---|---|
| Low | 6.3% | 4.3% |
| Moderate | 8.1% | 5.2% |
| High | 8.8% | 7.1% |
| Very high | 15.1% | 14.1% |

[`tests/test_reference_values.py`](tests/test_reference_values.py) holds these checks and pins the published coefficients. The rest of the suite tests that risk rises with each adverse change across a grid of 2,880 profiles, that the breakdown sums exactly, the category thresholds, input validation, the exports and the Streamlit app itself.

## Quick start

```bash
git clone https://github.com/drmshoaib/health-risk-calculator.git
cd health-risk-calculator
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Run the tests with `python -m pytest`.

Use a fresh virtual environment. The app has been run on Streamlit 1.69, pandas 3.1, Plotly 7.3 and ReportLab 5.2.

## Using the engine without the app

```python
from health_risk import HealthProfile, score_profile

profile = HealthProfile(
    age=50,
    sex="Male",
    smoker=True,
    systolic_bp=140,
    total_cholesterol=6.3,   # mmol/L
    hdl_cholesterol=1.4,     # mmol/L
    region="Low",
)

result = score_profile(profile)
print(f"{result.risk_percent:.1f}%  {result.category}")   # 6.3%  High
for item in result.factor_contributions:
    print(item.factor, f"x {item.hazard_multiplier:.2f}", f"{item.risk_if_reference:.1f}%")
```

`score_profile` raises `ValueError` for inputs out of range and for profiles the model does not cover.

## Project structure

```text
app.py                      Streamlit front end
.streamlit/config.toml      Theme
health_risk/
  config.py                 Published SCORE2 parameters and app settings
  models.py                 HealthProfile, RiskAssessmentResult, FactorContribution
  risk_engine.py            SCORE2 equation, breakdown, risk by age, scenarios
  interpretation.py         ESC categories and plain-English wording
  validation.py             Input ranges, model scope, unit conversion
  report_generator.py       PDF and CSV export
tests/                      Reference, property, export and app tests
examples/sample_profile.json
reports/sample_risk_report.pdf
```

## Scope and limits

- SCORE2 covers ages 40 to 69. People aged 70 and over need SCORE2-OP, which this project does not implement.
- It does not apply to people with diabetes or previous cardiovascular disease, and the app declines to score those profiles. It is also not designed for chronic kidney disease or familial hypercholesterolaemia.
- The equation does not use family history, ethnicity, body weight or kidney function.
- A scenario gives the estimate for a person who has those measurements. Someone who changes a risk factor does not acquire that risk at once.
- UK clinical practice uses QRISK3, which NICE recommends. SCORE2 results will differ from QRISK3 results.
- The tool is published for education. Whether a risk calculator is a medical device depends on its stated purpose; anyone adapting this code for clinical or consumer use should check the regulatory position first.

## Citation

```bibtex
@software{shoaib2026healthriskcalculator,
  author  = {Shoaib, Muhammad},
  title   = {Health Risk Calculator: SCORE2 with an exact breakdown of each estimate},
  year    = {2026},
  url     = {https://github.com/drmshoaib/health-risk-calculator},
  version = {0.4.1}
}
```

Please also cite the SCORE2 paper when you use the model.

## Author

Dr. Muhammad Shoaib. Released under the MIT licence.
