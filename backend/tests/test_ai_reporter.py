from datetime import datetime, timezone

from app.ai.reporter import BackendOccupancyReporter
from app.ai.types import OccupancySnapshot


class FakeResponse:
    def raise_for_status(self):
        return None

    def json(self):
        return {"accepted": True}


class FakeClient:
    instance = None

    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.calls = []
        FakeClient.instance = self

    def post(self, url, json):
        self.calls.append((url, json))
        return FakeResponse()

    def close(self):
        return None


def test_reporter_sends_authenticated_metadata_only(monkeypatch):
    monkeypatch.setattr("app.ai.reporter.httpx.Client", FakeClient)

    reporter = BackendOccupancyReporter(
        backend_url="https://api.example.test",
        business_id=42,
        access_token="owner-token",
    )
    response = reporter.publish(
        OccupancySnapshot(
            occupancy=7,
            capacity=20,
            crowd_level="Moderate",
            confidence_score=0.82,
            camera_health="healthy",
            observed_at=datetime(2026, 12, 6, tzinfo=timezone.utc),
            tracked_count=7,
            entry_events=1,
            exit_events=0,
        )
    )

    client = FakeClient.instance
    assert client is not None
    assert client.kwargs["headers"] == {
        "Authorization": "Bearer owner-token"
    }
    url, payload = client.calls[0]
    assert url.endswith("/api/v1/occupancy/42")
    assert payload["source"] == "ai_video"
    assert payload["observed_at"].endswith("+00:00")
    assert "frame" not in payload
    assert "video" not in payload
    assert response == {"accepted": True}
