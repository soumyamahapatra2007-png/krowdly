import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db.session import get_db
from app.main import app


@pytest_asyncio.fixture
async def client():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    try:
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


async def register_and_login(
    client: AsyncClient,
    role: str,
    email: str,
) -> dict[str, str]:
    register_endpoint = (
        "/api/v1/auth/register/owner"
        if role == "business_owner"
        else "/api/v1/auth/register/customer"
    )
    password = "stage3-password"

    register_response = await client.post(
        register_endpoint,
        json={"email": email, "password": password},
    )
    assert register_response.status_code == 200

    login_response = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": password},
    )
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]
    return {"Authorization": "Bearer " + token}


@pytest.mark.asyncio
async def test_customer_and_owner_workflows_are_authorized(client):
    owner_headers = await register_and_login(
        client,
        "business_owner",
        "owner-stage3@example.com",
    )
    customer_headers = await register_and_login(
        client,
        "customer",
        "customer-stage3@example.com",
    )

    owner_me = await client.get(
        "/api/v1/auth/me",
        headers=owner_headers,
    )
    assert owner_me.status_code == 200
    assert owner_me.json()["role"] == "business_owner"

    create_business = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            "name": "Stage 3 Test Cafe",
            "category": "Cafe",
            "description": "Workflow test business",
            "address": "1 Test Street",
            "capacity": 80,
            "latitude": 20.2961,
            "longitude": 85.8245,
            "phone": "555-0100",
        },
    )
    assert create_business.status_code == 201
    business = create_business.json()
    business_id = business["id"]
    assert business["capacity"] == 80

    my_businesses = await client.get(
        "/api/v1/businesses/mine",
        headers=owner_headers,
    )
    assert my_businesses.status_code == 200
    assert [item["id"] for item in my_businesses.json()] == [business_id]

    camera_without_permission = await client.post(
        "/api/v1/security/" + str(business_id) + "/cameras",
        headers=owner_headers,
        json={
            "name": "Unapproved camera",
            "source_type": "local_worker",
        },
    )
    assert camera_without_permission.status_code == 400

    camera_response = await client.post(
        "/api/v1/security/" + str(business_id) + "/cameras",
        headers=owner_headers,
        json={
            "name": "Main entrance camera",
            "source_type": "local_worker",
            "owner_consent_granted": True,
        },
    )
    assert camera_response.status_code == 201
    camera = camera_response.json()
    camera_id = camera["id"]
    assert camera["business_id"] == business_id
    assert camera["status"] == "offline"

    customer_camera_list = await client.get(
        "/api/v1/security/" + str(business_id) + "/cameras",
        headers=customer_headers,
    )
    assert customer_camera_list.status_code == 403

    camera_edit = await client.patch(
        "/api/v1/security/"
        + str(business_id)
        + "/cameras/"
        + str(camera_id),
        headers=owner_headers,
        json={"name": "Updated entrance camera", "is_active": True},
    )
    assert camera_edit.status_code == 200
    assert camera_edit.json()["name"] == "Updated entrance camera"
    assert camera_edit.json()["is_active"] is True

    camera_list = await client.get(
        "/api/v1/security/" + str(business_id) + "/cameras",
        headers=owner_headers,
    )
    assert camera_list.status_code == 200
    assert camera_list.json()[0]["id"] == camera_id

    customer_edit = await client.patch(
        "/api/v1/businesses/" + str(business_id),
        headers=customer_headers,
        json={"name": "Unauthorized Edit"},
    )
    assert customer_edit.status_code == 403

    edit_business = await client.patch(
        "/api/v1/businesses/" + str(business_id),
        headers=owner_headers,
        json={"capacity": 100, "category": "Restaurant"},
    )
    assert edit_business.status_code == 200
    assert edit_business.json()["capacity"] == 100

    service_response = await client.post(
        "/api/v1/businesses/"
        + str(business_id)
        + "/services",
        headers=owner_headers,
        json={
            "name": "Lunch Set",
            "description": "A test service",
            "price": 25,
            "duration_minutes": 45,
        },
    )
    assert service_response.status_code == 201
    service_id = service_response.json()["id"]

    customer_service_edit = await client.patch(
        "/api/v1/businesses/"
        + str(business_id)
        + "/services/"
        + str(service_id),
        headers=customer_headers,
        json={"price": 1},
    )
    assert customer_service_edit.status_code == 403

    service_edit = await client.patch(
        "/api/v1/businesses/"
        + str(business_id)
        + "/services/"
        + str(service_id),
        headers=owner_headers,
        json={"price": 30},
    )
    assert service_edit.status_code == 200
    assert service_edit.json()["price"] == 30

    hours = [
        {
            "day_of_week": day,
            "is_closed": day == 0,
            "opens_at": None if day == 0 else "09:00",
            "closes_at": None if day == 0 else "18:00",
        }
        for day in range(7)
    ]
    hours_response = await client.put(
        "/api/v1/businesses/" + str(business_id) + "/hours",
        headers=owner_headers,
        json=hours,
    )
    assert hours_response.status_code == 200
    assert len(hours_response.json()) == 7

    customer_hours = await client.get(
        "/api/v1/businesses/" + str(business_id) + "/hours"
    )
    assert customer_hours.status_code == 200
    assert customer_hours.json()[0]["is_closed"] is True

    alert_settings = await client.put(
        "/api/v1/security/"
        + str(business_id)
        + "/alert-settings",
        headers=owner_headers,
        json={
            "enabled": True,
            "after_hours_enabled": True,
            "occupancy_threshold_percent": 85,
        },
    )
    assert alert_settings.status_code == 200
    assert alert_settings.json()["occupancy_threshold_percent"] == 85

    customer_alert_edit = await client.put(
        "/api/v1/security/"
        + str(business_id)
        + "/alert-settings",
        headers=customer_headers,
        json={
            "enabled": False,
            "after_hours_enabled": False,
            "occupancy_threshold_percent": 50,
        },
    )
    assert customer_alert_edit.status_code == 403

    occupancy_response = await client.post(
        "/api/v1/occupancy/" + str(business_id),
        headers=owner_headers,
        json={
            "people_count": 20,
            "capacity": 100,
            "crowd_level": "Moderate",
            "estimated_wait_minutes": 15,
            "observed_at": "2026-12-06T12:00:00+00:00",
            "confidence_score": 0.81,
            "camera_health": "healthy",
            "source": "ai_video",
            "camera_id": camera_id,
        },
    )
    assert occupancy_response.status_code == 201
    assert occupancy_response.json()["crowd_level"] == "Low"

    refreshed_camera = await client.get(
        "/api/v1/security/" + str(business_id) + "/cameras",
        headers=owner_headers,
    )
    assert refreshed_camera.status_code == 200
    assert refreshed_camera.json()[0]["status"] == "healthy"
    assert refreshed_camera.json()[0]["last_seen_at"] is not None

    heartbeat = await client.post(
        f"/api/v1/security/{business_id}/cameras/{camera_id}/heartbeat",
        headers=owner_headers,
        json={"status": "degraded", "observed_at": "2026-12-06T12:01:00+00:00"},
    )
    assert heartbeat.status_code == 200
    assert heartbeat.json()["status"] == "degraded"

    operations_profile = await client.put(
        "/api/v1/businesses/" + str(business_id) + "/operations-profile",
        headers=owner_headers,
        json={
            "seating_capacity": 100,
            "table_count": 20,
            "dining_duration_minutes": 60,
            "average_table_turnover_per_hour": 1.5,
        },
    )
    assert operations_profile.status_code == 200
    assert operations_profile.json()["profile_type"] == "restaurant"

    smart_predictions = await client.get(
        "/api/v1/businesses/" + str(business_id) + "/smart-predictions"
    )
    assert smart_predictions.status_code == 200
    assert smart_predictions.json()["available"] is True
    assert smart_predictions.json()["estimated_wait_minutes"] == 0
    assert smart_predictions.json()["confidence_percent"] > 0

    customer_occupancy = await client.get(
        "/api/v1/occupancy/" + str(business_id) + "/latest"
    )
    assert customer_occupancy.status_code == 200
    assert customer_occupancy.json()["estimated_wait_minutes"] == 15
    assert customer_occupancy.json()["confidence_score"] == 0.81
    assert customer_occupancy.json()["camera_health"] == "healthy"
    assert customer_occupancy.json()["source"] == "ai_video"

    customer_services = await client.get(
        "/api/v1/businesses/" + str(business_id) + "/services"
    )
    assert customer_services.status_code == 200
    assert customer_services.json()[0]["price"] == 30

    recommendations = await client.get(
        "/api/v1/businesses/" + str(business_id) + "/recommendations"
    )
    assert recommendations.status_code == 200
    assert recommendations.json()["available"] is True

    customer_delete = await client.delete(
        "/api/v1/businesses/"
        + str(business_id)
        + "/services/"
        + str(service_id),
        headers=customer_headers,
    )
    assert customer_delete.status_code == 403

    owner_delete = await client.delete(
        "/api/v1/businesses/"
        + str(business_id)
        + "/services/"
        + str(service_id),
        headers=owner_headers,
    )
    assert owner_delete.status_code == 204

    camera_delete = await client.delete(
        "/api/v1/security/"
        + str(business_id)
        + "/cameras/"
        + str(camera_id),
        headers=owner_headers,
    )
    assert camera_delete.status_code == 204


@pytest.mark.asyncio
async def test_nearby_businesses_use_exact_radius_filter(client):
    owner_headers = await register_and_login(
        client,
        "business_owner",
        "owner-location-stage4@example.com",
    )

    nearby_response = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            "name": "Stage 4 Nearby Sample",
            "category": "Cafe",
            "description": "Development test record",
            "address": "Bhubaneswar test address",
            "capacity": 40,
            "latitude": 20.2961,
            "longitude": 85.8245,
        },
    )
    assert nearby_response.status_code == 201

    outside_response = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            "name": "Stage 4 Outside Sample",
            "category": "Cafe",
            "description": "Development test record",
            "address": "Outside radius test address",
            "capacity": 40,
            "latitude": 20.52,
            "longitude": 85.8245,
        },
    )
    assert outside_response.status_code == 201

    result = await client.get(
        "/api/v1/locations/nearby",
        params={
            "latitude": 20.2961,
            "longitude": 85.8245,
            "radius_km": 10,
        },
    )
    assert result.status_code == 200
    assert result.json()["total"] == 1
    assert result.json()["businesses"][0]["name"] == "Stage 4 Nearby Sample"

    invalid_radius = await client.get(
        "/api/v1/locations/nearby",
        params={
            "latitude": 20.2961,
            "longitude": 85.8245,
            "radius_km": 25,
        },
    )
    assert invalid_radius.status_code == 422


@pytest.mark.asyncio
async def test_customer_and_owner_can_delete_their_own_accounts(client):
    owner_headers = await register_and_login(
        client,
        "business_owner",
        "owner-delete-account@example.com",
    )

    create_business = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            "name": "Delete Account Sample",
            "category": "Cafe",
            "description": "Deleted with the owner account",
            "address": "Bhubaneswar test address",
            "capacity": 25,
            "latitude": 20.2961,
            "longitude": 85.8245,
        },
    )
    assert create_business.status_code == 201
    business_id = create_business.json()["id"]

    service_response = await client.post(
        "/api/v1/businesses/" + str(business_id) + "/services",
        headers=owner_headers,
        json={
            "name": "Sample service",
            "description": None,
            "price": 100,
            "duration_minutes": 30,
        },
    )
    assert service_response.status_code == 201

    delete_owner = await client.delete(
        "/api/v1/auth/me",
        headers=owner_headers,
    )
    assert delete_owner.status_code == 204

    owner_session = await client.get(
        "/api/v1/auth/me",
        headers=owner_headers,
    )
    assert owner_session.status_code == 401

    deleted_business = await client.get(
        "/api/v1/businesses/" + str(business_id)
    )
    assert deleted_business.status_code == 404

    customer_headers = await register_and_login(
        client,
        "customer",
        "customer-delete-account@example.com",
    )
    delete_customer = await client.delete(
        "/api/v1/auth/me",
        headers=customer_headers,
    )
    assert delete_customer.status_code == 204

    customer_session = await client.get(
        "/api/v1/auth/me",
        headers=customer_headers,
    )
    assert customer_session.status_code == 401


@pytest.mark.asyncio
async def test_owner_can_delete_one_business_without_deleting_account(client):
    owner_headers = await register_and_login(
        client,
        "business_owner",
        "owner-delete-business@example.com",
    )

    business_payload = {
        "category": "Cafe",
        "description": "Development test record",
        "address": "Bhubaneswar test address",
        "capacity": 25,
        "latitude": 20.2961,
        "longitude": 85.8245,
    }
    first_business = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            **business_payload,
            "name": "Business to delete",
            "category": "Garage",
        },
    )
    second_business = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={**business_payload, "name": "Business to keep"},
    )
    assert first_business.status_code == 201
    assert second_business.status_code == 201
    assert first_business.json()["category"] == "Garage"

    first_business_id = first_business.json()["id"]
    second_business_id = second_business.json()["id"]
    other_owner_headers = await register_and_login(
        client,
        "business_owner",
        "other-owner-delete-business@example.com",
    )
    unauthorized_delete = await client.delete(
        "/api/v1/businesses/" + str(first_business_id),
        headers=other_owner_headers,
    )
    assert unauthorized_delete.status_code == 403

    delete_response = await client.delete(
        "/api/v1/businesses/" + str(first_business_id),
        headers=owner_headers,
    )
    assert delete_response.status_code == 204

    deleted_business = await client.get(
        "/api/v1/businesses/" + str(first_business_id)
    )
    assert deleted_business.status_code == 404

    remaining_businesses = await client.get(
        "/api/v1/businesses/mine",
        headers=owner_headers,
    )
    assert remaining_businesses.status_code == 200
    assert [item["id"] for item in remaining_businesses.json()] == [
        second_business_id
    ]

    owner_session = await client.get(
        "/api/v1/auth/me",
        headers=owner_headers,
    )
    assert owner_session.status_code == 200


@pytest.mark.asyncio
async def test_after_hours_alert_confirms_frames_and_suppresses_duplicates(client):
    owner_headers = await register_and_login(
        client,
        "business_owner",
        "after-hours-owner@example.com",
    )
    phone_request = await client.post(
        "/api/v1/auth/me/phone/request-verification",
        headers=owner_headers,
        json={"phone": "+15551234567"},
    )
    assert phone_request.status_code == 200
    assert phone_request.json()["status"] == "demo"
    phone_verify = await client.post(
        "/api/v1/auth/me/phone/verify",
        headers=owner_headers,
        json={"otp": phone_request.json()["demo_code"]},
    )
    assert phone_verify.status_code == 200
    assert phone_verify.json()["phone_verified"] is True

    business_response = await client.post(
        "/api/v1/businesses/",
        headers=owner_headers,
        json={
            "name": "After Hours Cafe",
            "category": "Cafe",
            "description": "Alert integration test",
            "address": "1 Test Street",
            "capacity": 50,
            "latitude": 20.2961,
            "longitude": 85.8245,
            "phone": None,
        },
    )
    assert business_response.status_code == 201
    business_id = business_response.json()["id"]

    camera_response = await client.post(
        f"/api/v1/security/{business_id}/cameras",
        headers=owner_headers,
        json={
            "name": "After-hours camera",
            "source_type": "local_worker",
            "owner_consent_granted": True,
        },
    )
    camera_id = camera_response.json()["id"]
    activate_response = await client.patch(
        f"/api/v1/security/{business_id}/cameras/{camera_id}",
        headers=owner_headers,
        json={"is_active": True},
    )
    assert activate_response.status_code == 200

    hours_payload = [
        {
            "day_of_week": day,
            "is_closed": day != 1,
            "opens_at": "09:00:00" if day == 1 else None,
            "closes_at": "18:00:00" if day == 1 else None,
        }
        for day in range(7)
    ]
    hours_response = await client.put(
        f"/api/v1/businesses/{business_id}/hours",
        headers=owner_headers,
        json=hours_payload,
    )
    assert hours_response.status_code == 200

    settings_response = await client.put(
        f"/api/v1/security/{business_id}/alert-settings",
        headers=owner_headers,
        json={
            "enabled": True,
            "after_hours_enabled": True,
            "occupancy_threshold_percent": 90,
            "grace_period_minutes": 0,
            "required_confirmed_frames": 3,
            "empty_frames_to_clear": 2,
            "sms_enabled": True,
        },
    )
    assert settings_response.status_code == 200

    observation_url = f"/api/v1/security/{business_id}/after-hours/observations"
    for confirmed_frames in (1, 2):
        response = await client.post(
            observation_url,
            headers=owner_headers,
            json={
                "camera_id": camera_id,
                "person_count": 1,
                "confirmed_frames": confirmed_frames,
                "observed_at": "2026-12-07T23:00:00+00:00",
            },
        )
        assert response.status_code == 200
        assert response.json()["triggered"] is False

    triggered = await client.post(
        observation_url,
        headers=owner_headers,
        json={
            "camera_id": camera_id,
            "person_count": 1,
            "confirmed_frames": 3,
            "observed_at": "2026-12-07T23:00:02+00:00",
        },
    )
    assert triggered.status_code == 200
    assert triggered.json()["triggered"] is True
    assert triggered.json()["notification_status"] == "demo"
    assert triggered.json()["notification_provider_confirmed"] is False

    duplicate = await client.post(
        observation_url,
        headers=owner_headers,
        json={
            "camera_id": camera_id,
            "person_count": 1,
            "confirmed_frames": 4,
            "observed_at": "2026-12-07T23:00:03+00:00",
        },
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["duplicate_suppressed"] is True

    alerts = await client.get(
        f"/api/v1/security/{business_id}/alerts",
        headers=owner_headers,
    )
    assert alerts.status_code == 200
    assert len(alerts.json()) == 1
    assert alerts.json()[0]["notification_status"] == "demo"

    delete_business = await client.delete(
        f"/api/v1/businesses/{business_id}",
        headers=owner_headers,
    )
    assert delete_business.status_code == 204
