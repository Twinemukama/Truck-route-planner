"""Rank routes by their calculated risk."""

from risk.services.risk_calculator import RiskLevel, VALID_RISK_SCORES


def calculate_route_metrics(route):
    """
    Calculate risk metrics for a route.

    Each checkpoint represents the road segment from
    the previous checkpoint to its own location.
    """

    checkpoints = route.get("checkpoints", [])

    if not checkpoints:
        raise ValueError("Route must contain checkpoints.")

    previous_distance = 0.0
    total_risk_weighted_miles = 0.0
    severe_miles = 0.0
    high_miles = 0.0
    no_travel_miles = 0.0

    for checkpoint in checkpoints:

        if not checkpoint.get("weather_available", True):
            return {
                "evaluated": False,
                "reason": "Incomplete weather coverage.",
            }

        risk_value = checkpoint.get("risk_score")

        if (
            isinstance(risk_value, bool)
            or not isinstance(risk_value, int)
            or risk_value not in VALID_RISK_SCORES
        ):
            raise ValueError("Invalid checkpoint risk score.")

        distance = checkpoint["distance_miles"]
        if (
            isinstance(distance, bool)
            or not isinstance(distance, (int, float))
            or not 0 < distance < float("inf")
        ):
            raise ValueError("Checkpoint distance must be finite and positive.")

        segment_miles = distance - previous_distance

        if segment_miles <= 0:
            raise ValueError("Checkpoint distances must increase.")

        risk = RiskLevel(risk_value)

        total_risk_weighted_miles += (
            int(risk) * segment_miles
        )

        if risk == RiskLevel.SEVERE:
            severe_miles += segment_miles

        elif risk == RiskLevel.HIGH:
            high_miles += segment_miles

        elif risk == RiskLevel.NO_TRAVEL:
            no_travel_miles += segment_miles

        previous_distance = distance

    total_distance = previous_distance

    average_risk = (
        total_risk_weighted_miles / total_distance
    )

    travel_allowed = no_travel_miles == 0

    return {
        "evaluated": True,
        "distance_miles": round(total_distance, 2),
        "severe_miles": round(severe_miles, 2),
        "high_miles": round(high_miles, 2),
        "no_travel_miles": round(no_travel_miles, 2),
        "average_risk": round(average_risk, 3),
        "travel_allowed": travel_allowed,
    }


def rank_routes(routes):
    """
    Rank routes according to the assessment's priorities.

    1. Fewest Severe miles.
    2. Fewest High miles.
    3. Lowest average risk.
    4. Shortest travel time.

    Routes with No Travel conditions or incomplete weather
    coverage cannot be recommended.
    """

    evaluated_routes = []

    for route in routes:

        metrics = calculate_route_metrics(route)

        evaluated_routes.append({
            **route,
            "metrics": metrics,
        })

    eligible_routes = []
    ineligible_routes = []

    for route in evaluated_routes:
        if (
            route["metrics"]["evaluated"]
            and route["metrics"]["travel_allowed"]
        ):
            eligible_routes.append(route)
        else:
            ineligible_routes.append(route)

    eligible_routes.sort(
        key=lambda route: (
            route["metrics"]["severe_miles"],
            route["metrics"]["high_miles"],
            route["metrics"]["average_risk"],
            route["duration_seconds"],
        )
    )

    return {
        "recommended_route": (
            eligible_routes[0]["id"]
            if eligible_routes else None
        ),
        "routes": eligible_routes + ineligible_routes,
    }
