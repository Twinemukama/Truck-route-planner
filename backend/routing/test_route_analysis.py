from datetime import datetime, timezone

import pytest

from routing.services import route_analysis


def test_analyze_routes_connects_all_services(monkeypatch):
    monkeypatch.setattr(
        route_analysis,
        "geocode_location",
        lambda location: {
            "latitude": 0.3 if location == "Kampala" else 0.6,
            "longitude": 32.5,
            "label": location,
        },
    )

    monkeypatch.setattr(
        route_analysis,
        "calculate_truck_routes",
        lambda origin, destination, departure_time: [
            {
                "id": "route-1",
                "label": "Route 1",
                "coordinates": [(0.3, 32.5), (0.6, 32.5)],
                "distance_miles": 20,
                "distance_meters": 32186.88,
                "duration_seconds": 3600,
                "notices": [],
            }
        ],
    )

    monkeypatch.setattr(
        route_analysis,
        "generate_checkpoints",
        lambda **kwargs: [
            {
                "checkpoint_number": 1,
                "latitude": 0.4,
                "longitude": 32.5,
                "distance_miles": 10,
                "elapsed_seconds": 3600,
                "estimated_arrival": "2026-12-15T11:00:00+00:00",
            }
        ],
    )

    monkeypatch.setattr(
        route_analysis,
        "fetch_weather_for_checkpoints",
        lambda checkpoints: [
            {
                "checkpoint_number": 1,
                "weather_available": True,
                "weather": {
                    "wind_mph": 15,
                    "rain_inches_per_hour": 0.01,
                    "snow_inches_per_hour": 0,
                },
            }
        ],
    )

    monkeypatch.setattr(
        route_analysis,
        "calculate_checkpoint_risk",
        lambda weather, load_weight: {
            "wind_risk": "Low",
            "rain_risk": "Low",
            "snow_risk": "Low",
            "risk_level": "Low",
            "risk_score": 1,
            "travel_allowed": True,
        },
    )

    result = route_analysis.analyze_routes(
        origin="Kampala",
        destination="Mbarara",
        departure_time=datetime(
            2026, 12, 15, 10, 0, tzinfo=timezone.utc
        ),
        load_weight_lb=20000,
    )

    assert result["recommended_route"] == "route-1"
    assert len(result["routes"]) == 1

    checkpoint = result["routes"][0]["checkpoints"][0]

    assert checkpoint["weather_available"] is True
    assert checkpoint["risk_level"] == "Low"
    assert checkpoint["risk_score"] == 1
    assert result["routes"][0]["metrics"]["distance_miles"] == 20


def test_rejects_naive_departure_time():
    with pytest.raises(ValueError):
        route_analysis.analyze_routes(
            origin="Kampala",
            destination="Mbarara",
            departure_time="2026-12-15T10:00:00",
            load_weight_lb=20000,
        )


def test_rejects_negative_load_weight():
    with pytest.raises(ValueError):
        route_analysis.analyze_routes(
            origin="Kampala",
            destination="Mbarara",
            departure_time="2026-12-15T10:00:00Z",
            load_weight_lb=-100,
        )