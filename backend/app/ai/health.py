from collections import deque
from time import monotonic

from app.ai.types import CameraHealth


class CameraHealthMonitor:
    def __init__(self, expected_fps: float = 0.0, failure_limit: int = 3):
        self.expected_fps = max(0.0, expected_fps)
        self.failure_limit = max(1, failure_limit)
        self.frames_processed = 0
        self.consecutive_failures = 0
        self._frame_times: deque[float] = deque(maxlen=30)

    def frame_received(self) -> None:
        self.frames_processed += 1
        self.consecutive_failures = 0
        self._frame_times.append(monotonic())

    def frame_failed(self) -> None:
        self.consecutive_failures += 1

    @property
    def effective_fps(self) -> float:
        if len(self._frame_times) < 2:
            return 0.0
        elapsed = self._frame_times[-1] - self._frame_times[0]
        return (len(self._frame_times) - 1) / elapsed if elapsed > 0 else 0.0

    @property
    def status(self) -> CameraHealth:
        if self.frames_processed == 0 or self.consecutive_failures >= self.failure_limit:
            return "offline"
        if (
            self.expected_fps > 0
            and self.effective_fps > 0
            and self.effective_fps < self.expected_fps * 0.5
        ):
            return "degraded"
        return "healthy"
