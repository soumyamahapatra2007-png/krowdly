from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.service import Service
from app.schemas.service import ServiceCreate, ServiceUpdate


async def get_services_by_business(
    db: AsyncSession,
    business_id: int,
) -> list[Service]:
    result = await db.execute(
        select(Service)
        .where(Service.business_id == business_id)
        .order_by(Service.name.asc())
    )
    return list(result.scalars().all())


async def get_service(
    db: AsyncSession,
    service_id: int,
) -> Service | None:
    result = await db.execute(
        select(Service).where(Service.id == service_id)
    )
    return result.scalar_one_or_none()


async def create_service(
    db: AsyncSession,
    business_id: int,
    service_in: ServiceCreate,
) -> Service:
    service = Service(
        business_id=business_id,
        **service_in.model_dump(),
    )
    db.add(service)
    await db.commit()
    await db.refresh(service)
    return service


async def update_service(
    db: AsyncSession,
    service: Service,
    service_in: ServiceUpdate,
) -> Service:
    for field, value in service_in.model_dump(
        exclude_unset=True
    ).items():
        setattr(service, field, value)

    await db.commit()
    await db.refresh(service)
    return service


async def delete_service(
    db: AsyncSession,
    service: Service,
) -> None:
    await db.execute(delete(Service).where(Service.id == service.id))
    await db.commit()
