from pathlib import Path

import pytest

from app.ai.counting import OccupancyCounter
from app.ai.types import LineSegment, TrackedPerson
from app.ai.video import VideoProcessor

cv2 = pytest.importorskip("cv2")


class RecordedTestTracker:
    """Deterministic tracked people for the generated MP4 test recording."""

    def __init__(self):
        self.frame_index = 0

    def track(self, frame: object) -> list[TrackedPerson]:
        del frame
        positions = {
            0: [],
            1: [40],
            2: [65],
            3: [80],
            4: [90],
            5: [110],
        }
        y = positions.get(self.frame_index, [])
        self.frame_index += 1
        return [
            TrackedPerson(1, (70, value - 10, 90, value + 10), 0.92)
            for value in y
        ]


class BaselineAndMovementTracker:
    def __init__(self):
        self.frame_index = 0

    def track(self, frame: object) -> list[TrackedPerson]:
        del frame
        frames = {
            0: [(1, 70), (2, 80)],
            1: [(1, 70), (2, 80)],
            2: [(1, 70), (2, 80), (3, 40)],
            3: [(1, 70), (2, 80), (3, 65)],
            4: [(1, 110), (2, 80), (3, 65)],
        }
        people = [
            TrackedPerson(
                track_id,
                (40 + track_id * 20, y - 10, 60 + track_id * 20, y + 10),
                0.92,
            )
            for track_id, y in frames.get(self.frame_index, [])
        ]
        self.frame_index += 1
        return people


def test_recorded_mp4_entry_and_exit_pipeline(tmp_path: Path):
    video_path = tmp_path / "people_entering_leaving.mp4"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        8.0,
        (160, 120),
    )
    assert writer.isOpened()
    for frame_index in range(6):
        frame = cv2.UMat(120, 160, cv2.CV_8UC3).get()
        cv2.putText(
            frame,
            f"test frame {frame_index}",
            (10, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1,
        )
        writer.write(frame)
    writer.release()

    counter = OccupancyCounter(
        LineSegment((0, 50), (160, 50), "entry", "entry", 1),
        LineSegment((0, 100), (160, 100), "exit", "exit", -1),
    )
    summary = VideoProcessor(
        video_path=video_path,
        tracker=RecordedTestTracker(),
        counter=counter,
        capacity=20,
    ).run()

    assert summary.frames_processed == 6
    assert summary.maximum_occupancy == 1
    assert summary.final_occupancy == 0
    assert summary.final_snapshot is not None
    assert summary.final_snapshot.entry_events == 0
    assert summary.camera_health == "healthy"


def test_recorded_mp4_bootstraps_existing_people_then_counts_changes(
    tmp_path: Path,
):
    video_path = tmp_path / "baseline_then_movement.mp4"
    writer = cv2.VideoWriter(
        str(video_path),
        cv2.VideoWriter_fourcc(*"mp4v"),
        8.0,
        (160, 120),
    )
    assert writer.isOpened()
    for frame_index in range(5):
        frame = cv2.UMat(120, 160, cv2.CV_8UC3).get()
        cv2.putText(
            frame,
            f"baseline frame {frame_index}",
            (10, 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (255, 255, 255),
            1,
        )
        writer.write(frame)
    writer.release()

    counter = OccupancyCounter(
        LineSegment((0, 50), (160, 50), "entry", "entry", 1),
        LineSegment((0, 100), (160, 100), "exit", "exit", -1),
    )
    summary = VideoProcessor(
        video_path=video_path,
        tracker=BaselineAndMovementTracker(),
        counter=counter,
        capacity=20,
        auto_initialize_occupancy=True,
        initialization_frames=2,
        initialization_min_presence_frames=2,
    ).run()

    assert summary.maximum_occupancy == 3
    assert summary.final_occupancy == 2
