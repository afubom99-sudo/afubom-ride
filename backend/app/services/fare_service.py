from math import asin, cos, isfinite, radians, sin, sqrt

import httpx

from backend.app.models import BookingType


FARE_CONFIG = {
    BookingType.RIDE: {"base": 500, "per_km": 180, "minimum": 700},
    BookingType.DELIVERY: {"base": 500, "per_km": 220, "minimum": 800},
    BookingType.DOCUMENT: {"base": 500, "per_km": 200, "minimum": 700},
    BookingType.FOOD: {"base": 500, "per_km": 220, "minimum": 900},
    BookingType.GROCERY: {"base": 500, "per_km": 220, "minimum": 1000},
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius_km = 6371.0
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return radius_km * 2 * asin(sqrt(a))


def road_route_distance(
    pickup_latitude: float,
    pickup_longitude: float,
    destination_latitude: float,
    destination_longitude: float,
) -> tuple[float, float] | None:
    coordinates = (
        f"{pickup_longitude},{pickup_latitude};"
        f"{destination_longitude},{destination_latitude}"
    )
    try:
        response = httpx.get(
            f"https://router.project-osrm.org/route/v1/driving/{coordinates}",
            params={"overview": "false"},
            timeout=2.5,
        )
        response.raise_for_status()
        route = response.json().get("routes", [])[0]
        distance_meters = float(route["distance"])
        duration_seconds = float(route["duration"])
        if not isfinite(distance_meters) or not isfinite(duration_seconds):
            return None
        if distance_meters <= 0 or duration_seconds <= 0:
            return None
        return distance_meters / 1000, duration_seconds
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError, AttributeError):
        return None


def calculate_fare(
    booking_type: BookingType,
    pickup_latitude: float,
    pickup_longitude: float,
    destination_latitude: float,
    destination_longitude: float,
) -> dict:
    direct_distance = haversine_km(
        pickup_latitude,
        pickup_longitude,
        destination_latitude,
        destination_longitude,
    )
    road_route = road_route_distance(
        pickup_latitude,
        pickup_longitude,
        destination_latitude,
        destination_longitude,
    )
    if road_route:
        distance, duration_seconds = road_route
        distance_source = "road"
        duration = max(5, round(duration_seconds / 60))
    else:
        distance = direct_distance
        distance_source = "straight_line"
        duration = max(5, round(distance * 3.5))
    distance = max(distance, 0.1)
    config = FARE_CONFIG[booking_type]
    distance_charge = round(distance * config["per_km"])
    total = max(config["base"] + distance_charge, config["minimum"])
    return {
        "currency": "XAF",
        "distance_km": round(distance, 2),
        "duration_minutes": duration,
        "distance_source": distance_source,
        "base_fare": config["base"],
        "distance_charge": distance_charge,
        "minimum_fare": config["minimum"],
        "total": total,
    }
