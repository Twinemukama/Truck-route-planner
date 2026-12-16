from datetime import datetime, timezone

import pytest

from django.test import override_settings

from routing.services.here_client import (
    format_departure_time,
    extract_route_summary,
    has_critical_notices,
)


def test_formats_departure_time():
    departure = datetime(
        2026, 12, 15, 10, 0,
        tzinfo=timezone.utc,
    )

    result = format_departure_time(departure)

    assert result == "2026-12-15T10:00:00Z"


def test_rejects_naive_departure_time():
    departure = datetime(2026, 12, 15, 10, 0)

    with pytest.raises(ValueError):
        format_departure_time(departure)


def test_extracts_route_summary():
    sections = [
        {
            "summary": {
                "length": 10000,
                "duration": 600,
            }
        },
        {
            "summary": {
                "length": 20000,
                "duration": 1200,
            }
        },
    ]

    summary = extract_route_summary(sections)

    assert summary["distance_meters"] == 30000
    assert summary["duration_seconds"] == 1800


def test_detects_critical_notices():
    sections = [
        {
            "notices": [
                {
                    "code": "violatedVehicleRestriction",
                    "severity": "critical",
                }
            ]
        }
    ]

    assert has_critical_notices(sections) is True


def test_allows_non_critical_notices():
    sections = [
        {
            "notices": [
                {
                    "code": "tollsDataUnavailable",
                    "severity": "info",
                }
            ]
        }
    ]

    assert has_critical_notices(sections) is False


def test_empty_sections_have_no_critical_notices():
    assert has_critical_notices([]) is False
