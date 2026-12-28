import os
os.environ.setdefault("SECRET_KEY", "local-tests-only")

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from config.settings import settings
from database.connection import get_db_session
from database.models import Base
from main import app


@pytest.fixture
async def sandbox(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    async def session():
        async with sessions() as db:
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db_session, session)
    monkeypatch.setattr(settings, "trial_days", 14)
    try:
        async with AsyncClient(app=app, base_url="http://test/api/v1/") as client:
            yield client, sessions
    finally:
        await engine.dispose()


@pytest.fixture
def signup():
    return register_account


async def register_account(client, email):
    body = {"email": email, "password": "test-password"}
    response = await client.post("auth/register", json={
        **body, "company_name": "Агро", "company_id": 1, "access_until": "2100-01-01"
    })
    assert response.status_code == 200
    token = (await client.post("auth/login", json=body)).json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
