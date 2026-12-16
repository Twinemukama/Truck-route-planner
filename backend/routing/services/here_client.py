"""HERE routing service client."""

import requests
import flexpolyline

from datetime import datetime, timezone
from django.conf import settings


HERE_ROUTING_URL = "https://router.hereapi.com/v8/routes"


class RoutingServiceError(Exception):
    """Raised when route calculation fails."""


def format_departure_time(departure_time):
    if departure_time.tzinfo is None or departure_time.utcoffset() is None:
        raise ValueError("Departure time must be timezone-aware.")

    return (
        departure_time
        .astimezone(timezone.utc)
        .isoformat(timespec="seconds")
        .replace("+00:00", "Z")
    )


def decode_route_geometry(sections):
    """
    Decode HERE flexible polylines into ordered
    (latitude, longitude) coordinates.
    """

    coordinates = []

    for section in sections:
        encoded = section.get("polyline")

        if not encoded:
            raise RoutingServiceError(
                "A route section has no geometry."
            )

        try:
            decoded = flexpolyline.decode(encoded)
        except Exception as exc:
            raise RoutingServiceError(
                "Unable to decode route geometry."
            ) from exc

        for point in decoded:
            coordinate = (point[0], point[1])

            if not coordinates or coordinate != coordinates[-1]:
                coordinates.append(coordinate)

    if len(coordinates) < 2:
        raise RoutingServiceError(
            "Route geometry contains insufficient coordinates."
        )

    return coordinates


def extract_route_summary(sections):
    """
    HERE provides summaries per section.
    Aggregate them to obtain route totals.
    """

    total_distance = 0
    total_duration = 0

    for section in sections:
        summary = section.get("summary")

        if not summary:
            raise RoutingServiceError(
                "Route section is missing its summary."
            )

        total_distance += summary["length"]
        total_duration += summary["duration"]

    return {
        "distance_meters": total_distance,
        "distance_miles": round(total_distance / 1609.344, 2),
        "duration_seconds": total_duration,
    }


def has_critical_notices(sections):
    """
    Identify routes with critical vehicle or routing violations.
    """

    return any(
        notice.get("severity") == "critical"
        for section in sections
        for notice in section.get("notices", [])
    )


def calculate_truck_routes(
    origin,
    destination,
    departure_time,
):
    """
    Calculate three alternative truck routes.

    origin/destination format:
        (latitude, longitude)

    Returns normalised route objects.
    """

    api_key = getattr(settings, "HERE_API_KEY", None)

    if not api_key:
        raise RoutingServiceError(
            "HERE API key is not configured."
        )

    if len(origin) != 2 or len(destination) != 2:
        raise ValueError("Origin and destination must be coordinate pairs.")

    params = {
        "apiKey": api_key,
        "transportMode": "truck",
        "origin": f"{origin[0]},{origin[1]}",
        "destination": f"{destination[0]},{destination[1]}",
        "departureTime": format_departure_time(departure_time),
        "alternatives": 2,
        "return": "polyline,summary,travelSummary",
    }

    try:
        response = requests.get(
            HERE_ROUTING_URL,
            params=params,
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()
    except requests.HTTPError as exc:
        status_code = (
            exc.response.status_code
            if exc.response is not None
            else "unknown"
        )
        raise RoutingServiceError(
            f"HERE API returned HTTP {status_code}."
        ) from exc
    except requests.RequestException as exc:
        raise RoutingServiceError(
            "Could not establish a successful connection to HERE."
        ) from exc

    raw_routes = data.get("routes", [])

    if not raw_routes:
        raise RoutingServiceError(
            "HERE could not find any truck routes."
        )

    routes = []

    for index, route in enumerate(raw_routes):

        sections = route.get("sections", [])

        if not sections:
            continue

        # Exclude routes with critical restrictions.
        if has_critical_notices(sections):
            continue

        summary = extract_route_summary(sections)
        geometry = decode_route_geometry(sections)

        routes.append({
            "id": route.get("id", f"route-{index + 1}"),
            "label": f"Route {index + 1}",
            "coordinates": geometry,
            **summary,
            "notices": [
                notice
                for section in sections
                for notice in section.get("notices", [])
            ],
        })

    if not routes:
        raise RoutingServiceError(
            "No routes passed the critical restriction checks."
        )

    return routes
