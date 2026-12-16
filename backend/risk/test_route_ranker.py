import pytest

from risk.services.route_ranker import (
    calculate_route_metrics,
    rank_routes,
)


def make_route(route_id, risks, duration=3600):
    checkpoints = []
    distance = 0

    for risk in risks:
        distance += 10

        checkpoints.append({
            "distance_miles": distance,
            "risk_score": risk,
            "weather_available": True,
        })

    return {
        "id": route_id,
        "duration_seconds": duration,
        "checkpoints": checkpoints,
    }


def test_calculates_severe_and_high_miles():
    route = make_route("A", [4, 3, 2])

    metrics = calculate_route_metrics(route)

    assert metrics["severe_miles"] == 10
    assert metrics["high_miles"] == 10
    assert metrics["distance_miles"] == 30


def test_prefers_fewer_severe_miles():
    routes = [
        make_route("A", [4, 4, 2]),
        make_route("B", [3, 3, 2]),
    ]

    result = rank_routes(routes)

    assert result["recommended_route"] == "B"


def test_prefers_fewer_high_miles():
    routes = [
        make_route("A", [3, 3, 1]),
        make_route("B", [2, 2, 1]),
    ]

    result = rank_routes(routes)

    assert result["recommended_route"] == "B"


def test_prefers_shorter_travel_time():
    routes = [
        make_route("A", [1, 1], 5000),
        make_route("B", [1, 1], 3000),
    ]

    result = rank_routes(routes)

    assert result["recommended_route"] == "B"


def test_excludes_no_travel_routes():
    routes = [
        make_route("A", [5, 1]),
        make_route("B", [2, 2]),
    ]

    result = rank_routes(routes)

    assert result["recommended_route"] == "B"


def test_does_not_recommend_incomplete_weather_routes():
    route = make_route("A", [2, 2])
    route["checkpoints"][0]["weather_available"] = False

    result = rank_routes([route])

    assert result["recommended_route"] is None


def test_returns_no_recommendation_when_all_routes_blocked():
    routes = [
        make_route("A", [5, 2]),
        make_route("B", [4, 5]),
    ]

    result = rank_routes(routes)

    assert result["recommended_route"] is None


def test_keeps_ineligible_routes_in_input_order_after_ranked_routes():
    incomplete = make_route("incomplete", [2, 2])
    incomplete["checkpoints"][0]["weather_available"] = False
    no_travel = make_route("no-travel", [5, 2])
    safer = make_route("safer", [1, 1])

    result = rank_routes([incomplete, no_travel, safer])

    assert [route["id"] for route in result["routes"]] == [
        "safer",
        "incomplete",
        "no-travel",
    ]


def test_rejects_boolean_risk_score():
    route = make_route("A", [1])
    route["checkpoints"][0]["risk_score"] = True

    with pytest.raises(ValueError, match="Invalid checkpoint risk score"):
        calculate_route_metrics(route)


def test_rejects_non_finite_checkpoint_distance():
    route = make_route("A", [1])
    route["checkpoints"][0]["distance_miles"] = float("nan")

    with pytest.raises(ValueError, match="finite and positive"):
        calculate_route_metrics(route)
