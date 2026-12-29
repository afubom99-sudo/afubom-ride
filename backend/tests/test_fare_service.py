from types import SimpleNamespace

import httpx

from backend.app.models import BookingType
from backend.app.services import fare_service


def test_calculate_fare_uses_road_distance_when_available(monkeypatch):
    response = SimpleNamespace(
        raise_for_status=lambda: None,
        json=lambda: {"routes": [{"distance": 4200, "duration": 600}]},
    )
    monkeypatch.setattr(fare_service.httpx, "get", lambda *_args, **_kwargs: response)

    fare = fare_service.calculate_fare(BookingType.RIDE, 5.9597, 10.146, 5.9631, 10.158)

    assert fare["distance_source"] == "road"
    assert fare["distance_km"] == 4.2
    assert fare["duration_minutes"] == 10
    assert fare["distance_charge"] == 756
    assert fare["total"] == 1256


def test_calculate_fare_falls_back_to_straight_line_when_routing_fails(monkeypatch):
    def fail_route(*_args, **_kwargs):
        raise httpx.TimeoutException("routing timed out")

    monkeypatch.setattr(fare_service.httpx, "get", fail_route)

    fare = fare_service.calculate_fare(BookingType.RIDE, 5.9597, 10.146, 5.9631, 10.158)

    assert fare["distance_source"] == "straight_line"
    assert fare["distance_km"] == round(fare_service.haversine_km(5.9597, 10.146, 5.9631, 10.158), 2)