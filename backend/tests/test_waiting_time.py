from datetime import datetime, time
from types import SimpleNamespace

from app.services.waiting_time import (
    build_smart_prediction,
    calculate_wait_minutes,
)


def profile(**values):
    return SimpleNamespace(**values)


def test_salon_wait_uses_available_staff_and_service_duration():
    wait, method = calculate_wait_minutes(
        "Salon",
        current_occupancy=6,
        business_capacity=20,
        profile=profile(
            employees_count=4,
            available_employees=2,
            service_stations=3,
            haircut_duration_minutes=30,
            beard_duration_minutes=20,
            other_service_duration_minutes=40,
        ),
    )

    assert wait == 60
    assert "available service positions" in method


def test_restaurant_wait_uses_seating_and_table_turnover():
    wait, _ = calculate_wait_minutes(
        "Restaurant",
        current_occupancy=120,
        business_capacity=150,
        profile=profile(
            seating_capacity=100,
            table_count=20,
            dining_duration_minutes=60,
            average_table_turnover_per_hour=1.5,
        ),
    )

    assert wait == 8


def test_other_business_wait_uses_available_service_capacity():
    wait, _ = calculate_wait_minutes(
        "Repair shop",
        current_occupancy=3,
        business_capacity=10,
        profile=profile(
            service_capacity=2,
            available_service_capacity=1,
            default_service_duration_minutes=45,
        ),
    )

    assert wait == 90


def test_prediction_uses_history_and_opening_hours():
    business = SimpleNamespace(category="Cafe", capacity=100)
    operations = profile(
        seating_capacity=100,
        table_count=20,
        dining_duration_minutes=60,
        average_table_turnover_per_hour=1.5,
    )
    history = [
        SimpleNamespace(
            people_count=80,
            capacity=100,
            source="ai_video",
            recorded_at=datetime(2026, 12, 7, 14, 0),
        ),
        SimpleNamespace(
            people_count=20,
            capacity=100,
            source="ai_video",
            recorded_at=datetime(2026, 12, 7, 9, 0),
        ),
    ]
    hours = [
        SimpleNamespace(
            day_of_week=1,
            is_closed=False,
            opens_at=time(9, 0),
            closes_at=time(18, 0),
        )
    ]

    result = build_smart_prediction(
        business,
        operations,
        history,
        hours,
        [],
        now=datetime(2026, 12, 7, 14, 0),
    )

    assert result["available"] is True
    assert result["current_occupancy_percent"] == 80
    assert result["historical_peak_hours"][0]["start_hour"] == 14
    assert result["historical_quiet_hours"][0]["start_hour"] == 9
    assert result["confidence_percent"] > 0


def test_missing_profile_is_explicitly_unavailable():
    result = build_smart_prediction(
        SimpleNamespace(category="Salon", capacity=20),
        None,
        [],
        [],
        [],
        now=datetime(2026, 12, 7, 12, 0),
    )

    assert result["available"] is False
    assert result["estimated_wait_minutes"] is None
