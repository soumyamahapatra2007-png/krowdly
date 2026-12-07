from __future__ import annotations

from collections import defaultdict
from datetime import datetime, time, timedelta
from math import ceil
from typing import Any


def category_type(category: str) -> str:
    value = category.lower()
    if any(token in value for token in ("salon", "barber", "beauty", "spa")):
        return "salon"
    if any(token in value for token in ("restaurant", "cafe", "food", "dining", "bakery")):
        return "restaurant"
    return "other"


def _get(profile: Any, field: str, default: Any = None) -> Any:
    if profile is None:
        return default
    if isinstance(profile, dict):
        return profile.get(field, default)
    return getattr(profile, field, default)


def _service_duration(services: list[Any]) -> int:
    durations = [
        int(_get(service, "duration_minutes"))
        for service in services
        if _get(service, "duration_minutes")
    ]
    return round(sum(durations) / len(durations)) if durations else 30


def average_service_duration_minutes(
    category: str, profile: Any, services: list[Any]
) -> int:
    kind = category_type(category)
    if kind == "salon":
        durations = [
            _get(profile, "haircut_duration_minutes"),
            _get(profile, "beard_duration_minutes"),
            _get(profile, "other_service_duration_minutes"),
        ]
        durations = [int(value) for value in durations if value]
        return round(sum(durations) / len(durations)) if durations else _service_duration(services)
    if kind == "restaurant":
        return int(_get(profile, "dining_duration_minutes") or 60)
    return int(
        _get(profile, "default_service_duration_minutes")
        or _service_duration(services)
    )


def calculate_wait_minutes(
    category: str,
    current_occupancy: int,
    business_capacity: int,
    profile: Any,
    services: list[Any] | None = None,
) -> tuple[int, str]:
    """Return a wait estimate and the plain-language rule used."""
    services = services or []
    kind = category_type(category)
    if profile is None:
        return 0, "Configure an operations profile to estimate waiting time."

    if kind == "salon":
        employees = _get(profile, "available_employees") or _get(profile, "employees_count") or 1
        stations = _get(profile, "service_stations") or employees
        parallel_services = max(1, min(int(employees), int(stations)))
        queue = max(0, current_occupancy - parallel_services)
        duration = average_service_duration_minutes(category, profile, services)
        return (
            ceil(queue / parallel_services * duration),
            "max(occupancy − available service positions) × average service duration",
        )

    if kind == "restaurant":
        seating = _get(profile, "seating_capacity") or business_capacity
        tables = _get(profile, "table_count") or max(1, round(seating / 4))
        turnover = _get(profile, "average_table_turnover_per_hour") or 1
        queue = max(0, current_occupancy - int(seating))
        seats_per_hour = max(1.0, float(seating) * float(turnover))
        return (
            ceil(queue / seats_per_hour * 60),
            "people above seating capacity ÷ estimated seats turned per hour",
        )

    active_capacity = (
        _get(profile, "available_service_capacity")
        or _get(profile, "service_capacity")
        or business_capacity
    )
    active_capacity = max(1, int(active_capacity))
    queue = max(0, current_occupancy - active_capacity)
    duration = average_service_duration_minutes(category, profile, services)
    return (
        ceil(queue / active_capacity * duration),
        "max(occupancy − available service capacity) × configured service duration",
    )


def _is_open_at(hours: list[Any], value: datetime) -> bool:
    day_of_week = (value.weekday() + 1) % 7
    for entry in hours:
        if _get(entry, "day_of_week") != day_of_week:
            continue
        if _get(entry, "is_closed"):
            return False
        opens_at = _get(entry, "opens_at")
        closes_at = _get(entry, "closes_at")
        if opens_at is None or closes_at is None:
            return False
        return opens_at <= value.time() < closes_at
    return True if not hours else False


def _crowd_level(percent: int) -> str:
    if percent < 30:
        return "Low"
    if percent < 60:
        return "Moderate"
    if percent < 80:
        return "Busy"
    return "Very Busy"


def _window(hour: int, percent: int, is_open: bool, samples: int, source: str) -> dict[str, Any]:
    return {
        "start_hour": hour,
        "end_hour": (hour + 1) % 24,
        "average_occupancy_percent": percent,
        "crowd_level": _crowd_level(percent) if is_open else "Closed",
        "is_open": is_open,
        "sample_count": samples,
        "data_source": source,
    }


def build_smart_prediction(
    business: Any,
    profile: Any,
    history: list[Any],
    hours: list[Any],
    services: list[Any],
    now: datetime | None = None,
) -> dict[str, Any]:
    now = now or datetime.now()
    kind = category_type(business.category)
    latest = max(history, key=lambda record: _get(record, "recorded_at"), default=None)
    current_occupancy = int(_get(latest, "people_count", 0)) if latest else None
    current_percent = (
        round(current_occupancy / max(1, int(_get(latest, "capacity", business.capacity))) * 100)
        if current_occupancy is not None
        else None
    )
    is_open_now = _is_open_at(hours, now)

    if profile is None:
        return {
            "available": False,
            "message": "Configure the category-specific operations profile to enable transparent wait estimates.",
            "category_type": kind,
            "is_open_now": is_open_now,
            "current_occupancy_percent": current_percent,
            "estimated_wait_minutes": None,
            "wait_method": "No rule configured yet.",
            "data_quality": "low",
            "confidence_percent": 0,
            "next_hours": [],
            "busy_periods": [],
            "quiet_periods": [],
            "recommended_times": [],
            "historical_peak_hours": [],
            "historical_quiet_hours": [],
        }

    wait_minutes, wait_method = calculate_wait_minutes(
        business.category,
        current_occupancy or 0,
        business.capacity,
        profile,
        services,
    )
    by_hour: dict[int, list[int]] = defaultdict(list)
    for record in history:
        capacity = int(_get(record, "capacity", business.capacity) or business.capacity)
        if capacity > 0:
            by_hour[_get(record, "recorded_at").hour].append(
                round(int(_get(record, "people_count", 0)) / capacity * 100)
            )
    historical = {
        hour: round(sum(values) / len(values))
        for hour, values in by_hour.items()
    }
    forecast: list[dict[str, Any]] = []
    for offset in range(4):
        point = now + timedelta(hours=offset)
        hour = point.hour
        is_open = _is_open_at(hours, point)
        samples = len(by_hour.get(hour, []))
        if offset == 0 and current_percent is not None:
            percent = current_percent
            source = "current occupancy"
        elif hour in historical:
            percent = historical[hour]
            source = "occupancy history"
        else:
            percent = current_percent or 0
            source = "current baseline"
        forecast.append(_window(hour, max(0, min(100, percent)), is_open, samples, source))

    historical_windows = [
        _window(hour, percent, True, len(by_hour[hour]), "occupancy history")
        for hour, percent in historical.items()
    ]
    historical_peak = sorted(historical_windows, key=lambda item: item["average_occupancy_percent"], reverse=True)[:3]
    historical_quiet = sorted(historical_windows, key=lambda item: item["average_occupancy_percent"])[:3]
    busy = [item for item in historical_windows if item["average_occupancy_percent"] >= 60]
    quiet = [item for item in historical_windows if item["average_occupancy_percent"] < 45]
    candidates = [item for item in (historical_quiet or forecast) if item["is_open"]]
    recommended = sorted(candidates, key=lambda item: item["average_occupancy_percent"])[:3]

    required_fields = {
        "salon": ("employees_count", "available_employees", "service_stations", "haircut_duration_minutes", "beard_duration_minutes", "other_service_duration_minutes"),
        "restaurant": ("seating_capacity", "table_count", "dining_duration_minutes", "average_table_turnover_per_hour"),
        "other": ("service_capacity", "available_service_capacity", "default_service_duration_minutes"),
    }[kind]
    complete = sum(_get(profile, field) is not None for field in required_fields)
    profile_score = complete / len(required_fields)
    history_score = min(1.0, len(history) / 24)
    source_score = 1.0 if latest and _get(latest, "source") == "ai_video" else 0.7 if latest else 0.3
    confidence = round((profile_score * 0.45 + history_score * 0.35 + source_score * 0.2) * 100)
    quality = "high" if confidence >= 75 else "medium" if confidence >= 50 else "low"

    message = (
        "Rule-based estimate blends configured operations with current occupancy and historical hour patterns; no trained ML model is used."
        if history
        else "Rule-based estimate uses configured operations and current occupancy. Historical accuracy will improve as records accumulate."
    )
    return {
        "available": True,
        "message": message,
        "category_type": kind,
        "is_open_now": is_open_now,
        "current_occupancy_percent": current_percent,
        "estimated_wait_minutes": wait_minutes if is_open_now else 0,
        "wait_method": wait_method,
        "data_quality": quality,
        "confidence_percent": confidence,
        "next_hours": forecast,
        "busy_periods": busy[:6],
        "quiet_periods": quiet[:6],
        "recommended_times": recommended,
        "historical_peak_hours": historical_peak,
        "historical_quiet_hours": historical_quiet,
    }
