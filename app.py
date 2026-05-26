"""Streamlit app for the Health Risk Calculator prototype."""

from __future__ import annotations

from dataclasses import replace

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from health_risk.config import (
    DISCLAIMER_TEXT,
    INTENDED_USE,
    MODEL_VERSION,
    QRISK_INSPIRATION_NOTE,
    RISK_CATEGORIES,
    VALID_ALCOHOL_USE,
    VALID_DIABETES_STATUS,
    VALID_DIET_QUALITY,
    VALID_ETHNICITY,
    VALID_PHYSICAL_ACTIVITY,
    VALID_SEX,
    VALID_SMOKING_STATUS,
)
from health_risk.models import HealthProfile, RiskAssessmentResult, ScenarioComparison
from health_risk.report_generator import generate_csv_export, generate_pdf_report
from health_risk.risk_engine import score_profile
from health_risk.utils import profile_to_dict, result_to_dict
from health_risk.validation import calculate_bmi, validate_profile


st.set_page_config(
    page_title="Health Risk Calculator",
    page_icon=":material/monitor_heart:",
    layout="wide",
)


def default_profile() -> HealthProfile:
    """Return the default demonstration profile."""

    return HealthProfile(
        age=45,
        sex="Female",
        ethnicity="White / European",
        height_cm=170.0,
        weight_kg=76.0,
        smoking_status="Never",
        physical_activity="Moderate",
        alcohol_use="None or within low-risk guidance",
        diet_quality="Mixed",
        diabetes_status="No",
        systolic_bp=124,
        cholesterol_ratio=4.2,
        family_history=False,
        existing_cvd=False,
    )


def initialise_state() -> None:
    """Initialise Streamlit session state."""

    if "profile" not in st.session_state:
        st.session_state.profile = default_profile()
    if "assessment" not in st.session_state:
        st.session_state.assessment = score_profile(st.session_state.profile)
    if "scenario" not in st.session_state:
        st.session_state.scenario = None
    if "history" not in st.session_state:
        st.session_state.history = []


def inject_css() -> None:
    """Add small, app-specific styling."""

    st.markdown(
        """
        <style>
        .main .block-container {
            padding-top: 0.5rem;
            padding-bottom: 2rem;
        }
        .top-banner {
            background: linear-gradient(120deg, #0f4c75 0%, #1565a7 45%, #0d7da8 100%);
            border-radius: 10px;
            padding: 1.1rem 1.6rem 1.0rem 1.6rem;
            margin-bottom: 1.1rem;
            display: flex;
            align-items: center;
            gap: 1rem;
        }
        .top-banner .banner-icon {
            font-size: 2.4rem;
            line-height: 1;
            flex-shrink: 0;
        }
        .top-banner .banner-title {
            color: #ffffff;
            font-size: 1.7rem;
            font-weight: 700;
            margin: 0 0 0.1rem 0;
            letter-spacing: -0.01em;
        }
        .top-banner .banner-subtitle {
            color: #bfdbfe;
            font-size: 0.93rem;
            margin: 0;
        }
        .top-banner .banner-badges {
            margin-left: auto;
            display: flex;
            flex-direction: column;
            align-items: flex-end;
            gap: 0.3rem;
            flex-shrink: 0;
        }
        .banner-badge {
            background: rgba(255,255,255,0.15);
            color: #e0f2fe;
            border-radius: 99px;
            padding: 0.18rem 0.65rem;
            font-size: 0.75rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .hero {
            border: 1px solid #dbe4ee;
            border-radius: 8px;
            padding: 1.2rem 1.3rem;
            background: #f8fafc;
        }
        .hero h1 {
            margin: 0;
            color: #102033;
            font-size: 2.1rem;
            letter-spacing: 0;
        }
        .hero p {
            color: #334155;
            margin-bottom: 0;
            max-width: 920px;
        }
        .notice {
            border-left: 4px solid #0f766e;
            background: #f0fdfa;
            padding: 0.8rem 1rem;
            border-radius: 6px;
            color: #134e4a;
        }
        .safety {
            border-left: 4px solid #b45309;
            background: #fff7ed;
            padding: 0.8rem 1rem;
            border-radius: 6px;
            color: #7c2d12;
        }
        .metric-card {
            border: 1px solid #dbe4ee;
            border-radius: 8px;
            padding: 0.95rem;
            background: #ffffff;
            min-height: 108px;
        }
        .metric-card .label {
            color: #64748b;
            font-size: 0.84rem;
            margin-bottom: 0.25rem;
        }
        .metric-card .value {
            color: #0f172a;
            font-size: 1.55rem;
            font-weight: 700;
            line-height: 1.2;
        }
        .metric-card .caption {
            color: #475569;
            font-size: 0.84rem;
            margin-top: 0.35rem;
        }
        .band {
            border-radius: 6px;
            padding: 0.55rem 0.75rem;
            color: #ffffff;
            font-weight: 700;
            display: inline-block;
        }
        .small-muted {
            color: #64748b;
            font-size: 0.88rem;
        }
        .step-grid {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
            gap: 0.75rem;
            margin-top: 0.5rem;
        }
        .step-card {
            border: 1px solid #e2e8f0;
            border-radius: 8px;
            padding: 0.85rem 1rem;
            background: #ffffff;
        }
        .step-card .step-num {
            display: inline-block;
            background: #1565a7;
            color: #ffffff;
            border-radius: 99px;
            width: 1.55rem;
            height: 1.55rem;
            text-align: center;
            line-height: 1.55rem;
            font-size: 0.8rem;
            font-weight: 700;
            margin-bottom: 0.4rem;
        }
        .step-card .step-title {
            font-weight: 600;
            color: #0f172a;
            font-size: 0.94rem;
            margin-bottom: 0.2rem;
        }
        .step-card .step-desc {
            color: #475569;
            font-size: 0.84rem;
            margin: 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_banner() -> None:
    """Render the professional top banner shown on every page."""
    st.markdown(
        f"""
        <div class="top-banner">
          <div class="banner-icon">&#129728;</div>
          <div>
            <div class="banner-title">Health Risk Calculator</div>
            <div class="banner-subtitle">
              Explainable cardiometabolic risk-factor prototype &nbsp;&middot;&nbsp;
              Transparent scoring &nbsp;&middot;&nbsp; Educational use only
            </div>
          </div>
          <div class="banner-badges">
            <span class="banner-badge">Model {MODEL_VERSION}</span>
            <span class="banner-badge">Not a medical device</span>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_landing() -> None:
    st.markdown(f"<div class='notice'><strong>Intended use:</strong> {INTENDED_USE}</div>", unsafe_allow_html=True)
    st.markdown(f"<div class='safety'>{DISCLAIMER_TEXT}</div>", unsafe_allow_html=True)

    st.write("")
    st.subheader("How to use this app")
    st.markdown(
        "Work through the pages in order using the **sidebar on the left**. "
        "Each page builds on the previous one.",
        unsafe_allow_html=False,
    )

    st.markdown(
        """
        <div class="step-grid">
          <div class="step-card">
            <div class="step-num">1</div>
            <div class="step-title">Risk Assessment</div>
            <p class="step-desc">
              Enter your health profile across four sections: Demographics, Body Metrics,
              Lifestyle, and Clinical. Click <strong>Run Assessment</strong> to generate
              your demonstration score.
            </p>
          </div>
          <div class="step-card">
            <div class="step-num">2</div>
            <div class="step-title">Risk Factor Breakdown</div>
            <p class="step-desc">
              See exactly how each factor contributes to your score. A contribution chart
              shows risk-increasing and protective factors. A table gives the full
              explanation for every domain.
            </p>
          </div>
          <div class="step-card">
            <div class="step-num">3</div>
            <div class="step-title">Scenario Explorer</div>
            <p class="step-desc">
              Try a &ldquo;what-if&rdquo; scenario: change smoking status, weight,
              blood pressure, or activity level and see the model&rsquo;s estimated
              before-and-after score comparison.
            </p>
          </div>
          <div class="step-card">
            <div class="step-num">4</div>
            <div class="step-title">Report &amp; Export</div>
            <p class="step-desc">
              Download a PDF report (profile summary, score, top drivers, methodology,
              and disclaimer) or a CSV flat file for further analysis.
              Session history is also shown here.
            </p>
          </div>
          <div class="step-card">
            <div class="step-num">5</div>
            <div class="step-title">Methodology</div>
            <p class="step-desc">
              Read how the score is calculated: the additive point formula, BMI
              derivation, risk band thresholds, and a governance note about the
              heuristic weights.
            </p>
          </div>
          <div class="step-card">
            <div class="step-num">6</div>
            <div class="step-title">Limitations</div>
            <p class="step-desc">
              Understand what this model does <em>not</em> do: it is not clinically
              calibrated, not the official QRISK algorithm, and not a substitute
              for professional medical advice.
            </p>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.write("")


def render_metric_card(label: str, value: str, caption: str = "") -> None:
    st.markdown(
        f"""
        <div class="metric-card">
          <div class="label">{label}</div>
          <div class="value">{value}</div>
          <div class="caption">{caption}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_score_dashboard(profile: HealthProfile, result: RiskAssessmentResult) -> None:
    category_color = category_colour(result.category)
    cols = st.columns(4)
    with cols[0]:
        render_metric_card("Risk score", f"{result.normalised_score:.1f} / 100", result.confidence_note)
    with cols[1]:
        st.markdown(
            f"""
            <div class="metric-card">
              <div class="label">Risk band</div>
              <div class="value"><span class="band" style="background:{category_color};">{result.category}</span></div>
              <div class="caption">{result.category_description}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with cols[2]:
        render_metric_card("Calculated BMI", f"{profile.bmi:.1f}", "Derived from height and weight.")
    with cols[3]:
        render_metric_card("Top drivers", str(len(result.top_drivers)), "Positive scoring factors in this run.")

    st.progress(int(result.normalised_score), text=f"Model score: {result.normalised_score:.1f} / 100")
    if result.warnings:
        for warning in result.warnings:
            st.warning(warning)

    st.subheader("Plain-English Interpretation")
    st.write(result.interpretation)

    left, right = st.columns(2)
    with left:
        st.markdown("**Key model drivers**")
        if result.top_drivers:
            for driver in result.top_drivers[:4]:
                st.write(f"- {driver.factor}: {driver.points:+.1f} points")
        else:
            st.write("No positive scoring factors were returned for this profile.")
    with right:
        st.markdown("**Modifiable factor domains**")
        if result.modifiable_drivers:
            for driver in result.modifiable_drivers[:4]:
                st.write(f"- {driver.factor}: {driver.points:+.1f} points")
        else:
            st.write("No positive modifiable drivers were returned for this profile.")


def render_profile_form() -> None:
    profile: HealthProfile = st.session_state.profile

    with st.form("risk_profile_form"):
        st.subheader("Demographics")
        d1, d2, d3 = st.columns(3)
        with d1:
            age = st.number_input("Age", min_value=18, max_value=84, value=profile.age, step=1)
        with d2:
            sex = st.selectbox("Sex", VALID_SEX, index=VALID_SEX.index(profile.sex))
        with d3:
            ethnicity = st.selectbox(
                "Ethnicity/background",
                VALID_ETHNICITY,
                index=VALID_ETHNICITY.index(profile.ethnicity),
                help="Used only as a broad demonstration input, not as a personalised clinical estimate.",
            )

        st.subheader("Body Metrics")
        b1, b2, b3 = st.columns(3)
        with b1:
            height_cm = st.number_input("Height (cm)", min_value=120.0, max_value=220.0, value=profile.height_cm, step=0.5)
        with b2:
            weight_kg = st.number_input("Weight (kg)", min_value=35.0, max_value=250.0, value=profile.weight_kg, step=0.5)
        with b3:
            bmi = calculate_bmi(height_cm, weight_kg)
            st.metric("Calculated BMI", f"{bmi:.1f}")

        st.subheader("Lifestyle")
        l1, l2, l3, l4 = st.columns(4)
        with l1:
            smoking_status = st.selectbox(
                "Smoking status",
                VALID_SMOKING_STATUS,
                index=VALID_SMOKING_STATUS.index(profile.smoking_status),
            )
        with l2:
            physical_activity = st.selectbox(
                "Physical activity",
                VALID_PHYSICAL_ACTIVITY,
                index=VALID_PHYSICAL_ACTIVITY.index(profile.physical_activity),
            )
        with l3:
            alcohol_use = st.selectbox(
                "Alcohol use",
                VALID_ALCOHOL_USE,
                index=VALID_ALCOHOL_USE.index(profile.alcohol_use),
            )
        with l4:
            diet_quality = st.selectbox(
                "Diet quality",
                VALID_DIET_QUALITY,
                index=VALID_DIET_QUALITY.index(profile.diet_quality),
            )

        st.subheader("Clinical Risk-Factor Domains")
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            diabetes_status = st.selectbox(
                "Diabetes status",
                VALID_DIABETES_STATUS,
                index=VALID_DIABETES_STATUS.index(profile.diabetes_status),
            )
        with c2:
            systolic_bp = st.number_input(
                "Systolic BP (mmHg)",
                min_value=80,
                max_value=240,
                value=profile.systolic_bp,
                step=1,
            )
        with c3:
            cholesterol_ratio = st.number_input(
                "Cholesterol/HDL ratio",
                min_value=1.5,
                max_value=10.0,
                value=profile.cholesterol_ratio,
                step=0.1,
            )
        with c4:
            family_history = st.checkbox(
                "Premature CVD family history",
                value=profile.family_history,
                help="First-degree family history is represented as a broad background risk domain.",
            )

        existing_cvd = st.checkbox(
            "Existing cardiovascular disease",
            value=profile.existing_cvd,
            help="Selecting this adds a warning because primary-prevention style scores are not designed for established disease.",
        )

        submitted = st.form_submit_button("Run Assessment", use_container_width=True)

    new_profile = HealthProfile(
        age=int(age),
        sex=sex,
        ethnicity=ethnicity,
        height_cm=float(height_cm),
        weight_kg=float(weight_kg),
        smoking_status=smoking_status,
        physical_activity=physical_activity,
        alcohol_use=alcohol_use,
        diet_quality=diet_quality,
        diabetes_status=diabetes_status,
        systolic_bp=int(systolic_bp),
        cholesterol_ratio=float(cholesterol_ratio),
        family_history=bool(family_history),
        existing_cvd=bool(existing_cvd),
    )

    issues = validate_profile(new_profile)
    if issues:
        for issue in issues:
            st.error(issue)
        return

    if submitted:
        result = score_profile(new_profile)
        st.session_state.profile = new_profile
        st.session_state.assessment = result
        st.session_state.scenario = None
        st.session_state.history.append(
            {
                **profile_to_dict(new_profile),
                **result_to_dict(result),
            }
        )
        st.success("Assessment updated.")


def render_breakdown(result: RiskAssessmentResult) -> None:
    data = contribution_frame(result)
    st.plotly_chart(contribution_bar_chart(data), use_container_width=True)

    grouped = (
        data.assign(group=data["modifiable"].map({True: "Modifiable", False: "Non-modifiable"}))
        .groupby("group", as_index=False)["positive_points"]
        .sum()
    )
    st.plotly_chart(grouped_contribution_chart(grouped), use_container_width=True)

    display = data[["factor", "points", "direction", "modifiable", "explanation"]].rename(
        columns={
            "factor": "Factor",
            "points": "Points",
            "direction": "Direction",
            "modifiable": "Modifiable",
            "explanation": "Model explanation",
        }
    )
    st.dataframe(display, use_container_width=True, hide_index=True)


def contribution_frame(result: RiskAssessmentResult) -> pd.DataFrame:
    rows = [
        {
            "factor": item.factor,
            "points": item.points,
            "positive_points": max(item.points, 0.0),
            "direction": item.direction,
            "modifiable": item.modifiable,
            "explanation": item.explanation,
        }
        for item in result.factor_contributions
    ]
    return pd.DataFrame(rows).sort_values("points", ascending=True)


def contribution_bar_chart(data: pd.DataFrame) -> go.Figure:
    chart = px.bar(
        data,
        x="points",
        y="factor",
        color="direction",
        orientation="h",
        color_discrete_map={
            "risk": "#b45309",
            "protective": "#2f7d5c",
            "neutral": "#64748b",
        },
        labels={"points": "Score contribution", "factor": "Risk-factor domain"},
        title="Risk-Factor Contribution Analysis",
    )
    chart.update_layout(height=480, legend_title_text="", margin=dict(l=10, r=10, t=60, b=10))
    chart.add_vline(x=0, line_width=1, line_color="#475569")
    return chart


def grouped_contribution_chart(data: pd.DataFrame) -> go.Figure:
    chart = px.bar(
        data,
        x="group",
        y="positive_points",
        color="group",
        color_discrete_map={"Modifiable": "#0f766e", "Non-modifiable": "#475569"},
        labels={"positive_points": "Positive contribution points", "group": "Factor type"},
        title="Modifiable vs Non-Modifiable Contribution",
    )
    chart.update_layout(height=320, showlegend=False, margin=dict(l=10, r=10, t=60, b=10))
    return chart


def render_scenario_explorer() -> None:
    profile: HealthProfile = st.session_state.profile
    baseline: RiskAssessmentResult = st.session_state.assessment

    st.write(
        "Compare the current profile with a changed scenario. This shows a "
        "model-estimated change, not a guaranteed or clinically calibrated risk reduction."
    )

    with st.form("scenario_form"):
        s1, s2, s3, s4 = st.columns(4)
        with s1:
            scenario_smoking = st.selectbox(
                "Scenario smoking status",
                VALID_SMOKING_STATUS,
                index=VALID_SMOKING_STATUS.index("Never" if profile.smoking_status.startswith("Current") else profile.smoking_status),
            )
        with s2:
            target_weight = st.number_input(
                "Scenario weight (kg)",
                min_value=35.0,
                max_value=250.0,
                value=float(profile.weight_kg),
                step=0.5,
            )
        with s3:
            scenario_bp = st.number_input(
                "Scenario systolic BP",
                min_value=80,
                max_value=240,
                value=int(profile.systolic_bp),
                step=1,
            )
        with s4:
            scenario_activity = st.selectbox(
                "Scenario activity",
                VALID_PHYSICAL_ACTIVITY,
                index=VALID_PHYSICAL_ACTIVITY.index(
                    "Moderate" if profile.physical_activity in {"Low", "Very low"} else profile.physical_activity
                ),
            )
        run = st.form_submit_button("Compare Scenario", use_container_width=True)

    scenario_profile = replace(
        profile,
        smoking_status=scenario_smoking,
        weight_kg=float(target_weight),
        systolic_bp=int(scenario_bp),
        physical_activity=scenario_activity,
    )
    scenario_result = score_profile(scenario_profile)
    comparison = ScenarioComparison(
        baseline_profile=profile,
        scenario_profile=scenario_profile,
        baseline_result=baseline,
        scenario_result=scenario_result,
    )
    if run:
        st.session_state.scenario = comparison

    comparison = st.session_state.scenario or comparison
    delta = comparison.delta_score
    c1, c2, c3 = st.columns(3)
    with c1:
        render_metric_card("Current score", f"{comparison.baseline_result.normalised_score:.1f} / 100")
    with c2:
        render_metric_card("Scenario score", f"{comparison.scenario_result.normalised_score:.1f} / 100")
    with c3:
        render_metric_card("Model-estimated change", f"{delta:+.1f} points", "Negative means lower model score.")

    comparison_data = pd.DataFrame(
        {
            "Profile": ["Current", comparison.label],
            "Score": [
                comparison.baseline_result.normalised_score,
                comparison.scenario_result.normalised_score,
            ],
        }
    )
    chart = px.bar(
        comparison_data,
        x="Profile",
        y="Score",
        color="Profile",
        color_discrete_map={"Current": "#475569", comparison.label: "#0f766e"},
        range_y=[0, 100],
        title="Current vs Scenario Score",
    )
    chart.update_layout(height=360, showlegend=False, margin=dict(l=10, r=10, t=60, b=10))
    st.plotly_chart(chart, use_container_width=True)


def render_report_export() -> None:
    profile: HealthProfile = st.session_state.profile
    result: RiskAssessmentResult = st.session_state.assessment
    scenario = st.session_state.scenario

    st.subheader("Current Export Package")
    st.write("Exports include inputs, outputs, factor contributions, model version, and safety wording.")

    pdf_bytes = generate_pdf_report(profile, result, scenario)
    csv_text = generate_csv_export(profile, result, scenario)

    d1, d2 = st.columns(2)
    with d1:
        st.download_button(
            "Download PDF Report",
            data=pdf_bytes,
            file_name="health_risk_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download CSV Export",
            data=csv_text,
            file_name="health_risk_export.csv",
            mime="text/csv",
            use_container_width=True,
        )

    if st.session_state.history:
        st.subheader("Session History")
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True, hide_index=True)
    else:
        st.caption("Session history will appear after you run an assessment.")


def render_methodology() -> None:
    st.subheader("Methodology")
    st.write(
        "The model is a transparent weighted point score. Positive points increase "
        "the demonstration score and negative points represent protective or "
        "lower-risk factors. The final score is bounded to 0-100."
    )
    st.code("BMI = weight_kg / (height_m ** 2)", language="text")
    st.write(QRISK_INSPIRATION_NOTE)

    st.markdown("**Risk bands**")
    bands = pd.DataFrame(
        [
            {
                "Band": item["name"],
                "Minimum": item["min"],
                "Maximum": item["max"],
                "Meaning": item["description"],
            }
            for item in RISK_CATEGORIES
        ]
    )
    st.dataframe(bands, use_container_width=True, hide_index=True)

    st.markdown("**Model governance note**")
    st.write(
        "Weights are heuristic demonstration values held in health_risk/config.py. "
        "They are intended for explainability and software demonstration, not for "
        "clinical calibration or individual medical prediction."
    )


def render_limitations() -> None:
    st.subheader("Limitations and Safe Use")
    st.markdown(f"<div class='safety'>{DISCLAIMER_TEXT}</div>", unsafe_allow_html=True)
    st.write(
        "- Not a medical device and not for clinical use.\n"
        "- Not the official QRISK algorithm and not a 10-year clinical risk estimate.\n"
        "- Does not include deprivation, medication history, full comorbidity coding, lab uncertainty, or longitudinal outcomes.\n"
        "- Uses broad categories and heuristic weights, so results should be treated as educational demonstrations.\n"
        "- Scenario outputs are model-estimated comparisons and do not guarantee individual benefit."
    )


def render_sidebar() -> str:
    st.sidebar.title("Health Risk Calculator")
    section = st.sidebar.radio(
        "Navigation",
        (
            "Overview",
            "Risk Assessment",
            "Risk Factor Breakdown",
            "Scenario Explorer",
            "Report & Export",
            "Methodology",
            "Limitations",
        ),
    )

    st.sidebar.divider()
    st.sidebar.caption("Model")
    st.sidebar.write(f"Version: {MODEL_VERSION}")
    st.sidebar.write("Simplified cardiovascular risk prototype")

    st.sidebar.divider()
    with st.sidebar.expander("About this prototype", expanded=False):
        st.write(INTENDED_USE)
        st.write(QRISK_INSPIRATION_NOTE)

    with st.sidebar.expander("Disclaimer", expanded=False):
        st.write(DISCLAIMER_TEXT)

    st.sidebar.divider()
    st.sidebar.caption("Export options")
    st.sidebar.download_button(
        "PDF",
        data=generate_pdf_report(
            st.session_state.profile,
            st.session_state.assessment,
            st.session_state.scenario,
        ),
        file_name="health_risk_report.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
    st.sidebar.download_button(
        "CSV",
        data=generate_csv_export(
            st.session_state.profile,
            st.session_state.assessment,
            st.session_state.scenario,
        ),
        file_name="health_risk_export.csv",
        mime="text/csv",
        use_container_width=True,
    )
    return section


def category_colour(category_name: str) -> str:
    for category in RISK_CATEGORIES:
        if category["name"] == category_name:
            return str(category["color"])
    return "#475569"


def main() -> None:
    initialise_state()
    inject_css()
    section = render_sidebar()
    render_banner()

    if section == "Overview":
        render_landing()
        st.subheader("Current Demonstration Snapshot")
        render_score_dashboard(st.session_state.profile, st.session_state.assessment)
    elif section == "Risk Assessment":
        st.title("Risk Assessment")
        render_profile_form()
        render_score_dashboard(st.session_state.profile, st.session_state.assessment)
    elif section == "Risk Factor Breakdown":
        st.title("Risk Factor Breakdown")
        render_breakdown(st.session_state.assessment)
    elif section == "Scenario Explorer":
        st.title("Scenario Explorer")
        render_scenario_explorer()
    elif section == "Report & Export":
        st.title("Report & Export")
        render_report_export()
    elif section == "Methodology":
        st.title("Methodology")
        render_methodology()
    else:
        st.title("Limitations")
        render_limitations()

    st.caption("Educational demonstration only. Not for clinical use. Not a medical device.")


if __name__ == "__main__":
    main()
