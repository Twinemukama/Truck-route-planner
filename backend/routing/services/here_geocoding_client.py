import math
import requests

from django.conf import settings


HERE_GEOCODING_URL = "https://geocode.search.hereapi.com/v1/geocode"


class GeocodingServiceError(Exception):
    """Raised when a location cannot be geocoded."""


def geocode_location(query):
    query = query.strip() if isinstance(query, str) else ""

    if not query:
        raise ValueError("Location query cannot be empty.")

    api_key = getattr(settings, "HERE_API_KEY", None)

    if not api_key:
        raise GeocodingServiceError("HERE API key is not configured.")

    params = {
        "q": query,
        "apiKey": api_key,
        "limit": 1,
    }

    try:
        response = requests.get(
            HERE_GEOCODING_URL,
            params=params,
            timeout=15,
        )
        response.raise_for_status()
        data = response.json()

    except (requests.RequestException, ValueError) as exc:
        raise GeocodingServiceError(
            "Unable to look up this location."
        ) from exc

    items = data.get("items", []) if isinstance(data, dict) else []

    if not items:
        raise GeocodingServiceError(
            f"No location found for '{query}'."
        )

    position = items[0].get("position", {})

    latitude = position.get("lat")
    longitude = position.get("lng")

    if (
        isinstance(latitude, bool)
        or isinstance(longitude, bool)
        or not isinstance(latitude, (int, float))
        or not isinstance(longitude, (int, float))
        or not math.isfinite(latitude)
        or not math.isfinite(longitude)
        or not -90 <= latitude <= 90
        or not -180 <= longitude <= 180
    ):
        raise GeocodingServiceError(
            "HERE returned invalid coordinates."
        )

    address = items[0].get("address", {})

    return {
        "latitude": latitude,
        "longitude": longitude,
        "label": items[0].get("title")
        or address.get("label")
        or query,
    }