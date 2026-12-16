import pytest

from risk.services.risk_calculator import (
    RiskLevel,
    classify_wind,
    classify_rain,
    classify_snow,
    calculate_checkpoint_risk,
)


def test_wind_thresholds():
    assert classify_wind(24.9) == RiskLevel.LOW
    assert classify_wind(25) == RiskLevel.MODERATE
    assert classify_wind(35) == RiskLevel.HIGH
    assert classify_wind(45) == RiskLevel.SEVERE
    assert classify_wind(55) == RiskLevel.NO_TRAVEL


def test_rain_thresholds():
    assert classify_rain(0.09) == RiskLevel.LOW
    assert classify_rain(0.10) == RiskLevel.MODERATE
    assert classify_rain(0.25) == RiskLevel.HIGH
    assert classify_rain(0.50) == RiskLevel.SEVERE
    assert classify_rain(1.01) == RiskLevel.NO_TRAVEL


def test_snow_thresholds():
    assert classify_snow(0.49) == RiskLevel.LOW
    assert classify_snow(0.5) == RiskLevel.MODERATE
    assert classify_snow(1.0) == RiskLevel.HIGH
    assert classify_snow(2.0) == RiskLevel.SEVERE
    assert classify_snow(3.01) == RiskLevel.NO_TRAVEL


def test_any_load_no_travel_at_55_mph():
    weather = {
        "wind_mph": 55,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    result = calculate_checkpoint_risk(weather, 10000)

    assert result["risk_level"] == "No Travel"
    assert result["travel_allowed"] is False


def test_heavy_load_no_travel_at_45_mph():
    weather = {
        "wind_mph": 45,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    result = calculate_checkpoint_risk(weather, 35000)

    assert result["risk_level"] == "No Travel"


def test_heavy_load_severe_at_35_mph():
    weather = {
        "wind_mph": 35,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    result = calculate_checkpoint_risk(weather, 45000)

    assert result["risk_level"] == "Severe"


def test_exact_load_boundaries():
    weather = {
        "wind_mph": 45,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    # Exactly 30,000 lb does not trigger the >30,000 rule.
    assert calculate_checkpoint_risk(
        weather, 30000
    )["risk_level"] == "Severe"


def test_highest_weather_risk_wins():
    weather = {
        "wind_mph": 20,
        "rain_inches_per_hour": 0.6,
        "snow_inches_per_hour": 0,
    }

    result = calculate_checkpoint_risk(weather, 10000)

    assert result["risk_level"] == "Severe"


def test_rejects_negative_load():
    weather = {
        "wind_mph": 20,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    with pytest.raises(ValueError):
        calculate_checkpoint_risk(weather, -100)


@pytest.mark.parametrize(
    "load_weight",
    [True, "10000", float("nan"), float("inf")],
)
def test_rejects_invalid_load_weight(load_weight):
    weather = {
        "wind_mph": 20,
        "rain_inches_per_hour": 0,
        "snow_inches_per_hour": 0,
    }

    with pytest.raises(ValueError):
        calculate_checkpoint_risk(weather, load_weight)
