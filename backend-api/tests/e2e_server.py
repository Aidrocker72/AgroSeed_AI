"""Loopback-only API with a disposable in-memory database for Playwright."""
import os
import secrets
from contextlib import asynccontextmanager

import uvicorn

os.environ.update(
    DATABASE_URL="sqlite+aiosqlite://",
    SECRET_KEY=secrets.token_hex(32),
    CORS_ORIGINS='["http://127.0.0.1:31875"]',
    TRIAL_DAYS="14",
)

from database.connection import engine, AsyncSessionLocal
from owner import provision
from database.models import Base
from main import app, lifespan


@asynccontextmanager
async def test_lifespan(application):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with AsyncSessionLocal() as db:
        await provision(db, "owner@example.test", "playwright-test-only")
    async with lifespan(application):
        yield
    await engine.dispose()


if __name__ == "__main__":
    app.router.lifespan_context = test_lifespan
    uvicorn.run(app, host="127.0.0.1", port=31876)
