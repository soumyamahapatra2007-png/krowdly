from types import SimpleNamespace

from app.ai.detector import YoloByteTrackDetector


class FakeTensor:
    def __init__(self, values):
        self.values = values

    def int(self):
        return self

    def cpu(self):
        return self

    def tolist(self):
        return self.values


class FakeBoxes:
    id = FakeTensor([11, 12])
    conf = FakeTensor([0.91, 0.73])
    xyxy = FakeTensor([[1, 2, 30, 40], [50, 60, 90, 120]])


class FakeYOLO:
    instances = []

    def __init__(self, model_path):
        self.model_path = model_path
        self.calls = []
        self.__class__.instances.append(self)

    def track(self, frame, **kwargs):
        self.calls.append((frame, kwargs))
        return [SimpleNamespace(boxes=FakeBoxes())]


def test_yolo_detector_requests_person_tracking_and_returns_stable_tracks(
    monkeypatch,
):
    monkeypatch.setitem(
        __import__("sys").modules,
        "ultralytics",
        SimpleNamespace(YOLO=FakeYOLO),
    )
    FakeYOLO.instances.clear()

    detector = YoloByteTrackDetector(
        model_path="yolo11s.pt",
        confidence=0.20,
        image_size=960,
        max_detections=1000,
    )
    tracks = detector.track("frame")

    assert [track.track_id for track in tracks] == [11, 12]
    assert tracks[0].bbox == (1.0, 2.0, 30.0, 40.0)
    assert tracks[0].confidence == 0.91

    _, kwargs = FakeYOLO.instances[0].calls[0]
    assert kwargs["classes"] == [0]
    assert kwargs["persist"] is True
    assert kwargs["conf"] == 0.20
    assert kwargs["imgsz"] == 960
    assert kwargs["max_det"] == 1000
