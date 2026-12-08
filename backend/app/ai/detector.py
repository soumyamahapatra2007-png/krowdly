from collections.abc import Sequence
from pathlib import Path

from app.ai.types import TrackedPerson


class YoloByteTrackDetector:
    """YOLO person detector using Ultralytics' persistent ByteTrack mode."""

    def __init__(
        self,
        model_path: str = "yolo11s.pt",
        confidence: float = 0.25,
        device: str | None = None,
        image_size: int = 960,
        max_detections: int = 1000,
        tracker_config: str | Path | None = None,
    ):
        if not 0 < confidence <= 1:
            raise ValueError("confidence must be greater than 0 and at most 1")
        if image_size <= 0:
            raise ValueError("image_size must be positive")
        if max_detections <= 0:
            raise ValueError("max_detections must be positive")

        try:
            from ultralytics import YOLO
        except ImportError as error:
            raise RuntimeError(
                "AI dependencies are not installed. Run "
                "pip install -r requirements-ai.txt in backend."
            ) from error

        self.model = YOLO(model_path)
        self.confidence = confidence
        self.device = device
        self.image_size = image_size
        self.max_detections = max_detections
        self.tracker_config = str(
            tracker_config
            or Path(__file__).with_name("bytetrack-crowdcheck.yaml")
        )

    def track(self, frame: object) -> list[TrackedPerson]:
        results = self.model.track(
            frame,
            persist=True,
            classes=[0],
            conf=self.confidence,
            tracker=self.tracker_config,
            imgsz=self.image_size,
            max_det=self.max_detections,
            verbose=False,
            device=self.device,
        )
        if not results or results[0].boxes is None:
            return []

        boxes = results[0].boxes
        if boxes.id is None:
            return []

        track_ids: Sequence[int] = boxes.id.int().cpu().tolist()
        confidences: Sequence[float] = boxes.conf.cpu().tolist()
        coordinates = boxes.xyxy.cpu().tolist()

        return [
            TrackedPerson(
                track_id=int(track_id),
                bbox=tuple(float(value) for value in bbox),
                confidence=float(confidence),
            )
            for track_id, confidence, bbox in zip(
                track_ids,
                confidences,
                coordinates,
                strict=True,
            )
        ]
