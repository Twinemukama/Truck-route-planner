from unittest.mock import patch

import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def valid_payload():
    return {
        "origin": "Kampala",
        "destination": "Mbarara",
        "departure_time": "2026-12-15T10:00:00Z",
        "load_weight_lb": 20000,
        "checkpoint_interval_miles": 25,
    }


@pytest.mark.django_db
@patch("routing.views.analyze_routes")
def test_analyze_routes_endpoint_success(
    mock_analyze,
    api_client,
    valid_payload,
):
    mock_analyze.return_value = {
        "recommended_route": "route-1",
        "routes": [],
    }

    response = api_client.post(
        "/api/v1/routes/analyze/",
        valid_payload,
        format="json",
    )

    assert response.status_code == 200
    assert response.data["recommended_route"] == "route-1"

    mock_analyze.assert_called_once()


@pytest.mark.django_db
def test_analyze_routes_rejects_invalid_interval(
    api_client,
    valid_payload,
):
    valid_payload["checkpoint_interval_miles"] = 15

    response = api_client.post(
        "/api/v1/routes/analyze/",
        valid_payload,
        format="json",
    )

    assert response.status_code == 400
    assert "checkpoint_interval_miles" in response.data


@pytest.mark.django_db
def test_analyze_routes_rejects_timezone_missing(
    api_client,
    valid_payload,
):
    valid_payload["departure_time"] = "2026-12-15T10:00:00"

    response = api_client.post(
        "/api/v1/routes/analyze/",
        valid_payload,
        format="json",
    )

    assert response.status_code == 400
    assert "departure_time" in response.data