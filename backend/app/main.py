
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.config import settings
from app.core.rate_limit import InMemoryRateLimitMiddleware
from app.db.base import Base
from app.db.session import engine
from app import models
from app.api.v1 import (
    auth,
    businesses,
    hours,
    locations,
    occupancy,
    operations,
    recommendations,
    security,
    services,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

        if connection.dialect.name == "sqlite":
            business_columns = {
                row[1]
                for row in (
                    await connection.execute(
                        text("PRAGMA table_info(businesses)")
                    )
                ).fetchall()
            }
            if "capacity" not in business_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE businesses "
                        "ADD COLUMN capacity INTEGER NOT NULL DEFAULT 0"
                    )
                )

            occupancy_columns = {
                row[1]
                for row in (
                    await connection.execute(
                        text("PRAGMA table_info(occupancy_records)")
                    )
                ).fetchall()
            }
            if "estimated_wait_minutes" not in occupancy_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE occupancy_records "
                        "ADD COLUMN estimated_wait_minutes "
                        "INTEGER NOT NULL DEFAULT 0"
                    )
                )

            if "confidence_score" not in occupancy_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE occupancy_records "
                        "ADD COLUMN confidence_score REAL NOT NULL DEFAULT 0"
                    )
                )

            if "camera_health" not in occupancy_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE occupancy_records "
                        "ADD COLUMN camera_health TEXT NOT NULL "
                        "DEFAULT 'unknown'"
                    )
                )

            if "source" not in occupancy_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE occupancy_records "
                        "ADD COLUMN source TEXT NOT NULL DEFAULT 'manual'"
                    )
                )
            if "camera_id" not in occupancy_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE occupancy_records ADD COLUMN camera_id "
                        "INTEGER NULL"
                    )
                )

            camera_columns = {
                row[1]
                for row in (
                    await connection.execute(text("PRAGMA table_info(cameras)"))
                ).fetchall()
            }
            if "owner_consent_granted" not in camera_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE cameras ADD COLUMN "
                        "owner_consent_granted BOOLEAN NOT NULL DEFAULT 0"
                    )
                )
            if "consent_granted_at" not in camera_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE cameras ADD COLUMN "
                        "consent_granted_at DATETIME NULL"
                    )
                )

            user_columns = {
                row[1]
                for row in (
                    await connection.execute(text("PRAGMA table_info(users)"))
                ).fetchall()
            }
            if "phone" not in user_columns:
                await connection.execute(
                    text("ALTER TABLE users ADD COLUMN phone TEXT NULL")
                )
            if "phone_verified" not in user_columns:
                await connection.execute(
                    text(
                        "ALTER TABLE users ADD COLUMN phone_verified "
                        "BOOLEAN NOT NULL DEFAULT 0"
                    )
                )

            alert_settings_columns = {
                row[1]
                for row in (
                    await connection.execute(
                        text("PRAGMA table_info(security_alert_settings)")
                    )
                ).fetchall()
            }
            for column, definition in (
                ("grace_period_minutes", "INTEGER NOT NULL DEFAULT 10"),
                ("required_confirmed_frames", "INTEGER NOT NULL DEFAULT 3"),
                ("empty_frames_to_clear", "INTEGER NOT NULL DEFAULT 3"),
                ("sms_enabled", "BOOLEAN NOT NULL DEFAULT 1"),
            ):
                if column not in alert_settings_columns:
                    await connection.execute(
                        text(
                            "ALTER TABLE security_alert_settings ADD COLUMN "
                            f"{column} {definition}"
                        )
                    )

            alert_columns = {
                row[1]
                for row in (
                    await connection.execute(text("PRAGMA table_info(alerts)"))
                ).fetchall()
            }
            for column, definition in (
                ("camera_id", "INTEGER NULL"),
                ("event_key", "VARCHAR(120) NULL"),
                ("detected_at", "DATETIME NULL"),
                ("notification_status", "VARCHAR(30) NOT NULL DEFAULT 'not_sent'"),
                ("notification_provider_message_id", "VARCHAR(120) NULL"),
                ("notification_error", "TEXT NULL"),
            ):
                if column not in alert_columns:
                    await connection.execute(
                        text(
                            "ALTER TABLE alerts ADD COLUMN "
                            f"{column} {definition}"
                        )
                    )

            await connection.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_businesses_latitude "
                    "ON businesses(latitude)"
                )
            )
            await connection.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_businesses_longitude "
                    "ON businesses(longitude)"
                )
            )
            await connection.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_occupancy_business_recorded_at "
                    "ON occupancy_records(business_id, recorded_at)"
                )
            )
            await connection.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_services_business_id "
                    "ON services(business_id)"
                )
            )
            await connection.execute(
                text(
                    "CREATE INDEX IF NOT EXISTS ix_alerts_business_created_at "
                    "ON alerts(business_id, created_at)"
                )
            )

    yield

    await engine.dispose()


app = FastAPI(
    title="Krowdly API",
    description="Backend API for the Krowdly crowd monitoring platform",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if settings.APP_ENV == "production" else "/docs",
    redoc_url=None if settings.APP_ENV == "production" else "/redoc",
    openapi_url=None if settings.APP_ENV == "production" else "/openapi.json",
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self)"
    forwarded_proto = request.headers.get("x-forwarded-proto", "").split(",", 1)[0].strip()
    if (
        settings.APP_ENV == "production"
        or request.url.scheme == "https"
        or forwarded_proto == "https"
    ):
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )
    if request.url.path.startswith("/api/v1/auth") or request.headers.get(
        "authorization"
    ):
        response.headers["Cache-Control"] = "no-store"
    return response


if settings.APP_ENV == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS,
    )

app.add_middleware(
    InMemoryRateLimitMiddleware,
    enabled=settings.RATE_LIMIT_ENABLED,
    window_seconds=settings.RATE_LIMIT_WINDOW_SECONDS,
    auth_limit=settings.RATE_LIMIT_AUTH_REQUESTS,
    discovery_limit=settings.RATE_LIMIT_DISCOVERY_REQUESTS,
    ingest_limit=settings.RATE_LIMIT_INGEST_REQUESTS,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


app.include_router(auth.router, prefix="/api/v1")
app.include_router(services.router, prefix="/api/v1")
app.include_router(hours.router, prefix="/api/v1")
app.include_router(recommendations.router, prefix="/api/v1")
app.include_router(businesses.router, prefix="/api/v1")
app.include_router(occupancy.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(locations.router, prefix="/api/v1")
app.include_router(security.router, prefix="/api/v1")


@app.get("/")
async def root():
    payload = {"message": "Krowdly API is running"}
    if settings.APP_ENV != "production":
        payload["docs"] = "/docs"
    return payload


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
