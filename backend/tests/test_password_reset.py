import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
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
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest.mark.asyncio
async def test_password_reset_uses_otp_and_invalidates_it(client, monkeypatch):
    captured: dict[str, str] = {}

    async def fake_send(recipient: str, otp: str) -> bool:
        captured[recipient] = otp
        return True

    import app.api.v1.auth as auth_module

    monkeypatch.setattr(auth_module, "send_password_reset_otp", fake_send)

    register = await client.post(
        "/api/v1/auth/register/customer",
        json={"email": "reset@example.com", "password": "old-password"},
    )
    assert register.status_code == 200

    request = await client.post(
        "/api/v1/auth/forgot-password",
        json={"email": "reset@example.com"},
    )
    assert request.status_code == 200
    assert captured["reset@example.com"].isdigit()

    reset = await client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "reset@example.com",
            "otp": captured["reset@example.com"],
            "new_password": "new-password",
        },
    )
    assert reset.status_code == 200

    old_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "reset@example.com", "password": "old-password"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        data={"username": "reset@example.com", "password": "new-password"},
    )
    assert new_login.status_code == 200

    reuse = await client.post(
        "/api/v1/auth/reset-password",
        json={
            "email": "reset@example.com",
            "otp": captured["reset@example.com"],
            "new_password": "another-password",
        },
    )
    assert reuse.status_code == 400
