
from datetime import datetime, timezone

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.camera import Camera
from app.models.after_hours import AfterHoursCameraState
from app.models.alert import Alert
from app.models.occupancy import OccupancyRecord
from app.schemas.camera import CameraCreate, CameraUpdate


async def create_camera(
    db: AsyncSession,
    business_id: int,
    camera_in: CameraCreate,
) -> Camera:
    camera = Camera(
        business_id=business_id,
        name=camera_in.name,
        source_type=camera_in.source_type,
        owner_consent_granted=camera_in.owner_consent_granted,
        consent_granted_at=(
            datetime.now(timezone.utc)
            if camera_in.owner_consent_granted
            else None
        ),
    )

    db.add(camera)
    await db.commit()
    await db.refresh(camera)

    return camera


async def get_cameras_by_business(
    db: AsyncSession,
    business_id: int,
) -> list[Camera]:
    result = await db.execute(
        select(Camera).where(Camera.business_id == business_id)
    )

    return list(result.scalars().all())


async def get_camera_by_id(
    db: AsyncSession,
    camera_id: int,
    business_id: int,
) -> Camera | None:
    result = await db.execute(
        select(Camera).where(
            Camera.id == camera_id,
            Camera.business_id == business_id,
        )
    )
    return result.scalar_one_or_none()


async def update_camera(
    db: AsyncSession,
    camera: Camera,
    camera_in: CameraUpdate,
) -> Camera:
    for field, value in camera_in.model_dump(exclude_unset=True).items():
        setattr(camera, field, value)

    await db.commit()
    await db.refresh(camera)
    return camera


async def delete_camera(
    db: AsyncSession,
    camera: Camera,
) -> None:
    # Preserve historical occupancy and alert records while removing the
    # camera-specific state that would otherwise block a PostgreSQL FK delete.
    await db.execute(
        update(OccupancyRecord)
        .where(OccupancyRecord.camera_id == camera.id)
        .values(camera_id=None)
    )
    await db.execute(
        update(Alert)
        .where(Alert.camera_id == camera.id)
        .values(camera_id=None)
    )
    await db.execute(
        delete(AfterHoursCameraState).where(
            AfterHoursCameraState.camera_id == camera.id
        )
    )
    await db.delete(camera)
    await db.commit()

