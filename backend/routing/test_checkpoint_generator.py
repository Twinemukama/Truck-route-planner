from datetime import datetime, timezone, timedelta

import pytest

from routing.services.checkpoint_generator import (
    generate_checkpoints,
)


@pytest.fixture
def route_coordinates():
    # Approximately 69 miles along the equator.
    return [
        (0.0, 0.0),
        (0.0, 0.5),
        (0.0, 1.0),
    ]


def test_generates_checkpoints_at_correct_intervals(route_coordinates):
    departure = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)

    checkpoints = generate_checkpoints(
        coordinates=route_coordinates,
        departure_time=departure,
        duration_seconds=3600,
        interval_miles=10,
    )

    assert len(checkpoints) >= 7

    for checkpoint in checkpoints[:-1]:
        assert checkpoint["distance_miles"] % 10 == pytest.approx(
            0, abs=0.02
        )


def test_destination_is_always_included(route_coordinates):
    departure = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)

    checkpoints = generate_checkpoints(
        route_coordinates,
        departure,
        3600,
        25,
    )

    assert checkpoints[-1]["distance_miles"] > 25


def test_destination_arrival_time(route_coordinates):
    departure = datetime(2026, 12, 13, 10, 0, tzinfo=timezone.utc)

    checkpoints = generate_checkpoints(
        route_coordinates,
        departure,
        3600,
        25,
    )

    arrival = datetime.fromisoformat(
        checkpoints[-1]["estimated_arrival"]
    )

    assert arrival == departure + timedelta(seconds=3600)


def test_rejects_invalid_interval(route_coordinates):
    departure = datetime.now(timezone.utc)

    with pytest.raises(ValueError):
        generate_checkpoints(
            route_coordinates,
            departure,
            3600,
            15,
        )


def test_rejects_naive_datetime(route_coordinates):
    departure = datetime(2026, 12, 13, 10, 0)

    with pytest.raises(ValueError):
        generate_checkpoints(
            route_coordinates,
            departure,
            3600,
            25,
        )
