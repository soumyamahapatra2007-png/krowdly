from datetime import date, datetime, time, timezone
from types import SimpleNamespace

from app.services.after_hours import AfterHoursFrameGate, evaluate_schedule


def hours(day: int, opens_at: time, closes_at: time):
    return SimpleNamespace(
        day_of_week=day,
        is_closed=False,
        opens_at=opens_at,
        closes_at=closes_at,
    )


def test_schedule_handles_open_close_grace_and_holiday_override():
    weekly_hours = [hours(1, time(9), time(18))]
    monday_open = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
    after_close_grace = datetime(2026, 12, 7, 18, 5, tzinfo=timezone.utc)
    after_close = datetime(2026, 12, 7, 18, 11, tzinfo=timezone.utc)

    assert not evaluate_schedule(
        monday_open, weekly_hours, [], [], grace_period_minutes=10
    ).is_after_hours
    assert evaluate_schedule(
        after_close_grace, weekly_hours, [], [], grace_period_minutes=10
    ).in_grace_period
    assert evaluate_schedule(
        after_close, weekly_hours, [], [], grace_period_minutes=10
    ).is_after_hours

    holiday = SimpleNamespace(
        exception_date=date(2026, 12, 7),
        enabled=True,
        is_closed=True,
        opens_at=None,
        closes_at=None,
    )
    holiday_result = evaluate_schedule(
        monday_open, weekly_hours, [holiday], [], grace_period_minutes=0
    )
    assert holiday_result.is_after_hours
    assert "closed" in holiday_result.reason.lower()


def test_trusted_access_suppresses_alert_window():
    trusted = SimpleNamespace(
        enabled=True,
        exception_date=None,
        day_of_week=1,
        starts_at=time(18),
        ends_at=time(20),
        label="Cleaning team",
    )
    result = evaluate_schedule(
        datetime(2026, 12, 7, 19, tzinfo=timezone.utc),
        [hours(1, time(9), time(18))],
        [],
        [trusted],
        grace_period_minutes=0,
    )
    assert not result.is_after_hours
    assert "Cleaning team" in result.reason


def test_frame_gate_requires_confirmation_and_suppresses_continuous_duplicates():
    decision = evaluate_schedule(
        datetime(2026, 12, 7, 23, tzinfo=timezone.utc),
        [hours(1, time(9), time(18))],
        [],
        [],
        grace_period_minutes=0,
    )
    gate = AfterHoursFrameGate(required_confirmed_frames=3, empty_frames_to_clear=2)

    assert not gate.observe(1, decision, confirmed_frames=1)
    assert not gate.observe(1, decision, confirmed_frames=2)
    assert gate.observe(1, decision, confirmed_frames=3)
    assert not gate.observe(1, decision, confirmed_frames=4)
    assert not gate.observe(0, decision)
    assert not gate.observe(0, decision)
    assert gate.observe(1, decision, confirmed_frames=3)
