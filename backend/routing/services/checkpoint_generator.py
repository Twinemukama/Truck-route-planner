"""Generate checkpoints along a route."""

# routing/services/checkpoint_generator.py

from datetime import datetime, timedelta
from math import asin, atan2, cos, radians, sin, sqrt

EARTH_RADIUS_METERS = 6_371_000

MILES_TO_METERS = 1609.344


def haversine_distance(point_a, point_b):
    """
    Calculate the distance between two geographic coordinates.

    Coordinates are represented as (latitude, longitude).
    Returns distance in metres.
    """
    lat1, lon1 = map(radians, point_a)
    lat2, lon2 = map(radians, point_b)

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        sin(dlat / 2) ** 2
        + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    )

    return 2 * EARTH_RADIUS_METERS * asin(sqrt(a))


def interpolate_coordinates(start, end, fraction):
    """
    Find a geographic position between two coordinates.

    Uses spherical interpolation rather than simply
    interpolating latitude and longitude.
    """
    lat1, lon1 = map(radians, start)
    lat2, lon2 = map(radians, end)

    delta = 2 * asin(sqrt(
        sin((lat2 - lat1) / 2) ** 2
        + cos(lat1) * cos(lat2)
        * sin((lon2 - lon1) / 2) ** 2
    ))

    if delta == 0:
        return start

    a = sin((1 - fraction) * delta) / sin(delta)
    b = sin(fraction * delta) / sin(delta)

    x = a * cos(lat1) * cos(lon1) + b * cos(lat2) * cos(lon2)
    y = a * cos(lat1) * sin(lon1) + b * cos(lat2) * sin(lon2)
    z = a * sin(lat1) + b * sin(lat2)

    latitude = atan2(z, sqrt(x**2 + y**2))
    longitude = atan2(y, x)

    return (
        latitude * 180 / 3.141592653589793,
        longitude * 180 / 3.141592653589793,
    )


def generate_checkpoints(
    coordinates,
    departure_time,
    duration_seconds,
    interval_miles=25,
):
    """
    Generate weather checkpoints along a route.

    Args:
        coordinates: Ordered list of (latitude, longitude).
        departure_time: Timezone-aware datetime.
        duration_seconds: Total estimated route duration.
        interval_miles: 10, 25 or 50.

    Returns:
        List of checkpoint dictionaries.
    """

    if interval_miles not in (10, 25, 50):
        raise ValueError("Interval must be 10, 25 or 50 miles.")

    if not coordinates or len(coordinates) < 2:
        raise ValueError("At least two route coordinates are required.")

    if departure_time.tzinfo is None or departure_time.utcoffset() is None:
        raise ValueError("Departure time must be timezone-aware.")

    if duration_seconds <= 0:
        raise ValueError("Route duration must be positive.")

    # Calculate the distance of every geometry segment.
    segments = []
    cumulative_distances = [0.0]

    for i in range(len(coordinates) - 1):
        distance = haversine_distance(
            coordinates[i],
            coordinates[i + 1],
        )

        segments.append(distance)
        cumulative_distances.append(
            cumulative_distances[-1] + distance
        )

    total_distance = cumulative_distances[-1]

    if total_distance <= 0:
        raise ValueError("Route must have a positive distance.")

    interval_meters = interval_miles * MILES_TO_METERS

    # Include the destination even when it doesn't fall
    # exactly on the selected interval.
    distances = []
    current_distance = interval_meters

    while current_distance < total_distance:
        distances.append(current_distance)
        current_distance += interval_meters

    distances.append(total_distance)

    checkpoints = []
    segment_index = 0

    for index, target_distance in enumerate(distances):

        while (
            segment_index < len(segments) - 1
            and cumulative_distances[segment_index + 1]
            < target_distance
        ):
            segment_index += 1

        segment_start = cumulative_distances[segment_index]
        segment_distance = segments[segment_index]

        fraction = (
            (target_distance - segment_start) / segment_distance
            if segment_distance > 0
            else 0
        )

        location = interpolate_coordinates(
            coordinates[segment_index],
            coordinates[segment_index + 1],
            fraction,
        )

        # Estimate arrival time using average route speed.
        progress = target_distance / total_distance

        elapsed_seconds = duration_seconds * progress

        arrival_time = departure_time + timedelta(
            seconds=elapsed_seconds
        )

        checkpoints.append({
            "checkpoint_number": index + 1,
            "latitude": location[0],
            "longitude": location[1],
            "distance_miles": round(
                target_distance / MILES_TO_METERS, 2
            ),
            "elapsed_seconds": round(elapsed_seconds),
            "estimated_arrival": arrival_time.isoformat(),
        })

    return checkpoints
