from typing import Any

import httpx

from app.ai.types import OccupancySnapshot


class BackendOccupancyReporter:
    """Send anonymous occupancy metadata using an owner JWT."""

    def __init__(
        self,
        backend_url: str,
        business_id: int,
        access_token: str,
        camera_id: int | None = None,
        timeout_seconds: float = 10.0,
    ):
        self.backend_url = backend_url.rstrip("/")
        self.business_id = business_id
        self.camera_id = camera_id
        self.client = httpx.Client(
            timeout=timeout_seconds,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    def publish(self, snapshot: OccupancySnapshot) -> dict[str, Any]:
        payload = {
            "people_count": snapshot.occupancy,
            "capacity": snapshot.capacity,
            "crowd_level": snapshot.crowd_level,
            "estimated_wait_minutes": 0,
            "observed_at": snapshot.observed_at.isoformat(),
            "confidence_score": snapshot.confidence_score,
            "camera_health": snapshot.camera_health,
            "source": "ai_video",
        }
        if self.camera_id is not None:
            payload["camera_id"] = self.camera_id
        response = self.client.post(
            f"{self.backend_url}/api/v1/occupancy/{self.business_id}",
            json=payload,
        )
        response.raise_for_status()
        if self.camera_id is not None and snapshot.presence_frames is not None:
            observation_response = self.client.post(
                f"{self.backend_url}/api/v1/security/"
                f"{self.business_id}/after-hours/observations",
                json={
                    "camera_id": self.camera_id,
                    "person_count": snapshot.occupancy,
                    "confirmed_frames": snapshot.presence_frames,
                    "observed_at": snapshot.observed_at.isoformat(),
                },
            )
            observation_response.raise_for_status()
        return response.json()

    def publish_health(self, status: str, observed_at: str | None = None) -> dict[str, Any] | None:
        if self.camera_id is None:
            return None
        response = self.client.post(
            f"{self.backend_url}/api/v1/security/"
            f"{self.business_id}/cameras/{self.camera_id}/heartbeat",
            json={
                "status": status,
                "observed_at": observed_at,
            },
        )
        response.raise_for_status()
        return response.json()

    def close(self) -> None:
        self.client.close()
