"""Smoke tests for the Streamlit front end."""

from __future__ import annotations

from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

APP_PATH = str(Path(__file__).resolve().parents[1] / "app.py")


@pytest.fixture
def app() -> AppTest:
    return AppTest.from_file(APP_PATH, default_timeout=30).run()


def test_app_renders_the_estimate_and_all_tabs(app: AppTest) -> None:
    assert not app.exception
    assert [tab.label for tab in app.tabs] == [
        "What drives it",
        "What if",
        "Across ages",
        "How it works",
        "Download",
    ]


def test_example_button_loads_the_published_worked_example(app: AppTest) -> None:
    app.button(key="example_Smoker, 50").click().run()

    assert not app.exception
    assert app.session_state["age"] == 50
    assert app.session_state["tc"] == pytest.approx(6.3)
    assert app.session_state["hdl"] == pytest.approx(1.4)


def test_unit_switch_keeps_the_cholesterol_values(app: AppTest) -> None:
    app.button(key="example_Smoker, 50").click().run()
    app.radio(key="unit").set_value("mg/dL").run()

    assert not app.exception
    assert app.session_state["tc"] == pytest.approx(6.3, abs=0.02)

    app.radio(key="unit").set_value("mmol/L").run()

    assert app.session_state["tc"] == pytest.approx(6.3, abs=0.06)


def test_diabetes_hides_the_estimate(app: AppTest) -> None:
    app.checkbox(key="diabetes").check().run()

    assert not app.exception
    assert len(app.tabs) == 0
