"""Smoke tests for the Streamlit front end."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")

RESULT_SECTIONS = (
    "What is behind your number",
    "What would bring it down",
    "How age changes the picture",
)


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(APP_PATH, default_timeout=30).run()


def page_text(app: AppTest) -> str:
    """Return the custom HTML the page has rendered."""

    return "\n".join(element.proto.body for element in app.get("html"))


def test_app_renders_every_section(app: AppTest) -> None:
    assert not app.exception
    text = page_text(app)
    for heading in ("Tell us about you", *RESULT_SECTIONS, "Common questions"):
        assert f"<h2>{heading}</h2>" in text
    assert "Example answers shown" in text


def test_example_button_loads_the_published_worked_example(app: AppTest) -> None:
    app.button(key="example_50, smoker").click().run()

    assert not app.exception
    assert app.session_state["age"] == 50
    assert app.session_state["tc"] == pytest.approx(6.3)
    assert app.session_state["hdl"] == pytest.approx(1.4)
    text = page_text(app)
    assert '<div class="result-value">6.3%</div>' in text
    assert "Stop smoking" in text
    assert "Example answers shown" not in text


def test_unit_switch_keeps_the_cholesterol_values(app: AppTest) -> None:
    app.button(key="example_50, smoker").click().run()
    app.radio(key="unit").set_value("mg/dL").run()

    assert not app.exception
    assert app.session_state["tc"] == pytest.approx(6.3, abs=0.02)
    assert "244 mg/dL" in page_text(app)

    app.radio(key="unit").set_value("mmol/L").run()

    assert app.session_state["tc"] == pytest.approx(6.3, abs=0.06)


def test_diabetes_hides_the_estimate(app: AppTest) -> None:
    app.checkbox(key="diabetes").check().run()

    assert not app.exception
    text = page_text(app)
    assert "not the right tool for you" in text
    assert 'class="result-value"' not in text
    for heading in RESULT_SECTIONS:
        assert f"<h2>{heading}</h2>" not in text
    assert "<h2>Common questions</h2>" in text


def test_ideal_profile_has_nothing_to_change(app: AppTest) -> None:
    app.slider(key="sbp").set_value(115).run()
    app.slider(key="tc_widget_mmol/L").set_value(3.8).run()

    assert not app.exception
    assert "Nothing to change here" in page_text(app)


def test_country_sets_the_risk_region(app: AppTest) -> None:
    """The worked example is 6.3% in a low-risk country and 8.8% in a high-risk one."""

    app.button(key="example_50, smoker").click().run()
    assert app.selectbox(key="country").value == "United Kingdom"
    assert '<div class="result-value">6.3%</div>' in page_text(app)

    app.selectbox(key="country").set_value("Poland").run()
    assert not app.exception
    assert '<div class="result-value">8.8%</div>' in page_text(app)
    assert len(app.selectbox) == 1


def test_another_country_asks_for_the_region(app: AppTest) -> None:
    app.button(key="example_50, smoker").click().run()
    app.selectbox(key="country").set_value("Another country").run()
    assert not app.exception
    assert "choose the group that fits it best" in page_text(app)

    app.selectbox(key="region").set_value("Very high").run()
    assert '<div class="result-value">15.1%</div>' in page_text(app)
