import pytest
from unittest.mock import Mock

from django.test import override_settings

from routing.services.here_geocoding_client import (
    geocode_location,
    GeocodingServiceError,
)


@pytest.fixture
def here_response():
    return {
        "items": [
            {
                "title": "Kampala, Uganda",
                "position": {
                    "lat": 0.3476,
                    "lng": 32.5825,
                },
                "address": {
                    "label": "Kampala, Uganda",
                },
            }
        ]
    }


@override_settings(HERE_API_KEY="test-api-key")
def test_geocodes_location_successfully(monkeypatch, here_response):
    mock_response = Mock()
    mock_response.json.return_value = here_response
    mock_response.raise_for_status.return_value = None

    mock_get = Mock(return_value=mock_response)
    monkeypatch.setattr(
        "routing.services.here_geocoding_client.requests.get",
        mock_get,
    )

    result = geocode_location("Kampala")

    assert result == {
        "latitude": 0.3476,
        "longitude": 32.5825,
        "label": "Kampala, Uganda",
    }


@override_settings(HERE_API_KEY="test-api-key")
def test_rejects_empty_location():
    with pytest.raises(ValueError):
        geocode_location("   ")


@override_settings(HERE_API_KEY=None)
def test_rejects_missing_api_key():
    with pytest.raises(GeocodingServiceError):
        geocode_location("Kampala")


@override_settings(HERE_API_KEY="test-api-key")
def test_handles_location_not_found(monkeypatch):
    mock_response = Mock()
    mock_response.json.return_value = {"items": []}
    mock_response.raise_for_status.return_value = None

    monkeypatch.setattr(
        "routing.services.here_geocoding_client.requests.get",
        Mock(return_value=mock_response),
    )

    with pytest.raises(GeocodingServiceError):
        geocode_location("Some nonexistent location")


@override_settings(HERE_API_KEY="test-api-key")
def test_rejects_invalid_coordinates(monkeypatch):
    mock_response = Mock()
    mock_response.json.return_value = {
        "items": [
            {
                "title": "Invalid location",
                "position": {
                    "lat": 200,
                    "lng": 32.5825,
                },
            }
        ]
    }
    mock_response.raise_for_status.return_value = None

    monkeypatch.setattr(
        "routing.services.here_geocoding_client.requests.get",
        Mock(return_value=mock_response),
    )

    with pytest.raises(GeocodingServiceError):
        geocode_location("Kampala")