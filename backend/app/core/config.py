
import os
from dotenv import load_dotenv

load_dotenv()


def _normalize_database_url(value: str) -> str:
    """Accept provider-standard Postgres URLs with the asyncpg engine."""

    if value.startswith("postgres://"):
        return "postgresql+asyncpg://" + value.removeprefix("postgres://")
    if value.startswith("postgresql://"):
        return "postgresql+asyncpg://" + value.removeprefix("postgresql://")
    return value


class Settings:
    # APP_ENV controls security defaults. Keep local development convenient,
    # but make a production boot fail closed when critical configuration is
    # missing or unsafe.
    APP_ENV: str = os.getenv(
        "APP_ENV", os.getenv("ENVIRONMENT", "development")
    ).strip().lower()

    DATABASE_URL: str = _normalize_database_url(
        os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./crowdcheck.db")
    )

    SECRET_KEY: str = os.getenv(
        "SECRET_KEY",
        "change-this-secret-key-before-deployment"
    )

    ALGORITHM: str = os.getenv("ALGORITHM", "HS256")

    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    )

    BACKEND_CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "BACKEND_CORS_ORIGINS",
            "http://localhost:3000"
        ).split(",")
        if origin.strip()
    ]

    ALLOWED_HOSTS: list[str] = [
        host.strip()
        for host in os.getenv(
            "ALLOWED_HOSTS", "localhost,127.0.0.1"
        ).split(",")
        if host.strip()
    ]

    RATE_LIMIT_ENABLED: bool = os.getenv(
        "RATE_LIMIT_ENABLED",
        "true" if APP_ENV == "production" else "false",
    ).lower() in {"1", "true", "yes"}
    RATE_LIMIT_WINDOW_SECONDS: int = int(
        os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")
    )
    RATE_LIMIT_AUTH_REQUESTS: int = int(
        os.getenv("RATE_LIMIT_AUTH_REQUESTS", "30")
    )
    RATE_LIMIT_DISCOVERY_REQUESTS: int = int(
        os.getenv("RATE_LIMIT_DISCOVERY_REQUESTS", "120")
    )
    RATE_LIMIT_INGEST_REQUESTS: int = int(
        os.getenv("RATE_LIMIT_INGEST_REQUESTS", "300")
    )

    PASSWORD_RESET_OTP_EXPIRE_MINUTES: int = int(
        os.getenv("PASSWORD_RESET_OTP_EXPIRE_MINUTES", "10")
    )
    PASSWORD_RESET_MAX_ATTEMPTS: int = int(
        os.getenv("PASSWORD_RESET_MAX_ATTEMPTS", "5")
    )
    # Development mode logs the OTP server-side only. It is never returned
    # to the browser or included in an API response.
    PASSWORD_RESET_DEV_MODE: bool = os.getenv(
        "PASSWORD_RESET_DEV_MODE", "false"
    ).lower() in {"1", "true", "yes"}
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM_EMAIL: str = os.getenv(
        "SMTP_FROM_EMAIL", "no-reply@krowdly.local"
    )
    SMTP_USE_TLS: bool = os.getenv(
        "SMTP_USE_TLS", "true"
    ).lower() in {"1", "true", "yes"}

    SMS_PROVIDER: str = os.getenv(
        "SMS_PROVIDER",
        "unavailable" if APP_ENV == "production" else "demo",
    ).lower()
    TWILIO_ACCOUNT_SID: str = os.getenv("TWILIO_ACCOUNT_SID", "")
    TWILIO_AUTH_TOKEN: str = os.getenv("TWILIO_AUTH_TOKEN", "")
    TWILIO_FROM_NUMBER: str = os.getenv("TWILIO_FROM_NUMBER", "")
    PHONE_VERIFICATION_OTP_EXPIRE_MINUTES: int = int(
        os.getenv("PHONE_VERIFICATION_OTP_EXPIRE_MINUTES", "10")
    )
    PHONE_VERIFICATION_MAX_ATTEMPTS: int = int(
        os.getenv("PHONE_VERIFICATION_MAX_ATTEMPTS", "5")
    )


settings = Settings()


def validate_runtime_settings() -> None:
    """Reject deployment settings that would expose the application."""

    if settings.APP_ENV != "production":
        return

    if (
        settings.SECRET_KEY == "change-this-secret-key-before-deployment"
        or len(settings.SECRET_KEY) < 32
    ):
        raise RuntimeError(
            "SECRET_KEY must be a random value of at least 32 characters "
            "when APP_ENV=production"
        )

    if settings.DATABASE_URL.startswith("sqlite"):
        raise RuntimeError(
            "Use PostgreSQL (not the local SQLite database) when "
            "APP_ENV=production"
        )

    if not settings.BACKEND_CORS_ORIGINS or "*" in settings.BACKEND_CORS_ORIGINS:
        raise RuntimeError(
            "BACKEND_CORS_ORIGINS must contain explicit HTTPS origins "
            "when APP_ENV=production"
        )

    insecure_origins = [
        origin
        for origin in settings.BACKEND_CORS_ORIGINS
        if not origin.startswith("https://")
    ]
    if insecure_origins:
        raise RuntimeError(
            "Production CORS origins must use HTTPS: "
            + ", ".join(insecure_origins)
        )

    if not settings.ALLOWED_HOSTS or "*" in settings.ALLOWED_HOSTS:
        raise RuntimeError(
            "ALLOWED_HOSTS must contain explicit hostnames when "
            "APP_ENV=production"
        )

    local_only_hosts = {"localhost", "127.0.0.1", "::1"}
    if set(settings.ALLOWED_HOSTS).issubset(local_only_hosts):
        raise RuntimeError(
            "Set ALLOWED_HOSTS to the deployed backend hostname(s) when "
            "APP_ENV=production"
        )

    if settings.SMS_PROVIDER in {"", "demo"}:
        raise RuntimeError(
            "SMS_PROVIDER=demo is not allowed when APP_ENV=production; "
            "configure Twilio or explicitly disable SMS delivery"
        )


validate_runtime_settings()
