
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.ai.counting import crowd_level_for
from app.crud.business import get_business_by_id
from app.crud.occupancy import (
    create_occupancy_record,
    get_latest_occupancy,
    get_occupancy_history,
)
from app.crud.camera import get_camera_by_id
from app.db.session import get_db
from app.models.user import User, UserRole
from app.schemas.occupancy import OccupancyCreate, OccupancyResponse
from app.api.v1.owner_access import verify_business_owner


router = APIRouter(prefix="/occupancy", tags=["Occupancy"])


@router.post(
    "/{business_id}",
    response_model=OccupancyResponse,
    status_code=status.HTTP_201_CREATED,
)
async def submit_occupancy(
    business_id: int,
    occupancy_in: OccupancyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    business = await get_business_by_id(db, business_id)

    if business is None:
        raise HTTPException(status_code=404, detail="Business not found")

    if (
        current_user.role != UserRole.BUSINESS_OWNER.value
        or business.owner_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot update this business's occupancy",
        )

    if occupancy_in.people_count > occupancy_in.capacity:
        raise HTTPException(
            status_code=400,
            detail="People count cannot exceed capacity",
        )

    if business.capacity <= 0:
        raise HTTPException(
            status_code=400,
            detail="Set the business capacity before publishing occupancy",
        )

    if occupancy_in.capacity != business.capacity:
        raise HTTPException(
            status_code=400,
            detail="Occupancy capacity must match the business capacity",
        )

    # Do not trust a client-supplied label; keep public crowd status consistent
    # with the same transparent thresholds used by the AI worker.
    occupancy_in.crowd_level = crowd_level_for(
        occupancy_in.people_count,
        occupancy_in.capacity,
    )

    if occupancy_in.source == "ai_video":
        if occupancy_in.camera_id is None:
            raise HTTPException(
                status_code=400,
                detail="AI occupancy reports must identify their camera",
            )

        camera = await get_camera_by_id(
            db, occupancy_in.camera_id, business_id
        )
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
        camera.last_seen_at = datetime.now(timezone.utc)
        camera.status = occupancy_in.camera_health

    return await create_occupancy_record(
        db, business_id, occupancy_in
    )


@router.get(
    "/{business_id}/latest",
    response_model=OccupancyResponse,
)
async def latest_occupancy(
    business_id: int,
    db: AsyncSession = Depends(get_db),
):
    record = await get_latest_occupancy(db, business_id)

    if record is None:
        raise HTTPException(status_code=404, detail="No occupancy data found")

    return record


@router.get(
    "/{business_id}/history",
    response_model=list[OccupancyResponse],
)
async def occupancy_history(
    business_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Historical counts are business-owner data. Public users receive only
    # current crowd status and aggregate recommendations.
    await verify_business_owner(business_id, current_user, db)
    return await get_occupancy_history(db, business_id)
