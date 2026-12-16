"""Open-Meteo weather service client."""

import requests

from datetime import datetime, timezone
from math import isfinite


OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

MM_TO_INCHES = 1 / 25.4
CM_TO_INCHES = 1 / 2.54


class WeatherServiceError(Exception):
    """Raised when weather data cannot be retrieved or interpreted."""


def parse_datetime(value):
    """Parse an ISO datetime and convert it to UTC."""

    if isinstance(value, datetime):
        result = value
    else:
        result = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

    if result.tzinfo is None:
        raise ValueError("Arrival time must be timezone-aware.")

    return result.astimezone(timezone.utc)


def fetch_weather_for_checkpoints(checkpoints):
    """
    Fetch weather forecasts for multiple route checkpoints.

    Each checkpoint must contain:
        latitude
        longitude
        estimated_arrival

    Returns normalised weather data in:
        Wind: mph
        Rain: inches/hour
        Snow: inches/hour
    """

    if not checkpoints:
        return []

    for checkpoint in checkpoints:
        lat = checkpoint["latitude"]
        lon = checkpoint["longitude"]

        if not (
            isfinite(float(lat))
            and isfinite(float(lon))
            and -90 <= float(lat) <= 90
            and -180 <= float(lon) <= 180
        ):
            raise ValueError("Invalid checkpoint coordinates.")

    try:
        arrival_times = [
            parse_datetime(cp["estimated_arrival"])
            for cp in checkpoints
        ]
    except (ValueError, TypeError, KeyError) as exc:
        raise ValueError("Invalid checkpoint arrival time.") from exc

    # Open-Meteo supports multiple locations in one request.
    latitudes = ",".join(
        str(cp["latitude"]) for cp in checkpoints
    )

    longitudes = ",".join(
        str(cp["longitude"]) for cp in checkpoints
    )

    params = {
        "latitude": latitudes,
        "longitude": longitudes,
        "hourly": "wind_speed_10m,rain,snowfall",
        "wind_speed_unit": "mph",
        "timezone": "UTC",
        "forecast_days": 3,
    }

    try:
        response = requests.get(
            OPEN_METEO_URL,
            params=params,
            timeout=30,
        )

        response.raise_for_status()
        data = response.json()

    except (requests.RequestException, ValueError) as exc:
        raise WeatherServiceError(
            "Unable to retrieve weather forecasts."
        ) from exc

    # Open-Meteo returns a dictionary for one location
    # and a list for multiple locations.
    if not isinstance(data, (dict, list)):
        raise WeatherServiceError("Weather response has an invalid format.")

    locations = data if isinstance(data, list) else [data]

    if len(locations) != len(checkpoints):
        raise WeatherServiceError(
            "Weather response does not match checkpoint count."
        )

    results = []

    for index, (checkpoint, arrival, location) in enumerate(
        zip(checkpoints, arrival_times, locations)
    ):
        if not isinstance(location, dict):
            raise WeatherServiceError(
                f"Invalid forecast data for checkpoint {index + 1}."
            )

        hourly = location.get("hourly")
        if not isinstance(hourly, dict):
            raise WeatherServiceError(
                f"Invalid hourly forecast for checkpoint {index + 1}."
            )

        times = hourly.get("time", [])

        measurement_names = (
            "wind_speed_10m",
            "rain",
            "snowfall",
        )
        measurements = [hourly.get(name) for name in measurement_names]

        if not isinstance(times, list) or not times:
            raise WeatherServiceError(
                f"No hourly forecast for checkpoint {index + 1}."
            )

        if any(not isinstance(values, list) for values in measurements):
            raise WeatherServiceError(
                f"Incomplete hourly measurements for checkpoint {index + 1}."
            )

        if any(len(values) != len(times) for values in measurements):
            raise WeatherServiceError(
                f"Hourly measurements do not align for checkpoint {index + 1}."
            )

        try:
            forecast_times = []
            for value in times:
                parsed_time = datetime.fromisoformat(value)
                if parsed_time.tzinfo is None:
                    parsed_time = parsed_time.replace(tzinfo=timezone.utc)
                else:
                    parsed_time = parsed_time.astimezone(timezone.utc)
                forecast_times.append(parsed_time)
        except (TypeError, ValueError) as exc:
            raise WeatherServiceError(
                f"Invalid forecast times for checkpoint {index + 1}."
            ) from exc

        # Select the nearest available forecast hour.
        nearest_index = min(
            range(len(forecast_times)),
            key=lambda i: abs(
                (forecast_times[i] - arrival).total_seconds()
            ),
        )

        forecast_time = forecast_times[nearest_index]

        # Do not silently use weather from a distant hour.
        difference = abs(
            (forecast_time - arrival).total_seconds()
        )

        if difference > 30 * 60:
            results.append({
                "checkpoint_number": checkpoint.get(
                    "checkpoint_number", index + 1
                ),
                "weather_available": False,
                "reason": "No forecast within 30 minutes of arrival.",
            })
            continue

        wind, rain, snow = (
            values[nearest_index] for values in measurements
        )

        if any(value is None for value in (wind, rain, snow)):
            results.append({
                "checkpoint_number": checkpoint.get(
                    "checkpoint_number", index + 1
                ),
                "weather_available": False,
                "reason": "Incomplete weather measurements.",
            })
            continue

        if any(
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not isfinite(value)
            or value < 0
            for value in (wind, rain, snow)
        ):
            raise WeatherServiceError(
                f"Invalid hourly measurements for checkpoint {index + 1}."
            )

        results.append({
            "checkpoint_number": checkpoint.get(
                "checkpoint_number", index + 1
            ),
            "latitude": checkpoint["latitude"],
            "longitude": checkpoint["longitude"],
            "estimated_arrival": arrival.isoformat(),
            "forecast_time": forecast_time.isoformat(),
            "weather_available": True,
            "weather": {
                "wind_mph": float(wind),
                "rain_inches_per_hour": float(rain) * MM_TO_INCHES,
                "snow_inches_per_hour": float(snow) * CM_TO_INCHES,
            },
        })

    return results
