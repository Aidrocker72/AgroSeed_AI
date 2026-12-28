"""Extend access from the later of now and the current expiry, under a row lock."""
import argparse
import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from database.connection import AsyncSessionLocal, engine
from database.models import Company, User


async def renew(db, email: str, days: int):
    if not 1 <= days <= 3660:
        raise ValueError("Укажите от 1 до 3660 дней")
    company = await db.scalar(
        select(Company).join(User).where(User.email == email).with_for_update(of=Company)
    )
    if company is None:
        raise ValueError("Аккаунт не найден")
    company.access_until = max(company.expires_utc, datetime.now(timezone.utc)) + timedelta(days=days)
    company.is_trial = False
    await db.commit()
    return company.access_until


async def main():
    parser = argparse.ArgumentParser(description="Продлить доступ компании по email пользователя")
    parser.add_argument("email")
    parser.add_argument("days", type=int)
    args = parser.parse_args()
    try:
        async with AsyncSessionLocal() as db:
            print("Доступ до", await renew(db, args.email, args.days))
    except ValueError as exc:
        parser.error(str(exc))
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
