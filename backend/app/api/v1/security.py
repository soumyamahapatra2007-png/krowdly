
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.crud.alert_settings import (
    get_alert_settings,
    upsert_alert_settings,
)
from app.crud.alert import get_alerts_by_business
from app.crud.after_hours import (
    create_schedule_exception,
    create_trusted_window,
    delete_schedule_exception,
    delete_trusted_window,
    get_camera_state,
    get_schedule_exceptions,
    get_trusted_windows,
)
from app.crud.business_hours import get_business_hours
from app.crud.camera import (
    create_camera,
    delete_camera,
    get_camera_by_id,
    get_cameras_by_business,
    update_camera,
)
from app.db.session import get_db
from app.core.sms import send_sms
from app.models.after_hours import AfterHoursCameraState
from app.models.alert import Alert
from app.models.alert_settings import SecurityAlertSettings
from app.models.user import User
from app.services.after_hours import evaluate_schedule
from app.schemas.after_hours import (
    AfterHoursObservationInput,
    AfterHoursObservationResponse,
    SecurityScheduleExceptionInput,
    SecurityScheduleExceptionResponse,
    SecurityTrustedWindowInput,
    SecurityTrustedWindowResponse,
)
from app.schemas.alert import AlertResponse
from app.schemas.alert_settings import (
    SecurityAlertSettingsInput,
    SecurityAlertSettingsResponse,
)
from app.schemas.camera import (
    CameraCreate,
    CameraHealthInput,
    CameraPermissionInput,
    CameraResponse,
    CameraUpdate,
)
from app.api.v1.owner_access import verify_business_owner


router = APIRouter(prefix="/security", tags=["Business Security"])


@router.post(
    "/{business_id}/cameras",
    response_model=CameraResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register_camera(
    business_id: int,
    camera_in: CameraCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)

    if not camera_in.owner_consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                "Owner permission is required before Krowdly can process "
                "this camera."
            ),
        )

    return await create_camera(db, business_id, camera_in)


@router.get(
    "/{business_id}/cameras",
    response_model=list[CameraResponse],
)
async def list_cameras(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)

    return await get_cameras_by_business(db, business_id)


@router.patch(
    "/{business_id}/cameras/{camera_id}",
    response_model=CameraResponse,
)
async def edit_camera(
    business_id: int,
    camera_id: int,
    camera_in: CameraUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    camera = await get_camera_by_id(db, camera_id, business_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")

    if camera_in.is_active and not camera.owner_consent_granted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Grant owner permission before enabling this camera.",
        )

    return await update_camera(db, camera, camera_in)


@router.post(
    "/{business_id}/cameras/{camera_id}/permission",
    response_model=CameraResponse,
)
async def update_camera_permission(
    business_id: int,
    camera_id: int,
    permission_in: CameraPermissionInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    camera = await get_camera_by_id(db, camera_id, business_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")

    camera.owner_consent_granted = permission_in.owner_consent_granted
    camera.consent_granted_at = (
        datetime.now(timezone.utc)
        if permission_in.owner_consent_granted
        else None
    )
    if not permission_in.owner_consent_granted:
        camera.is_active = False
        camera.status = "offline"

    await db.commit()
    await db.refresh(camera)
    return camera


@router.delete(
    "/{business_id}/cameras/{camera_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_camera(
    business_id: int,
    camera_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    camera = await get_camera_by_id(db, camera_id, business_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")

    await delete_camera(db, camera)


@router.post(
    "/{business_id}/cameras/{camera_id}/heartbeat",
    response_model=CameraResponse,
)
async def update_camera_heartbeat(
    business_id: int,
    camera_id: int,
    health_in: CameraHealthInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    camera = await get_camera_by_id(db, camera_id, business_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")
    if not camera.owner_consent_granted:
        raise HTTPException(
            status_code=403,
            detail="Camera permission has not been granted",
        )
    if not camera.is_active:
        raise HTTPException(
            status_code=409,
            detail="Camera worker is not enabled",
        )

    camera.status = health_in.status
    camera.last_seen_at = health_in.observed_at or datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(camera)
    return camera


@router.get(
    "/{business_id}/alerts",
    response_model=list[AlertResponse],
)
async def list_alerts(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)

    return await get_alerts_by_business(db, business_id)


@router.get(
    "/{business_id}/alert-settings",
    response_model=SecurityAlertSettingsResponse,
)
async def read_alert_settings(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    settings = await get_alert_settings(db, business_id)

    if settings is None:
        return {
            "id": 0,
            "business_id": business_id,
            "enabled": False,
            "after_hours_enabled": False,
            "occupancy_threshold_percent": 90,
            "grace_period_minutes": 10,
            "required_confirmed_frames": 3,
            "empty_frames_to_clear": 3,
            "sms_enabled": True,
        }

    return settings


@router.put(
    "/{business_id}/alert-settings",
    response_model=SecurityAlertSettingsResponse,
)
async def update_alert_settings(
    business_id: int,
    settings_in: SecurityAlertSettingsInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    saved = await upsert_alert_settings(db, business_id, settings_in)
    if not (saved.enabled and saved.after_hours_enabled):
        result = await db.execute(
            select(AfterHoursCameraState).where(
                AfterHoursCameraState.business_id == business_id
            )
        )
        for camera_state in result.scalars().all():
            camera_state.consecutive_presence_frames = 0
            camera_state.consecutive_empty_frames = 0
            camera_state.event_active = False
            camera_state.event_key = None
        await db.commit()
        await db.refresh(saved)
    return saved


@router.get(
    "/{business_id}/schedule-exceptions",
    response_model=list[SecurityScheduleExceptionResponse],
)
async def list_schedule_exceptions(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await get_schedule_exceptions(db, business_id)


@router.post(
    "/{business_id}/schedule-exceptions",
    response_model=SecurityScheduleExceptionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_schedule_exception(
    business_id: int,
    exception_in: SecurityScheduleExceptionInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await create_schedule_exception(db, business_id, exception_in)


@router.delete(
    "/{business_id}/schedule-exceptions/{exception_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_schedule_exception(
    business_id: int,
    exception_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    if not await delete_schedule_exception(db, business_id, exception_id):
        raise HTTPException(status_code=404, detail="Schedule exception not found")


@router.get(
    "/{business_id}/trusted-windows",
    response_model=list[SecurityTrustedWindowResponse],
)
async def list_trusted_windows(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await get_trusted_windows(db, business_id)


@router.post(
    "/{business_id}/trusted-windows",
    response_model=SecurityTrustedWindowResponse,
    status_code=status.HTTP_201_CREATED,
)
async def add_trusted_window(
    business_id: int,
    window_in: SecurityTrustedWindowInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    return await create_trusted_window(db, business_id, window_in)


@router.delete(
    "/{business_id}/trusted-windows/{window_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def remove_trusted_window(
    business_id: int,
    window_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    await verify_business_owner(business_id, current_user, db)
    if not await delete_trusted_window(db, business_id, window_id):
        raise HTTPException(status_code=404, detail="Trusted window not found")


@router.post(
    "/{business_id}/after-hours/observations",
    response_model=AfterHoursObservationResponse,
)
async def observe_after_hours_presence(
    business_id: int,
    observation: AfterHoursObservationInput,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    business = await verify_business_owner(business_id, current_user, db)
    camera = await get_camera_by_id(db, observation.camera_id, business_id)
    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")
    if not camera.owner_consent_granted:
        raise HTTPException(status_code=403, detail="Camera permission has not been granted")
    if not camera.is_active:
        raise HTTPException(status_code=409, detail="Camera worker is not enabled")

    alert_settings = await get_alert_settings(db, business_id)
    observed_at = observation.observed_at or datetime.now(timezone.utc)
    if observed_at.tzinfo is None:
        observed_at = observed_at.replace(tzinfo=timezone.utc)

    if alert_settings is None or not (
        alert_settings.enabled and alert_settings.after_hours_enabled
    ):
        return AfterHoursObservationResponse(
            triggered=False,
            is_after_hours=False,
            reason="After-hours security monitoring is disabled",
        )

    hours = await get_business_hours(db, business_id)
    exceptions = await get_schedule_exceptions(db, business_id)
    trusted_windows = await get_trusted_windows(db, business_id)
    decision = evaluate_schedule(
        observed_at,
        hours,
        exceptions,
        trusted_windows,
        alert_settings.grace_period_minutes,
    )
    state = await get_camera_state(db, business_id, observation.camera_id)
    if state is None:
        state = AfterHoursCameraState(
            business_id=business_id,
            camera_id=observation.camera_id,
        )
        db.add(state)
        await db.flush()

    state.last_detection_at = observed_at
    if not decision.is_after_hours or observation.person_count <= 0:
        state.consecutive_presence_frames = 0
        state.consecutive_empty_frames += 1
        if state.consecutive_empty_frames >= alert_settings.empty_frames_to_clear:
            state.event_active = False
            state.event_key = None
        await db.commit()
        return AfterHoursObservationResponse(
            triggered=False,
            is_after_hours=decision.is_after_hours,
            reason=decision.reason,
        )

    state.consecutive_empty_frames = 0
    state.last_presence_at = observed_at
    if state.event_active:
        await db.commit()
        return AfterHoursObservationResponse(
            triggered=False,
            duplicate_suppressed=True,
            is_after_hours=True,
            reason="The same continuous after-hours event is already active",
            notification_status="already_recorded",
        )

    state.consecutive_presence_frames = max(
        state.consecutive_presence_frames + 1,
        observation.confirmed_frames,
    )
    if state.consecutive_presence_frames < alert_settings.required_confirmed_frames:
        await db.commit()
        return AfterHoursObservationResponse(
            triggered=False,
            is_after_hours=True,
            reason=(
                "Presence is being confirmed across frames "
                f"({state.consecutive_presence_frames}/"
                f"{alert_settings.required_confirmed_frames})"
            ),
        )

    state.event_active = True
    state.event_key = f"camera-{observation.camera_id}-{observed_at.isoformat()}"
    alert = Alert(
        business_id=business_id,
        camera_id=observation.camera_id,
        event_key=state.event_key,
        detected_at=observed_at,
        alert_type="after_hours_person",
        message=(
            f"Person detected at {business.name} at "
            f"{observed_at.isoformat()} outside configured hours."
        ),
    )
    db.add(alert)
    await db.flush()

    if not alert_settings.sms_enabled:
        sms_result = None
        alert.notification_status = "disabled"
        alert.notification_error = "SMS notifications are disabled in alert settings."
    elif not current_user.phone or not current_user.phone_verified:
        sms_result = None
        alert.notification_status = "unavailable"
        alert.notification_error = "Owner phone number is missing or not verified."
    else:
        sms_result = await send_sms(
            current_user.phone,
            (
                f"Krowdly alert: {business.name}. Person detected at "
                f"{observed_at.isoformat()} outside configured hours."
            ),
        )
        alert.notification_status = sms_result.status
        alert.notification_provider_message_id = sms_result.provider_message_id
        alert.notification_error = sms_result.error

    await db.commit()
    return AfterHoursObservationResponse(
        triggered=True,
        is_after_hours=True,
        reason=decision.reason,
        alert_id=alert.id,
        notification_status=alert.notification_status,
        notification_provider_confirmed=bool(
            sms_result and sms_result.provider_confirmed
        ),
    )
