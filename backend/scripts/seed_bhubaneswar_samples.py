"""Create clearly labelled development businesses for the Stage 4 demo.

This script is intentionally idempotent. It never creates a real business
listing: every record is named and described as a development sample.
"""

import asyncio
from datetime import time

from sqlalchemy import select

from app.db.session import AsyncSessionLocal, engine
from app.models import (
    Business,
    BusinessHours,
    BusinessOperationsProfile,
    OccupancyRecord,
    Service,
    User,
)
from app.models.user import UserRole


SAMPLE_BUSINESSES = [
    {
        "name": "Sample · Bhubaneswar Cafe",
        "category": "Cafe",
        "address": "Development sample near Unit 1, Bhubaneswar, Odisha",
        "description": "Development-only sample record for location discovery.",
        "capacity": 60,
        "latitude": 20.2961,
        "longitude": 85.8245,
        "services": [
            ("Coffee", 120.0, 10),
            ("Breakfast combo", 220.0, 25),
        ],
        "occupancy": (18, "Moderate", 12),
        "operations_profile": {
            "profile_type": "restaurant",
            "seating_capacity": 60,
            "table_count": 15,
            "dining_duration_minutes": 60,
            "average_table_turnover_per_hour": 1.3,
        },
    },
    {
        "name": "Sample · Patia Fitness Studio",
        "category": "Fitness",
        "address": "Development sample near Patia, Bhubaneswar, Odisha",
        "description": "Development-only sample record for location discovery.",
        "capacity": 45,
        "latitude": 20.3529,
        "longitude": 85.8189,
        "services": [
            ("Day pass", 300.0, 60),
            ("Trainer session", 700.0, 45),
        ],
        "occupancy": (31, "Busy", 20),
        "operations_profile": {
            "profile_type": "other",
            "service_capacity": 10,
            "available_service_capacity": 8,
            "default_service_duration_minutes": 60,
        },
    },
    {
        "name": "Sample · Saheed Nagar Salon",
        "category": "Salon",
        "address": "Development sample near Saheed Nagar, Bhubaneswar, Odisha",
        "description": "Development-only sample record for location discovery.",
        "capacity": 18,
        "latitude": 20.2960,
        "longitude": 85.8446,
        "services": [
            ("Haircut", 250.0, 30),
            ("Basic styling", 450.0, 45),
        ],
        "occupancy": (6, "Low", 5),
        "operations_profile": {
            "profile_type": "salon",
            "employees_count": 4,
            "available_employees": 3,
            "service_stations": 4,
            "haircut_duration_minutes": 30,
            "beard_duration_minutes": 20,
            "other_service_duration_minutes": 45,
        },
    },
    {
        "name": "Sample · Khandagiri Clinic",
        "category": "Clinic",
        "address": "Development sample near Khandagiri, Bhubaneswar, Odisha",
        "description": "Development-only sample record for location discovery.",
        "capacity": 25,
        "latitude": 20.2520,
        "longitude": 85.7837,
        "services": [
            ("General consultation", 500.0, 20),
            ("Follow-up consultation", 300.0, 15),
        ],
        "occupancy": (20, "Very Busy", 35),
        "operations_profile": {
            "profile_type": "other",
            "service_capacity": 3,
            "available_service_capacity": 2,
            "default_service_duration_minutes": 25,
        },
    },
]


async def seed_samples() -> None:
    async with AsyncSessionLocal() as db:
        owner = await db.scalar(
            select(User)
            .where(User.role == UserRole.BUSINESS_OWNER.value)
            .order_by(User.id.asc())
            .limit(1)
        )

        if owner is None:
            print("No business-owner account exists. Create one before seeding samples.")
            return

        created = 0
        skipped = 0

        for sample in SAMPLE_BUSINESSES:
            existing = await db.scalar(
                select(Business).where(Business.name == sample["name"])
            )
            if existing is not None:
                existing_profile = await db.scalar(
                    select(BusinessOperationsProfile).where(
                        BusinessOperationsProfile.business_id == existing.id
                    )
                )
                if existing_profile is None:
                    db.add(
                        BusinessOperationsProfile(
                            business_id=existing.id,
                            **sample["operations_profile"],
                        )
                    )
                skipped += 1
                continue

            business = Business(
                owner_id=owner.id,
                name=sample["name"],
                category=sample["category"],
                description=sample["description"],
                address=sample["address"],
                capacity=sample["capacity"],
                latitude=sample["latitude"],
                longitude=sample["longitude"],
            )
            db.add(business)
            await db.flush()

            for service_name, price, duration_minutes in sample["services"]:
                db.add(
                    Service(
                        business_id=business.id,
                        name=service_name,
                        description="Development sample service; price is illustrative.",
                        price=price,
                        duration_minutes=duration_minutes,
                    )
                )

            for day_of_week in range(7):
                db.add(
                    BusinessHours(
                        business_id=business.id,
                        day_of_week=day_of_week,
                        is_closed=False,
                        opens_at=time(9, 0),
                        closes_at=time(21, 0),
                    )
                )

            people_count, crowd_level, wait_minutes = sample["occupancy"]
            db.add(
                OccupancyRecord(
                    business_id=business.id,
                    people_count=people_count,
                    capacity=sample["capacity"],
                    crowd_level=crowd_level,
                    estimated_wait_minutes=wait_minutes,
                )
            )
            db.add(
                BusinessOperationsProfile(
                    business_id=business.id,
                    **sample["operations_profile"],
                )
            )
            created += 1

        await db.commit()
        print(f"Created {created} sample businesses; skipped {skipped} existing samples.")


async def main() -> None:
    await seed_samples()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
