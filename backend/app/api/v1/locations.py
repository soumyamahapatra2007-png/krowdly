
from math import asin, cos, radians, sin, sqrt

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.crud.business import get_businesses_in_bounding_box
from app.db.session import get_db


router = APIRouter(prefix="/locations", tags=["Location Discovery"])


def calculate_distance(
    lat1: float,
    lon1: float,
    lat2: float,
    lon2: float,
) -> float:
    earth_radius = 6371.0

    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)

    a = (
        sin(dlat / 2) ** 2
        + cos(radians(lat1))
        * cos(radians(lat2))
        * sin(dlon / 2) ** 2
    )

    return 2 * earth_radius * asin(sqrt(a))


@router.get("/nearby")
async def nearby_businesses(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    radius_km: float = Query(default=10, gt=0, le=20),
    db: AsyncSession = Depends(get_db),
):
    latitude_delta = radius_km / 111.32
    longitude_scale = max(cos(radians(latitude)), 0.01)
    longitude_delta = radius_km / (111.32 * longitude_scale)
    businesses = await get_businesses_in_bounding_box(
        db,
        max(-90, latitude - latitude_delta),
        min(90, latitude + latitude_delta),
        max(-180, longitude - longitude_delta),
        min(180, longitude + longitude_delta),
    )

    nearby = []

    for business in businesses:
        distance = calculate_distance(
            latitude,
            longitude,
            business.latitude,
            business.longitude,
        )

        if distance <= radius_km:
            nearby.append({
                "id": business.id,
                "name": business.name,
                "category": business.category,
                "address": business.address,
                "latitude": business.latitude,
                "longitude": business.longitude,
                "distance_km": round(distance, 2),
            })

    nearby.sort(key=lambda item: item["distance_km"])

    return {
        "radius_km": radius_km,
        "total": len(nearby),
        "businesses": nearby,
    }
