from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from database.models import Base, ExchangeRate, SeedData, Territory
from repositories.exchange_rate import ExchangeRateRepository
from repositories.seed_data import SeedDataRepository


async def test_recent_window_is_chronological():
    engine = create_async_engine("sqlite+aiosqlite://")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with async_sessionmaker(engine)() as db:
            db.add(Territory(id=1, name="Регион"))
            for day in (2, 1, 4, 3):
                date = datetime(2026, 1, day, tzinfo=timezone.utc)
                db.add(ExchangeRate(currency="OIL_USD", rate=75, date=date))
                db.add(SeedData(territory_id=1, name="Соя", price=100, date=date))
            await db.commit()
            prices = await SeedDataRepository().get_by_territory(db, 1, limit=2, crop_name="Соя")
            oil = await ExchangeRateRepository().get_recent(db, currency="OIL_USD", limit=2)
            for records in (prices, oil):
                assert [row.date.day for row in records] == [3, 4]
    finally:
        await engine.dispose()
