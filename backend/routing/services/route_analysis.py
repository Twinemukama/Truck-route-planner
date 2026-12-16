"""Orchestrate truck routing, weather analysis, and route ranking."""

import math
from datetime import datetime, timezone

from routing.services.here_geocoding_client import geocode_location
from routing.services.here_client import calculate_truck_routes
from routing.services.checkpoint_generator import generate_checkpoints

from weather.services.open_meteo_client import (
    fetch_weather_for_checkpoints,
    WeatherServiceError,
)

from risk.services.risk_calculator import calculate_checkpoint_risk
from risk.services.route_ranker import rank_routes


def parse_departure_time(value):
    """Parse a timezone-aware ISO datetime and convert it to UTC."""

    if isinstance(value, datetime):
        departure_time = value
    elif isinstance(value, str):
        try:
            departure_time = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )
        except ValueError as exc:
            raise ValueError("Invalid departure time.") from exc
    else:
        raise ValueError("Departure time must be an ISO datetime.")

    if (
        departure_time.tzinfo is None
        or departure_time.utcoffset() is None
    ):
        raise ValueError("Departure time must include a timezone.")

    return departure_time.astimezone(timezone.utc)


def validate_load_weight(load_weight_lb):
    """Validate the truck's cargo weight in pounds."""

    if (
        isinstance(load_weight_lb, bool)
        or not isinstance(load_weight_lb, (int, float))
        or not math.isfinite(load_weight_lb)
        or load_weight_lb < 0
    ):
        raise ValueError("Load weight must be a non-negative number.")


def analyze_routes(
    origin,
    destination,
    departure_time,
    load_weight_lb,
    checkpoint_interval_miles=25,
):
    """
    Calculate truck routes and assess their weather risks.

    origin and destination are location strings.
    """

    if not isinstance(origin, str) or not origin.strip():
        raise ValueError("Origin is required.")

    if not isinstance(destination, str) or not destination.strip():
        raise ValueError("Destination is required.")

    validate_load_weight(load_weight_lb)
    departure_time = parse_departure_time(departure_time)

    # 1. Convert location names into coordinates.
    origin_location = geocode_location(origin)
    destination_location = geocode_location(destination)

    origin_coordinates = (
        origin_location["latitude"],
        origin_location["longitude"],
    )

    destination_coordinates = (
        destination_location["latitude"],
        destination_location["longitude"],
    )

    # 2. Request alternative truck routes from HERE.
    routes = calculate_truck_routes(
        origin_coordinates,
        destination_coordinates,
        departure_time,
    )

    analysed_routes = []

    for route in routes:

        # 3. Generate checkpoints along this route.
        checkpoints = generate_checkpoints(
            coordinates=route["coordinates"],
            departure_time=departure_time,
            duration_seconds=route["duration_seconds"],
            interval_miles=checkpoint_interval_miles,
        )

        geometry_distance = checkpoints[-1]["distance_miles"]

        if geometry_distance <= 0:
            raise ValueError("Invalid route geometry distance.")

        distance_scale = route["distance_miles"] / geometry_distance

        for checkpoint in checkpoints:
            checkpoint["distance_miles"] = round(
                checkpoint["distance_miles"] * distance_scale,
                2,
            )

        # 4. Fetch weather for each checkpoint's estimated arrival.
        weather_results = fetch_weather_for_checkpoints(checkpoints)

        if len(weather_results) != len(checkpoints):
            raise WeatherServiceError(
                "Weather results do not match checkpoint count."
            )

        analysed_checkpoints = []

        for checkpoint, weather_result in zip(
            checkpoints,
            weather_results,
        ):
            analysed_checkpoint = {
                **checkpoint,
                **weather_result,
            }

            # 5. Calculate risk only when all weather data is available.
            if weather_result["weather_available"]:
                risk = calculate_checkpoint_risk(
                    weather=weather_result["weather"],
                    load_weight=load_weight_lb,
                )

                analysed_checkpoint.update(risk)

            analysed_checkpoints.append(analysed_checkpoint)

        analysed_routes.append({
            **route,
            "checkpoints": analysed_checkpoints,
        })
        
        

    # 6. Rank routes using the assessment's ranking priorities.
    ranking = rank_routes(analysed_routes)

    # 7. Return the complete analysis.
    return {
        "origin": origin_location,
        "destination": destination_location,
        "departure_time": departure_time.isoformat(),
        "load_weight_lb": load_weight_lb,
        "checkpoint_interval_miles": checkpoint_interval_miles,
        "recommended_route": ranking["recommended_route"],
        "routes": ranking["routes"],
    }