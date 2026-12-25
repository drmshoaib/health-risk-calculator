# Changelog

## 0.4.1 - 2026-12-25

- Rebuilt the front end as a full-width, consumer-facing page: a hero with a
  call to action, the questions and the result side by side, cards for what is
  behind the estimate and what would lower it, the risk-by-age chart, a short
  explanation of the model and common questions.
- Rewrote the page in plain language and moved the equations and working into
  an expander.
- Added suggested changes with links to NHS advice, a note while example
  answers are shown, and a fixed result bar at phone width.
- Moved the navigation below the toolbar that Streamlit Community Cloud lays
  over the top of the page, where its links could not be clicked.
- The form asks for the country and looks up its SCORE2 risk region, in place
  of asking for the region. The 56 countries are those listed in the ESC 2021
  prevention guideline; for any other country the form asks for the region.

## 0.4.0 - 2026-12-25

- Replaced the heuristic point score with SCORE2 (Eur Heart J 2021;42:2439),
  including regional recalibration and the ESC 2021 age-specific risk
  categories. The model covers ages 40 to 69 without diabetes or previous
  cardiovascular disease.
- Added reference tests that reproduce the eight worked-example risks in
  Supplementary methods Table 4 of the SCORE2 paper.
- Added an exact decomposition of each estimate relative to a person of the
  same age and sex at reference levels.
- Rebuilt the Streamlit front end as a single page: live estimate, icon array,
  category scale, contribution chart, scenario comparison, risk-by-age curve
  and a step-by-step calculation. Added mg/dL input for cholesterol.
- Updated the PDF and CSV exports for the new model.
- Bounded dependency versions and fixed the README filename in pyproject.toml.

## 0.3.0 - 2026-05-25

- Repositioned the project as an educational, explainable health-risk prototype.
- Moved risk logic into a typed `health_risk` package.
- Added transparent heuristic model configuration, validation, interpretation,
  PDF export, and CSV export.
- Rebuilt the Streamlit interface with professional navigation, dashboard
  outputs, contribution charts, scenario comparison, and safe-use wording.
- Added pytest coverage for BMI, validation, scoring, monotonicity,
  interpretation, PDF export, and CSV export.
- Added project hygiene files, citation metadata, MIT license, and CI workflow.
