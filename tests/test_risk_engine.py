from __future__ import annotations

import itertools
import math
from dataclasses import replace

import pytest

from health_risk.config import (
    AGE_RANGE,
    COUNTRIES,
    COUNTRY_REGIONS,
    DEFAULT_COUNTRY,
    REFERENCE_LEVELS,
    REGION_COUNTRIES,
    RISK_CATEGORY_NAMES,
    VALID_REGIONS,
)
from health_risk.models import HealthProfile
from health_risk.risk_engine import (
    compare_scenario,
    reference_profile,
    risk_by_age,
    score_profile,
    ten_year_risk,
)


def cloglog(risk_percent: float) -> float:
    return math.log(-math.log(1.0 - risk_percent / 100.0))


def grid_profiles() -> list[HealthProfile]:
    """A grid across the model's range, both sexes and all regions."""

    return [
        HealthProfile(age, sex, smoker, sbp, total, hdl, region)
        for age, sex, smoker, sbp, total, hdl, region in itertools.product(
            (40, 49, 50, 60, 69),
            ("Female", "Male"),
            (False, True),
            (100.0, 120.0, 150.0, 180.0),
            (4.0, 6.0, 8.0),
            (0.8, 1.3, 2.0),
            VALID_REGIONS,
        )
    ]


def test_result_is_structured(valid_profile) -> None:
    result = score_profile(valid_profile)

    assert 0.0 < result.risk_percent < 100.0
    assert result.category in RISK_CATEGORY_NAMES
    assert len(result.factor_contributions) == 4
    assert result.relative_risk == pytest.approx(
        result.risk_percent / result.reference_risk_percent
    )


def test_risk_is_a_probability_across_the_grid() -> None:
    for profile in grid_profiles():
        assert 0.0 < ten_year_risk(profile) < 1.0


def test_contributions_sum_exactly_to_the_difference_from_reference() -> None:
    for profile in grid_profiles():
        result = score_profile(profile)
        total = sum(item.log_hazard for item in result.factor_contributions)
        expected = cloglog(result.risk_percent) - cloglog(result.reference_risk_percent)

        assert total == pytest.approx(expected, abs=1e-9)


def test_reference_person_has_no_contributions() -> None:
    profile = HealthProfile(
        age=55,
        sex="Female",
        smoker=REFERENCE_LEVELS.smoker,
        systolic_bp=REFERENCE_LEVELS.systolic_bp,
        total_cholesterol=REFERENCE_LEVELS.total_cholesterol,
        hdl_cholesterol=REFERENCE_LEVELS.hdl_cholesterol,
    )
    result = score_profile(profile)

    assert reference_profile(profile) == profile
    assert result.risk_percent == pytest.approx(result.reference_risk_percent)
    assert all(item.direction == "neutral" for item in result.factor_contributions)
    assert all(item.risk_difference == pytest.approx(0.0) for item in result.factor_contributions)


def test_risk_rises_with_each_adverse_change_across_the_grid() -> None:
    for profile in grid_profiles():
        risk = ten_year_risk(profile)

        assert ten_year_risk(replace(profile, systolic_bp=profile.systolic_bp + 10)) > risk
        assert ten_year_risk(replace(profile, total_cholesterol=profile.total_cholesterol + 0.5)) > risk
        assert ten_year_risk(replace(profile, hdl_cholesterol=profile.hdl_cholesterol - 0.2)) > risk
        if not profile.smoker:
            assert ten_year_risk(replace(profile, smoker=True)) > risk


def test_risk_rises_with_age(valid_profile) -> None:
    risks = [risk for _, risk in risk_by_age(valid_profile)]

    assert len(risks) == AGE_RANGE[1] - AGE_RANGE[0] + 1
    assert all(later > earlier for earlier, later in zip(risks, risks[1:]))


def test_regions_are_ordered_for_the_worked_example(valid_profile) -> None:
    risks = [ten_year_risk(replace(valid_profile, region=region)) for region in VALID_REGIONS]

    assert risks == sorted(risks)


def test_single_factor_reset_matches_a_direct_calculation(valid_profile) -> None:
    result = score_profile(valid_profile)
    by_name = {item.factor: item for item in result.factor_contributions}
    non_smoker = score_profile(replace(valid_profile, smoker=False))

    assert by_name["Smoking"].risk_if_reference == pytest.approx(non_smoker.risk_percent)
    assert by_name["Smoking"].risk_difference == pytest.approx(
        result.risk_percent - non_smoker.risk_percent
    )
    assert by_name["Smoking"].hazard_multiplier > 1.0
    assert by_name["HDL cholesterol"].direction == "lowers"


def test_scenario_comparison_reports_the_change(valid_profile) -> None:
    comparison = compare_scenario(valid_profile, replace(valid_profile, smoker=False, systolic_bp=125.0))

    assert comparison.delta_risk < 0
    assert comparison.delta_risk == pytest.approx(
        comparison.scenario_result.risk_percent - comparison.baseline_result.risk_percent
    )


@pytest.mark.parametrize(
    "change",
    [{"diabetes": True}, {"existing_cvd": True}, {"age": 39}, {"age": 70}, {"sex": "Other"}],
)
def test_scoring_refuses_profiles_outside_the_model(valid_profile, change) -> None:
    with pytest.raises(ValueError):
        score_profile(replace(valid_profile, **change))


def test_every_country_belongs_to_exactly_one_region() -> None:
    """The ESC 2021 guideline lists 10, 13, 10 and 23 countries in the four regions."""

    assert tuple(REGION_COUNTRIES) == VALID_REGIONS
    assert [len(REGION_COUNTRIES[region]) for region in VALID_REGIONS] == [10, 13, 10, 23]
    listed = [country for countries in REGION_COUNTRIES.values() for country in countries]
    assert len(listed) == len(set(listed)) == len(COUNTRIES) == 56
    assert COUNTRY_REGIONS[DEFAULT_COUNTRY] == "Low"
    assert COUNTRY_REGIONS["Germany"] == "Moderate"
    assert COUNTRY_REGIONS["Poland"] == "High"
    assert COUNTRY_REGIONS["Romania"] == "Very high"
