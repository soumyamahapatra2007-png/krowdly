from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from time import monotonic
from typing import Protocol

from app.ai.counting import OccupancyCounter, crowd_level_for
from app.ai.health import CameraHealthMonitor
from app.ai.types import (
    CounterUpdate,
    LineSpec,
    OccupancySnapshot,
    TrackedPerson,
)


class PersonTracker(Protocol):
    def track(self, frame: object) -> list[TrackedPerson]: ...


class OccupancyReporter(Protocol):
    def publish(self, snapshot: OccupancySnapshot) -> object: ...


@dataclass(frozen=True)
class VideoProcessSummary:
    frames_processed: int
    final_occupancy: int
    maximum_occupancy: int
    reports_sent: int
    stopped_by_user: bool
    camera_health: str
    final_snapshot: OccupancySnapshot | None


class VideoProcessor:
    """Process a local video or RTSP source without storing frames."""

    def __init__(
        self,
        video_path: str | Path,
        tracker: PersonTracker,
        counter: OccupancyCounter | None = None,
        entry_line: LineSpec | None = None,
        exit_line: LineSpec | None = None,
        capacity: int = 100,
        initial_occupancy: int = 0,
        expected_fps: float = 0.0,
        reporter: OccupancyReporter | None = None,
        report_interval_seconds: float = 15.0,
        display: bool = False,
        manual_step: int = 1,
        auto_initialize_occupancy: bool | None = None,
        initialization_frames: int = 30,
        initialization_min_presence_frames: int = 3,
        minimum_track_age_frames: int = 2,
    ):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        if counter is None and (entry_line is None or exit_line is None):
            raise ValueError("entry_line and exit_line are required without a counter")

        # Keep URLs as strings. Converting an RTSP URL through pathlib can
        # collapse the double slash after the scheme.
        self.video_source = str(video_path)
        self.tracker = tracker
        self.counter = counter
        self.entry_line = entry_line
        self.exit_line = exit_line
        self.capacity = capacity
        self.initial_occupancy = max(0, initial_occupancy)
        self.expected_fps = expected_fps
        self.reporter = reporter
        self.report_interval_seconds = max(0.0, report_interval_seconds)
        self.display = display
        self.manual_step = max(1, manual_step)
        self.auto_initialize_occupancy = auto_initialize_occupancy
        self.initialization_frames = max(0, initialization_frames)
        self.initialization_min_presence_frames = max(
            1, initialization_min_presence_frames
        )
        self.minimum_track_age_frames = max(1, minimum_track_age_frames)

    def run(self) -> VideoProcessSummary:
        try:
            import cv2
        except ImportError as error:
            raise RuntimeError(
                "OpenCV is not installed. Run pip install -r requirements-ai.txt."
            ) from error

        capture = cv2.VideoCapture(self.video_source)
        if not capture.isOpened():
            publish_health = getattr(self.reporter, "publish_health", None)
            if callable(publish_health):
                publish_health("offline", datetime.now(timezone.utc).isoformat())
            raise ValueError(f"Could not open video source: {self.video_source}")

        is_live_source = "://" in self.video_source

        width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        source_fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
        counter_was_provided = self.counter is not None
        if self.counter is None:
            self.counter = OccupancyCounter(
                self.entry_line.to_pixels(width, height),
                self.exit_line.to_pixels(width, height),
                initial_occupancy=self.initial_occupancy,
                minimum_track_age_frames=self.minimum_track_age_frames,
            )
        health = CameraHealthMonitor(
            expected_fps=self.expected_fps or source_fps
        )

        frame_count = 0
        maximum_occupancy = self.counter.occupancy
        reports_sent = 0
        stopped_by_user = False
        last_report_at = 0.0
        final_snapshot: OccupancySnapshot | None = None
        auto_initialize = (
            self.auto_initialize_occupancy
            if self.auto_initialize_occupancy is not None
            else not counter_was_provided and self.initial_occupancy == 0
        ) and self.initialization_frames > 0
        occupancy_initialized = not auto_initialize
        initialization_frame_count = 0
        initialization_observations: dict[int, int] = {}
        initialization_people: dict[int, TrackedPerson] = {}
        consecutive_presence_frames = 0

        try:
            while True:
                ok, frame = capture.read()
                if not ok:
                    if is_live_source:
                        for _ in range(health.failure_limit):
                            health.frame_failed()
                    break

                frame_count += 1
                try:
                    people = self.tracker.track(frame)
                    health.frame_received()
                except Exception:
                    health.frame_failed()
                    people = []

                if people:
                    consecutive_presence_frames += 1
                else:
                    consecutive_presence_frames = 0

                if not occupancy_initialized:
                    initialization_frame_count += 1
                    for person in people:
                        initialization_observations[person.track_id] = (
                            initialization_observations.get(person.track_id, 0)
                            + 1
                        )
                        initialization_people[person.track_id] = person

                    if initialization_frame_count >= self.initialization_frames:
                        stable_people = self._stable_initial_people(
                            initialization_observations,
                            initialization_people,
                            initialization_frame_count,
                        )
                        self.counter.initialize_from_people(stable_people)
                        occupancy_initialized = True

                if occupancy_initialized:
                    update = self.counter.update(people)
                else:
                    update = CounterUpdate(
                        occupancy=self.counter.occupancy,
                        delta=0,
                        confidence_score=self._confidence_for(people),
                        entry_events=0,
                        exit_events=0,
                        tracked_count=len(people),
                    )
                maximum_occupancy = max(maximum_occupancy, update.occupancy)
                final_snapshot = self._snapshot(
                    update, health.status, consecutive_presence_frames
                )

                now = monotonic()
                if (
                    occupancy_initialized
                    and self.reporter is not None
                    and (
                        last_report_at == 0.0
                        or now - last_report_at >= self.report_interval_seconds
                    )
                ):
                    self.reporter.publish(final_snapshot)
                    reports_sent += 1
                    last_report_at = now

                if self.display:
                    self._draw_debug_frame(
                        cv2,
                        frame,
                        people,
                        final_snapshot,
                        calibrating=not occupancy_initialized,
                    )
                    key = cv2.waitKey(1) & 0xFF
                    if key in (27, ord("q")):
                        stopped_by_user = True
                        break
                    if key in (ord("+"), ord("=")):
                        self.counter.apply_manual_correction(self.manual_step)
                    elif key == ord("-"):
                        self.counter.apply_manual_correction(-self.manual_step)
                    elif key == ord("0"):
                        self.counter.set_manual_occupancy(0)
        finally:
            publish_health = getattr(self.reporter, "publish_health", None)
            if callable(publish_health) and is_live_source:
                publish_health(
                    health.status,
                    datetime.now(timezone.utc).isoformat(),
                )
            capture.release()
            if self.display:
                cv2.destroyAllWindows()
            close = getattr(self.reporter, "close", None)
            if callable(close):
                close()

        if not occupancy_initialized:
            stable_people = self._stable_initial_people(
                initialization_observations,
                initialization_people,
                initialization_frame_count,
            )
            self.counter.initialize_from_people(stable_people)
            final_snapshot = self._snapshot(
                CounterUpdate(
                    occupancy=self.counter.occupancy,
                    delta=0,
                    confidence_score=self._confidence_for(stable_people),
                    entry_events=0,
                    exit_events=0,
                    tracked_count=len(stable_people),
                ),
                health.status,
                consecutive_presence_frames,
            )
            maximum_occupancy = max(maximum_occupancy, self.counter.occupancy)

        return VideoProcessSummary(
            frames_processed=frame_count,
            final_occupancy=self.counter.occupancy,
            maximum_occupancy=maximum_occupancy,
            reports_sent=reports_sent,
            stopped_by_user=stopped_by_user,
            camera_health=health.status,
            final_snapshot=final_snapshot,
        )

    def _stable_initial_people(
        self,
        observations: dict[int, int],
        people_by_track: dict[int, TrackedPerson],
        frame_count: int,
    ) -> list[TrackedPerson]:
        if not people_by_track:
            return []

        minimum_observations = min(
            self.initialization_min_presence_frames,
            max(1, frame_count),
        )
        return [
            person
            for track_id, person in people_by_track.items()
            if observations.get(track_id, 0) >= minimum_observations
        ]

    @staticmethod
    def _confidence_for(people: list[TrackedPerson]) -> float:
        if not people:
            return 0.0
        return round(
            sum(max(0.0, min(1.0, person.confidence)) for person in people)
            / len(people),
            4,
        )

    def _snapshot(
        self,
        update: CounterUpdate,
        camera_health: str,
        presence_frames: int | None = None,
    ) -> OccupancySnapshot:
        return OccupancySnapshot(
            occupancy=update.occupancy,
            capacity=self.capacity,
            crowd_level=crowd_level_for(update.occupancy, self.capacity),
            confidence_score=update.confidence_score,
            camera_health=camera_health,  # type: ignore[arg-type]
            observed_at=datetime.now(timezone.utc),
            tracked_count=update.tracked_count,
            entry_events=update.entry_events,
            exit_events=update.exit_events,
            presence_frames=presence_frames,
        )

    def _draw_debug_frame(
        self,
        cv2: object,
        frame: object,
        people: list[TrackedPerson],
        snapshot: OccupancySnapshot,
        calibrating: bool = False,
    ) -> None:
        for person in people:
            x1, y1, x2, y2 = (int(value) for value in person.bbox)
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 220, 120), 2)
            cv2.putText(
                frame,
                f"person {person.track_id} {person.confidence:.2f}",
                (x1, max(20, y1 - 8)),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (0, 220, 120),
                1,
                cv2.LINE_AA,
            )

        for line, color in (
            (self.counter.entry_line, (0, 200, 0)),
            (self.counter.exit_line, (0, 0, 220)),
        ):
            cv2.line(
                frame,
                tuple(int(value) for value in line.p1),
                tuple(int(value) for value in line.p2),
                color,
                2,
            )

        status = (
            "Calibrating initial occupancy..."
            if calibrating
            else (
                f"Occupancy: {snapshot.occupancy}/{snapshot.capacity} | "
                f"{snapshot.crowd_level} | "
                f"Confidence: {snapshot.confidence_score:.2f} | "
                f"Camera: {snapshot.camera_health}"
            )
        )
        cv2.putText(
            frame,
            status,
            (16, 28),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        cv2.imshow("Krowdly AI - local preview", frame)
