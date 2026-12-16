from datetime import datetime, timezone

import pytest
import requests

from weather.services.open_meteo_client import (
    fetch_weather_for_checkpoints,
    WeatherServiceError,
)


@pytest.fixture
def checkpoints():
    return [
        {
            "checkpoint_number": 1,
            "latitude": 0.0,
            "longitude": 32.0,
            "estimated_arrival": "2026-12-14T10:00:00+00:00",
        },
        {
            "checkpoint_number": 2,
            "latitude": 1.0,
            "longitude": 33.0,
            "estimated_arrival": "2026-12-14T11:00:00+00:00",
        },
    ]


@pytest.fixture
def weather_response():
    return [
        {
            "hourly": {
                "time": [
                    "2026-12-14T10:00",
                    "2026-12-14T11:00",
                ],
                "wind_speed_10m": [30, 40],
                "rain": [25.4, 50.8],
                "snowfall": [2.54, 5.08],
            }
        },
        {
            "hourly": {
                "time": [
                    "2026-12-14T10:00",
                    "2026-12-14T11:00",
                ],
                "wind_speed_10m": [20, 25],
                "rain": [0, 12.7],
                "snowfall": [0, 1.27],
            }
        },
    ]


def test_fetches_weather_for_multiple_checkpoints(
    monkeypatch, checkpoints, weather_response
):
    def mock_get(*args, **kwargs):
        class MockResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return weather_response

        return MockResponse()

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        mock_get,
    )

    results = fetch_weather_for_checkpoints(checkpoints)

    assert len(results) == 2
    assert results[0]["weather_available"] is True
    assert results[1]["weather_available"] is True


def test_converts_rain_and_snow_to_inches(
    monkeypatch, checkpoints, weather_response
):
    def mock_get(*args, **kwargs):
        class MockResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return weather_response

        return MockResponse()

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        mock_get,
    )

    results = fetch_weather_for_checkpoints(checkpoints)

    weather = results[0]["weather"]

    assert weather["wind_mph"] == 30
    assert weather["rain_inches_per_hour"] == pytest.approx(1)
    assert weather["snow_inches_per_hour"] == pytest.approx(1)


def test_returns_empty_list_for_no_checkpoints():
    assert fetch_weather_for_checkpoints([]) == []


def test_rejects_invalid_coordinates():
    with pytest.raises(ValueError):
        fetch_weather_for_checkpoints([
            {
                "latitude": 100,
                "longitude": 32,
                "estimated_arrival": "2026-12-14T10:00:00+00:00",
            }
        ])


def test_rejects_naive_arrival_time():
    with pytest.raises(ValueError):
        fetch_weather_for_checkpoints([
            {
                "latitude": 0,
                "longitude": 32,
                "estimated_arrival": "2026-12-14T10:00:00",
            }
        ])


def test_weather_api_failure(monkeypatch, checkpoints):
    def mock_get(*args, **kwargs):
        raise requests.ConnectionError("Network unavailable")

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        mock_get,
    )

    with pytest.raises(WeatherServiceError):
        fetch_weather_for_checkpoints(checkpoints)


def test_rejects_incomplete_weather_data(
    monkeypatch, checkpoints, weather_response
):
    weather_response[0]["hourly"]["rain"][0] = None

    def mock_get(*args, **kwargs):
        class MockResponse:
            def raise_for_status(self):
                pass

            def json(self):
                return weather_response

        return MockResponse()

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        mock_get,
    )

    results = fetch_weather_for_checkpoints(checkpoints)

    assert results[0]["weather_available"] is False
    assert results[1]["weather_available"] is True


@pytest.mark.parametrize(
    "malformation",
    ["invalid_location", "misaligned_measurements", "invalid_time"],
)
def test_rejects_malformed_weather_response(
    monkeypatch, checkpoints, weather_response, malformation
):
    if malformation == "invalid_location":
        weather_response[0] = None
    elif malformation == "misaligned_measurements":
        weather_response[0]["hourly"]["rain"].pop()
    else:
        weather_response[0]["hourly"]["time"][0] = None

    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return weather_response

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        lambda *args, **kwargs: MockResponse(),
    )

    with pytest.raises(WeatherServiceError):
        fetch_weather_for_checkpoints(checkpoints)


def test_wraps_invalid_json_response(monkeypatch, checkpoints):
    class MockResponse:
        def raise_for_status(self):
            pass

        def json(self):
            raise ValueError("Invalid JSON")

    monkeypatch.setattr(
        "weather.services.open_meteo_client.requests.get",
        lambda *args, **kwargs: MockResponse(),
    )

    with pytest.raises(WeatherServiceError):
        fetch_weather_for_checkpoints(checkpoints)
