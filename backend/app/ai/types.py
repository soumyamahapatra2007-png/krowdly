from dataclasses import dataclass
from datetime import datetime
from typing import Literal


CameraHealth = Literal["healthy", "degraded", "offline"]
LineMode = Literal["entry", "exit"]


@dataclass(frozen=True)
class TrackedPerson:
    """One person track returned by YOLO + ByteTrack."""

    track_id: int
    bbox: tuple[float, float, float, float]
    confidence: float

    @property
    def center(self) -> tuple[float, float]:
        x1, y1, x2, y2 = self.bbox
        return ((x1 + x2) / 2, (y1 + y2) / 2)


@dataclass(frozen=True)
class LineSegment:
    p1: tuple[float, float]
    p2: tuple[float, float]
    name: str
    mode: LineMode
    inside_side: int = 1

    def __post_init__(self) -> None:
        if self.inside_side not in (-1, 1):
            raise ValueError("inside_side must be -1 or 1")

    def side_of(self, point: tuple[float, float]) -> int:
        x1, y1 = self.p1
        x2, y2 = self.p2
        px, py = point
        cross = ((x2 - x1) * (py - y1)) - ((y2 - y1) * (px - x1))

        if abs(cross) < 1e-6:
            return 0

        return 1 if cross > 0 else -1


@dataclass(frozen=True)
class LineSpec:
    """A line expressed as normalized 0..1 coordinates for any video size."""

    x1: float
    y1: float
    x2: float
    y2: float
    name: str
    mode: LineMode
    inside_side: int = 1

    def to_pixels(self, width: int, height: int) -> LineSegment:
        return LineSegment(
            p1=(self.x1 * width, self.y1 * height),
            p2=(self.x2 * width, self.y2 * height),
            name=self.name,
            mode=self.mode,
            inside_side=self.inside_side,
        )


@dataclass(frozen=True)
class CounterUpdate:
    occupancy: int
    delta: int
    confidence_score: float
    entry_events: int
    exit_events: int
    tracked_count: int


@dataclass(frozen=True)
class OccupancySnapshot:
    occupancy: int
    capacity: int
    crowd_level: str
    confidence_score: float
    camera_health: CameraHealth
    observed_at: datetime
    tracked_count: int
    entry_events: int
    exit_events: int
    # Consecutive frames containing at least one tracked person. None keeps
    # backward compatibility for callers that only publish occupancy data.
    presence_frames: int | None = None
