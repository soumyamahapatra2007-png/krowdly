"""Privacy-preserving video occupancy tools for local/backend workers."""

from app.ai.counting import OccupancyCounter, crowd_level_for
from app.ai.types import (
    CameraHealth,
    CounterUpdate,
    LineSegment,
    LineSpec,
    OccupancySnapshot,
    TrackedPerson,
)

__all__ = [
    "CameraHealth",
    "CounterUpdate",
    "LineSegment",
    "LineSpec",
    "OccupancyCounter",
    "OccupancySnapshot",
    "TrackedPerson",
    "crowd_level_for",
]
