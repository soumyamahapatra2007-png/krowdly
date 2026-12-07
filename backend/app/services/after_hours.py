from dataclasses import dataclass
from datetime import datetime, time, timedelta
from typing import Iterable


@dataclass(frozen=True)
class ScheduleDecision:
    is_after_hours: bool
    in_grace_period: bool
    reason: str


def _business_day(timestamp: datetime) -> int:
    # Krowdly stores Sunday as 0, matching the owner dashboard.
    return (timestamp.weekday() + 1) % 7


def _naive_timestamp(timestamp: datetime) -> datetime:
    return timestamp.replace(tzinfo=None)


def _contains(current: time, starts_at: time, ends_at: time) -> bool:
    return starts_at <= current < ends_at


def _trusted_label(timestamp: datetime, trusted_windows: Iterable[object]) -> str | None:
    current = timestamp.time().replace(tzinfo=None)
    for window in trusted_windows:
        if not getattr(window, "enabled", True):
            continue
        matches_date = (
            getattr(window, "exception_date", None) == timestamp.date()
        )
        matches_weekday = (
            getattr(window, "exception_date", None) is None
            and getattr(window, "day_of_week", None) == _business_day(timestamp)
        )
        if (matches_date or matches_weekday) and _contains(
            current, window.starts_at, window.ends_at
        ):
            return window.label
    return None


def evaluate_schedule(
    timestamp: datetime,
    business_hours: Iterable[object],
    exceptions: Iterable[object],
    trusted_windows: Iterable[object],
    grace_period_minutes: int = 10,
) -> ScheduleDecision:
    """Evaluate a timestamp without making any machine-learning claims.

    Business hours are local wall-clock values. A future deployment can add a
    business timezone to the model; until then the timestamp supplied by the
    camera worker is treated as the business-local timestamp.
    """
    grace = max(0, grace_period_minutes)
    trusted = _trusted_label(timestamp, trusted_windows)
    if trusted:
        return ScheduleDecision(False, False, f"Trusted access window: {trusted}")

    exception = next(
        (
            item
            for item in exceptions
            if getattr(item, "enabled", True)
            and getattr(item, "exception_date", None) == timestamp.date()
        ),
        None,
    )
    schedule = None
    if exception is not None:
        if not exception.is_closed:
            schedule = exception
        else:
            schedule = False
    else:
        day = _business_day(timestamp)
        schedule = next(
            (
                item
                for item in business_hours
                if getattr(item, "day_of_week", None) == day
            ),
            None,
        )

    local_now = _naive_timestamp(timestamp)
    current = local_now.time()

    if schedule is False or schedule is None or getattr(schedule, "is_closed", False):
        boundary = datetime.combine(local_now.date(), time.min) + timedelta(
            minutes=grace
        )
        if local_now < boundary:
            return ScheduleDecision(
                False,
                True,
                "Closed schedule is within the configured grace period",
            )
        return ScheduleDecision(True, False, "Business is closed for this date")

    opens_at = schedule.opens_at
    closes_at = schedule.closes_at
    if opens_at is None or closes_at is None:
        return ScheduleDecision(True, False, "No complete opening schedule is configured")

    opening = datetime.combine(local_now.date(), opens_at)
    closing = datetime.combine(local_now.date(), closes_at)
    if local_now < opening:
        grace_boundary = opening - timedelta(minutes=grace)
        if local_now >= grace_boundary:
            return ScheduleDecision(
                False,
                True,
                "Before opening time but inside the configured grace period",
            )
        return ScheduleDecision(True, False, "Before the configured opening time")

    if current < closes_at:
        return ScheduleDecision(False, False, "Business is within configured opening hours")

    grace_boundary = closing + timedelta(minutes=grace)
    if local_now < grace_boundary:
        return ScheduleDecision(
            False,
            True,
            "After closing time but inside the configured grace period",
        )
    return ScheduleDecision(True, False, "After the configured closing time")


@dataclass
class AfterHoursFrameGate:
    """Small in-process gate useful to camera workers and unit tests."""

    required_confirmed_frames: int = 3
    empty_frames_to_clear: int = 3
    presence_frames: int = 0
    empty_frames: int = 0
    event_active: bool = False

    def observe(
        self,
        person_count: int,
        decision: ScheduleDecision,
        confirmed_frames: int = 1,
    ) -> bool:
        if not decision.is_after_hours or person_count <= 0:
            self.presence_frames = 0
            self.empty_frames += 1
            if self.empty_frames >= max(1, self.empty_frames_to_clear):
                self.event_active = False
            return False

        self.empty_frames = 0
        self.presence_frames = max(
            self.presence_frames + 1,
            max(0, confirmed_frames),
        )
        if self.event_active or self.presence_frames < max(1, self.required_confirmed_frames):
            return False
        self.event_active = True
        return True
