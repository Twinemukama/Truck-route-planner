"""Calculate risk scores from route and weather data."""

from enum import IntEnum
from math import isfinite


class RiskLevel(IntEnum):
    LOW = 1
    MODERATE = 2
    HIGH = 3
    SEVERE = 4
    NO_TRAVEL = 5


RISK_LABELS = {
    RiskLevel.LOW: "Low",
    RiskLevel.MODERATE: "Moderate",
    RiskLevel.HIGH: "High",
    RiskLevel.SEVERE: "Severe",
    RiskLevel.NO_TRAVEL: "No Travel",
}

VALID_RISK_SCORES = frozenset(int(level) for level in RiskLevel)


def classify_wind(wind_mph):
    if wind_mph < 25:
        return RiskLevel.LOW
    elif wind_mph < 35:
        return RiskLevel.MODERATE
    elif wind_mph < 45:
        return RiskLevel.HIGH
    elif wind_mph < 55:
        return RiskLevel.SEVERE
    else:
        return RiskLevel.NO_TRAVEL


def classify_rain(rain_inches_per_hour):
    if rain_inches_per_hour < 0.10:
        return RiskLevel.LOW
    elif rain_inches_per_hour < 0.25:
        return RiskLevel.MODERATE
    elif rain_inches_per_hour < 0.50:
        return RiskLevel.HIGH
    elif rain_inches_per_hour <= 1.00:
        return RiskLevel.SEVERE
    else:
        return RiskLevel.NO_TRAVEL


def classify_snow(snow_inches_per_hour):
    if snow_inches_per_hour < 0.5:
        return RiskLevel.LOW
    elif snow_inches_per_hour < 1.0:
        return RiskLevel.MODERATE
    elif snow_inches_per_hour < 2.0:
        return RiskLevel.HIGH
    elif snow_inches_per_hour <= 3.0:
        return RiskLevel.SEVERE
    else:
        return RiskLevel.NO_TRAVEL


def validate_measurements(weather, load_weight):
    if (
        isinstance(load_weight, bool)
        or not isinstance(load_weight, (int, float))
        or not isfinite(load_weight)
        or load_weight < 0
    ):
        raise ValueError("Load weight must be a finite non-negative number.")

    measurements = (
        weather["wind_mph"],
        weather["rain_inches_per_hour"],
        weather["snow_inches_per_hour"],
    )

    for value in measurements:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
        ):
            raise ValueError("Weather measurements must be numeric.")

        if not 0 <= value < float("inf"):
            raise ValueError("Weather measurements must be finite and non-negative.")


def calculate_checkpoint_risk(weather, load_weight):
    """
    Calculate weather and load risk for one checkpoint.

    Weather measurements:
        wind_mph
        rain_inches_per_hour
        snow_inches_per_hour

    Load weight:
        Pounds (lb)
    """

    validate_measurements(weather, load_weight)

    wind_risk = classify_wind(weather["wind_mph"])
    rain_risk = classify_rain(weather["rain_inches_per_hour"])
    snow_risk = classify_snow(weather["snow_inches_per_hour"])

    # Highest weather risk determines initial checkpoint risk.
    final_risk = max(wind_risk, rain_risk, snow_risk)

    # Apply additional truck-load restrictions.
    wind = weather["wind_mph"]

    if wind >= 55:
        final_risk = RiskLevel.NO_TRAVEL

    elif 45 <= wind < 55 and load_weight > 30000:
        final_risk = RiskLevel.NO_TRAVEL

    elif 35 <= wind < 45 and load_weight > 40000:
        final_risk = max(final_risk, RiskLevel.SEVERE)

    return {
        "wind_risk": RISK_LABELS[wind_risk],
        "rain_risk": RISK_LABELS[rain_risk],
        "snow_risk": RISK_LABELS[snow_risk],
        "risk_level": RISK_LABELS[final_risk],
        "risk_score": int(final_risk),
        "travel_allowed": final_risk != RiskLevel.NO_TRAVEL,
    }
